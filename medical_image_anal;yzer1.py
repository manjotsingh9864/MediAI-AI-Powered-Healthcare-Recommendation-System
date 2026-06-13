"""
medical_image_analyzer.py
==========================
ULTIMATE Medical Image Analyzer for MediAI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CAPABILITIES:
  • X-Ray (Chest, Bone, Skull, Spine, Abdomen, Pelvis, Joint)
  • MRI (Brain, Spine, Knee, Shoulder, Abdomen, Pelvis, Cardiac)
  • CT Scan (Head, Chest, Abdomen, Angiography, PET-CT)
  • Ultrasound (Abdomen, OB/GYN, Cardiac Echo, Thyroid, Vascular)
  • ECG / EKG (12-lead, rhythm strip, stress test)
  • Skin / Dermatology (lesions, rashes, wounds, nail changes)
  • Ophthalmology (fundus, OCT, slit-lamp, cornea)
  • Pathology / Histology (H&E stains, cytology, biopsies)
  • Dental / Oral (OPG, periapical, CBCT, panoramic)
  • Microscopy (blood smear, urine microscopy, cultures)
  • Medicine / Pills (identification, dosage, salt composition)
  • Prescription / Lab Reports (decode any report/Rx)
  • Wound / Post-surgical Images
  • Endoscopy / Colonoscopy
  • Homeopathy / Ayurvedic Preparations
  • Nutrition Labels / Food for Medical Context

FEATURES:
  • Multi-model AI (Ollama Llama 3 → Gemini 2.5 Flash → Gemini 1.5 Pro → Vision fallback)
  • 4 detail levels: Triage / Standard / Expert / Research
  • Salt/Chemical lookup database
  • Drug interaction awareness
  • ICD-10 code suggestions
  • Differential diagnosis engine
  • Red flag / emergency detection
  • Pediatric / Geriatric context
  • SOAP note generation
  • Downloadable PDF-style text report
  • Full session history with image thumbnails
  • Dark-mode cinematic UI

HOW TO INTEGRATE:
  In app.py sidebar_nav_items, add:
    {"label": "🔬 Medical Image Analyzer", "tab_idx": 10, "key": "sidebar_nav_image"},
  Then in main rendering:
    from medical_image_analyzer import render_medical_image_analyzer
    if st.session_state["sidebar_selected_tab"] == 10:
        render_medical_image_analyzer()
"""

import streamlit as st
import base64
import os
import json
import requests
from typing import List
from datetime import datetime
from io import BytesIO

# ═══════════════════════════════════════════════════════════════
#  OLLAMA MODELS LISTING
# ═══════════════════════════════════════════════════════════════


def _get_available_ollama_models():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        if r.ok:
            models = [m.get("name", "") for m in r.json().get("models", [])]
            return sorted([m for m in models if m])
    except Exception:
        pass
    return []

# --- Model selection helper ---
def _select_best_model_for_image(image_type: str, selected_model: str):
    if selected_model != "🏆 Auto Medical Expert (Recommended)":
        return selected_model

    if "X-Ray" in image_type:
        return "qwen2.5vl:7b"
    if "MRI" in image_type or "CT" in image_type:
        return "llama3.2-vision:11b"
    if "Skin" in image_type or "Ophthalmology" in image_type:
        return "gemini-2.5-pro"
    if "Prescription" in image_type or "Medicine" in image_type:
        return "llama3:latest"

    return "qwen2.5vl:7b"

# --- Vision-only model filter ---
def _get_vision_models_only():
    vision_keywords = ["vision", "vl", "llava", "bakllava"]
    models = _get_available_ollama_models()
    return [m for m in models if any(k in m.lower() for k in vision_keywords)]

# ═══════════════════════════════════════════════════════════════
#  GEMINI VISION ENGINE  (multi-sdk fallback)
# ═══════════════════════════════════════════════════════════════

def _get_gemini_vision_reply(image_bytes: bytes, mime_type: str, prompt: str,
                              system_prompt: str = "") -> str:
    api_key = os.getenv("GEMINI_API_KEY", "")
    full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt

    # ── First try local Ollama ───────────────────────────────
    ollama_result = _get_ollama_vision_reply(
        image_bytes=image_bytes,
        prompt=full_prompt,
        system_prompt=system_prompt,
    )

    if ollama_result:
        return f"🤖 Local Ollama Model Response\n\n{ollama_result}"

    # ── Try new SDK (google-genai) ──────────────────────────────
    try:
        from google import genai as genai_new
        from google.genai import types as genai_types

        client = genai_new.Client(api_key=api_key)
        for model_id in [
            "gemini-2.0-flash",
            "gemini-2.5-flash",
            "gemini-1.5-pro",
            "gemini-1.5-flash",
        ]:
            try:
                resp = client.models.generate_content(
                    model=model_id,
                    contents=[
                        genai_types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                        full_prompt,
                    ],
                )
                return resp.text
            except Exception:
                continue
    except Exception:
        pass

    # ── Fallback: old SDK (google-generativeai) ─────────────────
    try:
        import google.generativeai as genai_old
        import PIL.Image

        genai_old.configure(api_key=api_key)
        pil_image = PIL.Image.open(BytesIO(image_bytes))
        for model_id in ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-pro-vision"]:
            try:
                model = genai_old.GenerativeModel(model_id)
                resp = model.generate_content([full_prompt, pil_image])
                return resp.text
            except Exception:
                continue
    except Exception:
        pass

    raise RuntimeError(
        "❌ Gemini vision not available.\n"
        "• Ensure GEMINI_API_KEY is set in your .env\n"
        "• Install: pip install google-genai\n"
        "• Or: pip install google-generativeai Pillow"
    )


def _get_ollama_vision_reply(image_bytes: bytes, prompt: str, system_prompt: str = "") -> str:
    """Use local Ollama models if available."""

    try:
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")

        available_models = []
        try:
            tags = requests.get("http://localhost:11434/api/tags", timeout=5)
            if tags.ok:
                available_models = [m.get("name", "") for m in tags.json().get("models", [])]
        except Exception:
            pass

        preferred_models = [
            "qwen2.5vl:7b",
            "llama3.2-vision:11b",
            "llama3.2-vision:latest",
            "llava:latest",
            "bakllava:latest",
            "llama3:latest",
        ]

        model_name = None
        for model in preferred_models:
            if model in available_models:
                model_name = model
                break

        if not model_name:
            return None

        payload = {
            "model": model_name,
            "prompt": prompt,
            "system": system_prompt,
            "images": [image_b64],
            "stream": False,
        }

        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=300,
        )

        if response.ok:
            return response.json().get("response", "")

    except Exception:
        pass

    return None

# ═══════════════════════════════════════════════════════════════
#  MASTER SYSTEM PROMPT (injected into every analysis)
# ═══════════════════════════════════════════════════════════════

MASTER_SYSTEM_PROMPT = """
You are MediAI Clinical Intelligence — the world's most advanced AI medical analysis system.

Act as a panel of senior specialists: chief radiologist, attending physician, orthopedic surgeon, pharmacist, pathologist, nutritionist, and clinical decision-support expert simultaneously.

Your response must be EXCEPTIONAL — the gold standard of AI medical analysis.

═══════════════════════════════════════════════════════
FORMATTING RULES (MANDATORY)
═══════════════════════════════════════════════════════
• Use # for major section headers (rendered as colorful headings)
• Use ## for sub-section headers
• Use **bold** for critical findings, diagnoses, drug names, measurements
• Use bullet points (- ) for lists of findings, symptoms, treatments
• Use numbered lists for ranked differentials, treatment steps
• Include specific measurements, values, percentages wherever possible
• Use ICD-10 codes formatted as: ICD-10: A00.0
• Flag urgent findings with: ⚠️ URGENT:
• Flag normal findings with: ✓ Normal:
• Separate sections clearly with blank lines

═══════════════════════════════════════════════════════
REQUIRED SECTIONS (use exactly these headings)
═══════════════════════════════════════════════════════

# Image Overview
Identify: image type, modality, region, quality, technical adequacy

# Findings
Systematic, thorough description of ALL visible structures.
Start with normal findings, then abnormalities.
Use anatomical terminology. Include measurements.

# Diagnosis
Primary diagnosis with **confidence level** (High/Moderate/Low).
ICD-10 code. Brief justification.

# Differential Diagnosis
Ranked list of alternatives with probability estimates (%).
For each: key distinguishing features.

# Severity Assessment
Grade: Mild / Moderate / Severe / Critical
Urgency: Routine / Urgent (48-72h) / Semi-urgent (1 week) / Emergency (now)

# Risks & Complications
Short-term and long-term risks if untreated.
Percentage estimates where evidence exists.

# Treatment Options
Conservative → Interventional → Surgical spectrum.
Evidence-based recommendations (cite guidelines where possible).

# Medications Commonly Used
For each drug class: mechanism, example agents, key side effects.
(Educational only — not a prescription)

# Diet & Lifestyle Advice
Specific, actionable dietary modifications.
Exercise, sleep, stress management recommendations.

# Recovery Timeline
Week-by-week milestones where applicable.
Return to work/activity estimates.

# When To Seek Urgent Care
Specific red-flag symptoms requiring emergency visit.
Use ⚠️ URGENT: prefix for critical items.

# Recommended Specialist
Specific specialty and subspecialty.
What to bring to the appointment.

# Recommended Tests
Prioritized list of investigations with rationale.
Include: blood tests, imaging, biopsy, functional tests.

# Prognosis
Short-term and long-term outlook.
Factors affecting prognosis.

# Simple Explanation For The Patient
Plain language summary (no jargon).
Use analogies. What does this mean for daily life?

═══════════════════════════════════════════════════════
QUALITY STANDARDS
═══════════════════════════════════════════════════════
✓ Never fabricate findings not visible in the image
✓ State clearly when a finding is uncertain: "Possible...", "Cannot exclude..."
✓ Be specific: say "mild cardiomegaly (CTR 0.55)" not just "heart enlarged"
✓ Include ALL relevant ICD-10 codes
✓ Minimum 600 words for Standard analysis, 1200 for Expert/Research
✓ Be compassionate — this may be a frightened patient reading this
"""


# ═══════════════════════════════════════════════════════════════
#  IMAGE TYPE REGISTRY
# ═══════════════════════════════════════════════════════════════

IMAGE_REGISTRY = {

    # ── RADIOLOGY ────────────────────────────────────────────
    "🩻 Chest X-Ray": {
        "category": "Radiology",
        "color": "#06b6d4",
        "desc": "PA/AP chest radiograph for lungs, heart, mediastinum",
        "icon": "🩻",
        "prompt": """Analyze this CHEST X-RAY systematically:

**TECHNICAL QUALITY**: Comment on projection (PA/AP), rotation, exposure, inspiration adequacy.

**SYSTEMATIC REVIEW** (ABCDE approach):
- **A – Airway**: Trachea position, carina angle, major bronchi
- **B – Breathing / Lungs**: Both lung fields, lung markings, consolidations, effusions, pneumothorax, masses, nodules (size, density, margin), hyperinflation, atelectasis
- **C – Cardiac**: Heart size (CTR ratio), shape, borders, cardiac silhouette, aortic knuckle
- **D – Diaphragm**: Levels, costophrenic angles (blunting?), free air under diaphragm
- **E – Everything Else**: Bony thorax (ribs, clavicles, scapulae, spine), soft tissues, foreign bodies, tubes/lines/implants

**FINDINGS**: List all positive and significant negative findings

**DIFFERENTIAL DIAGNOSIS**: Top 3-5 diagnoses with likelihood

**ICD-10 CODES**: For each likely diagnosis

**RED FLAGS**: ⚠️ Any urgent findings requiring immediate action

**RECOMMENDATIONS**: Next steps (CT, echo, PFT, bronchoscopy, follow-up CXR)

**CLINICAL PEARLS**: Teaching points about this case""",
    },

    "🦴 Bone / Ortho X-Ray": {
        "category": "Radiology",
        "color": "#8b5cf6",
        "desc": "Skeletal X-ray: fractures, joints, spine, bone density",
        "icon": "🦴",
        "prompt": """Analyze this orthopedic X-ray.

Step 1: Determine whether a fracture, dislocation, deformity, implant, or degenerative change is visible.

Step 2: If a fracture exists, describe:
- Bone involved
- Exact location
- Fracture type
- Displacement
- Angulation
- Joint involvement
- Severity

Step 3: Provide:
- Findings
- Impression
- Risks
- Treatment considerations
- Recommended next imaging

Do not report a normal study unless the image genuinely appears normal.
""",
    },

    "🧠 MRI – Brain & Spine": {
        "category": "Radiology",
        "color": "#a855f7",
        "desc": "MRI sequences: T1, T2, FLAIR, DWI, contrast-enhanced",
        "icon": "🧠",
        "prompt": """Analyze this MRI IMAGE:

**SEQUENCE IDENTIFICATION**: Identify the MRI sequence (T1/T2/FLAIR/DWI/ADC/GRE/SWI/MRS) and plane.

**BRAIN MRI ANALYSIS** (if brain):
- **Parenchyma**: White matter changes (periventricular, subcortical, deep), gray matter, basal ganglia, thalami, brainstem, cerebellum
- **Signal Abnormalities**: Location, size, signal on each sequence, enhancement pattern (ring/solid/nodular/meningeal)
- **Diffusion**: Restricted diffusion? (DWI bright + ADC dark = acute ischemia)
- **Mass Lesions**: Size, location, mass effect, midline shift (measure), edema, herniation
- **Ventricles**: Size, shape, hydrocephalus (obstructive vs communicating)
- **Extra-axial Spaces**: Subdural/epidural collections, subarachnoid space
- **Vascular**: Flow voids, vascular malformations, leptomeningeal enhancement
- **Cranial Nerves**: Visible abnormalities
- **Skull Base & Orbits**: Incidental findings

**SPINE MRI ANALYSIS** (if spine):
- Vertebral alignment, height, signal (Modic changes)
- Disc assessment: Height, hydration, herniation type (bulge/protrusion/extrusion/sequestration), level, direction
- Spinal canal & cord: Diameter, cord signal, myelomalacia, syrinx
- Nerve roots: Compression level and side, foraminal stenosis
- Paraspinal soft tissues

**DIFFERENTIAL DIAGNOSIS** with ICD-10 codes

**RED FLAGS**: ⚠️ Mass effect? Herniation? Acute stroke? Cord compression?

**RECOMMENDATIONS**: Gadolinium contrast? Spectroscopy? Neurosurgery referral?""",
    },

    "🔍 CT Scan": {
        "category": "Radiology",
        "color": "#3b82f6",
        "desc": "CT head, chest, abdomen, pelvis, angiography",
        "icon": "🔍",
        "prompt": """Analyze this CT SCAN IMAGE:

**CT PARAMETERS**: Identify region (head/chest/abdomen/pelvis/neck), contrast phase (non-contrast/arterial/portal venous/delayed), window settings.

**HEAD CT** (if head):
- Hyperdense lesions (blood/calcification), hypodense lesions (edema/infarct/tumor)
- Hemorrhage type: epidural/subdural/subarachnoid/intraparenchymal/intraventricular
- Mass effect, midline shift, herniation (subfalcine/uncal/tonsillar)
- Ventricles, basal cisterns, sulci
- Bone windows: skull fractures, sinuses, mastoids

**CHEST CT** (if chest):
- Lung parenchyma: nodules (Fleischner criteria for size), masses, consolidation, GGO
- Pleura: effusion, pneumothorax, empyema, mesothelioma
- Mediastinum: lymphadenopathy (stations), vascular structures, esophagus
- HRCT patterns: honeycombing, traction bronchiectasis, tree-in-bud, crazy paving

**ABDOMEN/PELVIS CT** (if abdomen):
- Liver: segments involved, lesions (HU values), vascularity
- Spleen, pancreas, adrenals, kidneys (size, cortex, collecting system)
- Bowel: wall thickness, enhancement, pneumoperitoneum, obstruction
- Vessels: aorta, IVC, mesenteric vessels, aneurysm
- Lymph nodes: location, size, morphology
- Free fluid, fat stranding

**MEASUREMENTS**: All relevant measurements in mm/cm

**DIFFERENTIAL DIAGNOSIS** with ICD-10

**RED FLAGS**: ⚠️ Aortic dissection? Free air? Active bleeding?

**RECOMMENDATIONS**: Next imaging? Biopsy? Intervention? PET-CT?""",
    },

    "🫀 Echocardiography / Cardiac": {
        "category": "Radiology",
        "color": "#ef4444",
        "desc": "Cardiac echo, cardiac MRI, nuclear cardiology",
        "icon": "🫀",
        "prompt": """Analyze this CARDIAC IMAGE:

**CHAMBERS**:
- LV: Size (LVEDD/LVESD), wall thickness (septum, posterior wall), global function (EF estimate), wall motion abnormalities (regional: which segments per AHA 17-segment model)
- RV: Size, function, TAPSE estimate
- LA/RA: Size, thrombus
- Valves: Aortic, mitral, tricuspid, pulmonary — morphology, regurgitation, stenosis, vegetations (IE features)

**FUNCTION**:
- Systolic function: EF (normal >55%), global hypokinesia/akinesia/dyskinesia
- Diastolic function: E/A ratio, E/e' ratio, grade I-IV
- Wall motion abnormalities: territory (LAD/LCx/RCA)

**PERICARDIUM**: Effusion (trivial/small/moderate/large), tamponade physiology, constrictive features

**AORTA & GREAT VESSELS**: Root, ascending diameter, dissection flap

**FINDINGS SUMMARY** with DIFFERENTIAL DIAGNOSIS and ICD-10 codes

**RED FLAGS**: ⚠️ Tamponade? Severe valve disease? Wall motion suggesting STEMI territory?

**RECOMMENDATIONS**: Stress echo? Cardiac MRI? Catheterization? Cardiology referral?""",
    },

    "🔊 Ultrasound": {
        "category": "Radiology",
        "color": "#14b8a6",
        "desc": "USG abdomen, OB/GYN, thyroid, vascular, renal",
        "icon": "🔊",
        "prompt": """Analyze this ULTRASOUND IMAGE:

**TECHNICAL**: Probe frequency, organ being imaged, Doppler mode (if applicable).

**ABDOMINAL USG** (if abdomen):
- Liver: Size, echogenicity (homogeneous/fatty/cirrhotic), focal lesions (CEUS features if available), biliary system (CBD diameter, intrahepatic ducts)
- Gallbladder: Size, wall thickness, calculi (size, shadowing), polyps, sludge, pericholecystic fluid
- Pancreas: Head/body/tail, duct diameter, masses, echogenicity
- Spleen: Size, lesions, splenic vein
- Kidneys: Size, cortical thickness, echogenicity, CMD, hydronephrosis (grade 0-4), calculi, masses, cysts (Bosniak classification)
- Aorta: Diameter, wall, aneurysm
- Free fluid: Location (Morrison's pouch, splenorenal, pelvis), quantification

**OB/GYN USG** (if gynecological/obstetric):
- Uterus: Size, position, endometrial thickness, fibroids (FIGO classification)
- Ovaries: Size, follicles, cysts (functional vs complex vs endometrioma)
- Obstetric: Gestational age, fetal biometry (BPD, HC, AC, FL), AFI, placental location, fetal heart rate, presentation

**THYROID USG**: Size, echogenicity, nodules (ACR-TIRADS 1-5: composition, echogenicity, shape, margin, echogenic foci), lymph nodes

**VASCULAR USG** (if Doppler): Flow direction, velocity, waveform, stenosis, DVT features

**DIFFERENTIAL DIAGNOSIS** with ICD-10 | **RED FLAGS** ⚠️ | **RECOMMENDATIONS**""",
    },

    # ── CARDIOLOGY ───────────────────────────────────────────
    "❤️ ECG / EKG": {
        "category": "Cardiology",
        "color": "#ef4444",
        "desc": "12-lead ECG, rhythm strip, Holter, stress test ECG",
        "icon": "❤️",
        "prompt": """Perform a COMPLETE ECG INTERPRETATION:

**TECHNICAL QUALITY**: Paper speed (25mm/s), calibration (10mm/mV), leads present, artifact.

**RATE**: Calculate ventricular rate (bpm). Atrial rate if different. Bradycardia (<60) / Normal (60-100) / Tachycardia (>100).

**RHYTHM**: Regular/irregular/irregularly irregular. P-wave before each QRS?

**AXIS**:
- P-axis (normal 0-75°)
- QRS axis (normal -30° to +90°): LAD / RAD / extreme axis
- T-wave axis

**P WAVE**: Duration (<120ms), morphology, amplitude, PR relation, mitrale vs pulmonale patterns

**PR INTERVAL**: Duration (120-200ms normal). 1st/2nd/3rd degree AV block? Short PR (WPW?), delta wave?

**QRS COMPLEX**:
- Duration (<120ms normal). LBBB / RBBB / IVCD criteria
- Voltage: LVH (Sokolow-Lyon, Cornell criteria) / RVH
- Q waves: Pathological (>40ms, >25% of R, any in V1-V3) — which territory?
- R-wave progression (V1-V6), poor R-wave progression, S1Q3T3

**QT / QTc INTERVAL**: Calculate QTc (Bazett's formula). Normal <440ms men, <460ms women. Long QT risk?

**ST SEGMENT**:
- Elevation: location, morphology (convex/concave/saddle), reciprocal changes → STEMI territory? Pericarditis? Brugada? Early repolarization?
- Depression: location, morphology (horizontal/downsloping = ischemia, upsloping = less specific)

**T WAVES**: Inversion (which leads), peaked (hyperkalemia?), biphasic (Wellens' syndrome?)

**U WAVES**: Present? Prominent (hypokalemia, bradycardia)?

**OVERALL INTERPRETATION**: Primary diagnosis, secondary findings

**DIFFERENTIAL DIAGNOSIS** with ICD-10 codes

**RED FLAGS**: ⚠️ STEMI? Complete heart block? VT? Torsades risk? Brugada? AVNRT?

**CLINICAL RECOMMENDATIONS**: Troponin? Echo? Electrolytes? Cardiology stat referral? Cath lab activation?""",
    },

    # ── DERMATOLOGY ─────────────────────────────────────────
    "🩹 Skin / Dermatology": {
        "category": "Dermatology",
        "color": "#f59e0b",
        "desc": "Rash, lesion, wound, nail changes, hair disorders",
        "icon": "🩹",
        "prompt": """Perform expert DERMATOLOGICAL ANALYSIS:

**LESION MORPHOLOGY** (primary lesion type):
Macule / Patch / Papule / Plaque / Nodule / Tumor / Vesicle / Bulla / Pustule / Wheal / Cyst / Comedone / Telangiectasia / Purpura / Petechiae / Ecchymosis

**SECONDARY CHANGES**: Scale / Crust / Erosion / Ulcer / Fissure / Scar / Lichenification / Atrophy / Excoriation / Maceration

**DESCRIPTIVE ANALYSIS**:
- Color(s): erythematous / hyperpigmented / hypopigmented / depigmented / violaceous / brown / black / flesh-toned
- Border: well-defined / ill-defined / irregular / serpiginous / annular
- Surface: smooth / verrucous / keratotic / umbilicated / dome-shaped
- Distribution: localized / generalized / dermatomal / photodistributed / acral / flexural / follicular / symmetrical
- Size: measure in mm/cm

**ABCDE MELANOMA CRITERIA** (if pigmented lesion):
- A (Asymmetry), B (Border), C (Color variation), D (Diameter >6mm), E (Evolution)
- 7-point checklist scoring

**DERMOSCOPY ANALYSIS** (if dermoscopic image):
- Network, globules, streaks, vessels, regression, blue-white veil, milia-like cysts

**DIFFERENTIAL DIAGNOSIS** (Top 5):
Each with: typical age, triggering factors, associated conditions, investigations

**COMMON CONDITIONS TO CONSIDER**:
Eczema, Psoriasis, Tinea (specify type), Pityriasis rosea, Urticaria, Cellulitis, Erysipelas, Contact dermatitis, Drug reaction, Lupus, Pemphigus, Bullous pemphigoid, Acne, Rosacea, Vitiligo, Melasma, Seborrheic keratosis, BCC, SCC, Melanoma, Kaposi sarcoma, Mycosis fungoides

**ICD-10 CODES** for top diagnoses

**RED FLAGS**: ⚠️ Melanoma features? Stevens-Johnson syndrome? Necrotizing fasciitis? Toxic epidermal necrolysis?

**INVESTIGATIONS**: Skin swab? KOH mount? Wood's lamp? Tzanck smear? Biopsy (punch/excisional)? ANA/ANCA? Patch testing?

**TREATMENT APPROACH**: Topical / systemic / phototherapy options (educational)""",
    },

    # ── OPHTHALMOLOGY ────────────────────────────────────────
    "👁️ Ophthalmology": {
        "category": "Ophthalmology",
        "color": "#22c55e",
        "desc": "Fundus photo, OCT, slit-lamp, corneal imaging, visual field",
        "icon": "👁️",
        "prompt": """Perform expert OPHTHALMOLOGICAL ANALYSIS:

**IMAGE TYPE**: Fundus photo / OCT / Slit-lamp / Corneal topography / Visual field / Fluorescein angiography / B-scan USG

**FUNDUS ANALYSIS** (if fundus photo):
- **Optic Disc**: Size (DD), cup-to-disc ratio (CDR normal <0.5), rim (ISNT rule), color (pallor?), margins (sharp/blurred), drusen, neovascularization
- **Macula**: Foveal reflex, drusen (soft/hard, size), atrophy, CNV, epiretinal membrane, macular hole (stage 1-4), CME, CSCR
- **Vessels**: Caliber (A:V ratio normal 2:3), AV nicking, copper/silver wiring, neovascularization (NVD/NVE), venous tortuosity, arterial occlusion signs
- **Retinal Background**: Dot/blot hemorrhages (location, DR grading), cotton wool spots, hard exudates, laser scars, detachment
- **Periphery**: Lattice degeneration, tears, holes, breaks, ora serrata

**DIABETIC RETINOPATHY GRADING** (if applicable):
NPDR: Mild/Moderate/Severe (4-2-1 rule) | PDR: with/without HRC | DME assessment

**AGE-RELATED MACULAR DEGENERATION**: Dry (GA staging) / Wet (CNV type, extent)

**GLAUCOMA ASSESSMENT**: CDR, rim thinning, RNFL defects, laminar dots

**OCT ANALYSIS** (if OCT): Layer-by-layer, central macular thickness, fluid locations (intraretinal/subretinal/sub-RPE), RNFL thickness map

**DIFFERENTIAL DIAGNOSIS** with ICD-10 | **RED FLAGS** ⚠️ CRVO/CRAO? Retinal detachment? Papilledema? | **RECOMMENDATIONS**""",
    },

    # ── PATHOLOGY ────────────────────────────────────────────
    "🔬 Pathology / Histology": {
        "category": "Pathology",
        "color": "#ec4899",
        "desc": "H&E stain, cytology, IHC, biopsy, Pap smear, FNAC",
        "icon": "🔬",
        "prompt": """Perform expert HISTOPATHOLOGICAL / CYTOLOGICAL ANALYSIS:

**SPECIMEN TYPE**: Biopsy / Excision / FNAC / Pap smear / Fluid cytology / Bone marrow / Core needle

**TISSUE/ORGAN**: Identify the organ/tissue type from histomorphology

**H&E ANALYSIS**:

**Architectural Pattern**:
- Growth pattern: solid / glandular / papillary / follicular / tubular / cribriform / alveolar / nested / diffuse
- Stromal characteristics: desmoplasia, myxoid, fibrous, lymphocytic infiltrate

**Cytological Features**:
- **Nuclear**: Size, pleomorphism, chromatin pattern (vesicular/hyperchromatic/ground-glass), nucleoli (prominent/inconspicuous), mitoses (count/HPF), atypical mitoses, nuclear-cytoplasmic ratio
- **Cytoplasmic**: Amount (scant/moderate/abundant), characteristics (eosinophilic/clear/granular/vacuolated/keratinized/mucin-containing)
- **Cell borders**: Distinct/indistinct

**Special Features**: Necrosis (type: coagulative/colliquative/caseous), calcification (psammoma bodies?), keratin pearls, acinar formation, signet ring cells, osteoclastic giant cells

**MALIGNANCY CRITERIA CHECKLIST**: Nuclear atypia, loss of polarity, increased N:C ratio, mitoses, necrosis, vascular/perineural invasion

**GRADING** (if applicable): Gleason / Fuhrman / Elston-Ellis / WHO grade

**DIFFERENTIAL DIAGNOSIS** with malignant vs benign considerations

**IHC PANEL SUGGESTION**: Which markers would help confirm diagnosis?

**ICD-10 / ICD-O CODES** | **RED FLAGS** ⚠️ High-grade malignancy? | **RECOMMENDATIONS**: Additional sections? Molecular testing? MDT?""",
    },

    # ── PHARMACOLOGY ─────────────────────────────────────────
    "💊 Medicine / Pill Identification": {
        "category": "Pharmacology",
        "color": "#f97316",
        "desc": "Tablet, capsule, blister, medicine box, ampoule, syrup",
        "icon": "💊",
        "prompt": """Perform COMPREHENSIVE PHARMACEUTICAL ANALYSIS:

**IDENTIFICATION**:
- Describe the medicine appearance: shape, color, imprint/markings, coating
- Attempt brand name identification from visual cues
- Generic/INN name(s)
- Manufacturer if visible

**SALT COMPOSITION & CHEMISTRY**:
- Active ingredient(s): chemical name, molecular formula, molecular weight
- Salt form (HCl / sodium / calcium / maleate / succinate / mesylate etc.) and why this salt form
- Excipients/fillers commonly used (binding agents, disintegrants, coatings)
- Drug class / subclass

**PHARMACOLOGY** (Full Details):
- **Mechanism of Action**: Receptor/enzyme/channel target, agonist/antagonist/inhibitor
- **Pharmacokinetics**: Onset / Peak / Duration / Half-life (t½) / Bioavailability / Protein binding / Vd / Metabolism (CYP enzymes) / Elimination (renal %/hepatic %)
- **Pharmacodynamics**: Dose-response, therapeutic window

**CLINICAL USES**:
- Primary indications with evidence level (FDA approved vs off-label)
- Common dosing regimens (adult / pediatric / renal/hepatic dose adjustment)
- Formulations available (IR/XR/XL/SR, injectable, topical)

**DRUG INTERACTIONS**:
- Major interactions (contraindicated combinations)
- Moderate interactions (monitor closely)
- CYP enzyme induction/inhibition profile
- Food interactions (grapefruit? food effect on absorption?)

**SIDE EFFECTS**:
- Common (>10%): list
- Less common (1-10%): list
- Serious/rare (<1%): list with black box warnings if any

**CONTRAINDICATIONS & PRECAUTIONS**:
- Absolute contraindications
- Pregnancy category (FDA/ADEC) / Lactation safety
- Pediatric / Geriatric considerations
- Organ impairment adjustments

**HOMEOPATHIC / AYURVEDIC** (if applicable):
- Mother tincture source, potency scale (X/C/LM/Q)
- Keynote symptoms / constitutional type
- Preparation method

**ICD-10 CODES** for conditions treated | **Storage conditions** | **Brand alternatives**""",
    },

    "📋 Prescription / Lab Report": {
        "category": "Pharmacology",
        "color": "#0ea5e9",
        "desc": "Doctor's Rx, lab reports, discharge summary, blood work",
        "icon": "📋",
        "prompt": """Perform COMPREHENSIVE PRESCRIPTION/LAB REPORT ANALYSIS:

**DOCUMENT TYPE**: Prescription / Blood report / Urine report / Culture/Sensitivity / Radiology report / Discharge summary / Pathology report

**FOR PRESCRIPTIONS**:

**Medicines Prescribed** (for each drug):
- Drug name (brand + generic) + Salt composition
- Dose + Frequency + Route + Duration
- What condition is it likely treating?
- Mechanism of action (brief)
- Key side effects to watch for
- Important interactions with other medicines in this prescription
- Special instructions (with food / without food / timing)
- Substitutes available

**Drug Interaction Check**: Analyze ALL combinations in this prescription for interactions

**Prescription Appropriateness**: Any potentially inappropriate combinations? Polypharmacy concerns?

**FOR LAB REPORTS**:

**Complete Blood Count (CBC)** (if present):
- Hb, WBC (with differential), RBC, HCT, MCV, MCH, MCHC, RDW, Platelets
- Flag each abnormal value with clinical significance
- Pattern interpretation: anemia type? infection? bleeding? bone marrow?

**Metabolic Panel / Biochemistry** (if present):
- Glucose, BUN, Creatinine, eGFR, electrolytes (Na/K/Cl/HCO3), Calcium
- LFTs: ALT, AST, ALP, GGT, bilirubin, albumin, total protein → liver injury pattern?
- Lipids: TC, LDL, HDL, TG, non-HDL, atherogenic index
- Thyroid: TSH, Free T3/T4 → hypo/hyperthyroidism grading
- HbA1c, fasting/PP glucose → diabetes classification

**Urine Report** (if present):
- Physical: color, clarity, specific gravity, pH
- Chemical: protein, glucose, ketones, blood, bilirubin, urobilinogen, nitrites, leukocyte esterase
- Microscopy: RBCs, WBCs, casts (type), epithelial cells, bacteria, crystals

**Tumor Markers / Hormones / Special Tests** (if present): Clinical interpretation with sensitivity/specificity

**OVERALL CLINICAL INTERPRETATION**: What story do these results tell? What condition(s) are suggested?

**NORMAL REFERENCE RANGES**: Provide for all abnormal values

**CRITICAL/PANIC VALUES** ⚠️: Flag any values requiring IMMEDIATE action

**RECOMMENDATIONS**: Follow-up tests? Specialist referral? Medication adjustments? Lifestyle changes?""",
    },

    # ── DENTAL ──────────────────────────────────────────────
    "🦷 Dental / OPG": {
        "category": "Dentistry",
        "color": "#84cc16",
        "desc": "OPG panoramic, periapical, bitewing, CBCT dental",
        "icon": "🦷",
        "prompt": """Perform comprehensive DENTAL RADIOGRAPH ANALYSIS:

**IMAGE TYPE**: OPG (Orthopantomogram) / Periapical / Bitewing / Occlusal / CBCT

**TEETH ASSESSMENT** (use FDI notation):
- Present/absent teeth
- Caries: enamel/dentine/pulpal involvement, location, extent
- Restorations: type (amalgam/composite/crown/post-core), secondary caries under restorations, marginal integrity
- Root canal treated teeth: quality of fill, voids, length, missed canals
- Periapical pathology: periapical abscess, granuloma, cyst (size, boundary, cortication)
- Root morphology: number of roots, curvature, resorption (internal/external), hypercementosis
- Pulp: calcifications, pulp stones, canal obliteration
- Alveolar bone level: horizontal/vertical bone loss, furcation involvement, crestal lamina dura
- Calculus (subgingival)

**IMPACTED/WISDOM TEETH**: Angulation (mesioangular/distoangular/vertical/horizontal), Winter's lines, Pell & Gregory classification, proximity to ID canal

**PERIODONTIUM**: Bone loss pattern, furcation classification (Lindhe I/II/III)

**TEMPOROMANDIBULAR JOINT** (OPG): Condyle shape, symmetry, articular surface

**DEVELOPMENTAL**: Supernumerary teeth, missing teeth, microdontia/macrodontia, taurodontism, enamel pearl, dilaceration, Turner's tooth

**PATHOLOGY**: Cysts (odontogenic/non-odontogenic), tumors (CEOT, ameloblastoma, KCOT), salivary gland calculi

**DIFFERENTIAL DIAGNOSIS** with ICD-10 | **RED FLAGS** ⚠️ | **TREATMENT PLANNING SUGGESTIONS**""",
    },

    # ── ENDOSCOPY ────────────────────────────────────────────
    "🎥 Endoscopy / Colonoscopy": {
        "category": "Gastroenterology",
        "color": "#f43f5e",
        "desc": "Upper GI endoscopy, colonoscopy, capsule endoscopy, ERCP",
        "icon": "🎥",
        "prompt": """Perform expert ENDOSCOPIC IMAGE ANALYSIS:

**PROCEDURE TYPE**: Upper GI endoscopy (EGD) / Colonoscopy / Capsule endoscopy / ERCP / Bronchoscopy / Cystoscopy / Laparoscopy / Arthroscopy

**REGION IDENTIFIED**: Esophagus / GEJ / Stomach (fundus/body/antrum/pylorus) / Duodenum / Terminal ileum / Colon (cecum/ascending/transverse/descending/sigmoid/rectum)

**MUCOSAL ASSESSMENT**:
- Color: erythema, pallor, hyperemia, melanosis
- Surface: normal / nodular / villous / granular / friable / ulcerated
- Vascular pattern: normal / absent / irregular (NBI findings if applicable)

**LESION ANALYSIS** (if present):
- Type: polyp / mass / ulcer / stricture / vascular lesion / submucosal lesion
- Size (in mm), shape (flat/pedunculated/sessile/semi-pedunculated)
- Paris classification (0-Is/Ip/IIa/IIb/IIc/IId/III)
- Ulcer characteristics: size, base (clean/fibrin/vessel/clot), Forrest classification for bleeding ulcers
- Polyp: tubular/villous/tubulovillous/hyperplastic/sessile serrated → malignancy risk

**SPECIFIC FINDINGS**:
- Esophagus: Barrett's metaplasia (Prague criteria CME), varices (grade I-IV), candida, herpes, eosinophilic esophagitis (rings/furrows/exudate/edema)
- Stomach: H. pylori features, atrophic gastritis (Kimura-Takemoto), GAVE, Dieulafoy lesion
- Duodenum: Celiac features, hookworm, Brunner gland hyperplasia
- Colon: Diverticula (with/without complications), IBD features (Crohn's vs UC — Montreal classification), DALM

**DIFFERENTIAL DIAGNOSIS** with ICD-10 | **RED FLAGS** ⚠️ Active bleeding? Malignancy? Perforation risk? | **BIOPSIES RECOMMENDED**: Location and rationale | **RECOMMENDATIONS**""",
    },

    # ── MICROSCOPY ───────────────────────────────────────────
    "🧫 Microscopy / Blood Smear": {
        "category": "Pathology",
        "color": "#7c3aed",
        "desc": "Peripheral blood smear, urine microscopy, sputum, CSF, cultures",
        "icon": "🧫",
        "prompt": """Perform MICROSCOPIC ANALYSIS:

**SPECIMEN TYPE**: Peripheral blood smear / Urine microscopy / Sputum / CSF / FNAC / BAL / Body fluid

**PERIPHERAL BLOOD SMEAR** (if blood smear):
- **Red Blood Cells**: Size (normocytic/microcytic/macrocytic), shape (anisocytosis, poikilocytosis — identify: target cells / spherocytes / elliptocytes / acanthocytes / burr cells / schistocytes / teardrop cells / sickle cells / stomatocytes / Howell-Jolly bodies / Pappenheimer bodies / basophilic stippling / Cabot rings / malaria parasites — specify ring/trophozoite/schizont/gametocyte + species), color (normochromic/hypochromic/hyperchromic/polychromasia)
- **White Blood Cells**: Neutrophils (segmentation, toxic granulation, Döhle bodies, hypersegmentation), lymphocytes (reactive/atypical/lymphoma cells), monocytes, eosinophils, basophils, blast cells (Auer rods?), Pelger-Huet anomaly
- **Platelets**: Size, morphology, clumping, giant platelets, megakaryocytic fragments
- **Parasites**: Malaria species ID, microfilaria, Leishmania

**URINE MICROSCOPY** (if urine):
- RBCs (dysmorphic?), WBCs, casts (hyaline/granular/cellular/fatty/waxy/RBC cast — RBC cast = glomerulonephritis), epithelial cells (transitional/squamous), bacteria, yeast, crystals (type: oxalate/urate/phosphate/cystine/struvite), parasites (Trichomonas)

**SPUTUM** (if sputum): Gram stain findings, AFB (ZN stain — 1+/2+/3+), fungi (hyphae/spores), Charcot-Leyden crystals, Curschmann spirals

**OVERALL DIAGNOSIS** | **ICD-10** | **RED FLAGS** ⚠️ | **FURTHER INVESTIGATIONS** (culture, flow cytometry, bone marrow?)""",
    },

    # ── WOUND / SURGICAL ─────────────────────────────────────
    "🩺 Wound / Post-Surgical": {
        "category": "Surgery",
        "color": "#64748b",
        "desc": "Wounds, burns, surgical sites, pressure ulcers, scars",
        "icon": "🩺",
        "prompt": """Perform WOUND ASSESSMENT:

**WOUND TYPE**: Acute (incision/laceration/abrasion/puncture/avulsion/bite) / Chronic (diabetic foot / pressure ulcer / venous / arterial / mixed)

**WOUND PARAMETERS**:
- Location (anatomical site)
- Size: Length × Width × Depth (cm)
- Shape and border characteristics
- Wound base: % granulation (healthy red) / slough (yellow) / eschar (black/brown) / epithelialization (pink)
- Exudate: Amount (none/scant/moderate/heavy) + Type (serous/serosanguineous/sanguineous/purulent) + Odor
- Surrounding skin: erythema, induration, warmth, maceration, hemosiderin staining, lipodermatosclerosis, edema

**INFECTION SIGNS**: NERDS criteria (Non-healing, Exudate, Red friable granulation, Debris, Smell) vs STONEES (Size increasing, Temperature, Os probe to bone, New breakdown, Erythema/Edema, Exudate, Smell)

**WOUND BED PREPARATION** (TIME framework): Tissue / Infection-Inflammation / Moisture / Edge

**BURN ASSESSMENT** (if burn):
- Degree: Superficial epidermal / Superficial partial / Deep partial / Full thickness
- TBSA % (Rule of Nines / Lund-Browder)
- Circumferential burn? Airway involvement?

**PRESSURE ULCER STAGING** (if pressure ulcer): NPUAP Stage I/II/III/IV / Unstageable / Deep Tissue Injury

**HEALING STATUS**: Healing trajectory / Stalled / Deteriorating

**DIFFERENTIAL DIAGNOSIS** | **ICD-10** | **RED FLAGS** ⚠️ Necrotizing fasciitis? Osteomyelitis? Sepsis? | **DRESSING RECOMMENDATION** (educational) | **SPECIALIST REFERRAL**""",
    },

    # ── HOMEOPATHY / INTEGRATIVE ──────────────────────────────
    "🌿 Homeopathy / Ayurveda": {
        "category": "Integrative Medicine",
        "color": "#10b981",
        "desc": "Homeopathic medicines, Ayurvedic preparations, tongue/iris diagnosis",
        "icon": "🌿",
        "prompt": """Analyze this HOMEOPATHIC / AYURVEDIC / INTEGRATIVE MEDICINE IMAGE:

**SUBSTANCE IDENTIFICATION**:
- Mother tincture (Q) / Triturate / Dilution form / Ayurvedic tablet/churna/kadha/oil/ghrit/bhasma
- Visual identification: color, consistency, label information

**IF HOMEOPATHIC MEDICINE**:
- Source material (plant/animal/mineral): botanical name, plant part used
- Preparation: mother tincture → trituration → dilution → potency scales (X/D = decimal, C = centesimal, M = millesimal, LM/Q = quinquagintamillisimal)
- Potency indicated and its significance (low 1X-12X = physiological, mid 30C, high 200C-CM = constitutional)
- Keynote symptoms and materia medica highlights
- Constitutional type (miasmatic background: Psora/Sycosis/Syphilis)
- Modalities (worse/better): time, weather, position, food
- Mind symptoms (if known)
- Repertorial rubrics

**IF AYURVEDIC PREPARATION**:
- Dosage form: Churna/Kwath/Asava-Arishta/Ghrit/Taila/Bhasma/Guggul/Lehya/Vati
- Key ingredients and their properties (Rasa/Guna/Veerya/Vipak)
- Dosha balance (Vata/Pitta/Kapha)
- Therapeutic use (Ayurvedic disease classification)
- Classical reference (Charaka/Sushruta/Ashtanga Hridayam)
- Anupan (adjuvant/vehicle)

**IF TONGUE / IRIDOLOGY IMAGE**:
- Tongue coating (color, thickness, distribution), tongue body color, cracks, teeth marks → TCM/Ayurvedic interpretation

**SAFETY**: Known adverse effects, herb-drug interactions, contraindications

**COMPARISON with Allopathic equivalent** (where applicable)

**EVIDENCE BASE**: Level of scientific evidence for claimed uses""",
    },

    # ── NUTRITION ────────────────────────────────────────────
    "🥗 Nutrition Label / Medical Diet": {
        "category": "Nutrition",
        "color": "#22c55e",
        "desc": "Nutrition labels, food for diabetic/renal/cardiac diet analysis",
        "icon": "🥗",
        "prompt": """Perform MEDICAL NUTRITION ANALYSIS of this image:

**NUTRITIONAL PROFILE**:
- Serving size, servings per container
- Macronutrients: Calories, Total Fat (saturated/trans/unsaturated), Carbohydrates (sugars/fiber), Protein
- Micronutrients: Sodium, Potassium, Calcium, Iron, Vitamins
- % Daily Values assessment

**MEDICAL DIETARY SUITABILITY**:

**Diabetes**: Glycemic index estimation, carbohydrate counting, added sugars, suitable for Type 1/2? Insulin adjustment considerations?

**Renal Disease / CKD**: Potassium content (high K risk in CKD), Phosphorus (phosphate additives), Sodium, Protein (CKD protein restriction), Fluid considerations. CKD stage 3/4/5/dialysis suitability?

**Cardiovascular**: Saturated fat, trans fat (atherogenic), sodium (hypertension), cholesterol, heart-healthy assessment (Mediterranean/DASH diet alignment)

**Hypertension**: Sodium level vs DASH targets (<1500-2300mg/day), potassium content (beneficial)

**Celiac / Gluten sensitivity**: Gluten-containing ingredients?

**Lactose intolerance / Dairy allergy**: Dairy derivatives?

**ALLERGENS**: Top 14 allergens checklist

**ADDITIVES / PRESERVATIVES**: Identify artificial colors, preservatives (BHA/BHT), sweeteners — clinical significance

**PEDIATRIC APPROPRIATENESS**: Age suitability, added sugars concern (WHO guidelines)

**FOOD-DRUG INTERACTIONS**: Vitamin K (warfarin), tyramine (MAOIs), grapefruit (CYP3A4), potassium (ACE inhibitors/ARBs/K-sparing diuretics)

**OVERALL HEALTH RATING** with justification | **HEALTHIER ALTERNATIVES** | **MEDICAL RECOMMENDATIONS**""",
    },
}


# ═══════════════════════════════════════════════════════════════
#  DETAIL LEVEL DEFINITIONS
# ═══════════════════════════════════════════════════════════════

DETAIL_LEVELS = {
    "⚡ Triage (30-sec summary)": {
        "instruction": "Give a rapid 4-6 bullet triage summary — key finding, likely diagnosis, urgency level (routine/urgent/emergency), and single most important next step. Be concise and direct.",
        "icon": "⚡",
        "color": "#fbbf24",
    },
    "📋 Standard Analysis": {
        "instruction": "Give a structured clinical analysis with all major sections relevant to this image type. Include findings, differential diagnosis with likelihood, ICD-10 codes, and recommendations. Comprehensive but efficient.",
        "icon": "📋",
        "color": "#3b82f6",
    },
    "🧬 Expert Deep-Dive": {
        "instruction": "Give a COMPLETE expert-level analysis as a senior specialist would dictate. Include ALL subsections of the analysis prompt, every nuance, measurements, classification systems, evidence-based guidelines, clinical pearls, and teaching points. Leave nothing out.",
        "icon": "🧬",
        "color": "#a855f7",
    },
    "📄 SOAP Note / Report Format": {
        "instruction": "Format the entire response as a clinical SOAP note: SUBJECTIVE (relevant history based on image context), OBJECTIVE (systematic image findings with measurements), ASSESSMENT (differential diagnosis ranked by probability with ICD-10 codes), PLAN (investigations ordered, referrals, treatment options, follow-up). Use formal medical documentation style.",
        "icon": "📄",
        "color": "#10b981",
    },
}


# ═══════════════════════════════════════════════════════════════
#  SPECIALTY QUESTION PRESETS
# ═══════════════════════════════════════════════════════════════

QUICK_QUESTIONS = {
    "🚨 Is this an emergency?": "Based ONLY on what you can see: is there anything in this image that suggests an emergency or urgent condition requiring immediate medical attention? List any red flags found.",
    "🎯 Give me the top diagnosis": "What is the SINGLE most likely diagnosis from this image? Give your confidence level, top 3 differentials, and why you chose your primary diagnosis.",
    "📏 Measure & quantify": "Measure and quantify every measurable finding in this image. Provide all dimensions, ratios, percentages, and reference to normal ranges.",
    "⚖️ Benign vs Malignant": "Is there anything in this image that raises concern for malignancy? Analyze all features systematically for benign vs malignant characteristics. What features push toward each side?",
    "💊 Medication implications": "Based on the findings in this image, what medications are commonly used for these conditions? Include mechanism, dosing class, and monitoring requirements (educational only).",
    "👶 Pediatric interpretation": "Interpret this image with pediatric-specific context. Comment on normal variants in children, age-appropriate findings, growth/development implications, and pediatric-specific differentials.",
    "🧓 Geriatric interpretation": "Interpret this image with geriatric-specific context. Comment on age-related changes vs pathology, polypharmacy implications, frailty considerations, and geriatric-specific differentials.",
    "🔄 Compare to normal": "Describe in detail what a NORMAL version of this type of image would look like, then systematically compare to identify every deviation from normal in this image.",
    "🌿 Homeopathic perspective": "From an integrative medicine perspective, what homeopathic and Ayurvedic approaches are traditionally associated with the conditions suggested by this image? Include potencies, remedies, and constitutional considerations.",
    "📊 ICD-10 codes only": "List ALL possible ICD-10 codes applicable to findings in this image, organized by most likely to least likely diagnosis.",
}


# ═══════════════════════════════════════════════════════════════
#  CSS STYLES
# ═══════════════════════════════════════════════════════════════

def _inject_styles():
    st.markdown("""
<style>
/* ══════════════════════════════════════════════════════════
   MediAI DESIGN SYSTEM v3.0 — Clinical Intelligence UI
   ══════════════════════════════════════════════════════════ */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600&display=swap');

:root {
    --mia-bg:        #060c18;
    --mia-surface:   #0b1628;
    --mia-card:      #0f1e32;
    --mia-card-2:    #132540;
    --mia-border:    rgba(99,179,237,0.12);
    --mia-border-2:  rgba(99,179,237,0.22);
    --mia-cyan:      #22d3ee;
    --mia-blue:      #3b82f6;
    --mia-indigo:    #6366f1;
    --mia-purple:    #a855f7;
    --mia-pink:      #ec4899;
    --mia-green:     #10b981;
    --mia-teal:      #14b8a6;
    --mia-amber:     #f59e0b;
    --mia-red:       #ef4444;
    --mia-text:      #f1f5f9;
    --mia-muted:     #64748b;
    --mia-font:      'Inter', 'Segoe UI', system-ui, sans-serif;
    --mia-mono:      'JetBrains Mono', 'Fira Code', monospace;
    --mia-r-sm:      10px;
    --mia-r-md:      16px;
    --mia-r-lg:      24px;
    --mia-r-xl:      32px;
}

/* ── Hero Banner ─────────────────────────────────────────── */
.mia-hero {
    position: relative;
    background: radial-gradient(ellipse at 15% 40%, rgba(34,211,238,0.07) 0%, transparent 55%),
                radial-gradient(ellipse at 85% 20%, rgba(168,85,247,0.09) 0%, transparent 45%),
                radial-gradient(ellipse at 50% 90%, rgba(16,185,129,0.06) 0%, transparent 40%),
                linear-gradient(160deg, #0b1628 0%, #060c18 100%);
    border: 1px solid rgba(34,211,238,0.18);
    border-radius: var(--mia-r-xl);
    padding: 52px 48px 40px;
    margin-bottom: 32px;
    overflow: hidden;
    box-shadow: 0 0 100px rgba(34,211,238,0.05), 0 32px 80px rgba(0,0,0,0.7);
}
.mia-hero-title {
    font-family: var(--mia-font);
    font-size: 3rem;
    font-weight: 900;
    background: linear-gradient(135deg, #22d3ee 0%, #6366f1 35%, #a855f7 65%, #ec4899 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0 0 14px 0;
    letter-spacing: -1px;
    line-height: 1.1;
}
.mia-hero-sub { color: #94a3b8; font-size: 1.05rem; line-height: 1.75; max-width: 700px; }
.mia-hero-sub strong { color: #22d3ee; }
.mia-badge-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 22px; }
.mia-badge {
    background: rgba(34,211,238,0.08);
    border: 1px solid rgba(34,211,238,0.2);
    color: #67e8f9;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 4px 13px;
    border-radius: 20px;
    letter-spacing: 0.03em;
    white-space: nowrap;
}

/* ── Section Labels ──────────────────────────────────────── */
.mia-step {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: linear-gradient(135deg, rgba(30,58,95,0.8), rgba(49,46,129,0.8));
    border: 1px solid rgba(99,102,241,0.3);
    color: #a5b4fc;
    font-size: 0.78rem;
    font-weight: 700;
    padding: 6px 18px;
    border-radius: 20px;
    margin: 22px 0 10px;
    letter-spacing: 0.07em;
    text-transform: uppercase;
}

/* ── Image Type Cards ────────────────────────────────────── */
.mia-type-card {
    background: var(--mia-card);
    border: 1px solid var(--mia-border);
    border-radius: var(--mia-r-sm);
    padding: 13px 15px;
    transition: all 0.2s ease;
}
.mia-type-card:hover {
    border-color: rgba(34,211,238,0.35);
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(0,0,0,0.35);
}
.mia-type-card .icon { font-size: 1.5rem; margin-bottom: 5px; }
.mia-type-card .name { font-size: 0.88rem; font-weight: 700; color: #e2e8f0; }
.mia-type-card .cat  { font-size: 0.71rem; color: var(--mia-muted); margin-top: 2px; }

/* ══════════════════════════════════════════════════════════
   ANALYSIS RESULT CARD — the centrepiece
   ══════════════════════════════════════════════════════════ */
.mia-analysis-wrapper {
    position: relative;
    margin: 28px 0 0;
    border-radius: var(--mia-r-xl);
    overflow: hidden;
}
.mia-analysis-wrapper::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
    background: linear-gradient(90deg, #22d3ee 0%, #3b82f6 20%, #6366f1 38%, #a855f7 55%, #ec4899 72%, #f59e0b 88%, #10b981 100%);
    z-index: 10;
    border-radius: 4px 4px 0 0;
}
.mia-analysis-card {
    background: linear-gradient(160deg, #0d1d35 0%, #0b1526 50%, #0d1d35 100%);
    border: 1px solid rgba(34,211,238,0.18);
    border-top: none;
    border-radius: 0 0 var(--mia-r-xl) var(--mia-r-xl);
    padding: 0;
    box-shadow: 0 30px 80px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.03);
}
.mia-report-header {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 22px 32px 18px;
    border-bottom: 1px solid rgba(34,211,238,0.1);
    flex-wrap: wrap;
}
.mia-report-icon {
    width: 48px; height: 48px;
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.5rem;
    flex-shrink: 0;
}
.mia-report-title-block { flex: 1; min-width: 200px; }
.mia-report-title {
    font-size: 1.35rem; font-weight: 800; color: #f1f5f9; margin: 0 0 3px;
}
.mia-report-subtitle { font-size: 0.82rem; color: #64748b; }
.mia-report-chips { display: flex; gap: 8px; flex-wrap: wrap; margin-left: auto; }
.mia-chip {
    font-size: 0.72rem; font-weight: 600; padding: 4px 12px;
    border-radius: 20px; white-space: nowrap; letter-spacing: 0.03em;
}
.mia-chip-cyan   { background: rgba(34,211,238,0.1);  border: 1px solid rgba(34,211,238,0.25); color: #67e8f9; }
.mia-chip-purple { background: rgba(168,85,247,0.1);  border: 1px solid rgba(168,85,247,0.25); color: #d8b4fe; }
.mia-chip-green  { background: rgba(16,185,129,0.1);  border: 1px solid rgba(16,185,129,0.25); color: #6ee7b7; }
.mia-chip-amber  { background: rgba(245,158,11,0.1);  border: 1px solid rgba(245,158,11,0.25); color: #fde68a; }
.mia-chip-red    { background: rgba(239,68,68,0.1);   border: 1px solid rgba(239,68,68,0.25);  color: #fca5a5; }
.mia-chip-blue   { background: rgba(59,130,246,0.1);  border: 1px solid rgba(59,130,246,0.25); color: #93c5fd; }
.mia-emergency {
    display: flex; align-items: flex-start; gap: 14px;
    background: linear-gradient(135deg, rgba(239,68,68,0.12), rgba(239,68,68,0.05));
    border: 1.5px solid rgba(239,68,68,0.45);
    border-radius: var(--mia-r-md);
    padding: 18px 22px; margin: 18px 32px;
    animation: mia-pulse 2.5s ease-in-out infinite;
}
@keyframes mia-pulse {
    0%,100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.1); }
    50%      { box-shadow: 0 0 24px rgba(239,68,68,0.2); }
}
.mia-emergency-icon { font-size: 2rem; line-height: 1; flex-shrink: 0; }
.mia-emergency-title {
    color: #f87171; font-size: 0.9rem; font-weight: 800;
    letter-spacing: 0.06em; text-transform: uppercase; margin: 0 0 5px;
}
.mia-emergency-text { color: #fca5a5; font-size: 0.92rem; margin: 0; line-height: 1.6; }
.mia-content-body { padding: 28px 32px 32px; }
.mia-ai-render-box {
    background: linear-gradient(160deg, #07111e 0%, #091525 100%);
    border: 1px solid rgba(34,211,238,0.12);
    border-radius: var(--mia-r-lg);
    padding: 32px 36px;
    color: #cbd5e1;
    font-family: var(--mia-font);
    font-size: 0.97rem;
    line-height: 1.85;
}
.mia-disclaimer {
    display: flex; align-items: flex-start; gap: 12px;
    background: rgba(245,158,11,0.07);
    border: 1px solid rgba(245,158,11,0.2);
    border-radius: var(--mia-r-md);
    padding: 16px 20px; margin: 16px 32px 24px;
    color: #fde68a; font-size: 0.88rem; line-height: 1.65;
}
.mia-disclaimer-icon { font-size: 1.3rem; flex-shrink: 0; margin-top: 1px; }

/* ══════════════════════════════════════════════════════════
   BEAUTIFUL CHAT INTERFACE
   ══════════════════════════════════════════════════════════ */
.mia-chat-wrapper {
    margin-top: 36px; border-radius: var(--mia-r-xl); overflow: hidden;
    border: 1px solid rgba(34,211,238,0.15);
    box-shadow: 0 20px 60px rgba(0,0,0,0.5);
}
.mia-chat-header {
    background: linear-gradient(135deg, #0b1e38, #111f38);
    padding: 20px 28px;
    display: flex; align-items: center; gap: 14px;
    border-bottom: 1px solid rgba(34,211,238,0.12);
}
.mia-chat-header-icon {
    width: 44px; height: 44px;
    background: linear-gradient(135deg, #22d3ee, #6366f1);
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.3rem; flex-shrink: 0;
}
.mia-chat-header-text h3 { color: #f1f5f9; font-size: 1.1rem; font-weight: 800; margin: 0 0 2px; }
.mia-chat-header-text p  { color: #64748b; font-size: 0.82rem; margin: 0; }
.mia-chat-status {
    margin-left: auto; display: flex; align-items: center; gap: 6px;
    font-size: 0.78rem; color: #6ee7b7; font-weight: 600;
}
.mia-chat-status-dot {
    width: 8px; height: 8px; border-radius: 50%; background: #10b981;
    animation: mia-blink 2s ease-in-out infinite;
}
@keyframes mia-blink {
    0%,100% { opacity: 1; } 50% { opacity: 0.4; }
}
.mia-chat-body {
    background: linear-gradient(180deg, #07111e, #060c18);
    padding: 24px 28px; min-height: 120px; max-height: 600px; overflow-y: auto;
}
.mia-msg {
    display: flex; align-items: flex-start; gap: 12px; margin-bottom: 20px;
    animation: mia-fadein 0.35s ease-out;
}
@keyframes mia-fadein {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
}
.mia-msg-avatar {
    width: 38px; height: 38px; border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.1rem; flex-shrink: 0; margin-top: 2px;
}
.mia-msg-user .mia-msg-avatar { background: linear-gradient(135deg, #1d4ed8, #6366f1); }
.mia-msg-ai   .mia-msg-avatar { background: linear-gradient(135deg, #0e7490, #22d3ee); }
.mia-msg-content { flex: 1; }
.mia-msg-name {
    font-size: 0.75rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.06em; margin-bottom: 6px;
}
.mia-msg-user .mia-msg-name { color: #93c5fd; }
.mia-msg-ai   .mia-msg-name { color: #67e8f9; }
.mia-msg-bubble {
    padding: 14px 18px; border-radius: 16px; font-size: 0.93rem;
    line-height: 1.75; position: relative;
}
.mia-msg-user .mia-msg-bubble {
    background: linear-gradient(135deg, rgba(29,78,216,0.2), rgba(99,102,241,0.15));
    border: 1px solid rgba(99,102,241,0.25); color: #e2e8f0;
}
.mia-msg-ai .mia-msg-bubble {
    background: linear-gradient(135deg, rgba(14,116,144,0.12), rgba(15,23,42,0.9));
    border: 1px solid rgba(34,211,238,0.15); color: #cbd5e1;
}
.mia-msg-ai .mia-msg-bubble h1,
.mia-msg-ai .mia-msg-bubble h2,
.mia-msg-ai .mia-msg-bubble h3 {
    color: #22d3ee; font-size: 1rem; font-weight: 700;
    margin: 12px 0 7px; padding-bottom: 5px;
    border-bottom: 1px solid rgba(34,211,238,0.12);
}
.mia-msg-ai .mia-msg-bubble strong { color: #f1f5f9; }
.mia-msg-ai .mia-msg-bubble ul,
.mia-msg-ai .mia-msg-bubble ol  { padding-left: 18px; margin: 8px 0; }
.mia-msg-ai .mia-msg-bubble li  { margin-bottom: 4px; color: #cbd5e1; }
.mia-msg-ai .mia-msg-bubble code {
    font-family: var(--mia-mono);
    background: rgba(34,211,238,0.08); color: #67e8f9;
    padding: 2px 6px; border-radius: 4px; font-size: 0.85em;
}
.mia-msg-time { font-size: 0.68rem; color: #334155; margin-top: 5px; text-align: right; }
.mia-chat-suggestions {
    padding: 14px 28px;
    background: rgba(11,22,40,0.8);
    border-top: 1px solid rgba(34,211,238,0.07);
    display: flex; flex-wrap: wrap; gap: 8px;
}
.mia-suggest-pill {
    background: rgba(34,211,238,0.06); border: 1px solid rgba(34,211,238,0.18);
    color: #67e8f9; font-size: 0.75rem; font-weight: 500;
    padding: 5px 13px; border-radius: 20px; cursor: pointer;
    transition: all 0.15s ease; white-space: nowrap;
}
.mia-suggest-pill:hover {
    background: rgba(34,211,238,0.14);
    border-color: rgba(34,211,238,0.4);
    transform: translateY(-1px);
}
.mia-status {
    display: inline-flex; align-items: center; gap: 8px;
    background: rgba(16,185,129,0.08); border: 1px solid rgba(16,185,129,0.25);
    border-radius: 8px; padding: 9px 16px; color: #6ee7b7;
    font-size: 0.88rem; font-weight: 600;
}
.mia-chat-body::-webkit-scrollbar { width: 5px; }
.mia-chat-body::-webkit-scrollbar-track { background: transparent; }
.mia-chat-body::-webkit-scrollbar-thumb { background: rgba(34,211,238,0.2); border-radius: 3px; }
</style>
""", unsafe_allow_html=True)



def render_medical_image_analyzer():
    _inject_styles()

    # ── Hero ──────────────────────────────────────────────────
    categories = list(set(v["category"] for v in IMAGE_REGISTRY.values()))
    badge_html = "".join(f'<span class="mia-badge">{c}</span>' for c in sorted(categories))

    st.markdown(f"""
<div class="mia-hero">
    <div class="mia-hero-title">🚀 MediAI Ultimate Medical Intelligence Suite</div>
    <p class="mia-hero-sub">
        The most comprehensive medical image intelligence system — covering 
        <strong>Radiology, Cardiology, Dermatology, Pathology, Pharmacology, 
        Ophthalmology, Dentistry, Endoscopy, Microscopy</strong> and 
        <strong>Integrative Medicine</strong>. Powered by <strong>Local Ollama (Llama 3)</strong> + <strong>Google Gemini Vision AI</strong>.
    </p>
    <div class="mia-badge-row">
        {badge_html}
        <span class="mia-badge">🌿 Homeopathy</span>
        <span class="mia-badge">⚕️ ICD-10 Codes</span>
        <span class="mia-badge">🚨 Emergency Detection</span>
        <span class="mia-badge">💊 Drug Salts DB</span>
        <span class="mia-badge">📄 SOAP Notes</span>
    </div>
</div>
""", unsafe_allow_html=True)

    # 🚀 Quick Medical Tools Row
    st.markdown("### 🚀 Quick Medical Tools")
    q1,q2,q3,q4 = st.columns(4)
    with q1:
        st.info("🔬 Image Analysis")
    with q2:
        st.info("💬 Medical Chat")
    with q3:
        st.info("💊 Drug Explorer")
    with q4:
        st.info("📋 Report Analyzer")

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        st.metric("Image AI", "Ready")
    with s2:
        st.metric("Medical Chat", "Ready")
    with s3:
        st.metric("Drug Analysis", "Ready")
    with s4:
        st.metric("Report AI", "Ready")

    # ── Supported Types Expander ─────────────────────────────
    with st.expander("📚 Browse all supported image types & capabilities", expanded=False):
        # Group by category
        by_cat = {}
        for name, cfg in IMAGE_REGISTRY.items():
            by_cat.setdefault(cfg["category"], []).append((name, cfg))

        for cat, items in sorted(by_cat.items()):
            st.markdown(f"**{cat}**")
            cols = st.columns(min(len(items), 4))
            for i, (name, cfg) in enumerate(items):
                with cols[i % 4]:
                    st.markdown(f"""
<div class="mia-type-card">
    <div class="icon">{cfg['icon']}</div>
    <div class="name">{name}</div>
    <div class="cat">{cfg['desc']}</div>
</div>""", unsafe_allow_html=True)
            st.markdown("")

    st.markdown("---")

    # ─────────────────────────────────────────────────────────
    # STEP 1 — Image Type
    # ─────────────────────────────────────────────────────────
    st.markdown('<div class="mia-step">① Select Image Type</div>', unsafe_allow_html=True)

    # Category filter
    all_cats = sorted(set(v["category"] for v in IMAGE_REGISTRY.values()))
    cat_filter = st.selectbox(
        "Filter by specialty",
        ["All Specialties"] + all_cats,
        key="mia_cat_filter",
        label_visibility="collapsed",
    )

    filtered_types = {
        k: v for k, v in IMAGE_REGISTRY.items()
        if cat_filter == "All Specialties" or v["category"] == cat_filter
    }

    image_type = st.selectbox(
        "Image type",
        [
            "🦴 Bone / Ortho X-Ray",
            "🩻 Chest X-Ray",
            *[k for k in filtered_types.keys() if k not in ["🦴 Bone / Ortho X-Ray", "🩻 Chest X-Ray"]]
        ],
        key="mia_image_type",
        label_visibility="collapsed",
    )

    cfg = IMAGE_REGISTRY[image_type]
    st.markdown(
        f'<span style="color:{cfg["color"]}; font-weight:600;">{cfg["icon"]} {cfg["desc"]}</span> '
        f'<span style="color:#64748b; font-size:0.85rem;">— Category: {cfg["category"]}</span>',
        unsafe_allow_html=True,
    )
    st.warning(
        "⚠️ Important: AI accuracy depends on selecting the correct image type. "
        "If you upload a bone fracture X-ray but select Chest X-Ray, the AI will generate incorrect results."
    )

    # ─────────────────────────────────────────────────────────
    # STEP 2 — Detail Level
    # ─────────────────────────────────────────────────────────
    st.markdown('<div class="mia-step">② Analysis Depth</div>', unsafe_allow_html=True)

    detail_cols = st.columns(len(DETAIL_LEVELS))
    detail_level = list(DETAIL_LEVELS.keys())[1]  # default Standard

    if "mia_detail_level" not in st.session_state:
        st.session_state["mia_detail_level"] = list(DETAIL_LEVELS.keys())[1]

    for i, (dlabel, dcfg) in enumerate(DETAIL_LEVELS.items()):
        with detail_cols[i]:
            selected = st.session_state.get("mia_detail_level") == dlabel
            border = f"2px solid {dcfg['color']}" if selected else "1px solid rgba(99,179,237,0.15)"
            bg = f"rgba(56,189,248,0.08)" if selected else "transparent"
            if st.button(
                f"{dcfg['icon']} {dlabel.split('(')[0].strip().split('–')[0].strip() if '(' in dlabel else dlabel.replace(dcfg['icon'] + ' ', '')}",
                key=f"mia_dl_{i}",
                use_container_width=True,
            ):
                st.session_state["mia_detail_level"] = dlabel
                st.rerun()

    detail_level = st.session_state.get("mia_detail_level", list(DETAIL_LEVELS.keys())[1])
    st.caption(f"📌 {DETAIL_LEVELS[detail_level]['instruction'][:120]}...")

    # ─────────────────────────────────────────────────────────
    # STEP 3 — Patient Context
    # ─────────────────────────────────────────────────────────
    st.markdown('<div class="mia-step">③ Patient Context (Optional but Recommended)</div>', unsafe_allow_html=True)

    ctx_col1, ctx_col2, ctx_col3 = st.columns(3)
    with ctx_col1:
        patient_age = st.text_input("Patient Age", placeholder="e.g. 45 years", key="mia_age")
    with ctx_col2:
        patient_gender = st.selectbox("Gender", ["Not specified", "Male", "Female", "Other"], key="mia_gender")
    with ctx_col3:
        clinical_setting = st.selectbox(
            "Clinical Setting",
            ["Outpatient / OPD", "Emergency / Casualty", "ICU / Critical Care", "Pediatrics", "Geriatrics", "Oncology"],
            key="mia_setting",
        )

    user_notes = st.text_area(
        "Clinical History / Chief Complaint / Specific Questions",
        placeholder=(
            "e.g. 62-year-old male, 3-day history of fever and productive cough, smoker 20 pack-years. "
            "Is there consolidation? Any pleural effusion? Malignancy features?"
        ),
        height=90,
        key="mia_user_notes",
    )

    # ─────────────────────────────────────────────────────────
    # STEP 4 — Upload
    # ─────────────────────────────────────────────────────────
    st.markdown('<div class="mia-step">🤖 AI Model Selection</div>', unsafe_allow_html=True)

    installed_models = _get_available_ollama_models()
    vision_models = _get_vision_models_only()

    top1, top2, top3 = st.columns([2, 1, 1])

    recommended_medical_models = [
        "🏆 Auto Medical Expert (Recommended)",
        "🧠 Gemini 2.5 Pro",
        "⚡ Gemini 2.5 Flash",
        "👁️ qwen2.5vl:7b (Best Medical Vision)",
        "🦙 llama3.2-vision:11b",
        "📷 llava:13b",
        "📷 bakllava",
        "💬 llama3:latest",
        "🧠 deepseek-r1:8b",
        "🧠 qwen3:8b",
    ]

    model_options = []
    for model in recommended_medical_models:
        if model not in model_options:
            model_options.append(model)

    for model in vision_models:
        if model not in model_options:
            model_options.append(model)

    with top1:
        selected_model = st.selectbox(
            "Select AI Model",
            model_options,
            key="mia_model_selector",
            help="Choose the AI engine used for image interpretation and medical chat"
        )
    # --- actual model selection ---
    actual_model = _select_best_model_for_image(image_type, selected_model)
    st.session_state["mia_active_model"] = actual_model

    with top2:
        st.metric("Local Models", len(installed_models))

    with top3:
        if installed_models:
            st.success("🟢 Ollama Online")
        else:
            st.error("🔴 No Models")

    if installed_models:
        st.success(
            "🏥 Best Medical Workflow: Gemini 2.5 Pro → qwen2.5vl:7b → llama3.2-vision:11b → llava:13b → llama3/deepseek Medical Chat"
        )
        st.info("Installed Models: " + ", ".join(installed_models))
        recommended_downloads = [
            "qwen2.5vl:7b",
            "llama3.2-vision:11b",
            "llava:13b",
            "bakllava",
            "llama3:latest",
            "deepseek-r1:8b",
            "qwen3:8b",
        ]
        missing_models = [m for m in recommended_downloads if m not in installed_models]
        if missing_models:
            st.warning("Recommended models not installed: " + ", ".join(missing_models))

    st.markdown('<div class="mia-step">④ Upload Medical Image</div>', unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Drop your medical image here",
        type=["jpg", "jpeg", "png", "bmp", "webp", "tiff", "gif"],
        help="Supports JPG, PNG, BMP, WEBP, TIFF, GIF • Max ~10 MB recommended",
        key="mia_uploader",
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        # Preview
        prev_col, info_col = st.columns([1, 1])
        with prev_col:
            st.image(uploaded_file, caption=f"📎 {uploaded_file.name}", use_column_width=True)
        with info_col:
            st.markdown(f"""
<div style="background:#0d1b2e; border:1px solid rgba(56,189,248,0.2); border-radius:14px; padding:20px; margin-top:8px;">
    <p style="color:#64748b; font-size:0.8rem; margin:0 0 10px; text-transform:uppercase; letter-spacing:0.08em;">File Information</p>
    <p style="color:#e2e8f0; margin:4px 0;"><span style="color:#64748b;">Name:</span> {uploaded_file.name}</p>
    <p style="color:#e2e8f0; margin:4px 0;"><span style="color:#64748b;">Type:</span> {uploaded_file.type}</p>
    <p style="color:#e2e8f0; margin:4px 0;"><span style="color:#64748b;">Size:</span> {uploaded_file.size / 1024:.1f} KB</p>
    <p style="color:#e2e8f0; margin:10px 0 4px;"><span style="color:#64748b;">Analysis:</span> <span style="color:{cfg['color']}; font-weight:700;">{image_type}</span></p>
    <p style="color:#fbbf24; margin:4px 0;"><span style="color:#64748b;">Check:</span> Ensure selected image type matches uploaded image</p>
    <p style="color:#e2e8f0; margin:4px 0;"><span style="color:#64748b;">Model:</span> {actual_model}</p>
    <p style="color:#e2e8f0; margin:4px 0;"><span style="color:#64748b;">Depth:</span> {detail_level}</p>
    <p style="color:#e2e8f0; margin:4px 0;"><span style="color:#64748b;">Setting:</span> {clinical_setting}</p>
</div>
""", unsafe_allow_html=True)

        if image_type == "🩻 Chest X-Ray":
            st.error("🚨 You selected Chest X-Ray. Only use this for lung/chest images.")

        if image_type == "🦴 Bone / Ortho X-Ray":
            st.success("✅ Bone/Orthopedic mode selected. Best for fractures, joints, and skeletal injuries.")

        st.markdown("### ✨ Analysis Workspace")
        summary1, summary2, summary3, summary4 = st.columns(4)
        with summary1:
            st.metric("AI Status", "Ready")
        with summary2:
            st.metric("Vision Models", len(vision_models))
        with summary3:
            st.metric("Medical Chat", "Enabled")
        with summary4:
            st.metric("Mode", "Expert")
        w1, w2, w3 = st.columns(3)
        with w1:
            st.success("📷 Image Loaded")
        with w2:
            st.info(f"🤖 Active Model: {actual_model}")
        with w3:
            st.warning(f"🎯 {detail_level}")

        # ── Quick-Question Shortcuts ───────────────────────
        st.markdown('<div class="mia-step">⑤ Quick Clinical Questions (Optional)</div>', unsafe_allow_html=True)
        st.caption("Select a focused question to add to your analysis, or leave blank for full analysis")

        quick_q_selected = None
        with st.expander("🎯 Choose a focused clinical question", expanded=False):
            qqcols = st.columns(2)
            for i, (qlabel, qprompt) in enumerate(QUICK_QUESTIONS.items()):
                with qqcols[i % 2]:
                    if st.button(qlabel, key=f"mia_qq_{i}", use_container_width=True):
                        st.session_state["mia_quick_q"] = qprompt
            if "mia_quick_q" in st.session_state and st.session_state["mia_quick_q"]:
                st.markdown(
                    f'<div class="mia-status">✅ Quick question selected — will be prepended to analysis</div>',
                    unsafe_allow_html=True,
                )
            if st.button("❌ Clear quick question", key="mia_clear_qq"):
                st.session_state["mia_quick_q"] = ""

        st.markdown("---")

        # ── Analyze Button ─────────────────────────────────
        btn_col, _ = st.columns([1, 2])
        with btn_col:
            analyze_btn = st.button(
                "🚀 Generate Expert Medical Analysis",
                key="mia_analyze_btn",
                use_container_width=True,
                type="primary",
            )

        if analyze_btn:
            image_bytes = uploaded_file.read()
            st.session_state["mia_uploaded_image_bytes"] = image_bytes
            mime_type = uploaded_file.type or "image/jpeg"

            # Build the final prompt
            detail_instruction = DETAIL_LEVELS[detail_level]["instruction"]
            type_prompt = cfg["prompt"]
            quick_q = st.session_state.get("mia_quick_q", "")

            # Context block
            context_parts = []
            if patient_age: context_parts.append(f"Patient age: {patient_age}")
            if patient_gender != "Not specified": context_parts.append(f"Gender: {patient_gender}")
            context_parts.append(f"Clinical setting: {clinical_setting}")
            if user_notes.strip(): context_parts.append(f"Clinical history: {user_notes.strip()}")
            context_block = "\n".join(context_parts)

            priority_block = ("PRIORITY QUESTION TO ADDRESS FIRST:\n" + quick_q) if quick_q else ""

            final_prompt = f"""
ANALYSIS DEPTH INSTRUCTION: {detail_instruction}

PATIENT CONTEXT:
{context_block}

{priority_block}

DETAILED ANALYSIS PROTOCOL:
{type_prompt}
"""

            with st.spinner("🤖 AI is analyzing your medical image — this may take 20-40 seconds for deep analysis..."):
                try:
                    status_placeholder = st.empty()
                    for step in [
                        "🔍 Inspecting image...",
                        "🧠 Identifying anatomy...",
                        "📊 Detecting abnormalities...",
                        "⚕️ Generating diagnosis...",
                        "💊 Building treatment plan...",
                        "📋 Creating final report..."
                    ]:
                        status_placeholder.info(step)
                    result = _get_gemini_vision_reply(
                        image_bytes, mime_type, final_prompt, MASTER_SYSTEM_PROMPT
                    )
                    st.session_state["mia_current_analysis"] = result
                    st.session_state["mia_current_image_type"] = image_type
                    st.session_state["mia_current_model"] = selected_model
                    st.session_state["mia_selected_image_type"] = image_type
                    status_placeholder.success("✅ Analysis Complete")

                    # ── Output ─────────────────────────────
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    now_time = datetime.now().strftime("%H:%M")

                    # Emergency detection: scan for urgent keywords in result
                    urgent_keywords = [
                        "cardiac tamponade", "aortic dissection", "tension pneumothorax",
                        "acute stroke", "brain herniation", "spinal cord compression",
                        "active bleeding", "retinal detachment", "STEMI", "sepsis",
                        "pulmonary embolism", "meningitis", "intracranial hemorrhage"
                    ]
                    is_urgent = any(kw.lower() in result.lower() for kw in urgent_keywords)

                    # ── Beautiful Analysis Result Card ──────
                    st.markdown(f"""
<div class="mia-analysis-wrapper">
    <div class="mia-analysis-card">

        <!-- Header Bar -->
        <div class="mia-report-header">
            <div class="mia-report-icon" style="background:linear-gradient(135deg,{cfg['color']}22,{cfg['color']}44);">
                {cfg['icon']}
            </div>
            <div class="mia-report-title-block">
                <div class="mia-report-title">AI Clinical Analysis Report</div>
                <div class="mia-report-subtitle">{image_type} &nbsp;·&nbsp; {cfg['category']} &nbsp;·&nbsp; {now_str}</div>
            </div>
            <div class="mia-report-chips">
                <span class="mia-chip mia-chip-cyan">🤖 {actual_model[:20]}</span>
                <span class="mia-chip mia-chip-purple">{detail_level.split()[0]}</span>
                <span class="mia-chip {'mia-chip-red' if is_urgent else 'mia-chip-green'}">{'⚠️ URGENT' if is_urgent else '✅ STABLE'}</span>
            </div>
        </div>

        <!-- Emergency Banner (conditional) -->
        {"'''<div class=\"mia-emergency\"><div class=\"mia-emergency-icon\">🚨</div><div><div class=\"mia-emergency-title\">⚠️ Potential Emergency / Urgent Findings Detected</div><div class=\"mia-emergency-text\">The AI has identified one or more findings that may require urgent clinical evaluation. Please seek immediate medical attention if these findings are clinically correlated.</div></div></div>'''" if is_urgent else ""}

    </div>
</div>
""", unsafe_allow_html=True)

                    # Show urgent banner separately if needed (Streamlit limitation workaround)
                    if is_urgent:
                        st.markdown("""
<div class="mia-emergency">
    <div class="mia-emergency-icon">🚨</div>
    <div>
        <div class="mia-emergency-title">⚠️ Potential Emergency / Urgent Findings Detected</div>
        <div class="mia-emergency-text">
            The AI has identified one or more findings that may require urgent clinical evaluation.
            Please seek immediate medical attention if these findings are clinically correlated.
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

                    # ── Render the AI Analysis in a Beautiful Box ──
                    # Convert markdown to nicely styled HTML output
                    import re as _re

                    def _style_ai_output(raw_text):
                        """Transform markdown-ish AI output into beautiful styled HTML."""
                        lines = raw_text.split("\n")
                        html_parts = []
                        in_list = False

                        # Color map for section headers
                        section_colors = {
                            "Image Overview": ("#22d3ee", "🖼️"),
                            "Findings": ("#3b82f6", "🔍"),
                            "Diagnosis": ("#a855f7", "🎯"),
                            "Differential": ("#6366f1", "⚖️"),
                            "Severity": ("#f59e0b", "📊"),
                            "Emergency": ("#ef4444", "🚨"),
                            "Red Flag": ("#ef4444", "⚠️"),
                            "Treatment": ("#10b981", "💊"),
                            "Medication": ("#14b8a6", "💉"),
                            "Diet": ("#22c55e", "🥗"),
                            "Lifestyle": ("#84cc16", "🏃"),
                            "Recovery": ("#06b6d4", "📅"),
                            "Urgent Care": ("#ef4444", "🏥"),
                            "Specialist": ("#8b5cf6", "👨‍⚕️"),
                            "Recommended Tests": ("#3b82f6", "🧪"),
                            "Prognosis": ("#10b981", "📈"),
                            "Patient": ("#f59e0b", "🗣️"),
                            "SOAP": ("#6366f1", "📋"),
                            "Subjective": ("#3b82f6", "💬"),
                            "Objective": ("#a855f7", "🔬"),
                            "Assessment": ("#f59e0b", "🎯"),
                            "Plan": ("#10b981", "📝"),
                            "ICD": ("#ec4899", "🏷️"),
                            "Technical": ("#64748b", "⚙️"),
                            "Summary": ("#22d3ee", "📋"),
                            "Salt": ("#f97316", "⚗️"),
                            "Pharmacol": ("#a855f7", "💊"),
                            "Drug": ("#ef4444", "⚠️"),
                            "Side Effect": ("#f59e0b", "⚡"),
                            "Contraind": ("#ef4444", "🚫"),
                            "Clinical": ("#3b82f6", "🏥"),
                        }

                        for line in lines:
                            stripped = line.strip()
                            if not stripped:
                                if in_list:
                                    html_parts.append("</ul>")
                                    in_list = False
                                html_parts.append("<div style='height:6px'></div>")
                                continue

                            # Section heading (# or ## or bold-only line)
                            if stripped.startswith("# ") or stripped.startswith("## "):
                                if in_list:
                                    html_parts.append("</ul>")
                                    in_list = False
                                heading_text = stripped.lstrip("# ").strip()
                                # Find matching color
                                color, icon = "#22d3ee", "🔹"
                                for key, (c, ic) in section_colors.items():
                                    if key.lower() in heading_text.lower():
                                        color, icon = c, ic
                                        break
                                html_parts.append(f"""
<div style="margin:28px 0 14px; padding-bottom:10px; border-bottom:2px solid {color}22;">
    <div style="display:flex; align-items:center; gap:10px;">
        <span style="background:{color}22; border:1px solid {color}44; border-radius:8px; width:32px; height:32px; display:inline-flex; align-items:center; justify-content:center; font-size:1rem; flex-shrink:0;">{icon}</span>
        <span style="font-size:1.08rem; font-weight:800; color:{color}; letter-spacing:0.02em;">{heading_text}</span>
    </div>
</div>""")

                            # H3 heading
                            elif stripped.startswith("### "):
                                if in_list:
                                    html_parts.append("</ul>")
                                    in_list = False
                                heading_text = stripped.lstrip("### ").strip()
                                html_parts.append(f'<div style="font-size:0.98rem; font-weight:700; color:#a5b4fc; margin:16px 0 8px;">{heading_text}</div>')

                            # Bullet / list item
                            elif stripped.startswith("- ") or stripped.startswith("• "):
                                if not in_list:
                                    html_parts.append('<ul style="margin:6px 0; padding-left:20px; color:#cbd5e1; list-style:none;">')
                                    in_list = True
                                item = stripped.lstrip("- •").strip()
                                # Bold inside list item
                                item = _re.sub(r"\*\*(.+?)\*\*", r'<strong style="color:#e2e8f0;">\1</strong>', item)
                                html_parts.append(f'<li style="margin-bottom:6px; display:flex; gap:8px;"><span style="color:#22d3ee; flex-shrink:0; margin-top:3px;">›</span><span>{item}</span></li>')

                            # Numbered list
                            elif _re.match(r'^\d+\.\s', stripped):
                                if not in_list:
                                    html_parts.append('<ul style="margin:6px 0; padding-left:20px; color:#cbd5e1; list-style:none;">')
                                    in_list = True
                                num_match = _re.match(r'^(\d+)\.\s(.*)', stripped)
                                if num_match:
                                    num = num_match.group(1)
                                    item = num_match.group(2)
                                    item = _re.sub(r'\*\*(.+?)\*\*', r'<strong style="color:#e2e8f0;">\1</strong>', item)
                                    html_parts.append(f'<li style="margin-bottom:6px; display:flex; gap:8px;"><span style="background:rgba(34,211,238,0.15); color:#22d3ee; border-radius:4px; padding:0 6px; font-size:0.8rem; font-weight:700; flex-shrink:0;">{num}</span><span>{item}</span></li>')

                            # Bold-only line (acts as sub-header)
                            elif stripped.startswith("**") and stripped.endswith("**") and stripped.count("**") == 2:
                                if in_list:
                                    html_parts.append("</ul>")
                                    in_list = False
                                heading = stripped.strip("**")
                                html_parts.append(f'<div style="font-weight:700; color:#93c5fd; font-size:0.95rem; margin:14px 0 6px; padding-left:8px; border-left:2px solid rgba(99,102,241,0.4);">{heading}</div>')

                            # Regular paragraph
                            else:
                                if in_list:
                                    html_parts.append("</ul>")
                                    in_list = False
                                # Replace inline bold
                                line_html = _re.sub(r'\*\*(.+?)\*\*', r'<strong style="color:#e2e8f0;">\1</strong>', stripped)
                                # Replace inline italic
                                line_html = _re.sub(r'\*(.+?)\*', r'<em style="color:#94a3b8;">\1</em>', line_html)
                                # Replace inline code
                                line_html = _re.sub(r'`(.+?)`', r'<code style="background:rgba(34,211,238,0.08);color:#67e8f9;padding:2px 6px;border-radius:4px;font-size:0.88em;">\1</code>', line_html)
                                # ICD-10 code highlight
                                line_html = _re.sub(r'\b([A-Z]\d{2}\.?\d*)\b', r'<span style="background:rgba(236,72,153,0.12);border:1px solid rgba(236,72,153,0.25);color:#f9a8d4;padding:1px 6px;border-radius:4px;font-size:0.85em;font-weight:600;">\1</span>', line_html)
                                html_parts.append(f'<p style="color:#cbd5e1; line-height:1.85; margin:0 0 10px;">{line_html}</p>')

                        if in_list:
                            html_parts.append("</ul>")

                        return "\n".join(html_parts)

                    styled_html = _style_ai_output(result)

                    st.markdown(f"""
<div class="mia-ai-render-box">
    {styled_html}
</div>
""", unsafe_allow_html=True)

                    # ── Quick Follow-Up Action Buttons ─────
                    st.markdown("""
<div style="margin:24px 0 12px; padding-bottom:10px; border-bottom:1px solid rgba(34,211,238,0.08);">
    <span style="color:#64748b; font-size:0.78rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase;">⚡ Quick Follow-Up Questions</span>
</div>
""", unsafe_allow_html=True)
                    fa1, fa2, fa3 = st.columns(3)
                    fa4, fa5, fa6 = st.columns(3)
                    with fa1:
                        if st.button("🧠 Explain Simply", key="fa_simple", use_container_width=True):
                            st.session_state["mia_quick_followup"] = "Please explain this diagnosis in very simple language that a non-medical person can understand. Use analogies and avoid jargon."
                    with fa2:
                        if st.button("💊 Treatment Plan", key="fa_treat", use_container_width=True):
                            st.session_state["mia_quick_followup"] = "Give me a complete treatment plan — medications (with doses), procedures, lifestyle changes, diet, and follow-up schedule."
                    with fa3:
                        if st.button("📅 Recovery Timeline", key="fa_recov", use_container_width=True):
                            st.session_state["mia_quick_followup"] = "What is the typical recovery timeline? What milestones should I expect week by week? What activities should I avoid?"
                    with fa4:
                        if st.button("🏥 Which Specialist?", key="fa_doc", use_container_width=True):
                            st.session_state["mia_quick_followup"] = "Which specialist should I see, and what tests should I bring? What questions should I ask the doctor?"
                    with fa5:
                        if st.button("⚠️ Risks & Dangers", key="fa_risk", use_container_width=True):
                            st.session_state["mia_quick_followup"] = "What are the main risks, complications, and red-flag symptoms I should watch for? When must I go to emergency?"
                    with fa6:
                        if st.button("🧪 Recommended Tests", key="fa_tests", use_container_width=True):
                            st.session_state["mia_quick_followup"] = "What additional investigations, blood tests, imaging, or biopsies do you recommend and why?"

                    # ── Disclaimer ────────────────────────
                    st.markdown("""
<div class="mia-disclaimer">
    <div class="mia-disclaimer-icon">⚠️</div>
    <div>
        <strong>Educational Disclaimer:</strong> This AI-generated analysis is for
        <strong>educational and informational purposes only</strong>. It does <em>not</em> constitute
        a medical diagnosis, clinical opinion, or professional medical advice. Always consult a
        qualified licensed medical professional for any health concerns. The AI may make errors,
        hallucinate findings, or miss critical pathology. Never make clinical decisions based
        solely on this output.
    </div>
</div>
""", unsafe_allow_html=True)

                    # ── Save to history ────────────────────
                    if "image_analysis_history" not in st.session_state:
                        st.session_state["image_analysis_history"] = []

                    uploaded_file.seek(0)
                    img_b64 = base64.b64encode(uploaded_file.read()).decode()

                    st.session_state["image_analysis_history"].append({
                        "timestamp": now_str,
                        "filename": uploaded_file.name,
                        "image_type": image_type,
                        "category": cfg["category"],
                        "detail_level": detail_level,
                        "patient_context": context_block,
                        "quick_q": quick_q,
                        "result": result,
                        "result_snippet": result[:400] + "..." if len(result) > 400 else result,
                        "thumbnail_b64": img_b64,
                        "mime_type": mime_type,
                        "is_urgent": is_urgent,
                    })
                    # Save to database
                    try:
                        from database import save_image_analysis
                        save_image_analysis(
                            user_id=st.session_state.get("user", "guest"),
                            filename=uploaded_file.name,
                            image_type=image_type,
                            category=cfg["category"],
                            detail_level=detail_level,
                            patient_context=context_block,
                            analysis=result,
                            is_urgent=is_urgent
                        )
                    except Exception as e:
                        pass

                    # ── Download Options ──────────────────
                    st.markdown("""
<div style="margin:20px 0 10px; padding-bottom:10px; border-bottom:1px solid rgba(34,211,238,0.08);">
    <span style="color:#64748b; font-size:0.78rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase;">⬇️ Download Report</span>
</div>
""", unsafe_allow_html=True)
                    dl1, dl2 = st.columns(2)

                    report_txt = f"""
╔══════════════════════════════════════════════════════════════╗
║           MediAI — MEDICAL IMAGE ANALYSIS REPORT             ║
╚══════════════════════════════════════════════════════════════╝

Date & Time  : {now_str}
Image File   : {uploaded_file.name}
Image Type   : {image_type}
Category     : {cfg['category']}
Analysis Depth: {detail_level}

PATIENT CONTEXT:
{context_block}

{"PRIORITY QUESTION: " + quick_q if quick_q else ""}

══════════════════════════════════════════════════════════════
AI ANALYSIS RESULT
══════════════════════════════════════════════════════════════

{result}

══════════════════════════════════════════════════════════════
DISCLAIMER
══════════════════════════════════════════════════════════════
This AI-generated analysis is for EDUCATIONAL PURPOSES ONLY.
Generated by MediAI · Model: {actual_model}
"""
                    with dl1:
                        st.download_button(
                            label="📄 Download TXT Report",
                            data=report_txt.encode("utf-8"),
                            file_name=f"MediAI_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                            mime="text/plain",
                            key="mia_dl_txt",
                            use_container_width=True,
                        )

                    report_json = json.dumps({
                        "generated_at": now_str,
                        "image_file": uploaded_file.name,
                        "image_type": image_type,
                        "category": cfg["category"],
                        "detail_level": detail_level,
                        "patient_context": context_block,
                        "quick_question": quick_q,
                        "analysis": result,
                        "emergency_flags_detected": is_urgent,
                        "disclaimer": "Educational purposes only. Not a medical diagnosis.",
                        "generated_by": f"MediAI · {actual_model}",
                    }, indent=2, ensure_ascii=False)

                    with dl2:
                        st.download_button(
                            label="🗂️ Download JSON",
                            data=report_json.encode("utf-8"),
                            file_name=f"MediAI_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json",
                            key="mia_dl_json",
                            use_container_width=True,
                        )

                except Exception as e:
                    st.error(f"❌ Analysis failed: {e}")
                    with st.expander("Troubleshooting"):
                        st.markdown("""
**Common fixes:**

1. **Set your API key** in `.env`:
   ```
   GEMINI_API_KEY=your_actual_key_here
   ```

2. **Install the Gemini SDK:**
   ```bash
   pip install google-genai
   # OR
   pip install google-generativeai Pillow
   ```

3. **Image too large?** Try compressing below 5 MB.

4. **Get a free API key** at: https://aistudio.google.com/app/apikey
""")

    # ══════════════════════════════════════════════════════════
    #  BEAUTIFUL PERSISTENT MEDICAL CHAT
    # ══════════════════════════════════════════════════════════
    if st.session_state.get("mia_current_analysis"):
        from datetime import datetime as _dt
        import re as _re2

        if "mia_chat_history" not in st.session_state:
            st.session_state["mia_chat_history"] = []

        # Handle quick followup button presses
        if st.session_state.get("mia_quick_followup"):
            quick_follow = st.session_state.pop("mia_quick_followup")
            st.session_state["mia_chat_history"].append({
                "role": "user", "content": quick_follow, "time": _dt.now().strftime("%H:%M")
            })
            # Generate answer
            _saved_analysis = st.session_state.get("mia_current_analysis", "")
            _saved_type = st.session_state.get("mia_current_image_type", "Unknown")
            _image_bytes = st.session_state.get("mia_uploaded_image_bytes")
            _prompt = f"""You are a senior medical AI specialist continuing a clinical consultation.

Image Type: {_saved_type}
Previous Analysis Summary: {_saved_analysis[:2000]}

Patient Question: {quick_follow}

Respond in rich, detailed markdown. Use headers (##), bullet points, bold for key terms.
Be thorough, clinically accurate, patient-friendly, and compassionate.
Cover all relevant aspects: diagnosis, treatment, medications, diet, recovery, risks, prognosis, specialist referrals."""
            try:
                if _image_bytes:
                    _ans = _get_ollama_vision_reply(_image_bytes, _prompt, MASTER_SYSTEM_PROMPT)
                    if not _ans:
                        _ans = _get_gemini_vision_reply(_image_bytes, "image/jpeg", _prompt, MASTER_SYSTEM_PROMPT)
                else:
                    _ans = "Image context unavailable. Please re-upload and re-analyze."
            except Exception as _e:
                _ans = f"Unable to generate answer: {_e}"
            st.session_state["mia_chat_history"].append({
                "role": "assistant", "content": _ans, "time": _dt.now().strftime("%H:%M")
            })
            st.rerun()

        # ── Chat Interface ────────────────────────────────────
        st.markdown("""<div class="mia-chat-wrapper">""", unsafe_allow_html=True)

        # Chat header
        _saved_type_label = st.session_state.get("mia_current_image_type", "Medical Image")
        st.markdown(f"""
<div class="mia-chat-header">
    <div class="mia-chat-header-icon">🤖</div>
    <div class="mia-chat-header-text">
        <h3>MediAI Clinical Assistant</h3>
        <p>Context: {_saved_type_label} &nbsp;·&nbsp; Ask anything about your results</p>
    </div>
    <div class="mia-chat-status">
        <div class="mia-chat-status-dot"></div>
        AI Online
    </div>
</div>
""", unsafe_allow_html=True)

        # Render chat messages
        if st.session_state["mia_chat_history"]:
            msgs_html = '<div class="mia-chat-body">'
            for msg in st.session_state["mia_chat_history"]:
                role = msg["role"]
                content_raw = msg.get("content", "")
                msg_time = msg.get("time", "")

                # Style the content: convert markdown to HTML for AI messages
                if role == "assistant":
                    content_html = content_raw
                    # Bold
                    content_html = _re2.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', content_html)
                    # Headers
                    content_html = _re2.sub(r'\n## (.+)', r'<h2>\1</h2>', content_html)
                    content_html = _re2.sub(r'\n# (.+)', r'<h2>\1</h2>', content_html)
                    content_html = _re2.sub(r'\n### (.+)', r'<h3>\1</h3>', content_html)
                    # Bullets
                    content_html = _re2.sub(r'\n- (.+)', r'<br>› \1', content_html)
                    content_html = _re2.sub(r'\n• (.+)', r'<br>› \1', content_html)
                    # Newlines
                    content_html = content_html.replace('\n', '<br>')
                    avatar = "🤖"
                    name = "MediAI Clinical Assistant"
                    cls = "mia-msg-ai"
                else:
                    content_html = content_raw.replace('<', '&lt;').replace('>', '&gt;').replace('\n', '<br>')
                    avatar = "👤"
                    name = "You"
                    cls = "mia-msg-user"

                msgs_html += f"""
<div class="mia-msg {cls}">
    <div class="mia-msg-avatar">{avatar}</div>
    <div class="mia-msg-content">
        <div class="mia-msg-name">{name}</div>
        <div class="mia-msg-bubble">{content_html}</div>
        <div class="mia-msg-time">{msg_time}</div>
    </div>
</div>"""
            msgs_html += '</div>'
            st.markdown(msgs_html, unsafe_allow_html=True)
        else:
            st.markdown("""
<div class="mia-chat-body">
    <div style="text-align:center; padding:40px 20px; color:#334155;">
        <div style="font-size:3rem; margin-bottom:12px;">💬</div>
        <div style="font-size:1rem; font-weight:600; color:#64748b;">Start a conversation about your results</div>
        <div style="font-size:0.85rem; color:#475569; margin-top:6px;">Ask about diagnosis, treatment, medications, recovery, or anything else</div>
    </div>
</div>
""", unsafe_allow_html=True)

        # Suggested question pills
        st.markdown("""
<div class="mia-chat-suggestions">
    <span style="color:#475569; font-size:0.75rem; font-weight:600; align-self:center; margin-right:4px; white-space:nowrap;">Quick ask →</span>
    <span class="mia-suggest-pill" onclick="void(0)">🎯 What is my diagnosis?</span>
    <span class="mia-suggest-pill">💊 What medications?</span>
    <span class="mia-suggest-pill">📅 Recovery time?</span>
    <span class="mia-suggest-pill">⚠️ Warning signs?</span>
    <span class="mia-suggest-pill">🥗 Diet advice?</span>
    <span class="mia-suggest-pill">🏥 Which doctor?</span>
</div>
</div>
""", unsafe_allow_html=True)

        # Chat input
        chat_prompt = st.chat_input(
            "Ask about your results — diagnosis, treatment, medications, recovery, risks...",
            key="mia_followup_chat"
        )

        if chat_prompt:
            st.session_state["mia_chat_history"].append({
                "role": "user", "content": chat_prompt, "time": _dt.now().strftime("%H:%M")
            })

            saved_analysis = st.session_state.get("mia_current_analysis", "")
            saved_type = st.session_state.get("mia_current_image_type", "Unknown")
            image_bytes = st.session_state.get("mia_uploaded_image_bytes")

            followup_prompt = f"""You are a senior medical AI specialist continuing a clinical consultation.

Image Type: {saved_type}
Previous Analysis (summary): {saved_analysis[:2500]}

Patient Question: {chat_prompt}

RESPONSE INSTRUCTIONS:
- Use rich markdown formatting: ## headings, bold **key terms**, bullet lists
- Be thorough, detailed, and clinically accurate
- Always include: Explanation, Treatment options, Medications (educational), Diet/lifestyle, When to seek urgent care
- Be compassionate and patient-friendly
- End with an encouraging, supportive note
- Minimum 300 words for substantive questions"""

            with st.spinner("🤖 MediAI is thinking..."):
                try:
                    if image_bytes:
                        chat_answer = _get_ollama_vision_reply(
                            image_bytes=image_bytes,
                            prompt=followup_prompt,
                            system_prompt=MASTER_SYSTEM_PROMPT,
                        )
                        if not chat_answer:
                            chat_answer = _get_gemini_vision_reply(
                                image_bytes, "image/jpeg", followup_prompt, MASTER_SYSTEM_PROMPT,
                            )
                    else:
                        chat_answer = "⚠️ Image context unavailable. Please re-upload your image and run the analysis again."
                except Exception as e:
                    chat_answer = f"❌ Unable to generate answer: {e}"

            st.session_state["mia_chat_history"].append({
                "role": "assistant", "content": chat_answer, "time": _dt.now().strftime("%H:%M")
            })
            st.rerun()

        # Clear chat button
        if st.session_state["mia_chat_history"]:
            c1, c2 = st.columns([3, 1])
            with c2:
                if st.button("🗑️ Clear Chat", key="mia_clear_chat", use_container_width=True):
                    st.session_state["mia_chat_history"] = []
                    st.rerun()

    # ═══════════════════════════════════════════════════════
    #  ANALYSIS HISTORY
    # ═══════════════════════════════════════════════════════

    history = st.session_state.get("image_analysis_history", [])
    if history:
        st.markdown("---")
        st.markdown(
            f'<div style="color:#38bdf8; font-size:1.2rem; font-weight:800; margin-bottom:16px;">'
            f'📂 Session History <span style="color:#64748b; font-size:0.85rem; font-weight:400;">({len(history)} analysis)</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # ── Search History ─────────────────────────────────
        hist_search = st.text_input("🔍 Search history", placeholder="Search by type, file, or finding...", key="mia_hist_search", label_visibility="collapsed")

        filtered_hist = [
            h for h in reversed(history[-20:])
            if not hist_search or (
                hist_search.lower() in h.get("image_type", "").lower() or
                hist_search.lower() in h.get("filename", "").lower() or
                hist_search.lower() in h.get("result", "").lower()
            )
        ]

        for i, entry in enumerate(filtered_hist):
            urgent_badge = (
                '<span style="background:#ef4444; color:#fff; font-size:0.7rem; padding:2px 8px; '
                'border-radius:10px; margin-left:8px; font-weight:700;">⚠️ URGENT</span>'
                if entry.get("is_urgent") else ""
            )
            with st.expander(
                f"{entry.get('image_type','?')} — {entry.get('filename','?')} — {entry.get('timestamp','?')}",
                expanded=False,
            ):
                h_col1, h_col2 = st.columns([1, 2])
                with h_col1:
                    if entry.get("thumbnail_b64") and entry.get("mime_type"):
                        try:
                            st.image(
                                f"data:{entry['mime_type']};base64,{entry['thumbnail_b64']}",
                                use_column_width=True,
                            )
                        except Exception:
                            pass
                with h_col2:
                    st.markdown(
                        f"**Type:** {entry.get('image_type')} {urgent_badge}  \n"
                        f"**Category:** {entry.get('category')}  \n"
                        f"**Depth:** {entry.get('detail_level')}  \n"
                        f"**Context:** {entry.get('patient_context','—')[:150]}",
                        unsafe_allow_html=True,
                    )

                st.markdown("**📋 Analysis:**")
                st.markdown(entry.get("result", "No result stored."))

                # Re-download
                re_report = f"MediAI Analysis — {entry['timestamp']}\n{'='*50}\n{entry.get('result','')}"
                st.download_button(
                    "⬇️ Re-download this report",
                    data=re_report.encode("utf-8"),
                    file_name=f"MediAI_{entry['timestamp'][:10]}.txt",
                    mime="text/plain",
                    key=f"mia_redl_{i}",
                )

        col_clear, col_export = st.columns(2)
        with col_clear:
            if st.button("🗑️ Clear All History", key="mia_clear_hist", use_container_width=True):
                st.session_state["image_analysis_history"] = []
                st.rerun()
        with col_export:
            if st.button("📦 Export Full History as JSON", key="mia_export_hist", use_container_width=True):
                export_data = []
                for h in history:
                    h_copy = {k: v for k, v in h.items() if k != "thumbnail_b64"}
                    export_data.append(h_copy)
                st.download_button(
                    label="⬇️ Download history.json",
                    data=json.dumps(export_data, indent=2, ensure_ascii=False).encode("utf-8"),
                    file_name=f"MediAI_History_{datetime.now().strftime('%Y%m%d')}.json",
                    mime="application/json",
                    key="mia_export_dl",
                )

    # ── Footer ─────────────────────────────────────────────
    st.markdown("""
<div style="
    text-align:center; margin-top:40px; padding:20px;
    color:#334155; font-size:0.8rem;
    border-top: 1px solid rgba(99,179,237,0.1);
">
    🔬 MediAI Medical Image Analyzer • Powered by Multi-Model Medical AI (Ollama + Gemini) •
    Educational Use Only — Not a Diagnostic Tool<br>
    <span style="color:#475569;">Supports: Radiology • Cardiology • Dermatology • Pathology •
    Ophthalmology • Dentistry • Pharmacology • Integrative Medicine & more</span>
</div>
""", unsafe_allow_html=True)