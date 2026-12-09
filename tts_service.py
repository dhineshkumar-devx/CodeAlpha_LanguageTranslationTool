"""Text-to-Speech synthesis service powered by Microsoft Edge Neural Voices."""

from __future__ import annotations

import edge_tts

from languages import get_tts_voice


class TTSError(Exception):
    """Raised when speech synthesis fails."""


async def synthesize_speech(text: str, lang_code: str) -> bytes:
    """Synthesize text into MP3 audio bytes for the specified language."""
    cleaned = text.strip()
    if not cleaned:
        raise TTSError("No text provided for speech synthesis.")

    if len(cleaned) > 2000:
        cleaned = cleaned[:2000]

    voice = get_tts_voice(lang_code)
    try:
        communicate = edge_tts.Communicate(cleaned, voice)
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and isinstance(chunk.get("data"), (bytes, bytearray)):
                chunks.append(bytes(chunk["data"]))
    except Exception as exc:
        raise TTSError(f"Speech synthesis failed: {exc}") from exc

    audio_bytes = b"".join(chunks)
    if not audio_bytes:
        raise TTSError("Speech synthesis produced empty audio.")

    return audio_bytes
