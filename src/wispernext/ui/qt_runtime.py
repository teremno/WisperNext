"""PySide6 runtime composition for the Windows floating control."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from contextlib import suppress
from typing import override
from uuid import uuid4

from PySide6.QtCore import (
    QAbstractNativeEventFilter,
    QByteArray,
    QLocale,
    QObject,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QScreen
from PySide6.QtWidgets import QApplication

from wispernext.application import (
    DiagnosticEvent,
    DiagnosticEventName,
    DiagnosticOutcome,
    DiagnosticReason,
    DictationController,
)
from wispernext.application.live_dictation import LiveStatus
from wispernext.audio.session import AudioSessionError
from wispernext.bootstrap import build_application_services
from wispernext.domain import ApplicationState, StateSnapshot, parse_hotkey
from wispernext.infrastructure.config import Settings, TranscriptionProvider
from wispernext.platform.windows.hotkeys import (
    HotkeyRegistrationError,
    WindowsGlobalHotkey,
    is_registered_hotkey_message,
)
from wispernext.platform.windows.single_instance import WindowsSingleInstance
from wispernext.ui.floating_button import ButtonRecoveryReason, FloatingMicrophoneButton
from wispernext.ui.hotkey_settings import save_with_hotkey
from wispernext.ui.i18n import resolve_interface_language, tr
from wispernext.ui.live_transcript import LiveTranscriptWindow
from wispernext.ui.settings_dialog import SettingsDialog
from wispernext.ui.tray import WisperTrayIcon


class UiDispatcher(QObject):
    """Marshal plain Python callbacks from the worker onto the Qt UI thread."""

    dispatched = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.dispatched.connect(self._run, Qt.ConnectionType.QueuedConnection)

    def dispatch(self, callback: Callable[[], None]) -> None:
        self.dispatched.emit(callback)

    @staticmethod
    def _run(callback: Callable[[], None]) -> None:
        callback()


class HotkeyEventFilter(QAbstractNativeEventFilter):
    """Translate only Wisper's registered WM_HOTKEY into the shared toggle intent."""

    def __init__(self, callback: Callable[[], None]) -> None:
        super().__init__()
        self._callback = callback

    @override
    def nativeEventFilter(
        self,
        event_type: QByteArray | bytes | bytearray | memoryview[int],
        message: int,
    ) -> bool:
        event_name = event_type.data() if isinstance(event_type, QByteArray) else bytes(event_type)
        if event_name in {b"windows_dispatcher_MSG", b"windows_generic_MSG"} and (
            is_registered_hotkey_message(int(message))
        ):
            self._callback()
            return True
        return False


def run_desktop_application(
    arguments: Sequence[str] | None = None,
    *,
    exit_after_ms: int | None = None,
) -> int:
    """Run one Windows desktop instance until Qt requests shutdown."""
    instance = WindowsSingleInstance()
    if not instance.is_primary:
        return 0

    app = QApplication(list(arguments) if arguments is not None else sys.argv)
    app.setApplicationName("WisperNext")
    app.setQuitOnLastWindowClosed(False)
    services = build_application_services()
    settings = services.settings_store.load().settings
    active_language = [
        resolve_interface_language(settings.interface_language, QLocale.system().name())
    ]
    dispatcher = UiDispatcher()
    controller_holder: list[DictationController] = []
    settings_callback_holder: list[Callable[[], None]] = []
    notice_callback_holder: list[Callable[[str], None]] = []
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: controller_holder[0].toggle_recording(),
        position_callback=lambda x, y: controller_holder[0].save_button_position(x, y),
        settings_callback=lambda: settings_callback_holder[0](),
        interface_language=active_language[0],
    )
    controller = DictationController(
        state_machine=services.state_machine,
        microphone_catalog=services.microphone_catalog,
        audio_session=services.audio_session,
        transcription=services.transcription,
        text_processing=services.text_processing,
        clipboard_delivery=services.clipboard_delivery,
        auto_paste=services.auto_paste,
        focus_port=services.focus_port,
        settings_store=services.settings_store,
        initial_settings=settings,
        state_listener=lambda snapshot: _render_state(app, button, snapshot, tray.show_warning),
        notice_listener=lambda key: notice_callback_holder[0](key),
        ui_dispatcher=dispatcher.dispatch,
        diagnostic_journal=services.diagnostic_journal,
        live_dictation=services.live_dictation,
    )
    controller_holder.append(controller)
    settings_dialogs: list[SettingsDialog] = []
    button_recovery_enabled = [settings.launch_floating_button]

    reason_map = {
        ButtonRecoveryReason.MANUAL: DiagnosticReason.BUTTON_MANUAL,
        ButtonRecoveryReason.DISPLAY_CHANGED: DiagnosticReason.BUTTON_DISPLAY_CHANGED,
        ButtonRecoveryReason.HIDDEN: DiagnosticReason.BUTTON_HIDDEN,
        ButtonRecoveryReason.MINIMIZED: DiagnosticReason.BUTTON_MINIMIZED,
        ButtonRecoveryReason.OFF_SCREEN: DiagnosticReason.BUTTON_OFF_SCREEN,
        ButtonRecoveryReason.NOT_TOPMOST: DiagnosticReason.BUTTON_NOT_TOPMOST,
        ButtonRecoveryReason.NATIVE_STATE_ERROR: DiagnosticReason.BUTTON_NATIVE_STATE_ERROR,
        ButtonRecoveryReason.OBSCURED: DiagnosticReason.BUTTON_OBSCURED,
    }

    def recover_button(trigger: ButtonRecoveryReason | None = None) -> None:
        if not button_recovery_enabled[0] and trigger is not ButtonRecoveryReason.MANUAL:
            return
        result = button.recover_visibility(trigger)
        if result is None:
            return
        services.diagnostic_journal.record(
            DiagnosticEvent(
                operation_id=uuid4().hex,
                name=DiagnosticEventName.FLOATING_BUTTON_RECOVERY,
                outcome=(
                    DiagnosticOutcome.SUCCESS if result.succeeded else DiagnosticOutcome.FAILED
                ),
                failure=None if result.succeeded else "native_window_state",
                reason=reason_map[result.reason],
            )
        )

    def show_button() -> None:
        button_recovery_enabled[0] = True
        recover_button(ButtonRecoveryReason.MANUAL)

    def open_settings() -> None:
        if settings_dialogs and settings_dialogs[0].isVisible():
            settings_dialogs[0].raise_()
            settings_dialogs[0].activateWindow()
            return

        dialog: SettingsDialog

        def refresh() -> None:
            controller.request_microphones(
                dialog.load_microphones,
                lambda key: dialog.show_error(tr(active_language[0], key)),
            )

        def saved(updated: Settings) -> None:
            active_language[0] = resolve_interface_language(
                updated.interface_language, QLocale.system().name()
            )
            button.set_interface_language(active_language[0])
            tray.set_interface_language(active_language[0])
            button_recovery_enabled[0] = updated.launch_floating_button
            if updated.launch_floating_button:
                recover_button(ButtonRecoveryReason.MANUAL)
            else:
                button.hide()
            dialog.saved(updated)

        dialog = SettingsDialog(
            controller.current_settings(),
            interface_language=active_language[0],
            credentials=services.secret_provider,
            refresh_callback=refresh,
            save_callback=lambda updated: save_with_hotkey(
                updated,
                controller.current_settings(),
                hotkey,
                controller.update_settings,
                saved,
                lambda key: dialog.show_error(tr(active_language[0], key)),
            ),
        )
        settings_dialogs.append(dialog)
        dialog.destroyed.connect(lambda: settings_dialogs.clear())
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        dialog.start_refresh()

    settings_callback_holder.append(open_settings)

    tray = WisperTrayIcon(
        show_button_callback=show_button,
        settings_callback=open_settings,
        shutdown_callback=controller.shutdown,
        interface_language=active_language[0],
    )

    def show_notice(key: str) -> None:
        message = tr(active_language[0], key)
        button.show_notice(message, persistent=key == "notice.translation_fallback")
        tray.show_warning(message)

    notice_callback_holder.append(show_notice)

    hotkey = WindowsGlobalHotkey()
    event_filter = HotkeyEventFilter(controller.toggle_recording)
    app.installNativeEventFilter(event_filter)
    try:
        hotkey.register(parse_hotkey(settings.hotkey))
    except HotkeyRegistrationError:
        button.show_notice(tr(active_language[0], "notice.hotkey_unavailable"))

    button.place(settings.floating_button_x, settings.floating_button_y)
    if settings.launch_floating_button:
        button.show()
    tray.show()
    controller.start()

    recording_timer = QTimer(app)
    recording_timer.setInterval(250)
    recording_timer.timeout.connect(controller.stop_if_recording_expired)
    recording_timer.start()

    live_window: LiveTranscriptWindow | None = None

    def refresh_live_view() -> None:
        nonlocal live_window
        snapshot = controller.live_snapshot()
        if snapshot is None:
            return
        generation, view = snapshot
        if (
            view.status in {LiveStatus.COMPLETE, LiveStatus.CANCELLED, LiveStatus.ERROR}
            and controller.current_settings().transcription_provider
            is not TranscriptionProvider.SONIOX_LIVE
        ):
            if live_window is not None:
                live_window.hide()
            return
        if live_window is None:
            live_window = LiveTranscriptWindow()
        live_window.render_snapshot(generation, view, active_language[0], button)

    live_timer = QTimer(app)
    live_timer.setInterval(125)
    live_timer.timeout.connect(refresh_live_view)
    live_timer.start()

    recovery_timer = QTimer(app)
    recovery_timer.setInterval(1000)
    recovery_timer.timeout.connect(recover_button)
    recovery_timer.start()

    def schedule_display_recovery(*_args: object) -> None:
        QTimer.singleShot(
            250,
            lambda: recover_button(ButtonRecoveryReason.DISPLAY_CHANGED),
        )

    def watch_screen(screen: QScreen) -> None:
        screen.availableGeometryChanged.connect(schedule_display_recovery)
        screen.geometryChanged.connect(schedule_display_recovery)

    for current_screen in app.screens():
        watch_screen(current_screen)
    app.screenAdded.connect(watch_screen)
    app.screenAdded.connect(schedule_display_recovery)
    app.screenRemoved.connect(schedule_display_recovery)
    app.primaryScreenChanged.connect(schedule_display_recovery)
    if exit_after_ms is not None:
        QTimer.singleShot(exit_after_ms, app.quit)

    def cleanup() -> None:
        button_recovery_enabled[0] = False
        recovery_timer.stop()
        live_timer.stop()
        recording_timer.stop()
        hotkey.close()
        controller.close()
        with suppress(AudioSessionError):
            services.audio_session.stop()
        instance.close()

    app.aboutToQuit.connect(cleanup)
    return app.exec()


def _render_state(
    app: QApplication,
    button: FloatingMicrophoneButton,
    snapshot: StateSnapshot,
    show_warning: Callable[[str], None] | None = None,
) -> None:
    button.render_snapshot(snapshot)
    if (
        snapshot.state is ApplicationState.RECOVERABLE_ERROR
        and snapshot.last_error is not None
        and show_warning is not None
    ):
        show_warning(snapshot.last_error.user_message)
    if snapshot.state is ApplicationState.TERMINATED:
        app.quit()
