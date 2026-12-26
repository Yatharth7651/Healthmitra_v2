import logging
from langdetect import detect

logger = logging.getLogger(__name__)


class TranslationService:
    SUPPORTED_LANGUAGES = {
        "en": "English",
        "hi": "Hindi",
        "gu": "Gujarati",
        "ta": "Tamil",
        "mr": "Marathi",
        "bn": "Bengali",
    }

    @staticmethod
    def normalize_language(lang: str) -> str:
        clean = (lang or "en").lower().strip()
        aliases = {
            "english": "en", "en": "en",
            "hindi": "hi", "hi": "hi",
            "gujarati": "gu", "gu": "gu",
            "tamil": "ta", "ta": "ta",
            "marathi": "mr", "mr": "mr",
            "bengali": "bn", "bn": "bn",
        }
        return aliases.get(clean, "en")

    @staticmethod
    def detect_language(text: str) -> str:
        if not text or not text.strip():
            return "en"
        # Fast Unicode script checks for Indic languages (more reliable than langdetect on short phrases)
        for ch in text:
            cp = ord(ch)
            if 0x0A80 <= cp <= 0x0AFF:
                return "gu"
            if 0x0B80 <= cp <= 0x0BFF:
                return "ta"
            if 0x0980 <= cp <= 0x09FF:
                return "bn"
        try:
            lang = detect(text)
            if lang in TranslationService.SUPPORTED_LANGUAGES:
                return lang
            return "en"
        except Exception as e:
            logger.warning(f"Language detection failed: {e}")
            return "en"


translation_service = TranslationService()
