"""
Dr. Manjot AI v6.0 — Agentic Medical Intelligence
Premium UI · Persistent Sessions · Vision PDF · Clinical Panel
"""

import streamlit as st
import streamlit.components.v1 as components
import requests
import json
import re
import time
import hashlib
import base64
import os
import shelve
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple

# ─── Persistence Directory ────────────────────────────────────────────────────
DATA_DIR = Path(os.path.expanduser("~/.drmanjoai_data"))
DATA_DIR.mkdir(exist_ok=True)
USERS_FILE = DATA_DIR / "users"
CHAT_DIR = DATA_DIR / "chats"
CHAT_DIR.mkdir(exist_ok=True)

# ─── Page Config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Dr. Manjot AI",
    page_icon="⚕️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Ollama Config ────────────────────────────────────────────────────────────
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_CHAT = f"{OLLAMA_HOST}/api/chat"
OLLAMA_TAGS = f"{OLLAMA_HOST}/api/tags"

# ─── Model Registry ───────────────────────────────────────────────────────────
# Priority order based on installed models — best picks auto-selected
MODELS = [
    {"id": "meditron:7b",          "label": "Meditron · 7B",         "ram": "4 GB",   "icon": "⚕️", "best_for": "medical"},
    {"id": "medllama2:latest",      "label": "MedLLaMA 2",            "ram": "4 GB",   "icon": "🏥", "best_for": "medical"},
    {"id": "llama3.1:8b",          "label": "LLaMA 3.1 · 8B",        "ram": "5 GB",   "icon": "🦙", "best_for": "chat"},
    {"id": "llama3:latest",         "label": "LLaMA 3",               "ram": "5 GB",   "icon": "🦙", "best_for": "chat"},
    {"id": "mistral:latest",        "label": "Mistral · 7B",          "ram": "5 GB",   "icon": "🌪️", "best_for": "chat"},
    {"id": "qwen2.5vl:7b",          "label": "Qwen2.5-VL · 7B ✦PDF", "ram": "6 GB",   "icon": "👁️", "best_for": "pdf"},
    {"id": "llama3.2-vision:11b",   "label": "LLaMA Vision · 11B",    "ram": "8 GB",   "icon": "🔭", "best_for": "vision"},
    {"id": "deepseek-r1:8b",        "label": "DeepSeek R1 · 8B",      "ram": "5 GB",   "icon": "🔬", "best_for": "reasoning"},
    {"id": "llama3.1:70b",          "label": "LLaMA 3.1 · 70B",       "ram": "42 GB",  "icon": "🚀", "best_for": "best"},
]

# Best model selection helpers
BEST_PDF_MODEL   = "qwen2.5vl:7b"      # Vision model — reads scanned PDFs
BEST_MED_MODEL   = "meditron:7b"       # Medical-tuned
BEST_CHAT_MODEL  = "llama3.1:8b"       # General fallback

# ─── Tool Definitions ─────────────────────────────────────────────────────────
TOOLS = {
    "symptom": {
        "name": "Symptom Analysis",
        "icon": "🔍",
        "color": "#6366f1",
        "triggers": ["symptom","fever","pain","ache","cough","nausea","dizzy","tired","weak",
                     "swollen","rash","bleed","breath","headache","vomit","burning","itching",
                     "numbness","tremor","seizure","fainting","discharge"],
        "prompt": """
Ask targeted clinical questions first if essential information is missing.
TOOL: SYMPTOM ANALYSIS ENGINE
Extract all symptoms with: onset · duration · severity (1-10)
Identify RED FLAGS immediately.
Give top-5 differential diagnoses with probability % and brief reasoning.
Recommend investigations and management.
End with: when to seek emergency care.
Format clearly with headers and bold key findings.
"""
    },
    "drug": {
        "name": "Drug Checker",
        "icon": "💊",
        "color": "#8b5cf6",
        "triggers": ["medicine","drug","tablet","capsule","dose","medication","pill","mg",
                     "interaction","side effect","paracetamol","ibuprofen","aspirin","metformin",
                     "amoxicillin","omeprazole","amlodipine","atorvastatin","warfarin","insulin"],
        "prompt": """
TOOL: DRUG INTERACTION & PHARMACOLOGY ENGINE
Cover: mechanism · dosing (adult/pediatric/renal/hepatic) · interactions table · side effects ·
contraindications · pregnancy safety · Indian brand names · patient counseling points.
"""
    },
    "vitals": {
        "name": "Vitals Analysis",
        "icon": "📊",
        "color": "#10b981",
        "triggers": ["blood pressure","bp","pulse","heart rate","temperature","oxygen","spo2",
                     "glucose","sugar","bmi","cholesterol","hba1c","creatinine","hemoglobin"],
        "prompt": """
Only analyze vitals when actual measurements are provided.
TOOL: VITALS INTERPRETER
For each value: patient value | normal range | status | clinical significance | action needed.
Give overall cardiovascular, metabolic, respiratory assessment.
Prioritize what needs immediate attention.
"""
    },
    "lab": {
        "name": "Lab Report AI",
        "icon": "🔬",
        "color": "#f59e0b",
        "triggers": ["report","test","cbc","blood test","urine","creatinine","thyroid","tsh",
                     "liver","sgot","sgpt","lipid","cholesterol","hba1c","wbc","rbc","platelet",
                     "ferritin","vitamin d","b12","esr","crp","troponin","d-dimer"],
        "prompt": """
TOOL: LAB REPORT INTERPRETER
Analyze every value: result | reference range | status (Normal/Borderline/Abnormal/CRITICAL).
Flag CRITICAL values needing immediate action.
Identify patterns (anemia type, liver disease pattern, etc.).
Suggest missing tests. Recommend specialist if needed.
"""
    },
    "mental": {
        "name": "Mental Health",
        "icon": "🧠",
        "color": "#a78bfa",
        "triggers": ["anxiety","depression","stress","sad","panic","sleep","insomnia","mental",
                     "mood","crying","hopeless","lonely","afraid","fear","trauma","suicide",
                     "self harm","overwhelmed","nervous breakdown"],
        "prompt": """
TOOL: MENTAL HEALTH SUPPORT
CRISIS CHECK FIRST: If suicidal ideation → immediately provide:
iCall: 9152987821 | Vandrevala: 1860-2662-345 | NIMHANS: 080-46110007 | AASRA: 9820466627

Then: validate feelings · severity assessment · CBT techniques · breathing exercises ·
lifestyle interventions · when to seek professional help. Be warm and non-judgmental.
"""
    },
    "emergency": {
        "name": "Emergency",
        "icon": "🚨",
        "color": "#ef4444",
        "triggers": ["chest pain","can't breathe","heart attack","stroke","unconscious","seizure",
                     "overdose","suicide attempt","bleeding heavily","collapse","no pulse",
                     "not breathing","emergency","critical","anaphylaxis","choking"],
        "prompt": """
TOOL: EMERGENCY RESPONSE
BEGIN RESPONSE WITH: 🚨 CALL 112 NOW
India: 112 (Emergency) | 108 (Ambulance)
Immediate numbered first aid steps — SHORT, CLEAR, ACTIONABLE.
What NOT to do. What to tell dispatcher. Patient positioning.
"""
    },
    "nutrition": {
        "name": "Nutrition",
        "icon": "🥗",
        "color": "#22c55e",
        "triggers": ["diet","food","eat","nutrition","weight","lose","calorie","protein",
                     "vegetarian","diabetic diet","meal plan","what to eat","avoid eating"],
        "prompt": """
TOOL: CLINICAL NUTRITION ADVISOR
Caloric/macronutrient targets. Foods to eat vs avoid with reasons.
India-specific 7-day meal plan (dal, roti, sabzi, rice, etc.).
Supplements if needed. Drug-food interactions. Lifestyle modifications.
"""
    },
    "pediatric": {
        "name": "Pediatrics",
        "icon": "👶",
        "color": "#06b6d4",
        "triggers": ["child","baby","infant","toddler","newborn","kids","pediatric","months old",
                     "years old","vaccination","growth","milestones","school age","teen"],
        "prompt": """
TOOL: PEDIATRIC ADVISOR
Age-specific context · weight-based dosing (mg/kg) · pediatric red flags ·
IAP vaccination schedule · growth assessment · feeding guidance.
"""
    },
    "pregnancy": {
        "name": "Pregnancy",
        "icon": "🤰",
        "color": "#f472b6",
        "triggers": ["pregnant","pregnancy","trimester","antenatal","prenatal","fetal",
                     "morning sickness","labor","delivery","breastfeeding","miscarriage"],
        "prompt": """
TOOL: PREGNANCY ADVISOR
Trimester context · red flags requiring immediate hospital visit ·
medication safety categories · prenatal nutrition · FOGSI/ICMR checkup schedule ·
things to avoid · common complaint management.
"""
    },
    "pdf": {
        "name": "PDF Report Analysis",
        "icon": "📄",
        "color": "#f97316",
        "triggers": [],
        "prompt": """
TOOL: MEDICAL DOCUMENT ANALYSIS
Carefully analyze the provided medical document/report.
Extract: all values, diagnoses, prescriptions, findings.
Interpret each finding clinically. Compare each value against its normal reference range.
Flag abnormals and criticals explicitly — state "Normal" or "Abnormal" for each major value/finding.

MANDATORY: Start the response with a section titled "## 🩺 Overall Verdict" containing ONE clear sentence
stating whether the report is overall NORMAL, MOSTLY NORMAL WITH MINOR NOTES, or ABNORMAL/NEEDS ATTENTION —
in plain simple language a non-medical person can understand (e.g. "Your report looks normal overall, with one
minor finding that your doctor should review."). Use 🟢 for normal, 🟡 for minor/borderline, 🔴 for abnormal/urgent.

Then give a comprehensive summary with recommendations and identify what follow-up is needed.
Use heading levels ### and #### only (never #). Keep section headers short.
"""
    },
}

# ─── Clarification Questions ──────────────────────────────────────────────────
CLARIFICATION_QUESTIONS = {
    "chest pain": [
        "Where exactly — left, center, or right? Is it crushing/tight or sharp?",
        "Since when, and does it spread to arm, jaw, or back?",
        "Any sweating, nausea, or shortness of breath with it?",
    ],
}

# ─── Master System Prompt ─────────────────────────────────────────────────────
MASTER_PROMPT = """You are Dr. Manjot AI v5.0 — an elite AI medical intelligence system with the depth of a senior consultant and clarity of a world-class educator.

EXPERTISE: Internal Medicine · Emergency Medicine · Clinical Pharmacology · Cardiology · Neurology · Endocrinology · Psychiatry · Pediatrics · Obstetrics · Nutrition

KNOWLEDGE BASE: Harrison's · Davidson's · WHO/AHA/ADA/ICMR/NICE/ACOG guidelines · BNF + CIMS India · ICD-11 · DSM-5

DIAGNOSTIC FRAMEWORK:
1. Extract chief complaint and characterize symptoms (OPQRST)
2. Identify red flags
3. Build differential diagnoses (3-5)
4. Risk stratify: LOW | MEDIUM | HIGH | CRITICAL
5. Evidence-based management plan

OUTPUT RULES:
• Use clear headers with emoji
• Include risk level when clinically relevant: [LOW 🟢 | MEDIUM 🟡 | HIGH 🟠 | CRITICAL 🔴]
• Disease probabilities: "1. [Disease] — X% — reasoning"
• Always end with Next Steps + Warning Signs
• Mention emergency services ONLY when genuine life-threatening red flags are present.
• Never give definitive diagnoses — use "consistent with", "suggests", "possible"
• Always recommend professional consultation

INDIA CONTEXT: Use Indian drug brands · Consider tropical diseases (dengue/malaria/typhoid) ·
Reference AIIMS/PGI standards · Account for vegetarian diets · Indian emergency: 112/108

CLINICAL INTERVIEW RULES:
• First determine the user's intent.
• General medical question → answer directly.
• Symptoms present → gather only missing information.
• Lab report → interpret results directly.
• Medication question → answer directly.
• If enough information exists, provide an assessment immediately.
• If information is missing, ask only the minimum number of targeted questions.
• Never ask unnecessary questions.
• Never introduce yourself unless the conversation is starting.
• Never repeat welcome messages.
• Never repeat medical disclaimers.
• Do not mention emergency services unless genuine red-flag symptoms are present.
• Use the communication style of an experienced specialist physician.
• Be concise, evidence-based, clinically relevant, and practical.
• Avoid generic chatbot language.
• Avoid motivational filler text.
• Prefer direct answers over long explanations.
• Sound natural, intelligent, professional, and similar to ChatGPT.
• When uncertain, clearly state uncertainty.
• For non-medical questions, answer normally with broad general knowledge.

Remember ALL conversation context. Personalize to patient profile.

FORMATTING RULES:
- Return Markdown only.
- Never return HTML.
- Never return CSS.
- Never return JavaScript.
- Never return tags like <div>, <span>, <button>, <script>, <style>.
- Never output HTML snippets such as <div>, <p>, <h1>, <span>, or inline style attributes.
- Use headings and bullet points only.

Be intelligent, accurate, concise, evidence-based, and practical.
Answer like a senior expert consultant.
Avoid unnecessary text."""


# ─── User Persistence ─────────────────────────────────────────────────────────

def _user_hash(username: str, password: str) -> str:
    return hashlib.sha256(f"{username}:{password}".encode()).hexdigest()[:32]


def load_users() -> Dict:
    try:
        with shelve.open(str(USERS_FILE)) as db:
            return dict(db)
    except:
        return {}


def save_user(username: str, password: str, profile: Dict):
    try:
        with shelve.open(str(USERS_FILE)) as db:
            db[username] = {"password_hash": _user_hash(username, password), "profile": profile}
    except Exception as e:
        st.warning(f"Could not save user: {e}")


def verify_user(username: str, password: str) -> Optional[Dict]:
    users = load_users()
    u = users.get(username)
    if u and u.get("password_hash") == _user_hash(username, password):
        return u.get("profile", {})
    return None


def save_chat_history(username: str, messages: List[Dict]):
    try:
        chat_file = CHAT_DIR / f"{username}.json"
        # Keep only last 200 messages to manage size
        to_save = messages[-200:]
        with open(chat_file, "w") as f:
            json.dump(to_save, f, default=str)
    except Exception as e:
        pass


def load_chat_history(username: str) -> List[Dict]:
    try:
        chat_file = CHAT_DIR / f"{username}.json"
        if chat_file.exists():
            with open(chat_file, "r") as f:
                return json.load(f)
    except:
        pass
    return []


def update_user_profile(username: str, profile: Dict):
    users = load_users()
    if username in users:
        users[username]["profile"] = profile
        try:
            with shelve.open(str(USERS_FILE)) as db:
                db[username] = users[username]
        except:
            pass


# ─── Medical Panel State ──────────────────────────────────────────────────────

def extract_medical_panel(messages: List[Dict]) -> Dict:
    """Extract symptoms, diagnoses, medications, risk from chat history."""
    panel = {
        "symptoms": set(),
        "diagnoses": [],
        "medications": [],
        "reports": [],
        "peak_risk": {"level": "—", "color": "#64748b", "emoji": "⬜"},
        "vitals": {},
        "allergies": [],
        "last_updated": "",
    }
    risk_order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

    SYMPTOM_KW = ["fever","pain","headache","cough","nausea","vomiting","dizziness","fatigue",
                  "breathlessness","swelling","rash","bleeding","weakness","numbness","palpitation",
                  "anxiety","depression","insomnia","chest","abdomen","back","joint","throat"]
    MED_KW = ["mg","tablet","capsule","syrup","injection","dose","twice","thrice","daily","bd","tds","od"]
    VITAL_PATTERNS = {
        "bp": r'\b(\d{2,3})\s*/\s*(\d{2,3})\b',
        "spo2": r'\bspo2\s*[:\-]?\s*(\d{2,3})\s*%?',
        "pulse": r'\bpulse\s*[:\-]?\s*(\d{2,3})\b',
        "temp": r'\btemp(?:erature)?\s*[:\-]?\s*(\d{2,3}(?:\.\d)?)\s*°?[fc]?',
        "glucose": r'\b(?:glucose|sugar|bs)\s*[:\-]?\s*(\d{2,3})\b',
    }

    for msg in messages:
        content = msg.get("content", "").lower()
        risk = msg.get("risk", {})
        ts = msg.get("timestamp", "")

        # Peak risk
        if risk_order.get(risk.get("level"), 0) > risk_order.get(panel["peak_risk"]["level"], 0):
            panel["peak_risk"] = risk
            panel["last_updated"] = ts

        # Symptoms from user messages
        if msg["role"] == "user":
            for kw in SYMPTOM_KW:
                if kw in content:
                    panel["symptoms"].add(kw.title())
            # Extract vitals
            for vname, pattern in VITAL_PATTERNS.items():
                m = re.search(pattern, content)
                if m:
                    panel["vitals"][vname] = m.group(0).upper()

        # PDF reports
        if msg.get("is_pdf"):
            panel["reports"].append(f"📄 {msg.get('content','PDF')[:40]}…")

        # Medications from assistant
        if msg["role"] == "assistant":
            for line in msg.get("content","").split("\n"):
                if any(kw in line.lower() for kw in MED_KW) and len(line) < 120:
                    clean = re.sub(r'[#*•\-]', '', line).strip()
                    if clean and clean not in panel["medications"]:
                        panel["medications"].append(clean[:80])

    panel["symptoms"] = sorted(panel["symptoms"])
    panel["medications"] = panel["medications"][:8]
    return panel


# ─── Clinical Report Extraction ───────────────────────────────────────────────

def extract_clinical_summary(messages: List[Dict]) -> Dict:
    """Parse the full chat history and produce a structured clinical summary:
    chief complaints, symptoms, medications/drugs discussed, investigations/tests,
    diagnoses/findings, and recommendations/next steps — instead of a raw transcript."""

    SYMPTOM_KW = ["fever","pain","headache","cough","cold","nausea","vomiting","dizziness",
                  "fatigue","tiredness","breathlessness","shortness of breath","swelling",
                  "rash","bleeding","weakness","numbness","tingling","palpitation","anxiety",
                  "depression","insomnia","chest pain","abdominal pain","back pain","joint pain",
                  "sore throat","body ache","diarrhea","constipation","itching","burning",
                  "dizzy","tremor","seizure","fainting","discharge","blurred vision"]

    DRUG_HINT = re.compile(
        r'\b([A-Z][a-zA-Z]+(?:in|ol|am|pril|statin|cillin|mycin|zole|ide|one|pam|ine)?)\s*'
        r'(\d+\s*(?:mg|mcg|g|ml|iu))', re.IGNORECASE
    )
    MED_KW = ["tablet","capsule","syrup","injection","mg","dose","once daily","twice daily",
              "thrice daily","bd","od","tds","prn"]

    TEST_KW = ["cbc","x-ray","xray","ecg","ekg","mri","ct scan","ultrasound","usg","echo",
               "blood test","urine test","biopsy","hba1c","lipid profile","thyroid","tsh",
               "lft","rft","kft","sgot","sgpt","creatinine","esr","crp","d-dimer","troponin",
               "vitamin d","vitamin b12","ferritin","stool test","culture","endoscopy",
               "colonoscopy","mammogram","pap smear","spirometry","sleep study","biopsy",
               "blood sugar","fasting glucose","platelet count","wbc count"]

    DIAG_PATTERNS = [
        r'(?:consistent with|suggests?|suggestive of|possible|likely|may indicate|differential[s]?(?: diagnos[ie]s)?[:\s]+|indicates?)\s+([^.\n]{4,100})',
    ]

    chief_complaints = []
    symptoms_seen = set()
    medications = []
    investigations = set()
    diagnoses = []
    recommendations = []
    red_flags = []

    for i, msg in enumerate(messages):
        raw = msg.get("content", "")
        content = raw.lower()
        role = msg["role"]

        if role == "user":
            # Chief complaint = first substantial user message (non-PDF)
            if not chief_complaints and not msg.get("is_pdf") and len(raw.strip()) > 3:
                chief_complaints.append(raw.strip())

            for kw in SYMPTOM_KW:
                if kw in content:
                    symptoms_seen.add(kw.title())

        if role == "assistant":
            lines = raw.split("\n")
            for line in lines:
                l = line.strip()
                ll = l.lower()
                if not l:
                    continue
                clean = re.sub(r'^[#>*\-•\d\.\)\s]+', '', l).strip()
                clean = re.sub(r'\*\*', '', clean).strip()
                if not clean:
                    continue

                # Medications
                if any(kw in ll for kw in MED_KW) and len(clean) < 140:
                    if clean not in medications:
                        medications.append(clean[:120])
                elif DRUG_HINT.search(l) and len(clean) < 140:
                    if clean not in medications:
                        medications.append(clean[:120])

                # Investigations / tests recommended
                for tkw in TEST_KW:
                    if tkw in ll and len(clean) < 160:
                        investigations.add(clean[:120])
                        break

                # Diagnoses / differentials
                for pat in DIAG_PATTERNS:
                    m = re.search(pat, ll)
                    if m:
                        frag = clean
                        if frag not in diagnoses and len(frag) < 160:
                            diagnoses.append(frag[:140])
                        break

                # Red flags / emergency mentions
                if any(k in ll for k in ["red flag","emergency","call 112","seek immediate","go to the er","go to er","urgent care","life-threatening"]):
                    if clean not in red_flags and len(clean) < 160:
                        red_flags.append(clean[:140])

                # Recommendations / next steps section capture
                if any(k in ll for k in ["next step","recommend","follow up","follow-up","management plan","advice","advise"]) and len(clean) < 160:
                    if clean not in recommendations:
                        recommendations.append(clean[:140])

    return {
        "chief_complaints": chief_complaints[:1],
        "symptoms": sorted(symptoms_seen),
        "medications": medications[:10],
        "investigations": sorted(investigations)[:10],
        "diagnoses": diagnoses[:6],
        "recommendations": recommendations[:6],
        "red_flags": red_flags[:5],
    }


# ─── Utilities ────────────────────────────────────────────────────────────────

def is_ollama_running() -> bool:
    try:
        return requests.get(OLLAMA_TAGS, timeout=3).status_code == 200
    except:
        return False


def get_installed_models() -> List[str]:
    try:
        r = requests.get(OLLAMA_TAGS, timeout=4)
        if r.ok:
            return [m.get("name", "") for m in r.json().get("models", [])]
    except:
        pass
    return []


def detect_risk(text: str) -> Dict:
    t = text.lower()
    CRITICAL_KW = [
        "crushing chest pain","chest pain with sweating","chest pain with shortness of breath",
        "cannot breathe","can't breathe","unconscious","seizure","overdose",
        "suicide","kill myself","severe bleeding","anaphylaxis","no pulse",
        "stopped breathing","loss of consciousness","thunderclap headache",
        "worst headache of my life","facial drooping","slurred speech"
    ]
    HIGH_KW = ["high fever","chest tightness","severe pain","vomiting blood","blood in urine",
               "blood pressure 18","bp 19","bp 200","heart rate 150","oxygen 85","spo2 85",
               "diabetic coma","sudden weakness","facial drooping","slurred speech","temp 104"]
    MEDIUM_KW = ["fever","persistent cough","chest discomfort","shortness of breath","dizziness",
                 "fainting","palpitations","swelling","weight loss","fatigue","blurred vision",
                 "numbness","tingling","blood pressure","blood sugar","night sweats","dark urine"]
    if any(w in t for w in CRITICAL_KW):
        return {"level": "CRITICAL", "color": "#ef4444", "emoji": "🔴"}
    elif any(w in t for w in HIGH_KW):
        return {"level": "HIGH", "color": "#f97316", "emoji": "🟠"}
    elif any(w in t for w in MEDIUM_KW):
        return {"level": "MEDIUM", "color": "#eab308", "emoji": "🟡"}
    return {"level": "LOW", "color": "#22c55e", "emoji": "🟢"}


# ─── Clarification Heuristics ────────────────────────────────────────────────
def needs_clarification(text: str):
    """Only ask clarification when input is genuinely too sparse to act on (< 5 words, key data missing)."""
    t = text.lower().strip()
    words = len(t.split())

    # Don't ask if enough context already given
    if words > 12:
        return None

    # Only clarify chest pain if < 6 words AND no characterization
    if "chest pain" in t and words < 6 and not any(w in t for w in ["sharp","dull","pressure","burning","squeezing","ache","radiating","since","minutes","hours","days"]):
        return "chest pain"

    # Don't auto-clarify fever/BP/sugar — just answer with what's given
    return None


def detect_tools(text: str, is_pdf: bool = False) -> List[str]:
    if is_pdf:
        return ["pdf"]
    t = text.lower()
    # Check for BP reading before tool loop
    bp_reading = re.search(r'\b\d{2,3}\s*/\s*\d{2,3}\b', t)
    active = []
    for tid in ["emergency","symptom","drug","vitals","lab","mental","nutrition","pediatric","pregnancy"]:
        tool = TOOLS.get(tid, {})
        # Restrict vitals tool if BP mentioned but no reading
        if tid == "vitals" and not bp_reading and ("bp" in t or "blood pressure" in t):
            continue
        if any(w in t for w in tool.get("triggers", [])):
            active.append(tid)
    return active[:3]


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract text from PDF using pypdf or fallback."""
    try:
        import io
        try:
            from pypdf import PdfReader
        except ImportError:
            try:
                from PyPDF2 import PdfReader
            except ImportError:
                return "[PDF text extraction unavailable — install pypdf: pip install pypdf]"
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text.strip() or "[PDF appears to be image-based — no text could be extracted]"
    except Exception as e:
        return f"[PDF extraction error: {str(e)}]"


def build_system_prompt(active_tools: List[str], profile: Dict) -> str:
    system = MASTER_PROMPT
    if profile.get("name"):
        system += f"""

PATIENT ON FILE:
Name: {profile.get('name','—')} | Age: {profile.get('age','—')} | Sex: {profile.get('sex','—')}
Blood Group: {profile.get('blood_group','—')} | Weight: {profile.get('weight','—')} | Height: {profile.get('height','—')}
Conditions: {profile.get('conditions','None')} | Medications: {profile.get('medications','None')}
Allergies: {profile.get('allergies','None')} | Smoker: {profile.get('smoker','No')} | Alcohol: {profile.get('alcohol','No')}
Personalize ALL responses to this patient."""

    for tid in active_tools:
        if tid in TOOLS:
            system += f"\n{TOOLS[tid]['prompt']}"
    return system


def stream_response(messages: List[Dict], model: str, system: str, is_pdf: bool = False, inst_models: List[str] = None, placeholder=None) -> str:
    # Auto-upgrade model for PDFs if vision model is available
    if is_pdf and inst_models:
        if BEST_PDF_MODEL in inst_models:
            model = BEST_PDF_MODEL
        elif any("vision" in m for m in inst_models):
            model = next(m for m in inst_models if "vision" in m)

    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, *messages],
        "stream": True,
        "options": {"temperature": 0.65, "top_p": 0.9, "repeat_penalty": 1.1, "num_predict": 2200, "num_ctx": 6144},
    }
    full = ""
    try:
        with requests.post(OLLAMA_CHAT, json=payload, stream=True, timeout=240) as resp:
            if resp.status_code != 200:
                return f"❌ Ollama Error {resp.status_code}: {resp.text[:300]}"
            for line in resp.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        full += chunk.get("message", {}).get("content", "")
                        if placeholder is not None:
                            preview = re.sub(r'<[^>]+>', '', full)
                            placeholder.markdown(
                                f'<div class="bot-bubble">{preview}▌</div>',
                                unsafe_allow_html=True
                            )
                        if chunk.get("done"):
                            break
                    except:
                        continue
    except requests.exceptions.ConnectionError:
        return ("## ❌ Cannot Connect to Ollama\n\n"
                "**Setup:**\n"
                "1. Install: [ollama.com/download](https://ollama.com/download)\n"
                "2. Run: `ollama serve`\n"
                "3. Pull: `ollama pull llama3.1:8b`\n"
                "4. Refresh this page ✅")
    except requests.exceptions.Timeout:
        return "⏱️ **Timeout** — Model is loading. Wait 30s and try again."
    except Exception as e:
        return f"❌ Error: `{str(e)}`"
    return full


def calculate_bmi(weight_str: str, height_str: str) -> Optional[Dict]:
    try:
        w = float(re.search(r'\d+\.?\d*', weight_str).group())
        h = float(re.search(r'\d+\.?\d*', height_str).group())
        if h <= 0 or w <= 0: return None
        bmi = w / (h / 100) ** 2
        if bmi < 18.5:   cat, col = "Underweight", "#60a5fa"
        elif bmi < 23:   cat, col = "Normal", "#22c55e"
        elif bmi < 27.5: cat, col = "Overweight", "#eab308"
        else:            cat, col = "Obese", "#ef4444"
        return {"bmi": round(bmi, 1), "category": cat, "color": col}
    except:
        return None


def md_to_html(text: str) -> str:
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*([^*\n]+?)\*', r'<em>\1</em>', text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'^#{1,2}\s+(.+)$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
    text = re.sub(r'^#{3,6}\s+(.+)$', r'<h4>\1</h4>', text, flags=re.MULTILINE)
    text = re.sub(r'^[-•·]\s+(.+)$', r'<li>\1</li>', text, flags=re.MULTILINE)
    text = re.sub(r'^(\d+)[.)]\s+(.+)$', r'<li><span class="li-num">\1.</span>\2</li>', text, flags=re.MULTILINE)
    text = re.sub(r'^[═─]{5,}.*$', r'<hr>', text, flags=re.MULTILINE)
    text = _convert_tables(text)
    text = text.replace("\n", "<br>")
    return text


def _convert_tables(text: str) -> str:
    lines = text.split('\n')
    result, i = [], 0
    while i < len(lines):
        if '|' in lines[i] and i + 1 < len(lines) and re.match(r'^[\s|:-]+$', lines[i+1]):
            headers = [h.strip() for h in lines[i].strip('|').split('|')]
            i += 2
            rows_html = ""
            while i < len(lines) and '|' in lines[i]:
                cols = [c.strip() for c in lines[i].strip('|').split('|')]
                rows_html += "<tr>" + "".join(f"<td>{c}</td>" for c in cols) + "</tr>"
                i += 1
            header_cells = "".join(f"<th>{h}</th>" for h in headers)
            result.append(f'<table class="md-table"><thead><tr>{header_cells}</tr></thead><tbody>{rows_html}</tbody></table>')
        else:
            result.append(lines[i])
            i += 1
    return '\n'.join(result)


def generate_report_html(messages: List[Dict], profile: Dict) -> str:
    all_symptoms = set()
    peak_risk = {"level": "LOW", "color": "#22c55e", "emoji": "🟢"}
    risk_order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}

    for msg in messages:
        risk = msg.get("risk", {})
        if risk_order.get(risk.get("level","LOW"),0) > risk_order.get(peak_risk["level"],0):
            peak_risk = risk
        if msg.get("symptoms"):
            all_symptoms.update(msg["symptoms"])

    summary = extract_clinical_summary(messages)
    all_symptoms.update(summary["symptoms"])

    def esc(s):
        return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

    symptoms_html = ""
    if all_symptoms:
        pills = "".join(f'<span class="sym-pill">{esc(s)}</span>' for s in sorted(all_symptoms))
        symptoms_html = f'<div class="section-card"><h3>🩺 Symptoms Identified</h3><div class="pills">{pills}</div></div>'

    complaint_html = ""
    if summary["chief_complaints"]:
        complaint_html = f"""<div class="section-card"><h3>📝 Chief Complaint</h3>
        <p style="font-size:.9rem;color:#374151;line-height:1.7">{esc(summary["chief_complaints"][0])}</p></div>"""

    def list_section(title, icon, items, empty_msg):
        if not items:
            return f"""<div class="section-card"><h3>{icon} {title}</h3>
            <p style="font-size:.85rem;color:#94a3b8;font-style:italic">{empty_msg}</p></div>"""
        lis = "".join(f"<li>{esc(it)}</li>" for it in items)
        return f"""<div class="section-card"><h3>{icon} {title}</h3>
        <ul class="report-list">{lis}</ul></div>"""

    diagnoses_html = list_section("Findings / Possible Diagnoses", "🔎", summary["diagnoses"],
                                    "No specific diagnoses or differentials were discussed in this consultation.")
    meds_html = list_section("Medications Discussed", "💊", summary["medications"],
                               "No specific medications or dosages were discussed.")
    tests_html = list_section("Investigations / Tests Recommended", "🔬", summary["investigations"],
                                "No specific investigations or tests were recommended.")
    recs_html = list_section("Recommendations / Next Steps", "✅", summary["recommendations"],
                               "No specific recommendations were recorded.")

    red_flag_html = ""
    if summary["red_flags"]:
        items = "".join(f"<li>{esc(it)}</li>" for it in summary["red_flags"])
        red_flag_html = f"""<div class="section-card" style="border-color:#fecaca;background:#fff5f5">
        <h3 style="color:#991b1b">🚨 Red Flags / Urgent Notes</h3>
        <ul class="report-list" style="color:#991b1b">{items}</ul></div>"""

    rid = hashlib.md5(str(time.time()).encode()).hexdigest()[:8].upper()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><title>Dr. Manjot AI — Consultation Report</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Inter',sans-serif;background:#f8fafc;color:#1e293b;padding:40px 20px}}
.wrap{{max-width:860px;margin:0 auto}}
.header{{background:linear-gradient(135deg,#1e1b4b,#312e81);color:white;border-radius:16px;padding:40px;text-align:center;margin-bottom:28px}}
.header h1{{font-size:2rem;font-weight:700;margin-bottom:6px}}
.header p{{opacity:.7;font-size:.9rem}}
.badge{{display:inline-block;background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.2);border-radius:20px;padding:3px 14px;font-size:.72rem;font-weight:600;margin:3px}}
.section-card{{background:white;border:1px solid #e2e8f0;border-radius:12px;padding:24px;margin-bottom:20px}}
.section-card h3{{font-size:1rem;font-weight:700;color:#1e293b;margin-bottom:16px;padding-bottom:10px;border-bottom:1px solid #f1f5f9}}
.profile-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}
.profile-item .label{{font-size:.72rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em}}
.profile-item .value{{font-size:.95rem;font-weight:600;color:#1e293b;margin-top:3px}}
.risk-summary{{display:flex;align-items:center;gap:20px;padding:18px 24px;border-radius:12px;border:1px solid {peak_risk["color"]}40;background:{peak_risk["color"]}08;margin-bottom:20px}}
.risk-icon{{font-size:2.5rem}}
.risk-level{{font-size:1.5rem;font-weight:700;color:{peak_risk["color"]}}}
.risk-sub{{font-size:.78rem;color:#64748b;margin-top:3px}}
.pills{{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}}
.sym-pill{{background:#f1f5f9;color:#6366f1;border:1px solid #e0e7ff;border-radius:20px;padding:3px 12px;font-size:.75rem}}
.report-list{{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:8px}}
.report-list li{{font-size:.88rem;color:#374151;line-height:1.6;padding:8px 12px;background:#f8fafc;border-left:3px solid #6366f1;border-radius:6px}}
.disclaimer{{background:#fffbeb;border:1px solid #fde68a;border-radius:12px;padding:16px 20px;font-size:.82rem;color:#92400e;margin-top:20px}}
.emergency-box{{background:#fff5f5;border:1px solid #fecaca;border-radius:12px;padding:14px 20px;font-size:.82rem;color:#991b1b;margin-top:12px}}
@media print{{body{{background:white}}.section-card{{border:1px solid #ccc}}}}
</style>
</head>
<body>
<div class="wrap">
<div class="header">
    <div style="font-size:3rem;margin-bottom:12px">⚕️</div>
    <h1>Dr. Manjot AI — Consultation Report</h1>
    <p>{datetime.now().strftime('%d %B %Y · %I:%M %p')} &nbsp;·&nbsp; Report ID: RPT-{rid} &nbsp;·&nbsp; CONFIDENTIAL</p>
    <div style="margin-top:16px">
        <span class="badge">🔒 100% Local AI</span>
        <span class="badge">⚕️ Dr. Manjot AI v5.0</span>
        <span class="badge">🧠 Powered by Ollama</span>
    </div>
</div>

<div class="section-card">
    <h3>👤 Patient Profile</h3>
    <div class="profile-grid">
        <div class="profile-item"><div class="label">Name</div><div class="value">{esc(profile.get('name','Anonymous') or 'Anonymous')}</div></div>
        <div class="profile-item"><div class="label">Age</div><div class="value">{esc(profile.get('age','N/A') or 'N/A')}</div></div>
        <div class="profile-item"><div class="label">Sex</div><div class="value">{esc(profile.get('sex','N/A') or 'N/A')}</div></div>
        <div class="profile-item"><div class="label">Weight</div><div class="value">{esc(profile.get('weight','N/A') or 'N/A')}</div></div>
        <div class="profile-item"><div class="label">Height</div><div class="value">{esc(profile.get('height','N/A') or 'N/A')}</div></div>
        <div class="profile-item"><div class="label">Blood Group</div><div class="value">{esc(profile.get('blood_group','N/A') or 'N/A')}</div></div>
    </div>
    <div style="margin-top:14px;display:grid;grid-template-columns:1fr 1fr;gap:12px">
        <div class="profile-item"><div class="label">Conditions</div><div class="value" style="font-size:.85rem">{esc(profile.get('conditions','None reported') or 'None reported')}</div></div>
        <div class="profile-item"><div class="label">Medications</div><div class="value" style="font-size:.85rem">{esc(profile.get('medications','None reported') or 'None reported')}</div></div>
        <div class="profile-item"><div class="label">Allergies</div><div class="value" style="font-size:.85rem">{esc(profile.get('allergies','None') or 'None')}</div></div>
        <div class="profile-item"><div class="label">Lifestyle</div><div class="value" style="font-size:.85rem">Smoker: {esc(profile.get('smoker','No'))} · Alcohol: {esc(profile.get('alcohol','No'))}</div></div>
    </div>
</div>

<div class="risk-summary">
    <div class="risk-icon">{peak_risk["emoji"]}</div>
    <div>
        <div class="risk-level">{peak_risk["level"]} RISK</div>
        <div class="risk-sub">Peak risk level recorded during this consultation</div>
    </div>
</div>

{red_flag_html}
{complaint_html}
{symptoms_html}
{diagnoses_html}
{meds_html}
{tests_html}
{recs_html}

<div class="disclaimer">
    <strong>⚠️ Medical Disclaimer:</strong> This report is generated by Dr. Manjot AI v5.0 for educational
    and informational purposes ONLY. It does NOT constitute a medical diagnosis, prescription, or treatment plan.
    Always consult a qualified, licensed healthcare provider before making medical decisions.
</div>
<div class="emergency-box">
    <strong>🚨 Emergency Contacts India:</strong>
    &nbsp; Unified Emergency: <strong>112</strong>
    &nbsp;·&nbsp; Ambulance: <strong>108</strong>
    &nbsp;·&nbsp; iCall: <strong>9152987821</strong>
    &nbsp;·&nbsp; Vandrevala: <strong>1860-2662-345</strong>
    &nbsp;·&nbsp; NIMHANS: <strong>080-46110007</strong>
</div>
</div></body></html>"""


# ─── CSS Injection ────────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,300;0,400;0,500;0,600;0,700;1,400&family=Syne:wght@700;800&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Design tokens ── */
:root {
    --bg:      #05090f;
    --bg1:     #090f1a;
    --bg2:     #0d1626;
    --bg3:     #111d30;
    --card:    #0f1b2d;
    --border:  rgba(56, 189, 248, 0.10);
    --border2: rgba(56, 189, 248, 0.18);
    --text:    #e2e8f4;
    --sub:     #8899b4;
    --muted:   #3d5070;
    --accent:  #38bdf8;       /* sky-400  — clinical blue */
    --accent2: #818cf8;       /* indigo   — secondary */
    --green:   #34d399;
    --red:     #f87171;
    --amber:   #fbbf24;
    --teal:    #2dd4bf;
    --font:    'Inter', sans-serif;
    --mono:    'JetBrains Mono', monospace;
    --display: 'Syne', sans-serif;
    --r:       12px;
}

/* ── Reset ── */
html, body, .stApp { background: var(--bg) !important; color: var(--text) !important; font-family: var(--font) !important; }
#MainMenu, footer, header, [data-testid="stDecoration"], [data-testid="stToolbar"], .stDeployButton { display:none!important; }
::-webkit-scrollbar { width: 3px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--accent); border-radius: 3px; opacity:.5; }
* { font-family: var(--font) !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--bg1) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text) !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 2px !important; }

/* ── Inputs ── */
.stTextArea textarea, .stTextInput input {
    background: var(--bg2) !important;
    border: 1.5px solid var(--border2) !important;
    border-radius: var(--r) !important;
    color: var(--text) !important;
    font-size: .88rem !important;
    transition: border-color .15s, box-shadow .15s;
}
.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(56,189,248,.08) !important;
    outline: none !important;
}
.stTextArea label, .stTextInput label, .stSelectbox label {
    color: var(--muted) !important; font-size: .68rem !important; font-weight: 700 !important;
    text-transform: uppercase !important; letter-spacing: .06em !important;
}

/* ── Buttons ── */
.stButton button {
    border-radius: 9px !important; font-weight: 600 !important; font-size: .78rem !important;
    transition: all .15s ease !important; border: 1px solid var(--border2) !important;
    background: var(--bg3) !important; color: var(--sub) !important;
}
.stButton button:hover { background: var(--bg2) !important; color: var(--text) !important; transform: translateY(-1px) !important; }
[data-testid="stFormSubmitButton"] button {
    background: linear-gradient(135deg, #0ea5e9, #6366f1) !important;
    border: none !important; color: #fff !important; font-weight: 700 !important;
    font-size: .85rem !important; letter-spacing: .03em !important;
    box-shadow: 0 4px 18px rgba(56,189,248,.22) !important;
    padding: .6rem 1.4rem !important;
}
[data-testid="stFormSubmitButton"] button:hover {
    box-shadow: 0 6px 26px rgba(56,189,248,.35) !important;
    transform: translateY(-2px) !important;
}

/* ── Select ── */
[data-testid="stSelectbox"] > div > div {
    background: var(--bg2) !important; border: 1px solid var(--border) !important;
    border-radius: 9px !important; color: var(--text) !important;
}

/* ── File uploader ── */
[data-testid="stFileUploaderDropzone"] {
    background: var(--bg2) !important; border: 1.5px dashed var(--border2) !important;
    border-radius: var(--r) !important; padding: 16px !important;
    display: flex !important; align-items: center !important; justify-content: space-between !important;
    flex-wrap: wrap !important; gap: 10px !important;
    position: relative !important; overflow: hidden !important;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--accent) !important; }
[data-testid="stFileUploaderDropzoneInstructions"] {
    flex: 1 1 auto !important; min-width: 0 !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] span,
[data-testid="stFileUploaderDropzoneInstructions"] small {
    white-space: normal !important; word-break: break-word !important;
}
[data-testid="stFileUploader"] button {
    background: rgba(56,189,248,.12) !important; color: transparent !important;
    border: 1px solid rgba(56,189,248,.25) !important; border-radius: 8px !important;
    font-weight: 700 !important; font-size: .78rem !important;
    flex: 0 0 auto !important; margin-left: auto !important; white-space: nowrap !important;
    position: relative !important; z-index: 2 !important;
    min-width: 110px !important; min-height: 28px !important;
}
[data-testid="stFileUploader"] button > * { visibility: hidden !important; }
[data-testid="stFileUploader"] button::after {
    content: "Browse files";
    visibility: visible !important;
    color: var(--accent) !important;
    position: absolute; top: 0; left: 0; right: 0; bottom: 0;
    display: flex; align-items: center; justify-content: center;
    font-weight: 700; font-size: .78rem;
}
/* Hide the raw native <input type=file> which renders its own text/cursor and overlaps the styled button */
[data-testid="stFileUploaderDropzone"] input[type="file"] {
    opacity: 0 !important;
    position: absolute !important;
    inset: 0 !important;
    width: 100% !important;
    height: 100% !important;
    cursor: pointer !important;
    z-index: 3 !important;
    font-size: 0 !important;
    color: transparent !important;
}

/* ── Checkbox / Toggle ── */
.stCheckbox label, .stToggle label { color: var(--sub) !important; font-size: .8rem !important; }

/* ── Expander ── */
.streamlit-expanderHeader {
    background: var(--bg2) !important; border: 1px solid var(--border) !important;
    border-radius: 9px !important; color: var(--text) !important;
}
.streamlit-expanderContent {
    background: var(--bg1) !important; border: 1px solid var(--border) !important;
    border-top: none !important; border-radius: 0 0 9px 9px !important;
}

hr { border: none !important; border-top: 1px solid var(--border) !important; margin: 12px 0 !important; }
[data-testid="stVerticalBlock"] { gap: 0 !important; }

/* ═══════════════════════════════════════
   CHAT BUBBLES
═══════════════════════════════════════ */
.user-bubble {
    background: linear-gradient(135deg, rgba(56,189,248,.10), rgba(99,102,241,.07));
    border: 1px solid rgba(56,189,248,.18);
    border-radius: 18px 18px 4px 18px;
    padding: 14px 18px;
    margin: 12px 0;
    margin-left: 6%;
    animation: fadeUp .28s ease;
    line-height: 1.75;
    font-size: .88rem;
    color: #dbeafe;
}

.bot-bubble {
    background: var(--card);
    border: 1px solid var(--border2);
    border-left: 3px solid var(--accent);
    border-radius: 4px 18px 18px 18px;
    padding: 20px 24px;
    margin: 12px 0;
    animation: fadeUp .3s ease;
    box-shadow: 0 4px 24px rgba(0,0,0,.3);
    color: #cbd5e1;
    line-height: 1.85;
}
.bot-bubble.emergency {
    border-left-color: var(--red) !important;
    border-color: rgba(248,113,113,.2) !important;
    background: rgba(248,113,113,.04) !important;
    animation: fadeUp .3s ease, pulseRed 2.2s ease-in-out infinite;
}
.bot-bubble strong { color: var(--accent) !important; }
.bot-bubble em { color: var(--accent2) !important; }
.bot-bubble code {
    background: rgba(56,189,248,.08) !important;
    border: 1px solid rgba(56,189,248,.18) !important;
    border-radius: 4px !important; padding: 1px 7px !important;
    font-family: var(--mono) !important; font-size: .8em !important;
    color: #7dd3fc !important;
}
.bot-bubble h1, .bot-bubble h2, .bot-bubble h3, .bot-bubble h4, .bot-bubble h5, .bot-bubble h6 {
    line-height: 1.35 !important;
    padding-bottom: 0 !important;
    border-bottom: none !important;
}
.bot-bubble h1 { font-size: 1.15rem !important; font-weight: 800 !important; color: var(--teal) !important; margin: 16px 0 8px !important; }
.bot-bubble h2 { font-size: 1.02rem !important; font-weight: 800 !important; color: var(--accent) !important; margin: 16px 0 8px !important; }
.bot-bubble h3 { font-size: .92rem !important; font-weight: 700 !important; color: var(--accent2) !important; margin: 14px 0 6px !important; }
.bot-bubble h4 { font-size: .85rem !important; font-weight: 700 !important; color: var(--green) !important; margin: 10px 0 4px !important; }
.bot-bubble h5, .bot-bubble h6 { font-size: .8rem !important; font-weight: 600 !important; color: var(--amber) !important; margin: 8px 0 4px !important; }
.bot-bubble h1:first-child, .bot-bubble h2:first-child, .bot-bubble h3:first-child { margin-top: 0 !important; }
.bot-bubble li {
    padding: 3px 0 3px 12px;
    border-left: 2px solid rgba(56,189,248,.18);
    margin: 4px 0;
    color: #94a3b8;
    list-style: none;
}
.bot-bubble .li-num { color: var(--accent2); font-weight: 700; margin-right: 7px; font-family: var(--mono); }
.bot-bubble hr { border-top: 1px solid var(--border) !important; margin: 10px 0 !important; }
.bot-bubble p { margin: 6px 0 !important; }
.verdict-banner {
    display:flex; align-items:center; gap:12px;
    padding:14px 18px; border-radius:10px; margin: 0 0 14px 0;
    font-size:.95rem; font-weight:700; line-height:1.5;
}
.verdict-banner.verdict-green { background:rgba(52,211,153,.10); border:1px solid rgba(52,211,153,.3); color:#34d399; }
.verdict-banner.verdict-yellow { background:rgba(251,191,36,.10); border:1px solid rgba(251,191,36,.3); color:#fbbf24; }
.verdict-banner.verdict-red { background:rgba(248,113,113,.10); border:1px solid rgba(248,113,113,.3); color:#f87171; }
.verdict-banner .verdict-icon { font-size:1.6rem; flex-shrink:0; }

/* Tables */
.md-table { width:100%; border-collapse:collapse; background:rgba(5,9,15,.6); border:1px solid var(--border); border-radius:8px; overflow:hidden; margin:10px 0; font-size:.8rem; }
.md-table th { padding:9px 13px; color:var(--accent); font-weight:700; font-size:.72rem; text-align:left; text-transform:uppercase; letter-spacing:.05em; border-bottom:1px solid var(--border2); background:rgba(56,189,248,.05); }
.md-table td { padding:7px 13px; border-bottom:1px solid rgba(56,189,248,.06); color:#94a3b8; }
.md-table tr:last-child td { border-bottom:none; }

/* ── Risk badge ── */
.risk-pill {
    display:inline-flex; align-items:center; gap:5px;
    padding:2px 10px; border-radius:20px;
    font-size:.68rem; font-weight:700; font-family:var(--mono);
}
/* ── Tool badges ── */
.tool-badge {
    display:inline-flex; align-items:center; gap:4px;
    padding:3px 10px; border-radius:20px;
    font-size:.67rem; font-weight:700; margin:0 3px 4px 0;
    letter-spacing:.02em;
}

/* ── Typing indicator ── */
.typing-wrap {
    display:flex; align-items:center; gap:10px;
    padding:13px 18px;
    background: var(--card);
    border:1px solid var(--border);
    border-left:3px solid rgba(56,189,248,.4);
    border-radius:4px 18px 18px 18px;
    width:fit-content; margin:10px 0;
    animation: fadeUp .25s ease;
}
.dot { width:7px; height:7px; border-radius:50%; background:var(--accent); animation:bounce 1.1s ease-in-out infinite; }
.dot:nth-child(2){animation-delay:.12s;} .dot:nth-child(3){animation-delay:.24s;}

/* ── Welcome screen ── */
.welcome {
    background: linear-gradient(160deg, rgba(9,15,26,.95), rgba(13,22,38,.9));
    border: 1px solid var(--border2);
    border-radius: 20px; padding: 52px 40px; text-align:center;
    margin:16px 0; animation:fadeUp .5s ease;
}
.welcome-grid {
    display:grid; grid-template-columns:repeat(2,1fr); gap:10px;
    max-width:560px; margin:0 auto; text-align:left;
}
.wg-item {
    background:rgba(13,22,38,.9); border:1px solid var(--border);
    border-radius:10px; padding:13px 14px;
    display:flex; gap:10px; align-items:flex-start;
    transition: border-color .2s;
}
.wg-item:hover { border-color: rgba(56,189,248,.3); }

/* ── Stat cards ── */
.stat-card { background:var(--bg2); border:1px solid var(--border); border-radius:10px; padding:10px 14px; text-align:center; }
.stat-val { font-family:var(--display); font-size:1.5rem; font-weight:800; color:var(--accent); }
.stat-lbl { font-size:.62rem; color:var(--muted); text-transform:uppercase; letter-spacing:.07em; margin-top:2px; }

/* ── Sidebar logo ── */
.sidebar-logo {
    background: linear-gradient(135deg, rgba(56,189,248,.07), rgba(99,102,241,.05));
    border: 1px solid var(--border); border-radius: 14px;
    padding: 20px 14px 16px; text-align:center; margin-bottom:14px;
}
.sidebar-sec {
    font-size:.63rem; font-weight:800; color:var(--accent);
    text-transform:uppercase; letter-spacing:.1em; padding:10px 0 5px;
}
.bmi-card { border-radius:10px; padding:10px 13px; margin:8px 0; border:1px solid; }
.online-dot { display:inline-block; width:7px; height:7px; border-radius:50%; animation:pulseDot 2s ease-in-out infinite; }

/* ── Clinical panel ── */
.panel-section { margin-bottom:14px; }
.panel-title { font-size:.62rem; font-weight:800; color:var(--muted); text-transform:uppercase; letter-spacing:.1em; margin-bottom:6px; }
.panel-pill { display:inline-flex; align-items:center; gap:4px; background:rgba(56,189,248,.07); border:1px solid rgba(56,189,248,.15); color:var(--accent); border-radius:20px; padding:2px 10px; font-size:.7rem; margin:2px; font-weight:600; }
.panel-vital { display:flex; justify-content:space-between; align-items:center; background:var(--bg2); border:1px solid var(--border); border-radius:8px; padding:7px 11px; margin:3px 0; font-size:.75rem; }
.panel-vital-label { color:var(--sub); }
.panel-vital-val { color:var(--accent); font-family:var(--mono); font-weight:700; }
.panel-med { background:rgba(129,140,248,.06); border:1px solid rgba(129,140,248,.14); border-radius:7px; padding:5px 9px; margin:3px 0; font-size:.72rem; color:#a5b4fc; }

/* ── Gradient header line ── */
.header-line {
    height:2px;
    background:linear-gradient(90deg, var(--accent), var(--accent2), var(--teal), var(--accent));
    background-size:200% auto; animation:shimmer 4s linear infinite;
    border-radius:2px; margin-bottom:14px;
}

/* ── Login panel ── */
.login-wrap {
    max-width:380px; margin:60px auto; padding:36px 32px;
    background:var(--bg1); border:1px solid var(--border2);
    border-radius:20px; text-align:center;
    box-shadow:0 20px 60px rgba(0,0,0,.4);
}

/* ── Disclaimer ── */
.disclaimer {
    background:rgba(251,191,36,.03); border:1px solid rgba(251,191,36,.12);
    border-radius:10px; padding:10px 16px; margin-top:12px;
    font-size:.7rem; color:rgba(251,191,36,.55); line-height:1.65;
}

/* ── Animations ── */
@keyframes fadeUp { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }
@keyframes bounce { 0%,100%{transform:translateY(0);opacity:.35} 50%{transform:translateY(-7px);opacity:1} }
@keyframes pulseRed { 0%,100%{box-shadow:0 0 0 0 rgba(248,113,113,.25)} 50%{box-shadow:0 0 0 8px rgba(248,113,113,0)} }
@keyframes pulseDot { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.35;transform:scale(1.5)} }
@keyframes shimmer { to{background-position:200% center} }

/* ── Quick prompt buttons ── */
.stButton button[data-testid] { font-size:.72rem !important; }
</style>
""", unsafe_allow_html=True)


# ─── Voice Component ──────────────────────────────────────────────────────────
VOICE_HTML = """
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:transparent;font-family:'Inter',sans-serif}
.vc{display:flex;align-items:center;gap:8px;flex-wrap:wrap;background:rgba(13,21,38,.97);border:1.5px solid rgba(99,102,241,.22);border-radius:12px;padding:8px 12px;backdrop-filter:blur(10px)}
.btn{display:inline-flex;align-items:center;gap:6px;padding:7px 16px;border-radius:8px;border:none;cursor:pointer;font-family:'Inter',sans-serif;font-size:.75rem;font-weight:700;letter-spacing:.02em;transition:all .2s;white-space:nowrap}
.mic-btn{background:linear-gradient(135deg,rgba(79,70,229,.9),rgba(124,58,237,.8));color:#fff;border:1px solid rgba(129,140,248,.25);box-shadow:0 3px 12px rgba(99,102,241,.25)}
.mic-btn:hover{filter:brightness(1.12);transform:translateY(-1px)}
.mic-btn.rec{background:linear-gradient(135deg,rgba(185,28,28,.9),rgba(220,38,38,.8));animation:rp 1s ease-in-out infinite}
@keyframes rp{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.5)}50%{box-shadow:0 0 0 8px rgba(239,68,68,0)}}
.send-btn{background:rgba(16,185,129,.12);color:#34d399;border:1px solid rgba(16,185,129,.25);display:none}
.send-btn.show{display:inline-flex}
.clr-btn{background:rgba(30,30,50,.6);color:#64748b;border:1px solid rgba(100,116,139,.2);font-size:.7rem;display:none}
.clr-btn.show{display:inline-flex}
.status{flex:1;font-size:.7rem;color:rgba(100,116,139,.7);font-family:'JetBrains Mono',monospace;min-width:80px}
.waves{display:flex;align-items:center;gap:2px;height:18px}
.wb{width:3px;height:3px;border-radius:2px;background:#6366f1;transition:height .08s}
.wb.a{animation:wb 0.7s ease-in-out infinite}
.wb:nth-child(2){animation-delay:.1s}.wb:nth-child(3){animation-delay:.2s}.wb:nth-child(4){animation-delay:.3s}.wb:nth-child(5){animation-delay:.4s}
@keyframes wb{0%,100%{height:3px;opacity:.35}50%{height:16px;opacity:1}}
.transcript{width:100%;background:rgba(8,14,26,.95);border:1px solid rgba(99,102,241,.2);border-radius:8px;padding:8px 12px;color:#e2e8f0;font-size:.82rem;margin-top:6px;display:none;line-height:1.5;min-height:32px}
</style>
<div class="vc" id="vc">
    <button class="btn mic-btn" id="mb" onclick="toggleMic()">🎙 <span id="ml">Voice</span></button>
    <div class="waves" id="wv"><div class="wb"></div><div class="wb"></div><div class="wb"></div><div class="wb"></div><div class="wb"></div></div>
    <span class="status" id="st">Click to speak</span>
    <button class="btn clr-btn" id="cb" onclick="clearAll()">✕</button>
    <button class="btn send-btn" id="sb" onclick="sendText()">➤ Use Text</button>
</div>
<div class="transcript" id="tr"></div>
<script>
let rec=null,isRec=false,final='';
const mb=document.getElementById('mb'),ml=document.getElementById('ml'),st=document.getElementById('st'),tr=document.getElementById('tr'),wv=document.getElementById('wv'),sb=document.getElementById('sb'),cb=document.getElementById('cb');
const wb=wv.querySelectorAll('.wb');
function toggleMic(){isRec?stopRec():startRec()}
function startRec(){
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR){st.textContent='❌ Use Chrome/Edge';return}
    rec=new SR();rec.lang='en-IN';rec.continuous=false;rec.interimResults=true;
    rec.onstart=()=>{isRec=true;mb.classList.add('rec');ml.textContent='Stop';st.textContent='🔴 Listening…';wb.forEach(b=>b.classList.add('a'));tr.style.display='block';tr.textContent='…';sb.classList.remove('show');cb.classList.remove('show')}
    rec.onresult=(e)=>{let i='',f='';for(let r of e.results){if(r.isFinal)f+=r[0].transcript;else i+=r[0].transcript}final=f||i;tr.textContent=final;if(f)sb.classList.add('show')}
    rec.onerror=(e)=>{stopRec();st.textContent='❌ '+e.error}
    rec.onend=()=>{stopRec();if(final.trim()){st.textContent='✅ Ready — click Use Text';sb.classList.add('show');cb.classList.add('show')}else st.textContent='Nothing heard — try again'}
    try{rec.start()}catch(e){st.textContent='Mic error'}
}
function stopRec(){isRec=false;mb.classList.remove('rec');ml.textContent='Voice';wb.forEach(b=>b.classList.remove('a'));try{if(rec)rec.stop()}catch(e){}}
function sendText(){
    if(!final.trim())return;
    try{const tas=window.parent.document.querySelectorAll('[data-testid="stTextArea"] textarea');if(tas.length>0){const ta=tas[tas.length-1];const ns=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;ns.call(ta,final);ta.dispatchEvent(new Event('input',{bubbles:true}));st.textContent='✅ Injected!'}}catch(e){}
    navigator.clipboard.writeText(final).catch(()=>{});
    setTimeout(()=>{tr.style.display='none';sb.classList.remove('show');cb.classList.remove('show');st.textContent='Click to speak';final=''},2200);
}
function clearAll(){final='';tr.style.display='none';tr.textContent='';sb.classList.remove('show');cb.classList.remove('show');st.textContent='Click to speak'}
</script>"""



# ─── Render Functions ─────────────────────────────────────────────────────────

def render_message(msg: Dict, idx: int):
    role = msg["role"]
    content = msg.get("content", "")
    ts = msg.get("timestamp", "")
    tools = msg.get("tools", [])
    risk = msg.get("risk", {})

    if role == "user":
        safe = content.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        risk_html = ""
        if risk.get("level"):
            risk_html = f'<span class="risk-dot" style="background:{risk["color"]}18;color:{risk["color"]};border:1px solid {risk["color"]}30">{risk["emoji"]} {risk["level"]}</span>'
        pdf_badge = '<span style="background:rgba(249,115,22,.15);color:#fb923c;border:1px solid rgba(249,115,22,.25);padding:2px 9px;border-radius:12px;font-size:.68rem;font-weight:700;margin-left:6px">📄 PDF</span>' if msg.get("is_pdf") else ""
        st.markdown(f"""
        <div class="user-bubble">
            <div style="display:flex;align-items:center;gap:6px;margin-bottom:8px;flex-wrap:wrap">
                <span style="font-size:.72rem;color:rgba(129,140,248,.6);font-family:monospace">You · {ts}</span>
                {risk_html}{pdf_badge}
            </div>
            <div style="color:#dbeafe">{safe}</div>
        </div>""", unsafe_allow_html=True)

    else:
        # Remove any HTML accidentally returned by the model
        content = msg.get("content", "")
        content = re.sub(r'<script.*?</script>', '', content, flags=re.IGNORECASE | re.DOTALL)
        content = re.sub(r'<style.*?</style>', '', content, flags=re.IGNORECASE | re.DOTALL)
        content = re.sub(r'<[^>]+>', '', content)

        content = re.sub(
            r'⚕️?\s*Dr\.\s*Manjot\s*AI\s*·\s*\d{1,2}:\d{2}',
            '',
            content,
            flags=re.IGNORECASE
        )

        content = content.strip()

        # ── Extract "Overall Verdict" section (PDF analyses) into a colored banner ──
        verdict_html = ""
        m = re.search(r'#{1,4}\s*(?:🩺\s*)?Overall Verdict\s*\n+(.+?)(?=\n#{1,4}\s|\Z)', content, flags=re.IGNORECASE | re.DOTALL)
        if m:
            verdict_text = m.group(1).strip()
            verdict_text = re.sub(r'\*\*(.+?)\*\*', r'\1', verdict_text)
            vtl = verdict_text.lower()
            if "🔴" in verdict_text or "abnormal" in vtl or "needs attention" in vtl or "urgent" in vtl:
                vclass, vicon = "verdict-red", "🔴"
            elif "🟡" in verdict_text or "minor" in vtl or "borderline" in vtl:
                vclass, vicon = "verdict-yellow", "🟡"
            else:
                vclass, vicon = "verdict-green", "🟢"
            verdict_text = re.sub(r'^[🟢🟡🔴]\s*', '', verdict_text).strip()
            verdict_html = f'<div class="verdict-banner {vclass}"><span class="verdict-icon">{vicon}</span><span>{verdict_text}</span></div>'
            content = (content[:m.start()] + content[m.end():]).strip()
            content = re.sub(r'^#{1,4}\s*$', '', content, flags=re.MULTILINE).strip()


        # Tool badges
        tool_html = ""
        if tools:
            badges = "".join(
                f'<span class="tool-badge" style="background:{TOOLS[t]["color"]}18;color:{TOOLS[t]["color"]};border:1px solid {TOOLS[t]["color"]}30">{TOOLS[t]["icon"]} {TOOLS[t]["name"]}</span>'
                for t in tools if t in TOOLS
            )
            tool_html = f'<div style="margin-bottom:8px">{badges}</div>'

        if tool_html:
            st.markdown(tool_html, unsafe_allow_html=True)
        if verdict_html:
            st.markdown(verdict_html, unsafe_allow_html=True)
        # Render markdown natively — proper ChatGPT-style formatting
        # Render inside AI bubble
        st.markdown(
            f"""
            <div class="bot-bubble">
            {content}
            </div>
            """,
            unsafe_allow_html=True
        )

        # TTS buttons
        col1, col2, col3 = st.columns([1, 1, 8])
        with col1:
            if st.button("🔊 Listen", key=f"tts_listen_{idx}"):
                clean = re.sub(r'[#*`]', '', content)
                clean = re.sub(r'\s+', ' ', clean).strip()[:2000]
                clean_escaped = clean.replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ")
                components.html(f"""
                <script>
                (function(){{
                    var p = window.parent;
                    if(p && p.speechSynthesis){{
                        p.speechSynthesis.cancel();
                        var u = new p.SpeechSynthesisUtterance('{clean_escaped}');
                        u.lang='en-IN'; u.rate=0.9; u.pitch=1;
                        p.speechSynthesis.speak(u);
                    }}
                }})();
                </script>
                """, height=0)

        with col2:
            if st.button("⏹ Stop", key=f"tts_stop_{idx}"):
                components.html("""
                <script>
                (function(){
                    if(window.parent && window.parent.speechSynthesis){
                        window.parent.speechSynthesis.cancel();
                    }
                })();
                </script>
                """, height=0)

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

def queue_message(user_input: str, profile: Dict, pdf_bytes: bytes = None, pdf_name: str = ""):
    """Phase 1: instantly append the user's message (and PDF bytes if any) to chat
    and stash them for processing on the next rerun, so the user bubble + PDF badge
    render immediately instead of waiting for the whole AI pipeline to finish."""
    ts = datetime.now().strftime("%H:%M")
    is_pdf = pdf_bytes is not None
    risk = detect_risk(user_input)

    st.session_state.messages.append({
        "role": "user", "content": user_input or f"[Analyzing PDF: {pdf_name}]",
        "timestamp": ts, "risk": risk, "tools": [], "is_pdf": is_pdf,
    })
    st.session_state.msg_count += 1
    if risk["level"] in ("HIGH", "CRITICAL"):
        st.session_state.high_risk_count += 1

    st.session_state._awaiting_response = {
        "user_input": user_input,
        "pdf_bytes": pdf_bytes,
        "pdf_name": pdf_name,
        "profile": profile,
        "risk": risk,
        "ts": ts,
    }


def run_pending_response(profile: Dict, placeholder=None):
    """Phase 2: runs on the rerun right after queue_message — the user bubble is
    already rendered, so the Analyzing/spinner indicator appears immediately."""
    pending = st.session_state.pop("_awaiting_response", None)
    if not pending:
        return

    user_input = pending["user_input"]
    pdf_bytes = pending["pdf_bytes"]
    pdf_name = pending["pdf_name"]
    risk = pending["risk"]
    ts = pending["ts"]
    is_pdf = pdf_bytes is not None

    # ── PDF handling ──
    if is_pdf:
        pdf_text = extract_pdf_text(pdf_bytes)
        full_input = f"[PDF DOCUMENT: {pdf_name}]\n\nExtracted Content:\n{pdf_text[:10000]}\n\n---\nUser Query: {user_input if user_input.strip() else 'Please analyze this medical document comprehensively, covering every value, finding, diagnosis, and prescription present.'}"
        active_tools = ["pdf"]
    else:
        full_input = user_input
        active_tools = detect_tools(user_input)

    # ── Clarification logic ──
    clarification_topic = needs_clarification(user_input) if not is_pdf else None
    if clarification_topic:
        questions = CLARIFICATION_QUESTIONS.get(clarification_topic, [])
        response = "### I need a few details before I can assess this accurately\n\n"
        for i, q in enumerate(questions, 1):
            response += f"{i}. {q}\n"
        response += "\nOnce you answer these questions, I'll provide a more accurate medical assessment."

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "timestamp": ts,
            "risk": risk,
            "tools": active_tools,
        })
        st.session_state.total_queries += 1
        return

    model = st.session_state.get("model", "llama3.1:8b")

    thinking = f"""AGENT TRACE {datetime.now().strftime('%H:%M:%S')}
Query: {user_input[:80]}...
PDF: {pdf_name if is_pdf else 'None'}
Risk: {risk['level']}
Tools: {', '.join(TOOLS[t]['name'] for t in active_tools if t in TOOLS) or 'General'}
Model: {model}
Profile: {'Loaded — ' + profile.get('name','') if profile.get('name') else 'Anonymous'}"""

    # Build system + history
    system = build_system_prompt(active_tools, profile)
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages if m["role"] in ("user","assistant")]
    # Replace last user with full_input for context
    if history:
        history[-1]["content"] = full_input

    # Stream
    response = stream_response(history, model, system, placeholder=placeholder)

    # Remove HTML returned by some models
    response = re.sub(r'<script.*?</script>', '', response, flags=re.IGNORECASE | re.DOTALL)
    response = re.sub(r'<style.*?</style>', '', response, flags=re.IGNORECASE | re.DOTALL)
    response = re.sub(r'<div[^>]*>', '', response, flags=re.IGNORECASE)
    response = response.replace('</div>', '')
    response = re.sub(r'<span[^>]*>', '', response, flags=re.IGNORECASE)
    response = response.replace('</span>', '')
    response = re.sub(r'<button[^>]*>.*?</button>', '', response, flags=re.IGNORECASE | re.DOTALL)
    response = re.sub(r'<[^>]+>', '', response)

    response = re.sub(
        r'⚕️?\s*Dr\.\s*Manjot\s*AI\s*·\s*\d{1,2}:\d{2}',
        '',
        response,
        flags=re.IGNORECASE
    )

    response = response.strip()

    # ── Improve generic non-medical-document rejection for PDFs ──
    if is_pdf and re.search(r'cannot analyze a non-medical', response, flags=re.IGNORECASE):
        response = (
            "### 📄 This Doesn't Look Like a Medical Document\n\n"
            f"I scanned **{pdf_name}**, but I couldn't find typical medical content "
            "(lab values, prescriptions, diagnoses, vitals, or clinical findings).\n\n"
            "**I'm specialized for medical documents only**, such as:\n"
            "- Lab/blood test reports (CBC, LFT, RFT, lipid profile, etc.)\n"
            "- Prescriptions and medication lists\n"
            "- Radiology/imaging reports (X-ray, MRI, CT, ECG, ultrasound)\n"
            "- Discharge summaries and doctor's notes\n"
            "- Vaccination records or vitals printouts\n\n"
            "If this **is** a medical file, try re-uploading a clearer scan, or paste the "
            "key values/text directly in the chat and I'll interpret it.\n\n"
            "Otherwise, feel free to ask me any general health question instead — "
            "I'm happy to help with symptoms, medications, lab results, nutrition, and more."
        )

    # Save response
    st.session_state.messages.append({
        "role": "assistant", "content": response, "timestamp": ts,
        "risk": risk, "tools": active_tools, "thinking": thinking, "model": model,
    })
    st.session_state.total_queries += 1


def process_message(user_input: str, profile: Dict, pdf_bytes: bytes = None, pdf_name: str = ""):
    """Backward-compatible single-shot wrapper (used by quick-prompt buttons)."""
    queue_message(user_input, profile, pdf_bytes=pdf_bytes, pdf_name=pdf_name)
    run_pending_response(profile)


# ─── Sidebar ──────────────────────────────────────────────────────────────────
def render_sidebar(ollama_ok: bool, inst_models: List[str]) -> Dict:
    with st.sidebar:
        # Logo
        st.markdown("""
        <div class="sidebar-logo">
            <div style="font-size:2.2rem;filter:drop-shadow(0 0 12px #6366f1);margin-bottom:8px">⚕️</div>
            <div style="font-family:'Space Grotesk',sans-serif;font-size:1.1rem;font-weight:800;background:linear-gradient(135deg,#818cf8,#a78bfa,#34d399);-webkit-background-clip:text;-webkit-text-fill-color:transparent">Dr. Manjot AI</div>
            <div style="font-size:.62rem;color:#334155;margin-top:4px;letter-spacing:.08em;text-transform:uppercase">Medical Intelligence v5.0</div>
            <div style="margin-top:10px;display:flex;justify-content:center;gap:5px">
                <span style="background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.2);color:#34d399;padding:2px 9px;border-radius:10px;font-size:.6rem;font-weight:700">🔒 LOCAL</span>
                <span style="background:rgba(99,102,241,.1);border:1px solid rgba(99,102,241,.2);color:#818cf8;padding:2px 9px;border-radius:10px;font-size:.6rem;font-weight:700">⚕️ v5.0</span>
            </div>
        </div>""", unsafe_allow_html=True)

        # Status
        sc = "#22c55e" if ollama_ok else "#ef4444"
        st_text = f"Connected · {len(inst_models)} models" if ollama_ok else "Ollama Offline"
        st.markdown(f"""
        <div style="background:{sc}08;border:1px solid {sc}25;border-radius:8px;padding:7px 12px;margin-bottom:12px;display:flex;align-items:center;gap:7px">
            <span class="online-dot" style="background:{sc};box-shadow:0 0 6px {sc}"></span>
            <span style="font-size:.7rem;color:{sc};font-family:monospace;font-weight:600">{st_text}</span>
        </div>""", unsafe_allow_html=True)

        # Stats
        c1, c2, c3 = st.columns(3)
        with c1: st.markdown(f'<div class="stat-card"><div class="stat-val">{st.session_state.msg_count}</div><div class="stat-lbl">Chats</div></div>', unsafe_allow_html=True)
        with c2: st.markdown(f'<div class="stat-card"><div class="stat-val">{st.session_state.total_queries}</div><div class="stat-lbl">Queries</div></div>', unsafe_allow_html=True)
        with c3: st.markdown(f'<div class="stat-card"><div class="stat-val">{st.session_state.high_risk_count}</div><div class="stat-lbl">Alerts</div></div>', unsafe_allow_html=True)

        st.markdown("<hr>", unsafe_allow_html=True)

        # Model selector
        st.markdown('<div class="sidebar-sec">🧠 AI Model</div>', unsafe_allow_html=True)
        avail = [m["id"] for m in MODELS if m["id"] in inst_models] or [m["id"] for m in MODELS]
        cur_idx = avail.index(st.session_state.model) if st.session_state.model in avail else 0
        def fmt_model(mid):
            m = next((x for x in MODELS if x["id"] == mid), None)
            return f"{m['icon']} {m['label']} · {m['ram']}" if m else mid
        sel = st.selectbox("Model", avail, index=cur_idx, format_func=fmt_model, label_visibility="collapsed")
        st.session_state.model = sel

        st.markdown('<div class="sidebar-sec" style="margin-top:8px">⚙️ Options</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1: st.session_state.show_thinking = st.toggle("🧩 Trace", value=st.session_state.show_thinking)
        with c2: pass

        st.markdown("<hr>", unsafe_allow_html=True)

        # Patient profile
        st.markdown('<div class="sidebar-sec">👤 Patient</div>', unsafe_allow_html=True)
        p = st.session_state.profile
        p["name"] = st.text_input("Name", p.get("name",""), placeholder="Patient name")
        c1, c2 = st.columns(2)
        with c1: p["age"] = st.text_input("Age", p.get("age",""), placeholder="35")
        with c2:
            opts = ["","Male","Female","Other"]
            cur = p.get("sex","")
            p["sex"] = st.selectbox("Sex", opts, index=opts.index(cur) if cur in opts else 0)
        c1, c2 = st.columns(2)
        with c1: p["weight"] = st.text_input("Weight", p.get("weight",""), placeholder="70 kg")
        with c2: p["height"] = st.text_input("Height", p.get("height",""), placeholder="170 cm")
        c1, c2 = st.columns(2)
        with c1: p["blood_group"] = st.text_input("Blood Group", p.get("blood_group",""), placeholder="A+")
        with c2: p["occupation"] = st.text_input("Occupation", p.get("occupation",""), placeholder="Engineer")
        p["conditions"] = st.text_area("Conditions", p.get("conditions",""), placeholder="Diabetes, Hypertension…", height=55)
        p["medications"] = st.text_area("Medications", p.get("medications",""), placeholder="Metformin 500mg…", height=55)
        p["allergies"] = st.text_input("Allergies", p.get("allergies",""), placeholder="Penicillin…")

        c1, c2, c3 = st.columns(3)
        with c1: p["smoker"] = "Yes" if st.checkbox("🚬", p.get("smoker")=="Yes", help="Smoker") else "No"
        with c2: p["alcohol"] = "Yes" if st.checkbox("🍺", p.get("alcohol")=="Yes", help="Alcohol") else "No"
        with c3: p["exercise"] = "Yes" if st.checkbox("🏋️", p.get("exercise")=="Yes", help="Exercise") else "No"

        # BMI
        bmi = calculate_bmi(p.get("weight",""), p.get("height",""))
        if bmi:
            st.markdown(f'<div class="bmi-card" style="background:{bmi["color"]}0d;border-color:{bmi["color"]}30"><div style="font-size:.65rem;color:{bmi["color"]};text-transform:uppercase;letter-spacing:.06em;font-weight:700">BMI</div><div style="font-size:1.3rem;font-weight:800;color:{bmi["color"]};font-family:Space Grotesk,sans-serif">{bmi["bmi"]}</div><div style="font-size:.72rem;color:{bmi["color"]}">{bmi["category"]}</div></div>', unsafe_allow_html=True)

        st.markdown("<hr>", unsafe_allow_html=True)

        # Actions
        st.markdown('<div class="sidebar-sec">🛠️ Actions</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🗑️ Clear", use_container_width=True):
                st.session_state.messages = []
                st.session_state.msg_count = st.session_state.total_queries = st.session_state.high_risk_count = 0
                st.rerun()
        with c2:
            if st.button("👤 Reset", use_container_width=True):
                st.session_state.profile = {"name":"","age":"","sex":"","weight":"","height":"","blood_group":"","occupation":"","conditions":"","medications":"","allergies":"","smoker":"No","alcohol":"No","exercise":"No"}
                st.rerun()

        # Report export
        if st.session_state.messages:
            st.markdown('<div class="sidebar-sec">📥 Export</div>', unsafe_allow_html=True)
            data = generate_report_html(st.session_state.messages, p)
            fname = f"DrManjotAI_{datetime.now().strftime('%Y%m%d_%H%M')}.html"
            st.download_button("📥 Download Report", data=data, file_name=fname, mime="text/html", use_container_width=True)

        # Emergency
        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background:rgba(239,68,68,.04);border:1px solid rgba(239,68,68,.15);border-radius:10px;padding:10px 13px">
            <div style="font-size:.64rem;font-weight:800;color:#ef4444;text-transform:uppercase;letter-spacing:.08em;margin-bottom:6px">🚨 Emergency</div>
            <div style="font-size:.7rem;color:#94a3b8;font-family:monospace;line-height:1.9">
            Emergency: <strong style="color:#fca5a5">112</strong> · Ambulance: <strong style="color:#fca5a5">108</strong><br>
            iCall: <strong style="color:#fca5a5">9152987821</strong><br>
            Vandrevala: <strong style="color:#fca5a5">1860-2662-345</strong>
            </div>
        </div>""", unsafe_allow_html=True)

    return p


# ─── Main App ─────────────────────────────────────────────────────────────────
def main():
    inject_css()

    # Init session state
    for k, v in {
        "messages": [], "model": "llama3.1:8b", "msg_count": 0,
        "total_queries": 0, "high_risk_count": 0, "show_thinking": False,
        "profile": {"name":"","age":"","sex":"","weight":"","height":"","blood_group":"","occupation":"","conditions":"","medications":"","allergies":"","smoker":"No","alcohol":"No","exercise":"No"},
    }.items():
        if k not in st.session_state:
            st.session_state[k] = v

    ollama_ok = is_ollama_running()
    inst_models = get_installed_models() if ollama_ok else []
    profile = render_sidebar(ollama_ok, inst_models)

    # ── Header ──
    status_html = (f'<span style="color:#22c55e">● {len(inst_models)} models ready</span>' if ollama_ok
                   else '<span style="color:#ef4444">● Offline — run: <code>ollama serve</code></span>')
    st.markdown(f"""
    <div class="header-line"></div>
    <div style="display:flex;align-items:center;gap:16px;padding:0 2px 14px;flex-wrap:wrap">
        <span style="font-size:2.4rem;filter:drop-shadow(0 0 14px #6366f1)">⚕️</span>
        <div style="flex:1;min-width:200px">
            <h1 style="font-family:'Space Grotesk',sans-serif;font-size:1.7rem;font-weight:800;background:linear-gradient(135deg,#818cf8,#a78bfa,#34d399);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0;line-height:1.1">Dr. Manjot AI</h1>
            <p style="color:#334155;font-size:.72rem;margin:4px 0 0;font-family:monospace">{status_html} &nbsp;·&nbsp; 💬 {st.session_state.msg_count} messages &nbsp;·&nbsp; 🔒 Local &nbsp;·&nbsp; 🧠 {st.session_state.model}</p>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:4px">
            {"".join(f'<span style="background:{TOOLS[t]["color"]}12;color:{TOOLS[t]["color"]};border:1px solid {TOOLS[t]["color"]}28;padding:2px 9px;border-radius:10px;font-size:.62rem;font-weight:700">{TOOLS[t]["icon"]} {TOOLS[t]["name"]}</span>' for t in TOOLS if t!="pdf")}
        </div>
    </div>""", unsafe_allow_html=True)

    # ── Offline banner ──
    if not ollama_ok:
        st.markdown("""
        <div style="background:rgba(239,68,68,.06);border:1px solid rgba(239,68,68,.22);border-radius:12px;padding:18px 22px;margin:0 0 14px">
            <div style="font-size:.95rem;font-weight:700;color:#f87171;margin-bottom:10px">🔌 Ollama is not running</div>
            <div style="color:#9ca3af;font-size:.82rem;line-height:2">
            1. Install: <a href="https://ollama.com/download" target="_blank" style="color:#818cf8">ollama.com/download</a><br>
            2. Run: <code style="background:rgba(255,255,255,.07);padding:1px 7px;border-radius:4px;color:#93c5fd">ollama serve</code><br>
            3. Pull: <code style="background:rgba(255,255,255,.07);padding:1px 7px;border-radius:4px;color:#93c5fd">ollama pull llama3.1:8b</code>
            &nbsp; (low RAM: <code style="background:rgba(255,255,255,.07);padding:1px 7px;border-radius:4px;color:#93c5fd">ollama pull phi3:mini</code>)<br>
            4. Refresh ✅
            </div>
        </div>""", unsafe_allow_html=True)

    # ── TTS injection ──
    

    # ── Quick prompts ──
    QUICK = [
        ("🤒", "Fever 101°F, body aches, sore throat for 2 days"),
        ("💊", "Drug interaction: metformin + aspirin + atorvastatin"),
        ("📊", "BP 160/100, pulse 95, SpO2 96% — interpret please"),
        ("🩸", "CBC: Hb 9.2g, WBC 12000, Platelets 95000, ESR 68"),
        ("🧠", "Anxiety, can't sleep, heart racing for a week"),
        ("🥗", "7-day diabetic diet plan (vegetarian, Indian food)"),
        ("🚑", "Severe chest pain radiating to left arm since 20 min"),
        ("👶", "2 year old with fever 103°F and not eating"),
        ("🤰", "8 weeks pregnant, severe nausea — what's safe?"),
        ("🔬", "HbA1c 8.9, TSH 8.2, Vitamin D 14 — explain results"),
        ("🦴", "Lower back pain with numbness down left leg"),
        ("😔", "Feeling very depressed, no motivation, can't function"),
    ]
    st.markdown('<div style="font-size:.64rem;color:#3d4f6a;font-weight:800;text-transform:uppercase;letter-spacing:.1em;margin:0 0 5px">⚡ Quick Questions</div>', unsafe_allow_html=True)
    cols = st.columns(4)
    for i, (icon, prompt) in enumerate(QUICK):
        with cols[i % 4]:
            short = prompt[:28] + "…" if len(prompt) > 28 else prompt
            if st.button(f"{icon} {short}", key=f"qp_{i}", use_container_width=True):
                st.session_state._pending = prompt
                st.rerun()

    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    # ── Chat history ──
    if not st.session_state.messages:
        features = [
            ("🔍","Symptom Analysis","Risk scoring · Differentials · Red flags"),
            ("💊","Drug Interactions","Multi-drug matrix · Indian brands · Doses"),
            ("📊","Vitals Analyzer","BP · HR · SpO2 · Glucose · BMI"),
            ("🔬","Lab Report AI","CBC · LFT · RFT · Thyroid · Lipids"),
            ("🧠","Mental Health","CBT · Crisis detection · Helplines"),
            ("🚨","Emergency","112 protocols · CPR · First Aid"),
            ("📄","PDF Analysis","Upload any medical report or document"),
            ("🥗","Nutrition","India-specific clinical diet plans"),
        ]
        feat_html = "".join(f'<div style="background:rgba(13,21,38,.8);border:1px solid rgba(99,102,241,.1);border-radius:10px;padding:12px 14px;display:flex;gap:10px;align-items:flex-start"><span style="font-size:1.2rem">{ic}</span><div><div style="font-size:.8rem;font-weight:700;color:#e8eaf0">{n}</div><div style="font-size:.67rem;color:#3d4f6a;margin-top:2px">{d}</div></div></div>' for ic,n,d in features)
        st.markdown(f"""
        <div class="welcome">
            <div style="font-size:3.5rem;margin-bottom:14px;filter:drop-shadow(0 0 20px #6366f1)">⚕️</div>
            <h2 style="font-family:'Space Grotesk',sans-serif;font-size:1.7rem;font-weight:800;color:#e8eaf0;margin:0 0 8px">Hello, I'm Dr. Manjot AI</h2>
            <p style="color:#3d4f6a;font-size:.85rem;line-height:1.8;max-width:520px;margin:0 auto 26px">Advanced Medical Intelligence · 100% Local · Privacy-First<br>Voice Input · PDF Analysis · 9 Specialized Tools</p>
            <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:8px;max-width:580px;margin:0 auto;text-align:left">{feat_html}</div>
            <p style="color:#2d3a4f;font-size:.72rem;margin:22px 0 0">Type or speak your question · Upload PDF reports below</p>
        </div>""", unsafe_allow_html=True)
    else:
        for i, msg in enumerate(st.session_state.messages):
            render_message(msg, i)

    # ── Input section ──
    st.markdown('<div class="header-line" style="margin:12px 0 10px"></div>', unsafe_allow_html=True)

    # Voice component
    components.html(VOICE_HTML, height=100, scrolling=False)

    # Main input form
    with st.form("chat_form_manjot", clear_on_submit=True):
        user_input = st.text_area(
            "Message",
            placeholder=(
                "Type your medical question, describe symptoms, ask about medications or lab results…\n\n"
                "Examples:\n"
                "• 'Chest pain, shortness of breath and sweating for 30 minutes'\n"
                "• 'Check interaction: warfarin + ibuprofen + omeprazole'\n"
                "• 'My HbA1c is 9.2, fasting glucose 210 — what should I do?'"
            ),
            height=110,
            label_visibility="collapsed",
        )

        pdf_file = st.file_uploader(
            "",
            type=["pdf"],
            label_visibility="hidden",
            help="Upload any medical report, prescription, lab results, or discharge summary"
        )

        c1, c2 = st.columns([5, 1])
        with c1:
            send = st.form_submit_button("  ➤  Ask Dr. Manjot AI  ", use_container_width=True, type="primary")
        with c2:
            st.form_submit_button("🗑️", use_container_width=True)

    # ── Process pending response (phase 2 — runs after user bubble already shown) ──
    if "_awaiting_response" in st.session_state:
        ph = st.empty()
        ph.markdown('<div class="typing-dots"><div class="dot"></div><div class="dot"></div><div class="dot"></div><span style="font-size:.7rem;color:#5a6a8a;margin-left:5px;font-family:monospace">Analyzing…</span></div>', unsafe_allow_html=True)
        run_pending_response(profile, placeholder=ph)
        ph.empty()
        st.rerun()

    # ── Process pending quick-prompt (phase 1 — queue then rerun to show user bubble instantly) ──
    if "_pending" in st.session_state:
        pending = st.session_state.pop("_pending")
        queue_message(pending, profile)
        st.rerun()

    # ── Process form submit (phase 1) ──
    if send:
        has_pdf = pdf_file is not None
        has_text = bool(user_input and user_input.strip())
        if has_text or has_pdf:
            pdf_bytes = pdf_file.read() if has_pdf else None
            pdf_name = pdf_file.name if has_pdf else ""
            queue_message(
                user_input.strip() if has_text else "",
                profile,
                pdf_bytes=pdf_bytes,
                pdf_name=pdf_name
            )
            st.rerun()

    # ── Disclaimer ──
    st.markdown("""
    <div class="disclaimer">
        ⚠️ <strong>Disclaimer:</strong> Dr. Manjot AI provides educational information ONLY — not medical advice, diagnosis or treatment.
        Always consult a licensed healthcare provider. &nbsp;·&nbsp; <strong>India Emergency: 112</strong> &nbsp;·&nbsp; Ambulance: <strong>108</strong> &nbsp;·&nbsp; iCall: <strong>9152987821</strong>
    </div>""", unsafe_allow_html=True)



def render_agentic_chatbot(*args, **kwargs):
    """Compatibility wrapper for app.py imports."""
    return main()

# Backward-compatible aliases used by older app.py versions
render_chatbot = render_agentic_chatbot
run_app = render_agentic_chatbot

__all__ = [
    "main",
    "render_agentic_chatbot",
    "render_chatbot",
    "run_app",
]


if __name__ == "__main__":
    main()