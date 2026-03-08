"""
Language Detection Service
Detects the language of user input text.
Uses langdetect with custom Devanagari/Tamil script detection for reliability.
"""
import logging
import re
from typing import Optional

logger = logging.getLogger("voice-agent.lang")

# Unicode ranges for script detection (more reliable than statistical detection for short text)
DEVANAGARI_RANGE = re.compile(r"[\u0900-\u097F]")  # Hindi / Devanagari
TAMIL_RANGE = re.compile(r"[\u0B80-\u0BFF]")  # Tamil


class LanguageDetector:
    """
    Language detection using a hybrid approach:
    1. Script detection (Devanagari → Hindi, Tamil script → Tamil)
    2. Statistical detection via langdetect as fallback
    3. Default to English

    This hybrid approach is more accurate for short utterances
    typical in voice interfaces than pure statistical methods.
    """

    def __init__(self):
        self._langdetect_available = False
        try:
            import langdetect
            self._langdetect_available = True
            logger.info("Language detector initialized (langdetect + script detection)")
        except ImportError:
            logger.warning("langdetect not available, using script detection only")

    def detect(self, text: str) -> str:
        """
        Detect the language of the input text.

        Args:
            text: Input text string

        Returns:
            Language name: "English", "Hindi", or "Tamil"
        """
        if not text or not text.strip():
            return "English"

        # ── Stage 1: Script-based detection (fast and reliable) ──
        if TAMIL_RANGE.search(text):
            logger.debug(f"Detected Tamil (script match)")
            return "Tamil"

        if DEVANAGARI_RANGE.search(text):
            logger.debug(f"Detected Hindi (script match)")
            return "Hindi"

        # ── Stage 2: Statistical detection for ambiguous cases ──
        if self._langdetect_available:
            try:
                import langdetect
                lang_code = langdetect.detect(text)
                language = self._map_lang_code(lang_code)
                logger.debug(f"Detected {language} (langdetect: {lang_code})")
                return language
            except Exception:
                pass

        # ── Default ──
        logger.debug("Defaulting to English")
        return "English"

    def detect_with_confidence(self, text: str) -> dict:
        """
        Detect language with confidence scores.

        Returns:
            Dict with language and confidence score
        """
        if not text or not text.strip():
            return {"language": "English", "confidence": 1.0, "method": "default"}

        # Script detection has high confidence
        if TAMIL_RANGE.search(text):
            return {"language": "Tamil", "confidence": 0.99, "method": "script"}

        if DEVANAGARI_RANGE.search(text):
            return {"language": "Hindi", "confidence": 0.99, "method": "script"}

        # Statistical detection
        if self._langdetect_available:
            try:
                import langdetect
                results = langdetect.detect_langs(text)
                if results:
                    top = results[0]
                    return {
                        "language": self._map_lang_code(str(top.lang)),
                        "confidence": round(top.prob, 3),
                        "method": "langdetect",
                    }
            except Exception:
                pass

        return {"language": "English", "confidence": 0.5, "method": "default"}

    @staticmethod
    def _map_lang_code(code: str) -> str:
        """Map ISO 639-1 language codes to language names."""
        mapping = {
            "en": "English",
            "hi": "Hindi",
            "ta": "Tamil",
            "mr": "Hindi",  # Marathi uses Devanagari, treat as Hindi for simplicity
        }
        return mapping.get(code, "English")
