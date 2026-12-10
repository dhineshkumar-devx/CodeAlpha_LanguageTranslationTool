"""Unit tests for language metadata, translation service, and FastAPI routes."""

from __future__ import annotations

import os
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from app import TranslateRequest, api_translate, health_check, list_languages
from languages import get_language_name, get_tts_voice, is_valid_language, to_microsoft_code
from translator import (
    TranslationError,
    guess_source_language,
    parse_google_clients5_response,
    parse_google_gtx_response,
    translate_text,
)


class TestLanguages(unittest.TestCase):
    def test_valid_language_codes(self) -> None:
        self.assertTrue(is_valid_language("en"))
        self.assertTrue(is_valid_language("ta"))
        self.assertTrue(is_valid_language("auto", allow_auto=True))
        self.assertFalse(is_valid_language("auto", allow_auto=False))
        self.assertFalse(is_valid_language("xx-invalid"))

    def test_language_helpers(self) -> None:
        self.assertEqual(get_language_name("auto"), "Auto-Detect")
        self.assertEqual(get_language_name("ja"), "Japanese")
        self.assertEqual(to_microsoft_code("zh-CN"), "zh-Hans")
        self.assertEqual(to_microsoft_code("es"), "es")
        self.assertEqual(get_tts_voice("fr"), "fr-FR-DeniseNeural")
        self.assertEqual(get_tts_voice("unknown"), "en-US-AriaNeural")


class TestGoogleParser(unittest.TestCase):
    def test_parse_google_gtx_response_multi_segment(self) -> None:
        payload = [
            [["Hola ", "Hello ", None, None, 1], ["mundo.", "world.", None, None, 1]],
            None,
            "en",
        ]
        translated, detected = parse_google_gtx_response(payload, "auto")
        self.assertEqual(translated, "Hola mundo.")
        self.assertEqual(detected, "en")

    def test_parse_google_gtx_response_invalid(self) -> None:
        with self.assertRaises(TranslationError):
            parse_google_gtx_response({}, "en")

    def test_parse_google_clients5_auto_and_explicit(self) -> None:
        self.assertEqual(
            parse_google_clients5_response([["வணக்கம்", "en"]], "auto"),
            ("வணக்கம்", "en"),
        )
        self.assertEqual(
            parse_google_clients5_response(["வணக்கம்"], "en"),
            ("வணக்கம்", "en"),
        )

    def test_guess_source_language_scripts(self) -> None:
        self.assertEqual(guess_source_language("Good morning!", "ta"), "en")
        self.assertEqual(guess_source_language("வணக்கம்", "en"), "ta")
        self.assertEqual(guess_source_language("नमस्ते", "en"), "hi")


class TestTranslatorService(unittest.IsolatedAsyncioTestCase):
    async def test_empty_text_raises(self) -> None:
        with self.assertRaises(TranslationError):
            await translate_text("   ", "en", "es")

    async def test_invalid_language_raises(self) -> None:
        with self.assertRaises(TranslationError):
            await translate_text("Hello", "en", "invalid-code")

    async def test_same_language_short_circuits(self) -> None:
        result = await translate_text("Hello world", "en", "en")
        self.assertEqual(result.translated_text, "Hello world")
        self.assertEqual(result.provider_used, "Direct (Same Language)")
        self.assertEqual(result.character_count, 11)

    async def test_microsoft_without_key_raises_helpful_error(self) -> None:
        with patch.dict(os.environ, {"MICROSOFT_TRANSLATOR_KEY": ""}, clear=False):
            with self.assertRaises(TranslationError) as ctx:
                await translate_text("Hello", "en", "es", provider="microsoft")
            self.assertIn("MICROSOFT_TRANSLATOR_KEY", str(ctx.exception))

    async def test_google_provider_mocked(self) -> None:
        with patch(
            "translator._translate_google_gtx",
            new=AsyncMock(return_value=("Bonjour le monde", "en", "Google Translate")),
        ):
            result = await translate_text("Hello world", "auto", "fr", provider="google")
        self.assertEqual(result.translated_text, "Bonjour le monde")
        self.assertEqual(result.detected_source_lang, "en")
        self.assertEqual(result.detected_source_name, "English")
        self.assertEqual(result.target_name, "French")
        self.assertEqual(result.provider_used, "Google Translate")

    async def test_auto_falls_back_when_gtx_rate_limited(self) -> None:
        with (
            patch(
                "translator._translate_google_gtx",
                new=AsyncMock(side_effect=TranslationError("Google Translate endpoint returned HTTP 429.")),
            ),
            patch(
                "translator._translate_google_clients5",
                new=AsyncMock(side_effect=TranslationError("Fallback 429")),
            ),
            patch(
                "translator._translate_mymemory",
                new=AsyncMock(return_value=("காலை வணக்கம்!", "en", "MyMemory Translation API")),
            ),
        ):
            result = await translate_text("Good morning fallback test", "auto", "ta", provider="auto")
        self.assertEqual(result.translated_text, "காலை வணக்கம்!")
        self.assertEqual(result.provider_used, "MyMemory Translation API")


class TestAppEndpoints(unittest.IsolatedAsyncioTestCase):
    async def test_health_and_languages_endpoints(self) -> None:
        health = await health_check()
        self.assertEqual(health, {"status": "ok"})

        catalog = await list_languages()
        self.assertGreaterEqual(len(catalog["languages"]), 30)
        self.assertEqual(len(catalog["providers"]), 4)

    async def test_api_translate_validation_error(self) -> None:
        req = TranslateRequest(text="Hello", source_lang="en", target_lang="bad-code")
        with self.assertRaises(HTTPException) as ctx:
            await api_translate(req)
        self.assertEqual(ctx.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
