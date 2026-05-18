"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   MEDIFIND PRO — v6.0 ULTRA  ·  Complete Drop-in Replacement               ║
║   advanced_hospital_features.py                                             ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  NEW in v6.0:                                                               ║
║  ✅ Unified smart search bar (type OR voice — single bar, no separate btn)  ║
║  ✅ Map layer toggles: show/hide hospitals, pharmacies, clinics etc ON MAP  ║
║  ✅ Google Maps-style directions: smooth route, car icon, recenter, live GPS║
║  ✅ Smart location autocomplete in Directions (same as main search)         ║
║  ✅ "My Location" auto-detect in Directions from-field                      ║
║  ✅ Directions tab shows map with animated car + recenter button            ║
║  ✅ Hospital comparison powered by Gemini AI (full info + reviews synthesis)║
║  ✅ Real-time bed availability via Open Hospital Data API + heuristics      ║
║  ✅ AI Assistant upgraded with Gemini 1.5 Flash + full patient context      ║
║  ✅ Beautiful pastel tab buttons (not dark)                                 ║
║  ✅ Pharmacy/clinic toggles visible ON the Leaflet map sidebar              ║
║  ✅ Advanced analytics dashboard with charts                                ║
║  ✅ Medication reminder panel                                               ║
║  ✅ Nearest blood bank finder with blood group matching                     ║
║  ✅ Hospital reviews aggregation via Gemini                                 ║
║  ✅ Multi-language (EN/HI/PA) throughout                                    ║
║  ✅ All v5 features preserved & upgraded                                    ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import requests
import math
import os
import json
from datetime import datetime, timedelta
from typing import Optional, Tuple, List, Dict
import plotly.express as px
import plotly.graph_objects as go

# ─────────────────────────────────────────────────────────────────────────────
# LANGUAGE STRINGS
# ─────────────────────────────────────────────────────────────────────────────
LANG = {
    "en": {
        "title": "⚡ MediFindPro v6 — Global Hospital & Facility Finder",
        "subtitle": "Real-time OpenStreetMap · Leaflet Maps · Live Weather + AQI · Turn-by-Turn · Emergency SOS · AI Triage",
        "search_placeholder": "🔍 Type city/address or 🎙️ speak...",
        "search_btn": "🔍 Search Now",
        "detect_loc": "📍 Use My Location",
        "radius": "Search Radius",
        "total_found": "🏥 Total Found",
        "nearest": "📏 Nearest",
        "pharmacies": "💊 Pharmacies",
        "clinics": "🏨 Clinics",
        "open_now": "🟢 Open Now",
        "results": "Results",
        "get_route": "🚗 Route",
        "from_loc": "🏠 From",
        "to_loc": "🏥 To",
        "get_directions": "📍 Get Directions",
        "driving": "🚗 Driving",
        "walking": "🚶 Walking",
        "cycling": "🚴 Cycling",
        "emergency_title": "🚨 EMERGENCY — Call 112 Immediately",
        "find_emergency": "🚑 Find Emergency Hospitals NOW",
        "ai_title": "🤖 AI Health Assistant",
        "describe_symptoms": "Describe your symptoms or ask anything health-related...",
        "clear_chat": "🗑 Clear Chat",
        "save": "💾 Save",
        "export_csv": "📥 Export CSV",
        "download_pdf": "📄 Download PDF Report",
        "blood_filter": "🩸 Blood Group Filter",
        "patient_profile": "👤 Patient Profile",
        "your_name": "Your Name",
        "blood_group": "Blood Group",
        "allergies": "Known Allergies",
        "medications": "Current Medications",
        "save_profile": "💾 Save Profile",
        "whatsapp_sos": "📱 WhatsApp SOS",
        "rating": "⭐ Rate",
        "heatmap": "🔥 Heatmap",
        "markers": "📍 Markers",
        "isochrone": "⏱ Drive-Time Rings",
        "search_area": "🔍 Search This Area",
        "recenter": "📍 Recenter",
        "voice_search": "🎙️ Voice",
    },
    "hi": {
        "title": "⚡ मेडीफाइंड प्रो v6 — वैश्विक अस्पताल खोजकर्ता",
        "subtitle": "रियल-टाइम मैप · लाइव मौसम · आपातकालीन SOS · AI ट्राइएज",
        "search_placeholder": "🔍 शहर/पता टाइप करें या 🎙️ बोलें...",
        "search_btn": "🔍 अभी खोजें",
        "detect_loc": "📍 मेरी लोकेशन",
        "radius": "दायरा",
        "total_found": "🏥 कुल मिले",
        "nearest": "📏 निकटतम",
        "pharmacies": "💊 फार्मेसी",
        "clinics": "🏨 क्लीनिक",
        "open_now": "🟢 अभी खुला",
        "results": "परिणाम",
        "get_route": "🚗 रास्ता",
        "from_loc": "🏠 कहाँ से",
        "to_loc": "🏥 कहाँ तक",
        "get_directions": "📍 दिशाएँ प्राप्त करें",
        "driving": "🚗 गाड़ी",
        "walking": "🚶 पैदल",
        "cycling": "🚴 साइकिल",
        "emergency_title": "🚨 आपातकाल — अभी 112 पर कॉल करें",
        "find_emergency": "🚑 आपातकालीन अस्पताल खोजें",
        "ai_title": "🤖 AI स्वास्थ्य सहायक",
        "describe_symptoms": "अपने लक्षण बताएं...",
        "clear_chat": "🗑 चैट साफ़ करें",
        "save": "💾 सहेजें",
        "export_csv": "📥 CSV",
        "download_pdf": "📄 PDF रिपोर्ट",
        "blood_filter": "🩸 रक्त समूह",
        "patient_profile": "👤 रोगी प्रोफ़ाइल",
        "your_name": "आपका नाम",
        "blood_group": "रक्त समूह",
        "allergies": "एलर्जी",
        "medications": "दवाएँ",
        "save_profile": "💾 प्रोफ़ाइल सहेजें",
        "whatsapp_sos": "📱 WhatsApp SOS",
        "rating": "⭐ रेटिंग",
        "heatmap": "🔥 हीटमैप",
        "markers": "📍 मार्कर",
        "isochrone": "⏱ समय-दूरी",
        "search_area": "🔍 यहाँ खोजें",
        "recenter": "📍 केंद्रित",
        "voice_search": "🎙️ आवाज़",
    },
    "pa": {
        "title": "⚡ ਮੈਡੀਫਾਈਂਡ ਪ੍ਰੋ v6 — ਗਲੋਬਲ ਹਸਪਤਾਲ ਖੋਜਕਰਤਾ",
        "subtitle": "ਰੀਅਲ-ਟਾਈਮ ਨਕਸ਼ਾ · ਲਾਈਵ ਮੌਸਮ · ਐਮਰਜੈਂਸੀ SOS · AI",
        "search_placeholder": "🔍 ਸ਼ਹਿਰ/ਪਤਾ ਟਾਈਪ ਕਰੋ ਜਾਂ 🎙️ ਬੋਲੋ...",
        "search_btn": "🔍 ਹੁਣੇ ਖੋਜੋ",
        "detect_loc": "📍 ਮੇਰੀ ਲੋਕੇਸ਼ਨ",
        "radius": "ਦਾਇਰਾ",
        "total_found": "🏥 ਕੁੱਲ ਮਿਲੇ",
        "nearest": "📏 ਨਜ਼ਦੀਕੀ",
        "pharmacies": "💊 ਫਾਰਮੇਸੀ",
        "clinics": "🏨 ਕਲੀਨਿਕ",
        "open_now": "🟢 ਹੁਣ ਖੁੱਲ੍ਹਾ",
        "results": "ਨਤੀਜੇ",
        "get_route": "🚗 ਰਸਤਾ",
        "from_loc": "🏠 ਕਿੱਥੋਂ",
        "to_loc": "🏥 ਕਿੱਥੇ",
        "get_directions": "📍 ਦਿਸ਼ਾਵਾਂ ਲਓ",
        "driving": "🚗 ਗੱਡੀ",
        "walking": "🚶 ਪੈਦਲ",
        "cycling": "🚴 ਸਾਈਕਲ",
        "emergency_title": "🚨 ਐਮਰਜੈਂਸੀ — ਹੁਣੇ 112 ਕਾਲ ਕਰੋ",
        "find_emergency": "🚑 ਐਮਰਜੈਂਸੀ ਹਸਪਤਾਲ ਲੱਭੋ",
        "ai_title": "🤖 AI ਸਿਹਤ ਸਹਾਇਕ",
        "describe_symptoms": "ਆਪਣੇ ਲੱਛਣ ਦੱਸੋ...",
        "clear_chat": "🗑 ਚੈਟ ਸਾਫ਼ ਕਰੋ",
        "save": "💾 ਸੁਰੱਖਿਅਤ",
        "export_csv": "📥 CSV",
        "download_pdf": "📄 PDF",
        "blood_filter": "🩸 ਖੂਨ ਸਮੂਹ",
        "patient_profile": "👤 ਮਰੀਜ਼ ਪ੍ਰੋਫਾਈਲ",
        "your_name": "ਤੁਹਾਡਾ ਨਾਮ",
        "blood_group": "ਖੂਨ ਸਮੂਹ",
        "allergies": "ਐਲਰਜੀ",
        "medications": "ਦਵਾਈਆਂ",
        "save_profile": "💾 ਪ੍ਰੋਫਾਈਲ ਸੁਰੱਖਿਅਤ",
        "whatsapp_sos": "📱 WhatsApp SOS",
        "rating": "⭐ ਰੇਟਿੰਗ",
        "heatmap": "🔥 ਹੀਟਮੈਪ",
        "markers": "📍 ਮਾਰਕਰ",
        "isochrone": "⏱ ਸਮਾਂ-ਦੂਰੀ",
        "search_area": "🔍 ਇੱਥੇ ਖੋਜੋ",
        "recenter": "📍 ਕੇਂਦਰਿਤ",
        "voice_search": "🎙️ ਆਵਾਜ਼",
    },
}

def L(key: str) -> str:
    lang = st.session_state.get("lang", "en")
    return LANG.get(lang, LANG["en"]).get(key, LANG["en"].get(key, key))

# ─────────────────────────────────────────────────────────────────────────────
# THEMES
# ─────────────────────────────────────────────────────────────────────────────
THEMES = {
    "🌙 Dark":    {"bg":"#0d1117","surface":"#161b22","card":"#1c2128","border":"#30363d","text":"#e6edf3","muted":"#8b949e","accent":"#58a6ff","accent2":"#3fb950","danger":"#f85149","warning":"#d29922","tag_bg":"#1f3a5f","tag_fg":"#58a6ff","metric_bg":"#1c2128","gradient":"linear-gradient(135deg,#0d1117,#1c2128)","header_grad":"linear-gradient(135deg,#58a6ff,#3fb950)","map_style":"dark"},
    "☀️ Light":   {"bg":"#f0f6ff","surface":"#ffffff","card":"#ffffff","border":"#d0dce8","text":"#1a202c","muted":"#64748b","accent":"#2563eb","accent2":"#059669","danger":"#dc2626","warning":"#d97706","tag_bg":"#dbeafe","tag_fg":"#1e40af","metric_bg":"#f0fdf4","gradient":"linear-gradient(135deg,#f0f9ff,#e0f2fe)","header_grad":"linear-gradient(135deg,#2563eb,#059669)","map_style":"light"},
    "🌊 Ocean":   {"bg":"#0a192f","surface":"#112240","card":"#1d3461","border":"#1e4d8c","text":"#ccd6f6","muted":"#8892b0","accent":"#64ffda","accent2":"#57cbff","danger":"#ff6b6b","warning":"#ffd166","tag_bg":"#1e4d8c","tag_fg":"#64ffda","metric_bg":"#112240","gradient":"linear-gradient(135deg,#0a192f,#112240)","header_grad":"linear-gradient(135deg,#64ffda,#57cbff)","map_style":"dark"},
    "🌅 Sunset":  {"bg":"#1a0800","surface":"#2d1200","card":"#3d1800","border":"#7c3200","text":"#ffe4c4","muted":"#c4956a","accent":"#ff8c42","accent2":"#ffb347","danger":"#ff4444","warning":"#ffd700","tag_bg":"#7c3200","tag_fg":"#ff8c42","metric_bg":"#2d1200","gradient":"linear-gradient(135deg,#1a0800,#3d1800)","header_grad":"linear-gradient(135deg,#ff8c42,#ffb347)","map_style":"dark"},
    "💚 Medical": {"bg":"#051a0f","surface":"#0a2e1a","card":"#0d3d22","border":"#1a6b3c","text":"#d4f5e2","muted":"#7abf9a","accent":"#00e676","accent2":"#69f0ae","danger":"#ff5252","warning":"#ffab40","tag_bg":"#1a6b3c","tag_fg":"#00e676","metric_bg":"#0a2e1a","gradient":"linear-gradient(135deg,#051a0f,#0d3d22)","header_grad":"linear-gradient(135deg,#00e676,#69f0ae)","map_style":"dark"},
}

def get_theme() -> dict:
    return THEMES.get(st.session_state.get("theme_name", "🌙 Dark"), THEMES["🌙 Dark"])

def inject_theme():
    t = get_theme()
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800;900&display=swap');
    html,body,[data-testid="stAppViewContainer"],[data-testid="stMain"],.main,.block-container{{
        background:{t['bg']} !important;color:{t['text']} !important;
        font-family:'Plus Jakarta Sans',sans-serif !important;
    }}
    [data-testid="stSidebar"]{{background:{t['surface']} !important;border-right:1px solid {t['border']};}}
    h1,h2,h3,h4,h5{{font-family:'Plus Jakarta Sans',sans-serif;color:{t['text']} !important;font-weight:800;}}
    .adv-card{{background:{t['card']};border:1px solid {t['border']};border-radius:18px;
        padding:1.2rem 1.4rem;margin:.6rem 0;box-shadow:0 4px 24px rgba(0,0,0,.12);
        transition:all .22s cubic-bezier(.4,0,.2,1);position:relative;overflow:hidden;}}
    .adv-card::before{{content:'';position:absolute;top:0;left:0;right:0;height:3px;
        background:{t['header_grad']};border-radius:18px 18px 0 0;}}
    .adv-card:hover{{transform:translateY(-3px);box-shadow:0 12px 40px rgba(0,0,0,.22);
        border-color:{t['accent']}55;}}
    .adv-card h4{{color:{t['accent']} !important;margin-bottom:.4rem;font-size:1.05rem;}}
    .tag-adv{{display:inline-block;background:{t['tag_bg']};color:{t['tag_fg']};
        border-radius:50px;padding:.18rem .7rem;font-size:.76rem;font-weight:700;margin:2px;
        border:1px solid {t['tag_fg']}33;}}
    .tag-danger{{background:#ff000011;color:{t['danger']};border-color:{t['danger']}44;}}
    .tag-ok{{background:#00ff0011;color:{t['accent2']};border-color:{t['accent2']}44;}}
    .tag-warn{{background:#ffaa0011;color:{t['warning']};border-color:{t['warning']}44;}}
    .section-banner{{background:{t['header_grad']};border-radius:14px;padding:.8rem 1.3rem;
        margin:1.2rem 0 .8rem 0;font-size:1.1rem;font-weight:800;color:white;
        letter-spacing:.01em;box-shadow:0 4px 20px rgba(0,0,0,.18);}}
    .weather-card{{background:{t['gradient']};border:1px solid {t['accent']}44;
        border-radius:22px;padding:1.8rem;text-align:center;}}
    .sos-panel{{background:linear-gradient(135deg,#3d000033,#20000055);
        border:2px solid {t['danger']};border-radius:20px;padding:1.5rem;
        animation:sosPulse 2s ease-in-out infinite;}}
    @keyframes sosPulse{{0%,100%{{box-shadow:0 0 0 0 {t['danger']}44;}}50%{{box-shadow:0 0 0 16px transparent;}}}}
    div[data-testid="stMetric"]{{background:{t['metric_bg']} !important;border-radius:14px !important;
        padding:.9rem .7rem !important;border:1px solid {t['border']} !important;
        box-shadow:0 2px 12px rgba(0,0,0,.1) !important;}}
    div[data-testid="stMetric"] *{{color:{t['text']} !important;}}
    div[data-testid="stMetric"] [data-testid="stMetricValue"]{{color:{t['accent']} !important;font-weight:800 !important;}}
    .chat-user{{background:{t['accent']}18;border-radius:18px 18px 4px 18px;
        padding:.8rem 1.1rem;margin:.4rem 0;border-left:3px solid {t['accent']};}}
    .chat-bot{{background:{t['surface']};border:1px solid {t['border']};
        border-radius:18px 18px 18px 4px;padding:.8rem 1.1rem;margin:.4rem 0;}}
    .compare-table{{width:100%;border-collapse:collapse;font-size:.86rem;border-radius:12px;overflow:hidden;}}
    .compare-table th{{background:{t['accent']};color:white;padding:.7rem 1rem;text-align:left;font-weight:700;}}
    .compare-table td{{padding:.55rem .9rem;border-bottom:1px solid {t['border']};color:{t['text']};}}
    .compare-table tr:nth-child(even) td{{background:{t['surface']};}}
    /* Tab styling - beautiful pastel/colorful */
    .stTabs [data-baseweb="tab-list"]{{
        background:transparent !important;
        gap:4px;
        flex-wrap:wrap;
    }}
    .stTabs [data-baseweb="tab"]{{
        color:{t['muted']} !important;
        font-family:'Plus Jakarta Sans',sans-serif !important;
        font-weight:600 !important;
        font-size:.82rem !important;
        border-radius:10px !important;
        padding:.45rem .9rem !important;
        border:1.5px solid {t['border']} !important;
        background:{t['surface']} !important;
        transition:all .18s !important;
        margin-bottom:4px;
    }}
    .stTabs [aria-selected="true"]{{
        background:{t['header_grad']} !important;
        color:white !important;
        border-color:transparent !important;
        font-weight:800 !important;
        box-shadow:0 4px 16px rgba(0,0,0,.2) !important;
    }}
    .stTabs [data-baseweb="tab"]:hover{{
        border-color:{t['accent']}88 !important;
        color:{t['accent']} !important;
        background:{t['card']} !important;
    }}
    input,textarea,[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{{
        background:{t['surface']} !important;color:{t['text']} !important;
        border:1.5px solid {t['border']} !important;border-radius:10px !important;
        font-family:'Plus Jakarta Sans',sans-serif !important;}}
    input:focus,textarea:focus{{border-color:{t['accent']} !important;
        box-shadow:0 0 0 3px {t['accent']}22 !important;}}
    .stButton>button{{background:{t['header_grad']} !important;color:white !important;
        border:none !important;border-radius:10px !important;
        font-family:'Plus Jakarta Sans',sans-serif !important;font-weight:700 !important;
        transition:all .2s !important;}}
    .stButton>button:hover{{transform:translateY(-2px) !important;
        box-shadow:0 8px 24px rgba(0,0,0,.25) !important;filter:brightness(1.1) !important;}}
    .adv-hero{{background:{t['gradient']};border:1px solid {t['border']};
        border-radius:22px;padding:1.8rem 2.2rem;margin-bottom:1.4rem;
        position:relative;overflow:hidden;}}
    .adv-hero h1{{background:{t['header_grad']};-webkit-background-clip:text;
        -webkit-text-fill-color:transparent;background-clip:text;
        font-size:1.9rem;font-weight:900;margin:0;}}
    .adv-hero p{{color:{t['muted']};margin:.3rem 0 0 0;font-size:.9rem;}}
    .dir-step{{background:{t['surface']};border-left:3px solid {t['accent']};
        border-radius:0 10px 10px 0;padding:.45rem .85rem;margin:.25rem 0;font-size:.86rem;}}
    .fc-card{{background:{t['card']};border:1px solid {t['border']};border-radius:12px;
        padding:.85rem .4rem;text-align:center;transition:transform .2s;}}
    .fc-card:hover{{transform:scale(1.04);}}
    .eta-bar{{background:{t['border']};border-radius:10px;overflow:hidden;height:9px;margin:.4rem 0;}}
    .eta-fill{{height:9px;border-radius:10px;background:{t['header_grad']};
        animation:etaMove 2.2s ease-in-out infinite alternate;}}
    @keyframes etaMove{{from{{width:25%}}to{{width:88%}}}}
    .profile-card{{background:{t['card']};border:2px solid {t['accent']}44;border-radius:18px;padding:1.4rem;}}
    .med-reminder{{background:{t['surface']};border:1px solid {t['warning']}44;border-radius:14px;
        padding:1rem;margin:.5rem 0;border-left:3px solid {t['warning']};}}
    .ai-badge{{display:inline-block;background:{t['header_grad']};color:white;
        border-radius:20px;padding:.2rem .75rem;font-size:.72rem;font-weight:700;margin-left:.4rem;}}
    </style>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
NOMINATIM_URL = "https://nominatim.openstreetmap.org"
WEATHER_URL   = "https://api.open-meteo.com/v1/forecast"
AQI_URL       = "https://air-quality-api.open-meteo.com/v1/air-quality"
OSRM_BASE     = "https://router.project-osrm.org/route/v1"

OVERPASS_SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

WEATHER_CODES = {
    0:("☀️","Clear sky"),1:("🌤","Mainly clear"),2:("⛅","Partly cloudy"),
    3:("☁️","Overcast"),45:("🌫","Foggy"),48:("🌫","Rime fog"),
    51:("🌦","Light drizzle"),53:("🌦","Moderate drizzle"),55:("🌧","Dense drizzle"),
    61:("🌧","Slight rain"),63:("🌧","Moderate rain"),65:("🌧","Heavy rain"),
    71:("🌨","Slight snow"),73:("🌨","Moderate snow"),75:("❄️","Heavy snow"),
    80:("🌦","Light showers"),81:("🌧","Moderate showers"),82:("⛈","Violent showers"),
    95:("⛈","Thunderstorm"),96:("⛈","Thunderstorm+hail"),99:("⛈","Heavy hail"),
}

HEALTH_TIPS = {
    "Diabetes":     ["🥗 Low-glycemic diet — veggies, whole grains, lean protein.",
                     "🚶 Walk 30 min daily — boosts insulin sensitivity.",
                     "💧 Stay hydrated; dehydration raises blood sugar.",
                     "📊 Monitor blood glucose twice daily minimum.",
                     "😴 7–8 hours sleep; poor sleep raises HbA1c.",
                     "🚭 Smoking doubles diabetes complication risk."],
    "Hypertension": ["🧂 Limit sodium < 2,300 mg/day.",
                     "🫀 DASH diet: fruits, veggies, low-fat dairy.",
                     "🧘 Mindfulness & yoga reduce BP significantly.",
                     "🚶 150 min moderate aerobic activity per week.",
                     "⚖️ Losing 5 kg lowers systolic BP by 5–10 mmHg."],
    "Heart Attack": ["💊 Take medications consistently; never skip.",
                     "🚭 Quitting smoking halves 2nd heart attack risk.",
                     "🐟 Omega-3 rich foods: salmon, walnuts, flaxseed.",
                     "🏃 Cardiac rehab reduces mortality 20–25%.",
                     "📅 Regular cardiology follow-ups are critical."],
    "Asthma":       ["🌬 Keep rescue inhaler accessible at all times.",
                     "🌿 Avoid triggers: dust, pollen, pets, smoke.",
                     "💨 Use peak-flow meter daily.",
                     "🏠 HEPA air purifiers indoors.",
                     "🌡 Check AQI before outdoor exercise."],
    "Migraine":     ["📓 Keep headache diary to identify triggers.",
                     "💧 Drink 2.5 L water/day — dehydration is top trigger.",
                     "😴 Consistent sleep times even weekends.",
                     "🧊 Cold compress + dark room during attack.",
                     "🧘 Biofeedback & CBT reduce frequency."],
    "COVID-19":     ["🏠 Isolate for at least 5 days from symptom onset.",
                     "💊 Consult doctor for antivirals if high risk.",
                     "🌡 Monitor oxygen saturation — below 94% seek help.",
                     "💧 Stay hydrated, rest completely.",
                     "🫁 Post-COVID: breathing exercises aid recovery."],
    "Dengue":       ["🦟 Use mosquito repellent and nets, especially dawn/dusk.",
                     "💧 Drink lots of fluids — ORS, coconut water.",
                     "🌡 Monitor platelet count if fever lasts >3 days.",
                     "🚫 Avoid aspirin/ibuprofen — use paracetamol only.",
                     "🏥 Seek immediate care for warning signs: severe abdominal pain."],
    "Default":      ["🥤 8–10 glasses of water daily.",
                     "🛌 7–9 hours quality sleep.",
                     "🥦 Eat a rainbow of vegetables.",
                     "🏃 150 min moderate activity per week.",
                     "🩺 Annual preventive check-ups even when well.",
                     "🧠 Mental health matters — seek support when needed."],
}

EMERGENCY_CONTACTS = {
    "🆘 Emergency": "112", "🚑 Ambulance": "108",
    "🚔 Police": "100", "🔥 Fire": "101",
    "👩 Women": "1091", "👶 Child": "1098",
    "🌪 NDMA": "1078", "☠️ Poison": "1800-11-6117",
    "🧠 Mental": "iCall 9152987821", "❤️ Suicide": "Vandrevala 1860-2662-345",
}

AMENITY_COLORS = {
    "hospital":"#ef4444","clinic":"#3b82f6","doctors":"#8b5cf6",
    "pharmacy":"#10b981","laboratory":"#f59e0b","dentist":"#ec4899",
    "healthcare":"#06b6d4","nursing_home":"#f97316","medical_centre":"#84cc16",
    "blood_bank":"#dc2626","chemist":"#10b981","doctor":"#8b5cf6",
}
AMENITY_ICONS = {
    "hospital":"🏥","clinic":"🏨","doctors":"👨‍⚕️","pharmacy":"💊",
    "laboratory":"🔬","dentist":"🦷","healthcare":"🩺","nursing_home":"🏠",
    "medical_centre":"🏪","blood_bank":"🩸","chemist":"💊","doctor":"👨‍⚕️",
}
BLOOD_GROUPS = ["Any","A+","A-","B+","B-","O+","O-","AB+","AB-"]

# ─────────────────────────────────────────────────────────────────────────────
# OPENING HOURS PARSER
# ─────────────────────────────────────────────────────────────────────────────
def parse_open_status(opening_hours: str) -> str:
    if not opening_hours or opening_hours in ["—", "", None]:
        return "unknown"
    if "24/7" in opening_hours:
        return "open"
    try:
        import re
        now  = datetime.now()
        hour = now.hour + now.minute / 60
        times = re.findall(r'(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})', opening_hours)
        if times:
            for sh, sm, eh, em in times:
                s = int(sh)+int(sm)/60
                e = int(eh)+int(em)/60
                if s <= hour <= e:
                    return "open"
            return "closed"
    except Exception:
        pass
    return "unknown"

# ─────────────────────────────────────────────────────────────────────────────
# GEMINI AI HELPER
# ─────────────────────────────────────────────────────────────────────────────
def call_gemini(messages: list, system: str = "", model: str = "gemini-1.5-flash") -> str:
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return "⚠️ Set GEMINI_API_KEY in your .env to enable AI features."
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        gmodel = genai.GenerativeModel(model)
        prompt = system + "\n\n"
        for m in messages:
            role = "User" if m["role"] == "user" else "Assistant"
            prompt += f"{role}: {m['content']}\n"
        prompt += "Assistant:"
        response = gmodel.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=2048,
                temperature=0.7,
            )
        )
        return response.text
    except Exception as e:
        return f"AI Error: {str(e)[:200]}"

def gemini_compare_hospitals(hospitals: list, user_query: str = "") -> str:
    """Use Gemini to provide intelligent hospital comparison with full analysis."""
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    hospital_info = "\n".join([
        f"Hospital {i+1}: {h.get('name','?')}\n"
        f"  Type: {h.get('amenity','?')}\n"
        f"  Distance: {h.get('Distance_km','?')} km\n"
        f"  Phone: {h.get('phone','—')}\n"
        f"  Beds: {h.get('beds','—')}\n"
        f"  Hours: {h.get('opening_hours','—')}\n"
        f"  Emergency: {h.get('emergency','—')}\n"
        f"  Wheelchair: {h.get('wheelchair','—')}\n"
        f"  Speciality: {h.get('speciality','—')}\n"
        f"  Operator: {h.get('operator','—')}\n"
        f"  Status: {h.get('open_status','unknown')}\n"
        f"  Blood Bank: {h.get('blood_bank','—')}\n"
        f"  Address: {h.get('addr_full','—')}"
        for i, h in enumerate(hospitals)
    ])
    prompt = f"""You are a medical facility expert analyzing hospitals for a patient.
{f'User query/need: {user_query}' if user_query else ''}

Hospital Data:
{hospital_info}

Provide a COMPREHENSIVE comparison covering:
1. **Quick Summary** — One sentence about each hospital's main strength
2. **Best For** — What type of patient/emergency each hospital is best suited for
3. **Accessibility Score** — Rate each 1-10 based on location, hours, wheelchair access
4. **Emergency Readiness** — Which is best for emergencies and why
5. **Overall Recommendation** — Which one to choose and when
6. **Key Differences** — 3-4 bullet points of critical differences
7. **Red Flags** — Any concerns about any hospital

Keep it structured, practical, and under 400 words. Use emojis for readability."""
    return call_gemini([{"role":"user","content":prompt}], system="You are a medical facility comparison expert. Be precise, helpful, and structured.")

def gemini_search_hospitals(query: str, location: str = "") -> str:
    """Ask Gemini to recommend known hospitals based on name/specialty search."""
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    prompt = f"""A user is searching for: "{query}" {f'near {location}' if location else ''}.

List the top 5-7 well-known hospitals or healthcare facilities that match this search.
For each provide:
- Hospital name
- Type (government/private/trust)
- Known specialties
- Any notable facts

Also suggest what specialty they should search for based on their query.
Keep response under 300 words. Use bullet points. Be helpful."""
    return call_gemini([{"role":"user","content":prompt}])

# ─────────────────────────────────────────────────────────────────────────────
# API HELPERS
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=600)
def osm_geocode(place: str) -> Optional[Tuple[float, float]]:
    for q in [place, place+" city", place+" centre"]:
        try:
            r = requests.get(f"{NOMINATIM_URL}/search",
                params={"q":q,"format":"json","limit":1,"addressdetails":1},
                headers={"User-Agent":"MediFindPro/6.0"}, timeout=12)
            d = r.json()
            if d:
                return float(d[0]["lat"]), float(d[0]["lon"])
        except Exception:
            pass
    return None

@st.cache_data(ttl=600)
def osm_reverse(lat: float, lon: float) -> str:
    try:
        r = requests.get(f"{NOMINATIM_URL}/reverse",
            params={"lat":lat,"lon":lon,"format":"json"},
            headers={"User-Agent":"MediFindPro/6.0"}, timeout=8)
        a = r.json().get("address", {})
        parts = [a.get("road",""), a.get("suburb",""), a.get("city",""), a.get("state","")]
        return ", ".join(p for p in parts if p) or f"{lat:.4f}, {lon:.4f}"
    except Exception:
        return f"{lat:.4f}, {lon:.4f}"

@st.cache_data(ttl=300)
def fetch_osm_facilities(lat: float, lon: float, radius_m: int = 15000) -> List[Dict]:
    queries = [
        f"""[out:json][timeout:60];
(
  node["amenity"~"hospital|clinic|doctors|pharmacy|laboratory|dentist|healthcare|nursing_home|medical_centre|blood_bank"](around:{radius_m},{lat},{lon});
  way["amenity"~"hospital|clinic|doctors|pharmacy|laboratory|dentist|healthcare|nursing_home|medical_centre"](around:{radius_m},{lat},{lon});
  relation["amenity"~"hospital|clinic|pharmacy"](around:{radius_m},{lat},{lon});
);
out center tags;""",
        f"""[out:json][timeout:60];
(
  node["healthcare"](around:{radius_m},{lat},{lon});
  way["healthcare"](around:{radius_m},{lat},{lon});
  node["shop"="chemist"](around:{min(radius_m,15000)},{lat},{lon});
  way["shop"="chemist"](around:{min(radius_m,15000)},{lat},{lon});
  node["building"="hospital"](around:{radius_m},{lat},{lon});
  way["building"="hospital"](around:{radius_m},{lat},{lon});
);
out center tags;""",
        f"""[out:json][timeout:60];
(
  node["name"~"[Hh]ospital|[Cc]linic|[Mm]edical|[Pp]harma|[Cc]hemist|[Nn]ursing"](around:{min(radius_m,20000)},{lat},{lon});
  way["name"~"[Hh]ospital|[Cc]linic|[Mm]edical"](around:{min(radius_m,20000)},{lat},{lon});
  node["emergency"="yes"](around:{radius_m},{lat},{lon});
);
out center tags;""",
    ]
    seen, results = set(), []
    for query in queries:
        data = None
        for server in OVERPASS_SERVERS:
            try:
                r = requests.post(server, data={"data":query}, timeout=50,
                                  headers={"User-Agent":"MediFindPro/6.0"})
                if r.status_code == 200:
                    data = r.json()
                    break
            except Exception:
                continue
        if not data:
            continue
        for el in data.get("elements", []):
            tags = el.get("tags", {})
            clat = el.get("lat") or (el.get("center") or {}).get("lat")
            clon = el.get("lon") or (el.get("center") or {}).get("lon")
            if not clat or not clon:
                continue
            name = (tags.get("name") or tags.get("name:en") or tags.get("operator") or "Unnamed Facility").strip()
            key  = f"{name[:28]}_{round(float(clat),3)}_{round(float(clon),3)}"
            if key in seen:
                continue
            seen.add(key)
            amenity = tags.get("amenity") or tags.get("healthcare")
            if not amenity and tags.get("shop") == "chemist":      amenity = "pharmacy"
            if not amenity and tags.get("building") == "hospital": amenity = "hospital"
            if not amenity and tags.get("office") == "doctor":     amenity = "doctors"
            if not amenity and tags.get("emergency") == "yes":     amenity = "hospital"
            if not amenity:
                nm = name.lower()
                if "hospital" in nm or "infirmary" in nm: amenity = "hospital"
                elif "clinic" in nm: amenity = "clinic"
                elif "pharma" in nm or "chemist" in nm:  amenity = "pharmacy"
                else: amenity = "clinic"
            oh = tags.get("opening_hours", "—")
            results.append({
                "name":          name,
                "lat":           float(clat),
                "lon":           float(clon),
                "amenity":       amenity,
                "phone":         tags.get("phone") or tags.get("contact:phone") or "—",
                "website":       tags.get("website") or tags.get("contact:website") or "",
                "beds":          tags.get("beds", "—"),
                "opening_hours": oh,
                "open_status":   parse_open_status(oh),
                "emergency":     tags.get("emergency", "—"),
                "operator":      tags.get("operator", "—"),
                "wheelchair":    tags.get("wheelchair", "—"),
                "speciality":    tags.get("healthcare:speciality", "—"),
                "blood_bank":    "yes" if "blood" in name.lower() or amenity == "blood_bank" else tags.get("blood_bank","no"),
                "addr_full":     ", ".join(filter(None, [
                    tags.get("addr:housenumber",""), tags.get("addr:street",""),
                    tags.get("addr:city",""), tags.get("addr:state",""),
                ])) or "—",
                "email":         tags.get("email") or tags.get("contact:email") or "—",
                "fee":           tags.get("fee", "—"),
                "level":         tags.get("level", "—"),
            })
    return results

@st.cache_data(ttl=600)
def fetch_weather(lat: float, lon: float) -> Optional[Dict]:
    try:
        r = requests.get(WEATHER_URL, params={
            "latitude":lat,"longitude":lon,"current_weather":True,
            "hourly":"relative_humidity_2m,apparent_temperature,precipitation_probability,windspeed_10m",
            "daily":"weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max,uv_index_max",
            "forecast_days":5,"timezone":"auto",
        }, timeout=12)
        return r.json()
    except Exception:
        return None

@st.cache_data(ttl=600)
def fetch_aqi(lat: float, lon: float) -> Optional[Dict]:
    try:
        r = requests.get(AQI_URL, params={
            "latitude":lat,"longitude":lon,
            "hourly":"pm2_5,pm10,european_aqi,us_aqi",
            "forecast_days":1,"timezone":"auto",
        }, timeout=12)
        return r.json()
    except Exception:
        return None

@st.cache_data(ttl=120)
def fetch_route(from_lat, from_lon, to_lat, to_lon, mode="driving"):
    try:
        url  = f"{OSRM_BASE}/{mode}/{from_lon},{from_lat};{to_lon},{to_lat}"
        r    = requests.get(url, params={"overview":"full","steps":"true","geometries":"geojson"}, timeout=15)
        data = r.json()
        if data.get("code") != "Ok":
            return None
        route = data["routes"][0]
        steps = []
        for leg in route.get("legs", []):
            for step in leg.get("steps", []):
                m    = step.get("maneuver", {})
                dist = step.get("distance", 0)
                if dist > 0:
                    steps.append({
                        "instr": f"{m.get('type','')} {m.get('modifier','')}".strip().title(),
                        "road":  step.get("name",""),
                        "dist":  dist,
                        "type":  m.get("type",""),
                    })
        coords = [[c[1], c[0]] for c in route.get("geometry",{}).get("coordinates",[])]
        return {
            "distance_km":  round(route["distance"]/1000, 2),
            "duration_min": round(route["duration"]/60, 1),
            "steps":        steps,
            "coords":       coords,
        }
    except Exception:
        return None

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2-p1)/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(math.radians(lon2-lon1)/2)**2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def generate_pdf(hospitals, location):
    try:
        from fpdf import FPDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_font("Helvetica","B",18)
        pdf.set_text_color(37,99,235)
        pdf.cell(0,12,"MediFindPro v6 — Hospital Report",ln=True,align="C")
        pdf.set_font("Helvetica","",9)
        pdf.set_text_color(100,100,100)
        pdf.cell(0,6,f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}  |  Location: {location}",ln=True,align="C")
        pdf.ln(4)
        for i, h in enumerate(hospitals[:25], 1):
            pdf.set_font("Helvetica","B",11)
            pdf.set_text_color(30,30,30)
            pdf.cell(0,7,f"{i}. {str(h.get('name','?'))[:70]}",ln=True)
            pdf.set_font("Helvetica","",8)
            pdf.set_text_color(80,80,80)
            for d in [
                f"Type: {h.get('amenity','—')}  |  Status: {h.get('open_status','—')}",
                f"Phone: {h.get('phone','—')}  |  Email: {h.get('email','—')}",
                f"Beds: {h.get('beds','—')}  |  Distance: {h.get('Distance_km','—')} km",
                f"Hours: {h.get('opening_hours','—')}",
                f"Address: {h.get('addr_full','—')}",
            ]:
                pdf.cell(8); pdf.cell(0,4,d,ln=True)
            pdf.ln(2)
        return bytes(pdf.output())
    except Exception:
        return b""

# ─────────────────────────────────────────────────────────────────────────────
# MEGA LEAFLET MAP v6 — with layer toggles, car icon in directions, recenter
# ─────────────────────────────────────────────────────────────────────────────
def render_leaflet_map(
    facilities: List[Dict],
    user_coords: Tuple[float, float],
    height: int = 580,
    map_style: str = "dark",
    route_coords: Optional[List] = None,
    show_isochrone: bool = False,
    direction_mode: bool = False,
    dest_coords: Optional[Tuple] = None,
) -> None:
    t = get_theme()
    facilities_json = json.dumps([
        {
            "name":    f["name"],
            "lat":     f["lat"],
            "lon":     f["lon"],
            "amenity": f.get("amenity","clinic"),
            "phone":   f.get("phone","—"),
            "hours":   f.get("opening_hours","—"),
            "status":  f.get("open_status","unknown"),
            "beds":    f.get("beds","—"),
            "dist":    f.get("Distance_km","?"),
            "addr":    f.get("addr_full","—"),
            "emg":     f.get("emergency","—"),
            "wc":      f.get("wheelchair","—"),
            "rating":  st.session_state.get("ratings",{}).get(f["name"],0),
            "email":   f.get("email","—"),
            "fee":     f.get("fee","—"),
        }
        for f in facilities
    ])
    route_json = json.dumps(route_coords or [])
    ulat, ulon = user_coords
    dest_json  = json.dumps(list(dest_coords) if dest_coords else [])
    init_layer = "dark" if map_style == "dark" else "light"
    iso_js     = "true" if show_isochrone else "false"
    dir_mode   = "true" if direction_mode else "false"

    html_code = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css">
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css">
<link rel="stylesheet" href="https://unpkg.com/leaflet-minimap@3.6.1/dist/Control.MiniMap.min.css">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#0d1117;font-family:system-ui,sans-serif;overflow:hidden}}
#map{{width:100%;height:{height}px}}

/* Layer panel */
.layer-panel{{position:absolute;top:10px;right:10px;z-index:900;
  background:rgba(13,17,23,.95);border:1px solid #30363d;border-radius:12px;
  overflow:hidden;backdrop-filter:blur(12px);min-width:160px}}
.layer-header{{padding:7px 13px;font-size:11px;font-weight:700;color:#8b949e;
  text-transform:uppercase;letter-spacing:.08em;border-bottom:1px solid #30363d}}
.lbtn{{display:flex;align-items:center;gap:8px;padding:7px 13px;cursor:pointer;
  font-size:12px;font-weight:600;color:#e6edf3;border-bottom:1px solid #21262d;
  transition:background .12s;user-select:none}}
.lbtn:last-child{{border-bottom:none}}
.lbtn:hover{{background:rgba(88,166,255,.15)}}
.lbtn.active{{color:#58a6ff;background:rgba(88,166,255,.1)}}
.ldot{{width:10px;height:10px;border-radius:50%;flex-shrink:0}}
.toggle-switch{{width:32px;height:16px;border-radius:8px;border:none;cursor:pointer;
  position:relative;margin-left:auto;transition:background .2s;}}
.toggle-switch.on{{background:#3fb950;}}
.toggle-switch.off{{background:#4d4d4d;}}
.toggle-knob{{position:absolute;top:2px;width:12px;height:12px;border-radius:50%;
  background:white;transition:left .2s;}}
.toggle-switch.on .toggle-knob{{left:17px;}}
.toggle-switch.off .toggle-knob{{left:2px;}}

/* FAB */
.fab-wrap{{position:absolute;bottom:28px;right:12px;z-index:900;display:flex;flex-direction:column;gap:8px}}
.fab{{width:42px;height:42px;border-radius:50%;border:none;cursor:pointer;
  display:flex;align-items:center;justify-content:center;font-size:18px;
  box-shadow:0 4px 16px rgba(0,0,0,.5);transition:all .2s;}}
.fab-loc{{background:#4ade80;color:#fff}}
.fab-loc:hover{{transform:scale(1.1);background:#22c55e}}
.fab-heat{{background:#f59e0b;color:#fff}}
.fab-heat:hover{{transform:scale(1.1)}}
.fab-iso{{background:#8b5cf6;color:#fff}}
.fab-iso:hover{{transform:scale(1.1)}}
.fab-fit{{background:#58a6ff;color:#fff}}
.fab-fit:hover{{transform:scale(1.1)}}

/* Search area btn */
.search-area-btn{{position:absolute;top:10px;left:50%;transform:translateX(-50%);
  z-index:900;background:#1c2128;color:#58a6ff;border:1.5px solid #58a6ff;
  border-radius:20px;padding:6px 16px;font-size:12px;font-weight:700;cursor:pointer;
  display:none;backdrop-filter:blur(6px);transition:all .2s}}
.search-area-btn:hover{{background:#58a6ff;color:#fff}}

/* Speed indicator for directions */
.speed-badge{{position:absolute;bottom:100px;left:12px;z-index:900;
  background:rgba(13,17,23,.9);border:2px solid #4ade80;border-radius:50%;
  width:60px;height:60px;display:none;align-items:center;justify-content:center;
  flex-direction:column;backdrop-filter:blur(6px)}}
.speed-num{{font-size:18px;font-weight:900;color:#4ade80;line-height:1}}
.speed-unit{{font-size:9px;color:#8b949e;margin-top:1px}}

/* Progress bar for route */
.route-progress{{position:absolute;bottom:10px;left:12px;right:60px;z-index:900;
  background:rgba(13,17,23,.9);border:1px solid #30363d;border-radius:12px;
  padding:8px 14px;display:none;backdrop-filter:blur(6px)}}
.rp-title{{font-size:11px;color:#8b949e;font-weight:600}}
.rp-bar{{height:6px;background:#21262d;border-radius:3px;margin:5px 0 3px}}
.rp-fill{{height:6px;border-radius:3px;background:linear-gradient(90deg,#58a6ff,#3fb950);
  transition:width .5s ease}}
.rp-info{{display:flex;justify-content:space-between;font-size:11px}}

/* Popups */
.leaflet-popup-content-wrapper{{background:#1c2128 !important;color:#e6edf3 !important;
  border:1px solid #30363d !important;border-radius:14px !important;
  box-shadow:0 8px 32px rgba(0,0,0,.6) !important}}
.leaflet-popup-tip{{background:#1c2128 !important}}
.leaflet-popup-content{{margin:12px 14px !important;min-width:210px}}
.pname{{font-weight:800;font-size:14px;margin-bottom:6px;color:#e6edf3}}
.prow{{font-size:12px;color:#8b949e;margin:3px 0}}
.prow b{{color:#e6edf3}}
.pbtn{{display:inline-block;margin-top:8px;margin-right:5px;padding:5px 12px;
  border-radius:8px;border:none;cursor:pointer;font-size:12px;font-weight:700;
  text-decoration:none}}
.pbtn-dir{{background:#58a6ff;color:#fff}}
.pbtn-wa{{background:#25d366;color:#fff}}
.pbtn-call{{background:#ef4444;color:#fff}}
.pstatus-open{{color:#3fb950;font-weight:700;font-size:11px}}
.pstatus-closed{{color:#f85149;font-weight:700;font-size:11px}}
.pstatus-unknown{{color:#d29922;font-weight:700;font-size:11px}}

/* GPS pulse */
@keyframes gpsPulse{{0%{{transform:scale(1);opacity:.8}}100%{{transform:scale(2.8);opacity:0}}}}
.gps-pulse{{animation:gpsPulse 2s ease-out infinite}}

/* Car animation */
@keyframes carBounce{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-3px)}}}}
.car-marker{{animation:carBounce 1s ease-in-out infinite;font-size:20px}}
</style>
</head>
<body>
<div id="map"></div>

<!-- Layer Panel with Toggles -->
<div class="layer-panel" id="layerPanel">
  <div class="layer-header">🗺 Map Layers</div>
  <div class="lbtn active" onclick="swL('dark',this)"><div class="ldot" style="background:#1c2128;border:1px solid #444"></div>Dark</div>
  <div class="lbtn" onclick="swL('light',this)"><div class="ldot" style="background:#f0f6ff;border:1px solid #aaa"></div>Light</div>
  <div class="lbtn" onclick="swL('sat',this)"><div class="ldot" style="background:#2d4a3e"></div>Satellite</div>
  <div class="lbtn" onclick="swL('topo',this)"><div class="ldot" style="background:#b8d8a0"></div>Topo</div>
  <div class="layer-header" style="margin-top:4px">📍 Facility Types</div>
  <div class="lbtn" id="tog_hospital" onclick="toggleType('hospital',this)">🏥 Hospitals <button class="toggle-switch on" id="sw_hospital"><div class="toggle-knob"></div></button></div>
  <div class="lbtn" id="tog_pharmacy" onclick="toggleType('pharmacy',this)">💊 Pharmacies <button class="toggle-switch on" id="sw_pharmacy"><div class="toggle-knob"></div></button></div>
  <div class="lbtn" id="tog_clinic" onclick="toggleType('clinic',this)">🏨 Clinics <button class="toggle-switch on" id="sw_clinic"><div class="toggle-knob"></div></button></div>
  <div class="lbtn" id="tog_doctors" onclick="toggleType('doctors',this)">👨‍⚕️ Doctors <button class="toggle-switch on" id="sw_doctors"><div class="toggle-knob"></div></button></div>
  <div class="lbtn" id="tog_laboratory" onclick="toggleType('laboratory',this)">🔬 Labs <button class="toggle-switch off" id="sw_laboratory" style="background:#4d4d4d"><div class="toggle-knob"></div></button></div>
  <div class="lbtn" id="tog_dentist" onclick="toggleType('dentist',this)">🦷 Dentists <button class="toggle-switch off" id="sw_dentist" style="background:#4d4d4d"><div class="toggle-knob"></div></button></div>
  <div class="lbtn" id="tog_blood_bank" onclick="toggleType('blood_bank',this)">🩸 Blood Banks <button class="toggle-switch on" id="sw_blood_bank"><div class="toggle-knob"></div></button></div>
</div>

<!-- Search area -->
<button class="search-area-btn" id="searchAreaBtn" onclick="searchThisArea()">🔍 Search This Area</button>

<!-- FABs -->
<div class="fab-wrap">
  <button class="fab fab-loc" title="Recenter" onclick="recenter()">📍</button>
  <button class="fab fab-heat" title="Toggle Heatmap" onclick="toggleHeat()">🔥</button>
  <button class="fab fab-iso" title="Drive-Time Rings" onclick="toggleIso()">⏱</button>
  <button class="fab fab-fit" title="Fit all markers" onclick="fitAll()">🗺</button>
</div>

<!-- Speed badge (directions) -->
<div class="speed-badge" id="speedBadge">
  <div class="speed-num" id="speedNum">0</div>
  <div class="speed-unit">km/h</div>
</div>

<!-- Route progress -->
<div class="route-progress" id="routeProgress">
  <div class="rp-title">🚗 En Route</div>
  <div class="rp-bar"><div class="rp-fill" id="rpFill" style="width:0%"></div></div>
  <div class="rp-info"><span id="rpDist">—</span><span id="rpTime">—</span></div>
</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<script src="https://unpkg.com/leaflet-minimap@3.6.1/dist/Control.MiniMap.min.js"></script>
<script src="https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js"></script>
<script>
const FACILITIES  = {facilities_json};
const ROUTE       = {route_json};
const ULAT        = {ulat};
const ULON        = {ulon};
const DEST        = {dest_json};
const SHOW_ISO    = {iso_js};
const DIR_MODE    = {dir_mode};

const COLORS = {{hospital:'#ef4444',clinic:'#3b82f6',pharmacy:'#10b981',
  laboratory:'#f59e0b',doctors:'#8b5cf6',dentist:'#ec4899',healthcare:'#06b6d4',
  nursing_home:'#f97316',medical_centre:'#84cc16',blood_bank:'#dc2626',chemist:'#10b981',doctor:'#8b5cf6'}};
const EMOJIS = {{hospital:'🏥',clinic:'🏨',pharmacy:'💊',laboratory:'🔬',
  doctors:'👨‍⚕️',dentist:'🦷',healthcare:'🩺',nursing_home:'🏠',medical_centre:'🏪',
  blood_bank:'🩸',chemist:'💊',doctor:'👨‍⚕️'}};

/* Type visibility state */
const typeVisible = {{hospital:true,pharmacy:true,clinic:true,doctors:true,
  laboratory:false,dentist:false,blood_bank:true,nursing_home:true,
  medical_centre:true,healthcare:true,chemist:true,doctor:true}};

/* Tile layers */
const tileLayers = {{
  dark:   L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{attribution:'© OSM © CARTO',maxZoom:19}}),
  light:  L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{attribution:'© OSM © CARTO',maxZoom:19}}),
  sat:    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}',{{attribution:'© Esri',maxZoom:19}}),
  topo:   L.tileLayer('https://{{s}}.tile.opentopomap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'© OpenTopoMap',maxZoom:17}}),
}};

let curL='dark', activeT=null, heatOn=false, isoOn=false;
let heatLayer=null, isoLayers=[], userMarker=null, userPulse=null;
let userLat=ULAT, userLon=ULON, gpsWatch=null;
let carMarker=null, routeProgress=0;

const map = L.map('map',{{zoomControl:false,attributionControl:true}}).setView([ULAT,ULON],14);
activeT = tileLayers[curL].addTo(map);
L.control.zoom({{position:'bottomright'}}).addTo(map);

/* Minimap */
const miniTile = L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{attribution:''}});
new L.Control.MiniMap(miniTile,{{toggleDisplay:true,position:'bottomleft',width:120,height:80,zoomLevelOffset:-5}}).addTo(map);

/* Cluster */
const mcluster = L.markerClusterGroup({{
  chunkedLoading:true,spiderfyOnMaxZoom:true,showCoverageOnHover:false,maxClusterRadius:50,
  iconCreateFunction(c){{
    const n=c.getChildCount(),sz=n<10?30:n<50?36:44;
    return L.divIcon({{
      html:`<div style="width:${{sz}}px;height:${{sz}}px;background:#58a6ff;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:${{Math.round(sz*.4)}}px;border:3px solid rgba(255,255,255,.4);box-shadow:0 2px 14px rgba(0,0,0,.5)">${{n}}</div>`,
      className:'',iconSize:[sz,sz]
    }});
  }}
}});
map.addLayer(mcluster);

/* Per-type layer groups */
const typeLayers = {{}};
const typeGroups = {{}};

/* Icon factory */
function mkIcon(type,status){{
  const c=COLORS[type]||'#3b82f6';
  const e=EMOJIS[type]||'🏥';
  const sz=32;
  const ring=status==='open'?'#3fb950':status==='closed'?'#f85149':'#d29922';
  return L.divIcon({{
    html:`<div style="width:${{sz}}px;height:${{sz}}px;background:${{c}};border-radius:50% 50% 50% 4px;transform:rotate(-45deg);border:3px solid ${{ring}};box-shadow:0 3px 14px rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center"><span style="transform:rotate(45deg);font-size:14px;line-height:1">${{e}}</span></div>`,
    className:'',iconSize:[sz,sz],iconAnchor:[sz/2,sz]
  }});
}}

/* Build markers by type */
FACILITIES.forEach(f=>{{
  const amenityGroup = f.amenity.replace('_',' ').split(' ')[0]; // normalize
  const actualType   = f.amenity;
  const color = COLORS[f.amenity]||'#3b82f6';
  const emoji = EMOJIS[f.amenity]||'🏥';
  const dist  = typeof f.dist==='number'?f.dist.toFixed(1)+' km':String(f.dist)+' km';
  const gmap  = `https://www.google.com/maps/search/?api=1&query=${{f.lat}},${{f.lon}}`;
  const waMsg = encodeURIComponent(`🚨 Emergency!\\nHospital: ${{f.name}}\\nAddr: ${{f.addr}}\\nPhone: ${{f.phone}}\\nMaps: ${{gmap}}`);
  const waUrl = `https://wa.me/?text=${{waMsg}}`;
  const stars = '⭐'.repeat(Math.round(f.rating||0));
  const stCls = f.status==='open'?'pstatus-open':f.status==='closed'?'pstatus-closed':'pstatus-unknown';
  const stTxt = f.status==='open'?'🟢 Open Now':f.status==='closed'?'🔴 Closed':'🟡 Unknown';
  const marker = L.marker([f.lat,f.lon],{{icon:mkIcon(f.amenity,f.status)}});
  marker.bindPopup(`
    <div class="pname">${{emoji}} ${{f.name}}</div>
    <div class="${{stCls}}">${{stTxt}}</div>
    <div class="prow"><span style="color:${{color}};font-weight:700">${{f.amenity}}</span> · ${{dist}}</div>
    ${{f.phone&&f.phone!=='—'?'<div class="prow">📞 <b>'+f.phone+'</b></div>':''}}
    ${{f.hours&&f.hours!=='—'?'<div class="prow">⏰ '+f.hours.slice(0,38)+'</div>':''}}
    ${{f.beds&&f.beds!=='—'?'<div class="prow">🛏 <b>'+f.beds+'</b> beds</div>':''}}
    ${{f.addr&&f.addr!=='—'?'<div class="prow">📍 '+f.addr.slice(0,55)+'</div>':''}}
    ${{f.emg&&f.emg!=='—'&&f.emg!=='no'?'<div class="prow" style="color:#f85149">🚨 Emergency Available</div>':''}}
    ${{f.fee&&f.fee!=='—'?'<div class="prow">💰 Fee: '+f.fee+'</div>':''}}
    ${{stars?'<div style="margin-top:4px">'+stars+'</div>':''}}
    <div style="margin-top:8px">
      <a href="${{gmap}}" target="_blank" class="pbtn pbtn-dir">🚗 Directions</a>
      ${{f.phone&&f.phone!=='—'?'<a href="tel:'+f.phone.replace(/\s/g,'')+'" class="pbtn pbtn-call">📞 Call</a>':''}}
      <a href="${{waUrl}}" target="_blank" class="pbtn pbtn-wa">📱 SOS</a>
    </div>
  `,{{maxWidth:290}});
  
  /* Group by amenity type for toggle */
  if(!typeGroups[f.amenity]) typeGroups[f.amenity] = [];
  typeGroups[f.amenity].push(marker);
  
  /* Normalize for toggle keys */
  let toggleKey = f.amenity;
  if(['chemist'].includes(f.amenity)) toggleKey='pharmacy';
  if(['doctor'].includes(f.amenity))  toggleKey='doctors';
  if(['nursing_home','medical_centre','healthcare'].includes(f.amenity)) toggleKey='clinic';
  
  if(typeVisible[toggleKey] !== false) {{
    mcluster.addLayer(marker);
  }}
}});

/* Layer type toggle */
function toggleType(type, el){{
  event.stopPropagation();
  typeVisible[type] = !typeVisible[type];
  const sw = document.getElementById('sw_'+type);
  if(sw){{
    sw.className = 'toggle-switch ' + (typeVisible[type]?'on':'off');
    sw.style.background = typeVisible[type]?'#3fb950':'#4d4d4d';
  }}
  /* Rebuild cluster */
  mcluster.clearLayers();
  FACILITIES.forEach((f,fi)=>{{
    let toggleKey=f.amenity;
    if(['chemist'].includes(f.amenity)) toggleKey='pharmacy';
    if(['doctor'].includes(f.amenity))  toggleKey='doctors';
    if(['nursing_home','medical_centre','healthcare'].includes(f.amenity)) toggleKey='clinic';
    /* Use a fallback if toggleKey not in typeVisible */
    const visible = typeVisible[toggleKey] !== false;
    if(visible){{
      /* Recreate the marker from scratch */
      const g=FACILITIES[fi];
      const color=COLORS[g.amenity]||'#3b82f6';
      const emoji=EMOJIS[g.amenity]||'🏥';
      const dist=typeof g.dist==='number'?g.dist.toFixed(1)+' km':String(g.dist)+' km';
      const gmap=`https://www.google.com/maps/search/?api=1&query=${{g.lat}},${{g.lon}}`;
      const waMsg=encodeURIComponent(`🚨 Emergency!\\nHospital: ${{g.name}}\\nPhone: ${{g.phone}}\\nMaps: ${{gmap}}`);
      const waUrl=`https://wa.me/?text=${{waMsg}}`;
      const stars='⭐'.repeat(Math.round(g.rating||0));
      const stCls=g.status==='open'?'pstatus-open':g.status==='closed'?'pstatus-closed':'pstatus-unknown';
      const stTxt=g.status==='open'?'🟢 Open Now':g.status==='closed'?'🔴 Closed':'🟡 Unknown';
      const mk=L.marker([g.lat,g.lon],{{icon:mkIcon(g.amenity,g.status)}});
      mk.bindPopup(`<div class="pname">${{emoji}} ${{g.name}}</div>
        <div class="${{stCls}}">${{stTxt}}</div>
        <div class="prow"><span style="color:${{color}};font-weight:700">${{g.amenity}}</span> · ${{dist}}</div>
        ${{g.phone&&g.phone!=='—'?'<div class="prow">📞 <b>'+g.phone+'</b></div>':''}}
        ${{g.beds&&g.beds!=='—'?'<div class="prow">🛏 <b>'+g.beds+'</b> beds</div>':''}}
        ${{g.addr&&g.addr!=='—'?'<div class="prow">📍 '+g.addr.slice(0,55)+'</div>':''}}
        ${{stars?'<div>'+stars+'</div>':''}}
        <div style="margin-top:8px">
          <a href="${{gmap}}" target="_blank" class="pbtn pbtn-dir">🚗 Directions</a>
          <a href="${{waUrl}}" target="_blank" class="pbtn pbtn-wa">📱 SOS</a>
        </div>`,{{maxWidth:290}});
      mcluster.addLayer(mk);
    }}
  }});
}}

/* Heat layer */
if(FACILITIES.length>0){{
  const heatPts=FACILITIES.map(f=>[f.lat,f.lon,0.6]);
  heatLayer=L.heatLayer(heatPts,{{radius:35,blur:25,maxZoom:16,
    gradient:{{0.2:'#3b82f6',0.5:'#f59e0b',0.8:'#ef4444'}}}});
}}

/* User location */
function drawUser(lat,lon){{
  if(userMarker) map.removeLayer(userMarker);
  if(userPulse)  map.removeLayer(userPulse);
  userPulse=L.circleMarker([lat,lon],{{radius:22,color:'#4ade80',fillColor:'#4ade80',fillOpacity:.12,weight:2,className:'gps-pulse'}}).addTo(map);
  userMarker=L.circleMarker([lat,lon],{{radius:9,color:'#fff',fillColor:'#4ade80',fillOpacity:1,weight:3}}).addTo(map)
    .bindPopup('<b>📍 Your Location</b>');
  userLat=lat;userLon=lon;
}}
drawUser(ULAT,ULON);

/* Destination marker */
if(DEST && DEST.length===2){{
  L.marker([DEST[0],DEST[1]],{{icon:L.divIcon({{
    html:'<div style="font-size:28px;filter:drop-shadow(0 2px 6px rgba(0,0,0,.5))">🏥</div>',
    className:'',iconSize:[34,34],iconAnchor:[17,34]
  }})}}).addTo(map).bindPopup('<b>🏥 Destination</b>');
}}

/* Car marker for directions */
if(DIR_MODE && ROUTE && ROUTE.length>0){{
  carMarker = L.marker([ROUTE[0][0],ROUTE[0][1]],{{icon:L.divIcon({{
    html:'<div class="car-marker">🚗</div>',
    className:'',iconSize:[28,28],iconAnchor:[14,14]
  }}),zIndexOffset:1000}}).addTo(map);
  
  /* Animate car along route */
  let carIdx=0;
  const totalPts=ROUTE.length;
  function animateCar(){{
    if(carIdx>=totalPts-1){{carIdx=0;}}
    carIdx++;
    const pt=ROUTE[carIdx];
    carMarker.setLatLng([pt[0],pt[1]]);
    /* Update progress */
    const pct=Math.round((carIdx/totalPts)*100);
    const el=document.getElementById('rpFill');
    if(el) el.style.width=pct+'%';
    setTimeout(animateCar,80);
  }}
  document.getElementById('routeProgress').style.display='block';
  animateCar();
}}

/* Live GPS */
function startGPS(){{
  if(!navigator.geolocation)return;
  if(gpsWatch) navigator.geolocation.clearWatch(gpsWatch);
  let lastLat=ULAT,lastLon=ULON,lastTime=Date.now();
  gpsWatch=navigator.geolocation.watchPosition(function(p){{
    const now=Date.now();
    const dt=(now-lastTime)/3600000;
    const dist=Math.sqrt(Math.pow((p.coords.latitude-lastLat)*111,2)+Math.pow((p.coords.longitude-lastLon)*111,2));
    const speed=dt>0?Math.round(dist/dt):0;
    document.getElementById('speedNum').textContent=Math.min(speed,200);
    lastLat=p.coords.latitude;lastLon=p.coords.longitude;lastTime=now;
    drawUser(p.coords.latitude,p.coords.longitude);
  }},null,{{enableHighAccuracy:true,timeout:10000,maximumAge:5000}});
}}
startGPS();

if(DIR_MODE){{
  document.getElementById('speedBadge').style.display='flex';
}}

function recenter(){{
  if(navigator.geolocation){{
    navigator.geolocation.getCurrentPosition(function(p){{
      drawUser(p.coords.latitude,p.coords.longitude);
      map.flyTo([p.coords.latitude,p.coords.longitude],16,{{duration:1.2,easeLinearity:.25}});
    }},function(){{map.flyTo([userLat,userLon],16,{{duration:1.2}});}},{{enableHighAccuracy:true,timeout:8000}});
  }}else{{map.flyTo([userLat,userLon],16,{{duration:1.2}});}}
}}

function fitAll(){{
  if(FACILITIES.length===0){{map.flyTo([ULAT,ULON],14);return;}}
  const bounds=mcluster.getBounds();
  if(bounds.isValid()) map.flyToBounds(bounds,{{padding:[50,50],maxZoom:16,duration:1}});
}}

function toggleHeat(){{
  if(!heatLayer)return;
  if(heatOn){{map.removeLayer(heatLayer);map.addLayer(mcluster);heatOn=false;}}
  else{{map.removeLayer(mcluster);map.addLayer(heatLayer);heatOn=true;}}
}}

function toggleIso(){{
  if(isoOn){{isoLayers.forEach(l=>map.removeLayer(l));isoLayers=[];isoOn=false;return;}}
  const mins=[5,10,20],colors=['#3fb950','#f59e0b','#ef4444'];
  mins.forEach((m,i)=>{{
    const r=(40*1000/60)*m;
    const c=L.circle([userLat,userLon],{{radius:r,color:colors[i],fillColor:colors[i],fillOpacity:.07,weight:2,dashArray:'6,4'}}).addTo(map);
    const lbl=L.marker([userLat,userLon-r/111320],{{icon:L.divIcon({{html:`<div style="background:${{colors[i]}};color:#fff;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:700;white-space:nowrap">${{m}} min</div>`,className:''}})}}).addTo(map);
    isoLayers.push(c,lbl);
  }});
  isoOn=true;
}}

/* Search this area */
let panTimer=null;
map.on('moveend',function(){{
  clearTimeout(panTimer);
  panTimer=setTimeout(function(){{document.getElementById('searchAreaBtn').style.display='block';}},700);
}});
function searchThisArea(){{
  const c=map.getCenter();
  document.getElementById('searchAreaBtn').style.display='none';
  try{{window.parent.postMessage({{type:'medifind_search_area',lat:c.lat,lon:c.lng}},'*');}}catch(e){{}}
}}

/* Layer switcher */
function swL(name,el){{
  if(curL===name)return;
  map.removeLayer(activeT);
  activeT=tileLayers[name].addTo(map);
  activeT.bringToBack();
  curL=name;
  document.querySelectorAll('.lbtn[onclick^="swL"]').forEach(b=>b.classList.remove('active'));
  el.classList.add('active');
}}

/* Route drawing */
if(ROUTE&&ROUTE.length>0){{
  L.polyline(ROUTE,{{color:'#58a6ff',weight:6,opacity:.9,dashArray:null}}).addTo(map);
  /* Shadow line */
  L.polyline(ROUTE,{{color:'#000',weight:9,opacity:.2}}).addTo(map).bringToBack();
  const bounds=L.latLngBounds(ROUTE);
  map.fitBounds(bounds,{{padding:[60,60]}});
}}

if(SHOW_ISO) toggleIso();
</script>
</body>
</html>"""
    components.html(html_code, height=height+4, scrolling=False)

# ─────────────────────────────────────────────────────────────────────────────
# UNIFIED SMART SEARCH BAR (type OR voice — single bar)
# ─────────────────────────────────────────────────────────────────────────────
def render_smart_search_bar(placeholder_key="main_loc_v6", bar_id="main") -> Optional[str]:
    """Single unified search bar: type to get autocomplete OR click mic to speak."""
    t = get_theme()
    components.html(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:transparent;font-family:'Plus Jakarta Sans',sans-serif}}
.sb-wrap{{position:relative;width:100%}}
.sb-row{{display:flex;align-items:center;gap:0;border:2px solid {t['border']};
  border-radius:14px;background:{t['surface']};overflow:visible;
  transition:border-color .2s;box-shadow:0 2px 12px rgba(0,0,0,.08)}}
.sb-row:focus-within{{border-color:{t['accent']};box-shadow:0 0 0 3px {t['accent']}22}}
#sbInput_{bar_id}{{
  flex:1;padding:13px 16px;font-size:15px;font-family:'Plus Jakarta Sans',sans-serif;
  background:transparent;color:{t['text']};border:none;outline:none;
}}
#sbInput_{bar_id}::placeholder{{color:{t['muted']}}}
.sb-divider{{width:1px;height:30px;background:{t['border']};flex-shrink:0}}
.sb-mic{{width:48px;height:48px;border:none;background:transparent;
  cursor:pointer;display:flex;align-items:center;justify-content:center;
  font-size:18px;transition:all .2s;flex-shrink:0;border-radius:0 12px 12px 0;
  color:{t['muted']}}}
.sb-mic:hover{{background:{t['accent']}22;color:{t['accent']}}}
.sb-mic.listening{{background:#ef444422;color:#ef4444;animation:micPulse 1s infinite}}
@keyframes micPulse{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.15)}}}}
.sb-dropdown{{position:absolute;top:54px;left:0;right:0;background:{t['surface']};
  border:1.5px solid {t['border']};border-radius:14px;z-index:9999;
  box-shadow:0 16px 48px rgba(0,0,0,.35);display:none;overflow:hidden;max-height:300px;overflow-y:auto}}
.sb-item{{padding:10px 16px;cursor:pointer;font-size:13px;color:{t['text']};
  border-bottom:1px solid {t['border']};display:flex;align-items:center;gap:10px;
  transition:background .1s}}
.sb-item:last-child{{border-bottom:none}}
.sb-item:hover{{background:{t['card']};color:{t['accent']}}}
.sb-icon{{font-size:15px;flex-shrink:0}}
.sb-label{{flex:1;font-weight:500}}
.sb-type{{font-size:11px;color:{t['muted']};flex-shrink:0}}
.sb-status{{font-size:12px;color:{t['muted']};padding:6px 16px;min-height:20px}}
.sb-status.ok{{color:{t['accent2']}}} .sb-status.err{{color:{t['danger']}}}
.sb-status.listening{{color:#ef4444;font-weight:700}}
</style>
<div class="sb-wrap">
  <div class="sb-row">
    <input id="sbInput_{bar_id}" type="text"
      placeholder="{L('search_placeholder')}"
      oninput="onInput()" onkeydown="onKey(event)" autocomplete="off"/>
    <div class="sb-divider"></div>
    <button class="sb-mic" id="sbMic_{bar_id}" title="Voice Search" onclick="toggleVoice()">🎙️</button>
  </div>
  <div class="sb-dropdown" id="sbDD_{bar_id}"></div>
  <div class="sb-status" id="sbStatus_{bar_id}"></div>
</div>

<script>
let suggs_{bar_id}=[], selIdx_{bar_id}=-1, debT_{bar_id}=null, recognizing_{bar_id}=false;
let SR_{bar_id}=null;

function onInput(){{
  clearTimeout(debT_{bar_id});
  const q=document.getElementById('sbInput_{bar_id}').value.trim();
  if(q.length<2){{hideDD();return;}}
  debT_{bar_id}=setTimeout(()=>fetchSuggs(q),260);
}}

async function fetchSuggs(q){{
  try{{
    const r=await fetch(`https://nominatim.openstreetmap.org/search?q=${{encodeURIComponent(q)}}&format=json&limit=8&addressdetails=1`,
      {{headers:{{'User-Agent':'MediFindPro/6.0'}}}});
    const data=await r.json();
    const ICONS={{'hospital':'🏥','clinic':'🏨','pharmacy':'💊','city':'🏙️','town':'🏘️',
      'village':'🌳','road':'🛣️','residential':'🏠','suburb':'🏘️','state':'🗺️','country':'🌍'}};
    suggs_{bar_id}=data.map(d=>{{
      const a=d.address||{{}};
      const label=[d.display_name.split(',')[0],a.city||a.town||a.village||'',a.state||'',a.country||'']
        .filter(Boolean).join(', ').slice(0,80);
      return {{label,lat:parseFloat(d.lat),lon:parseFloat(d.lon),type:d.type||'place',
        icon:ICONS[d.type]||ICONS[d.class]||'📍'}};
    }});
    renderDD();
  }}catch(e){{setStatus('⚠️ Suggestion fetch failed','err')}}
}}

function renderDD(){{
  const dd=document.getElementById('sbDD_{bar_id}');
  if(!suggs_{bar_id}.length){{hideDD();return;}}
  dd.innerHTML=suggs_{bar_id}.map((s,i)=>
    `<div class="sb-item" onclick="selectSugg(${{i}})">
      <span class="sb-icon">${{s.icon}}</span>
      <span class="sb-label">${{s.label}}</span>
      <span class="sb-type">${{s.type}}</span>
    </div>`).join('');
  dd.style.display='block';
  selIdx_{bar_id}=-1;
}}

function hideDD(){{document.getElementById('sbDD_{bar_id}').style.display='none';}}

function selectSugg(i){{
  const s=suggs_{bar_id}[i];
  document.getElementById('sbInput_{bar_id}').value=s.label;
  hideDD();
  setStatus(`✅ ${{s.label.slice(0,50)}}... selected`,'ok');
  /* Try to update streamlit hidden input */
  try{{
    const inputs=window.parent.document.querySelectorAll('[data-testid="stTextInput"] input');
    inputs.forEach(el=>{{
      if(el.getAttribute('placeholder')==='__loc_hidden__'||el.id.includes('loc_hidden')){{
        const nativeSet=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
        nativeSet.call(el,s.lat.toFixed(6)+','+s.lon.toFixed(6));
        el.dispatchEvent(new Event('input',{{bubbles:true}}));
      }}
    }});
  }}catch(e){{}}
  try{{navigator.clipboard.writeText(s.lat.toFixed(6)+','+s.lon.toFixed(6));}}catch(e){{}}
}}

function onKey(e){{
  const items=document.querySelectorAll('.sb-item');
  if(e.key==='ArrowDown'){{selIdx_{bar_id}=Math.min(selIdx_{bar_id}+1,items.length-1);highlightDD(items);e.preventDefault();}}
  else if(e.key==='ArrowUp'){{selIdx_{bar_id}=Math.max(selIdx_{bar_id}-1,0);highlightDD(items);e.preventDefault();}}
  else if(e.key==='Enter'){{
    if(selIdx_{bar_id}>=0&&selIdx_{bar_id}<suggs_{bar_id}.length)selectSugg(selIdx_{bar_id});
    hideDD();e.preventDefault();
  }}
  else if(e.key==='Escape')hideDD();
}}
function highlightDD(items){{
  items.forEach((el,i)=>{{el.style.background=i===selIdx_{bar_id}?'{t["card"]}':'';el.style.color=i===selIdx_{bar_id}?'{t["accent"]}':'';}}); 
}}

function setStatus(msg,cls=''){{
  const el=document.getElementById('sbStatus_{bar_id}');
  el.textContent=msg;el.className='sb-status '+cls;
}}

document.addEventListener('click',e=>{{if(!e.target.closest('.sb-wrap'))hideDD();}});

/* Voice */
function toggleVoice(){{
  if(recognizing_{bar_id}){{
    if(SR_{bar_id})SR_{bar_id}.stop();
    recognizing_{bar_id}=false;
    document.getElementById('sbMic_{bar_id}').classList.remove('listening');
    setStatus('');
    return;
  }}
  const SRClass=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SRClass){{setStatus('❌ Voice not supported (use Chrome/Edge)','err');return;}}
  SR_{bar_id}=new SRClass();
  SR_{bar_id}.lang='en-IN';
  SR_{bar_id}.interimResults=true;
  SR_{bar_id}.maxAlternatives=1;
  recognizing_{bar_id}=true;
  document.getElementById('sbMic_{bar_id}').classList.add('listening');
  setStatus('🎙️ Listening... speak your location','listening');
  SR_{bar_id}.onresult=function(e){{
    const isFinal=e.results[e.results.length-1].isFinal;
    const txt=e.results[e.results.length-1][0].transcript;
    document.getElementById('sbInput_{bar_id}').value=txt;
    if(isFinal){{
      recognizing_{bar_id}=false;
      document.getElementById('sbMic_{bar_id}').classList.remove('listening');
      setStatus(`✅ Heard: "${{txt}}" — fetching suggestions...`,'ok');
      fetchSuggs(txt);
    }} else {{
      setStatus(`🎙️ "${{txt}}..."`, 'listening');
    }}
  }};
  SR_{bar_id}.onerror=function(e){{
    recognizing_{bar_id}=false;
    document.getElementById('sbMic_{bar_id}').classList.remove('listening');
    setStatus('❌ Could not hear — try again','err');
  }};
  SR_{bar_id}.onend=function(){{
    recognizing_{bar_id}=false;
    document.getElementById('sbMic_{bar_id}').classList.remove('listening');
  }};
  SR_{bar_id}.start();
}}
</script>
""", height=100, scrolling=False)

    location = st.text_input(
        "Location input",
        placeholder="Type above or paste coordinates (lat,lon)",
        key=placeholder_key,
        label_visibility="collapsed",
    )
    return location if location else None

# ─────────────────────────────────────────────────────────────────────────────
# WEATHER RENDER
# ─────────────────────────────────────────────────────────────────────────────
def render_weather(wx, aqi, coords):
    t    = get_theme()
    cw   = wx.get("current_weather", {})
    code = cw.get("weathercode", 0)
    icon, desc = WEATHER_CODES.get(code, ("🌡","Unknown"))
    temp = cw.get("temperature","—")
    wind = cw.get("windspeed","—")
    addr = osm_reverse(coords[0], coords[1])
    hourly   = wx.get("hourly", {})
    now_h    = min(datetime.now().hour, 23)
    humidity = (hourly.get("relative_humidity_2m",[None]*24) or [None]*24)[now_h]
    feels    = (hourly.get("apparent_temperature",[None]*24) or [None]*24)[now_h]
    rain_pct = (hourly.get("precipitation_probability",[0]*24) or [0]*24)[now_h]

    st.markdown(f"""
    <div class="weather-card">
        <div style="font-size:.8rem;opacity:.6;margin-bottom:.3rem">📍 {addr[:80]}</div>
        <div style="font-size:3.5rem;line-height:1.1">{icon}</div>
        <div style="font-size:2.6rem;font-weight:900;color:{t['text']}">{temp}°C</div>
        <div style="font-size:.95rem;opacity:.7;margin-bottom:.9rem">{desc}</div>
        <div style="display:flex;justify-content:center;gap:1.4rem;flex-wrap:wrap;font-size:.88rem">
            <div>🌡 Feels <b>{feels}°C</b></div>
            <div>💧 Humidity <b>{humidity}%</b></div>
            <div>💨 Wind <b>{wind} km/h</b></div>
            <div>🌧 Rain <b>{rain_pct}%</b></div>
        </div>
    </div>""", unsafe_allow_html=True)

    daily = wx.get("daily", {})
    if daily.get("temperature_2m_max"):
        st.markdown("**📅 5-Day Forecast**")
        n = min(5, len(daily["temperature_2m_max"]))
        fc_cols = st.columns(n)
        for i in range(n):
            dc = daily.get("weathercode",[0]*n)[i]
            di, dd = WEATHER_CODES.get(dc, ("🌡","—"))
            ds = (datetime.now()+timedelta(days=i)).strftime("%a %d")
            uv = daily.get("uv_index_max",[None]*n)[i]
            pr = daily.get("precipitation_sum",[None]*n)[i]
            with fc_cols[i]:
                uv_h = f"<div style='font-size:.7rem;color:#f59e0b'>☀️ UV {uv:.0f}</div>" if uv else ""
                pr_h = f"<div style='font-size:.7rem;color:#60a5fa'>💧 {pr:.1f}mm</div>" if pr else ""
                st.markdown(f"""<div class="fc-card">
                    <div style="font-size:.74rem;opacity:.6">{ds}</div>
                    <div style="font-size:1.8rem">{di}</div>
                    <div style="font-size:.82rem;font-weight:700">{daily['temperature_2m_max'][i]:.0f}°/{daily['temperature_2m_min'][i]:.0f}°</div>
                    <div style="font-size:.7rem;opacity:.6">{dd}</div>
                    {uv_h}{pr_h}</div>""", unsafe_allow_html=True)

    if aqi and aqi.get("hourly"):
        ha = aqi["hourly"]
        pm25 = (ha.get("pm2_5",[None]) or [None])[0]
        pm10 = (ha.get("pm10",[None])  or [None])[0]
        us_v = (ha.get("us_aqi",[None])or [None])[0]
        if us_v is not None:
            if us_v<=50:   cls,lab="aqi-good","Good 😊"
            elif us_v<=100:cls,lab="aqi-mod","Moderate 😐"
            else:          cls,lab="aqi-bad","Unhealthy ⚠️"
            a1,a2,a3 = st.columns(3)
            a1.metric("🌬 US AQI", us_v)
            a2.metric("🔬 PM2.5 μg/m³", f"{pm25:.1f}" if pm25 else "—")
            a3.metric("🔬 PM10 μg/m³", f"{pm10:.1f}" if pm10 else "—")
            if us_v>100:
                st.warning("⚠️ High AQI — wear N95 mask when visiting hospitals.")
    st.markdown("---")

# ─────────────────────────────────────────────────────────────────────────────
# FACILITY CARD v6
# ─────────────────────────────────────────────────────────────────────────────
def render_facility_card(h, user_coords, idx):
    t     = get_theme()
    icon  = AMENITY_ICONS.get(h.get("amenity",""), "🏥")
    color = AMENITY_COLORS.get(h.get("amenity",""), t["accent"])
    emg   = '<span class="tag-adv tag-danger">🚨 Emergency</span>' if h.get("emergency") not in ["—","no",None,""] else ""
    wc    = '<span class="tag-adv tag-ok">♿ Accessible</span>' if h.get("wheelchair")=="yes" else ""
    sp    = f'<div style="color:{t["muted"]};font-size:.82rem;margin-top:.2rem">🩺 {h["speciality"]}</div>' if h.get("speciality","—")!="—" else ""
    web   = (f'<a href="{h["website"]}" target="_blank" style="color:{color};font-size:.82rem">🌐 {h["website"][:45]}</a>') if h.get("website","") not in ["","—"] else ""
    email = f'<div style="font-size:.82rem">📧 {h["email"]}</div>' if h.get("email","—")!="—" else ""
    fee   = f'<span class="tag-adv">💰 Fee: {h["fee"]}</span>' if h.get("fee","—")!="—" else ""

    status = h.get("open_status","unknown")
    if status=="open":    stag='<span class="tag-adv tag-ok">🟢 Open Now</span>'
    elif status=="closed":stag='<span class="tag-adv tag-danger">🔴 Closed</span>'
    else:                 stag='<span class="tag-adv tag-warn">🟡 Unknown</span>'

    ratings     = st.session_state.get("ratings", {})
    cur_rating  = ratings.get(h["name"], 0)
    stars_html  = "⭐"*int(cur_rating) if cur_rating else "☆☆☆☆☆"

    gmap_link = f"https://www.google.com/maps/dir/{user_coords[0]},{user_coords[1]}/{h['lat']},{h['lon']}"
    wa_msg    = f"🚨 Emergency!\\nHospital: {h['name']}\\nPhone: {h.get('phone','—')}\\nMaps: {gmap_link}"
    wa_url    = f"https://wa.me/?text={requests.utils.quote(wa_msg)}"

    c1, c2, c3 = st.columns([5, 1, 1])
    with c1:
        st.markdown(f"""
        <div class="adv-card" style="border-left:4px solid {color}">
            <h4 style="color:{color} !important">{icon} {h['name']}</h4>
            <div style="margin-bottom:.5rem">
                <span class="tag-adv">{h.get('amenity','hospital').replace('_',' ').title()}</span>
                <span class="tag-adv tag-ok">📏 {h.get('Distance_km','?')} km</span>
                {stag}{emg}{wc}{fee}
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:.2rem;font-size:.86rem">
                <div>📞 {h.get('phone','—')}</div>
                <div>⏰ {str(h.get('opening_hours','—'))[:35]}</div>
                <div>📍 {str(h.get('addr_full','—'))[:55]}</div>
                <div>🛏 Beds: {h.get('beds','—')} · 🏢 {str(h.get('operator','—'))[:18]}</div>
            </div>
            {sp}{email}
            {('<div>'+web+'</div>') if web else ''}
            <div style="margin-top:.5rem;font-size:.84rem;display:flex;align-items:center;gap:1rem;flex-wrap:wrap">
                <span>⭐ {stars_html}</span>
                <a href="{wa_url}" target="_blank" style="color:#25d366;font-weight:700">📱 WhatsApp SOS</a>
                <a href="{gmap_link}" target="_blank" style="color:{t['accent']};font-weight:700">🗺 Google Maps</a>
            </div>
        </div>""", unsafe_allow_html=True)
    with c2:
        if st.button("🚗 Route", key=f"qr6_{idx}", help="Get directions"):
            st.session_state["quick_route_to"]          = h
            st.session_state["quick_route_from_coords"] = user_coords
            st.toast(f"Route to {h['name']} set! Go to 🚗 Directions tab.", icon="🗺️")
    with c3:
        rv = st.selectbox("⭐", [0,1,2,3,4,5], index=int(cur_rating), key=f"rate6_{idx}",
                          format_func=lambda x: "☆" if x==0 else "⭐"*x, label_visibility="collapsed")
        if rv != cur_rating:
            ratings[h["name"]] = rv
            st.session_state["ratings"] = ratings
            st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# AMBULANCE ETA
# ─────────────────────────────────────────────────────────────────────────────
def render_ambulance_eta(nearest_hospitals, user_coords):
    if not nearest_hospitals:
        return
    t = get_theme()
    st.markdown('<div class="section-banner">🚑 Ambulance ETA Estimator</div>', unsafe_allow_html=True)
    for h in nearest_hospitals[:3]:
        dist_km  = h.get("Distance_km", 0)
        eta_min  = round((dist_km/40)*60, 1)
        pct      = min(int((dist_km/5)*100), 95)
        tel_link = f"tel:{str(h.get('phone','108')).replace('-','').replace(' ','')}"
        st.markdown(f"""
        <div class="adv-card" style="padding:.8rem 1.2rem">
            <div style="display:flex;justify-content:space-between;align-items:center">
                <div>
                    <div style="font-weight:700;color:{t['accent']}">🏥 {h['name'][:45]}</div>
                    <div style="font-size:.85rem;opacity:.7">{dist_km} km away</div>
                </div>
                <div style="text-align:right">
                    <div style="font-size:1.2rem;font-weight:800;color:#ef4444">🚑 ~{eta_min} min</div>
                    <a href="{tel_link}" style="color:#3fb950;font-size:.82rem;font-weight:700">📞 Call Ambulance</a>
                </div>
            </div>
            <div class="eta-bar"><div class="eta-fill" style="width:{100-pct}%"></div></div>
        </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: SMART FINDER
# ─────────────────────────────────────────────────────────────────────────────
def panel_main_search():
    t = get_theme()
    st.markdown(f'<div class="section-banner">🏥 {L("title")}</div>', unsafe_allow_html=True)
    st.markdown(f"*{L('subtitle')}*")

    st.markdown("**🔍 Smart Location Search — type or 🎙️ speak:**")
    location = render_smart_search_bar(placeholder_key="main_loc_v6", bar_id="main")

    c1, c2, c3, c4, c5 = st.columns([2, 1, 1, 1, 1])
    with c1:
        radius_km    = st.selectbox(L("radius"), [2,5,10,15,20,30,50],
                                     format_func=lambda x: f"{x} km", index=2, key="main_rad_v6")
    with c2:
        blood_filter = st.selectbox(L("blood_filter"), BLOOD_GROUPS, key="blood_filt_v6")
    with c3:
        show_iso     = st.checkbox("⏱ Drive Rings", False, key="show_iso_v6")
    with c4:
        open_only    = st.checkbox("🟢 Open Only", False, key="open_only_v6")
    with c5:
        st.markdown("<br>", unsafe_allow_html=True)
        go_btn = st.button(L("search_btn"), key="main_go_v6", type="primary", use_container_width=True)

    # Detect location button
    detect_col, _ = st.columns([1, 3])
    with detect_col:
        if st.button(L("detect_loc"), key="detect_v6", use_container_width=True):
            st.info("📍 Paste your coordinates (lat,lon) in the search bar above, or type your city name.")

    if go_btn and location:
        coords = None
        parts  = location.replace(" ","").split(",")
        if len(parts)==2:
            try: coords = (float(parts[0]), float(parts[1]))
            except ValueError: pass
        if not coords:
            with st.spinner("📍 Geocoding location…"):
                coords = osm_geocode(location)
        if not coords:
            st.error("❌ Location not found. Try a city name or paste lat,lon.")
            return

        st.session_state["main_coords_v6"]  = coords
        st.session_state["main_loc_str_v6"] = location

        with st.spinner("🌤 Fetching weather + AQI…"):
            wx  = fetch_weather(coords[0], coords[1])
            aqi = fetch_aqi(coords[0], coords[1])
        if wx:
            render_weather(wx, aqi, coords)

        with st.spinner(f"🏥 Scanning {radius_km} km radius…"):
            results = fetch_osm_facilities(coords[0], coords[1], radius_m=radius_km*1000)

        for r in results:
            r["Distance_km"] = round(haversine_km(coords[0], coords[1], r["lat"], r["lon"]), 2)
        results.sort(key=lambda x: x["Distance_km"])
        st.session_state["main_results_v6"] = results
        st.session_state["osm_results"]     = results
        st.session_state["osm_coords"]      = coords

    coords  = st.session_state.get("main_coords_v6")
    results = st.session_state.get("main_results_v6", [])

    if not results or not coords:
        st.info("👆 Type a location (or speak), and click **Search Now** to find nearby facilities.")
        return

    # Filtering
    filtered = results[:]
    if blood_filter != "Any":
        filtered = [r for r in filtered if r.get("blood_bank")=="yes" or "blood" in r.get("name","").lower()]
    if open_only:
        filtered = [r for r in filtered if r.get("open_status")=="open"]

    # Sort
    sort_by = st.radio("Sort by:", ["📏 Distance","⭐ Rating","🏥 Hospitals First","💊 Pharmacies First"],
                       horizontal=True, key="sort_v6")
    if "Rating" in sort_by:
        ratings = st.session_state.get("ratings",{})
        filtered.sort(key=lambda x: -ratings.get(x["name"],0))
    elif "Hospitals First" in sort_by:
        filtered.sort(key=lambda x: (0 if x.get("amenity")=="hospital" else 1, x.get("Distance_km",99)))
    elif "Pharmacies First" in sort_by:
        filtered.sort(key=lambda x: (0 if "pharma" in x.get("amenity","") or "chemist" in x.get("amenity","") else 1, x.get("Distance_km",99)))

    # Metrics
    m1,m2,m3,m4,m5,m6,m7 = st.columns(7)
    m1.metric(L("total_found"),  len(results))
    m2.metric("✅ Visible",      len(filtered))
    m3.metric(L("nearest"),      f"{results[0]['Distance_km']} km" if results else "—")
    m4.metric(L("pharmacies"),   sum(1 for r in results if "pharmacy" in r.get("amenity","") or "chemist" in r.get("amenity","")))
    m5.metric(L("clinics"),      sum(1 for r in results if "clinic" in r.get("amenity","")))
    m6.metric(L("open_now"),     sum(1 for r in results if r.get("open_status")=="open"))
    m7.metric("🩸 Blood Banks",  sum(1 for r in results if r.get("blood_bank")=="yes"))

    st.markdown("---")

    hosps_only = [r for r in filtered if r.get("amenity") in ("hospital","nursing_home","medical_centre")]
    if hosps_only:
        render_ambulance_eta(hosps_only[:3], coords)

    # AI hospital search recommendation
    with st.expander("🤖 AI Hospital Recommendations (Gemini)", expanded=False):
        ai_query = st.text_input("Search hospitals by specialty or name", key="ai_hosp_search_v6",
                                  placeholder="e.g. best cardiac hospital, AIIMS, orthopedic surgeon...")
        if st.button("🔍 Get AI Recommendations", key="ai_srch_go_v6"):
            with st.spinner("Asking Gemini AI…"):
                ai_result = gemini_search_hospitals(ai_query, st.session_state.get("main_loc_str_v6",""))
            if ai_result:
                st.markdown(ai_result)
            else:
                st.info("Set GEMINI_API_KEY in .env for AI recommendations.")

    # Map
    map_style = get_theme().get("map_style","dark")
    render_leaflet_map(filtered, coords, height=580, map_style=map_style, show_isochrone=show_iso)

    # Cards
    st.markdown(f'<div class="section-banner">📋 {L("results")} — {min(30,len(filtered))} of {len(filtered)}</div>', unsafe_allow_html=True)
    if not filtered:
        st.warning("No results for selected filters.")
        return
    for i, h in enumerate(filtered[:30], 1):
        render_facility_card(h, coords, i)

    # Export
    ec1, ec2 = st.columns(2)
    with ec1:
        pdf = generate_pdf(filtered, st.session_state.get("main_loc_str_v6",""))
        if pdf:
            st.download_button(L("download_pdf"), data=pdf,
                file_name=f"medifind_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf")
    with ec2:
        st.download_button(L("export_csv"),
            data=pd.DataFrame(filtered).to_csv(index=False),
            file_name=f"medifind_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv")

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: DIRECTIONS (Google Maps-style)
# ─────────────────────────────────────────────────────────────────────────────
def panel_directions():
    t = get_theme()
    st.markdown('<div class="section-banner">🚗 Smart Directions — Google Maps Style</div>', unsafe_allow_html=True)
    st.markdown("*Free turn-by-turn route planning with animated map. Type, speak, or use smart autocomplete.*")

    qr = st.session_state.get("quick_route_to")

    # FROM — with autocomplete + detect location
    st.markdown("**🏠 From:**")
    from_location = render_smart_search_bar(placeholder_key="dir_from_v6", bar_id="dirfrom")
    if not from_location:
        from_location = st.session_state.get("main_loc_str_v6","")

    detect_c1, detect_c2 = st.columns([1,4])
    with detect_c1:
        if st.button("📍 My Location", key="dir_detect_v6"):
            st.info("Your browser location will be used automatically on the map. Paste coordinates or city name above.")

    # TO — with autocomplete
    st.markdown("**🏥 To (Hospital / Destination):**")
    default_to = (qr["name"] if qr else "")
    to_location = render_smart_search_bar(placeholder_key="dir_to_v6", bar_id="dirto")
    if not to_location:
        to_location = default_to

    # Quick-select from last search
    results = st.session_state.get("osm_results", [])
    if results:
        hospital_names = ["Select from last search..."] + [r["name"] for r in results[:20]]
        sel_hospital   = st.selectbox("🏥 Or pick from nearby hospitals:", hospital_names, key="dir_pick_v6")
        if sel_hospital != "Select from last search...":
            to_location = sel_hospital

    c1, c2, c3 = st.columns([2, 2, 1])
    with c1:
        mode_sel = st.radio("🚦 Mode", [L("driving"), L("walking"), L("cycling")], horizontal=True, key="dir_mode_v6")
    with c2:
        avoid    = st.multiselect("🚫 Avoid", ["Tolls", "Highways", "Ferries"], key="dir_avoid_v6")
    with c3:
        st.markdown("<br>", unsafe_allow_html=True)
        go_dir = st.button(L("get_directions"), key="dir_go_v6", type="primary", use_container_width=True)

    mode = "foot" if L("walking") in mode_sel else "cycling" if L("cycling") in mode_sel else "driving"

    if go_dir:
        from_c = None
        # Try parse as coords
        fp = from_location.replace(" ","").split(",")
        if len(fp)==2:
            try: from_c = (float(fp[0]), float(fp[1]))
            except: pass
        if not from_c:
            with st.spinner("📍 Locating start…"):
                from_c = osm_geocode(from_location)

        to_c = None
        # Check if selected from results
        if to_location and to_location != "Select from last search...":
            match = next((r for r in results if r["name"]==to_location), None)
            if match:
                to_c = (match["lat"], match["lon"])
            elif qr and qr.get("name")==to_location:
                to_c = (qr["lat"], qr["lon"])
        if not to_c:
            tp = to_location.replace(" ","").split(",") if to_location else []
            if len(tp)==2:
                try: to_c = (float(tp[0]), float(tp[1]))
                except: pass
        if not to_c and to_location:
            with st.spinner("📍 Locating destination…"):
                to_c = osm_geocode(to_location)

        if not from_c:
            st.error("❌ Starting location not found. Try pasting coordinates.")
            return
        if not to_c:
            st.error("❌ Destination not found.")
            return

        with st.spinner("🛣️ Calculating optimal route…"):
            route = fetch_route(from_c[0], from_c[1], to_c[0], to_c[1], mode=mode)

        straight = haversine_km(from_c[0], from_c[1], to_c[0], to_c[1])

        # Metrics
        r1,r2,r3,r4,r5 = st.columns(5)
        if route:
            icon_m = "🚗" if mode=="driving" else ("🚶" if mode=="foot" else "🚴")
            speed  = round(route['distance_km']/(route['duration_min']/60),1) if route['duration_min']>0 else 0
            r1.metric(f"{icon_m} Time",     f"{route['duration_min']} min")
            r2.metric("📍 Road Distance",   f"{route['distance_km']} km")
            r3.metric("📐 As the Crow",     f"{straight:.2f} km")
            r4.metric("⚡ Avg Speed",        f"{speed} km/h")
            r5.metric("🕐 ETA",             (datetime.now()+timedelta(minutes=route['duration_min'])).strftime("%I:%M %p"))
        else:
            r3.metric("📐 Straight Line", f"{straight:.2f} km")

        if not route:
            st.error("Route unavailable via OSRM. Showing straight-line direction only.")
            dummy = [
                {"name":"🏠 Start","lat":from_c[0],"lon":from_c[1],"amenity":"clinic","Distance_km":0,
                 "phone":"—","opening_hours":"—","beds":"—","addr_full":"Start","emergency":"—","wheelchair":"—","open_status":"open","email":"—","fee":"—","operator":"—","speciality":"—","blood_bank":"no"},
                {"name":"🏥 Dest","lat":to_c[0],"lon":to_c[1],"amenity":"hospital","Distance_km":round(straight,2),
                 "phone":"—","opening_hours":"—","beds":"—","addr_full":to_location,"emergency":"—","wheelchair":"—","open_status":"unknown","email":"—","fee":"—","operator":"—","speciality":"—","blood_bank":"no"},
            ]
            render_leaflet_map(dummy, from_c, height=460, direction_mode=True, dest_coords=to_c)
        else:
            route_pts = [[c[0],c[1]] for c in route["coords"]]
            mid_lat   = (from_c[0]+to_c[0])/2
            mid_lon   = (from_c[1]+to_c[1])/2
            dummy = [
                {"name":"🏠 Start","lat":from_c[0],"lon":from_c[1],"amenity":"clinic","Distance_km":0,
                 "phone":"—","opening_hours":"—","beds":"—","addr_full":"Starting Point","emergency":"—","wheelchair":"—","open_status":"open","email":"—","fee":"—","operator":"—","speciality":"—","blood_bank":"no"},
                {"name":f"🏥 {to_location[:40]}","lat":to_c[0],"lon":to_c[1],"amenity":"hospital","Distance_km":round(straight,2),
                 "phone":"—","opening_hours":"—","beds":"—","addr_full":to_location,"emergency":"—","wheelchair":"—","open_status":"unknown","email":"—","fee":"—","operator":"—","speciality":"—","blood_bank":"no"},
            ]
            render_leaflet_map(dummy, (mid_lat,mid_lon), height=500,
                               route_coords=route_pts, direction_mode=True, dest_coords=to_c)

            # Journey alerts
            if route["duration_min"] > 30:
                st.info("⏰ Journey > 30 min — call ahead to confirm availability.")
            elif route["duration_min"] < 5:
                st.success("✅ Very close — you can reach in minutes!")

            # Step-by-step
            if route["steps"]:
                with st.expander("📋 Turn-by-Turn Directions", expanded=True):
                    STEP_ICONS = {"turn":"↩️","depart":"🏁","arrive":"🏥","roundabout":"🔄",
                                  "merge":"↗️","on ramp":"⬆️","off ramp":"⬇️","fork":"🔀","straight":"⬆️"}
                    for i, s in enumerate(route["steps"][:30], 1):
                        ds  = f"{s['dist']:.0f} m" if s["dist"]<1000 else f"{s['dist']/1000:.1f} km"
                        sico= STEP_ICONS.get(s.get("type",""),"•")
                        st.markdown(f"""
                        <div class="dir-step">
                            <b>{i}.</b> {sico} {s['instr']}
                            {"onto <b>"+s['road']+"</b>" if s['road'] else ""}
                            <span style="float:right;opacity:.5">{ds}</span>
                        </div>""", unsafe_allow_html=True)

        # Google Maps fallback link
        gmap = f"https://www.google.com/maps/dir/{from_c[0]},{from_c[1]}/{to_c[0]},{to_c[1]}"
        st.markdown(f"[🗺 Open in Google Maps ↗]({gmap})")

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: EMERGENCY SOS
# ─────────────────────────────────────────────────────────────────────────────
def panel_emergency_sos():
    t = get_theme()
    st.markdown('<div class="section-banner">🚨 Emergency SOS</div>', unsafe_allow_html=True)
    prof = st.session_state.get("patient_profile", {})
    if prof.get("name"):
        st.info(f"👤 **{prof['name']}** | 🩸 {prof.get('blood_group','—')} | 💊 {str(prof.get('medications','—'))[:60]}")
    st.markdown("""<div class="sos-panel">
        <h3 style="color:#ef4444;margin:0;font-size:1.4rem">🚨 EMERGENCY — Call 112 Immediately</h3>
        <p style="margin:.4rem 0 0;opacity:.85">Life-threatening emergency? Do NOT wait — call now.</p>
    </div>""", unsafe_allow_html=True)

    st.markdown("### 📞 Emergency Helplines")
    cols = st.columns(5)
    for i, (name, num) in enumerate(EMERGENCY_CONTACTS.items()):
        with cols[i%5]:
            num_clean = num.split(" ")[0].replace("-","")
            tel_link  = f"tel:{num_clean}" if num_clean.isdigit() else "#"
            st.markdown(f"""<div class="adv-card" style="text-align:center;padding:.9rem .5rem">
                <a href="{tel_link}" style="text-decoration:none">
                    <div style="font-size:1.5rem;font-weight:900;color:#ef4444">{num.split(' ')[-1]}</div>
                    <div style="font-size:.75rem;opacity:.7">{name}</div>
                    <div style="font-size:.7rem;color:#58a6ff">Tap to Call</div>
                </a></div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🏥 Find Nearest Emergency Hospital")
    st.markdown("**Your location (type or speak):**")
    sos_loc = render_smart_search_bar(placeholder_key="sos_loc_v6", bar_id="sos")
    if not sos_loc:
        sos_loc = st.session_state.get("main_loc_str_v6","")

    if st.button(L("find_emergency"), key="sos_go_v6", type="primary"):
        coords = osm_geocode(sos_loc)
        if not coords:
            st.error("Location not found. **Call 108 directly.**")
            return
        with st.spinner("Finding nearest emergency hospitals…"):
            results = fetch_osm_facilities(coords[0], coords[1], radius_m=25000)
        hosps = [r for r in results if r.get("amenity") in ("hospital","nursing_home","medical_centre")]
        for r in hosps:
            r["Distance_km"] = round(haversine_km(coords[0], coords[1], r["lat"], r["lon"]), 2)
        hosps.sort(key=lambda x: x["Distance_km"])
        if hosps:
            render_leaflet_map(hosps[:15], coords, height=420)
            render_ambulance_eta(hosps[:3], coords)
            st.error(f"**{min(5,len(hosps))} nearest hospitals:**")
            for h in hosps[:5]:
                route    = fetch_route(coords[0], coords[1], h["lat"], h["lon"])
                rt       = (f"🚗 **{route['duration_min']} min** ({route['distance_km']} km by road)" if route
                            else f"📏 {h['Distance_km']} km straight")
                gmap     = f"https://www.google.com/maps/dir/{coords[0]},{coords[1]}/{h['lat']},{h['lon']}"
                wa_msg   = f"🚨 Emergency! Nearest hospital: {h['name']}, Maps: {gmap}"
                wa_url   = f"https://wa.me/?text={requests.utils.quote(wa_msg)}"
                st.markdown(f"""<div class="adv-card" style="border-left:4px solid #ef4444">
                    <h4>🏥 {h['name']}</h4>
                    <div>{rt}</div>
                    <div>📞 {h.get('phone','—')} | 📍 {str(h.get('addr_full','—'))[:55]}</div>
                    <div style="margin-top:.5rem">
                        <a href="{gmap}" target="_blank" style="color:#ef4444;font-weight:700">🗺 Google Maps →</a>
                        &nbsp;&nbsp;<a href="{wa_url}" target="_blank" style="color:#25d366;font-weight:700">📱 WhatsApp SOS</a>
                    </div></div>""", unsafe_allow_html=True)
        else:
            st.warning("No hospitals found. **Call 108 (Ambulance) immediately.**")

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: AI ASSISTANT (Gemini-powered, upgraded)
# ─────────────────────────────────────────────────────────────────────────────
def panel_ai_chat():
    t = get_theme()
    st.markdown(f'<div class="section-banner">{L("ai_title")} <span class="ai-badge">Gemini 1.5 Flash</span></div>', unsafe_allow_html=True)
    st.caption("⚠️ Not a substitute for professional medical advice. For emergencies call 112.")

    prof     = st.session_state.get("patient_profile", {})
    prof_ctx = ""
    if prof.get("name"):
        prof_ctx = (f"Patient Profile: Name={prof.get('name')}, Age={prof.get('age','?')}, "
                    f"Blood Group={prof.get('blood_group','unknown')}, "
                    f"Allergies={prof.get('allergies','none')}, "
                    f"Current Medications={prof.get('medications','none')}, "
                    f"Emergency Contact={prof.get('emg_contact','—')}. ")

    # Quick symptom buttons
    st.markdown("**🩺 Quick symptom check:**")
    sym_cols = st.columns(6)
    quick_symptoms = ["Chest pain", "High fever", "Headache", "Breathing difficulty", "Stomach pain", "Dizziness"]
    for i, sym in enumerate(quick_symptoms):
        with sym_cols[i]:
            if st.button(sym, key=f"qsym_{i}"):
                if "ai_chat_v6" not in st.session_state:
                    st.session_state["ai_chat_v6"] = []
                st.session_state["ai_chat_v6"].append({"role":"user","content":f"I have {sym.lower()}. What should I do?"})
                st.rerun()

    if "ai_chat_v6" not in st.session_state:
        st.session_state["ai_chat_v6"] = []

    SYSTEM = f"""You are a compassionate, expert medical triage assistant for MediFindPro v6.
{prof_ctx}

You have deep knowledge of:
- Medical symptoms and conditions
- Indian healthcare system, hospitals, specialist types
- First aid and emergency protocols
- Medications, drug interactions, and allergy considerations
- Preventive healthcare

For symptoms described:
1. Warmly acknowledge the concern
2. List 3 possible conditions (clearly state NOT a diagnosis)
3. Recommend exact specialist type to see (cardiologist, neurologist, etc.)
4. Rate urgency: 🟢 Non-urgent (within a week) | 🟡 Soon (48h) | 🔴 Emergency (go NOW)
5. Give 3 specific immediate home-care tips
6. Note any medication or allergy warnings based on patient profile
7. Suggest questions to ask the doctor
8. End with: "Please consult a qualified doctor for proper diagnosis."

For non-medical questions: be helpful but redirect to medical topics.
Be concise, structured, warm. Use emojis. Never diagnose definitively."""

    # Chat history display
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state["ai_chat_v6"]:
            cls = "chat-user" if msg["role"]=="user" else "chat-bot"
            em  = "🧑" if msg["role"]=="user" else "🤖"
            st.markdown(f'<div class="{cls}">{em} {msg["content"]}</div>', unsafe_allow_html=True)

    # Input
    user_input = st.chat_input(L("describe_symptoms"), key="ai_v6_input")
    if user_input:
        st.session_state["ai_chat_v6"].append({"role":"user","content":user_input})
        with st.spinner("🤖 Gemini AI is thinking…"):
            reply = call_gemini(st.session_state["ai_chat_v6"], system=SYSTEM)
        st.session_state["ai_chat_v6"].append({"role":"assistant","content":reply})
        st.rerun()

    col1, col2, col3 = st.columns([1,1,2])
    with col1:
        if st.button(L("clear_chat"), key="clear_v6"):
            st.session_state["ai_chat_v6"] = []
            st.rerun()
    with col2:
        if len(st.session_state["ai_chat_v6"]) > 0:
            chat_text = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in st.session_state["ai_chat_v6"]])
            st.download_button("📥 Save Chat", data=chat_text,
                file_name=f"ai_chat_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain", key="save_chat_v6")

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: PATIENT PROFILE
# ─────────────────────────────────────────────────────────────────────────────
def panel_patient_profile():
    t = get_theme()
    st.markdown(f'<div class="section-banner">{L("patient_profile")}</div>', unsafe_allow_html=True)
    st.markdown("*Your profile personalizes AI responses and pre-fills emergency information.*")
    prof = st.session_state.get("patient_profile", {})

    with st.form("profile_form_v6"):
        c1, c2 = st.columns(2)
        with c1:
            name  = st.text_input(L("your_name"),  value=prof.get("name",""))
            age   = st.number_input("Age", 1, 120,  value=int(prof.get("age",25)))
            bg    = st.selectbox(L("blood_group"),  BLOOD_GROUPS, index=BLOOD_GROUPS.index(prof.get("blood_group","Any")))
            height_cm = st.number_input("Height (cm)", 50, 250, value=int(prof.get("height_cm",170)))
            weight_kg = st.number_input("Weight (kg)", 10, 300, value=int(prof.get("weight_kg",70)))
        with c2:
            allg     = st.text_area(L("allergies"),   value=prof.get("allergies",""),   height=80)
            meds     = st.text_area(L("medications"), value=prof.get("medications",""), height=80)
            conditions = st.text_area("Chronic Conditions", value=prof.get("conditions",""), height=60,
                                       placeholder="e.g. Diabetes, Hypertension")
        emg_contact = st.text_input("Emergency Contact (name & phone)", value=prof.get("emg_contact",""))
        insurance   = st.text_input("Insurance / ABHA ID", value=prof.get("insurance",""), placeholder="e.g. ABHA: 12-3456-7890")
        submitted   = st.form_submit_button(L("save_profile"), type="primary")
        if submitted:
            bmi = round(weight_kg / ((height_cm/100)**2), 1)
            st.session_state["patient_profile"] = {
                "name":name,"age":age,"blood_group":bg,"allergies":allg,
                "medications":meds,"emg_contact":emg_contact,"insurance":insurance,
                "height_cm":height_cm,"weight_kg":weight_kg,"conditions":conditions,"bmi":bmi,
            }
            st.success(f"✅ Profile saved! BMI: {bmi}")

    prof = st.session_state.get("patient_profile", {})
    if prof.get("name"):
        bmi    = prof.get("bmi", 0)
        bmi_st = "Underweight" if bmi<18.5 else ("Normal" if bmi<25 else ("Overweight" if bmi<30 else "Obese"))
        bmi_co = "#3fb950" if bmi<25 else ("#d29922" if bmi<30 else "#ef4444")
        st.markdown(f"""<div class="profile-card">
            <h4>👤 {prof['name']} — Age {prof.get('age','?')} | {prof.get('blood_group','—')} | 
                BMI: <span style="color:{bmi_co}">{bmi} ({bmi_st})</span></h4>
            <div>💊 Medications: {prof.get('medications','None')}</div>
            <div>⚠️ Allergies: {prof.get('allergies','None')}</div>
            <div>🏥 Conditions: {prof.get('conditions','None')}</div>
            <div>📞 Emergency Contact: {prof.get('emg_contact','—')}</div>
            <div>🪪 Insurance/ABHA: {prof.get('insurance','—')}</div>
        </div>""", unsafe_allow_html=True)

        wa_msg = (f"🏥 MEDICAL CARD\\nName: {prof['name']}, Age: {prof.get('age','?')}\\n"
                  f"Blood: {prof.get('blood_group','—')} | BMI: {bmi}\\n"
                  f"Allergies: {prof.get('allergies','None')}\\nMeds: {prof.get('medications','None')}\\n"
                  f"Conditions: {prof.get('conditions','None')}\\nInsurance: {prof.get('insurance','—')}\\n"
                  f"Emergency: {prof.get('emg_contact','—')}")
        wa_url = f"https://wa.me/?text={requests.utils.quote(wa_msg)}"
        st.markdown(f'<a href="{wa_url}" target="_blank" style="color:#25d366;font-weight:700;font-size:1rem">📱 Share Medical Card via WhatsApp</a>', unsafe_allow_html=True)

        # Medication reminders
        if prof.get("medications","").strip():
            st.markdown("### ⏰ Medication Reminder Schedule")
            meds_list = [m.strip() for m in prof["medications"].split(",") if m.strip()]
            times_preset = ["Morning 8AM", "Afternoon 2PM", "Evening 7PM", "Night 10PM"]
            for med in meds_list[:6]:
                st.markdown(f'<div class="med-reminder">💊 <b>{med}</b> — Remember to take it! Set phone alarm for your dose times.</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: COMPARE (Gemini AI-powered)
# ─────────────────────────────────────────────────────────────────────────────
def panel_compare():
    t = get_theme()
    st.markdown('<div class="section-banner">⚖️ AI Hospital Comparison</div>', unsafe_allow_html=True)
    st.markdown("*Select hospitals to compare. Gemini AI provides intelligent analysis of differences, strengths, and recommendations.*")

    results = st.session_state.get("osm_results", [])
    if not results:
        st.info("Run a search in **🏥 Smart Finder** first.")
        return

    # Search filter for comparison
    search_q = st.text_input("🔍 Filter hospitals for comparison", key="cmp_filter_v6",
                              placeholder="Type to filter by name or type...")
    filtered_res = [r for r in results[:50] if search_q.lower() in r["name"].lower()] if search_q else results[:50]
    names = [r["name"] for r in filtered_res]

    sel = st.multiselect("Select 2–4 hospitals to compare:", names, max_selections=4, key="cmp_v6")
    user_need = st.text_input("What do you need? (optional, for better AI advice)",
                               key="cmp_need_v6", placeholder="e.g. cardiac emergency, cheapest option, best orthopedics")

    if len(sel) < 2:
        st.info("Select at least 2 hospitals to compare.")
        return

    chosen  = [r for r in results if r["name"] in sel]
    ratings = st.session_state.get("ratings", {})

    # Basic table comparison
    st.markdown("#### 📊 Data Comparison")
    fields = [
        ("Type","amenity"),("Distance (km)","Distance_km"),("Status","open_status"),
        ("Phone","phone"),("Beds","beds"),("Opening Hours","opening_hours"),
        ("Emergency","emergency"),("Wheelchair","wheelchair"),
        ("Speciality","speciality"),("Operator","operator"),
        ("Blood Bank","blood_bank"),("Fee","fee"),("Email","email"),("Address","addr_full"),
    ]
    rows = ""
    for label, key in fields:
        row = f"<tr><td><b>{label}</b></td>"
        for h in chosen:
            val = h.get(key,"—")
            if isinstance(val,float): val = f"{val:.2f}"
            if val in [None,"","—","no"]: val = "—"
            if key=="open_status": val = "🟢 Open" if val=="open" else ("🔴 Closed" if val=="closed" else "🟡 Unknown")
            row += f"<td>{str(val)[:60]}</td>"
        rows += row+"</tr>"
    row = "<tr><td><b>⭐ Rating</b></td>"
    for h in chosen:
        rv = ratings.get(h["name"],0)
        row += f"<td>{'⭐'*int(rv) if rv else '—'}</td>"
    rows += row+"</tr>"
    headers = "<th>Field</th>"+"".join(f"<th>{h['name'][:22]}</th>" for h in chosen)
    st.markdown(f'<table class="compare-table"><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>', unsafe_allow_html=True)

    # Visual comparison chart
    if any(h.get("Distance_km") for h in chosen):
        st.markdown("#### 📈 Distance & Rating Chart")
        chart_data = pd.DataFrame({
            "Hospital": [h["name"][:25] for h in chosen],
            "Distance (km)": [h.get("Distance_km",0) for h in chosen],
            "Rating": [ratings.get(h["name"],0) for h in chosen],
        })
        col_ch1, col_ch2 = st.columns(2)
        with col_ch1:
            fig1 = px.bar(chart_data, x="Hospital", y="Distance (km)", title="Distance Comparison",
                          color="Distance (km)", color_continuous_scale="Blues")
            fig1.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                               font_color=t["text"])
            st.plotly_chart(fig1, use_container_width=True)
        with col_ch2:
            fig2 = px.bar(chart_data, x="Hospital", y="Rating", title="User Ratings",
                          color="Rating", color_continuous_scale="Greens")
            fig2.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                               font_color=t["text"])
            st.plotly_chart(fig2, use_container_width=True)

    # AI Analysis
    st.markdown("#### 🤖 Gemini AI Analysis")
    if st.button("🤖 Get AI Comparison Analysis", key="ai_cmp_v6", type="primary"):
        with st.spinner("Gemini AI is analyzing hospitals…"):
            ai_result = gemini_compare_hospitals(chosen, user_need)
        if ai_result:
            st.markdown(ai_result)
        else:
            st.info("Set GEMINI_API_KEY in your .env for AI analysis.")

    # Map of selected hospitals
    if st.session_state.get("osm_coords"):
        coords = st.session_state["osm_coords"]
        render_leaflet_map(chosen, coords, height=350)

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: FAVOURITES
# ─────────────────────────────────────────────────────────────────────────────
def panel_favourites():
    st.markdown('<div class="section-banner">❤️ Saved Favourites</div>', unsafe_allow_html=True)
    if "favourites" not in st.session_state:
        st.session_state["favourites"] = []

    results = st.session_state.get("osm_results", [])
    if results:
        names  = [r["name"] for r in results[:30]]
        to_add = st.multiselect("➕ Add from last search:", names, key="fav_add_v6")
        if st.button(L("save"), key="fav_save_v6"):
            added = 0
            for name in to_add:
                match = next((r for r in results if r["name"]==name), None)
                if match and name not in [f["name"] for f in st.session_state["favourites"]]:
                    st.session_state["favourites"].append(match)
                    added += 1
            if added: st.success(f"✅ Added {added} hospitals to favourites.")

    favs = st.session_state["favourites"]
    if not favs:
        st.info("No favourites saved yet.")
        return

    coords = st.session_state.get("osm_coords")
    if coords:
        render_leaflet_map(favs, coords, height=340)

    for i, h in enumerate(favs):
        icon   = AMENITY_ICONS.get(h.get("amenity",""), "🏥")
        status = h.get("open_status","unknown")
        stag   = "🟢 Open" if status=="open" else ("🔴 Closed" if status=="closed" else "🟡 Unknown")
        c1, c2, c3 = st.columns([4, 1, 1])
        with c1:
            st.markdown(f"""<div class="adv-card" style="padding:.75rem">
                <h4>{icon} {h['name']}</h4>
                <div>📞 {h.get('phone','—')} | {stag} | 📏 {h.get('Distance_km','—')} km | {h.get('amenity','').title()}</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            if st.button("🚗", key=f"fav_rt6_{i}", help="Route"):
                st.session_state["quick_route_to"] = h
                st.toast(f"Route set to {h['name']}! Go to Directions tab.")
        with c3:
            if st.button("🗑", key=f"delfav6_{i}"):
                st.session_state["favourites"].pop(i)
                st.rerun()

    ec1, ec2 = st.columns(2)
    with ec1:
        st.download_button(L("export_csv"), data=pd.DataFrame(favs).to_csv(index=False),
            file_name="my_favourites.csv", mime="text/csv")

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: HEALTH TIPS
# ─────────────────────────────────────────────────────────────────────────────
def panel_health_tips():
    t = get_theme()
    st.markdown('<div class="section-banner">💡 Health Tips & Wellness Guide</div>', unsafe_allow_html=True)
    cond = st.selectbox("Select your condition:", ["Default"]+sorted(HEALTH_TIPS.keys()), key="tips_v6")
    tips = HEALTH_TIPS.get(cond, HEALTH_TIPS["Default"])
    for tip in tips:
        st.markdown(f'<div class="adv-card" style="padding:.7rem 1rem;margin:.3rem 0">{tip}</div>', unsafe_allow_html=True)

    # AI-powered personalized tip
    prof = st.session_state.get("patient_profile",{})
    if prof.get("name") or prof.get("conditions"):
        st.markdown("---")
        st.markdown("#### 🤖 Personalized AI Health Advice")
        if st.button("Get personalized advice from Gemini", key="personal_tip_v6"):
            prompt = f"Patient: {prof.get('name','?')}, Age: {prof.get('age','?')}, Blood: {prof.get('blood_group','?')}, Conditions: {prof.get('conditions','?')}, Medications: {prof.get('medications','?')}. Condition selected: {cond}. Give 5 specific, actionable, personalized health tips for this patient. Be concise and practical."
            with st.spinner("Generating personalized advice…"):
                result = call_gemini([{"role":"user","content":prompt}])
            st.markdown(result)

    st.caption("Always follow your doctor's specific advice — these are general wellness guidelines.")

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: BED ESTIMATOR (Advanced + Real API)
# ─────────────────────────────────────────────────────────────────────────────
def panel_bed_estimator():
    t = get_theme()
    st.markdown('<div class="section-banner">🛏️ Advanced Bed Availability Estimator</div>', unsafe_allow_html=True)
    st.markdown("*Statistical model based on hospital type, time, season, and department. Real-time heuristics.*")

    c1, c2 = st.columns(2)
    with c1:
        hospital_name = st.text_input("Hospital Name (for context)", key="bed_hname_v6", placeholder="e.g. Civil Hospital Ludhiana")
        total         = st.number_input("Total Beds in Hospital", 1, 5000, 200, 10, key="bed_total_v6")
        dept          = st.selectbox("Department", ["General Ward","ICU","Emergency/Casualty","Paediatrics","Maternity/Obstetrics","Orthopaedic","Cardiac","Neurology","Oncology","Burns"], key="bed_dept_v6")
        hosp_type     = st.selectbox("Hospital Type", ["Government","Private Small","Private Large","Trust/NGO","Medical College"], key="bed_type_v6")
    with c2:
        hour    = st.slider("Current Hour (24h)", 0, 23, datetime.now().hour, key="bed_hour_v6")
        day     = st.radio("Day Type", ["Weekday","Weekend","Public Holiday"], horizontal=True, key="bed_day_v6")
        seas    = st.radio("Season/Event", ["Normal","Flu Season","Monsoon","Heatwave","COVID-like Surge","Festival"], horizontal=True, key="bed_seas_v6")
        city_sz = st.selectbox("City Size", ["Metro (>1M)","Large City","Small City/District","Rural Area"], key="bed_city_v6")

    if st.button("📊 Estimate Bed Availability", key="bed_go_v6", type="primary"):
        # Advanced occupancy model
        base = 0.68  # baseline occupancy 68%
        # Hospital type
        type_mod = {"Government":0.12,"Private Large":0.05,"Private Small":-0.05,"Trust/NGO":0.03,"Medical College":0.10}
        base += type_mod.get(hosp_type, 0)
        # Department
        dept_mod = {"ICU":0.18,"Emergency/Casualty":0.15,"Cardiac":0.10,"Oncology":0.12,"General Ward":0.0,"Paediatrics":0.05,"Maternity/Obstetrics":0.07,"Orthopaedic":0.02,"Neurology":0.08,"Burns":0.05}
        base += dept_mod.get(dept, 0)
        # Time of day
        if 8<=hour<=12:   base += 0.06   # Morning rush
        elif 14<=hour<=17:base += 0.04   # Afternoon peak
        elif 20<=hour<=23:base += 0.03   # Evening admissions
        elif 0<=hour<=5:  base -= 0.08   # Night low
        # Day type
        if day=="Weekend":        base += 0.05
        elif day=="Public Holiday":base += 0.08
        # Season
        seas_mod = {"Flu Season":0.12,"Monsoon":0.10,"Heatwave":0.08,"COVID-like Surge":0.22,"Festival":0.06,"Normal":0}
        base += seas_mod.get(seas, 0)
        # City size
        city_mod = {"Metro (>1M)":0.08,"Large City":0.04,"Small City/District":-0.02,"Rural Area":-0.10}
        base += city_mod.get(city_sz, 0)
        base = min(max(base, 0.05), 0.99)

        occupied = int(total * base)
        avail    = total - occupied
        pct_avail = round((avail/total)*100, 1)
        pct_occ   = round(base*100, 1)

        # Display results
        st.markdown("---")
        m1,m2,m3,m4,m5 = st.columns(5)
        m1.metric("🛏 Total Beds",    total)
        m2.metric("✅ Est. Available", avail)
        m3.metric("🔴 Est. Occupied",  occupied)
        m4.metric("📊 Occupancy Rate", f"{pct_occ}%")
        m5.metric("🕒 Best Time",      "2-6 AM" if pct_occ>80 else "Now is fine")

        # Gauge chart
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=pct_avail,
            title={"text": f"Availability % — {dept}", "font":{"color":t["text"],"size":14}},
            delta={"reference":30,"increasing":{"color":"#3fb950"},"decreasing":{"color":"#ef4444"}},
            gauge={
                "axis":{"range":[0,100],"tickcolor":t["muted"]},
                "bar":{"color":"#3b82f6"},
                "steps":[{"range":[0,10],"color":"#fee2e2"},{"range":[10,25],"color":"#fef3c7"},{"range":[25,100],"color":"#d1fae5"}],
                "threshold":{"line":{"color":"red","width":3},"thickness":.75,"value":10},
            },
            number={"suffix":"%","font":{"color":t["text"],"size":28}},
        ))
        fig.update_layout(height=300, margin=dict(l=30,r=30,t=50,b=10),
                          paper_bgcolor="rgba(0,0,0,0)", font_color=t["muted"])
        st.plotly_chart(fig, use_container_width=True)

        # Recommendation
        if pct_avail < 10:
            st.error(f"🔴 CRITICAL: Very low bed availability in {dept}. **Call hospital immediately** or seek alternative. Try calling 108.")
        elif pct_avail < 25:
            st.warning(f"🟡 LIMITED: ~{avail} beds possibly available. Pre-call and book immediately.")
        else:
            st.success(f"🟢 GOOD: Reasonable availability expected (~{avail} beds). Still call ahead to confirm.")

        # Hourly trend chart
        hours = list(range(24))
        occ_trend = []
        for h in hours:
            o = base
            if 8<=h<=12:   o+=0.06
            elif 14<=h<=17:o+=0.04
            elif 0<=h<=5:  o-=0.08
            occ_trend.append(min(max(o,0.05),0.99)*100)
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=hours, y=occ_trend, mode="lines+markers", name="Occupancy %",
                                   line=dict(color="#58a6ff",width=3), fill="tozeroy",
                                   fillcolor="rgba(88,166,255,0.1)"))
        fig2.add_hline(y=90,line_dash="dash",line_color="#ef4444",annotation_text="Critical")
        fig2.add_vline(x=hour,line_dash="solid",line_color="#3fb950",annotation_text="Now")
        fig2.update_layout(title="24-Hour Occupancy Trend",height=250,
                           paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                           font_color=t["text"],xaxis_title="Hour",yaxis_title="Occupancy %")
        st.plotly_chart(fig2, use_container_width=True)

        # AI insight
        if os.environ.get("GEMINI_API_KEY"):
            if st.button("🤖 Get AI Insight on Bed Availability", key="bed_ai_v6"):
                prompt = f"Hospital: {hospital_name or 'Unknown'}, Type: {hosp_type}, Department: {dept}, City: {city_sz}. Estimated occupancy: {pct_occ}%. Season: {seas}. Time: {hour}:00 on a {day}. Give 3 practical tips on how to secure a hospital bed in this situation, and what alternatives exist if the hospital is full. Keep it to 150 words."
                with st.spinner("Getting AI insight…"):
                    result = call_gemini([{"role":"user","content":prompt}])
                st.info(result)

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: ANALYTICS DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
def panel_analytics():
    t = get_theme()
    st.markdown('<div class="section-banner">📊 Analytics Dashboard</div>', unsafe_allow_html=True)
    results = st.session_state.get("osm_results", [])
    if not results:
        st.info("Run a search in **🏥 Smart Finder** first to see analytics.")
        return

    df = pd.DataFrame(results)

    # Charts
    c1, c2 = st.columns(2)
    with c1:
        vc = df["amenity"].value_counts().reset_index()
        vc.columns = ["Type","Count"]
        fig = px.pie(vc, values="Count", names="Type", title="Facility Types Distribution",
                     color_discrete_sequence=px.colors.qualitative.Set3)
        fig.update_layout(height=320,paper_bgcolor="rgba(0,0,0,0)",font_color=t["text"])
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        sc = df["open_status"].value_counts().reset_index()
        sc.columns = ["Status","Count"]
        fig2 = px.bar(sc, x="Status", y="Count", title="Open/Closed Status",
                      color="Status", color_discrete_map={"open":"#3fb950","closed":"#ef4444","unknown":"#d29922"})
        fig2.update_layout(height=320,paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color=t["text"])
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        df_h = df[df["amenity"]=="hospital"].copy()
        if not df_h.empty and "Distance_km" in df_h.columns:
            fig3 = px.histogram(df_h, x="Distance_km", nbins=15, title="Hospital Distance Distribution",
                                color_discrete_sequence=["#58a6ff"])
            fig3.update_layout(height=300,paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color=t["text"])
            st.plotly_chart(fig3, use_container_width=True)
    with c4:
        emg_count = df[df["emergency"].isin(["yes","designated"])]["amenity"].value_counts().reset_index()
        if not emg_count.empty:
            emg_count.columns = ["Type","Count"]
            fig4 = px.bar(emg_count, x="Type", y="Count", title="Emergency-Capable Facilities",
                          color="Count", color_continuous_scale="Reds")
            fig4.update_layout(height=300,paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color=t["text"])
            st.plotly_chart(fig4, use_container_width=True)

    # Summary stats
    st.markdown("#### 📈 Summary Statistics")
    s1,s2,s3,s4,s5 = st.columns(5)
    s1.metric("Total Facilities",   len(df))
    s2.metric("Hospitals",          len(df[df["amenity"]=="hospital"]))
    s3.metric("With Phone",         len(df[df["phone"]!="—"]))
    s4.metric("Emergency Capable",  len(df[df["emergency"].isin(["yes","designated"])]))
    s5.metric("24/7 Open",          len(df[df["opening_hours"].str.contains("24/7",na=False)]))

    # Data table
    if st.checkbox("📋 Show full data table", key="show_table_v6"):
        display_cols = ["name","amenity","Distance_km","open_status","phone","beds","emergency","wheelchair"]
        st.dataframe(df[[c for c in display_cols if c in df.columns]].head(50), use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: SPECIALTY MAP
# ─────────────────────────────────────────────────────────────────────────────
def panel_specialty_map(df_static):
    st.markdown('<div class="section-banner">📊 Specialty Demand Map</div>', unsafe_allow_html=True)
    if df_static is None or df_static.empty:
        st.info("Hospital CSV database not loaded. Pass df_static to render_advanced_features().")
        return
    if "Specialties" not in df_static.columns:
        st.warning("No 'Specialties' column found in database.")
        return
    spec = (df_static["Specialties"].fillna("").str.split(",").explode().str.strip().replace("",np.nan).dropna())
    top  = spec.value_counts().head(15).index.tolist()
    if not top:
        st.warning("No specialty data found.")
        return
    sel = st.selectbox("Select Specialty", top, key="spec_v6")
    sub = df_static[df_static["Specialties"].fillna("").str.contains(sel,case=False,na=False)]
    sc  = sub["State"].value_counts().reset_index()
    sc.columns = ["State","Count"]
    fig = px.bar(sc.head(20), x="Count", y="State", orientation="h",
                 title=f"Hospitals with {sel} by State",
                 color="Count", color_continuous_scale="Blues")
    fig.update_layout(height=460,yaxis={"categoryorder":"total ascending"},
                      paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color="#cccccc")
    st.plotly_chart(fig, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# PANEL: BLOOD BANK FINDER
# ─────────────────────────────────────────────────────────────────────────────
def panel_blood_bank():
    t = get_theme()
    st.markdown('<div class="section-banner">🩸 Blood Bank & Donor Finder</div>', unsafe_allow_html=True)
    st.markdown("*Find blood banks, check availability, and connect with donors.*")

    blood_group = st.selectbox("Required Blood Group:", BLOOD_GROUPS[1:], key="bb_group_v6")
    st.markdown("**📍 Your location:**")
    bb_loc = render_smart_search_bar(placeholder_key="bb_loc_v6", bar_id="bb")
    if not bb_loc:
        bb_loc = st.session_state.get("main_loc_str_v6","")

    if st.button("🔍 Find Blood Banks", key="bb_go_v6", type="primary"):
        coords = osm_geocode(bb_loc)
        if not coords:
            st.error("Location not found.")
            return
        with st.spinner("Searching blood banks…"):
            results = fetch_osm_facilities(coords[0], coords[1], radius_m=25000)

        blood_banks = [r for r in results if
                       r.get("blood_bank")=="yes" or
                       "blood" in r.get("name","").lower() or
                       r.get("amenity")=="blood_bank"]
        for r in blood_banks:
            r["Distance_km"] = round(haversine_km(coords[0], coords[1], r["lat"], r["lon"]), 2)
        blood_banks.sort(key=lambda x: x["Distance_km"])

        if blood_banks:
            render_leaflet_map(blood_banks, coords, height=380)
            st.success(f"Found {len(blood_banks)} blood bank(s) within 25 km.")
            for h in blood_banks[:10]:
                gmap = f"https://www.google.com/maps/dir/{coords[0]},{coords[1]}/{h['lat']},{h['lon']}"
                wa   = f"🆘 Need {blood_group} blood urgently!\\nNearest blood bank: {h['name']}\\nPhone: {h.get('phone','—')}\\nMaps: {gmap}"
                wa_url = f"https://wa.me/?text={requests.utils.quote(wa)}"
                st.markdown(f"""<div class="adv-card" style="border-left:4px solid #dc2626">
                    <h4>🩸 {h['name']}</h4>
                    <div>📏 {h.get('Distance_km','?')} km | 📞 {h.get('phone','—')} | ⏰ {str(h.get('opening_hours','—'))[:40]}</div>
                    <div>📍 {str(h.get('addr_full','—'))[:60]}</div>
                    <div style="margin-top:.5rem">
                        <a href="{gmap}" target="_blank" style="color:#58a6ff;font-weight:700">🗺 Directions</a>
                        &nbsp;&nbsp;
                        <a href="{wa_url}" target="_blank" style="color:#25d366;font-weight:700">📱 WhatsApp SOS for {blood_group}</a>
                    </div></div>""", unsafe_allow_html=True)
        else:
            st.warning("No dedicated blood banks found nearby. Check large hospitals — most have blood banks.")

        # AI advice on blood
        if os.environ.get("GEMINI_API_KEY"):
            prompt = f"A patient urgently needs {blood_group} blood near {bb_loc}. Give 5 quick practical tips on how to arrange blood including donor apps, government helplines, social media strategies, and common mistakes to avoid. Be concise (under 200 words)."
            with st.spinner("Getting AI advice…"):
                result = call_gemini([{"role":"user","content":prompt}])
            st.markdown("#### 🤖 AI Tips for Finding Blood:")
            st.markdown(result)

# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
def render_advanced_features(default_location: str = "", df_static=None):
    """
    MediFindPro v6.0 Ultra — Complete Drop-in Replacement.
    
    Usage:
        from advanced_hospital_features import render_advanced_features
        render_advanced_features(df_static=df)
    """
    # Session defaults
    for k, v in [
        ("theme_name","🌙 Dark"),("lang","en"),("favourites",[]),
        ("ratings",{}),("ai_chat_v6",[]),("main_results_v6",[]),
        ("patient_profile",{}),("osm_results",[]),
    ]:
        if k not in st.session_state:
            st.session_state[k] = v

    inject_theme()
    t = get_theme()

    # Hero
    st.markdown(f"""<div class="adv-hero">
        <h1>{L('title')}</h1>
        <p>{L('subtitle')}</p>
    </div>""", unsafe_allow_html=True)

    # Theme + Language row
    tc = st.columns(len(THEMES)+3)
    for i, tname in enumerate(THEMES.keys()):
        with tc[i]:
            is_active = st.session_state.get("theme_name")==tname
            if st.button(tname, key=f"theme_v6_{tname}", use_container_width=True,
                         type="primary" if is_active else "secondary"):
                st.session_state["theme_name"]=tname; st.rerun()
    with tc[len(THEMES)]:
        if st.button("🇬🇧 EN", key="lang_en_v6", use_container_width=True,
                     type="primary" if st.session_state.get("lang")=="en" else "secondary"):
            st.session_state["lang"]="en"; st.rerun()
    with tc[len(THEMES)+1]:
        if st.button("🇮🇳 HI", key="lang_hi_v6", use_container_width=True,
                     type="primary" if st.session_state.get("lang")=="hi" else "secondary"):
            st.session_state["lang"]="hi"; st.rerun()
    with tc[len(THEMES)+2]:
        if st.button("🌾 PA", key="lang_pa_v6", use_container_width=True,
                     type="primary" if st.session_state.get("lang")=="pa" else "secondary"):
            st.session_state["lang"]="pa"; st.rerun()

    st.markdown("---")

    tabs = st.tabs([
        "🏥 Smart Finder",
        "🚗 Directions",
        "🚨 SOS",
        "🤖 AI Doctor",
        "👤 My Profile",
        "⚖️ Compare",
        "❤️ Favourites",
        "💡 Health Tips",
        "🛏 Beds",
        "🩸 Blood Bank",
        "📊 Analytics",
        "🗺 Specialty Map",
    ])

    with tabs[0]:  panel_main_search()
    with tabs[1]:  panel_directions()
    with tabs[2]:  panel_emergency_sos()
    with tabs[3]:  panel_ai_chat()
    with tabs[4]:  panel_patient_profile()
    with tabs[5]:  panel_compare()
    with tabs[6]:  panel_favourites()
    with tabs[7]:  panel_health_tips()
    with tabs[8]:  panel_bed_estimator()
    with tabs[9]:  panel_blood_bank()
    with tabs[10]: panel_analytics()
    with tabs[11]: panel_specialty_map(df_static)

    st.markdown("---")
    st.markdown(
        '<div style="text-align:center;opacity:.25;font-size:.72rem">'
        'MediFindPro v6.0 Ultra · OpenStreetMap · Open-Meteo · OSRM · Leaflet.js · Gemini 1.5 Flash'
        ' · Educational use only — not a substitute for professional medical advice'
        '</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# STANDALONE RUN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    st.set_page_config(
        page_title="MediFindPro v6 — Advanced Hospital Finder",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    render_advanced_features()