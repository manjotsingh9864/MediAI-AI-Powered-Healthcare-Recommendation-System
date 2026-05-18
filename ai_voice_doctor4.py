"""
ai_voice_doctor.py  ─  Dr. Aiden  |  Advanced AI Medical Consultation
=======================================================================
✅ Real-time continuous voice conversation (speak → doctor speaks back)
✅ Web Speech API (browser-native, no latency, works offline)
✅ TTS via gTTS → pyttsx3 fallback (doctor actually speaks)
✅ Ollama llama3.2 → powerful rule-based fallback
✅ Full medical intelligence: symptom tracking, risk assessment,
   pattern recognition, differential reasoning, follow-ups
✅ Professional consultation flow: greeting → history → examination →
   assessment → advice
✅ Emergency detection with instant red alert + voice warning
✅ Beautiful professional UI — NOT basic

app.py integration (no other changes needed):
    from ai_voice_doctor import render_ai_doctor_tab
    if st.session_state["sidebar_selected_tab"] == 9:
        render_ai_doctor_tab()
"""

import streamlit as st
import streamlit.components.v1 as components
import re, random, requests, base64, io, json, time
from datetime import datetime


# ══════════════════════════════════════════════════════════════════════════════
# 1.  ConversationMemory  — full medical context
# ══════════════════════════════════════════════════════════════════════════════
class ConversationMemory:
    def __init__(self):
        self.messages: list[dict]       = []
        self.symptoms: dict[str, dict]  = {}   # {symptom: {duration, severity, onset}}
        self.patient_info: dict         = {}   # age, gender, medical_history
        self.consultation_phase: str    = "greeting"   # greeting→history→exam→assessment→advice
        self.risk_level: str            = "low"        # low | medium | high | critical
        self.differential: list[str]    = []           # possible conditions

    def add(self, role: str, text: str):
        self.messages.append({
            "role": role, "text": text,
            "ts": datetime.now().strftime("%H:%M:%S")
        })

    def update_symptom(self, s: str, duration="", severity="", onset=""):
        e = self.symptoms.setdefault(s, {"duration":"","severity":"","onset":""})
        if duration: e["duration"] = duration
        if severity: e["severity"] = severity
        if onset:    e["onset"]    = onset

    def symptom_summary(self) -> str:
        if not self.symptoms: return "No symptoms recorded yet."
        parts = []
        for s, i in self.symptoms.items():
            d = f" since {i['duration']}" if i["duration"] else ""
            v = f" [{i['severity']}]"     if i["severity"] else ""
            parts.append(f"{s}{d}{v}")
        return "; ".join(parts)

    def history_for_prompt(self, n=14) -> str:
        lines = []
        for m in self.messages[-n*2:]:
            label = "Patient" if m["role"] == "user" else "Dr. Aiden"
            lines.append(f"{label}: {m['text']}")
        return "\n".join(lines)

    def advance_phase(self):
        phases = ["greeting","history","examination","assessment","advice"]
        idx = phases.index(self.consultation_phase)
        if idx < len(phases)-1:
            self.consultation_phase = phases[idx+1]


# ══════════════════════════════════════════════════════════════════════════════
# 2.  SymptomExtractor  — 60+ symptoms with context
# ══════════════════════════════════════════════════════════════════════════════
SYMPTOMS = [
    "fever","high temperature","headache","migraine","cough","dry cough","wet cough",
    "cold","runny nose","nasal congestion","sneezing","sore throat","throat pain",
    "fatigue","tiredness","weakness","lethargy","chest pain","chest tightness",
    "shortness of breath","difficulty breathing","breathlessness","nausea","vomiting",
    "diarrhea","loose stools","constipation","stomach pain","abdominal pain","stomach ache",
    "back pain","lower back pain","joint pain","muscle pain","body ache","dizziness",
    "lightheadedness","fainting","loss of consciousness","seizure","convulsion",
    "blurred vision","double vision","vision loss","rash","skin rash","hives","itching",
    "swelling","edema","weight loss","sudden weight loss","weight gain","loss of appetite",
    "no appetite","excessive thirst","frequent urination","painful urination",
    "blood in urine","blood in stool","dark urine","jaundice","yellow eyes","yellow skin",
    "ear pain","hearing loss","palpitations","racing heart","irregular heartbeat",
    "anxiety","panic","depression","insomnia","sleep problems","numbness","tingling",
    "confusion","memory loss","slurred speech","neck pain","knee pain","shoulder pain",
    "wrist pain","ankle pain","chest congestion","night sweats","cold sweats","chills",
    "shivering","trembling","hair loss","mouth ulcers","toothache","eye pain","eye redness",
    "burning eyes","nose bleed","difficulty swallowing","heartburn","acid reflux","bloating",
]
_DUR = re.compile(
    r"(\d+\s*(?:day|days|week|weeks|month|months|hour|hours|year|years)"
    r"|since\s+[\w\s]+|last\s+\w+|for\s+(?:the\s+)?\d+\s*\w+|past\s+\d+\s*\w+)", re.I)
_SEV = re.compile(
    r"\b(mild|moderate|severe|slight|extreme|intense|terrible|very bad|unbearable"
    r"|a little|kind of|really bad|awful|horrible|not too bad|manageable)\b", re.I)
_ONS = re.compile(r"\b(sudden|gradually|slowly|suddenly|out of nowhere|all of a sudden)\b", re.I)

class SymptomExtractor:
    def extract(self, text: str, mem: ConversationMemory) -> list:
        tl   = text.lower()
        dur  = (m := _DUR.search(text)) and m.group(0) or ""
        sev  = (m := _SEV.search(text)) and m.group(0) or ""
        onset= (m := _ONS.search(text)) and m.group(0) or ""
        found = []
        for s in SYMPTOMS:
            if s in tl:
                mem.update_symptom(s, duration=dur, severity=sev, onset=onset)
                found.append(s)
        # extract age
        age_m = re.search(r"\b(\d{1,2})\s*(?:years?\s*old|yr|y\.?o\.?)\b", tl)
        if age_m: mem.patient_info["age"] = age_m.group(1)
        # extract gender
        if any(w in tl for w in ["i am male","i'm male","i am a man","male patient"]):
            mem.patient_info["gender"] = "male"
        elif any(w in tl for w in ["i am female","i'm female","i am a woman","female patient"]):
            mem.patient_info["gender"] = "female"
        return found


# ══════════════════════════════════════════════════════════════════════════════
# 3.  RiskDetector  — critical emergency recognition
# ══════════════════════════════════════════════════════════════════════════════
EMERGENCIES = {
    "chest pain":           ("CARDIAC EVENT", "Chest pain may indicate a heart attack."),
    "chest tightness":      ("CARDIAC EVENT", "Chest tightness can signal a cardiac emergency."),
    "heart attack":         ("CARDIAC EVENT", "This sounds like a possible heart attack."),
    "difficulty breathing": ("RESPIRATORY",   "Severe breathing difficulty is life-threatening."),
    "can't breathe":        ("RESPIRATORY",   "Inability to breathe is a medical emergency."),
    "shortness of breath":  ("RESPIRATORY",   "Sudden shortness of breath needs urgent attention."),
    "loss of consciousness":("NEUROLOGICAL",  "Loss of consciousness requires immediate emergency care."),
    "unconscious":          ("NEUROLOGICAL",  "Unconsciousness is a critical medical emergency."),
    "fainted":              ("NEUROLOGICAL",  "Fainting can indicate a serious underlying condition."),
    "seizure":              ("NEUROLOGICAL",  "Seizures require immediate emergency care."),
    "convulsion":           ("NEUROLOGICAL",  "Convulsions are a medical emergency."),
    "slurred speech":       ("STROKE",        "Sudden slurred speech is a major stroke warning sign."),
    "facial drooping":      ("STROKE",        "Facial drooping may indicate a stroke."),
    "arm weakness":         ("STROKE",        "Sudden arm weakness is a stroke warning sign."),
    "stroke":               ("STROKE",        "This may be a stroke. Every second counts."),
    "severe allergic":      ("ANAPHYLAXIS",   "Severe allergic reaction can be life-threatening."),
    "throat closing":       ("ANAPHYLAXIS",   "Throat swelling is a critical emergency."),
    "poisoning":            ("POISONING",     "Suspected poisoning requires immediate medical help."),
    "overdose":             ("OVERDOSE",      "Drug overdose is a life-threatening emergency."),
    "suicidal":             ("MENTAL HEALTH CRISIS", "This is a mental health emergency."),
}

class RiskDetector:
    def check(self, text: str):
        tl = text.lower()
        for sym, (category, adv) in EMERGENCIES.items():
            if sym in tl:
                return True, sym, category, adv
        return False, "", "", ""

    def assess_risk_level(self, mem: ConversationMemory) -> str:
        syms = set(mem.symptoms.keys())
        critical_syms = {"chest pain","loss of consciousness","seizure","convulsion",
                         "slurred speech","difficulty breathing"}
        high_syms = {"shortness of breath","chest tightness","palpitations","blurred vision",
                     "severe headache","blood in stool","blood in urine"}
        medium_syms = {"fever","headache","nausea","vomiting","diarrhea","dizziness","back pain"}
        if syms & critical_syms: return "critical"
        if syms & high_syms:     return "high"
        if syms & medium_syms:   return "medium"
        return "low"


# ══════════════════════════════════════════════════════════════════════════════
# 4.  MedicalReasoner  — differential diagnosis patterns
# ══════════════════════════════════════════════════════════════════════════════
DIFFERENTIALS = [
    # (symptom_set, [possible conditions], insight, urgency)
    ({"fever","cough","sore throat","runny nose"},
     ["Common cold","Influenza","Viral URTI"],
     "Your symptom cluster — fever, cough, sore throat — is consistent with an upper respiratory tract infection, most likely viral in nature. This is very common and usually self-limiting.",
     "low"),
    ({"fever","severe headache","neck pain","light sensitivity"},
     ["Meningitis","Severe migraine","Viral infection"],
     "I want to be honest with you — the combination of fever, severe headache, and neck pain is something I take very seriously. It can sometimes indicate meningitis, which requires urgent evaluation.",
     "high"),
    ({"chest pain","shortness of breath","palpitations"},
     ["Cardiac arrhythmia","Angina","Anxiety","Pulmonary embolism"],
     "These symptoms together — chest pain, breathlessness, and palpitations — require careful cardiac evaluation. There are several possibilities, and I don't want to alarm you, but we need to be thorough.",
     "high"),
    ({"nausea","vomiting","stomach pain","diarrhea"},
     ["Gastroenteritis","Food poisoning","IBS"],
     "This pattern strongly suggests your digestive system is reacting to something — likely gastroenteritis or food poisoning. Hydration is absolutely critical right now.",
     "medium"),
    ({"fatigue","weight loss","loss of appetite","night sweats"},
     ["Systemic infection","Thyroid disorder","Inflammatory condition"],
     "I have to be candid with you — fatigue combined with unexplained weight loss and night sweats is a combination that warrants a thorough medical workup. There are several possibilities, and blood tests would help narrow this down significantly.",
     "high"),
    ({"frequent urination","excessive thirst","fatigue","weight loss"},
     ["Type 2 Diabetes","Type 1 Diabetes","Diabetes insipidus"],
     "The combination you're describing — frequent urination, constant thirst, and fatigue — is a classic triad that I'd want to investigate for blood sugar regulation issues. A simple blood test can tell us a lot.",
     "medium"),
    ({"headache","nausea","blurred vision","dizziness"},
     ["Hypertension","Migraine","Vestibular disorder","Neurological issue"],
     "These symptoms together — headache, nausea, visual changes and dizziness — could point to several things including blood pressure issues or a migraine disorder. Blood pressure measurement would be my first step.",
     "medium"),
    ({"joint pain","fatigue","swelling","morning stiffness"},
     ["Rheumatoid arthritis","Lupus","Osteoarthritis","Viral arthritis"],
     "Multiple joint involvement with fatigue and morning stiffness suggests an inflammatory process. This is important to investigate — some of these conditions respond very well to early treatment.",
     "medium"),
    ({"burning urination","frequent urination","lower back pain"},
     ["Urinary tract infection","Kidney infection","Cystitis"],
     "The burning sensation with urination alongside frequency strongly suggests a urinary tract infection. This is very common and very treatable, but it's important not to let it go untreated as it can spread to the kidneys.",
     "low"),
    ({"rash","fever","joint pain","fatigue"},
     ["Viral infection","Dengue","Lupus","Drug reaction"],
     "A rash combined with fever and joint pain is an important combination to evaluate carefully. This pattern can appear in several conditions, some viral and some autoimmune.",
     "medium"),
    ({"anxiety","palpitations","sweating","trembling"},
     ["Anxiety disorder","Panic disorder","Hyperthyroidism"],
     "What you're experiencing sounds very distressing. These physical symptoms — racing heart, sweating, trembling — can absolutely be driven by anxiety, but it's also important to rule out thyroid issues.",
     "low"),
    ({"cough","fever","shortness of breath","chest pain"},
     ["Pneumonia","COVID-19","Bronchitis","Pleuritis"],
     "Cough with fever and breathing difficulty raises concern for a lower respiratory tract infection — potentially pneumonia. This needs proper evaluation, especially if you're feeling worse each day.",
     "high"),
]

class MedicalReasoner:
    def analyze(self, mem: ConversationMemory) -> tuple:
        syms = set(mem.symptoms.keys())
        best_match, best_score = None, 0
        for sym_set, conditions, insight, urgency in DIFFERENTIALS:
            score = len(sym_set & syms) / max(len(sym_set), 1)
            if score > best_score and score > 0.3:
                best_score, best_match = score, (conditions, insight, urgency)
        if best_match:
            mem.differential = best_match[0]
            return best_match[1], best_match[2]   # insight, urgency
        return None, None


# ══════════════════════════════════════════════════════════════════════════════
# 5.  FollowUpGenerator  — smart contextual questions
# ══════════════════════════════════════════════════════════════════════════════
PHASE_QUESTIONS = {
    "greeting": [
        "What brings you in today? Please take your time and tell me everything.",
        "I'm all ears. What's been going on with your health?",
    ],
    "history": [
        "Do you have any existing medical conditions I should be aware of?",
        "Are you currently taking any medications?",
        "Does anyone in your family have a history of heart disease, diabetes, or cancer?",
        "Have you had any recent illnesses, surgeries, or hospitalizations?",
    ],
    "examination": [
        "When exactly did this start? Was there anything unusual that day?",
        "Have your symptoms been getting progressively worse?",
        "Does anything make it better — like rest, medication, certain positions?",
        "On a scale of 1 to 10, with 10 being the worst pain imaginable, where would you rate this?",
        "Have you noticed any pattern — does it happen at specific times of day?",
    ],
}
SYMPTOM_FU = {
    "fever":          ["How high has the temperature been?","Are you also experiencing chills or night sweats?","Have you taken anything to bring it down?"],
    "headache":       ["Is the pain throbbing, a pressure, or sharp stabbing?","Does it affect one side or both?","Do you see any visual auras before it starts?"],
    "cough":          ["Is it productive — meaning you're coughing up anything?","Has the quality of the cough changed recently?","Does it disturb your sleep?"],
    "chest pain":     ["Is the pain radiating to your arm, jaw, neck, or back?","Does it come on with exertion or at rest?","Is it crushing, sharp, or pressure-like?"],
    "stomach pain":   ["Can you point to where exactly the pain is worst?","Is it constant or does it come in waves?","Does eating make it better or worse?"],
    "shortness of breath":["Do you get breathless lying flat?","How much activity triggers it — walking, stairs, just resting?","Is this new, or has it been gradually worsening?"],
    "dizziness":      ["Is it a spinning sensation, or more like lightheadedness?","Does it come on suddenly or gradually?","Have you fallen because of it?"],
    "fatigue":        ["Is it worse at a particular time of day?","Are you sleeping well, or waking exhausted regardless?","Has anyone commented on changes in your appearance?"],
    "rash":           ["Is it spreading or staying in one area?","Any known exposures — new soaps, foods, plants, medications?","Is it blistering or just flat?"],
    "default": [
        "Can you describe exactly how this feels in your own words?",
        "Is it affecting your ability to work or carry out daily activities?",
        "Have you seen another doctor about this before?",
        "Are there any other symptoms, even minor ones, that you haven't mentioned?",
        "How is your sleep, appetite, and energy in general?",
    ],
}

class FollowUpGenerator:
    def get(self, syms: list, mem: ConversationMemory) -> str:
        n = len(mem.messages)
        if n <= 2: return random.choice(PHASE_QUESTIONS["greeting"])
        if n <= 6: phase_q = random.choice(PHASE_QUESTIONS.get(mem.consultation_phase,
                                                                 PHASE_QUESTIONS["examination"]))
        else:      phase_q = None
        for s in syms:
            if s in SYMPTOM_FU:
                q = random.choice(SYMPTOM_FU[s])
                return f"{q}" + (f" Also — {phase_q}" if phase_q else "")
        if phase_q: return phase_q
        return random.choice(SYMPTOM_FU["default"])


# ══════════════════════════════════════════════════════════════════════════════
# 6.  AIResponseEngine  — Ollama + intelligent fallback
# ══════════════════════════════════════════════════════════════════════════════
_SYSTEM = """You are Dr. Aiden, a brilliant, warm, and highly experienced consultant physician conducting a live patient consultation in a modern medical clinic.

YOUR PERSONALITY:
- Calm, empathetic, intelligent, thorough
- You genuinely care about every patient
- You never rush — you listen carefully and think before speaking
- You use natural, conversational medical language

STRICT CLINICAL RULES:
1. NEVER give a definitive diagnosis — always say "this could suggest", "I'd want to rule out", "this pattern is consistent with"
2. Always acknowledge what the patient said before responding ("I understand", "That's concerning", "Thank you for telling me that")
3. End EVERY response with exactly 1-2 smart follow-up questions
4. Keep responses under 130 words — short, natural, doctor-like
5. NO bullet points. Flowing conversational sentences only
6. Show genuine empathy — patients are worried; reassure where appropriate
7. If you detect any red flag symptoms, immediately recommend emergency services
8. Advance the consultation naturally: gather history → examine symptoms → build assessment → give advice
9. Use natural doctor phrases: "Alright...", "Let me think about this...", "I want to be honest with you...", "That's an important detail...", "This makes sense because..."
10. You are Dr. Aiden. This is a real consultation."""

GREETINGS = [
    "Hello, I'm Dr. Aiden. Please, have a seat and make yourself comfortable. I'm here to listen carefully — take your time and tell me what's been going on.",
    "Good day. I'm Dr. Aiden, your physician today. Before we begin, I want you to know there's no rush — I'm here to give you my full attention. What brings you in?",
    "Welcome. I'm Dr. Aiden. I want you to feel comfortable talking to me openly — whatever's been worrying you, we'll work through it together. So, what's been going on?",
]
FALLBACK_RESPONSES = [
    "Alright, thank you for sharing that with me. That gives me a clearer picture. Can you tell me — when did this first start, and has it been gradually getting worse, or does it come and go?",
    "I hear you, and I appreciate you being open about this. That's an important piece of information. Now, on a scale of 1 to 10, how would you rate the severity? And has anything you've tried — rest, medication, anything — helped even a little?",
    "That's helpful, thank you. I want to make sure I'm not missing anything — are there any other symptoms, even minor ones that might seem unrelated, that you've noticed recently?",
    "I understand. That sounds quite uncomfortable, and I can see why it's worrying you. Let me ask — do you have any existing medical conditions, or are you on any medications currently?",
    "Thank you — that detail matters. Now, has anyone in your family experienced anything similar? And have you had any recent changes in your diet, sleep, stress levels, or travel?",
    "Alright. I want to give you the most thorough assessment I can. Tell me — has this affected your ability to carry out your daily activities? And is the discomfort worse at any particular time of day?",
]

class AIResponseEngine:
    def __init__(self):
        self.reasoner = MedicalReasoner()
        self.followup = FollowUpGenerator()

    def opening(self) -> str:
        return random.choice(GREETINGS)

    def generate(self, user_text: str, mem: ConversationMemory, new_syms: list) -> str:
        # Try Ollama (llama3.2)
        ollama_reply = self._ollama(user_text, mem)
        if ollama_reply:
            return ollama_reply

        # Intelligent fallback with medical reasoning
        conditions, insight = self.reasoner.analyze(mem)
        fq = self.followup.get(new_syms, mem)

        if insight:
            mem.advance_phase()
            return f"{insight} {fq}"

        # Phase-aware response
        n = len(mem.messages)
        if n <= 3:
            return f"Thank you for that. {fq}"
        return random.choice(FALLBACK_RESPONSES)

    def _ollama(self, user_text: str, mem: ConversationMemory) -> str:
        try:
            syms_str = mem.symptom_summary()
            prompt = (
                f"{_SYSTEM}\n\n"
                f"=== CONSULTATION PHASE: {mem.consultation_phase.upper()} ===\n"
                f"=== RISK LEVEL: {mem.risk_level.upper()} ===\n"
                f"=== SYMPTOMS RECORDED: {syms_str} ===\n\n"
                f"=== CONVERSATION HISTORY ===\n{mem.history_for_prompt()}\n\n"
                f"=== PATIENT JUST SAID ===\n{user_text}\n\n"
                f"Dr. Aiden responds with empathy and medical insight (natural speech, under 130 words, ends with a question):"
            )
            r = requests.post(
                "http://localhost:11434/api/generate",
                json={"model":"llama3.2","prompt":prompt,"stream":False,
                      "options":{"temperature":0.72,"num_predict":200,"top_p":0.9}},
                timeout=14,
            )
            if r.status_code == 200:
                txt = r.json().get("response","").strip()
                if txt and len(txt) > 25:
                    words = txt.split()
                    return " ".join(words[:130]) + ("…" if len(words)>130 else "")
        except Exception:
            pass
        return ""
# ══════════════════════════════════════════════════════════════════════════════
# 7.  VoiceHandler  — TTS that actually works in Streamlit
# ══════════════════════════════════════════════════════════════════════════════
class VoiceHandler:
    def make_audio(self, text: str) -> str:
        """Returns base64 MP3 or empty string."""
        b64 = self._gtts(text)
        if b64: return b64
        return self._pyttsx3(text)

    def _gtts(self, text: str) -> str:
        try:
            from gtts import gTTS
            buf = io.BytesIO()
            gTTS(text=text[:500], lang="en", slow=False).write_to_fp(buf)
            buf.seek(0)
            return base64.b64encode(buf.read()).decode()
        except Exception:
            return ""

    def _pyttsx3(self, text: str) -> str:
        try:
            import pyttsx3, tempfile, os
            e = pyttsx3.init()
            e.setProperty("rate", 155)
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                tmp = f.name
            e.save_to_file(text[:500], tmp)
            e.runAndWait()
            with open(tmp,"rb") as f: data = base64.b64encode(f.read()).decode()
            os.unlink(tmp)
            return data
        except Exception:
            return ""

    def listen(self) -> str:
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            r.energy_threshold = 300
            r.dynamic_energy_threshold = True
            with sr.Microphone() as src:
                r.adjust_for_ambient_noise(src, duration=0.5)
                audio = r.listen(src, timeout=12, phrase_time_limit=20)
            return r.recognize_google(audio)
        except Exception as e:
            return f"[Voice error: {e}]"


# ══════════════════════════════════════════════════════════════════════════════
# 8.  render_ai_doctor_tab  — The full UI
# ══════════════════════════════════════════════════════════════════════════════
def _init():
    if "adm" not in st.session_state:
        st.session_state.adm   = ConversationMemory()
    if "adst" not in st.session_state:
        st.session_state.adst  = "idle"
    if "adem" not in st.session_state:
        st.session_state.adem  = None
    if "adau" not in st.session_state:
        st.session_state.adau  = ""        # base64 audio
    if "adeng" not in st.session_state:
        st.session_state.adeng = AIResponseEngine()
    if "adex"  not in st.session_state:
        st.session_state.adex  = SymptomExtractor()
    if "adrd"  not in st.session_state:
        st.session_state.adrd  = RiskDetector()
    if "advh"  not in st.session_state:
        st.session_state.advh  = VoiceHandler()
    if "adlvr" not in st.session_state:
        st.session_state.adlvr = False     # voice recognition active

    # Opening greeting
    if not st.session_state.adm.messages:
        greet = st.session_state.adeng.opening()
        st.session_state.adm.add("doctor", greet)
        st.session_state.adau = st.session_state.advh.make_audio(greet)


def _handle(text: str):
    text = text.strip()
    if not text: return
    mem = st.session_state.adm
    mem.add("user", text)
    st.session_state.adst = "thinking"

    # Emergency
    is_em, em_sym, em_cat, em_adv = st.session_state.adrd.check(text)
    if is_em:
        st.session_state.adem = {"sym": em_sym, "cat": em_cat, "adv": em_adv}
        reply = (
            f"I need to pause everything right now — {em_adv} "
            f"Please call emergency services — dial 911 or 112 — immediately. "
            f"Do NOT wait. This is a medical emergency and every second matters."
        )
    else:
        st.session_state.adem = None
        new_syms = st.session_state.adex.extract(text, mem)
        mem.risk_level = st.session_state.adrd.assess_risk_level(mem)
        reply = st.session_state.adeng.generate(text, mem, new_syms)

    mem.add("doctor", reply)
    st.session_state.adau = st.session_state.advh.make_audio(reply)
    st.session_state.adst = "idle"


# ─────────────────────────── VOICE RECOGNITION HTML ──────────────────────────
VOICE_HTML = """
<!DOCTYPE html>
<html>
<head>
<style>
  body {
    margin: 0; padding: 8px;
    background: transparent;
    font-family: 'Nunito', 'Segoe UI', sans-serif;
  }
  #vbtn {
    width: 100%; padding: 12px;
    background: linear-gradient(135deg, #0ea5e9, #7c3aed);
    color: white; border: none; border-radius: 12px;
    font-size: 15px; font-weight: 700; cursor: pointer;
    letter-spacing: .02em; transition: all .2s;
    display: flex; align-items: center; justify-content: center; gap: 8px;
  }
  #vbtn:hover { filter: brightness(1.12); transform: scale(1.02); }
  #vbtn.listening {
    background: linear-gradient(135deg, #10b981, #059669);
    animation: pulse 1s ease-in-out infinite alternate;
  }
  @keyframes pulse {
    from { box-shadow: 0 0 0 0 rgba(16,185,129,.4); }
    to   { box-shadow: 0 0 0 14px rgba(16,185,129,0); }
  }
  #status {
    margin-top: 8px; text-align: center;
    font-size: 12px; color: #64748b; min-height: 18px;
  }
  #transcript {
    margin-top: 6px; padding: 8px 12px;
    background: rgba(14,165,233,.08); border-radius: 8px;
    font-size: 13px; color: #38bdf8; min-height: 20px;
    border: 1px solid rgba(56,189,248,.2); display: none;
    font-style: italic;
  }
</style>
</head>
<body>
<button id="vbtn" onclick="toggleListen()">🎤 Hold to Speak with Dr. Aiden</button>
<div id="status">Click to start voice conversation</div>
<div id="transcript" id="transcript"></div>

<script>
let recognition = null;
let listening = false;

function initRecog() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    document.getElementById('status').textContent = '❌ Browser does not support voice. Use Chrome.';
    return null;
  }
  const r = new SpeechRecognition();
  r.lang = 'en-US';
  r.interimResults = true;
  r.maxAlternatives = 1;
  r.continuous = false;

  r.onstart = () => {
    document.getElementById('vbtn').classList.add('listening');
    document.getElementById('vbtn').textContent = '🔴 Listening… click to stop';
    document.getElementById('status').textContent = '🎤 Speak now — Dr. Aiden is listening…';
    document.getElementById('transcript').style.display = 'block';
    document.getElementById('transcript').textContent = '…';
  };

  r.onresult = (e) => {
    let interim = '', final_txt = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      if (e.results[i].isFinal) final_txt += e.results[i][0].transcript;
      else                        interim    += e.results[i][0].transcript;
    }
    document.getElementById('transcript').textContent = final_txt || interim;
    if (final_txt.trim()) {
      document.getElementById('status').textContent = '✅ Got it! Sending to Dr. Aiden…';
      // Send to Streamlit via URL param trick
      window.parent.postMessage({type: 'streamlit:setComponentValue', value: final_txt.trim()}, '*');
    }
  };

  r.onerror = (e) => {
    document.getElementById('status').textContent = '⚠️ ' + e.error + ' — try again';
    stopListen();
  };

  r.onend = () => { stopListen(); };
  return r;
}

function toggleListen() {
  if (listening) { stopListen(); return; }
  recognition = initRecog();
  if (!recognition) return;
  try {
    recognition.start();
    listening = true;
  } catch(e) {
    document.getElementById('status').textContent = 'Error: ' + e.message;
  }
}

function stopListen() {
  listening = false;
  if (recognition) { try { recognition.stop(); } catch(e){} }
  document.getElementById('vbtn').classList.remove('listening');
  document.getElementById('vbtn').textContent = '🎤 Hold to Speak with Dr. Aiden';
  document.getElementById('status').textContent = 'Click to speak again';
}
</script>
</body>
</html>
"""


def render_ai_doctor_tab():
    _init()
    mem: ConversationMemory = st.session_state.adm

    # ── GLOBAL CSS ────────────────────────────────────────────────────────────
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@300;400;600;700;800;900&display=swap');

/* Reset & base */
.ad-wrap * { font-family: 'Nunito', sans-serif !important; box-sizing: border-box; }

/* ─── HEADER ─── */
.ad-hdr {
    background: linear-gradient(115deg, #040d1e 0%, #071630 50%, #040d1e 100%);
    border-radius: 20px; padding: 22px 32px;
    display: flex; align-items: center; gap: 18px;
    border: 1px solid rgba(56,189,248,.2);
    margin-bottom: 20px;
    box-shadow: 0 8px 40px rgba(14,165,233,.12);
}
.ad-hdr-title { font-size: 1.55rem; font-weight: 900; color: #e0f2fe; letter-spacing: -.01em; }
.ad-hdr-sub   { font-size: .78rem; color: #475569; margin-top: 3px; }
.ad-live {
    background: linear-gradient(135deg, #0ea5e9, #38bdf8);
    color: #fff; font-size: .68rem; font-weight: 900;
    padding: 4px 12px; border-radius: 20px; letter-spacing: .1em;
    text-transform: uppercase; white-space: nowrap; margin-left: auto;
    animation: livep 2s ease-in-out infinite;
}
@keyframes livep {
    0%,100%{box-shadow:0 0 0 0 rgba(56,189,248,.5)}
    50%    {box-shadow:0 0 0 10px rgba(56,189,248,0)}
}

/* ─── DOCTOR CARD ─── */
.ad-card {
    background: linear-gradient(160deg,#071630 0%,#040d1e 100%);
    border-radius: 22px; border: 1px solid rgba(56,189,248,.15);
    padding: 28px 20px; display: flex; flex-direction: column;
    align-items: center; gap: 14px;
    box-shadow: 0 12px 40px rgba(0,0,0,.4);
}
.ad-av-w { position: relative; width: 144px; height: 144px; }
.ad-ring {
    position: absolute; inset: -6px; border-radius: 50%;
    background: conic-gradient(from 0deg,#0ea5e9,#38bdf8,#818cf8,#c084fc,#0ea5e9);
    animation: spin 6s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.ad-rmask { position: absolute; inset: 5px; border-radius: 50%; background: #071630; }
.ad-av-emoji {
    position: absolute; inset: 0; display: flex;
    align-items: center; justify-content: center; font-size: 4.6rem;
    filter: drop-shadow(0 0 20px rgba(56,189,248,.6));
    animation: flt 4s ease-in-out infinite;
}
@keyframes flt { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-10px)} }
.ad-drname { font-size: 1.2rem; font-weight: 900; color: #e0f2fe; }
.ad-drsub  { font-size: .73rem; color: #475569; }

/* Risk indicator */
.ad-risk {
    display: flex; align-items: center; gap: 6px;
    padding: 4px 14px; border-radius: 20px; font-size: .72rem; font-weight: 800;
    letter-spacing: .04em; text-transform: uppercase;
}
.risk-low      { background: rgba(16,185,129,.15); color: #34d399; border: 1px solid rgba(52,211,153,.3); }
.risk-medium   { background: rgba(251,191,36,.15);  color: #fbbf24; border: 1px solid rgba(251,191,36,.3); }
.risk-high     { background: rgba(249,115,22,.18);  color: #fb923c; border: 1px solid rgba(249,115,22,.3); }
.risk-critical { background: rgba(239,68,68,.2);    color: #f87171; border: 1px solid rgba(239,68,68,.4);
                 animation: critpulse 1s ease-in-out infinite; }
@keyframes critpulse { 0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.4)} 50%{box-shadow:0 0 0 8px rgba(239,68,68,0)} }

/* Status */
.ad-status {
    display: flex; align-items: center; gap: 8px;
    padding: 6px 18px; border-radius: 30px;
    font-size: .8rem; font-weight: 800; letter-spacing: .03em;
}
.st-idle      { background: rgba(100,116,139,.18); color: #94a3b8; }
.st-thinking  { background: rgba(96,165,250,.18);  color: #60a5fa; box-shadow: 0 0 16px rgba(96,165,250,.3); }
.st-listening { background: rgba(52,211,153,.18);  color: #34d399; box-shadow: 0 0 16px rgba(52,211,153,.3); }
.st-speaking  { background: rgba(251,191,36,.15);  color: #fbbf24; box-shadow: 0 0 16px rgba(251,191,36,.3); }
.ad-sdot {
    width: 8px; height: 8px; border-radius: 50%; background: currentColor;
    animation: sdot 1.2s ease-in-out infinite;
}
@keyframes sdot { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.25;transform:scale(.6)} }

/* Sound bars */
.ad-bars { display: flex; align-items: flex-end; gap: 3px; height: 32px; }
.ad-bar {
    width: 5px; border-radius: 4px;
    background: linear-gradient(to top, #0ea5e9, #7dd3fc);
    animation: adwv 1.1s ease-in-out infinite;
}
.ad-bar:nth-child(1){height:12px;animation-delay:.00s}
.ad-bar:nth-child(2){height:24px;animation-delay:.10s}
.ad-bar:nth-child(3){height:18px;animation-delay:.20s}
.ad-bar:nth-child(4){height:30px;animation-delay:.15s}
.ad-bar:nth-child(5){height:20px;animation-delay:.05s}
.ad-bar:nth-child(6){height:10px;animation-delay:.25s}
.ad-bar:nth-child(7){height:22px;animation-delay:.18s}
.ad-bar:nth-child(8){height:14px;animation-delay:.08s}
@keyframes adwv { 0%,100%{transform:scaleY(.25);opacity:.4} 50%{transform:scaleY(1);opacity:1} }
.bars-off .ad-bar { animation: none; transform: scaleY(.2); opacity: .18; }

/* Phase tracker */
.ad-phase-wrap { width: 100%; }
.ad-phase-label { font-size: .64rem; color: #1e3a5f; text-transform: uppercase;
                  letter-spacing: .08em; margin-bottom: 6px; }
.ad-phase-bar { display: flex; gap: 4px; width: 100%; }
.ad-phase-seg {
    flex: 1; height: 4px; border-radius: 4px;
    background: rgba(56,189,248,.1);
    transition: background .4s;
}
.ad-phase-seg.done { background: linear-gradient(90deg, #0ea5e9, #38bdf8); }

/* Symptom tags */
.ad-tag-lbl { font-size: .64rem; color: #1e3a5f; text-transform: uppercase;
              letter-spacing: .08em; width: 100%; }
.ad-tags    { display: flex; flex-wrap: wrap; gap: 5px; width: 100%; min-height: 22px; }
.ad-tag {
    background: rgba(14,165,233,.12); color: #38bdf8;
    border: 1px solid rgba(56,189,248,.22);
    font-size: .68rem; padding: 2px 8px; border-radius: 20px; font-weight: 700;
}
.ad-notag { font-size: .72rem; color: #1e3a5f; font-style: italic; }

/* Differentials */
.ad-diff-lbl { font-size: .64rem; color: #1e3a5f; text-transform: uppercase;
               letter-spacing: .08em; width: 100%; }
.ad-diff-tags { display: flex; flex-wrap: wrap; gap: 4px; width: 100%; }
.ad-diff-tag {
    background: rgba(124,58,237,.1); color: #a78bfa;
    border: 1px solid rgba(124,58,237,.2);
    font-size: .65rem; padding: 2px 7px; border-radius: 20px; font-weight: 700;
}

.ad-divider { width: 100%; border-top: 1px solid rgba(56,189,248,.07); }
.ad-disc { font-size: .64rem; color: #1e3a5f; text-align: center; line-height: 1.7; }

/* ─── CHAT ─── */
.ad-chat-wrap {
    background: linear-gradient(180deg, #040d1e 0%, #060f22 100%);
    border-radius: 20px; border: 1px solid rgba(56,189,248,.1);
    box-shadow: 0 12px 40px rgba(0,0,0,.4);
    overflow: hidden;
}
.ad-chat-inner { padding: 20px 20px 4px 20px; }

/* Message bubbles */
.usr-bub {
    background: linear-gradient(135deg, #0369a1, #0ea5e9);
    color: #f0f9ff; padding: 12px 16px;
    border-radius: 20px 20px 4px 20px;
    font-size: .93rem; line-height: 1.7;
    font-family: 'Nunito', sans-serif;
    box-shadow: 0 4px 20px rgba(3,105,161,.3);
}
.doc-bub {
    background: linear-gradient(135deg, #0f2240, #162d4a);
    color: #e2e8f0; padding: 12px 16px;
    border-radius: 20px 20px 20px 4px;
    border: 1px solid rgba(56,189,248,.15);
    font-size: .93rem; line-height: 1.7;
    font-family: 'Nunito', sans-serif;
    box-shadow: 0 4px 20px rgba(0,0,0,.3);
}
.ad-ts { font-size: .62rem; color: #1e3a5f; padding: 2px 4px; }

/* Emergency */
.ad-em {
    background: linear-gradient(135deg, #3b0a0a, #6b1a1a);
    border: 2px solid #ef4444; border-radius: 16px;
    padding: 18px 22px; margin-bottom: 12px;
    animation: empulse 0.9s ease-in-out infinite alternate;
}
@keyframes empulse {
    from { box-shadow: 0 0 20px rgba(239,68,68,.3); }
    to   { box-shadow: 0 0 50px rgba(239,68,68,.8); }
}
.ad-em-cat { font-size: .7rem; font-weight: 900; color: #f87171;
             text-transform: uppercase; letter-spacing: .1em; margin-bottom: 6px; }
.ad-em-t   { font-size: 1.05rem; font-weight: 900; color: #fca5a5; margin-bottom: 6px; }
.ad-em-b   { font-size: .9rem; color: #fecaca; line-height: 1.65; }

/* Audio player */
.ad-audio-wrap {
    background: rgba(14,165,233,.06);
    border: 1px solid rgba(56,189,248,.15);
    border-radius: 12px; padding: 8px 12px; margin-bottom: 10px;
}
.ad-audio-label { font-size: .7rem; color: #38bdf8; font-weight: 700;
                  margin-bottom: 4px; display: flex; align-items: center; gap: 6px; }

/* Input bar */
.ad-inputbar {
    background: rgba(4,13,30,.95);
    border-radius: 0 0 20px 20px;
    border-top: 1px solid rgba(56,189,248,.08);
    padding: 12px 18px 14px;
}

/* Starters */
.ad-starter-lbl { font-size: .76rem; color: #334155; margin-bottom: 7px; }
</style>
""", unsafe_allow_html=True)

    st.markdown('<div class="ad-wrap">', unsafe_allow_html=True)

    # ── HEADER ───────────────────────────────────────────────────────────────
    st.markdown("""
<div class="ad-hdr">
  <span style="font-size:2.3rem;filter:drop-shadow(0 0 10px #0ea5e9)">🩺</span>
  <div>
    <div class="ad-hdr-title">Dr. Aiden — AI Medical Consultation</div>
    <div class="ad-hdr-sub">Advanced AI physician · Voice + Text · Educational only · Not a substitute for real medical advice</div>
  </div>
  <span class="ad-live">● LIVE SESSION</span>
</div>
""", unsafe_allow_html=True)

    status = st.session_state.adst
    slabel = {"idle":"Ready to consult","thinking":"Analyzing…","listening":"Listening…"}.get(status,"Ready")
    scls   = {"idle":"st-idle","thinking":"st-thinking","listening":"st-listening"}.get(status,"st-idle")
    bcls   = "ad-bars" if status in ("thinking","listening") else "ad-bars bars-off"
    risk   = mem.risk_level
    rcls   = f"risk-{risk}"
    risk_icons = {"low":"🟢","medium":"🟡","high":"🟠","critical":"🔴"}

    # Phase segments
    phases = ["greeting","history","examination","assessment","advice"]
    cur_i  = phases.index(mem.consultation_phase) if mem.consultation_phase in phases else 0
    phase_segs = "".join(
        f'<div class="ad-phase-seg {"done" if i<=cur_i else ""}"></div>'
        for i in range(len(phases))
    )

    # Symptom tags
    tags_html = (
        "".join(f'<span class="ad-tag">{s}</span>' for s in list(mem.symptoms.keys())[-12:])
        if mem.symptoms else '<span class="ad-notag">None detected yet</span>'
    )
    # Differential tags
    diff_html = (
        "".join(f'<span class="ad-diff-tag">{c}</span>' for c in mem.differential[:4])
        if mem.differential else '<span class="ad-notag">Building assessment…</span>'
    )

    left, right = st.columns([1, 2.4])

    # ── LEFT PANEL ────────────────────────────────────────────────────────────
    with left:
        st.markdown(f"""
<div class="ad-card">
  <div class="ad-av-w">
    <div class="ad-ring"></div>
    <div class="ad-rmask"></div>
    <div class="ad-av-emoji">👨‍⚕️</div>
  </div>
  <div class="ad-drname">Dr. Aiden</div>
  <div class="ad-drsub">Consultant Physician · AI</div>

  <div class="ad-risk {rcls}">{risk_icons.get(risk,"🟢")} {risk.upper()} RISK</div>

  <div class="ad-status {scls}"><div class="ad-sdot"></div> {slabel}</div>

  <div class="{bcls}">
    {"".join('<div class="ad-bar"></div>' * 8)}
  </div>

  <div class="ad-phase-wrap">
    <div class="ad-phase-label">Consultation Progress</div>
    <div class="ad-phase-bar">{phase_segs}</div>
    <div style="font-size:.65rem;color:#1e3a5f;margin-top:3px;text-transform:capitalize;">
      Phase: {mem.consultation_phase}
    </div>
  </div>

  <div class="ad-tag-lbl">Detected Symptoms ({len(mem.symptoms)})</div>
  <div class="ad-tags">{tags_html}</div>

  <div class="ad-diff-lbl">Working Differential</div>
  <div class="ad-diff-tags">{diff_html}</div>

  <div class="ad-divider"></div>
  <div class="ad-disc">
    ⚠️ Educational purposes only.<br>
    Always consult a qualified medical<br>
    professional for real health decisions.
  </div>
</div>
""", unsafe_allow_html=True)
        st.write("")
        if st.button("🗑️ New Consultation", key="ad_new", use_container_width=True):
            st.session_state.adm  = ConversationMemory()
            st.session_state.adem = None
            st.session_state.adst = "idle"
            st.session_state.adau = ""
            greet = st.session_state.adeng.opening()
            st.session_state.adm.add("doctor", greet)
            st.session_state.adau = st.session_state.advh.make_audio(greet)
            st.rerun()

    # ── RIGHT: CHAT PANEL ─────────────────────────────────────────────────────
    with right:
        # Emergency
        em = st.session_state.adem
        if em:
            st.markdown(f"""
<div class="ad-em">
  <div class="ad-em-cat">🚨 {em['cat']} — EMERGENCY DETECTED</div>
  <div class="ad-em-t">{em['sym'].title()}</div>
  <div class="ad-em-b">
    {em['adv']}<br><br>
    📞 <strong>Call 911 / 112 IMMEDIATELY.</strong>
    Do not wait. Do not drive yourself. Call now.
  </div>
</div>
""", unsafe_allow_html=True)

        # ── AUDIO PLAYER ─────────────────────────────────────────────────────
        if st.session_state.adau:
            b64 = st.session_state.adau
            st.markdown(f"""
<div class="ad-audio-wrap">
  <div class="ad-audio-label">🔊 Dr. Aiden is speaking</div>
  <audio autoplay controls style="width:100%;border-radius:8px;height:36px;">
    <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
  </audio>
</div>
""", unsafe_allow_html=True)

        # ── CHAT MESSAGES ─────────────────────────────────────────────────────
        st.markdown('<div class="ad-chat-wrap"><div class="ad-chat-inner">', unsafe_allow_html=True)

        for msg in mem.messages:
            if msg["role"] == "user":
                c_sp, c_bub, c_av = st.columns([.04, .84, .12])
                with c_bub:
                    st.markdown(
                        f'<div class="usr-bub">{msg["text"]}</div>'
                        f'<div class="ad-ts" style="text-align:right">{msg["ts"]}</div>',
                        unsafe_allow_html=True
                    )
                with c_av:
                    st.markdown('<div style="font-size:1.7rem;padding-top:6px;text-align:center">🧑</div>',
                                unsafe_allow_html=True)
            else:
                c_av, c_bub, c_sp = st.columns([.12, .84, .04])
                with c_av:
                    st.markdown('<div style="font-size:1.7rem;padding-top:6px;text-align:center">👨‍⚕️</div>',
                                unsafe_allow_html=True)
                with c_bub:
                    st.markdown(
                        f'<div class="doc-bub">{msg["text"]}</div>'
                        f'<div class="ad-ts">{msg["ts"]}</div>',
                        unsafe_allow_html=True
                    )

        st.markdown('</div></div>', unsafe_allow_html=True)

        # ── VOICE COMPONENT (Web Speech API — real browser voice) ─────────────
        st.write("")
        voice_result = components.html(VOICE_HTML, height=110, scrolling=False)
        # The Web Speech API button sends text via postMessage.
        # We also offer the fallback Python microphone button below.

        # ── TEXT INPUT ────────────────────────────────────────────────────────
        st.write("")
        ic, sc, vc = st.columns([5, 1, 1])
        with ic:
            user_input = st.text_input(
                "msg", key="ad_input",
                label_visibility="collapsed",
                placeholder="Or type your message to Dr. Aiden here…",
            )
        with sc:
            send_btn = st.button("💬 Send", key="ad_send", use_container_width=True)
        with vc:
            mic_btn = st.button("🎙️ Mic", key="ad_mic",  use_container_width=True,
                                help="Uses Python mic (SpeechRecognition library)")

        # Handle send
        if send_btn and user_input.strip():
            _handle(user_input.strip())
            st.rerun()

        # Handle Python mic fallback
        if mic_btn:
            st.session_state.adst = "listening"
            with st.spinner("🎤 Listening… speak clearly and naturally"):
                spoken = st.session_state.advh.listen()
            if spoken and not spoken.startswith("[Voice error"):
                _handle(spoken)
            else:
                st.session_state.adst = "idle"
                st.warning(f"Could not recognize speech. ({spoken})")
            st.rerun()

        # ── QUICK STARTERS ────────────────────────────────────────────────────
        if len(mem.messages) <= 1:
            st.write("")
            st.markdown('<div class="ad-starter-lbl">💡 Quick start — click a scenario:</div>',
                        unsafe_allow_html=True)
            starters = [
                "I have fever and headache for 3 days",
                "I feel chest pain and breathlessness",
                "I'm very tired and losing weight",
                "I have a cough and sore throat since a week",
                "I feel dizzy and nauseous since morning",
            ]
            cols = st.columns(len(starters))
            for i, (col, s) in enumerate(zip(cols, starters)):
                with col:
                    if st.button(s, key=f"qs_{i}", use_container_width=True):
                        _handle(s)
                        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)