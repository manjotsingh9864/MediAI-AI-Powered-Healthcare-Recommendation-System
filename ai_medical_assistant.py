import ollama
import re

# ===================== MEDICAL RISK ENGINE =====================

HIGH_RISK_DISEASES = {
    "Heart attack",
    "Pneumonia",
    "Tuberculosis",
    "Hepatitis B",
    "Hepatitis C",
    "Paralysis (brain hemorrhage)",
    "Typhoid",
    "Dengue",
    "Malaria"
}

SPECIALIST_MAPPING = {
    "Heart attack": "Cardiologist",
    "Hypertension ": "Cardiologist",
    "Bronchial Asthma": "Pulmonologist",
    "Pneumonia": "Pulmonologist",
    "Tuberculosis": "Pulmonologist",
    "Diabetes ": "Endocrinologist",
    "Hypothyroidism": "Endocrinologist",
    "Hyperthyroidism": "Endocrinologist",
    "Migraine": "Neurologist",
    "Paralysis (brain hemorrhage)": "Neurologist",
    "GERD": "Gastroenterologist",
    "Peptic ulcer diseae": "Gastroenterologist",
    "Jaundice": "Hepatologist",
    "Hepatitis B": "Hepatologist",
    "Hepatitis C": "Hepatologist",
    "Hepatitis E": "Hepatologist",
    "Psoriasis": "Dermatologist",
    "Acne": "Dermatologist",
    "Arthritis": "Orthopedic Specialist",
    "Cervical spondylosis": "Orthopedic Specialist"
}


def detect_risk_level(disease, confidence):

    confidence_percent = confidence * 100

    if disease in HIGH_RISK_DISEASES:

        if confidence_percent >= 80:
            return "HIGH"

        return "MODERATE"

    if confidence_percent >= 85:
        return "MODERATE"

    return "LOW"


def get_specialist(disease):
    return SPECIALIST_MAPPING.get(disease, "General Physician")


# ===================== CLEAN MARKDOWN FORMATTER =====================

def beautify_medical_response(content):

    replacements = {
        "## Why This Disease Was Predicted": "## 🧠 Why This Disease Was Predicted",
        "## Symptom Relationship Analysis": "## 🔬 Symptom Relationship Analysis",
        "## Medical Reasoning": "## 🏥 Medical Reasoning",
        "## Clinical Risk Level": "## 🚨 Clinical Risk Level",
        "## Emergency Warning": "## ⚠️ Emergency Warning",
        "## Recommended Specialist": "## 👨‍⚕️ Recommended Specialist",
        "## Why This Specialist Is Recommended": "## 📋 Why This Specialist Is Recommended",
        "## Recommended Precautions": "## 🛡️ Recommended Precautions",
        "## Recommended Medications": "## 💊 Recommended Medications",
        "## Diet Recommendations": "## 🥗 Diet Recommendations",
        "## Lifestyle & Exercise Advice": "## 🏃 Lifestyle & Exercise Advice",
        "## Recommended Medical Tests": "## 🧪 Recommended Medical Tests",
        "## Estimated Recovery Timeline": "## ⏳ Estimated Recovery Timeline",
        "## Important Medical Advice": "## 📌 Important Medical Advice"
    }

    for old, new in replacements.items():
        content = content.replace(old, new)

    # ===================== ENTERPRISE SECTION STYLING =====================

    styled_sections = {
        "## 🧠 Why This Disease Was Predicted": "#8b5cf6",
        "## 🔬 Symptom Relationship Analysis": "#06b6d4",
        "## 🏥 Medical Reasoning": "#0ea5e9",
        "## 🚨 Clinical Risk Level": "#ef4444",
        "## ⚠️ Emergency Warning": "#f59e0b",
        "## 👨‍⚕️ Recommended Specialist": "#10b981",
        "## 🛡️ Recommended Precautions": "#14b8a6",
        "## 💊 Recommended Medications": "#ec4899",
        "## 🥗 Diet Recommendations": "#22c55e",
        "## 🏃 Lifestyle & Exercise Advice": "#3b82f6",
        "## 🧪 Recommended Medical Tests": "#6366f1",
        "## ⏳ Estimated Recovery Timeline": "#f97316",
        "## 📌 Important Medical Advice": "#f43f5e",
        "## Executive Medical Summary": "#2563eb",
        "## Possible Alternative Diseases": "#9333ea"
    }

    for section, color in styled_sections.items():

        styled_header = f"""
<div style='margin-top:2em;margin-bottom:1em;'>

<div style='
background:linear-gradient(135deg,{color},#1e293b);
padding:1em 1.2em;
border-radius:16px;
box-shadow:0 8px 20px rgba(0,0,0,0.25);
border-left:6px solid white;'>

<h2 style='
margin:0;
color:white;
font-size:1.5rem;
font-weight:700;'>
{section.replace('## ', '')}
</h2>

</div>

</div>
"""

        content = content.replace(section, styled_header)

    content = re.sub(r'\n{3,}', '\n\n', content)

    # ===================== BEAUTIFUL BULLET STYLING =====================

    content = content.replace(
        "- ",
        "• "
    )

    # ===================== HIGHLIGHT IMPORTANT TERMS =====================

    important_terms = {
        "heart attack": "❤️ Heart Attack",
        "doctor consultation": "👨‍⚕️ Doctor Consultation",
        "emergency": "🚨 Emergency",
        "hospital": "🏥 Hospital",
        "high risk": "🔴 High Risk",
        "moderate risk": "🟠 Moderate Risk",
        "low risk": "🟢 Low Risk"
    }

    for old, new in important_terms.items():
        content = re.sub(old, new, content, flags=re.IGNORECASE)

    return content

# ===================== INDUSTRIAL AI MEDICAL ASSISTANT =====================

def generate_deep_ai_analysis(
    disease,
    symptoms,
    confidence,
    category,
    patient_age,
    patient_gender,
    medical_history
):

    symptom_text = ", ".join(symptoms)

    history_text = (
        ", ".join(medical_history)
        if medical_history
        else "No major medical history provided"
    )

    risk_level = detect_risk_level(disease, confidence)
    specialist = get_specialist(disease)

    prompt = f"""
You are an advanced enterprise healthcare AI assistant.

Analyze this patient case professionally and medically.

================= PATIENT CASE =================

Predicted Disease:
{disease}

Prediction Confidence:
{confidence:.2f}

Symptoms:
{symptom_text}

Clinical Category:
{category}

Detected Risk Level:
{risk_level}

Recommended Specialist:
{specialist}

Patient Age:
{patient_age}

Patient Gender:
{patient_gender}

Medical History:
{history_text}

==================================================

Generate the response in the following STRICT professional structure:

## Executive Medical Summary
- Give a short professional clinical overview
- Mention whether the case appears mild, moderate, or serious
- Mention if medical consultation is strongly advised

## Why This Disease Was Predicted
- Explain symptom-to-disease relationship deeply
- Explain why symptoms match this disease clinically
- Mention strongest contributing symptoms
- Mention weaker contributing symptoms

## Possible Alternative Diseases
- Mention 2-4 diseases with similar symptom overlap
- Explain briefly why they are less likely

## Symptom Relationship Analysis
- Explain each important symptom individually
- Explain how symptoms are medically connected
- Explain symptom severity impact

## Medical Reasoning
- Explain clinical reasoning professionally
- Explain how the AI reached the prediction
- Mention why this disease has higher probability

## Clinical Risk Level
- Clearly state LOW / MODERATE / HIGH
- Explain why the risk level was assigned
- Mention complications if ignored

## Emergency Warning
- Mention red-flag symptoms requiring immediate care
- Tell user when to urgently visit hospital
- If condition is dangerous, strongly recommend doctor consultation

## Recommended Specialist
- Mention the best specialist doctor
- Explain why this specialist is recommended

## Recommended Precautions
- Provide practical medical precautions
- Mention what patient should avoid
- Mention home-care guidance

## Recommended Medications
- Suggest only general safe medication categories
- Never prescribe dangerous medication
- Mention consultation before medicine usage

## Diet Recommendations
- Mention foods to eat
- Mention foods to avoid
- Mention hydration and nutrition guidance

## Lifestyle & Exercise Advice
- Mention recovery lifestyle improvements
- Mention exercise guidance if appropriate
- Mention sleep and stress management advice

## Recommended Medical Tests
- Mention useful medical tests for confirmation
- Mention when medical testing becomes important

## Estimated Recovery Timeline
- Give realistic estimated recovery period
- Mention factors affecting recovery speed

## Important Medical Advice
- Add final professional healthcare disclaimer
- Strongly encourage doctor consultation for severe symptoms

Rules:
- Use markdown formatting
- Use professional healthcare language
- Keep the response structured and readable
- Use bullet points where needed
- Do not guarantee diagnosis
- Do not generate dangerous medical claims
- Recommend professional consultation for severe symptoms
- Keep tone clinical and professional
- Avoid unnecessary repetition
- Make the analysis realistic and medically intelligent
- Mention emergency consultation if risk is high
- Recommend proper specialist based on disease category
- Mention possible alternative diseases briefly if symptoms overlap
- Explain why this disease is more likely than alternatives
- Keep explanations medically logical and symptom-focused
- Mention if symptoms may require urgent medical attention
- Provide concise and realistic medication suggestions only
- Mention lifestyle improvements clearly
- Keep formatting visually clean
- Make the report deeply detailed and medically informative
- Make the response visually clean and easy to read
- Use short professional paragraphs
- Use bullet points frequently
- Mention confidence in reasoning naturally
- Explain symptom relationships deeply
- Make recommendations practical and realistic
- Make the output feel like an enterprise medical AI report
- Avoid robotic repetitive text
- Add clear professional healthcare tone
"""

    try:

        response = ollama.chat(
            model="llama3",
            options={
                "temperature": 0.3,
                "num_predict": 650,
                "top_p": 0.9
            },
            messages=[
                {
                    "role": "system",
                    "content": """
You are an advanced enterprise healthcare AI assistant.
Provide medically responsible, structured,
professional, realistic healthcare analysis.
Never guarantee diagnosis.
Keep responses clinically professional.
Avoid hallucinations and unsafe medical claims.
"""
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        content = response["message"]["content"]
        content = beautify_medical_response(content)

        # ===================== ENTERPRISE RESPONSE STYLING =====================

        content = content.replace(
            "HIGH",
            "🔴 HIGH"
        )

        content = content.replace(
            "MODERATE",
            "🟠 MODERATE"
        )

        content = content.replace(
            "LOW",
            "🟢 LOW"
        )

        content = content.replace(
            "General Physician",
            "👨‍⚕️ General Physician"
        )

        # Add cleaner spacing
        content = re.sub(r'\n\s*\n\s*\n+', '\n\n', content)

        content = content.replace("###", "##")
        content = re.sub(r'\n{3,}', '\n\n', content)

        # ===================== PROFESSIONAL AI HEADER =====================

        content = f"""
<div style='
background: linear-gradient(135deg,#0f172a,#1e293b);
padding:1.6em;
border-radius:20px;
margin-bottom:1.5em;
border:1px solid rgba(255,255,255,0.08);
box-shadow:0 8px 25px rgba(0,0,0,0.25);'>

<h1 style='
color:white;
margin:0;
font-size:2rem;'>
🧠 Enterprise AI Medical Analysis
</h1>

<p style='
color:#cbd5e1;
margin-top:0.9em;
font-size:1.02rem;
line-height:1.8;'>
This enterprise healthcare intelligence engine combines
advanced symptom analysis, AI clinical reasoning,
risk-level assessment, disease probability modeling,
and specialist recommendation systems to generate
deep medical insights and structured healthcare guidance.
</p>

</div>

{content}

<div style='
margin-top:2em;
padding:1.3em;
border-radius:18px;
background:linear-gradient(135deg,#111827,#1f2937);
border:1px solid rgba(255,255,255,0.08);
box-shadow:0 8px 20px rgba(0,0,0,0.25);'>

<h3 style='margin-top:0;color:white;'>
📊 AI Healthcare Intelligence Summary
</h3>

<ul style='color:#d1d5db;line-height:2;'>
<li>🧠 AI-Powered Clinical Reasoning Enabled</li>
<li>📈 Multi-Factor Disease Assessment Completed</li>
<li>⚕️ Medical Risk Evaluation Performed</li>
<li>🏥 Specialist Recommendation System Active</li>
<li>💊 Treatment Guidance & Recovery Analysis Included</li>
</ul>

</div>
"""

        # ===================== PREMIUM CARD CONTAINERS =====================

        content = f"""
<div style='
background:linear-gradient(135deg,rgba(15,23,42,0.98),rgba(30,41,59,0.98));
padding:2em;
border-radius:24px;
box-shadow:0 12px 30px rgba(0,0,0,0.35);
border:1px solid rgba(255,255,255,0.08);'>

{content}

</div>
"""

        return content

    except Exception as e:

        return f"""
## ❌ AI Medical Analysis Unavailable

The enterprise medical AI assistant could not generate the advanced analysis.

### 🔍 Possible Causes
- Ollama server is not running
- llama3 model is unavailable
- Local AI engine connection issue
- System memory overload

### ⚠️ Technical Error
{str(e)}

### ✅ Recommended Solution
Run:

```bash
ollama serve
```

Then restart the Streamlit application.
"""