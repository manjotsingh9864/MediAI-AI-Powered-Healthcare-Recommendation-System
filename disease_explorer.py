"""
╔══════════════════════════════════════════════════════════════════════════════╗
║         DISEASE INTELLIGENCE NEXUS — PURE AI EDITION v4.0                  ║
║         100% Ollama-Powered · Zero Static Data · All AI Responses          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import plotly.graph_objects as go
import requests
import json
import re

# ─────────────────────────────────────────────────────────────────────────────
#  OLLAMA CONFIG
# ─────────────────────────────────────────────────────────────────────────────

OLLAMA_BASE     = "http://localhost:11434"
OLLAMA_GENERATE = f"{OLLAMA_BASE}/api/generate"
OLLAMA_TAGS     = f"{OLLAMA_BASE}/api/tags"

DEFAULT_MODELS = [
    "llama3.1:8b",
    "llama3.2-vision:11b", 
    "llama3:latest",
    "mistral", "mistral-nemo", "gemma2", "phi3",
    "qwen2.5", "deepseek-r1", "medllama2", "meditron",
]

MEDICAL_SYSTEM = (
    "You are a world-class senior clinical physician with 30 years of experience. "
    "Provide detailed, evidence-based, compassionate responses. "
    "Use rich markdown: ## headers, bullet points, **bold**, tables. "
    "End with a reminder this is educational, not a substitute for professional medical advice."
)


def check_ollama():
    try:
        r = requests.get(OLLAMA_TAGS, timeout=3)
        if r.status_code == 200:
            names = [m["name"] for m in r.json().get("models", [])]
            return True, names
    except Exception:
        pass
    return False, []


def ollama_stream(prompt: str, system: str, model: str) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": True,
        "options": {"temperature": 0.72, "top_p": 0.92, "num_predict": 2048},
    }
    full = ""
    try:
        with requests.post(OLLAMA_GENERATE, json=payload, stream=True, timeout=180) as resp:
            for line in resp.iter_lines():
                if line:
                    data = json.loads(line)
                    full += data.get("response", "")
                    if data.get("done"):
                        break
    except requests.exceptions.ConnectionError:
        return "⚠️ **Ollama is not running.** Start it:\n```\nollama serve\nollama pull llama3.2\n```"
    except Exception as e:
        return f"⚠️ Error: {e}"
    return full


# ─────────────────────────────────────────────────────────────────────────────
#  OLLAMA LIVE STREAM (for progressive markdown output)
# ─────────────────────────────────────────────────────────────────────────────
def ollama_live_stream(prompt, system, model, placeholder):

    payload = {
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": True,
        "options": {
            "temperature": 0.72,
            "top_p": 0.92,
            "num_predict": 2048
        }
    }

    full_response = ""

    try:
        with requests.post(
            OLLAMA_GENERATE,
            json=payload,
            stream=True,
            timeout=300
        ) as resp:

            for line in resp.iter_lines():

                if line:

                    data = json.loads(line)

                    chunk = data.get("response", "")

                    full_response += chunk

                    placeholder.markdown(full_response)

                    if data.get("done"):
                        break

    except Exception as e:
        placeholder.error(f"Error: {e}")

    return full_response


# ─────────────────────────────────────────────────────────────────────────────
#  AI PROMPT ENGINES
# ─────────────────────────────────────────────────────────────────────────────

def ai_overview(disease: str, model: str) -> str:
    return ollama_stream(f"""Provide a COMPREHENSIVE clinical deep-dive on **{disease}**.

## 🔬 What Is It?
Pathophysiology, mechanism of disease, organ systems involved.

## 🧬 Who Gets It? (Risk Factors)
Age, gender, genetics, lifestyle, demographics. Include prevalence statistics.

## 📈 How It Progresses
Early → Mild → Moderate → Severe → Critical stages with specific symptoms at each.

## 🚨 Emergency Red Flags
**Bold** the 5 signs requiring immediate ER visit.

## 🌍 Global Burden
Mortality, morbidity, economic impact, global statistics.

## 🔗 Common Comorbidities
Which conditions frequently co-occur and why.

Write in expert yet accessible language.""", MEDICAL_SYSTEM, model)


def ai_treatment(disease: str, model: str) -> str:
    return ollama_stream(f"""Provide a COMPLETE evidence-based treatment guide for **{disease}**.

## 💊 First-Line Medications
Drug names, drug classes, mechanism of action, dosing principles, common side effects.

## 🔄 Second-Line & Alternative Treatments
When first-line fails: alternatives, combinations, escalation strategies.

## 🏥 Procedures & Interventions
Surgical options, minimally invasive procedures, when they're indicated.

## 🌿 Complementary Approaches
Evidence-based complementary therapies (supplements, herbal, mind-body).

## 📋 Treatment Monitoring
What labs/vitals to track, how often, target values, when to adjust therapy.

## ⚠️ Drug Interactions & Contraindications
Critical interactions, who should NOT take certain medications.

Be specific with drug names and mechanisms.""", MEDICAL_SYSTEM, model)


def ai_lifestyle(disease: str, model: str) -> str:
    return ollama_stream(f"""Create a COMPLETE lifestyle management guide for **{disease}**.

## 🥗 Nutritional Therapy
### Foods to Eat (with biochemical reasoning)
List 10+ specific foods and WHY they help at the molecular level.

### Foods to AVOID (with reasoning)
List 10+ foods to avoid and the mechanism of harm.

### Sample Day Meal Plan
Breakfast → Snack → Lunch → Snack → Dinner with portions.

## 🏃 Exercise Protocol
### Recommended Activities
Type, intensity, duration, frequency — with physiological rationale.

### Progression Plan
Week 1 → Month 1 → Month 3 progressive plan.

### Contraindicated Exercises
What to avoid and why.

## 😴 Sleep & Stress Management
How sleep and stress impact this disease. Specific interventions.

## 🚭 Lifestyle Modifications
Smoking, alcohol, occupational hazards, environmental factors.

Be specific and actionable.""", MEDICAL_SYSTEM, model)


def ai_prevention(disease: str, model: str) -> str:
    return ollama_stream(f"""Create the ULTIMATE prevention guide for **{disease}**.

## 🛡️ Primary Prevention
Who is at risk and how to prevent the disease from ever developing.
- Lifestyle interventions with specific targets
- Screening protocols (who, what test, how often, at what age)
- Vaccinations if applicable

## 🔄 Secondary Prevention
For those diagnosed — preventing progression and complications.

## 🧬 Genetic Risk Reduction
For those with family history — genetic counseling, early testing, proactive measures.

## 📅 Screening Schedule
Specific tests, ages, frequencies, and who qualifies.

## 💡 Top 10 Daily Prevention Habits
Ranked by scientific evidence of impact.

## 🌍 Public Health Perspective
Community and population-level interventions.""", MEDICAL_SYSTEM, model)


def ai_comparison(d1: str, d2: str, model: str) -> str:
    return ollama_stream(f"""Perform a MASTER-LEVEL clinical comparison of **{d1}** vs **{d2}**.

## ⚡ Executive Summary (3 sentences)
Which is more dangerous, more treatable, more preventable?

## 🔬 Pathophysiology Comparison
| Aspect | {d1} | {d2} |
|--------|-------|-------|
| Primary mechanism | | |
| Organs affected | | |
| Progression speed | | |
| Reversibility | | |

## 🎯 Symptom Overlap & Differentiation
What symptoms are SHARED? What is unique to each? Clinical pearl for distinguishing them.

## 💊 Treatment Philosophy
How treatment approaches differ. Can treating one help or harm the other?

## 📊 Prognosis Comparison
| Metric | {d1} | {d2} |
|--------|-------|-------|
| Acute mortality risk | | |
| Chronicity | | |
| Treatability | | |
| QoL impact | | |
| Prevention potential | | |

## ⚠️ Dangerous Interactions
If someone has BOTH simultaneously — drug interactions, compounding risks.

## 🥗 Dietary Comparison
Common dietary principles vs conflicting advice. What to do if managing both.

## 🔗 Co-occurrence Risk
Can these diseases occur together? How common? What complications arise?

## 🩺 AI Clinical Verdict
Which is overall more complex to manage, and WHY.""", MEDICAL_SYSTEM, model)


def ai_personal_plan(disease: str, age: int, gender: str, severity: str, conditions: str, model: str) -> str:
    return ollama_stream(f"""Create a PERSONALIZED management plan:

Patient: **{age}yo {gender}** with **{disease}** ({severity} severity)
Other conditions: {conditions or "None"}

## 🎯 Personalized Risk Assessment
Based on this specific profile, what are the unique risks and priorities?

## 📅 Days 1–7: Immediate Actions
Step-by-step first week protocol.

## 📆 30-Day Protocol
Weekly goals, monitoring schedule, key milestones.

## 🗓️ 3-Month Targets
Lab values, symptom goals, lifestyle milestones.

## 💊 Medication Timing Guide
Optimal timing relative to meals, sleep, other medications.

## 🥗 Personalized 7-Day Meal Plan
Tailored to age, gender, severity. Day-by-day plan.

## 🏃 Progressive Exercise Plan
Week 1 → Week 4, safe for this severity level.

## 🚨 Emergency Card
What THIS patient should do in a crisis.""", MEDICAL_SYSTEM, model)


def ai_quiz(disease: str, model: str) -> str:
    return ollama_stream(f"""Create a 5-question medical knowledge quiz about **{disease}**.

Format EXACTLY:

**Q1: [Question]**
A) [option]  B) [option]  C) [option]  D) [option]
✅ **Answer: [letter]** — [2-sentence explanation]

**Q2: [Question]**
...and so on for Q3, Q4, Q5.

Cover: pathophysiology, symptoms, treatment, lifestyle, emergency signs.""", MEDICAL_SYSTEM, model)


def ai_myth_buster(disease: str, model: str) -> str:
    return ollama_stream(f"""Debunk the TOP 8 myths about **{disease}**.

### ❌ Myth #1: "[The myth]"
**✅ Reality:** [4-sentence evidence-based truth]

...repeat for myths 2–8.

Be specific, cite research consensus, be compassionate.""", MEDICAL_SYSTEM, model)


def ai_chat(question: str, disease: str, history: list, model: str) -> str:
    hist = "\n".join([f"{'Patient' if m['r']=='user' else 'Doctor'}: {m['t']}" for m in history[-6:]])
    return ollama_stream(
        f"Disease context: {disease}\n\nConversation:\n{hist}\n\nPatient: {question}\n\nAnswer as a compassionate medical expert. Be specific and practical. Flag anything requiring emergency care.",
        MEDICAL_SYSTEM, model
    )


def ai_drug_guide(disease: str, model: str) -> str:
    return ollama_stream(f"""Create a COMPREHENSIVE drug reference guide for **{disease}**.

## 💊 Drug Classes Used

For each major drug class:
### [Drug Class Name]
- **Examples:** [specific drug names]
- **How it works:** [mechanism in plain language]
- **When used:** [indications]
- **Side effects:** [common and serious]
- **Monitoring:** [what to watch]
- **Patient tips:** [practical advice]

Cover ALL relevant drug classes. Include:
- First-line agents
- Second-line agents  
- Adjunct therapies
- OTC options
- What to AVOID

End with a drugs-to-avoid table.""", MEDICAL_SYSTEM, model)


def ai_research_frontiers(disease: str, model: str) -> str:
    return ollama_stream(f"""Summarize the CUTTING-EDGE research and future of **{disease}** treatment.

## 🚀 Emerging Therapies
New drug classes, novel mechanisms, breakthrough approaches in clinical trials.

## 🧬 Gene & Cell Therapy
Any gene editing, CAR-T, stem cell, or cellular approaches being developed.

## 🤖 AI & Digital Health
How AI, wearables, apps, and digital tools are changing management.

## 💉 Vaccine Development
Any vaccines in development or recently approved.

## 🔬 Biomarker Discoveries
New biomarkers for earlier diagnosis, better prognosis, or treatment response.

## 📅 What's Coming in 5 Years
Most promising near-term advances that patients should know about.

Be specific about real ongoing research (as of 2026).""", MEDICAL_SYSTEM, model)


# ─────────────────────────────────────────────────────────────────────────────
#  CSS
# ─────────────────────────────────────────────────────────────────────────────

def inject_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&family=DM+Mono:ital,wght@0,300;0,400;0,500;1,300&family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,600;0,9..144,900;1,9..144,300&display=swap');

:root {
  --ink:    #0a0e1a;
  --paper:  #0d1224;
  --card:   #121930;
  --card2:  #172040;
  --rim:    rgba(120,140,255,0.12);
  --rim2:   rgba(120,140,255,0.25);
  --glow:   rgba(100,120,255,0.18);

  --neon:   #7c8fff;
  --gold:   #f0c060;
  --mint:   #3fffa8;
  --coral:  #ff6b6b;
  --sky:    #60cfff;
  --violet: #b060ff;
  --rose:   #ff60a8;

  --text:   #dde4f5;
  --dim:    #606880;
  --muted:  #404860;

  --r: 16px;
  --r2: 10px;
  --ff: 'Syne', sans-serif;
  --fm: 'DM Mono', monospace;
  --fd: 'Fraunces', serif;
}

html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
  background: var(--ink) !important;
  color: var(--text) !important;
  font-family: var(--ff) !important;
}
[data-testid="stSidebar"] {
  background: var(--paper) !important;
  border-right: 1px solid var(--rim) !important;
}
[data-testid="stSidebar"] * { color: var(--text) !important; }
header[data-testid="stHeader"] { background: transparent !important; }
.block-container { padding: 1.5rem 2rem !important; }

/* ── HERO ── */
.din-hero {
  position: relative;
  background: var(--card);
  border: 1px solid var(--rim2);
  border-radius: 28px;
  padding: 64px 48px 56px;
  text-align: center;
  margin-bottom: 40px;
  overflow: hidden;
}
.din-hero::before {
  content: '';
  position: absolute; inset: 0;
  background:
    radial-gradient(ellipse 80% 60% at 0% 0%, rgba(124,143,255,0.15), transparent 55%),
    radial-gradient(ellipse 50% 50% at 100% 100%, rgba(240,192,96,0.10), transparent 55%),
    radial-gradient(ellipse 40% 40% at 50% 50%, rgba(63,255,168,0.05), transparent 60%);
  pointer-events: none;
}
.din-hero::after {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--neon), var(--gold), var(--mint), transparent);
}
.din-title {
  font-family: var(--fd) !important;
  font-size: clamp(2.2rem, 4.5vw, 3.8rem) !important;
  font-weight: 900 !important;
  font-style: italic;
  background: linear-gradient(130deg, #dde4f5 0%, var(--neon) 40%, var(--gold) 100%);
  -webkit-background-clip: text !important;
  -webkit-text-fill-color: transparent !important;
  margin: 0 0 12px 0 !important;
  line-height: 1.1 !important;
}
.din-sub {
  font-family: var(--fm) !important;
  font-size: 0.82rem;
  color: var(--dim) !important;
  -webkit-text-fill-color: unset !important;
  letter-spacing: 0.5px;
}
.din-pills {
  display: flex; flex-wrap: wrap;
  justify-content: center; gap: 8px;
  margin-top: 28px;
}
.din-pill {
  background: rgba(124,143,255,0.08);
  border: 1px solid var(--rim2);
  border-radius: 100px;
  padding: 6px 16px;
  font-family: var(--fm);
  font-size: 0.73rem;
  color: var(--dim) !important;
  -webkit-text-fill-color: unset !important;
  letter-spacing: 0.4px;
}

/* ── SIDEBAR HEADER ── */
.sb-hd {
  background: linear-gradient(135deg, rgba(124,143,255,0.10), rgba(240,192,96,0.06));
  border: 1px solid var(--rim2);
  border-radius: var(--r);
  padding: 18px;
  text-align: center;
  margin-bottom: 16px;
}
.sb-hd h3 {
  font-family: var(--ff) !important;
  font-size: 1rem !important;
  font-weight: 800 !important;
  color: var(--text) !important;
  -webkit-text-fill-color: unset !important;
  margin: 0 !important;
}
.online  { display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--mint);box-shadow:0 0 6px var(--mint);margin-right:5px; }
.offline { display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--coral);box-shadow:0 0 6px var(--coral);margin-right:5px; }

/* ── DISEASE HEADER ── */
.dh {
  background: var(--card);
  border: 1px solid var(--rim2);
  border-radius: 24px;
  padding: 44px 36px 38px;
  text-align: center;
  margin-bottom: 28px;
  position: relative;
  overflow: hidden;
}
.dh::before {
  content: '';
  position: absolute; inset: 0;
  background: radial-gradient(ellipse 60% 60% at 50% -20%, rgba(124,143,255,0.12), transparent 65%);
  pointer-events: none;
}
.dh-name {
  font-family: var(--fd) !important;
  font-size: clamp(2rem, 4vw, 3.2rem) !important;
  font-weight: 900 !important;
  color: var(--text) !important;
  -webkit-text-fill-color: unset !important;
  margin: 0 0 8px 0 !important;
  position: relative; z-index: 2;
}
.dh-sub {
  font-family: var(--fm);
  font-size: 0.8rem;
  color: var(--dim) !important;
  position: relative; z-index: 2;
}

/* ── BADGE GRID ── */
.bgrid { display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0; justify-content: center; }
.bg {
  background: var(--card);
  border: 1px solid var(--rim2);
  border-radius: var(--r2);
  padding: 10px 16px;
  font-size: 0.82rem;
  font-family: var(--fm);
  display: flex; align-items: center; gap: 7px;
  color: var(--dim) !important;
}
.bg strong { color: var(--text) !important; }
.bg-n { border-color: var(--neon);   background: rgba(124,143,255,0.07); }
.bg-g { border-color: var(--gold);   background: rgba(240,192,96,0.07); }
.bg-m { border-color: var(--mint);   background: rgba(63,255,168,0.07); }
.bg-c { border-color: var(--coral);  background: rgba(255,107,107,0.07); }
.bg-s { border-color: var(--sky);    background: rgba(96,207,255,0.07); }
.bg-v { border-color: var(--violet); background: rgba(176,96,255,0.07); }

/* ── AI OUTPUT ── */
.ai-box {
  background: linear-gradient(140deg, var(--card) 0%, #1a2550 100%);
  border: 1px solid var(--neon);
  border-radius: var(--r);
  padding: 30px;
  margin: 16px 0;
  position: relative;
}
.ai-box::before {
  content: '⬡ LLAMA AI';
  font-family: var(--fm);
  font-size: 0.62rem;
  letter-spacing: 2.5px;
  color: var(--neon);
  position: absolute;
  top: -10px; left: 20px;
  background: var(--ink);
  padding: 0 10px;
}
.ai-box p, .ai-box li, .ai-box div {
  color: var(--text) !important;
  -webkit-text-fill-color: unset !important;
  line-height: 1.85;
}
.ai-box h1, .ai-box h2, .ai-box h3, .ai-box h4 {
  color: var(--gold) !important;
  font-family: var(--ff) !important;
  -webkit-text-fill-color: unset !important;
}
.ai-box strong { color: var(--sky) !important; -webkit-text-fill-color: unset !important; }
.ai-box em    { color: var(--mint) !important; -webkit-text-fill-color: unset !important; }
.ai-box table { width: 100%; border-collapse: collapse; margin: 14px 0; }
.ai-box th {
  background: rgba(124,143,255,0.12);
  color: var(--neon) !important;
  padding: 9px 14px; text-align: left;
  border-bottom: 1px solid var(--rim2);
}
.ai-box td {
  padding: 8px 14px;
  border-bottom: 1px solid var(--rim);
  color: var(--text) !important;
}
.ai-box code {
  background: rgba(124,143,255,0.10);
  color: var(--mint) !important;
  border-radius: 4px;
  padding: 1px 6px;
  font-family: var(--fm);
}

/* ── CMP HERO ── */
.cmp-wrap {
  background: var(--card);
  border: 1px solid var(--rim2);
  border-radius: 28px;
  padding: 50px 40px;
  text-align: center;
  margin-bottom: 32px;
  position: relative; overflow: hidden;
}
.cmp-wrap::before {
  content: '';
  position: absolute; inset: 0;
  background:
    radial-gradient(ellipse 50% 80% at 0% 50%, rgba(124,143,255,0.12), transparent 60%),
    radial-gradient(ellipse 50% 80% at 100% 50%, rgba(255,107,107,0.10), transparent 60%);
  pointer-events: none;
}
.vs-tag {
  display: inline-block;
  background: rgba(255,255,255,0.05);
  border: 1px solid var(--rim2);
  border-radius: 100px;
  padding: 3px 16px;
  font-family: var(--fm);
  font-size: 0.85rem;
  color: var(--dim) !important;
  margin: 0 12px;
}

/* ── SECTION HEAD ── */
.sh {
  font-family: var(--ff) !important;
  font-size: 1.2rem !important;
  font-weight: 800 !important;
  color: var(--text) !important;
  -webkit-text-fill-color: unset !important;
  border-bottom: 1px solid var(--rim);
  padding-bottom: 10px;
  margin: 28px 0 14px 0 !important;
  display: flex; align-items: center; gap: 8px;
}

/* ── CHAT ── */
.chat-u {
  background: rgba(124,143,255,0.10);
  border: 1px solid var(--neon);
  border-radius: 16px 16px 4px 16px;
  padding: 12px 18px; margin: 8px 0 8px 48px;
  font-size: 0.92rem; color: var(--text) !important;
}
.chat-a {
  background: var(--card);
  border: 1px solid var(--rim2);
  border-radius: 16px 16px 16px 4px;
  padding: 16px 20px; margin: 8px 48px 8px 0;
  font-size: 0.92rem; color: var(--text) !important;
  line-height: 1.75;
}
.chat-lbl {
  font-family: var(--fm);
  font-size: 0.66rem;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--muted) !important;
  margin-bottom: 2px;
}

/* ── ALERTS ── */
.al {
  background: var(--card);
  border: 1px solid;
  border-radius: var(--r);
  padding: 14px 18px;
  margin: 10px 0;
  display: flex; align-items: flex-start; gap: 10px;
}
.al-warn { border-color: var(--gold);  background: rgba(240,192,96,0.06); }
.al-info { border-color: var(--sky);   background: rgba(96,207,255,0.06); }
.al-ok   { border-color: var(--mint);  background: rgba(63,255,168,0.06); }
.al-bad  { border-color: var(--coral); background: rgba(255,107,107,0.06); }
.al-neon { border-color: var(--neon);  background: rgba(124,143,255,0.06); }

/* ── STAT TILES ── */
.st-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 20px 0; }
.st-tile {
  background: var(--card);
  border: 1px solid var(--rim);
  border-radius: var(--r);
  padding: 18px 12px;
  text-align: center;
  transition: all 0.2s ease;
}
.st-tile:hover {
  border-color: var(--rim2);
  background: var(--card2);
  transform: translateY(-3px);
  box-shadow: 0 8px 24px var(--glow);
}
.st-num { font-family: var(--ff); font-size: 2.2rem; font-weight: 900; line-height: 1; }
.st-lbl { font-family: var(--fm); font-size: 0.68rem; color: var(--muted); text-transform: uppercase; letter-spacing: 1px; margin-top: 6px; }

/* ── STREAMLIT OVERRIDES ── */
.stTabs [data-baseweb="tab-list"] {
  background: var(--paper) !important;
  border-radius: 12px !important;
  padding: 5px !important;
  gap: 3px !important;
  border: 1px solid var(--rim) !important;
}
.stTabs [data-baseweb="tab"] {
  background: transparent !important;
  color: var(--dim) !important;
  border-radius: 9px !important;
  font-family: var(--fm) !important;
  font-size: 0.74rem !important;
  letter-spacing: 0.3px !important;
  padding: 7px 14px !important;
  border: none !important;
}
.stTabs [aria-selected="true"] {
  background: var(--card) !important;
  color: var(--gold) !important;
  border: 1px solid var(--rim2) !important;
}
.stTextInput input, .stTextArea textarea {
  background: var(--card) !important;
  border: 1px solid var(--rim2) !important;
  color: var(--text) !important;
  border-radius: var(--r2) !important;
  font-family: var(--ff) !important;
}
.stSelectbox [data-baseweb="select"] { background: var(--card) !important; border: 1px solid var(--rim2) !important; }
.stMultiSelect [data-baseweb="select"] { background: var(--card) !important; border: 1px solid var(--rim2) !important; }
.stMultiSelect [data-baseweb="select"] * { color: var(--text) !important; background: var(--card) !important; }
.stButton button {
  background: var(--card) !important;
  border: 1px solid var(--rim2) !important;
  color: var(--text) !important;
  font-family: var(--fm) !important;
  font-size: 0.77rem !important;
  border-radius: var(--r2) !important;
  transition: all 0.2s !important;
}
.stButton button:hover {
  border-color: var(--neon) !important;
  color: var(--neon) !important;
  box-shadow: 0 0 18px var(--glow) !important;
}
.stButton button[kind="primary"] {
  background: linear-gradient(135deg, var(--neon), var(--violet)) !important;
  border: none !important;
  color: #0a0e1a !important;
  font-weight: 800 !important;
}
.stNumberInput input { background: var(--card) !important; border: 1px solid var(--rim2) !important; color: var(--text) !important; }
.stMarkdown p { color: var(--text) !important; }
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: var(--ink); }
::-webkit-scrollbar-thumb { background: var(--rim2); border-radius: 2px; }
::-webkit-scrollbar-thumb:hover { background: var(--neon); }

/* ── COMPARE SPLIT ── */
.split-l { color: var(--neon) !important; font-family: var(--fd); font-weight: 900; font-style: italic; }
.split-r { color: var(--coral) !important; font-family: var(--fd); font-weight: 900; font-style: italic; }

.stMarkdown p { color: var(--text) !important; }
/* Make disease selector labels brighter */
label[data-testid="stWidgetLabel"] p,
label[data-testid="stWidgetLabel"] span,
.stMultiSelect label,
.stSelectbox label {
  color: #dde4f5 !important;
  opacity: 1 !important;
  font-weight: 700 !important;
}

@media(max-width:768px){.st-grid{grid-template-columns:repeat(2,1fr);}.din-hero{padding:36px 20px;}}
</style>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
#  PLOTLY HELPERS
# ─────────────────────────────────────────────────────────────────────────────

_PL = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Mono, monospace", color="#606880"),
    margin=dict(t=50, b=30, l=30, r=30)
)

def radar_chart(title: str, labels: list, values: list, color: str) -> go.Figure:
    v = values + values[:1]
    l = labels + labels[:1]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=v, theta=l, fill="toself",
        fillcolor=color.replace(")", ",0.15)").replace("rgb", "rgba") if "rgb" in color else "rgba(124,143,255,0.12)",
        line=dict(color=color, width=2.5),
        marker=dict(size=8, color=color),
        hovertemplate="<b>%{theta}</b><extra></extra>",
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, max(v or [1]) + 1],
                            tickfont=dict(size=9), gridcolor="rgba(255,255,255,0.05)"),
            angularaxis=dict(tickfont=dict(size=11, color="#909cb8"), gridcolor="rgba(255,255,255,0.05)"),
            bgcolor="rgba(0,0,0,0)",
        ),
        title=dict(text=f"<b>{title}</b>", font=dict(size=14, color="#dde4f5"), x=0.5),
        **_PL, height=360
    )
    return fig


def gauge_chart(value: float, label: str, color: str, max_v: float = 100) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=round(value, 1),
        title=dict(text=f"<b>{label}</b>", font=dict(size=13, color="#dde4f5")),
        number=dict(font=dict(size=36, color=color)),
        gauge=dict(
            axis=dict(range=[0, max_v], tickwidth=1, tickcolor="rgba(255,255,255,0.10)"),
            bar=dict(color=color, thickness=0.65),
            bgcolor="rgba(255,255,255,0.03)",
            borderwidth=2, bordercolor="rgba(255,255,255,0.06)",
            steps=[{"range": [0, max_v*0.4],  "color": "rgba(63,255,168,0.08)"},
                   {"range": [max_v*0.4, max_v*0.7], "color": "rgba(240,192,96,0.08)"},
                   {"range": [max_v*0.7, max_v], "color": "rgba(255,107,107,0.08)"}],
            threshold=dict(line=dict(color=color, width=3), thickness=0.8, value=value),
        ),
    ))
    fig.update_layout(**_PL, height=240, margin=dict(l=25, r=25, t=50, b=15))
    return fig


def bar_compare(d1: str, d2: str, labels: list, v1: list, v2: list) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(name=d1, y=labels, x=v1, orientation="h",
                         marker=dict(color="#7c8fff", line=dict(color="#0a0e1a", width=2)),
                         text=v1, textposition="outside", textfont=dict(color="#7c8fff", size=13)))
    fig.add_trace(go.Bar(name=d2, y=labels, x=v2, orientation="h",
                         marker=dict(color="#ff6b6b", line=dict(color="#0a0e1a", width=2)),
                         text=v2, textposition="outside", textfont=dict(color="#ff6b6b", size=13)))
    fig.update_layout(
        title=dict(text="<b>AI Sections Generated</b>", font=dict(size=14, color="#dde4f5"), x=0.5),
        barmode="group",
        xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(tickfont=dict(size=12, color="#909cb8")),
        legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center", bgcolor="rgba(0,0,0,0)"),
        **_PL, height=320, margin=dict(t=70, b=30)
    )
    return fig


# ─────────────────────────────────────────────────────────────────────────────
#  RENDER HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def alert(txt: str, kind: str = "info"):
    kinds = {"info": "al-info", "warn": "al-warn", "ok": "al-ok", "bad": "al-bad", "neon": "al-neon"}
    icons = {"info": "ℹ️", "warn": "⚠️", "ok": "✅", "bad": "🚫", "neon": "🤖"}
    cls = kinds.get(kind, "al-info")
    ico = icons.get(kind, "ℹ️")
    st.markdown(f'<div class="al {cls}"><span>{ico}</span><span style="color:var(--text);font-size:0.92rem;">{txt}</span></div>', unsafe_allow_html=True)


def sec(title: str):
    st.markdown(f'<div class="sh">{title}</div>', unsafe_allow_html=True)


def ollama_badge(online: bool, n: int):
    if online:
        return f'<div class="bg bg-m" style="width:100%;box-sizing:border-box;margin-bottom:8px;"><span class="online"></span><strong>Ollama Online</strong>&nbsp;·&nbsp;{n} model(s)</div>'
    return '<div class="bg bg-c" style="width:100%;box-sizing:border-box;margin-bottom:8px;"><span class="offline"></span><strong>Ollama Offline</strong></div>'


def ai_section(content: str):
    """Render AI output in styled box."""
    st.markdown(f'<div class="ai-box">{content}</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
#  PDF EXPORT HELPER
# ─────────────────────────────────────────────────────────────────────────────
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def text_to_pdf_bytes(title: str, content: str):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()

    story = [Paragraph(title, styles['Title']), Spacer(1, 12)]

    for line in content.split("\n"):
        if line.strip():
            story.append(Paragraph(line.replace("<", "&lt;").replace(">", "&gt;"), styles['BodyText']))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN ENTRY
# ─────────────────────────────────────────────────────────────────────────────

def render_disease_explorer(description=None, precautions=None, medications=None, diets=None, workout=None):
    """
    Fully self-contained AI-powered disease explorer.
    Static datasets (precautions/medications/diets/workout) are accepted for
    compatibility but NOT used — all responses come from Ollama.
    """

    inject_css()

    # Ollama check
    ollama_ok, avail_models = check_ollama()

    # Session state
    defaults = {
        "din_model": avail_models[0] if avail_models else DEFAULT_MODELS[0],
        "din_chat": [],
        "din_cmp_chat": [],
        "din_results": {},
        "din_selected": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    # Build disease list — handle dict, DataFrame, or None
    import pandas as pd

    disease_list = []
    if description is not None:
        if isinstance(description, dict):
            disease_list = sorted(description.keys())
        elif isinstance(description, pd.DataFrame):
            if "Disease" in description.columns:
                disease_list = sorted(description["Disease"].dropna().astype(str).unique().tolist())
            elif not description.empty:
                disease_list = sorted(description.index.astype(str).unique().tolist())

    # Global fallback list when no dataset is supplied
    if not disease_list:
        disease_list = sorted([
            "Diabetes","Hypertension","Asthma","COPD","Tuberculosis","Pneumonia",
            "COVID-19","Heart Failure","Coronary Artery Disease","Stroke",
            "Migraine","Epilepsy","Parkinson Disease","Alzheimer Disease",
            "Anxiety Disorder","Depression","Bipolar Disorder","Schizophrenia",
            "Hypothyroidism","Hyperthyroidism","Obesity","PCOS",
            "Chronic Kidney Disease","Kidney Stones","Liver Cirrhosis","Hepatitis B",
            "Hepatitis C","GERD","Peptic Ulcer Disease","Crohn Disease",
            "Ulcerative Colitis","Rheumatoid Arthritis","Osteoarthritis","Gout",
            "Lupus","Psoriasis","Dengue","Malaria","Typhoid","Cholera",
            "Breast Cancer","Lung Cancer","Colon Cancer","Leukemia","Lymphoma"
        ])
    # ── SIDEBAR ───────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("""
        <div class="sb-hd">
            <h3>🧬 Disease Intelligence</h3>
            <p style="color:var(--dim);font-size:0.73rem;margin:4px 0 0;font-family:var(--fm);">
                100% AI · Zero Static Data
            </p>
        </div>""", unsafe_allow_html=True)

        st.markdown(ollama_badge(ollama_ok, len(avail_models)), unsafe_allow_html=True)

        if ollama_ok:
            choices = avail_models or DEFAULT_MODELS
            st.session_state.din_model = st.selectbox("🤖 AI Model", choices, key="din_model_sel")
        else:
            st.markdown("""
            <div style="font-family:var(--fm);font-size:0.71rem;color:var(--dim);padding:6px 2px;">
                1. <a href="https://ollama.ai" style="color:var(--gold);">ollama.ai</a><br>
                2. <code style="color:var(--neon);">ollama serve</code><br>
                3. <code style="color:var(--neon);">ollama pull llama3.2</code>
            </div>""", unsafe_allow_html=True)
            st.session_state.din_model = st.selectbox("Model (offline)", DEFAULT_MODELS, key="din_model_off")

        st.divider()

        st.markdown('<p style="font-family:var(--fm);font-size:0.7rem;letter-spacing:1px;color:var(--dim);text-transform:uppercase;">Select 1–2 Diseases</p>', unsafe_allow_html=True)

        selected = st.multiselect(
            "Diseases",
            options=disease_list,
            default=[],
            label_visibility="collapsed",
            help="Select 1 disease for analysis or 2 diseases for comparison"
        )

        custom_disease = st.text_input(
            "Or type any disease not listed",
            placeholder="Example: Huntington Disease"
        )

        if custom_disease.strip():
            selected = selected + [custom_disease.strip()]

        st.divider()
        st.markdown(f'<p style="font-family:var(--fm);font-size:0.7rem;color:var(--dim);">AI-powered · No static data used</p>', unsafe_allow_html=True)

    # ── HERO ─────────────────────────────────────────────────────────────────
    st.markdown("""
    <div class="din-hero">
        <div class="din-title">Disease Intelligence Nexus</div>
        <div class="din-sub">100% AI-Powered Clinical Analysis · Local Llama · No Static Data · Complete Privacy</div>
        <div class="din-pills">
            <span class="din-pill">🤖 Llama AI</span>
            <span class="din-pill">🔬 Deep Analysis</span>
            <span class="din-pill">💊 Drug Guide</span>
            <span class="din-pill">🥗 Nutrition Science</span>
            <span class="din-pill">⚗️ Research Frontiers</span>
            <span class="din-pill">🧠 Myth Buster</span>
            <span class="din-pill">🎓 Quiz</span>
            <span class="din-pill">🛡️ Prevention</span>
            <span class="din-pill">🔒 100% Private</span>
        </div>
    </div>""", unsafe_allow_html=True)

    # Visible disease selector in main page (prevents sidebar-only selection issues)
    st.markdown("""
<h3 style='color:#dde4f5;font-weight:800;margin-bottom:10px;'>
🔍 Select Disease(s)
</h3>
""", unsafe_allow_html=True)

    selected = st.multiselect(
        '🔍 Choose 1 disease for analysis or 2 for comparison',
        options=disease_list,
        default=selected,
        key='main_disease_selector'
    )

    custom_main = st.text_input(
        'Or enter any disease in the world',
        placeholder='Example: Huntington Disease, Wilson Disease, Rare Genetic Disorder'
    )

    if custom_main.strip() and custom_main.strip() not in selected:
        selected.append(custom_main.strip())

    # ── NO SELECTION ──────────────────────────────────────────────────────────
    if not selected:
        alert("👈 &nbsp;<strong>Select or type a disease</strong> in the sidebar to begin. Choose 1 for deep analysis or 2 for head-to-head comparison.", "info")
        return

    if len(selected) > 2:
        alert(f"🚫 Max 2 diseases — you selected {len(selected)}. Please reduce.", "bad")
        return

    model = st.session_state.din_model

    st.markdown(
        f"<div class='bg bg-n'><strong>Mode:</strong> {'Comparison' if len(selected)==2 else 'Deep Analysis'} · Model: {model}</div>",
        unsafe_allow_html=True,
    )

    # ══════════════════════════════════════════════════════════════════════════
    #  SINGLE DISEASE
    # ══════════════════════════════════════════════════════════════════════════
    if len(selected) == 1:
        disease = selected[0]

        # Header
        st.markdown(f"""
        <div class="dh">
            <div class="dh-name">{disease}</div>
            <div class="dh-sub">AI Clinical Intelligence Profile · Powered by {model}</div>
        </div>""", unsafe_allow_html=True)

        # Stat tiles (AI call counters)
        tabs = st.tabs([
            "🔬 Overview & Pathology",
            "💊 Treatments & Drugs",
            "🥗 Lifestyle & Nutrition",
            "🛡️ Prevention",
            "💉 Drug Reference",
            "🚀 Research Frontiers",
            "🎓 Knowledge Quiz",
            "🧠 Myth Buster",
            "🩺 Personalized Plan",
            "💬 Ask AI"
        ])

        # ── TAB 0: OVERVIEW ──────────────────────────────────────────────────
        with tabs[0]:
            sec("🔬 AI Clinical Overview")
            if not ollama_ok:
                alert("Ollama not running. Start with <code>ollama serve</code>", "warn")
            else:
                k = f"ov_{disease}"
                if st.button(f"🚀 Generate Clinical Overview of {disease}", key="btn_ov", type="primary"):
                    placeholder = st.empty()
                    with st.spinner(f"🧠 {model} analyzing {disease}..."):
                        st.session_state.din_results[k] = ollama_live_stream(
                            f"Provide a COMPREHENSIVE clinical deep-dive on {disease}",
                            MEDICAL_SYSTEM,
                            model,
                            placeholder
                        )
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download", st.session_state.din_results[k],
                                       f"{disease}_Overview.txt", key="dl_ov")
                    st.download_button(
                        "📄 Download PDF",
                        text_to_pdf_bytes(disease, st.session_state.din_results[k]),
                        f"{disease}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{k}"
                    )

        # ── TAB 1: TREATMENTS ────────────────────────────────────────────────
        with tabs[1]:
            sec("💊 Evidence-Based Treatment Guide")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"tx_{disease}"
                if st.button(f"💊 Generate Treatment Guide for {disease}", key="btn_tx", type="primary"):
                    with st.spinner("🧬 Generating treatment protocols..."):
                        st.session_state.din_results[k] = ai_treatment(disease, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download", st.session_state.din_results[k],
                                       f"{disease}_Treatment.txt", key="dl_tx")
                    st.download_button(
                        "📄 Download PDF",
                        text_to_pdf_bytes(disease, st.session_state.din_results[k]),
                        f"{disease}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{k}"
                    )

        # ── TAB 2: LIFESTYLE ─────────────────────────────────────────────────
        with tabs[2]:
            sec("🥗 Lifestyle, Nutrition & Exercise")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"ls_{disease}"
                if st.button(f"🥗 Generate Lifestyle Guide for {disease}", key="btn_ls", type="primary"):
                    with st.spinner("🌿 Building nutrition & exercise protocols..."):
                        st.session_state.din_results[k] = ai_lifestyle(disease, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download", st.session_state.din_results[k],
                                       f"{disease}_Lifestyle.txt", key="dl_ls")
                    st.download_button(
                        "📄 Download PDF",
                        text_to_pdf_bytes(disease, st.session_state.din_results[k]),
                        f"{disease}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{k}"
                    )

        # ── TAB 3: PREVENTION ────────────────────────────────────────────────
        with tabs[3]:
            sec("🛡️ Prevention & Screening Guide")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"pv_{disease}"
                if st.button(f"🛡️ Generate Prevention Guide for {disease}", key="btn_pv", type="primary"):
                    with st.spinner("🌿 Building prevention strategy..."):
                        st.session_state.din_results[k] = ai_prevention(disease, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download", st.session_state.din_results[k],
                                       f"{disease}_Prevention.txt", key="dl_pv")
                    st.download_button(
                        "📄 Download PDF",
                        text_to_pdf_bytes(disease, st.session_state.din_results[k]),
                        f"{disease}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{k}"
                    )

        # ── TAB 4: DRUG REFERENCE ────────────────────────────────────────────
        with tabs[4]:
            sec("💉 Complete Drug Reference Guide")
            alert("Drug information is for educational purposes only. Always consult a licensed pharmacist or physician.", "warn")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"dr_{disease}"
                if st.button(f"💉 Generate Drug Guide for {disease}", key="btn_dr", type="primary"):
                    with st.spinner("💊 Compiling drug reference..."):
                        st.session_state.din_results[k] = ai_drug_guide(disease, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download", st.session_state.din_results[k],
                                       f"{disease}_DrugGuide.txt", key="dl_dr")
                    st.download_button(
                        "📄 Download PDF",
                        text_to_pdf_bytes(disease, st.session_state.din_results[k]),
                        f"{disease}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{k}"
                    )

        # ── TAB 5: RESEARCH ──────────────────────────────────────────────────
        with tabs[5]:
            sec("🚀 Research Frontiers & Emerging Therapies")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"rs_{disease}"
                if st.button(f"🚀 Generate Research Frontiers for {disease}", key="btn_rs", type="primary"):
                    with st.spinner("🔭 Scanning research horizon..."):
                        st.session_state.din_results[k] = ai_research_frontiers(disease, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download", st.session_state.din_results[k],
                                       f"{disease}_Research.txt", key="dl_rs")
                    st.download_button(
                        "📄 Download PDF",
                        text_to_pdf_bytes(disease, st.session_state.din_results[k]),
                        f"{disease}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{k}"
                    )

        # ── TAB 6: QUIZ ──────────────────────────────────────────────────────
        with tabs[6]:
            sec("🎓 Medical Knowledge Quiz")
            alert(f"Test your knowledge about <strong>{disease}</strong> with an AI-generated quiz.", "neon")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"qz_{disease}"
                if st.button(f"🎲 Generate Quiz on {disease}", key="btn_qz", type="primary"):
                    with st.spinner("📝 Generating questions..."):
                        st.session_state.din_results[k] = ai_quiz(disease, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])

        # ── TAB 7: MYTHS ─────────────────────────────────────────────────────
        with tabs[7]:
            sec("🧠 Myth Buster — Evidence vs. Misconception")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"my_{disease}"
                if st.button(f"💥 Bust Myths About {disease}", key="btn_my", type="primary"):
                    with st.spinner("🔬 Analyzing myths..."):
                        st.session_state.din_results[k] = ai_myth_buster(disease, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])

        # ── TAB 8: PERSONAL PLAN ─────────────────────────────────────────────
        with tabs[8]:
            sec("🩺 Personalized AI Treatment Plan")
            alert("Fill in your profile for a plan tailored to your specific situation.", "info")

            c1, c2, c3 = st.columns(3)
            with c1:
                age = st.number_input("Age", 1, 120, 35, key="pp_age_din")
            with c2:
                gender = st.selectbox("Gender", ["Male", "Female", "Non-binary", "Prefer not to say"], key="pp_gen_din")
            with c3:
                severity = st.selectbox("Severity", ["Mild", "Moderate", "Severe", "Critical"], key="pp_sev_din")
            conditions = st.text_input("Other conditions (comma-separated)", placeholder="e.g. Hypertension, Diabetes", key="pp_cond_din")

            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"pp_{disease}_{age}_{gender}_{severity}"
                if st.button("🩺 Generate My Personal Plan", key="btn_pp", type="primary"):
                    with st.spinner("🧬 Building personalized plan..."):
                        st.session_state.din_results[k] = ai_personal_plan(disease, age, gender, severity, conditions, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download", st.session_state.din_results[k],
                                       f"{disease}_PersonalPlan.txt", key="dl_pp")
                    st.download_button(
                        "📄 Download PDF",
                        text_to_pdf_bytes(disease, st.session_state.din_results[k]),
                        f"{disease}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{k}"
                    )

        # ── TAB 9: CHAT ──────────────────────────────────────────────────────
        with tabs[9]:
            sec("💬 AI Medical Consultation")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                for msg in st.session_state.din_chat:
                    if msg["r"] == "user":
                        st.markdown(f'<div class="chat-lbl">You</div><div class="chat-u">{msg["t"]}</div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div class="chat-lbl">🤖 {model}</div><div class="chat-a">{msg["t"]}</div>', unsafe_allow_html=True)

                q = st.text_input(f"Ask about {disease}...", placeholder=f"e.g. What are early signs of {disease}?", key="din_chat_q")
                c1, c2 = st.columns([1, 5])
                with c1:
                    if st.button("Send", key="din_chat_send", type="primary") and q.strip():
                        with st.spinner("🤔 Thinking..."):
                            ans = ai_chat(q, disease, st.session_state.din_chat, model)
                        st.session_state.din_chat.extend([{"r": "user", "t": q}, {"r": "ai", "t": ans}])
                        st.rerun()
                with c2:
                    if st.button("🗑️ Clear Chat", key="din_chat_clear"):
                        st.session_state.din_chat = []
                        st.rerun()

    # ══════════════════════════════════════════════════════════════════════════
    #  COMPARISON VIEW
    # ══════════════════════════════════════════════════════════════════════════
    else:
        d1, d2 = selected[0], selected[1]

        # Comparison hero
        st.markdown(f"""
        <div class="cmp-wrap">
            <div style="font-family:var(--fm);font-size:0.67rem;letter-spacing:2.5px;color:var(--dim);text-transform:uppercase;margin-bottom:14px;">
                AI-Powered Disease Comparison Engine
            </div>
            <div style="font-family:var(--fd);font-size:clamp(1.4rem,3vw,2.6rem);font-weight:900;font-style:italic;">
                <span class="split-l">{d1}</span>
                <span class="vs-tag">VS</span>
                <span class="split-r">{d2}</span>
            </div>
            <div style="margin-top:14px;font-family:var(--fm);font-size:0.76rem;color:var(--dim);">
                Both analyses powered entirely by {model} · No static data
            </div>
        </div>""", unsafe_allow_html=True)

        ctabs = st.tabs([
            "🤖 AI Deep Comparison",
            "🔬 Side-by-Side Overview",
            "💊 Treatment Comparison",
            "🥗 Lifestyle Comparison",
            "💬 Ask AI"
        ])

        # ── CMP TAB 0: AI COMPARISON ─────────────────────────────────────────
        with ctabs[0]:
            sec("🤖 AI Master Comparison")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                k = f"cmp_{d1}_{d2}"
                if st.button(f"🚀 Generate Full AI Comparison: {d1} vs {d2}", key="btn_cmp", type="primary"):
                    with st.spinner(f"🧠 {model} performing deep clinical comparison..."):
                        st.session_state.din_results[k] = ai_comparison(d1, d2, model)
                if k in st.session_state.din_results:
                    ai_section(st.session_state.din_results[k])
                    st.download_button("💾 Download Comparison",
                                       st.session_state.din_results[k],
                                       f"{d1}_vs_{d2}_Comparison.txt", key="dl_cmp")
                    st.download_button(
                        "📄 Download Comparison PDF",
                        text_to_pdf_bytes(f"{d1} vs {d2}", st.session_state.din_results[k]),
                        f"{d1}_vs_{d2}.pdf",
                        mime="application/pdf",
                        key=f"pdf_cmp_{d1}_{d2}"
                    )

        # ── CMP TAB 1: SIDE-BY-SIDE OVERVIEW ────────────────────────────────
        with ctabs[1]:
            sec("🔬 Side-by-Side Clinical Overview")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                col_a, col_b = st.columns(2)
                for col, disease, btn_key, k_prefix, clr_cls in [
                    (col_a, d1, "btn_ov1", "ov1", "split-l"),
                    (col_b, d2, "btn_ov2", "ov2", "split-r"),
                ]:
                    with col:
                        k = f"{k_prefix}_{disease}"
                        st.markdown(f'<div class="{clr_cls}" style="font-size:1.15rem;font-weight:900;margin-bottom:10px;">{disease}</div>', unsafe_allow_html=True)
                        if st.button(f"Generate Overview", key=btn_key, type="primary"):
                            with st.spinner(f"Analyzing {disease}..."):
                                st.session_state.din_results[k] = ai_overview(disease, model)
                        if k in st.session_state.din_results:
                            ai_section(st.session_state.din_results[k])

        # ── CMP TAB 2: TREATMENT COMPARISON ─────────────────────────────────
        with ctabs[2]:
            sec("💊 Treatment Approach Comparison")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                col_a, col_b = st.columns(2)
                for col, disease, btn_key, k_prefix, clr_cls in [
                    (col_a, d1, "btn_tx1", "tx1", "split-l"),
                    (col_b, d2, "btn_tx2", "tx2", "split-r"),
                ]:
                    with col:
                        k = f"{k_prefix}_{disease}"
                        st.markdown(f'<div class="{clr_cls}" style="font-size:1.15rem;font-weight:900;margin-bottom:10px;">{disease}</div>', unsafe_allow_html=True)
                        if st.button(f"Generate Treatment", key=btn_key, type="primary"):
                            with st.spinner(f"Loading treatment guide..."):
                                st.session_state.din_results[k] = ai_treatment(disease, model)
                        if k in st.session_state.din_results:
                            ai_section(st.session_state.din_results[k])

        # ── CMP TAB 3: LIFESTYLE COMPARISON ──────────────────────────────────
        with ctabs[3]:
            sec("🥗 Lifestyle & Nutrition Comparison")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                col_a, col_b = st.columns(2)
                for col, disease, btn_key, k_prefix, clr_cls in [
                    (col_a, d1, "btn_ls1", "ls1", "split-l"),
                    (col_b, d2, "btn_ls2", "ls2", "split-r"),
                ]:
                    with col:
                        k = f"{k_prefix}_{disease}"
                        st.markdown(f'<div class="{clr_cls}" style="font-size:1.15rem;font-weight:900;margin-bottom:10px;">{disease}</div>', unsafe_allow_html=True)
                        if st.button(f"Generate Lifestyle Guide", key=btn_key, type="primary"):
                            with st.spinner(f"Building guide..."):
                                st.session_state.din_results[k] = ai_lifestyle(disease, model)
                        if k in st.session_state.din_results:
                            ai_section(st.session_state.din_results[k])

        # ── CMP TAB 4: CHAT ───────────────────────────────────────────────────
        with ctabs[4]:
            sec("💬 Ask AI About This Comparison")
            if not ollama_ok:
                alert("Ollama not running.", "warn")
            else:
                for msg in st.session_state.din_cmp_chat:
                    if msg["r"] == "user":
                        st.markdown(f'<div class="chat-lbl">You</div><div class="chat-u">{msg["t"]}</div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div class="chat-lbl">🤖 {model}</div><div class="chat-a">{msg["t"]}</div>', unsafe_allow_html=True)

                cq = st.text_input("Ask about the comparison...",
                                   placeholder=f"Which is more dangerous — {d1} or {d2}?", key="din_cmp_q")
                cs1, cs2 = st.columns([1, 5])
                with cs1:
                    if st.button("Send", key="din_cmp_send", type="primary") and cq.strip():
                        ctx = f"Comparing {d1} and {d2}"
                        with st.spinner("🤔 Thinking..."):
                            ans = ai_chat(cq, ctx, st.session_state.din_cmp_chat, model)
                        st.session_state.din_cmp_chat.extend([{"r": "user", "t": cq}, {"r": "ai", "t": ans}])
                        st.rerun()
                with cs2:
                    if st.button("🗑️ Clear", key="din_cmp_clear"):
                        st.session_state.din_cmp_chat = []
                        st.rerun()