"""Fast path: send the audio directly to Gemini.
One call returns transcript, English translation and all crime insights."""
import json
import os
import re

from src.extract import CATEGORIES

MIME = {".mp3": "audio/mp3", ".wav": "audio/wav"}
# Tried in order; first one that works is used.
FALLBACK_MODELS = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash"]

PROMPT = f"""You are an assistant for police complaint call analysis.
Listen to the attached audio call and return ONLY valid JSON (no markdown) with keys:
- detected_language: name of the spoken language (e.g. "Marathi")
- transcript: exact transcription in the ORIGINAL language and script
- english_translation: full English translation
- category: one of {CATEGORIES}
- location: where the incident happened (null if unknown)
- suspect_description: appearance/details of suspect(s) (null if unknown)
- weapon_used: weapon mentioned (null if none)
- victim_injured: true or false
- time_of_incident: when it happened (null if unknown)
- urgency: Low, Medium or High
- summary: max 2 sentences
- recommended_action: next step for the police
"""


def analyze_audio(audio_bytes: bytes, filename: str):
    """Return (result_dict, model_used). Raises RuntimeError with a clear message."""
    from google import genai
    from google.genai import types

    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not found. Check your .env file and restart the app.")
    ext = os.path.splitext(filename)[1].lower()
    part = types.Part.from_bytes(data=audio_bytes, mime_type=MIME.get(ext, "audio/mp3"))
    client = genai.Client(api_key=key)

    models = [os.getenv("GEMINI_MODEL")] + FALLBACK_MODELS
    errors = []
    for model in dict.fromkeys(m for m in models if m):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=[part, PROMPT],
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            raw = re.sub(r"```json|```", "", resp.text).strip()
            data = json.loads(raw)
            if isinstance(data, list):
                data = data[0]
            return data, model
        except Exception as e:  # try next model
            errors.append(f"{model}: {str(e)[:200]}")
    raise RuntimeError("Gemini failed.\n" + "\n".join(errors))
