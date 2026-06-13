# from auth import render_login
# TOP of app.py, replace everything related to login with:
import streamlit as st
from auth import render_login, is_logged_in, render_navbar, render_logout_button
from database import DB_PATH, get_predictions, init_db

st.set_page_config(
    page_title="AI Medical Recommendation System",
    page_icon="🩺",
    layout="wide",
)

init_db()

if not is_logged_in():
    render_login()
    st.stop()


from visualizations import render_visualizations
def draw_confidence_gauge(confidence, save_path):
    fig, ax = plt.subplots(figsize=(3,3), subplot_kw=dict(aspect="equal"))
    sizes = [float(confidence), max(0.0, 1.0 - float(confidence))]
    colors = ["#10B981", "#E5E7EB"]
    wedges, _ = ax.pie(sizes, colors=colors, startangle=90, wedgeprops=dict(width=0.4, edgecolor='white'))
    ax.text(0, 0, f"{confidence:.0%}", ha='center', va='center', fontsize=18, weight='bold')
    plt.tight_layout()
    fig.savefig(save_path, bbox_inches="tight", transparent=True)
    plt.close(fig)
import streamlit as st
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
import base64
TMP_DIR = os.path.join("temp_uploads")
os.makedirs(TMP_DIR, exist_ok=True)
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx
from pyvis.network import Network
from fpdf import FPDF
import textwrap
import tempfile
import json
from datetime import datetime
import joblib
from about_us import render_about_us
from ai_voice_doctor import render_ai_doctor_tab
from medical_image_analyzer import render_medical_image_analyzer
from agentic_medical_chatbot import render_agentic_chatbot
os.makedirs("data", exist_ok=True)

# Helper function to convert image to base64
def get_image_base64(image_path):
    """Convert image to base64 for embedding in HTML"""
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except FileNotFoundError:
        st.warning(f"Image file '{image_path}' not found in the current directory.")
        return ""
    except Exception as e:
        st.warning(f"Error loading image: {e}")
        return ""

# SHAP for explainability (optional)
try:
    import shap
    SHAP_OK = True
except Exception:
    SHAP_OK = False

# --- Google Gemini / GenAI initialization (robust) ---

GENAI_CLIENT = None
GENAI_MODEL = None
GENAI_OLD = None
try:
    from google import genai as genai_new
    client = genai_new.Client(api_key=API_KEY)
    try:
        for m in client.models.list():
            if "generateContent" in getattr(m, "supported_actions", []):
                GENAI_CLIENT = client
                GENAI_MODEL = m.name
                break
    except Exception:
        for cand in ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"]:
            try:
                _ = client.models.generate_content(model=cand, contents="Hello")
                GENAI_CLIENT = client
                GENAI_MODEL = cand
                break
            except Exception:
                continue
except Exception:
    GENAI_CLIENT = None
if GENAI_CLIENT is None:
    try:
        import google.generativeai as genai_old
        genai_old.configure(api_key=API_KEY)
        for cand in ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]:
            try:
                _ = genai_old.GenerativeModel(cand)
                GENAI_OLD = genai_old
                GENAI_MODEL = cand
                break
            except Exception:
                continue
    except Exception:
        GENAI_OLD = None

def generate_gemini_reply(prompt: str, max_output_tokens: int = 512):
    if GENAI_CLIENT:
        resp = GENAI_CLIENT.models.generate_content(model=GENAI_MODEL, contents=prompt, max_output_tokens=max_output_tokens)
        return resp.text
    elif GENAI_OLD:
        mdl = GENAI_OLD.GenerativeModel(GENAI_MODEL)
        resp = mdl.generate_content(prompt)
        return resp.text
    else:
        raise RuntimeError("No Google GenAI client available. Install 'google-genai' or 'google-generativeai' and set GEMINI_API_KEY.")


# sklearn imports with graceful fallback
try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.model_selection import train_test_split
    SKLEARN_OK = True
except Exception:
    SKLEARN_OK = False

from utils.common import (
    load_data, load_model, build_symptom_dict, get_label_decoder,
    fetch_recommendations, topk_predictions
)

# ---------------- AUTH GATE ----------------
# if not st.session_state.logged_in:
#     render_login()
#     st.stop()
# Inject dark-mode professional CSS with blue-purple gradient buttons
st.markdown("""
<style>
html, body, [data-testid="stAppViewContainer"], .main {
    padding-top: 0 !important;
    margin-top: 0 !important;
}
header[data-testid="stHeader"] {
    height: 0 !important;
    min-height: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
}
body, .stApp { background-color: #0f172a; color: #f1f5f9; }
/* Remove white border/margin around main content */
.block-container {
    padding: 1rem 2rem;
    border: none !important;
    background-color: transparent !important;
    box-shadow: none !important;
}
.stApp {
    background-color: #0f172a !important;
}
.report-card {
    background: linear-gradient(135deg, #1e293b, #334155);
    padding: 8px 12px;
    border-radius: 8px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.5);
    text-align: center;
    margin: 4px;
}
.report-card h4 { font-size: 0.8rem; color: #94a3b8; margin: 0; }
.report-card h2 { font-size: 1.2rem; color: #f8fafc; margin: 4px 0; }
.small-muted { color: #64748b; font-size: 0.7rem; }
/* Sidebar: keep light bluish gradient for contrast */
[data-testid="stSidebar"] {
    background: linear-gradient(135deg, #e0f2ff, #bae6fd, #7dd3fc);
    color: #0f172a !important;
    backdrop-filter: blur(10px);
    border-radius: 20px;
    padding: 15px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    border: 1px solid rgba(180, 200, 255, 0.18);
}
[data-testid="stSidebar"] .sidebar-content {
    padding: 10px;
    color: #0f172a !important;
}
.stSelectbox, .stTextInput, .stNumberInput, .stTextArea {
    background-color: #334155 !important;
    color: #f1f5f9 !important;
    border: 1px solid #475569 !important;
    border-radius: 6px;
}
/* Dark blue to deep purple gradient for ALL buttons, including sidebar navigation and main page */
.stButton>button, .sidebar-nav-btn, button, input[type="button"], input[type="submit"] {
    background: linear-gradient(135deg, #1e3a8a 0%, #9333ea 100%) !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
    border: none !important;
    box-shadow: 0 1px 4px rgba(30,58,138,0.16);
    transition: background 0.2s, box-shadow 0.2s;
    font-size: 1rem !important;
}
.stButton>button:hover, .sidebar-nav-btn:hover, button:hover, input[type="button"]:hover, input[type="submit"]:hover {
    background: linear-gradient(135deg, #2563eb 0%, #a855f7 100%) !important;
    color: #ffffff !important;
    box-shadow: 0 4px 12px rgba(37,99,235,0.19);
}
</style>
""", unsafe_allow_html=True)

# Hide Streamlit default top header bar
st.markdown("""
<style>
/* Hide Streamlit default top header bar */
header[data-testid="stHeader"] {
    /* display: none; */
}
</style>
""", unsafe_allow_html=True)


# ---------------- Load Data & Model ----------------

description, precautions, medications, diets, workout, training, symptoms_df, severity = load_data()
base_model = load_model()
decode_label = get_label_decoder(base_model)
symptoms_dict = build_symptom_dict(training)
all_symptoms = list(symptoms_dict.keys())

# ------------- Build Weighted Vector (move up; used in Home & elsewhere) -------------
def build_weighted_vector(selected, severity_map):
    vec = np.zeros(len(symptoms_dict))
    for s in selected:
        idx = symptoms_dict.get(s)
        if idx is None:
            continue
        weight = severity_map.get(s, 1.0)
        vec[idx] = weight
    return vec



# ----------- Admin-only retrain section -----------
if st.session_state.get("role") == "admin" and SKLEARN_OK:
    st.sidebar.markdown("---")
    st.sidebar.subheader("👩‍🔬 Admin: Retrain Model")
    st.sidebar.caption("Upload CSV with same feature layout; last column is label.")
    up = st.sidebar.file_uploader("Training CSV", type=["csv"], key="admin_csv")
    if up is not None:
        import io
        df_new = pd.read_csv(up)
        if df_new.shape[1] >= 2:
            try:
                from sklearn.linear_model import LogisticRegression
                from sklearn.preprocessing import LabelEncoder
                Xn = df_new.iloc[:, :-1].values
                yn_raw = df_new.iloc[:, -1].values
                le = LabelEncoder()
                yn = le.fit_transform(yn_raw)
                model_new = LogisticRegression(max_iter=600)
                model_new.fit(Xn, yn)
                # Save to disk and set as active
                os.makedirs("models", exist_ok=True)
                model_path = os.path.join("models", "custom_model.pkl")
                joblib.dump({"model": model_new, "classes_": le.classes_}, model_path)
                st.session_state["custom_model"] = model_new
                st.session_state["custom_decoder"] = lambda idx: le.inverse_transform([idx])[0]
                st.success("New model trained and activated for this session.")
            except Exception as e:
                st.error(f"Retraining failed: {e}")
        else:
            st.error("CSV must have at least 2 columns (features + label).")

# Sidebar navigation button style (override for sidebar-nav-btn, dark gradient)
st.sidebar.markdown("""
<style>
.sidebar-nav-btn {
    width: 98%;
    margin-bottom: 6px !important;
    background: linear-gradient(135deg, #1e3a8a 0%, #9333ea 100%) !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
    border: none !important;
    box-shadow: 0 1px 4px rgba(30,58,138,0.16);
    transition: background 0.2s, box-shadow 0.2s;
    font-size: 1rem !important;
}
.sidebar-nav-btn:hover {
    background: linear-gradient(135deg, #2563eb 0%, #a855f7 100%) !important;
    color: #ffffff !important;
    box-shadow: 0 4px 12px rgba(37,99,235,0.19);
}
</style>
""", unsafe_allow_html=True)

# Updated sidebar menu container with visually enclosed buttons and heading
sidebar_nav_items = [
    {"label": "🏠 Dashboard", "tab_idx": 0, "key": "sidebar_nav_home"},
    {"label": "🔎 Symptom Checker", "tab_idx": 7, "key": "sidebar_nav_symptom"},
    {"label": "🧬 Explore Diseases", "tab_idx": 1, "key": "sidebar_nav_disease"},
    {"label": "📊 Visual Insights", "tab_idx": 2, "key": "sidebar_nav_viz"},
    {"label": "🤖 Ask AI", "tab_idx": 4, "key": "sidebar_nav_ai"},
    {"label": "🏥👨‍⚕️ Find Hospitals & Doctors", "tab_idx": 8, "key": "sidebar_nav_hospital_reco"},
    {"label": "🩺 AI Voice Doctor", "tab_idx": 9, "key": "sidebar_nav_ai_voice"},
    {"label": "🔬 Medical Image Analyzer", "tab_idx": 10, "key": "sidebar_nav_image"},
    {"label": "🛡️ Admin Panel", "tab_idx": 11, "key": "sidebar_nav_admin"},
    {"label": "📁 My Reports", "tab_idx": 3, "key": "sidebar_nav_reports"},
    {"label": "📜 All Users Data", "tab_idx": 5, "key": "sidebar_nav_allusers"},
    {"label": "ℹ️ About This App", "tab_idx": 6, "key": "sidebar_nav_about"},
]
from hospital_recommendation import render_hospital_recommendation, load_hospital_data
if "sidebar_selected_tab" not in st.session_state:
    st.session_state["sidebar_selected_tab"] = 0

## Redesigned Sidebar menu container (creative, vibrant blue gradient, inner shadow, glow, hover, etc.)
st.sidebar.markdown("""
<style>
.sidebar-health-menu-container {
    background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 55%, #7dd3fc 100%);
    border-radius: 18px;
    padding: 22px 16px 18px 16px;
    box-shadow: 0 8px 28px rgba(0,0,0,0.18);
    margin-bottom: 20px;
    display: flex;
    flex-direction: column;
    align-items: stretch;
}
.sidebar-health-menu-heading {
    background: linear-gradient(135deg, #38bdf8, #0ea5e9, #3b82f6);
    color: #fff;
    font-weight: 900;
    font-size: 1.48rem;
    text-align: center;
    margin-bottom: 18px;
    letter-spacing: 0.02em;
    border-radius: 14px;
    padding: 12px 0;
    cursor: pointer;
    user-select: none;
    box-shadow: 0 2px 8px 0 rgba(59,130,246,0.18), 0 1.5px 0.5px 0 rgba(14,165,233,0.09);
    text-shadow: 0 2px 4px rgba(0,0,0,0.25);
    transition: all 0.25s cubic-bezier(0.4,0.2,0.2,1);
    position: relative;
    overflow: hidden;
}
.sidebar-health-menu-heading:hover {
    transform: scale(1.03);
    filter: brightness(1.06) drop-shadow(0 0 8px #38bdf8aa);
}
.sidebar-health-menu-heading span {
    font-size: 1.6em;
    margin-right: 0.15em;
    vertical-align: middle;
    filter: drop-shadow(0 1px 2px #0ea5e9aa);
}
.sidebar-health-menu-btns {
    display: flex;
    flex-direction: column;
    gap: 12px;
}
</style>
<div class="sidebar-health-menu-container">
  <div class="sidebar-health-menu-heading">
    <span>🏥</span> Health Center Menu
  </div>
  <div class="sidebar-health-menu-btns">
""", unsafe_allow_html=True)

## Render all sidebar buttons inside this container, visually enclosed
for nav in sidebar_nav_items:
    if st.sidebar.button(
        nav["label"],
        key=nav["key"],
        help=f"Go to {nav['label']}",
        use_container_width=True,
    ):
        st.session_state["sidebar_selected_tab"] = nav["tab_idx"]

# Sidebar menu container close
st.sidebar.markdown("""
  </div>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("---")
st.sidebar.info("**Disclaimer:** Educational use only — not medical advice.")

cache_decorator = getattr(st, "cache_resource", getattr(st, "cache", lambda f: f))

@cache_decorator
def train_helper_models(training_df):
    helpers = {}

    # First try loading REAL trained models from models folder
    model_paths = {
        'rf': 'models/rf.pkl',
        'lr': 'models/lr.pkl',
        'dt': 'models/dt.pkl',
        'nb': 'models/nb.pkl',
        'knn': 'models/knn.pkl',
        'xgb': 'models/xgb.pkl'
    }

    for key, path in model_paths.items():
        try:
            if os.path.exists(path):
                helpers[key] = joblib.load(path)
        except Exception:
            pass

    # If models already loaded successfully, return them
    if len(helpers) >= 4:
        return helpers

    # Fallback training if some models missing
    if training_df is None or training_df.empty or not SKLEARN_OK:
        return helpers

    X = training_df.iloc[:, :-1].values
    y = training_df.iloc[:, -1].values

    try:
        X_train, X_val, y_train, y_val = train_test_split(
            X, y,
            test_size=0.2,
            random_state=42,
            stratify=y
        )
    except Exception:
        X_train, y_train = X, y
        X_val, y_val = X, y

    # Random Forest
    if 'rf' not in helpers:
        try:
            rf = RandomForestClassifier(
                n_estimators=150,
                random_state=42,
                n_jobs=1
            )
            rf.fit(X_train, y_train)
            helpers['rf'] = rf
        except Exception:
            pass

    # Logistic Regression
    if 'lr' not in helpers:
        try:
            lr = LogisticRegression(max_iter=600)
            lr.fit(X_train, y_train)
            helpers['lr'] = lr
        except Exception:
            pass

    # Decision Tree
    if 'dt' not in helpers:
        try:
            from sklearn.tree import DecisionTreeClassifier
            dt = DecisionTreeClassifier(random_state=42)
            dt.fit(X_train, y_train)
            helpers['dt'] = dt
        except Exception:
            pass

    # Naive Bayes
    if 'nb' not in helpers:
        try:
            from sklearn.naive_bayes import MultinomialNB
            nb = MultinomialNB()
            nb.fit(X_train, y_train)
            helpers['nb'] = nb
        except Exception:
            pass

    # KNN
    if 'knn' not in helpers:
        try:
            from sklearn.neighbors import KNeighborsClassifier
            knn = KNeighborsClassifier(n_neighbors=5)
            knn.fit(X_train, y_train)
            helpers['knn'] = knn
        except Exception:
            pass

    # Gradient Boosting / XGBoost style
    if 'xgb' not in helpers:
        try:
            from sklearn.ensemble import GradientBoostingClassifier
            xgb = GradientBoostingClassifier(random_state=42)
            xgb.fit(X_train, y_train)
            helpers['xgb'] = xgb
        except Exception:
            pass

    return helpers

helpers = train_helper_models(training)

## Remove tabs, use sidebar_selected_tab only.
# Ensure session state variable exists for sidebar navigation
if "sidebar_selected_tab" not in st.session_state:
    st.session_state["sidebar_selected_tab"] = 0

## ----------- MAIN PAGE RENDERING: use sidebar_selected_tab only -----------
if st.session_state["sidebar_selected_tab"] == 0:
    # Home page: Welcome, introduction, project overview, banner, features
    
    # Load images as base64
    manjot_image_base64 = get_image_base64("manjot.png")
    s_image_base64 = get_image_base64("s.png")
    
    st.markdown("""
    <style>
    .hero-section {
        position: relative;
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
        border-radius: 24px;
        padding: 0;
        margin-bottom: 40px;
        overflow: hidden;
        box-shadow: 0 20px 60px rgba(16,185,129,0.25), 0 0 100px rgba(59,130,246,0.15);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .hero-background {
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-image: url('data:image/png;base64,""" + s_image_base64 + """');
        background-size: cover;
        background-position: center;
        opacity: 0.15;
        filter: blur(2px);
        animation: subtleZoom 20s ease-in-out infinite alternate;
    }
    @keyframes subtleZoom {
        0% { transform: scale(1); }
        100% { transform: scale(1.1); }
    }
    .hero-overlay {
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: radial-gradient(circle at 30% 50%, rgba(16,185,129,0.2) 0%, rgba(59,130,246,0.2) 50%, rgba(147,51,234,0.2) 100%);
        animation: colorShift 15s ease-in-out infinite;
    }
    @keyframes colorShift {
        0%, 100% { opacity: 0.7; }
        50% { opacity: 0.9; }
    }
    .hero-content {
        position: relative;
        z-index: 10;
        padding: 60px 40px;
        text-align: center;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .hero-image-container {
        position: relative;
        display: inline-block;
        margin-bottom: 30px;
        animation: heroFloat 4s ease-in-out infinite;
    }
    @keyframes heroFloat {
        0%, 100% { transform: translateY(0px) rotate(0deg); }
        25% { transform: translateY(-15px) rotate(2deg); }
        50% { transform: translateY(-8px) rotate(0deg); }
        75% { transform: translateY(-15px) rotate(-2deg); }
    }
    .hero-image-wrapper {
        position: relative;
        width: 250px;
        height: 250px;
        margin: 0 auto;
    }
    .hero-image {
        width: 100%;
        height: 100%;
        border-radius: 50%;
        object-fit: cover;
        border: 5px solid rgba(255,255,255,0.2);
        box-shadow: 
            0 0 40px rgba(16,185,129,0.6),
            0 0 80px rgba(59,130,246,0.4),
            0 0 120px rgba(147,51,234,0.3),
            inset 0 0 20px rgba(255,255,255,0.1);
        animation: imagePulse 3s ease-in-out infinite;
    }
    @keyframes imagePulse {
        0%, 100% { 
            box-shadow: 
                0 0 40px rgba(16,185,129,0.6),
                0 0 80px rgba(59,130,246,0.4),
                0 0 120px rgba(147,51,234,0.3),
                inset 0 0 20px rgba(255,255,255,0.1);
        }
        50% { 
            box-shadow: 
                0 0 60px rgba(16,185,129,0.8),
                0 0 100px rgba(59,130,246,0.6),
                0 0 140px rgba(147,51,234,0.5),
                inset 0 0 30px rgba(255,255,255,0.2);
        }
    }
    .hero-glow-ring {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 260px;
        height: 260px;
        border-radius: 50%;
        border: 3px solid transparent;
        background: linear-gradient(45deg, #10B981, #3B82F6, #9333EA, #10B981) border-box;
        -webkit-mask: linear-gradient(#fff 0 0) padding-box, linear-gradient(#fff 0 0);
        -webkit-mask-composite: xor;
        mask-composite: exclude;
        animation: rotateGlow 8s linear infinite;
    }
    @keyframes rotateGlow {
        0% { transform: translate(-50%, -50%) rotate(0deg); }
        100% { transform: translate(-50%, -50%) rotate(360deg); }
    }
    .hero-particles {
        position: absolute;
        width: 100%;
        height: 100%;
        top: 0;
        left: 0;
    }
    .particle {
        position: absolute;
        width: 4px;
        height: 4px;
        background: radial-gradient(circle, rgba(16,185,129,0.8), transparent);
        border-radius: 50%;
        animation: float-particle 4s ease-in-out infinite;
    }
    .particle:nth-child(1) { top: 20%; left: 15%; animation-delay: 0s; }
    .particle:nth-child(2) { top: 40%; left: 85%; animation-delay: 1s; }
    .particle:nth-child(3) { top: 60%; left: 20%; animation-delay: 2s; }
    .particle:nth-child(4) { top: 80%; left: 75%; animation-delay: 1.5s; }
    @keyframes float-particle {
        0%, 100% { transform: translateY(0px) scale(1); opacity: 0.3; }
        50% { transform: translateY(-20px) scale(1.5); opacity: 0.8; }
    }
    .hero-title {
        font-size: 3.7rem;
        font-weight: 900;
        margin-bottom: 20px;
        background: linear-gradient(90deg, #10B981 0%, #3B82F6 50%, #9333EA 100%);
        background-size: 220% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        color: transparent;
        animation: gradientFlow 5s ease infinite;
        text-shadow: 0 4px 20px rgba(59,130,246,0.25);
        letter-spacing: -1px;
        text-align: center;
    }
    @keyframes gradientFlow {
        0%, 100% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
    }
    .hero-subtitle {
        font-size: 2rem;
        font-weight: 700;
        color: #f1f5f9;
        margin-bottom: 20px;
        text-shadow: 0 2px 10px rgba(0,0,0,0.5);
        animation: fadeInUp 1s ease-out 0.3s both;
        text-align: center;
    }
    .hero-description {
        font-size: 1.25rem;
        line-height: 1.8;
        color: #e0e7ef;
        max-width: 800px;
        margin: 0 auto 30px;
        text-shadow: 0 1px 5px rgba(0,0,0,0.3);
        animation: fadeInUp 1s ease-out 0.6s both;
        text-align: center;
    }
    .hero-features-pills {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        align-items: center;
        gap: 18px;
        margin-top: 30px;
        animation: fadeInUp 1s ease-out 0.9s both;
    }
    .feature-pill {
        background: linear-gradient(90deg, #3B82F6 0%, #9333EA 100%);
        color: #fff;
        font-weight: 700;
        font-size: 1.1rem;
        padding: 14px 32px;
        border-radius: 30px;
        border: none;
        box-shadow: 0 4px 18px rgba(59,130,246,0.15);
        transition: background 0.3s, box-shadow 0.3s, transform 0.18s;
        text-align: center;
        letter-spacing: 0.01em;
        cursor: pointer;
        filter: drop-shadow(0 0 8px #9333ea33);
        background-size: 200% auto;
        position: relative;
        z-index: 2;
    }
    .feature-pill:hover {
        background: linear-gradient(90deg, #10B981 0%, #3B82F6 80%);
        box-shadow: 0 8px 30px rgba(16,185,129,0.25);
        transform: scale(1.06) translateY(-2px);
    }
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(30px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    .home-features-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 30px;
        margin-bottom: 40px;
        animation: fadeIn 1s ease-out 1.2s both;
    }
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    .feature-card {
        background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
        border-radius: 16px;
        padding: 30px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        border: 1px solid rgba(59,130,246,0.2);
        transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
        position: relative;
        overflow: hidden;
    }
    .feature-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: linear-gradient(135deg, rgba(16,185,129,0.1), rgba(59,130,246,0.1));
        opacity: 0;
        transition: opacity 0.3s ease;
    }
    .feature-card:hover::before {
        opacity: 1;
    }
    .feature-card:hover {
        transform: translateY(-10px) scale(1.02);
        box-shadow: 0 20px 50px rgba(16,185,129,0.2), 0 0 50px rgba(59,130,246,0.1);
        border-color: rgba(16,185,129,0.5);
    }
    .feature-icon {
        font-size: 3rem;
        margin-bottom: 15px;
        display: inline-block;
        animation: iconBounce 2s ease-in-out infinite;
    }
    @keyframes iconBounce {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-8px); }
    }
    .feature-title {
        font-size: 1.3rem;
        font-weight: 700;
        margin-bottom: 12px;
        color: #f8fafc;
        position: relative;
        z-index: 1;
    }
    .feature-desc {
        font-size: 1rem;
        color: #cbd5e1;
        line-height: 1.6;
        position: relative;
        z-index: 1;
    }
    .home-section {
        background: linear-gradient(135deg, #1e293b, #334155);
        border-radius: 16px;
        padding: 30px;
        margin-bottom: 30px;
        box-shadow: 0 8px 25px rgba(0,0,0,0.3);
        border: 1px solid rgba(59,130,246,0.2);
    }
    .home-section-title {
        font-size: 1.8rem;
        font-weight: 700;
        color: #10B981;
        margin-bottom: 20px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .home-section-title::before {
        content: '✨';
        font-size: 1.5rem;
    }
    </style>
    """, unsafe_allow_html=True)

    # Hero Section with Image and centered/gradient text and pills, plus creative footer
    st.markdown("""
    <style>
    .hero-footer {
        margin-top: 28px;
        text-align: center;
        font-size: 0.92rem;
        font-weight: 500;
        letter-spacing: 0.01em;
        background: linear-gradient(90deg, #a5b4fc 0%, #c7d2fe 30%, #f0abfc 60%, #f472b6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        color: transparent;
        filter: drop-shadow(0 1px 3px #9333ea33);
        padding: 0.7em 0 0.4em 0;
        border-radius: 10px;
        opacity: 0.9;
        transition: opacity 0.3s;
        user-select: none;
        font-family: 'Inter', 'Segoe UI', Arial, sans-serif;
    }
    .hero-footer:hover {
        opacity: 1;
    }
    </style>
    """, unsafe_allow_html=True)
    st.markdown(f"""
    <div class="hero-section">
        <div class="hero-background"></div>
        <div class="hero-overlay"></div>
        <div class="hero-particles">
            <div class="particle"></div>
            <div class="particle"></div>
            <div class="particle"></div>
            <div class="particle"></div>
        </div>
        <div class="hero-content">
            <div class="hero-image-container">
                <div class="hero-image-wrapper">
                    <div class="hero-glow-ring"></div>
                    <img src="data:image/png;base64,{manjot_image_base64}" class="hero-image" alt="MediAI">
                </div>
            </div>
            <h1 class="hero-title">🩺 Welcome to MediAI</h1>
            <h2 class="hero-subtitle">Empowering Healthcare with AI-Driven Insights</h2>
            <p class="hero-description">
                Welcome to <strong>AI Medical Recommendation System</strong> – a cutting-edge platform that harnesses 
                the power of Artificial Intelligence to help you make informed, educational, and data-driven health decisions. 
                Experience the future of healthcare technology today.
            </p>
            <div class="hero-features-pills">
                <div class="feature-pill">🔎 Symptom Prediction</div>
                <div class="feature-pill">📚 Disease Explorer</div>
                <div class="feature-pill">📊 Visualizations</div>
                <div class="feature-pill">🤖 AI Assistant</div>
                <div class="feature-pill">📁 Reports &amp; History</div>
            </div>
            <div class="hero-footer">
                Created by Manjot Singh
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Feature Cards
    st.markdown("""
    <div class="home-features-container">
        <div class="feature-card">
            <div class="feature-icon">🔎</div>
            <div class="feature-title">Symptom Input & Prediction</div>
            <div class="feature-desc">
                Input your symptoms and receive AI-powered disease predictions with confidence scores and detailed recommendations.
            </div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">📚</div>
            <div class="feature-title">Disease Explorer</div>
            <div class="feature-desc">
                Browse a comprehensive database of diseases, view descriptions, precautions, medications, diets, and compare conditions side-by-side.
            </div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">📊</div>
            <div class="feature-title">Visual Insights</div>
            <div class="feature-desc">
                Discover interactive charts, heatmaps, and networks that reveal patterns in symptoms, diseases, and predictions.
            </div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">💬</div>
            <div class="feature-title">AI Medical Assistant</div>
            <div class="feature-desc">
                Ask health-related questions and receive educational, AI-generated answers and tips in real-time.
            </div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">📁</div>
            <div class="feature-title">Reports & History</div>
            <div class="feature-desc">
                Download detailed reports of your session, review your prediction history, and export data for further analysis.
            </div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">🔐</div>
            <div class="feature-title">Secure & Private</div>
            <div class="feature-desc">
                Your data is protected with authentication and privacy by design. Only you (and admins) can access your history.
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Why Choose Section
    st.markdown("""
    <div class="home-section">
        <div class="home-section-title">Why Choose Our System?</div>
        <ul style="font-size:1.1rem; color:#cbd5e1; line-height:2;">
            <li><b style="color:#10B981;">AI-driven accuracy:</b> Ensemble models and explainable AI for robust predictions.</li>
            <li><b style="color:#3B82F6;">Rich knowledge base:</b> Extensive disease and symptom database, curated recommendations.</li>
            <li><b style="color:#9333EA;">Interactive visualizations:</b> Heatmaps, networks, and charts for deeper insights.</li>
            <li><b style="color:#10B981;">Personalized reports:</b> Export your results in PDF/JSON for sharing or consultation.</li>
            <li><b style="color:#3B82F6;">Educational focus:</b> Designed for learning, awareness, and informed discussion – not a substitute for professional advice.</li>
            <li><b style="color:#9333EA;">Secure access:</b> Role-based authentication for privacy and admin features.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    # Get Started Section
    st.markdown("""
    <div class="home-section">
        <div class="home-section-title">Get Started</div>
        <ol style="font-size:1.1rem; color:#cbd5e1; line-height:2;">
            <li>Enter your symptoms and patient info using the sidebar.</li>
            <li>Navigate via the sidebar to explore features.</li>
            <li>Generate predictions, view recommendations, and interact with the AI Assistant.</li>
            <li>Download reports and review your session history anytime.</li>
        </ol>
        <p style="color:#fbbf24; background: rgba(251,191,36,0.1); padding: 15px; border-radius: 8px; border-left: 4px solid #fbbf24; margin-top: 20px;">
            <strong>⚠️ Important Note:</strong> All outputs are for educational purposes only. Always consult a qualified medical professional for real health concerns.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Call to Action
    st.markdown("""
    <div style="text-align:center; margin-top:40px; padding: 30px; background: linear-gradient(135deg, rgba(16,185,129,0.1), rgba(59,130,246,0.1)); border-radius: 16px; border: 2px solid rgba(16,185,129,0.3);">
        <h3 style="color:#10B981; font-size:1.8rem; font-weight:700; margin-bottom:15px;">
            Ready to Explore? 🚀
        </h3>
        <p style="color:#cbd5e1; font-size:1.2rem;">
            Use the <strong style="color:#3B82F6;">sidebar menu</strong> to begin your healthcare journey!
        </p>
    </div>
    """, unsafe_allow_html=True)


from disease_explorer import render_disease_explorer

if st.session_state["sidebar_selected_tab"] == 1:
    render_disease_explorer(description, precautions, medications, diets, workout)

if st.session_state["sidebar_selected_tab"] == 2:
    render_visualizations(training, st.session_state.get("history", []), DB_PATH)

## ----------- REPORTS SECTION -----------
## ----------- REPORTS SECTION -----------
if st.session_state["sidebar_selected_tab"] == 3:
    st.header("📁 My Reports")
    current_user = st.session_state.get("user")

    from database import get_predictions, get_user
    db_records = get_predictions(user_id=current_user, limit=10000)

    # Fetch user profile to add email/phone
    user_profile = get_user(current_user)

    if user_profile:
        def val(key):
            v = user_profile.get(key)
            return v if v and str(v).strip().lower() not in ["none","null",""] else "—"

        role_colors = {
            "admin": "#ef4444", "doctor": "#3b82f6",
            "nurse": "#10b981", "patient": "#8b5cf6", "user": "#6b7280"
        }
        role = val("role")
        role_color = role_colors.get(role, "#6b7280")

        st.markdown(f"""
        <div style='background:linear-gradient(135deg,#1e293b,#334155);
        padding:1.4em 1.8em;border-radius:16px;margin-bottom:1.5em;
        border-left:5px solid #3b82f6;display:flex;flex-wrap:wrap;gap:14px;
        align-items:center;'>
            <span style='color:#e2e8f0;font-weight:700;font-size:1.1rem;'>
                👤 {val("full_name")}
            </span>
            <span style='color:#94a3b8;'>@{val("username")}</span>
            <span style='background:{role_color}22;color:{role_color};
            border:1px solid {role_color}55;border-radius:20px;
            padding:2px 12px;font-size:0.82rem;font-weight:700;'>
                {role.upper()}
            </span>
            <span style='color:#94a3b8;'>📧 {val("email")}</span>
            <span style='color:#94a3b8;'>📞 {val("phone")}</span>
            <span style='color:#94a3b8;'>🩸 {val("blood_group")}</span>
            <span style='color:#94a3b8;'>⚧ {val("gender")}</span>
            <span style='color:#94a3b8;'>🏥 {val("department")}</span>
        </div>
        """, unsafe_allow_html=True)

    if db_records:
        st.success(f"✅ Found {len(db_records)} saved predictions")
        db_df = pd.DataFrame(db_records)

        db_df["confidence"] = db_df["confidence"].apply(
            lambda x: f"{float(x)*100:.1f}%" if x else ""
        )

        # ── Always use the logged-in user's real full_name for patient_name ──
        # auth.py stores full_name as "user_name" in session_state
        _login_full_name = (
            st.session_state.get("user_name")          # set by auth._set_session()
            or (user_profile.get("full_name") if user_profile else None)
            or st.session_state.get("user")
            or "—"
        )
        # Replace ANY value that is blank / None / null / Anonymous / a raw username
        # with the proper full name from the login session
        _BAD_VALUES = {"", "none", "null", "anonymous", "—"}
        db_df["patient_name"] = _login_full_name   # overwrite every row unconditionally

        # ── patient_age / patient_gender / session_token: show dash if missing ──
        for _col in ("patient_age", "patient_gender", "session_token"):
            if _col in db_df.columns:
                db_df[_col] = db_df[_col].apply(
                    lambda x: x if x and str(x).strip().lower() not in ("none", "null", "") else "—"
                )

        # Fix model_used: replace blank/RandomForest default with proper label
        db_df["model_used"] = db_df["model_used"].apply(
            lambda x: x if x and str(x).strip().lower() not in ["", "none", "null", "randomforest"] else "Ensemble (RF + NB + KNN + XGB + LR + DT)"
        )

        display_cols = [c for c in [
            "timestamp",
            "user_id",
            "patient_name",
            "patient_age",
            "patient_gender",
            "prognosis",
            "confidence",
            "risk_level",
            "symptom_count",
            "model_used",
            "notes",
            "doctor_reviewed",
            "doctor_notes"
        ] if c in db_df.columns]

        st.dataframe(db_df[display_cols], use_container_width=True, hide_index=True)

        if st.button("⬇️ Export My Reports as JSON"):
            out = json.dumps(db_records, indent=2, default=str).encode("utf-8")
            st.download_button(
                "Download JSON",
                data=out,
                file_name="my_reports.json",
                mime="application/json"
            )
    else:
        st.info("No saved predictions found. Run a symptom check and save it first.")

    if "history" in st.session_state and st.session_state["history"]:
        st.markdown("---")
        st.subheader("📋 This Session")
        hist_df = pd.DataFrame(st.session_state["history"])
        st.dataframe(
            hist_df[["timestamp","disease","confidence"]],
            use_container_width=True
        )

## ----------- AI ASSISTANT SECTION -----------
if st.session_state["sidebar_selected_tab"] == 4:

    st.markdown("""
    <style>

    .ai-selector-title{
        font-size:1.1rem;
        font-weight:700;
        color:#ffffff;
        margin-bottom:10px;
    }

    /* Make 'Choose Your AI Assistant' label bright */
    label[data-testid="stWidgetLabel"] p,
    label[data-testid="stWidgetLabel"] span {
        color: #f8fafc !important;
        font-weight: 800 !important;
        font-size: 1.15rem !important;
        opacity: 1 !important;
    }

    div[role="radiogroup"]{
        background:linear-gradient(135deg,#0f172a,#1e293b);
        padding:18px;
        border-radius:18px;
        border:1px solid rgba(59,130,246,0.4);
        box-shadow:
            0 0 20px rgba(59,130,246,0.25),
            inset 0 0 15px rgba(147,51,234,0.15);
        margin-bottom:20px;
    }

    div[role="radiogroup"] label{
        background:linear-gradient(135deg,#2563eb,#9333ea);
        border-radius:14px;
        padding:12px 24px !important;
        margin-right:12px !important;
        color:white !important;
        font-weight:700 !important;
        transition:all .3s ease;
    }

    div[role="radiogroup"] label:hover{
        transform:translateY(-3px);
        box-shadow:0 0 20px rgba(168,85,247,0.8);
    }

    div[role="radiogroup"] p{
        color:white !important;
        font-weight:700 !important;
        font-size:17px !important;
    }

    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        """
        <h1 style='
        text-align:center;
        font-size:3rem;
        font-weight:900;
        background:linear-gradient(90deg,#38bdf8,#8b5cf6,#ec4899);
        -webkit-background-clip:text;
        -webkit-text-fill-color:transparent;
        margin-bottom:20px;'>
        💬 AI Medical Assistant Center
        </h1>
        """,
        unsafe_allow_html=True
    )

    ai_mode = st.radio(
        "✨ Choose Your AI Assistant",
        [
            "🧠 Gemini AI",
            "🤖 Agentic MediBot"
        ],
        horizontal=True,
        key="ai_mode_selector"
    )

    if ai_mode == "🤖 Agentic MediBot":
        render_agentic_chatbot()
    elif ai_mode == "🧠 Gemini AI":
        st.subheader("🤖 Gemini Medical Assistant")
        st.write("Ask any question about diseases, symptoms, diet, medications, or health tips (educational only).")
        user_question = st.text_input("Type your question here:", key="ai_user_question_input_final")
        context_options = ["General medical education", "Disease symptoms", "Diet & lifestyle", "Medications (educational only)"]
        context_choice = st.selectbox("Select context (helps AI focus)", context_options, index=0, key="ai_context_choice_selectbox_secondary")
        if st.button("Get AI Answer", key="ai_assistant_button_final"):
            if not user_question.strip():
                st.warning("Please enter a question.")
            else:
                try:
                    ai_answer = generate_gemini_reply(user_question)
                    st.markdown(f"**AI Answer:** {ai_answer}")
                except Exception as e:
                    st.error(f"Error fetching AI answer: {e}")

## ----------- ABOUT US SECTION -----------
if st.session_state["sidebar_selected_tab"] == 6:
    render_about_us()

# Footer
st.markdown("---")


if "history" in st.session_state and st.session_state.history:
    current_len = len(st.session_state.history)
    last_saved_len = st.session_state.get("saved_history_len", 0)
    if current_len > last_saved_len:
        try:
            from database import save_prediction
            last_entry = st.session_state.history[-1]
            save_prediction(
                user_id=st.session_state.get("user"),
                symptoms=last_entry.get("symptoms", {}),
                prognosis=last_entry.get("disease", ""),
                confidence=float(last_entry.get("confidence", 0.0)),
                all_results=[],
                patient_name=(
                (last_entry.get("patient") if last_entry.get("patient") and str(last_entry.get("patient")).strip().lower() not in ("anonymous", "", "none") else None)
                or st.session_state.get("user_name")
                or st.session_state.get("user", "")
                ),
                patient_age=last_entry.get("patient_age"),
                patient_gender=last_entry.get("patient_gender"),
                session_token=st.session_state.get("auth_token"),
                model_used=last_entry.get("model_used", "Ensemble (RF + NB + KNN + XGB + LR + DT)"),
            )
        except Exception:
            pass
        st.session_state["saved_history_len"] = current_len

# All Users History Tab (Tab 5)
if st.session_state["sidebar_selected_tab"] == 5:
    st.header("📜 All Users Prediction History")
    # Filters
    colf1, colf2, colf3 = st.columns(3)
    with colf1:
        user_f = st.text_input("Filter by username contains", key="all_users_filter_username")
    with colf2:
        disease_f = st.text_input("Filter by disease contains", key="all_users_filter_disease")
    with colf3:
        days = st.number_input("Last N days (0 = all)", min_value=0, max_value=3650, value=0, key="all_users_filter_days")

    predictions = get_predictions(
    limit=10000,
    disease_filter=disease_f.strip() or None,
    days=int(days) if days and days > 0 else None,
    )
    if user_f:
        user_filter = user_f.strip().lower()
        predictions = [
            row for row in predictions
            if user_filter in str(row.get("user_id", "")).lower()
        ]
    df_db_hist = pd.DataFrame(predictions)

    if not df_db_hist.empty:
        for col in df_db_hist.columns:
            df_db_hist[col] = df_db_hist[col].apply(
                lambda x: str(x) if not isinstance(x, (str, int, float, bool, type(None))) else x
            )
        if "all_results" in df_db_hist.columns:
            df_db_hist["all_results"] = df_db_hist["all_results"].apply(
                lambda x: str(x) if x is not None else ""
            )

        # Fix model_used: replace blank/RandomForest default with proper label
        if "model_used" in df_db_hist.columns:
            df_db_hist["model_used"] = df_db_hist["model_used"].apply(
                lambda x: x if x and str(x).strip().lower() not in ["", "none", "null", "randomforest"] else "Ensemble (RF + NB + KNN + XGB + LR + DT)"
            )

        # ── JOIN phone, email & full_name from users table ───────────────
        # ── JOIN phone, email & full_name from users table ───────────────
        from database import get_all_users
        users_list = get_all_users()
        users_df = pd.DataFrame(users_list)[["username", "full_name", "email", "phone"]].rename(
            columns={"username": "user_id", "email": "user_email", "phone": "user_phone"}
        )
        df_db_hist = df_db_hist.merge(users_df, on="user_id", how="left")

        # Fix patient_name: replace blank/None/Anonymous with the real full_name from users table
        _BAD = {"", "none", "null", "anonymous"}
        if "patient_name" in df_db_hist.columns and "full_name" in df_db_hist.columns:
            df_db_hist["patient_name"] = df_db_hist.apply(
                lambda r: r["full_name"]
                if str(r.get("patient_name", "")).strip().lower() in _BAD or not r.get("patient_name")
                else r["patient_name"],
                axis=1
            )
            df_db_hist.drop(columns=["full_name"], inplace=True)  # don't show as separate column       

        # Move email & phone right after user_id for visibility
        cols = df_db_hist.columns.tolist()
        for col_name in ["user_phone", "user_email"]:
            if col_name in cols:
                cols.remove(col_name)
                uid_pos = cols.index("user_id") + 1
                cols.insert(uid_pos, col_name)
        df_db_hist = df_db_hist[cols]
        # ─────────────────────────────────────────────────────────────────

        st.dataframe(df_db_hist)
        csv_bytes = df_db_hist.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Download CSV", data=csv_bytes, file_name="all_history.csv", mime="text/csv")
    else:
            st.caption("No predictions stored yet or filters removed all rows.") 
## ----------- SYMPTOM INPUT SECTION -----------
from symptom_input import render_symptom_input

# Ensure user_id and sel_row are defined for symptom_input module
user_id = st.session_state.get("user")
sel_row = None

if st.session_state["sidebar_selected_tab"] == 7:
    render_symptom_input(all_symptoms, base_model, decode_label, training, helpers, TMP_DIR, user_id, sel_row)

# Hospital & Doctor Recommendation Tab (Tab 8)
if st.session_state["sidebar_selected_tab"] == 8:
    render_hospital_recommendation()
    from advanced_hospital_features3 import render_advanced_features
    df = load_hospital_data()
    render_advanced_features(default_location="", df_static=df)
# AI Voice Doctor Tab (Tab 9)
if st.session_state["sidebar_selected_tab"] == 9:
    render_ai_doctor_tab()
if st.session_state["sidebar_selected_tab"] == 10:
    render_medical_image_analyzer()
if st.session_state["sidebar_selected_tab"] == 11:
    from auth import render_admin_panel
    render_admin_panel()
# ----------- BEAUTIFUL WELCOME HEADER -----------
import streamlit.components.v1 as _components

_hour = datetime.now().hour
_greeting = "Good Morning" if _hour < 12 else "Good Afternoon" if _hour < 17 else "Good Evening"
_role = st.session_state.get("role", "user").title()
_user_name = st.session_state.get("user_name", "User")
_role_icons = {"Admin": "🛡️", "Doctor": "👨‍⚕️", "Nurse": "👩‍⚕️", "Patient": "🧑", "User": "👤"}
_role_icon = _role_icons.get(_role, "👤")
_role_colors = {
    "Admin":   ("#ef4444", "rgba(239,68,68,0.15)",   "rgba(239,68,68,0.35)"),
    "Doctor":  ("#3b82f6", "rgba(59,130,246,0.15)",  "rgba(59,130,246,0.35)"),
    "Nurse":   ("#10b981", "rgba(16,185,129,0.15)",  "rgba(16,185,129,0.35)"),
    "Patient": ("#8b5cf6", "rgba(139,92,246,0.15)",  "rgba(139,92,246,0.35)"),
    "User":    ("#64748b", "rgba(100,116,139,0.15)", "rgba(100,116,139,0.35)"),
}
_rc, _rbg, _rborder = _role_colors.get(_role, ("#10b981", "rgba(16,185,129,0.15)", "rgba(16,185,129,0.35)"))
_time_str = datetime.now().strftime("%I:%M %p")

_welcome_html = f"""
<!DOCTYPE html>
<html>
<head>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ background: transparent; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}

  @keyframes slideIn {{
    from {{ opacity: 0; transform: translateY(-16px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
  }}
  @keyframes shimmer {{
    0%   {{ left: -60%; }}
    100% {{ left: 130%; }}
  }}
  @keyframes dotPulse {{
    0%, 100% {{ box-shadow: 0 0 0 0 rgba(16,185,129,0.7); }}
    50%       {{ box-shadow: 0 0 0 7px rgba(16,185,129,0); }}
  }}
  @keyframes gradientFlow {{
    0%,100% {{ background-position: 0% 50%; }}
    50%      {{ background-position: 100% 50%; }}
  }}
  @keyframes rotateBorder {{
    from {{ transform: translate(-50%,-50%) rotate(0deg); }}
    to   {{ transform: translate(-50%,-50%) rotate(360deg); }}
  }}

  .card {{
    position: relative;
    background: linear-gradient(120deg, #0b1120 0%, #131e35 45%, #1a2540 100%);
    border-radius: 22px;
    padding: 26px 32px;
    overflow: hidden;
    border: 1.5px solid rgba(59,130,246,0.2);
    animation: slideIn 0.6s cubic-bezier(.22,1,.36,1) both;
    display: flex;
    align-items: center;
    gap: 24px;
  }}

  .shimmer {{
    position: absolute;
    top: 0; left: -60%;
    width: 45%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.05), transparent);
    animation: shimmer 3.5s ease-in-out infinite;
    transform: skewX(-12deg);
    pointer-events: none;
  }}

  .orb {{
    position: absolute;
    border-radius: 50%;
    pointer-events: none;
  }}
  .orb1 {{ right:-30px; top:-30px; width:150px; height:150px; background: radial-gradient(circle, rgba(59,130,246,0.14) 0%, transparent 70%); }}
  .orb2 {{ right:70px; bottom:-35px; width:100px; height:100px; background: radial-gradient(circle, rgba(147,51,234,0.12) 0%, transparent 70%); }}
  .orb3 {{ left:180px; top:-15px; width:80px; height:80px; background: radial-gradient(circle, rgba(16,185,129,0.09) 0%, transparent 70%); }}

  .avatar-wrap {{
    position: relative;
    width: 72px; height: 72px;
    flex-shrink: 0;
    z-index: 2;
  }}
  .avatar-inner {{
    width: 72px; height: 72px;
    border-radius: 50%;
    background: linear-gradient(135deg, #10B981, #3B82F6, #9333EA);
    display: flex; align-items: center; justify-content: center;
    font-size: 2rem;
    box-shadow: 0 0 0 4px rgba(16,185,129,0.18), 0 0 0 8px rgba(59,130,246,0.09), 0 8px 24px rgba(16,185,129,0.28);
    position: relative; z-index: 2;
  }}
  .avatar-ring-track {{
    position: absolute;
    top: 50%; left: 50%;
    width: 86px; height: 86px;
    border-radius: 50%;
    border: 2.5px solid transparent;
    border-top-color: #10B981;
    border-right-color: #3B82F6;
    border-bottom-color: #9333EA;
    border-left-color: #10B981;
    animation: rotateBorder 3s linear infinite;
    z-index: 1;
  }}

  .body {{
    flex: 1;
    min-width: 0;
    position: relative;
    z-index: 2;
  }}
  .greeting {{
    font-size: 0.72rem;
    color: #64748b;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    margin-bottom: 5px;
  }}
  .name {{
    font-size: 1.85rem;
    font-weight: 900;
    background: linear-gradient(90deg, #10B981, #3B82F6, #9333EA, #10B981);
    background-size: 300% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.1;
    margin-bottom: 10px;
    animation: gradientFlow 4s ease infinite;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .meta {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }}
  .badge {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: {_rbg};
    color: {_rc};
    border: 1px solid {_rborder};
    border-radius: 20px;
    padding: 4px 13px;
    font-size: 0.73rem;
    font-weight: 800;
    letter-spacing: 0.09em;
    text-transform: uppercase;
  }}
  .status {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    color: #64748b;
    font-size: 0.78rem;
    font-weight: 500;
  }}
  .dot {{
    width: 8px; height: 8px;
    border-radius: 50%;
    background: #10B981;
    display: inline-block;
    animation: dotPulse 2s ease-in-out infinite;
    flex-shrink: 0;
  }}

  .right {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 8px;
    position: relative;
    z-index: 2;
    flex-shrink: 0;
  }}
  .chip {{
    border-radius: 11px;
    padding: 5px 13px;
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.03em;
  }}
  .chip-time {{
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.1);
    color: #94a3b8;
  }}
  .chip-brand {{
    background: linear-gradient(90deg, rgba(16,185,129,0.12), rgba(59,130,246,0.12));
    border: 1px solid rgba(16,185,129,0.25);
    color: #10B981;
  }}
</style>
</head>
<body>
<div class="card">
  <div class="shimmer"></div>
  <div class="orb orb1"></div>
  <div class="orb orb2"></div>
  <div class="orb orb3"></div>

  <div class="avatar-wrap">
    <div class="avatar-ring-track"></div>
    <div class="avatar-inner">{_role_icon}</div>
  </div>

  <div class="body">
    <div class="greeting">✦ &nbsp;{_greeting}</div>
    <div class="name">👋 &nbsp;{_user_name}</div>
    <div class="meta">
      <span class="badge">⬡ &nbsp;{_role}</span>
      <span class="status">
        <span class="dot"></span>
        Active session &nbsp;·&nbsp; MediAI Platform
      </span>
    </div>
  </div>

  <div class="right">
    <div class="chip chip-time">🕐 &nbsp;{_time_str}</div>
    <div class="chip chip-brand">🩺 &nbsp;MediAI</div>
  </div>
</div>
</body>
</html>
"""

_components.html(_welcome_html, height=130)

# ----------- OPTIONAL LOGOUT BUTTON (sidebar, recommended place) -----------
st.sidebar.markdown("---")
if st.sidebar.button("🚪 Logout"):
    st.session_state.clear()
    st.rerun()