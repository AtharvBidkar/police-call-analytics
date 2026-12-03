# 🚓 Police Call Analytics – Crime Insight Extractor

An AI app that processes police complaint audio calls, transcribes them, translates them to English (if needed) and extracts structured, actionable crime insights to support rapid investigation.

## What it does
1. Accepts `.wav` / `.mp3` audio files (Streamlit UI)
2. Transcribes the speech in its original language and translates it to English
3. Detects the **complaint category** (Robbery, Assault, Cybercrime, Theft, Fraud, etc.)
4. Extracts additional insights useful for investigators
5. Shows results as a table and JSON (downloadable)

## Approach
```
Audio (.wav/.mp3)
   │
   ├── Engine A (default): Google Gemini – audio in, one call returns
   │        transcript + English translation + structured insights (JSON)
   │
   └── Engine B (offline option): faster-whisper (transcribe)
            → Gemini text extraction, or keyword rules if no API key
   ▼
Streamlit UI → table + JSON + download
```
- **Why Gemini for audio:** fast (no heavy model on a laptop CPU), handles multiple languages, and a single call covers transcription, translation and extraction. It has a free tier.
- **Why a Whisper option:** works offline for speech-to-text and acts as a fallback.
- **Structured output:** the model is asked for strict JSON with a fixed schema, so the UI can render it as table/JSON.
- **Fallback:** if no API key is set, keyword rules classify the complaint (less accurate).

## Extracted insights
| Field | Why it is useful |
|---|---|
| `category` | Routes the complaint to the right unit |
| `location` | Where to dispatch |
| `suspect_description` | Helps officers identify the suspect |
| `weapon_used` | Officer-safety / risk assessment |
| `victim_injured` | Decides whether medical help is needed |
| `time_of_incident` | Timeline of the incident |
| `urgency` | Low / Medium / High priority |
| `summary` | 2-line overview for quick reading |
| `recommended_action` | Suggested next step |

## Project structure
```
police-call-analytics/
├── app.py                # Streamlit UI
├── src/
│   ├── gemini_audio.py   # Gemini: audio → transcript + translation + insights
│   ├── transcribe.py     # Whisper (offline option)
│   └── extract.py        # Text-based extraction (Gemini / keyword fallback)
├── sample_output.json    # Example output
├── screenshots/          # App screenshots
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup
**Requirements:** Python 3.9+ and a free Gemini API key from https://aistudio.google.com (Get API key).

```bash
# 1. Clone the repo and enter the folder
git clone <your-repo-url>
cd police-call-analytics

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key
copy .env.example .env         # Windows   (Mac/Linux: cp .env.example .env)
# open .env and set GEMINI_API_KEY=your_key

# 5. Run
streamlit run app.py
```
Then open http://localhost:8501, upload an audio file and click **Analyse**.

> The Whisper engine downloads its model on first use (internet needed). Without a Gemini key, choose "Whisper" in the sidebar; extraction will use keyword rules.

## Sample output
Input: a 3:53 minute English emergency call. Processing time: ~37 seconds.

| Step | Screenshot |
|---|---|
| Upload & processing | ![upload](screenshots/01_upload_and_processing.png) |
| Transcript | ![transcript](screenshots/02_transcript.png) |
| English translation | ![translation](screenshots/03_english_translation.png) |
| Extracted insights | ![insights](screenshots/04_insights_table.png) |
| JSON output | ![json](screenshots/05_json_output.png) |

See also [`sample_output.json`](sample_output.json).

## Limitations
- Noisy audio can cause transcription errors, especially for proper nouns and names.
- LLM output can vary slightly between runs and must be verified by a human officer.
- Audio is sent to Google's servers when the Gemini engine is used; real police data would need a privacy-compliant, on-premise setup.
- Tested so far on an English sample call; other languages depend on model support.

## Future improvements
Speaker labels (dispatcher/caller), real-time streaming, incident map, database storage, complaint-trend dashboard.
