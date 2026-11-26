import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtWidgets import QApplication

from wispernext.domain import AppError, ApplicationState, ErrorCode, StateSnapshot
from wispernext.infrastructure.config import InterfaceLanguage
from wispernext.ui.floating_button import (
    ButtonRecoveryReason,
    ButtonVisualState,
    FloatingMicrophoneButton,
    visual_state,
)


class FakeNativeWindow:
    def __init__(self, *, visible: bool = True, topmost: bool = True) -> None:
        self.visible = visible
        self.topmost = topmost
        self.apply_count = 0
        self.minimized = False
        self.obscured = False

    def apply_required_state(self, _window_handle: int) -> None:
        self.apply_count += 1
        self.visible = True
        self.topmost = True
        self.minimized = False
        self.obscured = False

    def is_topmost(self, _window_handle: int) -> bool:
        return self.topmost

    def is_visible(self, _window_handle: int) -> bool:
        return self.visible

    def is_minimized(self, _window_handle: int) -> bool:
        return self.minimized

    def is_obscured(self, _window_handle: int) -> bool:
        return self.obscured


def application() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_provider_error_keeps_actionable_notice_until_next_recording() -> None:
    application()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None, position_callback=lambda x, y: None
    )
    error = AppError(ErrorCode.PERMISSION_DENIED, "ElevenLabs: Speech to Text", True)
    button.render_snapshot(StateSnapshot(ApplicationState.RECOVERABLE_ERROR, 2, error))
    assert button.toolTip() == error.user_message
    assert button.accessibleDescription() == error.user_message
    button.render_snapshot(StateSnapshot(ApplicationState.IDLE, 3, error))
    assert button.toolTip() == error.user_message
    button.render_snapshot(StateSnapshot(ApplicationState.OPENING_AUDIO, 4, error))
    assert button.toolTip() != error.user_message


def test_every_application_state_maps_to_an_explicit_visual_shape() -> None:
    assert {visual_state(state) for state in ApplicationState} == set(ButtonVisualState)
    assert visual_state(ApplicationState.IDLE) is ButtonVisualState.READY
    assert visual_state(ApplicationState.RECORDING) is ButtonVisualState.RECORDING
    assert visual_state(ApplicationState.TRANSCRIBING) is ButtonVisualState.PROCESSING
    assert visual_state(ApplicationState.RECOVERABLE_ERROR) is ButtonVisualState.ERROR


def test_widget_is_accessible_non_focusable_and_always_on_top() -> None:
    application()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None,
        position_callback=lambda x, y: None,
        interface_language=InterfaceLanguage.UKRAINIAN,
    )

    flags = button.windowFlags()

    assert flags & Qt.WindowType.WindowDoesNotAcceptFocus
    assert flags & Qt.WindowType.WindowStaysOnTopHint
    assert button.focusPolicy() is Qt.FocusPolicy.NoFocus
    assert button.accessibleName()
    assert button.accessibleDescription()
    assert button.width() == 64
    assert button.height() == 64


def test_rendering_snapshot_updates_accessible_state_without_owning_domain_state() -> None:
    application()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None,
        position_callback=lambda x, y: None,
        interface_language=InterfaceLanguage.UKRAINIAN,
    )

    button.render_snapshot(StateSnapshot(ApplicationState.RECORDING, 2, None))

    assert "зупинити" in button.accessibleDescription().casefold()
    assert button.isEnabled()


def test_right_click_opens_settings_without_toggling_recording() -> None:
    app = application()
    events: list[str] = []
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: events.append("toggle"),
        position_callback=lambda x, y: None,
        settings_callback=lambda: events.append("settings"),
    )
    event = QContextMenuEvent(
        QContextMenuEvent.Reason.Mouse,
        QPoint(16, 16),
        QPoint(16, 16),
    )

    app.sendEvent(button, event)

    assert events == ["settings"]
    assert event.isAccepted()


def test_watchdog_recovery_is_idle_while_visible_and_topmost() -> None:
    app = application()
    native_window = FakeNativeWindow()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None,
        position_callback=lambda x, y: None,
        native_window=native_window,
    )
    button.place(None, None)
    button.show()
    app.processEvents()
    initial_apply_count = native_window.apply_count

    assert button.recover_visibility() is None
    assert native_window.apply_count == initial_apply_count


def test_watchdog_restores_a_demoted_button_without_activating_it() -> None:
    app = application()
    native_window = FakeNativeWindow()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None,
        position_callback=lambda x, y: None,
        native_window=native_window,
    )
    button.place(None, None)
    button.show()
    app.processEvents()
    native_window.topmost = False

    result = button.recover_visibility()

    assert result is not None
    assert result.reason is ButtonRecoveryReason.NOT_TOPMOST
    assert result.succeeded
    assert native_window.topmost


def test_watchdog_restores_a_button_hidden_only_at_the_native_layer() -> None:
    app = application()
    native_window = FakeNativeWindow()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None,
        position_callback=lambda x, y: None,
        native_window=native_window,
    )
    button.place(None, None)
    button.show()
    app.processEvents()
    native_window.visible = False

    result = button.recover_visibility()

    assert result is not None
    assert result.reason is ButtonRecoveryReason.HIDDEN
    assert result.succeeded
    assert native_window.visible


def test_manual_recovery_reshows_the_button_even_when_state_looks_valid() -> None:
    app = application()
    native_window = FakeNativeWindow()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None,
        position_callback=lambda x, y: None,
        native_window=native_window,
    )
    button.place(None, None)
    button.show()
    app.processEvents()
    initial_apply_count = native_window.apply_count

    result = button.recover_visibility(ButtonRecoveryReason.MANUAL)

    assert result is not None
    assert result.reason is ButtonRecoveryReason.MANUAL
    assert result.succeeded
    assert native_window.apply_count > initial_apply_count


def test_visible_topmost_button_is_recovered_when_another_window_covers_it() -> None:
    app = application()
    native = FakeNativeWindow()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None, position_callback=lambda x, y: None, native_window=native
    )
    button.place(None, None)
    button.show()
    app.processEvents()
    native.obscured = True

    result = button.recover_visibility()

    assert result is not None and result.succeeded
    assert result.reason is ButtonRecoveryReason.OBSCURED
    assert not native.obscured
    button.close()


def test_native_minimization_is_recovered_even_without_a_qt_state_change() -> None:
    app = application()
    native = FakeNativeWindow()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None, position_callback=lambda x, y: None, native_window=native
    )
    button.place(None, None)
    button.show()
    app.processEvents()
    native.minimized = True

    result = button.recover_visibility()

    assert result is not None and result.succeeded
    assert result.reason is ButtonRecoveryReason.MINIMIZED
    assert not native.minimized
    button.close()


def test_translation_warning_persists_until_a_new_recording() -> None:
    application()
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None, position_callback=lambda x, y: None
    )
    button.show_notice("Translation failed; original in clipboard.", persistent=True)
    button.render_snapshot(StateSnapshot(ApplicationState.IDLE, 1, None))
    assert "original in clipboard" in button.toolTip()
    button.render_snapshot(StateSnapshot(ApplicationState.OPENING_AUDIO, 2, None))
    assert "original in clipboard" not in button.toolTip()
