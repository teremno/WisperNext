"""Centralized interface localization and Windows-locale resolution."""

from collections.abc import Mapping
from typing import Final

from wispernext.infrastructure.config import InterfaceLanguage, LanguageCode, TranscriptionProvider

SUPPORTED_INTERFACE_LANGUAGES: Final = tuple(InterfaceLanguage)
CONTENT_LANGUAGE_ORDER: Final = tuple(LanguageCode)

_NATIVE_INTERFACE_NAMES: Final[Mapping[InterfaceLanguage, str]] = {
    InterfaceLanguage.ENGLISH: "English",
    InterfaceLanguage.UKRAINIAN: "Українська",
    InterfaceLanguage.RUSSIAN: "Русский",
}

_ENGLISH: Final[dict[str, str]] = {
    "settings.window_title": "WisperNext Settings",
    "settings.title": "SETTINGS",
    "settings.subtitle": "Core dictation options. Windows settings are never changed.",
    "settings.interface_group": "INTERFACE",
    "settings.interface_language": "Interface language:",
    "settings.system_default": "System default (English if unsupported)",
    "settings.microphone_group": "MICROPHONE",
    "settings.microphone_source": "Source:",
    "settings.microphone_accessible": "Microphone selection",
    "settings.microphone_default": "Windows default microphone",
    "settings.refresh": "Refresh list",
    "settings.refresh_accessible": "Refresh microphone list",
    "settings.language_group": "LANGUAGE AND TEXT",
    "settings.transcription_provider": "Speech recognition:",
    "keys.title": "API keys",
    "keys.provider": "Provider",
    "keys.input": "New API key",
    "keys.status": "API key status",
    "keys.save": "Save key",
    "keys.replace": "Replace key",
    "keys.delete": "Delete local key",
    "keys.close": "Close",
    "keys.loading": "Checking Windows Credential Manager…",
    "keys.local_saved": "Key saved in Windows Credential Manager.",
    "keys.local_missing": "No local key saved.",
    "keys.local_invalid": "The local key is unreadable. Replace or delete it.",
    "keys.env_active": "External key is active via {name}.",
    "keys.env_available": ("External key is available via {name} if you remove the local record."),
    "keys.confirm_replace": "Replace the local key for {provider}?",
    "keys.confirm_delete": (
        "Remove the local key for {provider} from this Windows account? Any external key "
        "stays available."
    ),
    "keys.invalid_input": "Paste a non-empty API key without spaces inside it.",
    "keys.storage_error": (
        "Windows Credential Manager could not complete the request. Reopen this window to retry."
    ),
    "live.title": "Soniox • Ukrainian live",
    "live.copy": "Copy text",
    "live.connecting": "Connecting to Soniox…",
    "live.recording": "Recording. Tentative words appear in italics.",
    "live.finalizing": "Stopping. Waiting for the final words…",
    "live.complete": "Recording complete.",
    "live.cancelled": "Recording stopped before connecting.",
    "live.help": (
        "Soniox streams Ukrainian dictation to its paid API. Enable automatic paste to insert "
        "the final text after Stop."
    ),
    "settings.transcription_help": (
        "Audio goes to the selected provider. Formatting and translation use Groq. "
        "AssemblyAI and ElevenLabs require separate API keys and may charge for audio."
    ),
    "notice.microphones_recording": "Stop recording before refreshing the microphone list.",
    "settings.input_language": "I speak:",
    "settings.output_language": "Final text:",
    "settings.input_accessible": "Spoken language",
    "settings.output_accessible": "Final text language",
    "settings.input_auto": "Detect automatically",
    "settings.output_same": "Same as spoken language",
    "settings.safe_formatting": "Add safe punctuation and paragraphs",
    "settings.behavior_group": "BEHAVIOR",
    "settings.hotkey": "Recording shortcut:",
    "settings.hotkey_help": (
        "Choose a key or type a combination, such as F9 or Ctrl+Alt+R. Applies when saved."
    ),
    "settings.hotkey_invalid": (
        "Use a supported shortcut, such as F9 or Ctrl+Alt+R. Letters and digits need a modifier."
    ),
    "notice.hotkey_restore_failed": (
        "Could not restore the recording shortcut. Use the microphone "
        "button and choose another shortcut."
    ),
    "settings.auto_paste": "Automatically paste recognized text",
    "settings.max_recording": "Maximum recording:",
    "settings.seconds_suffix": " s",
    "settings.launch_button": "Keep the floating microphone button visible",
    "settings.status_accessible": "Settings status",
    "settings.loading": "Loading microphone list…",
    "settings.refreshing": "Refreshing microphone list…",
    "settings.saved_microphone_unavailable": "The saved microphone is currently unavailable.",
    "settings.microphones_found": "Microphones found: {count}",
    "settings.save": "Save",
    "settings.cancel": "Cancel",
    "settings.saving": "Saving…",
    "tray.tooltip": "WisperNext — dictation",
    "tray.show_button": "Show microphone button",
    "tray.settings": "Settings…",
    "tray.exit": "Exit WisperNext",
    "button.name": "WisperNext microphone button",
    "button.ready": "Ready. Click to start recording.",
    "button.opening": "Opening microphone.",
    "button.recording": "Recording. Click to stop.",
    "button.processing": "Processing dictation.",
    "button.error": "Error. Click to return.",
    "button.disabled": "WisperNext is shutting down.",
    "notice.microphones_failed": "Could not load the microphone list.",
    "notice.settings_save_failed": "Could not save settings.",
    "notice.button_position_failed": "Could not save the button position.",
    "notice.processing_fallback": "Formatting or translation failed. The original text was used.",
    "notice.translation_fallback": (
        "Translation failed validation or the service is unavailable. Nothing was pasted. "
        "The original is in the clipboard; record again to retry."
    ),
    "notice.hotkey_unavailable": "The global hotkey is in use. The microphone button still works.",
    "notice.diagnostics_unavailable": (
        "Dictation works, but the private diagnostic journal is unavailable."
    ),
    "notice.paste.target_changed": (
        "Text is in the clipboard: the active field changed during processing."
    ),
    "notice.paste.wisper_focus": "Text is in the clipboard: a WisperNext window became active.",
    "notice.paste.input_rejected": "Text is in the clipboard: Windows rejected automatic paste.",
    "notice.paste.target_unavailable": "Text is in the clipboard: the target field is unavailable.",
}

_UKRAINIAN: Final[dict[str, str]] = {
    "settings.window_title": "Налаштування WisperNext",
    "settings.title": "НАЛАШТУВАННЯ",
    "settings.subtitle": "Основні параметри диктування. Налаштування Windows не змінюються.",
    "settings.interface_group": "ІНТЕРФЕЙС",
    "settings.interface_language": "Мова інтерфейсу:",
    "settings.system_default": "Системна (англійська, якщо не підтримується)",
    "settings.microphone_group": "МІКРОФОН",
    "settings.microphone_source": "Джерело:",
    "settings.microphone_accessible": "Вибір мікрофона",
    "settings.microphone_default": "Системний мікрофон за замовчуванням",
    "settings.refresh": "Оновити список",
    "settings.refresh_accessible": "Оновити список мікрофонів",
    "settings.language_group": "МОВА І ТЕКСТ",
    "settings.transcription_provider": "Розпізнавання мовлення:",
    "keys.title": "Ключі API",
    "keys.provider": "Провайдер",
    "keys.input": "Новий ключ API",
    "keys.status": "Стан ключа API",
    "keys.save": "Зберегти ключ",
    "keys.replace": "Замінити ключ",
    "keys.delete": "Видалити локальний ключ",
    "keys.close": "Закрити",
    "keys.loading": "Перевіряємо сховище облікових даних Windows…",
    "keys.local_saved": "Ключ збережено в диспетчері облікових даних Windows.",
    "keys.local_missing": "Локальний ключ відсутній.",
    "keys.local_invalid": (
        "Не вдалося прочитати локальний ключ. Його можна замінити або видалити."
    ),
    "keys.env_active": "Використовується зовнішній ключ зі змінної {name}.",
    "keys.env_available": (
        "Зовнішній ключ зі змінної {name} буде доступний після видалення локального запису."
    ),
    "keys.confirm_replace": "Замінити локальний ключ для {provider}?",
    "keys.confirm_delete": (
        "Видалити локальний ключ для {provider} з цього облікового запису Windows? "
        "Зовнішній ключ залишиться доступним."
    ),
    "keys.invalid_input": "Вставте ключ API без пробілів усередині.",
    "keys.storage_error": (
        "Сховище облікових даних Windows не виконало дію. Відкрийте це вікно ще раз."
    ),
    "live.title": "Soniox • Українська наживо",
    "live.copy": "Копіювати текст",
    "live.connecting": "Підключення до Soniox…",
    "live.recording": "Запис триває. Попередні слова показано курсивом.",
    "live.finalizing": "Запис зупиняється. Очікуємо останні слова…",
    "live.complete": "Запис завершено.",
    "live.cancelled": "Запис зупинено до підключення.",
    "live.help": (
        "Soniox передає українське диктування наживо у свій платний API. "
        "Увімкніть автовставлення, щоб текст з’явився у полі вводу після зупинки."
    ),
    "settings.transcription_help": (
        "Аудіо отримує вибраний сервіс. Форматування й переклад виконує Groq. "
        "AssemblyAI та ElevenLabs потребують окремих API key і можуть стягувати плату за аудіо."
    ),
    "notice.microphones_recording": "Зупини запис перед оновленням списку мікрофонів.",
    "settings.input_language": "Я говорю:",
    "settings.output_language": "Готовий текст:",
    "settings.input_accessible": "Мова мовлення",
    "settings.output_accessible": "Мова готового тексту",
    "settings.input_auto": "Визначати автоматично",
    "settings.output_same": "Така сама, як мова мовлення",
    "settings.safe_formatting": "Додавати безпечну пунктуацію та абзаци",
    "settings.behavior_group": "ПОВЕДІНКА",
    "settings.hotkey": "Клавіша запису:",
    "settings.hotkey_help": (
        "Виберіть клавішу або введіть комбінацію, наприклад F9 чи "
        "Ctrl+Alt+R. Застосовується після збереження."
    ),
    "settings.hotkey_invalid": (
        "Вкажіть допустиму клавішу, наприклад F9 чи Ctrl+Alt+R. Літери й "
        "цифри потребують модифікатора."
    ),
    "notice.hotkey_restore_failed": (
        "Не вдалося відновити клавішу запису. Скористайтеся кнопкою "
        "мікрофона й виберіть іншу клавішу."
    ),
    "settings.auto_paste": "Автоматично вставляти розпізнаний текст",
    "settings.max_recording": "Максимальний запис:",
    "settings.seconds_suffix": " с",
    "settings.launch_button": "Тримати плаваючу кнопку мікрофона видимою",
    "settings.status_accessible": "Стан налаштувань",
    "settings.loading": "Завантаження списку мікрофонів…",
    "settings.refreshing": "Оновлення списку мікрофонів…",
    "settings.saved_microphone_unavailable": "Збережений мікрофон зараз недоступний.",
    "settings.microphones_found": "Знайдено мікрофонів: {count}",
    "settings.save": "Зберегти",
    "settings.cancel": "Скасувати",
    "settings.saving": "Збереження…",
    "tray.tooltip": "WisperNext — диктування",
    "tray.show_button": "Показати кнопку мікрофона",
    "tray.settings": "Налаштування…",
    "tray.exit": "Вийти з WisperNext",
    "button.name": "Кнопка мікрофона WisperNext",
    "button.ready": "Готово. Натисніть, щоб почати запис.",
    "button.opening": "Відкриття мікрофона.",
    "button.recording": "Запис. Натисніть, щоб зупинити.",
    "button.processing": "Обробка диктування.",
    "button.error": "Помилка. Натисніть, щоб повернутися.",
    "button.disabled": "WisperNext завершує роботу.",
    "notice.microphones_failed": "Не вдалося отримати список мікрофонів.",
    "notice.settings_save_failed": "Не вдалося зберегти налаштування.",
    "notice.button_position_failed": "Не вдалося зберегти позицію кнопки.",
    "notice.processing_fallback": (
        "Форматування або переклад не вдалися. Використано початковий текст."
    ),
    "notice.translation_fallback": (
        "Переклад не пройшов перевірку або сервіс недоступний. Текст не вставлено. "
        "Оригінал у буфері обміну; повторіть запис для нової спроби."
    ),
    "notice.hotkey_unavailable": "Глобальна клавіша зайнята. Кнопка мікрофона працює.",
    "notice.diagnostics_unavailable": (
        "Диктування працює, але приватний журнал діагностики недоступний."
    ),
    "notice.paste.target_changed": "Текст у буфері: активне поле змінилося під час обробки.",
    "notice.paste.wisper_focus": "Текст у буфері: активним стало вікно WisperNext.",
    "notice.paste.input_rejected": "Текст у буфері: Windows відхилив автоматичне вставлення.",
    "notice.paste.target_unavailable": "Текст у буфері: цільове поле для вставлення недоступне.",
}

_RUSSIAN: Final[dict[str, str]] = {
    "settings.window_title": "Настройки WisperNext",
    "settings.title": "НАСТРОЙКИ",
    "settings.subtitle": "Основные параметры диктовки. Настройки Windows не изменяются.",
    "settings.interface_group": "ИНТЕРФЕЙС",
    "settings.interface_language": "Язык интерфейса:",
    "settings.system_default": "Системный (английский, если не поддерживается)",
    "settings.microphone_group": "МИКРОФОН",
    "settings.microphone_source": "Источник:",
    "settings.microphone_accessible": "Выбор микрофона",
    "settings.microphone_default": "Системный микрофон по умолчанию",
    "settings.refresh": "Обновить список",
    "settings.refresh_accessible": "Обновить список микрофонов",
    "settings.language_group": "ЯЗЫК И ТЕКСТ",
    "notice.microphones_recording": "Останови запись перед обновлением списка микрофонов.",
    "settings.transcription_provider": "Распознавание речи:",
    "keys.title": "Ключи API",
    "keys.provider": "Провайдер",
    "keys.input": "Новый ключ API",
    "keys.status": "Состояние ключа API",
    "keys.save": "Сохранить ключ",
    "keys.replace": "Заменить ключ",
    "keys.delete": "Удалить локальный ключ",
    "keys.close": "Закрыть",
    "keys.loading": "Проверяем диспетчер учётных данных Windows…",
    "keys.local_saved": "Ключ сохранён в диспетчере учётных данных Windows.",
    "keys.local_missing": "Локальный ключ отсутствует.",
    "keys.local_invalid": ("Не удалось прочитать локальный ключ. Его можно заменить или удалить."),
    "keys.env_active": "Используется внешний ключ из переменной {name}.",
    "keys.env_available": (
        "Внешний ключ из переменной {name} будет доступен после удаления локальной записи."
    ),
    "keys.confirm_replace": "Заменить локальный ключ для {provider}?",
    "keys.confirm_delete": (
        "Удалить локальный ключ для {provider} из этой учётной записи Windows? Внешний ключ "
        "останется доступен."
    ),
    "keys.invalid_input": "Вставьте ключ API без пробелов внутри него.",
    "keys.storage_error": (
        "Диспетчер учётных данных Windows не выполнил действие. Откройте это окно снова."
    ),
    "live.title": "Soniox • Украинский в реальном времени",
    "live.copy": "Копировать текст",
    "live.connecting": "Подключение к Soniox…",
    "live.recording": "Идёт запись. Предварительные слова выделены курсивом.",
    "live.finalizing": "Запись останавливается. Ожидаем последние слова…",
    "live.complete": "Запись завершена.",
    "live.cancelled": "Запись остановлена до подключения.",
    "live.help": (
        "Soniox передаёт украинскую диктовку в реальном времени в свой платный API. "
        "Включите автоматическую вставку, чтобы текст появился в поле ввода после остановки."
    ),
    "settings.transcription_help": (
        "Аудио получает выбранный сервис. Форматирование и перевод выполняет Groq. "
        "AssemblyAI и ElevenLabs требуют отдельные API key и могут взимать плату за аудио."
    ),
    "settings.input_language": "Я говорю:",
    "settings.output_language": "Готовый текст:",
    "settings.input_accessible": "Язык речи",
    "settings.output_accessible": "Язык готового текста",
    "settings.input_auto": "Определять автоматически",
    "settings.output_same": "Такой же, как язык речи",
    "settings.safe_formatting": "Добавлять безопасную пунктуацию и абзацы",
    "settings.behavior_group": "ПОВЕДЕНИЕ",
    "settings.hotkey": "Клавиша записи:",
    "settings.hotkey_help": (
        "Выберите клавишу или введите комбинацию, например F9 или "
        "Ctrl+Alt+R. Применяется после сохранения."
    ),
    "settings.hotkey_invalid": (
        "Укажите допустимую клавишу, например F9 или Ctrl+Alt+R. Буквы и "
        "цифры требуют модификатора."
    ),
    "notice.hotkey_restore_failed": (
        "Не удалось восстановить клавишу записи. Используйте кнопку "
        "микрофона и выберите другую клавишу."
    ),
    "settings.auto_paste": "Автоматически вставлять распознанный текст",
    "settings.max_recording": "Максимальная запись:",
    "settings.seconds_suffix": " с",
    "settings.launch_button": "Держать плавающую кнопку микрофона видимой",
    "settings.status_accessible": "Состояние настроек",
    "settings.loading": "Загрузка списка микрофонов…",
    "settings.refreshing": "Обновление списка микрофонов…",
    "settings.saved_microphone_unavailable": "Сохранённый микрофон сейчас недоступен.",
    "settings.microphones_found": "Найдено микрофонов: {count}",
    "settings.save": "Сохранить",
    "settings.cancel": "Отмена",
    "settings.saving": "Сохранение…",
    "tray.tooltip": "WisperNext — диктовка",
    "tray.show_button": "Показать кнопку микрофона",
    "tray.settings": "Настройки…",
    "tray.exit": "Выйти из WisperNext",
    "button.name": "Кнопка микрофона WisperNext",
    "button.ready": "Готово. Нажмите, чтобы начать запись.",
    "button.opening": "Открытие микрофона.",
    "button.recording": "Запись. Нажмите, чтобы остановить.",
    "button.processing": "Обработка диктовки.",
    "button.error": "Ошибка. Нажмите, чтобы вернуться.",
    "button.disabled": "WisperNext завершает работу.",
    "notice.microphones_failed": "Не удалось получить список микрофонов.",
    "notice.settings_save_failed": "Не удалось сохранить настройки.",
    "notice.button_position_failed": "Не удалось сохранить положение кнопки.",
    "notice.processing_fallback": (
        "Форматирование или перевод не удались. Использован исходный текст."
    ),
    "notice.translation_fallback": (
        "Перевод не прошёл проверку или сервис недоступен. Текст не вставлен. "
        "Оригинал в буфере обмена; повторите запись для новой попытки."
    ),
    "notice.hotkey_unavailable": "Глобальная клавиша занята. Кнопка микрофона работает.",
    "notice.diagnostics_unavailable": (
        "Диктовка работает, но приватный журнал диагностики недоступен."
    ),
    "notice.paste.target_changed": "Текст в буфере: активное поле изменилось во время обработки.",
    "notice.paste.wisper_focus": "Текст в буфере: активным стало окно WisperNext.",
    "notice.paste.input_rejected": "Текст в буфере: Windows отклонила автоматическую вставку.",
    "notice.paste.target_unavailable": "Текст в буфере: целевое поле для вставки недоступно.",
}

_LANGUAGE_NAMES: Final[Mapping[InterfaceLanguage, Mapping[LanguageCode, str]]] = {
    InterfaceLanguage.ENGLISH: {
        LanguageCode.ENGLISH: "English",
        LanguageCode.UKRAINIAN: "Ukrainian",
        LanguageCode.RUSSIAN: "Russian",
        LanguageCode.GERMAN: "German",
        LanguageCode.FRENCH: "French",
        LanguageCode.SPANISH: "Spanish",
        LanguageCode.ITALIAN: "Italian",
        LanguageCode.PORTUGUESE: "Portuguese",
        LanguageCode.POLISH: "Polish",
        LanguageCode.DUTCH: "Dutch",
        LanguageCode.TURKISH: "Turkish",
        LanguageCode.ARABIC: "Arabic",
        LanguageCode.HINDI: "Hindi",
        LanguageCode.CHINESE_SIMPLIFIED: "Chinese (Simplified)",
        LanguageCode.JAPANESE: "Japanese",
        LanguageCode.KOREAN: "Korean",
    },
    InterfaceLanguage.UKRAINIAN: {
        LanguageCode.ENGLISH: "Англійська",
        LanguageCode.UKRAINIAN: "Українська",
        LanguageCode.RUSSIAN: "Російська",
        LanguageCode.GERMAN: "Німецька",
        LanguageCode.FRENCH: "Французька",
        LanguageCode.SPANISH: "Іспанська",
        LanguageCode.ITALIAN: "Італійська",
        LanguageCode.PORTUGUESE: "Португальська",
        LanguageCode.POLISH: "Польська",
        LanguageCode.DUTCH: "Нідерландська",
        LanguageCode.TURKISH: "Турецька",
        LanguageCode.ARABIC: "Арабська",
        LanguageCode.HINDI: "Гінді",
        LanguageCode.CHINESE_SIMPLIFIED: "Китайська (спрощена)",
        LanguageCode.JAPANESE: "Японська",
        LanguageCode.KOREAN: "Корейська",
    },
    InterfaceLanguage.RUSSIAN: {
        LanguageCode.ENGLISH: "Английский",
        LanguageCode.UKRAINIAN: "Украинский",
        LanguageCode.RUSSIAN: "Русский",
        LanguageCode.GERMAN: "Немецкий",
        LanguageCode.FRENCH: "Французский",
        LanguageCode.SPANISH: "Испанский",
        LanguageCode.ITALIAN: "Итальянский",
        LanguageCode.PORTUGUESE: "Португальский",
        LanguageCode.POLISH: "Польский",
        LanguageCode.DUTCH: "Нидерландский",
        LanguageCode.TURKISH: "Турецкий",
        LanguageCode.ARABIC: "Арабский",
        LanguageCode.HINDI: "Хинди",
        LanguageCode.CHINESE_SIMPLIFIED: "Китайский (упрощённый)",
        LanguageCode.JAPANESE: "Японский",
        LanguageCode.KOREAN: "Корейский",
    },
}

_CATALOGS: Final[Mapping[InterfaceLanguage, Mapping[str, str]]] = {
    InterfaceLanguage.ENGLISH: _ENGLISH,
    InterfaceLanguage.UKRAINIAN: _UKRAINIAN,
    InterfaceLanguage.RUSSIAN: _RUSSIAN,
}


def resolve_interface_language(
    configured: InterfaceLanguage | None,
    system_locale_name: str,
) -> InterfaceLanguage:
    """Resolve a manual preference or supported Windows locale, defaulting to English."""
    if configured is not None:
        return configured
    language_code = system_locale_name.replace("-", "_").split("_", 1)[0].casefold()
    try:
        return InterfaceLanguage(language_code)
    except ValueError:
        return InterfaceLanguage.ENGLISH


def provider_options(language: InterfaceLanguage) -> tuple[tuple[str, TranscriptionProvider], ...]:
    """Use the same provider labels in recognition settings and key management."""
    return (
        ("Groq Whisper", TranscriptionProvider.GROQ),
        ("AssemblyAI Universal-2", TranscriptionProvider.ASSEMBLYAI),
        ("ElevenLabs Scribe", TranscriptionProvider.ELEVENLABS),
        (tr(language, "live.title"), TranscriptionProvider.SONIOX_LIVE),
    )


def interface_language_options() -> tuple[tuple[str, InterfaceLanguage], ...]:
    """Return stable, self-identifying manual interface-language choices."""
    return tuple((name, language) for language, name in _NATIVE_INTERFACE_NAMES.items())


def language_name(interface_language: InterfaceLanguage, language: LanguageCode) -> str:
    """Return a content-language name in the selected interface language."""
    return _LANGUAGE_NAMES[interface_language][language]


def tr(interface_language: InterfaceLanguage, key: str, **values: object) -> str:
    """Translate one required interface key and interpolate bounded UI values."""
    return _CATALOGS[interface_language][key].format(**values)


def catalogs() -> Mapping[InterfaceLanguage, Mapping[str, str]]:
    """Expose immutable-by-contract catalogs for completeness tests."""
    return _CATALOGS
