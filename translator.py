"""Translation service supporting Google Translate, Microsoft Translator, and MyMemory."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

import aiohttp

from languages import get_language_name, is_valid_language, to_microsoft_code

ProviderType = Literal["auto", "google", "microsoft", "mymemory"]

GOOGLE_GTX_URL = "https://translate.googleapis.com/translate_a/single"
GOOGLE_CLOUD_URL = "https://translation.googleapis.com/language/translate/v2"
MICROSOFT_TRANSLATE_URL = "https://api.cognitive.microsofttranslator.com/translate"
MYMEMORY_URL = "https://api.mymemory.translated.net/get"
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=15)


class TranslationError(Exception):
    """Raised when translation fails due to validation or upstream API errors."""


@dataclass(frozen=True)
class TranslationResult:
    """Structured response from a translation provider."""

    translated_text: str
    detected_source_lang: str
    detected_source_name: str
    target_lang: str
    target_name: str
    provider_used: str
    character_count: int


def parse_google_gtx_response(payload: object, requested_source: str) -> tuple[str, str]:
    """Extract translated text and detected language from Google GTX JSON payload."""
    if not isinstance(payload, list) or not payload or not isinstance(payload[0], list):
        raise TranslationError("Unexpected response format from Google Translate.")

    segments: list[str] = []
    for item in payload[0]:
        if isinstance(item, list) and item and isinstance(item[0], str):
            segments.append(item[0])

    translated_text = "".join(segments).strip()
    if not translated_text:
        raise TranslationError("Google Translate returned an empty translation.")

    detected = requested_source
    if len(payload) > 2 and isinstance(payload[2], str) and payload[2]:
        detected = payload[2]

    return translated_text, detected


async def _translate_google_cloud(
    session: aiohttp.ClientSession,
    text: str,
    source_lang: str,
    target_lang: str,
    api_key: str,
) -> tuple[str, str, str]:
    params: dict[str, str] = {
        "key": api_key,
        "q": text,
        "target": target_lang,
        "format": "text",
    }
    if source_lang != "auto":
        params["source"] = source_lang

    async with session.post(GOOGLE_CLOUD_URL, params=params, timeout=REQUEST_TIMEOUT) as resp:
        data = await resp.json(content_type=None)
        if resp.status >= 400:
            message = data.get("error", {}).get("message", f"HTTP {resp.status}")
            raise TranslationError(f"Google Cloud Translation API error: {message}")

    translations = data.get("data", {}).get("translations", [])
    if not translations:
        raise TranslationError("Google Cloud Translation API returned no translations.")

    first = translations[0]
    translated = str(first.get("translatedText", "")).strip()
    detected = str(first.get("detectedSourceLanguage") or source_lang)
    return translated, detected, "Google Cloud Translate API"


async def _translate_google_gtx(
    session: aiohttp.ClientSession,
    text: str,
    source_lang: str,
    target_lang: str,
) -> tuple[str, str, str]:
    params = {
        "client": "gtx",
        "sl": source_lang,
        "tl": target_lang,
        "dt": "t",
        "q": text,
    }
    headers = {"User-Agent": "Mozilla/5.0"}

    async with session.get(
        GOOGLE_GTX_URL, params=params, headers=headers, timeout=REQUEST_TIMEOUT
    ) as resp:
        if resp.status >= 400:
            raise TranslationError(f"Google Translate endpoint returned HTTP {resp.status}.")
        payload = await resp.json(content_type=None)

    translated, detected = parse_google_gtx_response(payload, source_lang)
    return translated, detected, "Google Translate"


async def _translate_microsoft(
    session: aiohttp.ClientSession,
    text: str,
    source_lang: str,
    target_lang: str,
    api_key: str,
    region: str,
) -> tuple[str, str, str]:
    params: dict[str, str] = {
        "api-version": "3.0",
        "to": to_microsoft_code(target_lang),
    }
    if source_lang != "auto":
        params["from"] = to_microsoft_code(source_lang)

    headers = {
        "Ocp-Apim-Subscription-Key": api_key,
        "Ocp-Apim-Subscription-Region": region,
        "Content-Type": "application/json",
    }

    async with session.post(
        MICROSOFT_TRANSLATE_URL,
        params=params,
        headers=headers,
        json=[{"Text": text}],
        timeout=REQUEST_TIMEOUT,
    ) as resp:
        data = await resp.json(content_type=None)
        if resp.status >= 400:
            message = (
                data.get("error", {}).get("message", f"HTTP {resp.status}")
                if isinstance(data, dict)
                else f"HTTP {resp.status}"
            )
            raise TranslationError(f"Microsoft Translator API error: {message}")

    if not isinstance(data, list) or not data:
        raise TranslationError("Microsoft Translator returned an empty response.")

    item = data[0]
    translations = item.get("translations", [])
    if not translations:
        raise TranslationError("Microsoft Translator returned no translations.")

    translated = str(translations[0].get("text", "")).strip()
    detected = item.get("detectedLanguage", {}).get("language") or source_lang
    return translated, str(detected), "Microsoft Translator API"


async def _translate_mymemory(
    session: aiohttp.ClientSession,
    text: str,
    source_lang: str,
    target_lang: str,
) -> tuple[str, str, str]:
    if source_lang == "auto":
        raise TranslationError(
            "MyMemory fallback requires an explicit source language (cannot use Auto-Detect)."
        )

    params = {
        "q": text,
        "langpair": f"{source_lang}|{target_lang}",
    }

    async with session.get(MYMEMORY_URL, params=params, timeout=REQUEST_TIMEOUT) as resp:
        data = await resp.json(content_type=None)
        if resp.status >= 400:
            raise TranslationError(f"MyMemory API returned HTTP {resp.status}.")

    status_code = int(data.get("responseStatus", 200))
    if status_code >= 400:
        detail = data.get("responseDetails", "Translation failed.")
        raise TranslationError(f"MyMemory API error: {detail}")

    translated = str(data.get("responseData", {}).get("translatedText", "")).strip()
    if not translated:
        raise TranslationError("MyMemory API returned an empty translation.")

    return translated, source_lang, "MyMemory Translation API"


def get_available_providers() -> list[dict[str, object]]:
    """Describe available translation engines and whether official API keys are configured."""
    has_google_key = bool(os.getenv("GOOGLE_TRANSLATE_API_KEY", "").strip())
    has_ms_key = bool(os.getenv("MICROSOFT_TRANSLATOR_KEY", "").strip())

    return [
        {
            "id": "auto",
            "name": "Auto (Best Available)",
            "configured": True,
            "mode": "Google / Microsoft / Fallback",
        },
        {
            "id": "google",
            "name": "Google Translate",
            "configured": True,
            "mode": "Official Cloud API" if has_google_key else "Public Endpoint (Zero-Config)",
        },
        {
            "id": "microsoft",
            "name": "Microsoft Translator",
            "configured": has_ms_key,
            "mode": "Official Azure API" if has_ms_key else "Requires MICROSOFT_TRANSLATOR_KEY",
        },
        {
            "id": "mymemory",
            "name": "MyMemory API",
            "configured": True,
            "mode": "Public REST API",
        },
    ]


async def translate_text(
    text: str,
    source_lang: str,
    target_lang: str,
    provider: ProviderType = "auto",
) -> TranslationResult:
    """Validate input and translate text via the selected or auto-selected provider."""
    cleaned = text.strip()
    if not cleaned:
        raise TranslationError("Please enter some text to translate.")

    if len(cleaned) > 5000:
        raise TranslationError("Text exceeds the 5,000-character limit.")

    if not is_valid_language(source_lang, allow_auto=True):
        raise TranslationError(f"Unsupported source language: {source_lang}")

    if not is_valid_language(target_lang, allow_auto=False):
        raise TranslationError(f"Unsupported target language: {target_lang}")

    if source_lang == target_lang:
        return TranslationResult(
            translated_text=cleaned,
            detected_source_lang=source_lang,
            detected_source_name=get_language_name(source_lang),
            target_lang=target_lang,
            target_name=get_language_name(target_lang),
            provider_used="Direct (Same Language)",
            character_count=len(cleaned),
        )

    google_key = os.getenv("GOOGLE_TRANSLATE_API_KEY", "").strip()
    ms_key = os.getenv("MICROSOFT_TRANSLATOR_KEY", "").strip()
    ms_region = os.getenv("MICROSOFT_TRANSLATOR_REGION", "global").strip() or "global"

    async with aiohttp.ClientSession() as session:
        try:
            if provider == "google":
                if google_key:
                    translated, detected, engine = await _translate_google_cloud(
                        session, cleaned, source_lang, target_lang, google_key
                    )
                else:
                    translated, detected, engine = await _translate_google_gtx(
                        session, cleaned, source_lang, target_lang
                    )
            elif provider == "microsoft":
                if not ms_key:
                    raise TranslationError(
                        "Microsoft Translator requires MICROSOFT_TRANSLATOR_KEY in your .env file."
                    )
                translated, detected, engine = await _translate_microsoft(
                    session, cleaned, source_lang, target_lang, ms_key, ms_region
                )
            elif provider == "mymemory":
                translated, detected, engine = await _translate_mymemory(
                    session, cleaned, source_lang, target_lang
                )
            else:
                translated, detected, engine = await _translate_auto(
                    session, cleaned, source_lang, target_lang, google_key, ms_key, ms_region
                )
        except aiohttp.ClientError as exc:
            raise TranslationError(
                f"Network error while contacting translation API: {exc}"
            ) from exc

    return TranslationResult(
        translated_text=translated,
        detected_source_lang=detected,
        detected_source_name=get_language_name(detected),
        target_lang=target_lang,
        target_name=get_language_name(target_lang),
        provider_used=engine,
        character_count=len(cleaned),
    )


async def _translate_auto(
    session: aiohttp.ClientSession,
    text: str,
    source_lang: str,
    target_lang: str,
    google_key: str,
    ms_key: str,
    ms_region: str,
) -> tuple[str, str, str]:
    errors: list[str] = []

    if google_key:
        try:
            return await _translate_google_cloud(
                session, text, source_lang, target_lang, google_key
            )
        except (TranslationError, aiohttp.ClientError) as exc:
            errors.append(str(exc))

    if ms_key:
        try:
            return await _translate_microsoft(
                session, text, source_lang, target_lang, ms_key, ms_region
            )
        except (TranslationError, aiohttp.ClientError) as exc:
            errors.append(str(exc))

    try:
        return await _translate_google_gtx(session, text, source_lang, target_lang)
    except (TranslationError, aiohttp.ClientError) as exc:
        errors.append(str(exc))

    if source_lang != "auto":
        try:
            return await _translate_mymemory(session, text, source_lang, target_lang)
        except (TranslationError, aiohttp.ClientError) as exc:
            errors.append(str(exc))

    raise TranslationError(
        "All translation providers failed. " + " | ".join(errors)
    )
