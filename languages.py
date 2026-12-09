"""Language catalog and code normalization helpers for translation and TTS."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    """Represents a supported language with translation and TTS metadata."""

    code: str
    name: str
    native: str
    bcp47: str
    tts_voice: str
    ms_code: str | None = None


SUPPORTED_LANGUAGES: list[Language] = [
    Language("en", "English", "English", "en-US", "en-US-AriaNeural"),
    Language("ta", "Tamil", "தமிழ்", "ta-IN", "ta-IN-PallaviNeural"),
    Language("hi", "Hindi", "हिन्दी", "hi-IN", "hi-IN-SwaraNeural"),
    Language("es", "Spanish", "Español", "es-ES", "es-ES-ElviraNeural"),
    Language("fr", "French", "Français", "fr-FR", "fr-FR-DeniseNeural"),
    Language("de", "German", "Deutsch", "de-DE", "de-DE-KatjaNeural"),
    Language("it", "Italian", "Italiano", "it-IT", "it-IT-ElsaNeural"),
    Language("pt", "Portuguese", "Português", "pt-BR", "pt-BR-FranciscaNeural"),
    Language("ru", "Russian", "Русский", "ru-RU", "ru-RU-SvetlanaNeural"),
    Language("ja", "Japanese", "日本語", "ja-JP", "ja-JP-NanamiNeural"),
    Language("ko", "Korean", "한국어", "ko-KR", "ko-KR-SunHiNeural"),
    Language("zh-CN", "Chinese (Simplified)", "简体中文", "zh-CN", "zh-CN-XiaoxiaoNeural", ms_code="zh-Hans"),
    Language("zh-TW", "Chinese (Traditional)", "繁體中文", "zh-TW", "zh-TW-HsiaoChenNeural", ms_code="zh-Hant"),
    Language("ar", "Arabic", "العربية", "ar-SA", "ar-SA-ZariyahNeural"),
    Language("nl", "Dutch", "Nederlands", "nl-NL", "nl-NL-ColetteNeural"),
    Language("tr", "Turkish", "Türkçe", "tr-TR", "tr-TR-EmelNeural"),
    Language("pl", "Polish", "Polski", "pl-PL", "pl-PL-ZofiaNeural"),
    Language("sv", "Swedish", "Svenska", "sv-SE", "sv-SE-SofieNeural"),
    Language("da", "Danish", "Dansk", "da-DK", "da-DK-ChristelNeural"),
    Language("fi", "Finnish", "Suomi", "fi-FI", "fi-FI-NooraNeural"),
    Language("no", "Norwegian", "Norsk", "nb-NO", "nb-NO-PernilleNeural", ms_code="nb"),
    Language("el", "Greek", "Ελληνικά", "el-GR", "el-GR-AthinaNeural"),
    Language("cs", "Czech", "Čeština", "cs-CZ", "cs-CZ-VlastaNeural"),
    Language("ro", "Romanian", "Română", "ro-RO", "ro-RO-AlinaNeural"),
    Language("hu", "Hungarian", "Magyar", "hu-HU", "hu-HU-NoemiNeural"),
    Language("uk", "Ukrainian", "Українська", "uk-UA", "uk-UA-PolinaNeural"),
    Language("th", "Thai", "ไทย", "th-TH", "th-TH-PremwadeeNeural"),
    Language("vi", "Vietnamese", "Tiếng Việt", "vi-VN", "vi-VN-HoaiMyNeural"),
    Language("id", "Indonesian", "Bahasa Indonesia", "id-ID", "id-ID-GadisNeural"),
    Language("ms", "Malay", "Bahasa Melayu", "ms-MY", "ms-MY-YasminNeural"),
    Language("bn", "Bengali", "বাংলা", "bn-IN", "bn-IN-TanishaaNeural"),
    Language("te", "Telugu", "తెలుగు", "te-IN", "te-IN-ShrutiNeural"),
    Language("mr", "Marathi", "मराठी", "mr-IN", "mr-IN-AarohiNeural"),
    Language("kn", "Kannada", "ಕನ್ನಡ", "kn-IN", "kn-IN-SapnaNeural"),
    Language("ml", "Malayalam", "മലയാളം", "ml-IN", "ml-IN-SobhanaNeural"),
    Language("ur", "Urdu", "اردو", "ur-PK", "ur-PK-UzmaNeural"),
    Language("fa", "Persian", "فارسی", "fa-IR", "fa-IR-DilaraNeural"),
    Language("he", "Hebrew", "עברית", "he-IL", "he-IL-HilaNeural"),
]

LANGUAGE_MAP: dict[str, Language] = {lang.code: lang for lang in SUPPORTED_LANGUAGES}


def is_valid_language(code: str, allow_auto: bool = False) -> bool:
    """Return True if the language code is supported."""
    if allow_auto and code == "auto":
        return True
    return code in LANGUAGE_MAP


def get_language_name(code: str) -> str:
    """Return display name for a language code, falling back to the code itself."""
    if code == "auto":
        return "Auto-Detect"
    lang = LANGUAGE_MAP.get(code)
    return lang.name if lang else code


def to_microsoft_code(code: str) -> str:
    """Convert standard language code to Microsoft Translator API language code."""
    lang = LANGUAGE_MAP.get(code)
    if lang and lang.ms_code:
        return lang.ms_code
    return code


def get_tts_voice(code: str) -> str:
    """Return the Edge-TTS neural voice name for a given language code."""
    lang = LANGUAGE_MAP.get(code)
    if lang:
        return lang.tts_voice
    return "en-US-AriaNeural"


def serialize_languages() -> list[dict[str, str]]:
    """Return JSON-serializable language metadata for frontend consumption."""
    return [
        {
            "code": lang.code,
            "name": lang.name,
            "native": lang.native,
            "bcp47": lang.bcp47,
        }
        for lang in SUPPORTED_LANGUAGES
    ]
