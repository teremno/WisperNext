"""Non-activating transcript window with an explicit copy action."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget

from wispernext.application.live_dictation import LiveSnapshot, LiveStatus
from wispernext.infrastructure.config import InterfaceLanguage
from wispernext.ui.i18n import tr


class LiveTranscriptWindow(QWidget):
    """Show the confirmed prefix and revisable tail without moving keyboard focus."""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setObjectName("live_transcript")
        self.resize(500, 220)
        self._status = QLabel()
        self._status.setObjectName("live_status")
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setWordWrap(True)
        self._text = QTextEdit()
        self._text.setObjectName("live_text")
        self._text.setReadOnly(True)
        self._text.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        font = QFont(self._text.font())
        font.setPointSize(max(13, font.pointSize()))
        self._text.setFont(font)
        self._copy = QPushButton()
        self._copy.setObjectName("live_copy")
        self._copy.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._copy.clicked.connect(self._copy_confirmed)
        layout = QVBoxLayout(self)
        layout.addWidget(self._status)
        layout.addWidget(self._text, 1)
        layout.addWidget(self._copy, 0, Qt.AlignmentFlag.AlignRight)
        self._generation = 0
        self._previous: LiveSnapshot | None = None
        self._language: InterfaceLanguage | None = None
        self._confirmed = ""
        self._confirmed_position = 0

    def render_snapshot(
        self,
        generation: int,
        view: LiveSnapshot,
        language: InterfaceLanguage,
        anchor: QWidget,
    ) -> None:
        new_session = generation != self._generation
        if not new_session and view == self._previous and language is self._language:
            return
        self._generation = generation
        self._previous = view
        self._language = language
        if view.pasted:
            self.hide()
            return
        self.setWindowTitle(tr(language, "live.title"))
        self._text.setAccessibleName(tr(language, "live.title"))
        self._copy.setText(tr(language, "live.copy"))
        self._status.setText(
            view.error.user_message if view.error else tr(language, f"live.{view.status.value}")
        )
        self._copy.setEnabled(
            bool(view.confirmed.strip()) and view.status in {LiveStatus.COMPLETE, LiveStatus.ERROR}
        )
        self._render_text(view, new_session)
        if new_session:
            screen = anchor.screen().availableGeometry()
            self.resize(min(self.width(), screen.width()), min(self.height(), screen.height()))
            x = max(screen.left(), min(anchor.x(), screen.right() - self.width() + 1))
            above = anchor.y() - self.height() - 12
            y = above if above >= screen.top() else anchor.geometry().bottom() + 12
            self.move(x, min(y, screen.bottom() - self.height() + 1))
            self.show()

    def _render_text(self, view: LiveSnapshot, reset: bool) -> None:
        if reset:
            self._text.clear()
            self._confirmed = ""
            self._confirmed_position = 0
        cursor = self._text.textCursor()
        cursor.setPosition(self._confirmed_position)
        cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        confirmed_format = QTextCharFormat()
        confirmed_format.setFontItalic(False)
        cursor.insertText(view.confirmed[len(self._confirmed) :], confirmed_format)
        self._confirmed = view.confirmed
        self._confirmed_position = cursor.position()
        pending_format = QTextCharFormat()
        pending_format.setFontItalic(True)
        cursor.insertText(view.pending, pending_format)
        self._text.setTextCursor(cursor)
        self._text.ensureCursorVisible()

    def _copy_confirmed(self) -> None:
        if self._copy.isEnabled():
            QApplication.clipboard().setText(self._confirmed)
