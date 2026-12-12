"""Keyboard-accessible provider key management using Windows Credential Manager."""

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from wispernext.infrastructure.config import InterfaceLanguage, TranscriptionProvider
from wispernext.infrastructure.provider_credentials import (
    CredentialStatus,
    LocalKey,
    ProviderCredentials,
)
from wispernext.infrastructure.secrets import SecretStorageError, SecretValue
from wispernext.ui.i18n import provider_options, tr


class ProviderKeysDialog(QDialog):
    """Edit one local provider key without ever reading it back into the editor."""

    _completed = Signal(object, str)

    def __init__(
        self,
        credentials: ProviderCredentials,
        provider: TranscriptionProvider,
        language: InterfaceLanguage,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._credentials = credentials
        self._language = language
        self._busy = False
        self._status: CredentialStatus | None = None
        self.setWindowTitle(self._text("keys.title"))
        self.setMinimumWidth(440)
        self.setObjectName("provider_keys")

        self._provider = QComboBox()
        self._provider.setObjectName("key_provider")
        for label, item in provider_options(language):
            self._provider.addItem(label, item.value)
        self._provider.setCurrentIndex(self._provider.findData(provider.value))

        self._key = QLineEdit()
        self._key.setObjectName("key_input")
        self._key.setEchoMode(QLineEdit.EchoMode.Password)
        self._key.setMaxLength(4096)
        self._key.setInputMethodHints(
            Qt.InputMethodHint.ImhHiddenText
            | Qt.InputMethodHint.ImhSensitiveData
            | Qt.InputMethodHint.ImhNoPredictiveText
        )
        self._message = QLabel()
        self._message.setObjectName("key_status")
        self._message.setAccessibleName(self._text("keys.status"))
        self._message.setTextFormat(Qt.TextFormat.PlainText)
        self._message.setWordWrap(True)

        self._buttons = QDialogButtonBox()
        self._save = self._buttons.addButton(
            self._text("keys.save"), QDialogButtonBox.ButtonRole.ActionRole
        )
        self._delete = self._buttons.addButton(
            self._text("keys.delete"), QDialogButtonBox.ButtonRole.ActionRole
        )
        self._close = self._buttons.addButton(
            self._text("keys.close"), QDialogButtonBox.ButtonRole.RejectRole
        )
        self._save.setObjectName("key_save")
        self._delete.setObjectName("key_delete")
        for button in (self._save, self._delete, self._close):
            button.setAutoDefault(False)

        fields = QFormLayout()
        self._add_field(fields, self._text("keys.provider"), self._provider)
        self._add_field(fields, self._text("keys.input"), self._key)
        layout = QVBoxLayout(self)
        layout.addLayout(fields)
        layout.addWidget(self._message)
        layout.addWidget(self._buttons)
        self.setTabOrder(self._provider, self._key)
        self.setTabOrder(self._key, self._save)
        self.setTabOrder(self._save, self._delete)
        self.setTabOrder(self._delete, self._close)
        self._provider.setFocus()

        self._completed.connect(self._display, Qt.ConnectionType.QueuedConnection)
        self._provider.currentIndexChanged.connect(self._refresh)
        self._key.textChanged.connect(self._update_actions)
        self._key.returnPressed.connect(self._save_clicked)
        self._save.clicked.connect(self._save_clicked)
        self._delete.clicked.connect(self._delete_clicked)
        self._buttons.rejected.connect(self.reject)
        self._refresh()

    @staticmethod
    def _add_field(form: QFormLayout, name: str, field: QWidget) -> None:
        label = QLabel(name)
        label.setBuddy(field)
        field.setAccessibleName(name)
        form.addRow(label, field)

    def _text(self, key: str, **values: object) -> str:
        return tr(self._language, key, **values)

    def _selected_provider(self) -> TranscriptionProvider:
        return TranscriptionProvider(self._provider.currentData())

    def _refresh(self) -> None:
        self._key.clear()
        self._status = None
        self._submit(partial(self._credentials.status, self._selected_provider()))

    def _update_actions(self) -> None:
        status = self._status
        local_exists = status is not None and status.local is not LocalKey.MISSING
        self._save.setText(self._text("keys.replace" if local_exists else "keys.save"))
        self._provider.setEnabled(not self._busy)
        self._key.setEnabled(not self._busy and status is not None)
        self._save.setEnabled(
            not self._busy and status is not None and bool(self._key.text().strip())
        )
        self._delete.setEnabled(not self._busy and local_exists)
        self._close.setEnabled(not self._busy)

    def _save_clicked(self) -> None:
        status = self._status
        if status is None or not self._save.isEnabled():
            return
        if status.local is not LocalKey.MISSING and not self._confirm("keys.confirm_replace"):
            return
        key = SecretValue(self._key.text())
        self._key.clear()
        self._submit(partial(self._credentials.save, self._selected_provider(), key))

    def _delete_clicked(self) -> None:
        if not self._delete.isEnabled() or not self._confirm("keys.confirm_delete"):
            return
        self._key.clear()
        self._submit(partial(self._credentials.delete, self._selected_provider()))

    def _confirm(self, key: str) -> bool:
        return (
            QMessageBox.question(
                self,
                self.windowTitle(),
                self._text(key, provider=self._provider.currentText()),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        )

    def _submit(self, operation: Callable[[], CredentialStatus]) -> None:
        self._busy = True
        self._message.setText(self._text("keys.loading"))
        self._update_actions()

        previous = self._status

        def run() -> None:
            status: CredentialStatus | None
            try:
                status, error = operation(), ""
            except ValueError:
                status, error = previous, "keys.invalid_input"
            except SecretStorageError:
                status, error = None, "keys.storage_error"
            self._completed.emit(status, error)

        QThreadPool.globalInstance().start(run)

    def _display(self, status: CredentialStatus | None, error: str) -> None:
        self._busy = False
        self._status = status
        messages = [self._text(error)] if error else []
        if status is not None:
            messages.append(self._text(f"keys.local_{status.local.value}"))
            if status.environment_variable:
                env_key = (
                    "keys.env_active" if status.local is LocalKey.MISSING else "keys.env_available"
                )
                messages.append(self._text(env_key, name=status.environment_variable))
        self._message.setText("\n".join(messages))
        self._update_actions()
        focused = self.focusWidget()
        if focused is None or not focused.isEnabled():
            self._provider.setFocus()

    def reject(self) -> None:
        if not self._busy:
            self._key.clear()
            super().reject()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._busy:
            event.ignore()
        else:
            super().closeEvent(event)
