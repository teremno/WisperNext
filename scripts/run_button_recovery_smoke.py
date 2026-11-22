"""Check native occlusion/minimization recovery using only disposable windows.

Makes no audio, clipboard, credential, or network requests. Run on an interactive
Windows desktop; offscreen Qt cannot verify hit testing or focus preservation.
"""

import ctypes
import json
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QWidget

from wispernext.platform.windows.floating_window import WindowsFloatingWindowAdapter
from wispernext.ui.floating_button import ButtonRecoveryReason, FloatingMicrophoneButton


def main() -> int:
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    native = WindowsFloatingWindowAdapter()
    user32 = ctypes.WinDLL("User32.dll", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    original_foreground = user32.GetForegroundWindow()
    results: dict[str, bool] = {}
    button = FloatingMicrophoneButton(
        toggle_callback=lambda: None, position_callback=lambda x, y: None
    )
    button.place(None, None)
    button.show()
    blocker = QWidget(None, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
    blocker.setWindowTitle("WisperNext disposable recovery test")
    blocker.setGeometry(button.x() - 20, button.y() - 20, 120, 120)

    def cover() -> None:
        blocker.show()
        blocker.raise_()
        QTimer.singleShot(200, check_occlusion)

    def check_occlusion() -> None:
        handle = int(button.winId())
        results["topmost_flag_still_set"] = native.is_topmost(handle)
        results["occlusion_detected"] = native.is_obscured(handle)
        before = user32.GetForegroundWindow()
        result = button.recover_visibility()
        results["occlusion_recovered"] = bool(
            result and result.reason is ButtonRecoveryReason.OBSCURED and result.succeeded
        )
        results["occlusion_focus_preserved"] = before == user32.GetForegroundWindow()
        blocker.hide()
        user32.ShowWindow(handle, 7)  # SW_SHOWMINNOACTIVE
        QTimer.singleShot(200, check_minimized)

    def check_minimized() -> None:
        results["native_minimization_detected"] = native.is_minimized(int(button.winId()))
        before = user32.GetForegroundWindow()
        result = button.recover_visibility()
        results["minimization_recovered"] = bool(result and result.succeeded)
        results["minimization_focus_preserved"] = before == user32.GetForegroundWindow()
        button.hide()
        result = button.recover_visibility()
        results["hidden_recovered"] = bool(result and result.succeeded)
        app.quit()

    QTimer.singleShot(200, cover)
    QTimer.singleShot(3000, app.quit)
    try:
        app.exec()
    finally:
        blocker.close()
        button.close()
        if original_foreground:
            user32.SetForegroundWindow(original_foreground)
    passed = len(results) == 8 and all(results.values())
    print(json.dumps({"passed": passed, "checks": results}))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
