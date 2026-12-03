"""Crime insight extraction: Gemini LLM (free tier) with keyword fallback."""
import json
import os
import re

CATEGORIES = ["Robbery", "Assault", "Cybercrime", "Theft", "Domestic Violence",
              "Kidnapping", "Murder", "Harassment", "Fraud", "Accident", "Other"]

KEYWORDS = {
    "Robbery": ["robbed", "robbery", "snatched", "gun point", "looted"],
    "Assault": ["beat", "attacked", "assault", "hit me", "stabbed", "fight"],
    "Cybercrime": ["otp", "hacked", "online", "upi", "phishing", "scam link"],
    "Theft": ["stolen", "theft", "pickpocket", "burglary"],
    "Domestic Violence": ["husband beats", "in-laws", "domestic"],
    "Kidnapping": ["kidnap", "abducted", "missing child"],
    "Murder": ["murder", "killed", "dead body"],
    "Harassment": ["harass", "stalk", "threaten"],
    "Fraud": ["fraud", "cheated", "fake", "duped"],
    "Accident": ["accident", "collision", "hit and run"],
}
HIGH_RISK = ["gun", "knife", "bleeding", "stabbed", "kidnap", "murder", "dying", "killed"]


def extract_with_gemini(text: str, lang: str) -> dict:
    from google import genai
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    prompt = (
        "You analyse police complaint call transcripts (language code: "
        f"{lang}). First translate the transcript to English, then extract "
        "details. Return ONLY valid JSON with keys: english_translation, "
        f"category (one of {CATEGORIES}), location, suspect_description, "
        "weapon_used, victim_injured (true/false), time_of_incident, "
        "urgency (Low/Medium/High), summary (max 2 sentences), "
        "recommended_action. Use null when unknown.\n\n"
        f"Transcript:\n{text}"
    )
    resp = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    raw = re.sub(r"```json|```", "", resp.text).strip()
    return json.loads(raw)


def extract_with_rules(text: str) -> dict:
    t = text.lower()
    scores = {c: sum(k in t for k in kws) for c, kws in KEYWORDS.items()}
    category = max(scores, key=scores.get) if max(scores.values()) > 0 else "Other"
    loc = re.search(r"\b(?:near|at|in|opposite)\s+([A-Z][\w\s]{2,30})", text)
    return {
        "category": category,
        "location": loc.group(1).strip() if loc else None,
        "suspect_description": None,
        "weapon_used": next((w for w in ["gun", "knife", "rod", "stick"] if w in t), None),
        "victim_injured": any(w in t for w in ["injured", "bleeding", "hurt"]),
        "time_of_incident": None,
        "urgency": "High" if any(w in t for w in HIGH_RISK) else "Medium",
        "summary": text[:200],
        "recommended_action": "Dispatch nearest patrol unit and register FIR.",
    }


def extract_insights(text: str, lang: str, translate_fn=None):
    """Return (data, english_text, method_used)."""
    if os.getenv("GEMINI_API_KEY"):
        try:
            data = extract_with_gemini(text, lang)
            english = data.pop("english_translation", None) or text
            return data, english, "Gemini LLM (translation + extraction)"
        except Exception as e:  # fall back gracefully
            reason = f"Keyword fallback (Gemini error: {e})"
    else:
        reason = "Keyword fallback (no API key)"
    if lang == "en":
        english = text
    elif translate_fn:
        english = translate_fn()
    else:
        english = text
    return extract_with_rules(english), english, reason
