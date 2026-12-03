"""Speech-to-text and translation using faster-whisper (CPU-optimised)."""
import os

from faster_whisper import WhisperModel

_models = {}


def get_model(size: str = "base") -> WhisperModel:
    if size not in _models:
        _models[size] = WhisperModel(
            size, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4
        )
    return _models[size]


def transcribe(path: str, size: str = "base"):
    """One fast pass. Returns (detected_language, text_in_original_language)."""
    model = get_model(size)
    segments, info = model.transcribe(
        path, task="transcribe", beam_size=1, vad_filter=True
    )
    text = " ".join(s.text.strip() for s in segments)
    return info.language, text


def translate_with_whisper(path: str, size: str = "base") -> str:
    """Slower extra pass: Whisper translates speech to English (fallback only)."""
    model = get_model(size)
    segments, _ = model.transcribe(
        path, task="translate", beam_size=1, vad_filter=True
    )
    return " ".join(s.text.strip() for s in segments)
