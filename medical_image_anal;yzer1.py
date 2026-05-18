"""
medical_image_analyzer.py  ——  MediAI Pro · Powered by Ollama Vision
═══════════════════════════════════════════════════════════════════════
FEATURES
  • Multi-model Ollama backend (llava, llava:13b, llava:34b, bakllava,
    moondream, llama3.2-vision, mistral, gemma3 …)  ← user can switch live
  • Upload MULTIPLE images per session
  • Full specialist-level analysis covering every medical domain
  • Interactive Q&A chat after analysis  (ask follow-up questions)
  • Precautions · Diet · Lifestyle recommendations auto-generated
  • Professional PDF report  (looks like a real doctor report)
  • Session history with thumbnails
  • Emergency / red-flag detection
  • ICD-10 code suggestions
  • Clean, dark, clinical UI  (no clutter)
═══════════════════════════════════════════════════════════════════════
INTEGRATION — in app.py:
    from medical_image_analyzer import render_medical_image_analyzer
    if st.session_state["sidebar_selected_tab"] == 10:
        render_medical_image_analyzer()

REQUIREMENTS
    pip install streamlit requests reportlab Pillow
    # Ollama must be running locally:  ollama serve
    # Pull a vision model first:  ollama pull llava
═══════════════════════════════════════════════════════════════════════
"""

from __future__ import annotations

import base64
import json
import re
import textwrap
from datetime import datetime
from io import BytesIO
from typing import List

import requests
import streamlit as st

# ── optional PDF ────────────────────────────────────────────────────────────
try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm, mm
    from reportlab.platypus import (
        HRFlowable,
        Image as RLImage,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
    REPORTLAB_OK = True
except ImportError:
    REPORTLAB_OK = False

# ── optional Pillow ──────────────────────────────────────────────────────────
try:
    from PIL import Image as PILImage
    PILLOW_OK = True
except ImportError:
    PILLOW_OK = False


# ═══════════════════════════════════════════════════════════════════════════
#  OLLAMA BACKEND
# ═══════════════════════════════════════════════════════════════════════════

OLLAMA_BASE = "http://localhost:11434"

VISION_MODELS = [
    "llava",
    "llava:13b",
    "llava:34b",
    "llava:7b-v1.6",
    "llava-llama3",
    "bakllava",
    "moondream",
    "llama3.2-vision",
    "llama3.2-vision:11b",
    "minicpm-v",
    "gemma3",
    "mistral",
    "phi3.5",
    "qwen2.5vl",
    "internvl",
]

TEXT_MODELS = [
    "llama3.2",
    "llama3.1",
    "mistral",
    "gemma3",
    "phi3.5",
    "qwen2.5",
    "deepseek-r1",
]


def _ollama_list_models() -> List[str]:
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=4)
        if r.ok:
            data = r.json()
            return [m["name"] for m in data.get("models", [])]
    except Exception:
        pass
    return []


def _ollama_running() -> bool:
    try:
        r = requests.get(f"{OLLAMA_BASE}/", timeout=3)
        return r.ok
    except Exception:
        return False


def _encode_image(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode("utf-8")


def _ollama_vision(
    model: str,
    prompt: str,
    images: List[bytes],
    system: str = "",
    stream: bool = False,
) -> str:
    """Call Ollama /api/generate with image(s)."""
    payload = {
        "model": model,
        "prompt": f"{system}\n\n{prompt}" if system else prompt,
        "images": [_encode_image(img) for img in images],
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": 4096},
    }
    try:
        r = requests.post(
            f"{OLLAMA_BASE}/api/generate",
            json=payload,
            timeout=180,
        )
        r.raise_for_status()
        return r.json().get("response", "").strip()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Cannot connect to Ollama.  Run:  ollama serve\n"
            f"Then pull a vision model:  ollama pull {model}"
        )
    except Exception as e:
        raise RuntimeError(f"Ollama error: {e}")


def _ollama_chat(model: str, messages: list, system: str = "") -> str:
    """Call Ollama /api/chat for follow-up Q&A."""
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "system": system,
        "options": {"temperature": 0.3, "num_predict": 2048},
    }
    try:
        r = requests.post(f"{OLLAMA_BASE}/api/chat", json=payload, timeout=120)
        r.raise_for_status()
        return r.json().get("message", {}).get("content", "").strip()
    except Exception as e:
        raise RuntimeError(f"Ollama chat error: {e}")


# ═══════════════════════════════════════════════════════════════════════════
#  MASTER CLINICAL SYSTEM PROMPT
# ═══════════════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """You are Dr. MediAI — a highly experienced, board-certified physician with specialist expertise across:
Radiology · Cardiology · Dermatology · Pathology · Ophthalmology · Neurology · Orthopedics · Oncology ·
Gastroenterology · Pulmonology · Nephrology · Endocrinology · Emergency Medicine · Pharmacology · Pediatrics · Geriatrics.

RESPONSE RULES:
1. Be maximally detailed, accurate, and structured.
2. Always begin with: ⚠️ EDUCATIONAL ONLY — not a clinical diagnosis.
3. Use clear markdown sections with ## headers.
4. Flag emergencies with: 🚨 URGENT / EMERGENCY FINDING
5. Provide ICD-10 codes for every diagnosis.
6. Always include: Differential Diagnosis, Precautions, Diet, Lifestyle, Next Steps.
7. For medicines/pills: include salt, mechanism, interactions, side effects, dosage.
8. For ECG: Rate, Rhythm, Axis, P/PR/QRS/QT/ST-T analysis.
9. For lab reports: flag abnormals, interpret patterns, suggest diagnoses.
10. Speak like a senior consultant writing a referral letter — precise, thorough, educational."""


# ═══════════════════════════════════════════════════════════════════════════
#  IMAGE TYPE PROMPTS
# ═══════════════════════════════════════════════════════════════════════════

IMAGE_TYPES = {
    "🩻 Chest X-Ray":           ("Radiology",      "#06b6d4"),
    "🦴 Bone / Ortho X-Ray":    ("Radiology",      "#8b5cf6"),
    "🧠 MRI (Brain / Spine)":   ("Radiology",      "#a855f7"),
    "🔍 CT Scan":               ("Radiology",      "#3b82f6"),
    "🫀 Cardiac / Echo":        ("Cardiology",     "#ef4444"),
    "❤️ ECG / EKG":            ("Cardiology",     "#dc2626"),
    "🔊 Ultrasound":            ("Radiology",      "#14b8a6"),
    "🩹 Skin / Dermatology":    ("Dermatology",    "#f59e0b"),
    "👁️ Ophthalmology":        ("Ophthalmology",  "#22c55e"),
    "🔬 Pathology / Histology": ("Pathology",      "#ec4899"),
    "💊 Medicine / Pill ID":    ("Pharmacology",   "#f97316"),
    "📋 Prescription / Lab":    ("Pharmacology",   "#0ea5e9"),
    "🦷 Dental / OPG":          ("Dentistry",      "#84cc16"),
    "🎥 Endoscopy":             ("Gastroenterology","#f43f5e"),
    "🧫 Microscopy / Smear":    ("Pathology",      "#7c3aed"),
    "🩺 Wound / Surgical":      ("Surgery",        "#64748b"),
    "🌿 Homeopathy / Ayurveda": ("Integrative",    "#10b981"),
    "🥗 Nutrition Label":        ("Nutrition",      "#22c55e"),
    "📄 Any Medical Image":      ("General",        "#38bdf8"),
}

ANALYSIS_PROMPT = """Analyze this medical image comprehensively.

IMAGE TYPE CONTEXT: {image_type}
PATIENT INFO: {patient_info}
CLINICAL QUESTION: {clinical_question}

Provide a FULL CLINICAL ANALYSIS with these sections:

## 1. IMAGE QUALITY & TECHNICAL ASSESSMENT
Comment on image quality, view, adequacy.

## 2. KEY FINDINGS
List ALL significant positive findings (and relevant negatives). Be specific — include sizes, locations, laterality.

## 3. DETAILED ANALYSIS
Systematic review appropriate for this image type. Cover every anatomical region visible.

## 4. DIFFERENTIAL DIAGNOSIS
Rank top 3-5 diagnoses by probability. Include ICD-10 codes. State key supporting features for each.

## 5. 🚨 RED FLAGS / EMERGENCY FINDINGS
Explicitly state: NONE IDENTIFIED or detail any urgent findings requiring immediate action.

## 6. RECOMMENDED INVESTIGATIONS
What tests, imaging, or specialist referrals are recommended next.

## 7. PRECAUTIONS
Specific precautions the patient should take based on these findings.

## 8. DIET & NUTRITION
Dietary recommendations relevant to the likely condition(s).

## 9. LIFESTYLE MODIFICATIONS
Exercise, sleep, stress, habits — evidence-based recommendations.

## 10. MEDICATIONS (Educational)
Common medications used for the likely diagnosis — with salt names, drug class, mechanism (educational only).

## 11. CLINICAL SUMMARY
2-3 sentence summary a consultant would write. Include primary impression and urgency level.

End with: "⚕️ Consult a licensed medical professional for clinical decisions.\""""


# ═══════════════════════════════════════════════════════════════════════════
#  PDF REPORT GENERATOR
# ═══════════════════════════════════════════════════════════════════════════

def _generate_pdf_report(
    analysis_text: str,
    image_type: str,
    patient_info: dict,
    image_bytes_list: List[bytes],
    model_used: str,
    timestamp: str,
) -> bytes:
    if not REPORTLAB_OK:
        return b""

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2.5*cm, bottomMargin=2.5*cm,
        title="MediAI Medical Analysis Report",
        author="MediAI Pro",
    )

    W, H = A4
    styles = getSampleStyleSheet()

    # ── Custom styles ──────────────────────────────────────────────────────
    def s(name, **kw):
        return ParagraphStyle(name, **kw)

    NAVY  = colors.HexColor("#0a1628")
    BLUE  = colors.HexColor("#1a56db")
    CYAN  = colors.HexColor("#0891b2")
    SLATE = colors.HexColor("#334155")
    LIGHT = colors.HexColor("#f8fafc")
    RED   = colors.HexColor("#dc2626")
    GREEN = colors.HexColor("#059669")
    GOLD  = colors.HexColor("#d97706")

    st_title   = s("MTitle",  fontName="Helvetica-Bold",  fontSize=22, textColor=NAVY,  spaceAfter=4,  alignment=TA_CENTER)
    st_sub     = s("MSub",    fontName="Helvetica",        fontSize=10, textColor=SLATE, spaceAfter=2,  alignment=TA_CENTER)
    st_h1      = s("MH1",     fontName="Helvetica-Bold",  fontSize=13, textColor=BLUE,  spaceBefore=14, spaceAfter=4, borderPadding=(0,0,2,0))
    st_h2      = s("MH2",     fontName="Helvetica-Bold",  fontSize=11, textColor=CYAN,  spaceBefore=8,  spaceAfter=3)
    st_body    = s("MBody",   fontName="Helvetica",        fontSize=9.5,textColor=SLATE, spaceAfter=4,  leading=14)
    st_bold    = s("MBold",   fontName="Helvetica-Bold",  fontSize=9.5,textColor=NAVY,  spaceAfter=2)
    st_warn    = s("MWarn",   fontName="Helvetica-Bold",  fontSize=10, textColor=RED,   spaceBefore=6, spaceAfter=4, borderColor=RED, borderWidth=1, borderPadding=6, backColor=colors.HexColor("#fff5f5"))
    st_info    = s("MInfo",   fontName="Helvetica",        fontSize=8.5,textColor=SLATE, spaceAfter=2,  alignment=TA_CENTER)
    st_caption = s("MCap",    fontName="Helvetica-Oblique",fontSize=8, textColor=SLATE, spaceAfter=8,  alignment=TA_CENTER)

    story = []

    # ── Header banner ──────────────────────────────────────────────────────
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph("MediAI PRO", st_title))
    story.append(Paragraph("Artificial Intelligence Medical Analysis Report", st_sub))
    story.append(Paragraph(f"Generated: {timestamp} &nbsp;|&nbsp; Model: {model_used}", st_sub))
    story.append(HRFlowable(width="100%", thickness=2, color=BLUE, spaceAfter=8))

    # ── Patient info table ─────────────────────────────────────────────────
    pdata = [
        ["Patient Name", patient_info.get("name", "—"),      "Age",    patient_info.get("age", "—")],
        ["Gender",       patient_info.get("gender", "—"),    "Setting",patient_info.get("setting", "—")],
        ["Image Type",   image_type,                          "Ref ID", f"MIA-{timestamp[:10].replace('-','')}-{hash(timestamp)%10000:04d}"],
    ]
    pt = Table(pdata, colWidths=[3*cm, 6*cm, 3*cm, 5.5*cm])
    pt.setStyle(TableStyle([
        ("BACKGROUND",  (0,0),(-1,-1), LIGHT),
        ("BACKGROUND",  (0,0),(0,-1),  colors.HexColor("#e8f4fd")),
        ("BACKGROUND",  (2,0),(2,-1),  colors.HexColor("#e8f4fd")),
        ("TEXTCOLOR",   (0,0),(0,-1),  BLUE),
        ("TEXTCOLOR",   (2,0),(2,-1),  BLUE),
        ("FONTNAME",    (0,0),(0,-1),  "Helvetica-Bold"),
        ("FONTNAME",    (2,0),(2,-1),  "Helvetica-Bold"),
        ("FONTSIZE",    (0,0),(-1,-1), 8.5),
        ("GRID",        (0,0),(-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS",(0,0),(-1,-1),[LIGHT, colors.HexColor("#f1f5f9")]),
        ("VALIGN",      (0,0),(-1,-1), "MIDDLE"),
        ("PADDING",     (0,0),(-1,-1), 5),
    ]))
    story.append(pt)
    story.append(Spacer(1, 6*mm))

    # ── Uploaded images (thumbnails) ───────────────────────────────────────
    if image_bytes_list and PILLOW_OK:
        story.append(Paragraph("Analyzed Images", st_h1))
        story.append(HRFlowable(width="100%", thickness=0.5, color=CYAN, spaceAfter=4))
        imgs = []
        for i, ibytes in enumerate(image_bytes_list[:6]):
            try:
                pil = PILImage.open(BytesIO(ibytes))
                pil.thumbnail((160, 160))
                thumb_buf = BytesIO()
                pil.save(thumb_buf, format="PNG")
                thumb_buf.seek(0)
                rl_img = RLImage(thumb_buf, width=4.5*cm, height=4.5*cm, kind="proportional")
                imgs.append([rl_img, Paragraph(f"Image {i+1}", st_caption)])
            except Exception:
                pass
        if imgs:
            ncols = min(len(imgs), 4)
            rows = [imgs[i:i+ncols] for i in range(0, len(imgs), ncols)]
            for row in rows:
                flat = []
                for cell in row:
                    flat.append(cell)
                while len(flat) < ncols:
                    flat.append(["", ""])
                inner = [[c[0] for c in flat], [c[1] for c in flat]]
                t = Table(inner, colWidths=[4.3*cm]*ncols)
                t.setStyle(TableStyle([
                    ("ALIGN",  (0,0),(-1,-1), "CENTER"),
                    ("VALIGN", (0,0),(-1,-1), "MIDDLE"),
                    ("BOTTOMPADDING",(0,0),(-1,-1), 3),
                ]))
                story.append(t)
        story.append(Spacer(1, 4*mm))

    # ── Clinical analysis (parse markdown → reportlab) ─────────────────────
    story.append(Paragraph("Clinical Analysis", st_h1))
    story.append(HRFlowable(width="100%", thickness=0.5, color=CYAN, spaceAfter=6))

    def _clean(txt):
        # strip markdown bold/italic for plain text in PDF
        txt = re.sub(r'\*\*(.*?)\*\*', r'\1', txt)
        txt = re.sub(r'\*(.*?)\*',   r'\1', txt)
        txt = re.sub(r'`(.*?)`',     r'\1', txt)
        # escape XML chars
        txt = txt.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        return txt.strip()

    for line in analysis_text.split("\n"):
        line_s = line.strip()
        if not line_s:
            story.append(Spacer(1, 2*mm))
            continue
        if line_s.startswith("## "):
            heading = _clean(line_s[3:])
            if "URGENT" in heading.upper() or "EMERGENCY" in heading.upper() or "RED FLAG" in heading.upper():
                story.append(Paragraph(f"🚨 {heading}", st_warn))
            else:
                story.append(Paragraph(heading, st_h1))
            story.append(HRFlowable(width="100%", thickness=0.4, color=CYAN, spaceAfter=3))
        elif line_s.startswith("# "):
            story.append(Paragraph(_clean(line_s[2:]), st_title))
        elif line_s.startswith("### "):
            story.append(Paragraph(_clean(line_s[4:]), st_h2))
        elif line_s.startswith(("- ", "• ", "* ")):
            bullet_text = _clean(line_s[2:])
            story.append(Paragraph(f"&bull;&nbsp; {bullet_text}", st_body))
        elif re.match(r"^\d+\.\s", line_s):
            content = _clean(re.sub(r"^\d+\.\s*","", line_s))
            story.append(Paragraph(f"&nbsp;&nbsp;{content}", st_body))
        elif line_s.startswith("---"):
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e2e8f0"), spaceAfter=3))
        elif line_s.startswith("⚠️") or line_s.startswith("🚨"):
            story.append(Paragraph(_clean(line_s), st_warn))
        else:
            story.append(Paragraph(_clean(line_s), st_body))

    # ── Disclaimer ─────────────────────────────────────────────────────────
    story.append(Spacer(1, 8*mm))
    story.append(HRFlowable(width="100%", thickness=1, color=GOLD, spaceAfter=4))
    disc = (
        "DISCLAIMER — This report is generated by an AI system (MediAI Pro) for EDUCATIONAL PURPOSES ONLY. "
        "It does not constitute a medical diagnosis, clinical opinion, or professional advice. "
        "The AI may make errors or omissions. Always consult a qualified and licensed medical professional "
        "before making any clinical decision. Do not use this report as a substitute for professional healthcare."
    )
    story.append(Paragraph(disc, s("Disc", fontName="Helvetica-Oblique", fontSize=7.5, textColor=SLATE, leading=11, alignment=TA_LEFT)))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph("MediAI Pro · AI Medical Analysis System · Educational Use Only", st_info))

    doc.build(story)
    buf.seek(0)
    return buf.read()


# ═══════════════════════════════════════════════════════════════════════════
#  CSS
# ═══════════════════════════════════════════════════════════════════════════

def _inject_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=DM+Sans:wght@300;400;500;700;900&display=swap');

:root {
    --bg:       #060d1a;
    --surface:  #0b1629;
    --card:     #0f1e36;
    --border:   rgba(56,189,248,0.12);
    --accent:   #38bdf8;
    --accent2:  #818cf8;
    --green:    #10b981;
    --red:      #ef4444;
    --gold:     #f59e0b;
    --purple:   #a855f7;
    --text:     #e2e8f0;
    --muted:    #475569;
    --font:     'DM Sans', sans-serif;
    --mono:     'IBM Plex Mono', monospace;
}
html, body { font-family: var(--font); }

/* ── HEADER ── */
.mia-header {
    background: linear-gradient(160deg, #0b1d3a 0%, #0f172a 60%, #0a1628 100%);
    border: 1px solid rgba(56,189,248,0.18);
    border-radius: 20px;
    padding: 36px 40px 28px;
    margin-bottom: 28px;
    position: relative;
    overflow: hidden;
}
.mia-header::before {
    content:'';position:absolute;top:-80px;right:-80px;width:320px;height:320px;
    background:radial-gradient(circle,rgba(168,85,247,.18),transparent 65%);
    border-radius:50%;pointer-events:none;
}
.mia-header::after {
    content:'';position:absolute;bottom:-60px;left:-60px;width:250px;height:250px;
    background:radial-gradient(circle,rgba(16,185,129,.14),transparent 65%);
    border-radius:50%;pointer-events:none;
}
.mia-logo {
    display:flex;align-items:center;gap:14px;margin-bottom:10px;
}
.mia-logo-icon {
    width:54px;height:54px;border-radius:14px;
    background:linear-gradient(135deg,#1e3a8a,#7c3aed);
    display:flex;align-items:center;justify-content:center;
    font-size:28px;box-shadow:0 0 30px rgba(124,58,237,.35);
}
.mia-title {
    font-size:2rem;font-weight:900;letter-spacing:-0.5px;
    background:linear-gradient(100deg,#38bdf8 0%,#818cf8 45%,#c084fc 80%,#f472b6 100%);
    -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;
    margin:0;line-height:1.1;
}
.mia-tagline { color:#64748b;font-size:.92rem;margin-top:4px;font-weight:400; }
.mia-badges { display:flex;flex-wrap:wrap;gap:7px;margin-top:16px;position:relative;z-index:1; }
.mia-badge {
    background:rgba(56,189,248,.09);border:1px solid rgba(56,189,248,.22);
    color:#7dd3fc;font-size:.73rem;font-weight:600;padding:3px 11px;
    border-radius:20px;letter-spacing:.02em;
}

/* ── SECTION LABEL ── */
.mia-label {
    display:inline-flex;align-items:center;gap:8px;
    background:linear-gradient(135deg,#1e3a5f,#2d1f6e);
    border:1px solid rgba(99,102,241,.28);color:#a5b4fc;
    font-size:.78rem;font-weight:700;padding:5px 14px;
    border-radius:20px;margin:18px 0 8px;
    letter-spacing:.06em;text-transform:uppercase;
}

/* ── CARDS ── */
.mia-card {
    background:var(--card);border:1px solid var(--border);
    border-radius:16px;padding:22px;margin-bottom:16px;
    box-shadow:0 4px 20px rgba(0,0,0,.3);
}

/* ── MODEL STATUS ── */
.model-ok  {background:rgba(16,185,129,.08);border:1px solid rgba(16,185,129,.3);
             color:#6ee7b7;border-radius:10px;padding:8px 14px;font-size:.85rem;font-weight:600;}
.model-err {background:rgba(239,68,68,.08);border:1px solid rgba(239,68,68,.3);
             color:#fca5a5;border-radius:10px;padding:8px 14px;font-size:.85rem;font-weight:600;}

/* ── RESULT BOX ── */
.mia-result {
    background:linear-gradient(135deg,#0b1629 0%,#0f1e36 100%);
    border:1px solid rgba(56,189,248,.18);border-radius:20px;
    padding:32px 36px;margin-top:20px;position:relative;overflow:hidden;
    box-shadow:0 20px 60px rgba(0,0,0,.4);
}
.mia-result::before {
    content:'';position:absolute;top:0;left:0;right:0;height:3px;
    background:linear-gradient(90deg,#38bdf8,#818cf8,#10b981,#f59e0b);
}

/* ── EMERGENCY ── */
.mia-emergency {
    background:linear-gradient(135deg,rgba(239,68,68,.14),rgba(239,68,68,.04));
    border:2px solid rgba(239,68,68,.55);border-radius:12px;
    padding:14px 20px;margin:14px 0;
    animation:pulse-red 2s ease-in-out infinite;
}
@keyframes pulse-red {
    0%,100%{border-color:rgba(239,68,68,.55);box-shadow:0 0 0 0 rgba(239,68,68,.15);}
    50%{border-color:rgba(239,68,68,.9);box-shadow:0 0 20px rgba(239,68,68,.25);}
}

/* ── CHAT BUBBLE ── */
.chat-user {
    background:rgba(56,189,248,.09);border:1px solid rgba(56,189,248,.2);
    border-radius:14px 14px 4px 14px;padding:12px 16px;margin:8px 0;
    color:#e2e8f0;font-size:.93rem;
}
.chat-ai {
    background:rgba(16,185,129,.07);border:1px solid rgba(16,185,129,.18);
    border-radius:14px 14px 14px 4px;padding:14px 18px;margin:8px 0;
    color:#d1fae5;font-size:.93rem;line-height:1.6;
}
.chat-label-user {color:#7dd3fc;font-size:.73rem;font-weight:700;margin-bottom:4px;text-transform:uppercase;letter-spacing:.05em;}
.chat-label-ai   {color:#6ee7b7;font-size:.73rem;font-weight:700;margin-bottom:4px;text-transform:uppercase;letter-spacing:.05em;}

/* ── DISCLAIMER ── */
.mia-disclaimer {
    background:rgba(245,158,11,.07);border-left:3px solid #f59e0b;
    border-radius:0 10px 10px 0;padding:12px 16px;margin-top:20px;
    color:#fde68a;font-size:.86rem;line-height:1.6;
}

/* ── HISTORY ── */
.hist-card {
    background:var(--card);border:1px solid var(--border);
    border-radius:14px;padding:14px 18px;margin-bottom:8px;transition:all .2s;
}
.hist-card:hover{border-color:rgba(56,189,248,.3);box-shadow:0 4px 20px rgba(0,0,0,.3);}
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN RENDER
# ═══════════════════════════════════════════════════════════════════════════

def render_medical_image_analyzer():
    _inject_css()

    # ── Session defaults ──────────────────────────────────────────────────
    for k, v in [
        ("mia_history",      []),
        ("mia_chat_history", []),
        ("mia_last_result",  None),
        ("mia_chat_context", ""),
    ]:
        if k not in st.session_state:
            st.session_state[k] = v

    # ── Header ─────────────────────────────────────────────────────────────
    badges = ["Radiology","Cardiology","Dermatology","Pathology","ECG","Lab Reports",
              "Pharmacology","Ophthalmology","Dentistry","Endoscopy","Emergency AI"]
    badge_html = "".join(f'<span class="mia-badge">{b}</span>' for b in badges)
    st.markdown(f"""
<div class="mia-header">
  <div class="mia-logo">
    <div class="mia-logo-icon">🔬</div>
    <div>
      <div class="mia-title">MediAI Pro</div>
      <div class="mia-tagline">Advanced AI Medical Image Analysis · Powered by Ollama Vision Models</div>
    </div>
  </div>
  <div class="mia-badges">{badge_html}
    <span class="mia-badge">🚨 Emergency Detection</span>
    <span class="mia-badge">📄 PDF Reports</span>
    <span class="mia-badge">💬 Follow-up Q&amp;A</span>
    <span class="mia-badge">🌿 Integrative Medicine</span>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Ollama Status + Model Selection ────────────────────────────────────
    st.markdown('<div class="mia-label">⚙️ Model Configuration</div>', unsafe_allow_html=True)
    col_status, col_model, col_text = st.columns([1.2, 1.8, 1.8])

    with col_status:
        ollama_ok = _ollama_running()
        if ollama_ok:
            st.markdown('<div class="model-ok">✅ Ollama Running</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="model-err">❌ Ollama Offline</div>', unsafe_allow_html=True)
            st.caption("Run: `ollama serve`")

    available = _ollama_list_models()

    with col_model:
        vision_choices = [m for m in available if any(v in m.lower() for v in
                          ["llava","vision","bakllava","moondream","minicpm","gemma","mistral","phi","qwen","internvl"])]
        if not vision_choices:
            vision_choices = VISION_MODELS[:5]
        vision_model = st.selectbox(
            "Vision Model (for image analysis)",
            vision_choices,
            key="mia_vision_model",
            help="Models with vision capability. Pull with: ollama pull <model>",
        )

    with col_text:
        text_choices = available if available else TEXT_MODELS[:5]
        chat_model = st.selectbox(
            "Chat Model (for Q&A)",
            text_choices,
            key="mia_chat_model",
            help="Used for follow-up questions after analysis.",
        )

    if not ollama_ok:
        st.error("⚠️ Ollama is not running. Start it with: `ollama serve`  then pull a model: `ollama pull llava`")

    st.markdown("---")

    # ── Patient Context ─────────────────────────────────────────────────────
    st.markdown('<div class="mia-label">① Patient Information</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1: p_name   = st.text_input("Patient Name", placeholder="Optional", key="mia_p_name")
    with c2: p_age    = st.text_input("Age", placeholder="e.g. 45 yrs", key="mia_p_age")
    with c3: p_gender = st.selectbox("Gender", ["Not specified","Male","Female","Other"], key="mia_p_gender")
    with c4: p_setting= st.selectbox("Setting", ["Outpatient","Emergency","ICU","Pediatrics","Geriatrics","Oncology"], key="mia_p_setting")

    clinical_notes = st.text_area(
        "Clinical History / Specific Question",
        placeholder="e.g. 58M, smoker, 3-day cough & fever. Is there consolidation? Any malignancy features?",
        height=80, key="mia_notes",
    )

    patient_info = {
        "name":    p_name    or "Not provided",
        "age":     p_age     or "Not provided",
        "gender":  p_gender,
        "setting": p_setting,
    }

    # ── Image Type ────────────────────────────────────────────────────────
    st.markdown('<div class="mia-label">② Image Type</div>', unsafe_allow_html=True)
    cat_list = sorted(set(v[0] for v in IMAGE_TYPES.values()))
    c_cat, c_type = st.columns([1.2, 2])
    with c_cat:
        cat_filter = st.selectbox("Specialty", ["All"] + cat_list, key="mia_cat")
    with c_type:
        filtered = [k for k,v in IMAGE_TYPES.items() if cat_filter == "All" or v[0] == cat_filter]
        image_type = st.selectbox("Image Type", filtered, key="mia_type")

    _, color = IMAGE_TYPES[image_type]
    cat, _ = IMAGE_TYPES[image_type]
    st.markdown(f'<span style="color:{color};font-weight:700;">{image_type}</span> &nbsp;·&nbsp; <span style="color:#64748b;font-size:.85rem;">{cat}</span>', unsafe_allow_html=True)

    # ── Upload Images ─────────────────────────────────────────────────────
    st.markdown('<div class="mia-label">③ Upload Medical Images (Multiple Allowed)</div>', unsafe_allow_html=True)
    uploaded_files = st.file_uploader(
        "Drop medical images here",
        type=["jpg","jpeg","png","bmp","webp","tiff","gif"],
        accept_multiple_files=True,
        key="mia_upload",
        label_visibility="collapsed",
    )

    if uploaded_files:
        cols = st.columns(min(len(uploaded_files), 4))
        for i, f in enumerate(uploaded_files):
            with cols[i % 4]:
                st.image(f, caption=f.name, use_column_width=True)

        # ── Analysis Depth ────────────────────────────────────────────────
        st.markdown('<div class="mia-label">④ Analysis Depth</div>', unsafe_allow_html=True)
        depth = st.radio(
            "Depth",
            ["⚡ Quick Triage", "📋 Standard", "🧬 Expert Deep-Dive", "📄 SOAP Note"],
            horizontal=True, key="mia_depth",
        )
        depth_instructions = {
            "⚡ Quick Triage":     "Give a rapid 5-point triage: key finding, likely diagnosis, urgency, single next step. Be concise.",
            "📋 Standard":         "Standard clinical analysis — all major sections, differential, ICD-10, recommendations.",
            "🧬 Expert Deep-Dive": "Complete expert-level specialist analysis. Every subsection, every nuance, measurements, classifications, evidence-based guidelines, clinical pearls.",
            "📄 SOAP Note":        "Format as SOAP note: Subjective, Objective (systematic findings), Assessment (differential + ICD-10), Plan (investigations, referrals, treatment, follow-up).",
        }

        st.markdown("---")

        # ── ANALYZE ───────────────────────────────────────────────────────
        btn_col, _ = st.columns([1, 3])
        with btn_col:
            analyze = st.button("🔬 Analyze Images", use_container_width=True, type="primary", key="mia_analyze")

        if analyze:
            if not ollama_ok:
                st.error("Ollama is not running. Cannot perform analysis.")
            else:
                images_bytes = []
                for f in uploaded_files:
                    f.seek(0)
                    images_bytes.append(f.read())

                # Build prompt
                cq = clinical_notes.strip() or "General comprehensive analysis."
                prompt = ANALYSIS_PROMPT.format(
                    image_type=image_type,
                    patient_info=f"Name: {patient_info['name']}, Age: {patient_info['age']}, "
                                 f"Gender: {patient_info['gender']}, Setting: {patient_info['setting']}",
                    clinical_question=cq,
                ).replace("{depth_instruction}", depth_instructions[depth])
                prompt = f"ANALYSIS DEPTH: {depth_instructions[depth]}\n\n" + prompt

                with st.spinner(f"🤖 Analyzing with {vision_model} — deep analysis may take 30-90 seconds…"):
                    try:
                        result = _ollama_vision(
                            model=vision_model,
                            prompt=prompt,
                            images=images_bytes,
                            system=SYSTEM_PROMPT,
                        )

                        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        is_urgent = any(w in result.upper() for w in [
                            "STEMI","STROKE","PULMONARY EMBOLISM","AORTIC DISSECTION",
                            "TENSION PNEUMOTHORAX","CARDIAC TAMPONADE","MENINGITIS",
                            "NECROTIZING FASCIITIS","RETINAL DETACHMENT","URGENT","EMERGENCY",
                            "LIFE-THREATENING","CRITICAL","IMMEDIATE","STAT",
                        ])

                        # Store result
                        st.session_state["mia_last_result"] = result
                        st.session_state["mia_chat_context"] = result
                        st.session_state["mia_chat_history"] = []  # reset Q&A for new analysis

                        entry = {
                            "timestamp":    ts,
                            "image_type":   image_type,
                            "filenames":    [f.name for f in uploaded_files],
                            "model":        vision_model,
                            "patient":      patient_info,
                            "depth":        depth,
                            "result":       result,
                            "is_urgent":    is_urgent,
                            "images_bytes": images_bytes,
                        }
                        st.session_state["mia_history"].append(entry)

                        # ── Display ────────────────────────────────────────
                        st.markdown(f"""
<div class="mia-result">
<div style="display:flex;align-items:center;justify-content:space-between;
     border-bottom:1px solid rgba(56,189,248,.15);padding-bottom:12px;margin-bottom:20px;">
  <div style="font-size:1.2rem;font-weight:800;color:#38bdf8;">
    🔬 Analysis — {image_type}
  </div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;">
    <span style="background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.2);
          color:#7dd3fc;font-size:.73rem;padding:3px 10px;border-radius:10px;">{ts}</span>
    <span style="background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.2);
          color:#7dd3fc;font-size:.73rem;padding:3px 10px;border-radius:10px;">{vision_model}</span>
    <span style="background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.2);
          color:{color};font-size:.73rem;padding:3px 10px;border-radius:10px;">{depth}</span>
  </div>
</div>
</div>
""", unsafe_allow_html=True)

                        if is_urgent:
                            st.markdown("""
<div class="mia-emergency">
  <div style="color:#ef4444;font-size:1rem;font-weight:800;text-transform:uppercase;letter-spacing:.05em;margin-bottom:5px;">
    🚨 POTENTIAL URGENT / EMERGENCY FINDINGS DETECTED
  </div>
  <div style="color:#fca5a5;font-size:.92rem;">
    The AI has identified findings that may require immediate clinical attention.
    Seek urgent medical evaluation.
  </div>
</div>
""", unsafe_allow_html=True)

                        st.markdown(result)

                        st.markdown("""
<div class="mia-disclaimer">
⚠️ <strong>Educational Disclaimer:</strong> This AI analysis is for <strong>educational purposes only</strong>.
It is NOT a medical diagnosis. Always consult a licensed medical professional for any health concern.
AI models can make errors and may miss critical findings.
</div>
""", unsafe_allow_html=True)

                        # ── PDF Report ─────────────────────────────────────
                        st.markdown("---")
                        st.markdown("**📄 Download Professional Report**")
                        dl1, dl2 = st.columns(2)

                        if REPORTLAB_OK:
                            with st.spinner("Generating PDF…"):
                                pdf_bytes = _generate_pdf_report(
                                    analysis_text=result,
                                    image_type=image_type,
                                    patient_info=patient_info,
                                    image_bytes_list=images_bytes,
                                    model_used=vision_model,
                                    timestamp=ts,
                                )
                            with dl1:
                                st.download_button(
                                    "📥 Download PDF Report",
                                    data=pdf_bytes,
                                    file_name=f"MediAI_Report_{ts[:10].replace('-','')}.pdf",
                                    mime="application/pdf",
                                    use_container_width=True,
                                    key="mia_dl_pdf",
                                )
                        else:
                            with dl1:
                                st.warning("Install reportlab for PDF: `pip install reportlab`")

                        with dl2:
                            txt_report = f"""MEDIAI PRO — MEDICAL ANALYSIS REPORT
{'='*60}
Date: {ts}
Model: {vision_model}
Image Type: {image_type}
Patient: {patient_info}

{'='*60}
ANALYSIS
{'='*60}

{result}

{'='*60}
DISCLAIMER: Educational purposes only. Not a medical diagnosis.
MediAI Pro · AI Medical Analysis System
"""
                            st.download_button(
                                "📄 Download TXT Report",
                                data=txt_report.encode("utf-8"),
                                file_name=f"MediAI_Report_{ts[:10].replace('-','')}.txt",
                                mime="text/plain",
                                use_container_width=True,
                                key="mia_dl_txt",
                            )

                    except Exception as e:
                        st.error(f"❌ Analysis failed: {e}")
                        with st.expander("Troubleshooting"):
                            st.markdown("""
**Steps to fix:**
1. Make sure Ollama is running: `ollama serve`
2. Pull a vision model: `ollama pull llava`
3. Try a smaller model if timeout: `llava:7b` or `moondream`
4. Check: `ollama list` to see installed models
5. Restart Ollama if needed
""")

    # ═════════════════════════════════════════════════════════════════════
    #  FOLLOW-UP Q&A  (always visible if there's a result)
    # ═════════════════════════════════════════════════════════════════════

    if st.session_state.get("mia_last_result"):
        st.markdown("---")
        st.markdown('<div class="mia-label">💬 Ask Follow-Up Questions</div>', unsafe_allow_html=True)
        st.caption("Ask anything about the analysis — diet, medications, precautions, second opinion, etc.")

        # Display chat history
        for msg in st.session_state["mia_chat_history"]:
            if msg["role"] == "user":
                st.markdown(f'<div class="chat-label-user">You</div><div class="chat-user">{msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="chat-label-ai">🤖 Dr. MediAI</div><div class="chat-ai">{msg["content"]}</div>', unsafe_allow_html=True)

        # Quick question buttons
        quick_qs = [
            "What precautions should I take?",
            "Give me a detailed diet plan for this condition.",
            "What are the treatment options?",
            "Is this serious? Should I go to ER?",
            "What lifestyle changes do I need?",
            "Explain this in simple terms.",
            "What specialist should I see?",
            "What are the ICD-10 codes for findings?",
        ]
        st.markdown("**Quick Questions:**")
        qq_cols = st.columns(4)
        for i, q in enumerate(quick_qs):
            with qq_cols[i % 4]:
                if st.button(q, key=f"mia_qq_{i}", use_container_width=True):
                    st.session_state["mia_pending_q"] = q
                    st.rerun()

        # Process pending quick question
        if "mia_pending_q" in st.session_state and st.session_state["mia_pending_q"]:
            pending = st.session_state.pop("mia_pending_q")
            _process_chat_question(pending, chat_model)
            st.rerun()

        # Manual input
        with st.form("mia_chat_form", clear_on_submit=True):
            user_q = st.text_input("Your question", placeholder="e.g. Is there anything dangerous in this report?", label_visibility="collapsed", key="mia_chat_input")
            send   = st.form_submit_button("Send ➤", use_container_width=False)

        if send and user_q.strip():
            _process_chat_question(user_q.strip(), chat_model)
            st.rerun()

        if st.button("🗑️ Clear Chat", key="mia_clear_chat"):
            st.session_state["mia_chat_history"] = []
            st.rerun()

    # ═════════════════════════════════════════════════════════════════════
    #  HISTORY
    # ═════════════════════════════════════════════════════════════════════

    history = st.session_state.get("mia_history", [])
    if len(history) > 1:
        st.markdown("---")
        st.markdown(f'<div style="color:#38bdf8;font-size:1.1rem;font-weight:800;margin-bottom:12px;">📂 Session History ({len(history)} analyses)</div>', unsafe_allow_html=True)

        for i, entry in enumerate(reversed(history[-10:])):
            urgent_tag = '<span style="background:#ef4444;color:#fff;font-size:.68rem;padding:2px 8px;border-radius:8px;margin-left:8px;font-weight:700;">⚠️ URGENT</span>' if entry.get("is_urgent") else ""
            with st.expander(f"{entry['image_type']} · {', '.join(entry['filenames'][:2])} · {entry['timestamp']}", expanded=False):
                hc1, hc2 = st.columns([1, 2])
                with hc1:
                    if entry.get("images_bytes"):
                        try:
                            st.image(BytesIO(entry["images_bytes"][0]), use_column_width=True)
                        except Exception:
                            pass
                with hc2:
                    st.markdown(f"**Type:** {entry['image_type']} {urgent_tag}", unsafe_allow_html=True)
                    st.markdown(f"**Model:** `{entry['model']}`  |  **Depth:** {entry['depth']}")
                    st.markdown(f"**Patient:** {entry['patient']['name']}, {entry['patient']['age']}, {entry['patient']['gender']}")
                st.markdown(entry["result"])

                if REPORTLAB_OK and entry.get("images_bytes"):
                    with st.spinner("Preparing PDF…"):
                        rpdf = _generate_pdf_report(
                            entry["result"], entry["image_type"], entry["patient"],
                            entry["images_bytes"], entry["model"], entry["timestamp"],
                        )
                    st.download_button(
                        "📥 Download PDF",
                        data=rpdf,
                        file_name=f"MediAI_{entry['timestamp'][:10].replace('-','')}.pdf",
                        mime="application/pdf",
                        key=f"mia_hist_pdf_{i}",
                    )

        if st.button("🗑️ Clear All History", key="mia_clear_hist"):
            st.session_state["mia_history"] = []
            st.session_state["mia_last_result"] = None
            st.session_state["mia_chat_history"] = []
            st.rerun()

    # ── Footer ─────────────────────────────────────────────────────────────
    st.markdown("""
<div style="text-align:center;margin-top:40px;padding:16px;
            color:#1e293b;font-size:.78rem;
            border-top:1px solid rgba(56,189,248,.08);">
  🔬 MediAI Pro · Local AI Medical Analysis · Powered by Ollama Vision Models ·
  Educational Use Only — Not a Diagnostic Tool
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
#  CHAT HELPER
# ═══════════════════════════════════════════════════════════════════════════

def _process_chat_question(question: str, model: str):
    context = st.session_state.get("mia_chat_context", "")
    history = st.session_state.get("mia_chat_history", [])

    system = (
        SYSTEM_PROMPT
        + "\n\nYou are answering follow-up questions about a medical image analysis. "
        "The analysis context is below. Answer thoroughly, include precautions, diet, "
        "lifestyle advice where relevant. Be educational and helpful.\n\n"
        f"ANALYSIS CONTEXT:\n{context[:6000]}"
    )

    messages = []
    for msg in history[-8:]:   # keep last 8 turns for context
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": question})

    try:
        reply = _ollama_chat(model=model, messages=messages, system=system)
    except Exception as e:
        reply = f"❌ Error: {e}\n\nMake sure Ollama is running and the model `{model}` is pulled."

    history.append({"role": "user",      "content": question})
    history.append({"role": "assistant", "content": reply})
    st.session_state["mia_chat_history"] = history