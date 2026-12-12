"""Background orchestration for one complete dictation lifecycle."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import replace
from threading import Event, RLock, Thread
from time import monotonic
from typing import Protocol
from uuid import uuid4

from wispernext.application.delivery import (
    AutoPasteService,
    AutoPasteStatus,
    ClipboardDeliveryResult,
    ClipboardDeliveryService,
    FocusContext,
    PastePort,
)
from wispernext.application.diagnostics import (
    DiagnosticEvent,
    DiagnosticEventName,
    DiagnosticJournal,
    DiagnosticOutcome,
    NullDiagnosticJournal,
)
from wispernext.application.live_dictation import LiveDictation, LiveSnapshot, LiveStatus
from wispernext.application.text_processing import (
    TextProcessingMode,
    TextProcessingService,
    processing_mode,
)
from wispernext.application.transcription import TranscriptionFailureCode
from wispernext.application.transcription_routing import TranscriptionRouter
from wispernext.audio.catalog import MicrophoneCatalogService
from wispernext.audio.devices import InputDevice, ResolutionStatus
from wispernext.audio.session import AudioSessionError, AudioSessionService
from wispernext.audio.signal import AudioCategory, validate_audio
from wispernext.domain import (
    AppError,
    ApplicationIntent,
    ApplicationState,
    ApplicationStateMachine,
    ErrorCode,
    StateSnapshot,
)
from wispernext.infrastructure.config import (
    JsonSettingsStore,
    Settings,
    SettingsStorageError,
    TranscriptionProvider,
)

StateListener = Callable[[StateSnapshot], None]
UiDispatcher = Callable[[Callable[[], None]], None]


class TaskScheduler(Protocol):
    def schedule(self, task: Callable[[], None]) -> None: ...

    def close(self) -> None: ...


class ThreadTaskScheduler:
    """Serialize blocking work away from the UI thread."""

    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="wisper-worker")

    def schedule(self, task: Callable[[], None]) -> None:
        self._executor.submit(task)

    def close(self) -> None:
        self._executor.shutdown(wait=True, cancel_futures=True)


class DictationController:
    """Accept user intents and coordinate services without owning any UI widgets."""

    def __init__(
        self,
        *,
        state_machine: ApplicationStateMachine,
        microphone_catalog: MicrophoneCatalogService,
        audio_session: AudioSessionService,
        transcription: TranscriptionRouter,
        text_processing: TextProcessingService,
        clipboard_delivery: ClipboardDeliveryService,
        auto_paste: AutoPasteService,
        focus_port: PastePort,
        settings_store: JsonSettingsStore,
        initial_settings: Settings,
        state_listener: StateListener,
        notice_listener: Callable[[str], None],
        ui_dispatcher: UiDispatcher,
        live_dictation: LiveDictation | None = None,
        scheduler: TaskScheduler | None = None,
        diagnostic_journal: DiagnosticJournal | None = None,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._state_machine = state_machine
        self._microphone_catalog = microphone_catalog
        self._audio_session = audio_session
        self._transcription = transcription
        self._text_processing = text_processing
        self._live_dictation = live_dictation
        self._live_stop: Event | None = None
        self._live_thread: Thread | None = None
        self._live_snapshot: LiveSnapshot | None = None
        self._live_generation = 0
        self._clipboard_delivery = clipboard_delivery
        self._auto_paste = auto_paste
        self._focus_port = focus_port
        self._settings_store = settings_store
        self._state_listener = state_listener
        self._notice_listener = notice_listener
        self._ui_dispatcher = ui_dispatcher
        self._scheduler = scheduler or ThreadTaskScheduler()
        self._diagnostic_journal = diagnostic_journal or NullDiagnosticJournal()
        self._settings = initial_settings
        self._recording_settings = initial_settings
        self._clock = clock
        self._recording_started_at: float | None = None
        self._recording_context: FocusContext | None = None
        self._operation_id: str | None = None
        self._journal_warning_sent = False
        self._lock = RLock()

    def start(self) -> None:
        """Schedule initialization without blocking the UI thread."""
        self._scheduler.schedule(self._initialize)

    def current_settings(self) -> Settings:
        """Return the latest immutable settings snapshot."""
        with self._lock:
            return self._settings

    def live_snapshot(self) -> tuple[int, LiveSnapshot] | None:
        """Read the latest live view without queueing one UI update per network frame."""
        with self._lock:
            if self._live_snapshot is None:
                return None
            return self._live_generation, self._live_snapshot

    def _initialize(self) -> None:
        with self._lock:
            self._state_machine.transition_to(ApplicationState.IDLE)
            self._emit_locked()

    def save_button_position(self, x: int, y: int) -> None:
        """Persist logical Qt coordinates on the serialized worker."""
        self._scheduler.schedule(lambda: self._save_button_position(x, y))

    def request_microphones(
        self,
        on_loaded: Callable[[tuple[InputDevice, ...]], None],
        on_error: Callable[[str], None],
    ) -> None:
        """Enumerate microphone metadata on the serialized worker."""
        self._scheduler.schedule(lambda: self._request_microphones(on_loaded, on_error))

    def _request_microphones(
        self,
        on_loaded: Callable[[tuple[InputDevice, ...]], None],
        on_error: Callable[[str], None],
    ) -> None:
        try:
            if self._state_machine.snapshot().state in {
                ApplicationState.OPENING_AUDIO,
                ApplicationState.RECORDING,
                ApplicationState.STOPPING_AUDIO,
            }:
                self._ui_dispatcher(lambda: on_error("notice.microphones_recording"))
                return
            devices = self._microphone_catalog.list_devices()
        except Exception:
            self._ui_dispatcher(lambda: on_error("notice.microphones_failed"))
            return
        self._ui_dispatcher(lambda: on_loaded(devices))

    def update_settings(
        self,
        settings: Settings,
        on_saved: Callable[[Settings], None],
        on_error: Callable[[str], None],
    ) -> None:
        """Validate and persist non-secret settings on the serialized worker."""
        self._scheduler.schedule(lambda: self._update_settings(settings, on_saved, on_error))

    def _update_settings(
        self,
        settings: Settings,
        on_saved: Callable[[Settings], None],
        on_error: Callable[[str], None],
    ) -> None:
        try:
            self._settings_store.save(settings)
        except (SettingsStorageError, ValueError):
            self._ui_dispatcher(lambda: on_error("notice.settings_save_failed"))
            return
        with self._lock:
            self._settings = settings
        self._ui_dispatcher(lambda: on_saved(settings))

    def _save_button_position(self, x: int, y: int) -> None:
        with self._lock:
            updated = replace(self._settings, floating_button_x=x, floating_button_y=y)
        try:
            self._settings_store.save(updated)
        except SettingsStorageError:
            self._ui_dispatcher(lambda: self._notice_listener("notice.button_position_failed"))
            return
        with self._lock:
            self._settings = updated

    def toggle_recording(self) -> None:
        """Handle the same toggle intent from the floating button or global hotkey."""
        with self._lock:
            state = self._state_machine.snapshot().state
            if state is ApplicationState.OPENING_AUDIO and self._live_stop is not None:
                self._live_stop.set()
                return
            if state is ApplicationState.RECOVERABLE_ERROR:
                self._state_machine.handle_intent(ApplicationIntent.RETRY)
                self._emit_locked()
                return
            result = self._state_machine.handle_intent(ApplicationIntent.TOGGLE_RECORDING)
            self._emit_locked()
            if not result.accepted:
                return
            if result.current_state is ApplicationState.OPENING_AUDIO:
                self._operation_id = uuid4().hex
                self._recording_settings = self._settings
                self._recording_context = self._focus_port.current_focus()
                if (
                    self._recording_settings.transcription_provider
                    is TranscriptionProvider.SONIOX_LIVE
                ):
                    self._start_live()
                else:
                    self._scheduler.schedule(self._open_audio)
            elif result.current_state is ApplicationState.STOPPING_AUDIO:
                if self._live_stop is not None:
                    self._live_stop.set()
                else:
                    self._scheduler.schedule(self._finish_dictation)

    def stop_if_recording_expired(self) -> None:
        """Use the ordinary stop workflow when the configured recording limit is reached."""
        with self._lock:
            if (
                self._state_machine.snapshot().state is ApplicationState.RECORDING
                and self._recording_started_at is not None
                and self._clock() - self._recording_started_at
                >= self._recording_settings.max_recording_seconds
            ):
                self.toggle_recording()

    def shutdown(self) -> None:
        with self._lock:
            result = self._state_machine.handle_intent(ApplicationIntent.SHUTDOWN)
            self._emit_locked()
            if result.accepted:
                if self._live_stop is not None:
                    self._live_stop.set()
                self._scheduler.schedule(self._finish_shutdown)

    def close(self) -> None:
        self._join_live()
        self._scheduler.close()

    def _start_live(self) -> None:
        service = self._live_dictation
        if service is None:
            self._fail_locked(
                AppError(ErrorCode.INVALID_SETTINGS, "Режим Soniox недоступний.", True)
            )
            return
        stop = Event()
        self._live_stop = stop
        self._live_generation += 1
        self._live_snapshot = LiveSnapshot(LiveStatus.CONNECTING)
        settings = self._recording_settings

        def publish(view: LiveSnapshot) -> None:
            with self._lock:
                self._live_snapshot = view

        def capture_started() -> None:
            with self._lock:
                if not stop.is_set() and self._transition(ApplicationState.RECORDING):
                    self._recording_started_at = self._clock()

        def run() -> None:
            result = service.record(settings, stop, capture_started, publish)
            delivery = None
            if (
                settings.auto_paste
                and result.status is LiveStatus.COMPLETE
                and result.confirmed.strip()
                and self._state_machine.snapshot().state is ApplicationState.STOPPING_AUDIO
            ):
                try:
                    delivery = self._clipboard_delivery.deliver(result.confirmed)
                except Exception:
                    # Preserve the recognized text if the clipboard adapter fails.
                    delivery = None
                if delivery is None or not delivery.verified:
                    error = AppError(
                        ErrorCode.DELIVERY_FAILED,
                        "Не вдалося записати в буфер. Текст збережено у вікні Soniox.",
                        True,
                    )
                    result = replace(result, status=LiveStatus.ERROR, error=error)

            with self._lock:
                self._live_snapshot = result
                self._live_stop = None
                self._recording_started_at = None
                if self._state_machine.snapshot().state is ApplicationState.SHUTTING_DOWN:
                    return
                if result.error is not None:
                    self._fail_locked(result.error)
                elif (
                    self._transition(ApplicationState.IDLE) and result.status is LiveStatus.COMPLETE
                ):
                    if delivery is not None and self._paste_delivered(delivery, enabled=True):
                        self._live_snapshot = replace(result, pasted=True)
                    self._record_diagnostic(
                        DiagnosticEventName.DICTATION_COMPLETE,
                        DiagnosticOutcome.SUCCESS,
                    )
                self._operation_id = None

        self._live_thread = Thread(target=run, name="wisper-soniox")
        try:
            self._live_thread.start()
        except RuntimeError:
            self._live_thread = None
            self._live_stop = None
            error = AppError(ErrorCode.UNEXPECTED, "Не вдалося запустити режим Soniox.", True)
            self._live_snapshot = LiveSnapshot(LiveStatus.ERROR, error=error)
            self._fail_locked(error)

    def _join_live(self) -> None:
        with self._lock:
            if self._live_stop is not None:
                self._state_machine.handle_intent(ApplicationIntent.SHUTDOWN)
                self._live_stop.set()
            thread = self._live_thread
        if thread is not None:
            thread.join()

    def _open_audio(self) -> None:
        try:
            resolution = self._microphone_catalog.resolve(self._recording_settings)
            if resolution.status is not ResolutionStatus.RESOLVED or resolution.device is None:
                self._fail(
                    AppError(
                        ErrorCode.NO_DEVICE,
                        "Не вдалося знайти вибраний мікрофон.",
                        True,
                    )
                )
                return
            self._audio_session.start(
                resolution.device,
                max_duration_seconds=self._recording_settings.max_recording_seconds,
            )
            self._recording_started_at = self._clock()
            self._transition(ApplicationState.RECORDING)
        except AudioSessionError:
            self._fail(AppError(ErrorCode.STREAM_ERROR, "Не вдалося запустити мікрофон.", True))
        except Exception:
            self._fail(AppError(ErrorCode.UNEXPECTED, "Не вдалося почати запис.", True))

    def _finish_dictation(self) -> None:
        try:
            audio = self._audio_session.stop()
            self._recording_started_at = None
            settings = self._recording_settings
            if not self._transition(ApplicationState.VALIDATING_AUDIO):
                return
            validation = validate_audio(audio)
            if validation.category is not AudioCategory.VALID_AUDIO:
                self._fail(_audio_error(validation.category))
                return

            if not self._transition(ApplicationState.TRANSCRIBING):
                return
            transcription = self._transcription.transcribe(
                audio,
                model=settings.transcription_model,
                language=settings.input_language,
                provider=settings.transcription_provider,
            )
            if not transcription.succeeded or transcription.text is None:
                self._fail(
                    _transcription_error(transcription.failure, settings.transcription_provider)
                )
                return

            final_text = transcription.text
            processing_fallback = False
            mode = processing_mode(
                settings.input_language,
                settings.output_language,
                settings.safe_formatting,
            )
            if mode is not None:
                if not self._transition(ApplicationState.FORMATTING_OR_TRANSLATING):
                    return
                processed = self._text_processing.process(
                    transcription.text,
                    model=settings.text_model,
                    input_language=settings.input_language,
                    output_language=settings.output_language,
                    safe_formatting=settings.safe_formatting,
                )
                final_text = processed.text
                processing_fallback = processed.used_fallback
                self._record_diagnostic(
                    DiagnosticEventName.TEXT_PROCESSING,
                    (
                        DiagnosticOutcome.FALLBACK
                        if processed.used_fallback
                        else DiagnosticOutcome.SUCCESS
                    ),
                    failure=processed.failure.value if processed.failure else None,
                    attempts=processed.attempts,
                    validation_failure=(
                        processed.validation_failure.value if processed.validation_failure else None
                    ),
                )

            if not self._transition(ApplicationState.DELIVERING_TEXT):
                return
            delivery = self._clipboard_delivery.deliver(final_text)
            if not delivery.verified:
                self._fail(
                    AppError(ErrorCode.DELIVERY_FAILED, "Не вдалося перевірити буфер обміну.", True)
                )
                return

            # Keep the finished operation's focus and ID until delivery is fully committed.
            translation_failed = processing_fallback and mode is TextProcessingMode.TRANSLATE
            with self._lock:
                if not self._transition(ApplicationState.IDLE):
                    return
                if translation_failed:
                    # The clipboard preserves the original, but never insert the wrong language.
                    self._notice("notice.translation_fallback")
                else:
                    self._paste_delivered(delivery, enabled=settings.auto_paste)
                if processing_fallback and not translation_failed:
                    self._notice("notice.processing_fallback")
                self._record_diagnostic(
                    DiagnosticEventName.DICTATION_COMPLETE,
                    DiagnosticOutcome.FALLBACK
                    if processing_fallback
                    else DiagnosticOutcome.SUCCESS,
                )
                self._operation_id = None
        except AudioSessionError:
            self._fail(AppError(ErrorCode.STREAM_ERROR, "Не вдалося завершити запис.", True))
        except Exception:
            self._fail(AppError(ErrorCode.UNEXPECTED, "Обробка диктування не вдалася.", True))

    def _paste_delivered(self, delivery: ClipboardDeliveryResult, *, enabled: bool) -> bool:
        paste_result = self._auto_paste.try_paste(
            enabled=enabled,
            clipboard_delivery=delivery,
            recording_context=self._recording_context,
            application_state=ApplicationState.IDLE,
        )
        if enabled and not paste_result.pasted:
            self._notice(_auto_paste_notice(paste_result.status))
        return paste_result.pasted

    def _finish_shutdown(self) -> None:
        self._join_live()
        with suppress(AudioSessionError):
            self._audio_session.stop()
        self._transition(ApplicationState.TERMINATED)

    def _transition(self, target: ApplicationState) -> bool:
        with self._lock:
            result = self._state_machine.transition_to(target)
            if result.accepted:
                self._emit_locked()
            return result.accepted

    def _fail(self, error: AppError) -> None:
        with self._lock:
            self._fail_locked(error)

    def _fail_locked(self, error: AppError) -> None:
        self._record_diagnostic(
            DiagnosticEventName.DICTATION_FAILURE,
            DiagnosticOutcome.FAILED,
            failure=error.code.value,
        )
        self._state_machine.fail(error)
        self._emit_locked()

    def _emit_locked(self) -> None:
        snapshot = self._state_machine.snapshot()
        self._ui_dispatcher(lambda: self._state_listener(snapshot))

    def _notice(self, message: str) -> None:
        self._ui_dispatcher(lambda: self._notice_listener(message))

    def _record_diagnostic(
        self,
        name: DiagnosticEventName,
        outcome: DiagnosticOutcome,
        *,
        failure: str | None = None,
        attempts: int | None = None,
        validation_failure: str | None = None,
    ) -> None:
        operation_id = self._operation_id or uuid4().hex
        live = self._recording_settings.transcription_provider is TranscriptionProvider.SONIOX_LIVE
        saved = self._diagnostic_journal.record(
            DiagnosticEvent(
                operation_id=operation_id,
                name=name,
                outcome=outcome,
                input_language=(
                    "uk"
                    if live
                    else (
                        self._recording_settings.input_language.value
                        if self._recording_settings.input_language is not None
                        else None
                    )
                ),
                output_language=(
                    self._recording_settings.output_language.value
                    if not live and self._recording_settings.output_language is not None
                    else None
                ),
                failure=failure,
                attempts=attempts,
                validation_failure=validation_failure,
            )
        )
        if not saved and not self._journal_warning_sent:
            self._journal_warning_sent = True
            self._notice("notice.diagnostics_unavailable")


def _audio_error(category: AudioCategory) -> AppError:
    mapping = {
        AudioCategory.NO_AUDIO_FRAMES: (ErrorCode.NO_AUDIO_FRAMES, "Мікрофон не передав звук."),
        AudioCategory.TOO_SHORT: (ErrorCode.TOO_SHORT, "Запис надто короткий."),
        AudioCategory.WEAK_SIGNAL: (ErrorCode.WEAK_SIGNAL, "Сигнал мікрофона надто слабкий."),
        AudioCategory.CLIPPED_SIGNAL: (
            ErrorCode.CLIPPED_SIGNAL,
            "Сигнал мікрофона перевантажений.",
        ),
    }
    code, message = mapping.get(category, (ErrorCode.UNEXPECTED, "Аудіо не пройшло перевірку."))
    return AppError(code, message, True)


def _transcription_error(
    failure: TranscriptionFailureCode | None,
    provider: TranscriptionProvider = TranscriptionProvider.GROQ,
) -> AppError:
    if provider is TranscriptionProvider.ASSEMBLYAI:
        messages: dict[TranscriptionFailureCode | None, str] = {
            TranscriptionFailureCode.MISSING_API_KEY: (
                "Для AssemblyAI додайте ключ у Налаштування → Ключі API."
            ),
            TranscriptionFailureCode.AUTHENTICATION: (
                "AssemblyAI відхилив API key. Перевірте збережений ключ."
            ),
            TranscriptionFailureCode.PERMISSION_DENIED: (
                "AssemblyAI: перевірте доступ ключа до розпізнавання аудіо."
            ),
            TranscriptionFailureCode.RATE_LIMITED: (
                "AssemblyAI: перевірте квоту та баланс або повторіть пізніше."
            ),
            TranscriptionFailureCode.TIMEOUT: (
                "AssemblyAI не відповів вчасно. Перевірте з’єднання та повторіть запис."
            ),
        }
        permission_failures = {
            TranscriptionFailureCode.MISSING_API_KEY,
            TranscriptionFailureCode.AUTHENTICATION,
            TranscriptionFailureCode.PERMISSION_DENIED,
        }
        return AppError(
            ErrorCode.PERMISSION_DENIED
            if failure in permission_failures
            else ErrorCode.PROVIDER_UNAVAILABLE,
            messages.get(
                failure, "AssemblyAI не розпізнав аудіо або сервіс недоступний. Спробуйте знову."
            ),
            True,
        )
    if provider is TranscriptionProvider.ELEVENLABS:
        if failure is TranscriptionFailureCode.MISSING_API_KEY:
            message = "Для ElevenLabs додайте ключ у Налаштування → Ключі API."
        elif failure is TranscriptionFailureCode.PERMISSION_DENIED:
            message = "ElevenLabs: ключу потрібен дозвіл Speech to Text (speech_to_text)."
        elif failure is TranscriptionFailureCode.AUTHENTICATION:
            message = "ElevenLabs відхилив API key. Перевірте збережений ключ."
        elif failure is TranscriptionFailureCode.RATE_LIMITED:
            message = "ElevenLabs: досягнуто ліміту. Перевірте квоту або повторіть пізніше."
        elif failure is TranscriptionFailureCode.TIMEOUT:
            message = "ElevenLabs не відповів вчасно. Перевірте з’єднання та повторіть запис."
        else:
            message = "ElevenLabs не розпізнав аудіо або сервіс недоступний. Спробуйте знову."
        code = (
            ErrorCode.PERMISSION_DENIED
            if failure
            in {
                TranscriptionFailureCode.MISSING_API_KEY,
                TranscriptionFailureCode.PERMISSION_DENIED,
                TranscriptionFailureCode.AUTHENTICATION,
            }
            else ErrorCode.PROVIDER_UNAVAILABLE
        )
        return AppError(code, message, True)
    if failure is TranscriptionFailureCode.MISSING_API_KEY:
        return AppError(
            ErrorCode.PERMISSION_DENIED,
            "Для Groq додайте ключ у Налаштування → Ключі API.",
            True,
        )
    if failure in {
        TranscriptionFailureCode.AUTHENTICATION,
        TranscriptionFailureCode.PERMISSION_DENIED,
    }:
        return AppError(ErrorCode.PERMISSION_DENIED, "Groq відхилив API-ключ.", True)
    return AppError(ErrorCode.PROVIDER_UNAVAILABLE, "Groq зараз недоступний.", True)


def _auto_paste_notice(status: AutoPasteStatus) -> str:
    if status is AutoPasteStatus.TARGET_CHANGED:
        return "notice.paste.target_changed"
    if status is AutoPasteStatus.WISPER_HAS_FOCUS:
        return "notice.paste.wisper_focus"
    if status is AutoPasteStatus.INPUT_REJECTED:
        return "notice.paste.input_rejected"
    return "notice.paste.target_unavailable"
