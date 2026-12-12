import os
from time import monotonic

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit, QMessageBox, QPushButton
from test_provider_credentials import ENV_NAMES, TARGETS, FakeCredentialStore

from wispernext.infrastructure.config import InterfaceLanguage, TranscriptionProvider
from wispernext.infrastructure.provider_credentials import ProviderCredentials
from wispernext.ui.provider_keys_dialog import ProviderKeysDialog


def wait_for(predicate) -> None:
    deadline = monotonic() + 2
    while monotonic() < deadline:
        if predicate():
            return
        QTest.qWait(5)
    pytest.fail("Credential dialog did not reach the expected state")


@pytest.mark.parametrize("provider", list(TranscriptionProvider))
def test_masked_key_controls_save_replace_and_confirm_delete(provider, monkeypatch) -> None:
    app = QApplication.instance() or QApplication([])
    store = FakeCredentialStore()
    credentials = ProviderCredentials(store, {ENV_NAMES[provider]: "env-fixture"})
    dialog = ProviderKeysDialog(credentials, provider, InterfaceLanguage.ENGLISH)
    dialog.show()
    picker = dialog.findChild(QComboBox, "key_provider")
    key = dialog.findChild(QLineEdit, "key_input")
    status = dialog.findChild(QLabel, "key_status")
    save = dialog.findChild(QPushButton, "key_save")
    delete = dialog.findChild(QPushButton, "key_delete")
    assert app.instance() is app
    assert picker.count() == 4 and picker.currentData() == provider.value
    assert key.echoMode() is QLineEdit.EchoMode.Password
    wait_for(lambda: "External key is active" in status.text())
    assert key.text() == "" and not delete.isEnabled()

    key.setText("dummy-original")
    assert key.displayText() != key.text()
    save.click()
    wait_for(lambda: "Key saved" in status.text())
    assert store.records == {TARGETS[provider]: b"dummy-original"}
    assert save.text() == "Replace key" and key.text() == ""

    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    key.setText("dummy-replacement")
    save.click()
    assert store.records == {TARGETS[provider]: b"dummy-original"}
    delete.click()
    assert store.records == {TARGETS[provider]: b"dummy-original"}

    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    save.click()
    wait_for(
        lambda: key.isEnabled() and store.records.get(TARGETS[provider]) == b"dummy-replacement"
    )
    assert key.text() == "" and "dummy-replacement" not in status.text()
    delete.click()
    wait_for(lambda: "External key is active" in status.text())
    assert store.records == {}
    assert not delete.isEnabled()
    dialog.close()
