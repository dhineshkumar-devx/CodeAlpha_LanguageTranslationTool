"""FastAPI server for the CodeAlpha Language Translation Tool."""

from __future__ import annotations

import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from languages import serialize_languages
from translator import (
    ProviderType,
    TranslationError,
    get_available_providers,
    translate_text,
)
from tts_service import TTSError, synthesize_speech

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="CodeAlpha Language Translation Tool",
    description="AI Internship Task 1 — Multi-provider language translation tool with TTS and clipboard support.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class TranslateRequest(BaseModel):
    """Request payload for text translation."""

    text: str = Field(..., min_length=1, max_length=5000)
    source_lang: str = Field(default="auto")
    target_lang: str = Field(default="es")
    provider: ProviderType = Field(default="auto")


class TTSRequest(BaseModel):
    """Request payload for neural text-to-speech synthesis."""

    text: str = Field(..., min_length=1, max_length=2000)
    lang: str = Field(default="en")


@app.get("/")
async def serve_index() -> FileResponse:
    """Serve the main translator web interface."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}


@app.get("/api/languages")
async def list_languages() -> dict[str, object]:
    """Return supported languages and configured translation providers."""
    return {
        "languages": serialize_languages(),
        "providers": get_available_providers(),
    }


@app.post("/api/translate")
async def api_translate(payload: TranslateRequest) -> dict[str, object]:
    """Translate text between selected source and target languages."""
    try:
        result = await translate_text(
            text=payload.text,
            source_lang=payload.source_lang,
            target_lang=payload.target_lang,
            provider=payload.provider,
        )
    except TranslationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "translated_text": result.translated_text,
        "detected_source_lang": result.detected_source_lang,
        "detected_source_name": result.detected_source_name,
        "target_lang": result.target_lang,
        "target_name": result.target_name,
        "provider_used": result.provider_used,
        "character_count": result.character_count,
    }


@app.post("/api/tts")
async def api_tts(payload: TTSRequest) -> Response:
    """Synthesize spoken MP3 audio for the given text and language."""
    try:
        audio_bytes = await synthesize_speech(payload.text, payload.lang)
    except TTSError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return Response(content=audio_bytes, media_type="audio/mpeg")


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host=host, port=port, reload=False)
