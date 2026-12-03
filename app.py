"""Police Call Analytics - Crime Insight Extractor (Streamlit UI)."""
import json
import os
import tempfile
import time

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Crime Insight Extractor", page_icon="🚓")
st.title("🚓 Police Call Analytics – Crime Insight Extractor")
st.write("Upload a complaint call → Transcribe → Translate → Extract insights")

has_key = bool(os.getenv("GEMINI_API_KEY"))
engine = st.sidebar.radio(
    "Speech engine",
    ["Gemini (fast, recommended)", "Whisper (offline, slower)"],
    index=0 if has_key else 1,
)
if engine.startswith("Gemini") and not has_key:
    st.sidebar.error("GEMINI_API_KEY missing in .env")
size = "base"
if engine.startswith("Whisper"):
    size = st.sidebar.selectbox("Whisper model size", ["tiny", "base", "small"], index=1)
    st.sidebar.caption("tiny/base = fast but less accurate for Marathi/Hindi.")

file = st.file_uploader("Upload complaint call audio (.wav / .mp3)", type=["wav", "mp3"])

if file and st.button("Analyse"):
    audio_bytes = file.getvalue()
    st.audio(audio_bytes)
    start = time.time()
    data, original, english, lang, method = None, "", "", "", ""

    try:
        with st.status("Processing...", expanded=True) as status:
            if engine.startswith("Gemini"):
                from src.gemini_audio import analyze_audio

                st.write("Sending audio to Gemini (transcribe + translate + extract)...")
                data, model = analyze_audio(audio_bytes, file.name)
                original = data.pop("transcript", "")
                english = data.pop("english_translation", "")
                lang = data.pop("detected_language", "unknown")
                method = f"Gemini audio analysis ({model})"
            else:
                from src.extract import extract_insights
                from src.transcribe import transcribe, translate_with_whisper

                suffix = os.path.splitext(file.name)[1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(audio_bytes)
                    path = tmp.name
                st.write("Transcribing with Whisper (first run downloads the model)...")
                lang, original = transcribe(path, size)
                st.write("Translating and extracting insights...")
                data, english, method = extract_insights(
                    original, lang, translate_fn=lambda: translate_with_whisper(path, size)
                )
            status.update(label=f"Done in {time.time() - start:.0f}s", state="complete")
    except Exception as e:
        st.error(f"Processing failed:\n\n{e}")
        st.stop()

    st.subheader("1. Transcript")
    st.caption(f"Detected language: {lang}")
    st.write(original)

    st.subheader("2. English translation")
    st.write(english)

    st.subheader("3. Extracted insights")
    st.caption(f"Method: {method}")
    c1, c2 = st.columns(2)
    c1.metric("Complaint category", str(data.get("category")))
    c2.metric("Urgency", str(data.get("urgency")))
    st.table({"Field": list(data.keys()), "Value": [str(v) for v in data.values()]})
    st.json(data)
    st.download_button("Download JSON", json.dumps(data, indent=2, ensure_ascii=False), "insights.json")
