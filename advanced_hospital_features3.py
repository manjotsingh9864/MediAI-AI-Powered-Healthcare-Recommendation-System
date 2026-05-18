"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   MEDIFIND PRO — v5.0 ULTRA  ·  Complete Drop-in Replacement               ║
║   advanced_hospital_features.py                                             ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  NEW in v5.0:                                                               ║
║  ✅ Google-style autocomplete search bar (live Nominatim suggestions)       ║
║  ✅ Live GPS blue-dot + smooth Recenter button (Google Maps style)          ║
║  ✅ Search-as-you-pan ("Search This Area" button)                           ║
║  ✅ Hospital heatmap toggle (leaflet-heat)                                  ║
║  ✅ Drive-time isochrone rings (5 / 10 / 20 min)                            ║
║  ✅ Open-Now / Closed / Emergency-Only live status on cards & map           ║
║  ✅ Blood group filter (A+/B+/O- etc → blood banks)                        ║
║  ✅ WhatsApp SOS one-tap share                                              ║
║  ✅ Voice search (Web Speech API — Chrome/Edge)                             ║
║  ✅ Hindi / Punjabi / English language toggle                               ║
║  ✅ Patient profile panel (blood group, allergies, meds)                    ║
║  ✅ Hospital star rating system                                              ║
║  ✅ Ambulance ETA live progress bar                                         ║
║  ✅ All v4 features preserved & upgraded                                    ║
╚══════════════════════════════════════════════════════════════════════════════╝

USAGE:
    from advanced_hospital_features import render_advanced_features
    render_advanced_features(df_static=df)

FREE APIs USED:
  Nominatim · Overpass · Open-Meteo · OSRM · Leaflet.js · Gemini(opt)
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
        "title": "⚡ MediFindPro — Global Hospital & Facility Finder",
        "subtitle": "Real-time OpenStreetMap · Leaflet Maps · Live Weather + AQI · Turn-by-Turn · Emergency SOS · AI Triage",
        "search_placeholder": "Type any city, address, or paste lat,lon...",
        "search_btn": "🔍 Search Now",
        "detect_loc": "📍 Detect My Location",
        "radius": "Radius",
        "total_found": "🏥 Total Found",
        "nearest": "📏 Nearest",
        "pharmacies": "💊 Pharmacies",
        "clinics": "🏨 Clinics",
        "open_now": "🟢 Open Now",
        "closed": "🔴 Closed",
        "emergency_only": "🟡 Emergency",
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
        "describe_symptoms": "Describe your symptoms...",
        "clear_chat": "🗑 Clear Chat",
        "save": "💾 Save",
        "export_csv": "📥 Export CSV",
        "download_pdf": "📥 Download PDF Report",
        "blood_filter": "🩸 Filter by Blood Group",
        "patient_profile": "👤 Patient Profile",
        "your_name": "Your Name",
        "blood_group": "Blood Group",
        "allergies": "Known Allergies",
        "medications": "Current Medications",
        "save_profile": "💾 Save Profile",
        "whatsapp_sos": "📱 WhatsApp SOS",
        "rating": "⭐ Rate this Hospital",
        "heatmap": "🔥 Heatmap",
        "markers": "📍 Markers",
        "isochrone": "⏱ Drive-Time Rings",
        "search_area": "🔍 Search This Area",
        "recenter": "📍 Recenter",
        "voice_search": "🎙️ Voice Search",
    },
    "hi": {
        "title": "⚡ मेडीफाइंड प्रो — वैश्विक अस्पताल खोजकर्ता",
        "subtitle": "रियल-टाइम मैप · लाइव मौसम · आपातकालीन SOS · AI ट्राइएज",
        "search_placeholder": "कोई भी शहर या पता टाइप करें...",
        "search_btn": "🔍 अभी खोजें",
        "detect_loc": "📍 मेरी लोकेशन पहचानें",
        "radius": "दायरा",
        "total_found": "🏥 कुल मिले",
        "nearest": "📏 निकटतम",
        "pharmacies": "💊 फार्मेसी",
        "clinics": "🏨 क्लीनिक",
        "open_now": "🟢 अभी खुला",
        "closed": "🔴 बंद",
        "emergency_only": "🟡 आपातकाल",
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
        "export_csv": "📥 CSV डाउनलोड",
        "download_pdf": "📥 PDF रिपोर्ट",
        "blood_filter": "🩸 रक्त समूह फ़िल्टर",
        "patient_profile": "👤 रोगी प्रोफ़ाइल",
        "your_name": "आपका नाम",
        "blood_group": "रक्त समूह",
        "allergies": "एलर्जी",
        "medications": "दवाएँ",
        "save_profile": "💾 प्रोफ़ाइल सहेजें",
        "whatsapp_sos": "📱 WhatsApp SOS",
        "rating": "⭐ रेटिंग दें",
        "heatmap": "🔥 हीटमैप",
        "markers": "📍 मार्कर",
        "isochrone": "⏱ समय-दूरी वृत्त",
        "search_area": "🔍 इस क्षेत्र में खोजें",
        "recenter": "📍 केंद्रित करें",
        "voice_search": "🎙️ आवाज़ खोज",
    },
    "pa": {
        "title": "⚡ ਮੈਡੀਫਾਈਂਡ ਪ੍ਰੋ — ਗਲੋਬਲ ਹਸਪਤਾਲ ਖੋਜਕਰਤਾ",
        "subtitle": "ਰੀਅਲ-ਟਾਈਮ ਨਕਸ਼ਾ · ਲਾਈਵ ਮੌਸਮ · ਐਮਰਜੈਂਸੀ SOS · AI",
        "search_placeholder": "ਕੋਈ ਵੀ ਸ਼ਹਿਰ ਜਾਂ ਪਤਾ ਟਾਈਪ ਕਰੋ...",
        "search_btn": "🔍 ਹੁਣੇ ਖੋਜੋ",
        "detect_loc": "📍 ਮੇਰੀ ਲੋਕੇਸ਼ਨ ਲੱਭੋ",
        "radius": "ਦਾਇਰਾ",
        "total_found": "🏥 ਕੁੱਲ ਮਿਲੇ",
        "nearest": "📏 ਨਜ਼ਦੀਕੀ",
        "pharmacies": "💊 ਫਾਰਮੇਸੀ",
        "clinics": "🏨 ਕਲੀਨਿਕ",
        "open_now": "🟢 ਹੁਣ ਖੁੱਲ੍ਹਾ",
        "closed": "🔴 ਬੰਦ",
        "emergency_only": "🟡 ਐਮਰਜੈਂਸੀ",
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
        "save": "💾 ਸੁਰੱਖਿਅਤ ਕਰੋ",
        "export_csv": "📥 CSV ਡਾਊਨਲੋਡ",
        "download_pdf": "📥 PDF ਰਿਪੋਰਟ",
        "blood_filter": "🩸 ਖੂਨ ਸਮੂਹ ਫਿਲਟਰ",
        "patient_profile": "👤 ਮਰੀਜ਼ ਪ੍ਰੋਫਾਈਲ",
        "your_name": "ਤੁਹਾਡਾ ਨਾਮ",
        "blood_group": "ਖੂਨ ਸਮੂਹ",
        "allergies": "ਐਲਰਜੀ",
        "medications": "ਦਵਾਈਆਂ",
        "save_profile": "💾 ਪ੍ਰੋਫਾਈਲ ਸੁਰੱਖਿਅਤ ਕਰੋ",
        "whatsapp_sos": "📱 WhatsApp SOS",
        "rating": "⭐ ਰੇਟਿੰਗ ਦਿਓ",
        "heatmap": "🔥 ਹੀਟਮੈਪ",
        "markers": "📍 ਮਾਰਕਰ",
        "isochrone": "⏱ ਸਮਾਂ-ਦੂਰੀ ਚੱਕਰ",
        "search_area": "🔍 ਇਸ ਖੇਤਰ ਵਿੱਚ ਖੋਜੋ",
        "recenter": "📍 ਕੇਂਦਰਿਤ ਕਰੋ",
        "voice_search": "🎙️ ਆਵਾਜ਼ ਖੋਜ",
    },
}

def L(key: str) -> str:
    lang = st.session_state.get("lang", "en")
    return LANG.get(lang, LANG["en"]).get(key, LANG["en"].get(key, key))


# ─────────────────────────────────────────────────────────────────────────────
# THEMES
# ─────────────────────────────────────────────────────────────────────────────

THEMES = {
    "🌙 Dark": {
        "bg": "#0d1117", "surface": "#161b22", "card": "#1c2128",
        "border": "#30363d", "text": "#e6edf3", "muted": "#8b949e",
        "accent": "#58a6ff", "accent2": "#3fb950", "danger": "#f85149",
        "warning": "#d29922", "tag_bg": "#1f3a5f", "tag_fg": "#58a6ff",
        "metric_bg": "#1c2128",
        "gradient": "linear-gradient(135deg,#0d1117,#1c2128)",
        "header_grad": "linear-gradient(135deg,#58a6ff,#3fb950)",
        "map_style": "dark",
    },
    "☀️ Light": {
        "bg": "#f0f6ff", "surface": "#ffffff", "card": "#ffffff",
        "border": "#d0dce8", "text": "#1a202c", "muted": "#64748b",
        "accent": "#2563eb", "accent2": "#059669", "danger": "#dc2626",
        "warning": "#d97706", "tag_bg": "#dbeafe", "tag_fg": "#1e40af",
        "metric_bg": "#f0fdf4",
        "gradient": "linear-gradient(135deg,#f0f9ff,#e0f2fe)",
        "header_grad": "linear-gradient(135deg,#2563eb,#059669)",
        "map_style": "light",
    },
    "🌊 Ocean": {
        "bg": "#0a192f", "surface": "#112240", "card": "#1d3461",
        "border": "#1e4d8c", "text": "#ccd6f6", "muted": "#8892b0",
        "accent": "#64ffda", "accent2": "#57cbff", "danger": "#ff6b6b",
        "warning": "#ffd166", "tag_bg": "#1e4d8c", "tag_fg": "#64ffda",
        "metric_bg": "#112240",
        "gradient": "linear-gradient(135deg,#0a192f,#112240)",
        "header_grad": "linear-gradient(135deg,#64ffda,#57cbff)",
        "map_style": "dark",
    },
    "🌅 Sunset": {
        "bg": "#1a0800", "surface": "#2d1200", "card": "#3d1800",
        "border": "#7c3200", "text": "#ffe4c4", "muted": "#c4956a",
        "accent": "#ff8c42", "accent2": "#ffb347", "danger": "#ff4444",
        "warning": "#ffd700", "tag_bg": "#7c3200", "tag_fg": "#ff8c42",
        "metric_bg": "#2d1200",
        "gradient": "linear-gradient(135deg,#1a0800,#3d1800)",
        "header_grad": "linear-gradient(135deg,#ff8c42,#ffb347)",
        "map_style": "dark",
    },
    "💚 Medical": {
        "bg": "#051a0f", "surface": "#0a2e1a", "card": "#0d3d22",
        "border": "#1a6b3c", "text": "#d4f5e2", "muted": "#7abf9a",
        "accent": "#00e676", "accent2": "#69f0ae", "danger": "#ff5252",
        "warning": "#ffab40", "tag_bg": "#1a6b3c", "tag_fg": "#00e676",
        "metric_bg": "#0a2e1a",
        "gradient": "linear-gradient(135deg,#051a0f,#0d3d22)",
        "header_grad": "linear-gradient(135deg,#00e676,#69f0ae)",
        "map_style": "dark",
    },
}


def get_theme() -> dict:
    return THEMES.get(st.session_state.get("theme_name", "🌙 Dark"), THEMES["🌙 Dark"])


def inject_theme():
    t = get_theme()
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap');
    html,body,[data-testid="stAppViewContainer"],[data-testid="stMain"],.main,.block-container{{
        background:{t['bg']} !important;color:{t['text']} !important;
        font-family:'Outfit',sans-serif !important;
    }}
    [data-testid="stSidebar"]{{background:{t['surface']} !important;border-right:1px solid {t['border']};}}
    h1,h2,h3,h4,h5{{font-family:'Outfit',sans-serif;color:{t['text']} !important;font-weight:700;}}
    .adv-card{{background:{t['card']};border:1px solid {t['border']};border-radius:20px;
        padding:1.3rem 1.5rem;margin:.7rem 0;box-shadow:0 4px 24px rgba(0,0,0,.13);
        transition:all .22s cubic-bezier(.4,0,.2,1);position:relative;overflow:hidden;}}
    .adv-card::before{{content:'';position:absolute;top:0;left:0;right:0;height:3px;
        background:{t['header_grad']};border-radius:20px 20px 0 0;}}
    .adv-card:hover{{transform:translateY(-3px);box-shadow:0 12px 40px rgba(0,0,0,.22);
        border-color:{t['accent']}55;}}
    .adv-card h4{{color:{t['accent']} !important;margin-bottom:.4rem;font-size:1.05rem;}}
    .adv-card p,.adv-card span,.adv-card div{{color:{t['text']};font-size:.9rem;}}
    .tag-adv{{display:inline-block;background:{t['tag_bg']};color:{t['tag_fg']};
        border-radius:50px;padding:.18rem .75rem;font-size:.78rem;font-weight:600;margin:2px;
        border:1px solid {t['tag_fg']}33;}}
    .tag-danger{{background:#3d151511;color:{t['danger']};border-color:{t['danger']}44;}}
    .tag-ok{{background:#0d2e1a11;color:{t['accent2']};border-color:{t['accent2']}44;}}
    .tag-warn{{background:#3d2c0011;color:{t['warning']};border-color:{t['warning']}44;}}
    .section-banner{{background:{t['header_grad']};border-radius:14px;padding:.9rem 1.4rem;
        margin:1.4rem 0 .9rem 0;font-size:1.15rem;font-weight:800;color:white;
        letter-spacing:.02em;box-shadow:0 4px 20px rgba(0,0,0,.18);}}
    .weather-card{{background:{t['gradient']};border:1px solid {t['accent']}44;
        border-radius:24px;padding:2rem;text-align:center;}}
    .sos-panel{{background:linear-gradient(135deg,#3d000033,#20000055);
        border:2px solid {t['danger']};border-radius:20px;padding:1.5rem;
        animation:sosPulse 2s ease-in-out infinite;}}
    @keyframes sosPulse{{0%,100%{{box-shadow:0 0 0 0 {t['danger']}44;}}
        50%{{box-shadow:0 0 0 16px transparent;}}}}
    div[data-testid="stMetric"]{{background:{t['metric_bg']} !important;
        border-radius:16px !important;padding:1rem .8rem !important;
        border:1px solid {t['border']} !important;box-shadow:0 2px 12px rgba(0,0,0,.1) !important;}}
    div[data-testid="stMetric"] *{{color:{t['text']} !important;}}
    div[data-testid="stMetric"] [data-testid="stMetricValue"]{{color:{t['accent']} !important;font-weight:800 !important;}}
    .chat-user{{background:{t['accent']}18;border-radius:16px 16px 4px 16px;
        padding:.8rem 1.1rem;margin:.5rem 0;border-left:3px solid {t['accent']};color:{t['text']};}}
    .chat-bot{{background:{t['surface']};border:1px solid {t['border']};
        border-radius:16px 16px 16px 4px;padding:.8rem 1.1rem;margin:.5rem 0;color:{t['text']};}}
    .compare-table{{width:100%;border-collapse:collapse;font-size:.88rem;border-radius:12px;overflow:hidden;}}
    .compare-table th{{background:{t['accent']};color:white;padding:.7rem 1rem;text-align:left;}}
    .compare-table td{{padding:.6rem 1rem;border-bottom:1px solid {t['border']};color:{t['text']};}}
    .compare-table tr:nth-child(even) td{{background:{t['surface']};}}
    .stTabs [data-baseweb="tab"]{{color:{t['muted']} !important;font-family:'Outfit',sans-serif;font-weight:500;}}
    .stTabs [aria-selected="true"]{{color:{t['accent']} !important;border-bottom:2px solid {t['accent']} !important;font-weight:700;}}
    .stTabs [data-baseweb="tab-list"]{{background:{t['surface']} !important;border-radius:12px;padding:4px;}}
    input,textarea,[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{{
        background:{t['surface']} !important;color:{t['text']} !important;
        border:1.5px solid {t['border']} !important;border-radius:10px !important;
        font-family:'Outfit',sans-serif !important;}}
    input:focus,textarea:focus{{border-color:{t['accent']} !important;
        box-shadow:0 0 0 3px {t['accent']}22 !important;}}
    .stButton>button{{background:{t['header_grad']} !important;color:white !important;
        border:none !important;border-radius:10px !important;
        font-family:'Outfit',sans-serif !important;font-weight:600 !important;
        transition:all .2s !important;}}
    .stButton>button:hover{{transform:translateY(-2px) !important;
        box-shadow:0 8px 24px rgba(0,0,0,.25) !important;filter:brightness(1.1) !important;}}
    .adv-hero{{background:{t['gradient']};border:1px solid {t['border']};
        border-radius:24px;padding:2rem 2.5rem;margin-bottom:1.5rem;
        position:relative;overflow:hidden;}}
    .adv-hero h1{{background:{t['header_grad']};-webkit-background-clip:text;
        -webkit-text-fill-color:transparent;background-clip:text;
        font-size:2rem;font-weight:900;margin:0;}}
    .adv-hero p{{color:{t['muted']};margin:.4rem 0 0 0;font-size:.95rem;}}
    .dir-step{{background:{t['surface']};border-left:3px solid {t['accent']};
        border-radius:0 10px 10px 0;padding:.5rem .9rem;margin:.3rem 0;
        font-size:.88rem;color:{t['text']};}}
    .fc-card{{background:{t['card']};border:1px solid {t['border']};border-radius:14px;
        padding:.9rem .5rem;text-align:center;transition:transform .2s;}}
    .fc-card:hover{{transform:scale(1.04);}}
    .aqi-good{{color:#16a34a;font-weight:800;font-size:1.2rem;}}
    .aqi-mod{{color:#ca8a04;font-weight:800;font-size:1.2rem;}}
    .aqi-bad{{color:#dc2626;font-weight:800;font-size:1.2rem;}}
    .status-open{{color:#16a34a;font-weight:700;}}
    .status-closed{{color:#dc2626;font-weight:700;}}
    .status-emg{{color:#d97706;font-weight:700;}}
    .star-rating{{font-size:1.2rem;cursor:pointer;}}
    .eta-bar{{background:#1c2128;border-radius:10px;overflow:hidden;height:10px;margin:.5rem 0;}}
    .eta-fill{{height:10px;border-radius:10px;background:linear-gradient(90deg,#58a6ff,#3fb950);
        animation:etaMove 2s ease-in-out infinite alternate;}}
    @keyframes etaMove{{from{{width:30%}}to{{width:90%}}}}
    .profile-card{{background:{t['card']};border:2px solid {t['accent']}44;border-radius:20px;padding:1.5rem;}}
    .lang-btn{{padding:.4rem .9rem;border-radius:8px;border:1px solid {t['border']};
        background:{t['surface']};color:{t['text']};cursor:pointer;font-family:'Outfit',sans-serif;
        font-weight:600;font-size:.85rem;transition:all .2s;}}
    .lang-btn:hover,.lang-btn.active{{background:{t['accent']};color:white;border-color:{t['accent']};}}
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
    "Diabetes":     ["🥗 Low-glycemic diet — veg, whole grains, lean protein.",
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
    "Default":      ["🥤 8–10 glasses of water daily.",
                     "🛌 7–9 hours quality sleep.",
                     "🥦 Eat a rainbow of vegetables.",
                     "🏃 150 min moderate activity per week.",
                     "🩺 Annual preventive check-ups even when well."],
}

EMERGENCY_CONTACTS = {
    "🆘 National Emergency": "112", "🚑 Ambulance": "108",
    "🚔 Police": "100",            "🔥 Fire": "101",
    "👩 Women Helpline": "1091",   "👶 Child Helpline": "1098",
    "🌪 NDMA Disaster": "1078",    "☠️ Poison Control": "1800-11-6117",
}

AMENITY_COLORS = {
    "hospital":"#ef4444","clinic":"#3b82f6","doctors":"#8b5cf6",
    "pharmacy":"#10b981","laboratory":"#f59e0b","dentist":"#ec4899",
    "healthcare":"#06b6d4","nursing_home":"#f97316","medical_centre":"#84cc16",
    "blood_bank":"#ef4444","chemist":"#10b981","doctor":"#8b5cf6",
}
AMENITY_ICONS = {
    "hospital":"🏥","clinic":"🏨","doctors":"👨‍⚕️","pharmacy":"💊",
    "laboratory":"🔬","dentist":"🦷","healthcare":"🩺",
    "nursing_home":"🏠","medical_centre":"🏪",
    "blood_bank":"🩸","chemist":"💊","doctor":"👨‍⚕️",
}

BLOOD_GROUPS = ["Any", "A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]


# ─────────────────────────────────────────────────────────────────────────────
# OPENING HOURS PARSER
# ─────────────────────────────────────────────────────────────────────────────

def parse_open_status(opening_hours: str) -> str:
    """Returns 'open', 'closed', or 'emergency' based on OSM opening_hours."""
    if not opening_hours or opening_hours in ["—", "", "24/7"]:
        return "open" if opening_hours == "24/7" else "unknown"
    try:
        now   = datetime.now()
        day   = now.strftime("%a").lower()[:2]  # mo,tu,we,th,fr,sa,su
        hour  = now.hour + now.minute / 60
        oh    = opening_hours.lower()
        if "24/7" in oh:
            return "open"
        # Simple heuristic: look for time ranges like 08:00-20:00
        import re
        times = re.findall(r'(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})', oh)
        if times:
            for sh, sm, eh, em in times:
                start = int(sh) + int(sm)/60
                end   = int(eh) + int(em)/60
                if start <= hour <= end:
                    return "open"
            return "closed"
    except Exception:
        pass
    return "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# API HELPERS
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(ttl=300)
def osm_autocomplete(query: str) -> List[Dict]:
    """Returns up to 8 location suggestions for autocomplete dropdown."""
    if len(query) < 3:
        return []
    try:
        r = requests.get(
            f"{NOMINATIM_URL}/search",
            params={"q": query, "format": "json", "limit": 8,
                    "addressdetails": 1, "extratags": 0},
            headers={"User-Agent": "MediFindPro/5.0"},
            timeout=6,
        )
        results = []
        for d in r.json():
            addr = d.get("address", {})
            label = ", ".join(filter(None, [
                d.get("display_name","").split(",")[0],
                addr.get("city") or addr.get("town") or addr.get("village",""),
                addr.get("state",""), addr.get("country",""),
            ]))
            results.append({
                "label": label[:80],
                "lat": float(d["lat"]),
                "lon": float(d["lon"]),
            })
        return results
    except Exception:
        return []


@st.cache_data(ttl=600)
def osm_geocode(place: str) -> Optional[Tuple[float, float]]:
    attempts = [place, place + " city", place + " centre"]
    for q in attempts:
        try:
            r = requests.get(
                f"{NOMINATIM_URL}/search",
                params={"q": q, "format": "json", "limit": 1, "addressdetails": 1},
                headers={"User-Agent": "MediFindPro/5.0"},
                timeout=12,
            )
            d = r.json()
            if d:
                return float(d[0]["lat"]), float(d[0]["lon"])
        except Exception:
            pass
    return None


@st.cache_data(ttl=600)
def osm_reverse(lat: float, lon: float) -> str:
    try:
        r = requests.get(
            f"{NOMINATIM_URL}/reverse",
            params={"lat": lat, "lon": lon, "format": "json"},
            headers={"User-Agent": "MediFindPro/5.0"},
            timeout=8,
        )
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
);
out center tags;""",
        f"""[out:json][timeout:60];
(
  node["shop"="chemist"](around:{min(radius_m,15000)},{lat},{lon});
  way["shop"="chemist"](around:{min(radius_m,15000)},{lat},{lon});
  node["building"="hospital"](around:{radius_m},{lat},{lon});
  way["building"="hospital"](around:{radius_m},{lat},{lon});
  node["office"="doctor"](around:{radius_m},{lat},{lon});
);
out center tags;""",
        f"""[out:json][timeout:60];
(
  node["name"~"[Hh]ospital|[Cc]linic|[Mm]edical|[Pp]harma|[Cc]hemist"](around:{min(radius_m,20000)},{lat},{lon});
  way["name"~"[Hh]ospital|[Cc]linic|[Mm]edical"](around:{min(radius_m,20000)},{lat},{lon});
  node["emergency"="yes"](around:{radius_m},{lat},{lon});
);
out center tags;""",
    ]

    seen    = set()
    results = []

    for query in queries:
        data = None
        for server in OVERPASS_SERVERS:
            try:
                r = requests.post(server, data={"data": query}, timeout=50,
                                  headers={"User-Agent": "MediFindPro/5.0"})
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

            name = (tags.get("name") or tags.get("name:en") or
                    tags.get("operator") or "Unnamed Facility").strip()
            key  = f"{name[:28]}_{round(float(clat),3)}_{round(float(clon),3)}"
            if key in seen:
                continue
            seen.add(key)

            amenity = tags.get("amenity") or tags.get("healthcare")
            if not amenity and tags.get("shop") == "chemist":    amenity = "pharmacy"
            if not amenity and tags.get("building") == "hospital": amenity = "hospital"
            if not amenity and tags.get("office") == "doctor":    amenity = "doctors"
            if not amenity and tags.get("emergency") == "yes":    amenity = "hospital"
            if not amenity:
                nm = name.lower()
                if "hospital" in nm or "infirmary" in nm: amenity = "hospital"
                elif "clinic"  in nm: amenity = "clinic"
                elif "pharma"  in nm or "chemist" in nm: amenity = "pharmacy"
                else: amenity = "clinic"

            oh     = tags.get("opening_hours", "—")
            status = parse_open_status(oh)

            results.append({
                "name":          name,
                "lat":           float(clat),
                "lon":           float(clon),
                "amenity":       amenity,
                "phone":         (tags.get("phone") or tags.get("contact:phone") or
                                  tags.get("phone:mobile") or "—"),
                "website":       tags.get("website") or tags.get("contact:website") or "",
                "beds":          tags.get("beds", "—"),
                "opening_hours": oh,
                "open_status":   status,
                "emergency":     tags.get("emergency", "—"),
                "operator":      tags.get("operator", "—"),
                "wheelchair":    tags.get("wheelchair", "—"),
                "speciality":    tags.get("healthcare:speciality", "—"),
                "blood_bank":    "yes" if "blood" in name.lower() or amenity == "blood_bank" else tags.get("blood_bank","no"),
                "addr_full":     ", ".join(filter(None, [
                    tags.get("addr:housenumber",""), tags.get("addr:street",""),
                    tags.get("addr:city",""), tags.get("addr:state",""),
                ])) or "—",
            })

    return results


@st.cache_data(ttl=600)
def fetch_weather(lat: float, lon: float) -> Optional[Dict]:
    try:
        r = requests.get(WEATHER_URL, params={
            "latitude": lat, "longitude": lon,
            "current_weather": True,
            "hourly": "relative_humidity_2m,apparent_temperature,precipitation_probability,windspeed_10m",
            "daily":  "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max,uv_index_max",
            "forecast_days": 5, "timezone": "auto",
        }, timeout=12)
        return r.json()
    except Exception:
        return None


@st.cache_data(ttl=600)
def fetch_aqi(lat: float, lon: float) -> Optional[Dict]:
    try:
        r = requests.get(AQI_URL, params={
            "latitude": lat, "longitude": lon,
            "hourly": "pm2_5,pm10,european_aqi,us_aqi",
            "forecast_days": 1, "timezone": "auto",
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
                        "road":  step.get("name", ""),
                        "dist":  dist,
                    })
        coords = [[c[1], c[0]] for c in route.get("geometry",{}).get("coordinates",[])]
        return {
            "distance_km":  round(route["distance"] / 1000, 2),
            "duration_min": round(route["duration"]  / 60,   1),
            "steps":        steps,
            "coords":       coords,
        }
    except Exception:
        return None


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2-p1)/2)**2 +
         math.cos(p1)*math.cos(p2)*math.sin(math.radians(lon2-lon1)/2)**2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


def call_gemini(messages: list, system: str = "") -> str:
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return "⚠️ Set GEMINI_API_KEY in your .env to enable AI chat."
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model  = genai.GenerativeModel("gemini-1.5-flash")
        prompt = system + "\n\n"
        for m in messages:
            prompt += f"{'User' if m['role']=='user' else 'Assistant'}: {m['content']}\n"
        prompt += "Assistant:"
        return model.generate_content(prompt).text
    except Exception as e:
        return f"AI Error: {e}"


def generate_pdf(hospitals, location, query=""):
    try:
        from fpdf import FPDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_font("Helvetica", "B", 18)
        pdf.set_text_color(37, 99, 235)
        pdf.cell(0, 12, "MediFindPro v5 — Hospital Report", ln=True, align="C")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 6,
            f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}  |  Location: {location}",
            ln=True, align="C")
        pdf.ln(4)
        pdf.set_draw_color(37, 99, 235)
        pdf.set_line_width(0.5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)
        for i, h in enumerate(hospitals[:25], 1):
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(30, 30, 30)
            pdf.cell(0, 7, f"{i}. {str(h.get('name','?'))[:70]}", ln=True)
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(80, 80, 80)
            status = h.get("open_status","unknown")
            status_txt = "Open Now" if status=="open" else ("Closed" if status=="closed" else "Unknown")
            for d in [
                f"Type: {h.get('amenity','—')}   Status: {status_txt}",
                f"Phone: {h.get('phone','—')}",
                f"Beds: {h.get('beds','—')}",
                f"Hours: {h.get('opening_hours','—')}",
                f"Distance: {h.get('Distance_km','—')} km",
                f"Rating: {'⭐' * int(st.session_state.get('ratings',{}).get(h.get('name',''),0))}",
            ]:
                pdf.cell(8); pdf.cell(0, 4, d, ln=True)
            pdf.ln(2)
        return bytes(pdf.output())
    except Exception:
        return b""


# ─────────────────────────────────────────────────────────────────────────────
# MEGA LEAFLET MAP  — v5.0
# ─────────────────────────────────────────────────────────────────────────────

def render_leaflet_map(
    facilities: List[Dict],
    user_coords: Tuple[float, float],
    height: int = 580,
    map_style: str = "dark",
    route_coords: Optional[List] = None,
    show_isochrone: bool = False,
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
        }
        for f in facilities
    ])
    route_json = json.dumps(route_coords or [])
    ulat, ulon = user_coords
    init_layer = "dark" if map_style == "dark" else "light"
    iso_js     = "true" if show_isochrone else "false"

    html_code = f"""
<!DOCTYPE html>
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

/* ── Layer switcher ── */
.layer-ctrl{{position:absolute;top:10px;right:10px;z-index:900;
  background:rgba(13,17,23,.93);border:1px solid #30363d;
  border-radius:10px;overflow:hidden;backdrop-filter:blur(8px)}}
.lbtn{{display:flex;align-items:center;gap:7px;padding:7px 13px;cursor:pointer;
  font-size:12px;font-weight:500;color:#e6edf3;border-bottom:1px solid #30363d;
  transition:background .15s;user-select:none}}
.lbtn:last-child{{border-bottom:none}}
.lbtn:hover{{background:rgba(88,166,255,.18)}}
.lbtn.active{{color:#58a6ff;background:rgba(88,166,255,.15)}}
.ldot{{width:10px;height:10px;border-radius:50%;flex-shrink:0}}

/* ── FAB Controls ── */
.fab-wrap{{position:absolute;bottom:28px;right:12px;z-index:900;display:flex;flex-direction:column;gap:8px}}
.fab{{width:42px;height:42px;border-radius:50%;border:none;cursor:pointer;
  display:flex;align-items:center;justify-content:center;font-size:18px;
  box-shadow:0 4px 16px rgba(0,0,0,.5);transition:all .2s;user-select:none}}
.fab-loc{{background:#3fb950;color:#fff}}
.fab-loc:hover{{transform:scale(1.1);background:#4ade80}}
.fab-heat{{background:#f59e0b;color:#fff}}
.fab-heat:hover{{transform:scale(1.1)}}
.fab-iso{{background:#8b5cf6;color:#fff}}
.fab-iso:hover{{transform:scale(1.1)}}
.fab-fit{{background:#58a6ff;color:#fff}}
.fab-fit:hover{{transform:scale(1.1)}}

/* ── Search-this-area button ── */
.search-area-btn{{position:absolute;top:10px;left:50%;transform:translateX(-50%);
  z-index:900;background:#1c2128;color:#58a6ff;border:1.5px solid #58a6ff;
  border-radius:20px;padding:7px 18px;font-size:13px;font-weight:700;cursor:pointer;
  display:none;backdrop-filter:blur(6px);box-shadow:0 4px 16px rgba(0,0,0,.4);
  transition:all .2s;white-space:nowrap}}
.search-area-btn:hover{{background:#58a6ff;color:#fff}}

/* ── Compass ── */
.compass{{position:absolute;bottom:100px;right:12px;z-index:900;
  width:38px;height:38px;background:rgba(13,17,23,.85);border-radius:50%;
  border:1px solid #30363d;display:flex;align-items:center;justify-content:center;
  font-size:20px;cursor:pointer;backdrop-filter:blur(6px);
  box-shadow:0 2px 10px rgba(0,0,0,.4)}}

/* ── Popups ── */
.leaflet-popup-content-wrapper{{background:#1c2128 !important;color:#e6edf3 !important;
  border:1px solid #30363d !important;border-radius:12px !important;
  box-shadow:0 8px 32px rgba(0,0,0,.6) !important}}
.leaflet-popup-tip{{background:#1c2128 !important}}
.leaflet-popup-content{{margin:12px 14px !important;min-width:200px}}
.pname{{font-weight:700;font-size:14px;margin-bottom:5px;color:#e6edf3}}
.prow{{font-size:12px;color:#8b949e;margin:3px 0}}
.prow b{{color:#e6edf3}}
.pbtn{{display:inline-block;margin-top:8px;margin-right:5px;padding:5px 11px;
  border-radius:7px;border:none;cursor:pointer;font-size:12px;font-weight:600}}
.pbtn-dir{{background:#58a6ff;color:#fff}}
.pbtn-wa{{background:#25d366;color:#fff}}
.pstatus-open{{color:#3fb950;font-weight:700;font-size:11px}}
.pstatus-closed{{color:#f85149;font-weight:700;font-size:11px}}
.pstatus-unknown{{color:#d29922;font-weight:700;font-size:11px}}
.pstar{{font-size:13px}}

/* ── GPS pulse ── */
@keyframes gpsPulse{{0%{{transform:scale(1);opacity:0.8}}100%{{transform:scale(2.5);opacity:0}}}}
.gps-pulse{{animation:gpsPulse 1.8s ease-out infinite}}
</style>
</head>
<body>
<div id="map"></div>

<!-- Layer switcher -->
<div class="layer-ctrl" id="layerCtrl">
  <div class="lbtn active" onclick="swL('dark',this)"><div class="ldot" style="background:#1c2128;border:1px solid #444"></div>Dark</div>
  <div class="lbtn" onclick="swL('light',this)"><div class="ldot" style="background:#f0f6ff;border:1px solid #aaa"></div>Light</div>
  <div class="lbtn" onclick="swL('sat',this)"><div class="ldot" style="background:#2d4a3e"></div>Satellite</div>
  <div class="lbtn" onclick="swL('topo',this)"><div class="ldot" style="background:#b8d8a0"></div>Topo</div>
  <div class="lbtn" onclick="swL('hybrid',this)"><div class="ldot" style="background:linear-gradient(135deg,#2d4a3e 50%,#b8d8a0 50%)"></div>Hybrid</div>
</div>

<!-- Search-this-area -->
<button class="search-area-btn" id="searchAreaBtn" onclick="searchThisArea()">🔍 Search This Area</button>

<!-- FAB buttons -->
<div class="fab-wrap">
  <button class="fab fab-loc" title="Recenter to my location" onclick="recenter()">📍</button>
  <button class="fab fab-heat" title="Toggle Heatmap" onclick="toggleHeat()">🔥</button>
  <button class="fab fab-iso" title="Drive-Time Rings" onclick="toggleIso()">⏱</button>
  <button class="fab fab-fit" title="Fit all markers" onclick="fitAll()">🗺</button>
</div>

<!-- Compass -->
<div class="compass" id="compass" title="Compass / Reset North" onclick="map.setBearing && map.setBearing(0)">🧭</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<script src="https://unpkg.com/leaflet-minimap@3.6.1/dist/Control.MiniMap.min.js"></script>
<script src="https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js"></script>
<script>
const FACILITIES = {facilities_json};
const ROUTE      = {route_json};
const ULAT       = {ulat};
const ULON       = {ulon};
const SHOW_ISO   = {iso_js};

const COLORS = {{
  hospital:'#ef4444',clinic:'#3b82f6',pharmacy:'#10b981',
  laboratory:'#f59e0b',doctors:'#8b5cf6',dentist:'#ec4899',
  healthcare:'#06b6d4',nursing_home:'#f97316',medical_centre:'#84cc16',
  blood_bank:'#ef4444',chemist:'#10b981',doctor:'#8b5cf6'
}};
const EMOJIS = {{
  hospital:'🏥',clinic:'🏨',pharmacy:'💊',laboratory:'🔬',
  doctors:'👨‍⚕️',dentist:'🦷',healthcare:'🩺',nursing_home:'🏠',
  medical_centre:'🏪',blood_bank:'🩸',chemist:'💊',doctor:'👨‍⚕️'
}};

/* ── Tile layers ── */
const tileLayers = {{
  dark:   L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{attribution:'© OSM © CARTO',maxZoom:19}}),
  light:  L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{attribution:'© OSM © CARTO',maxZoom:19}}),
  sat:    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}',{{attribution:'© Esri',maxZoom:19}}),
  topo:   L.tileLayer('https://{{s}}.tile.opentopomap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'© OpenTopoMap',maxZoom:17}}),
  hybrid: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}',{{attribution:'© Esri',maxZoom:19}}),
}};

let curL    = '{init_layer}';
let activeT = null;
let heatOn  = false;
let isoOn   = false;
let heatLayer = null;
let isoLayers = [];
let userMarker = null;
let userPulse  = null;
let userLat    = ULAT;
let userLon    = ULON;
let gpsWatch   = null;

/* ── Map init ── */
const map = L.map('map',{{zoomControl:false,attributionControl:true}}).setView([ULAT,ULON],14);
activeT   = tileLayers[curL].addTo(map);

L.control.zoom({{position:'topright'}}).addTo(map);

/* ── Minimap ── */
const miniTile = L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{attribution:''}});
new L.Control.MiniMap(miniTile,{{toggleDisplay:true,position:'bottomleft',width:130,height:90,zoomLevelOffset:-5}}).addTo(map);

/* ── Marker cluster ── */
const mcluster = L.markerClusterGroup({{
  chunkedLoading:true, spiderfyOnMaxZoom:true,
  showCoverageOnHover:false, maxClusterRadius:55,
  iconCreateFunction(c){{
    const n=c.getChildCount(), sz=n<10?30:n<50?36:44;
    return L.divIcon({{
      html:`<div style="width:${{sz}}px;height:${{sz}}px;background:#58a6ff;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:${{Math.round(sz*.4)}}px;border:3px solid rgba(255,255,255,.35);box-shadow:0 2px 14px rgba(0,0,0,.5)">${{n}}</div>`,
      className:'',iconSize:[sz,sz]
    }});
  }}
}});
map.addLayer(mcluster);

/* ── Icon factory ── */
function mkIcon(type,status){{
  const c = COLORS[type]||'#3b82f6';
  const e = EMOJIS[type]||'🏥';
  const sz= 30;
  const ring = status==='open'?'#3fb950':status==='closed'?'#f85149':'#d29922';
  return L.divIcon({{
    html:`<div style="width:${{sz}}px;height:${{sz}}px;background:${{c}};border-radius:50% 50% 50% 4px;transform:rotate(-45deg);border:3px solid ${{ring}};box-shadow:0 3px 14px rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center"><span style="transform:rotate(45deg);font-size:13px;line-height:1">${{e}}</span></div>`,
    className:'',iconSize:[sz,sz],iconAnchor:[sz/2,sz]
  }});
}}

/* ── Add facility markers ── */
const markerList = [];
FACILITIES.forEach(f=>{{
  const color = COLORS[f.amenity]||'#3b82f6';
  const emoji = EMOJIS[f.amenity]||'🏥';
  const dist  = typeof f.dist==='number'?f.dist.toFixed(1)+' km':f.dist+' km';
  const gmap  = `https://www.google.com/maps/search/?api=1&query=${{f.lat}},${{f.lon}}`;
  const waMsg = encodeURIComponent(`🚨 Emergency! I need help.\\nNearest hospital: ${{f.name}}\\nAddress: ${{f.addr}}\\nPhone: ${{f.phone}}\\nMaps: ${{gmap}}`);
  const waUrl = `https://wa.me/?text=${{waMsg}}`;
  const stars = '⭐'.repeat(Math.round(f.rating||0));
  const stClass= f.status==='open'?'pstatus-open':f.status==='closed'?'pstatus-closed':'pstatus-unknown';
  const stText = f.status==='open'?'🟢 Open Now':f.status==='closed'?'🔴 Closed':'🟡 Status Unknown';
  const marker = L.marker([f.lat,f.lon],{{icon:mkIcon(f.amenity,f.status)}});
  marker.bindPopup(`
    <div class="pname">${{emoji}} ${{f.name}}</div>
    <div class="${{stClass}}">${{stText}}</div>
    <div class="prow"><span style="color:${{color}};font-weight:600">${{f.amenity}}</span> · ${{dist}}</div>
    ${{f.phone&&f.phone!=='—'?'<div class="prow">📞 <b>'+f.phone+'</b></div>':''}}
    ${{f.hours&&f.hours!=='—'?'<div class="prow">⏰ '+f.hours.slice(0,35)+'</div>':''}}
    ${{f.beds&&f.beds!=='—'?'<div class="prow">🛏 '+f.beds+' beds</div>':''}}
    ${{f.addr&&f.addr!=='—'?'<div class="prow">📍 '+f.addr.slice(0,55)+'</div>':''}}
    ${{f.emg&&f.emg!=='—'&&f.emg!=='no'?'<div class="prow" style="color:#f85149">🚨 Emergency Available</div>':''}}
    ${{stars?'<div class="pstar">'+stars+'</div>':''}}
    <div>
      <a href="${{gmap}}" target="_blank" class="pbtn pbtn-dir">🚗 Directions</a>
      <a href="${{waUrl}}" target="_blank" class="pbtn pbtn-wa">📱 WhatsApp SOS</a>
    </div>
  `,{{maxWidth:280}});
  mcluster.addLayer(marker);
  markerList.push(marker);
}});

/* ── Heat layer ── */
if(FACILITIES.length>0){{
  const heatPts = FACILITIES.map(f=>[f.lat,f.lon,0.6]);
  heatLayer = L.heatLayer(heatPts,{{radius:35,blur:25,maxZoom:16,gradient:{{0.2:'#3b82f6',0.5:'#f59e0b',0.8:'#ef4444'}}}});
}}

/* ── User location dot ── */
function drawUser(lat,lon){{
  if(userMarker) map.removeLayer(userMarker);
  if(userPulse)  map.removeLayer(userPulse);
  userPulse  = L.circleMarker([lat,lon],{{radius:20,color:'#4ade80',fillColor:'#4ade80',fillOpacity:.15,weight:2,className:'gps-pulse'}}).addTo(map);
  userMarker = L.circleMarker([lat,lon],{{radius:8,color:'#fff',fillColor:'#4ade80',fillOpacity:1,weight:3}}).addTo(map)
    .bindPopup('<b>📍 Your Current Location</b>');
  userLat=lat; userLon=lon;
}}
drawUser(ULAT,ULON);

/* ── Live GPS watch ── */
function startGPS(){{
  if(!navigator.geolocation)return;
  if(gpsWatch) navigator.geolocation.clearWatch(gpsWatch);
  gpsWatch = navigator.geolocation.watchPosition(function(p){{
    drawUser(p.coords.latitude,p.coords.longitude);
  }},null,{{enableHighAccuracy:true,timeout:10000,maximumAge:5000}});
}}
startGPS();

/* ── Recenter ── */
function recenter(){{
  if(navigator.geolocation){{
    navigator.geolocation.getCurrentPosition(function(p){{
      drawUser(p.coords.latitude,p.coords.longitude);
      map.flyTo([p.coords.latitude,p.coords.longitude],16,{{duration:1.2}});
    }},function(){{
      map.flyTo([userLat,userLon],16,{{duration:1.2}});
    }},{{enableHighAccuracy:true,timeout:8000}});
  }} else {{
    map.flyTo([userLat,userLon],16,{{duration:1.2}});
  }}
}}

/* ── Fit all markers ── */
function fitAll(){{
  if(FACILITIES.length===0){{map.flyTo([ULAT,ULON],14);return;}}
  const bounds=mcluster.getBounds();
  if(bounds.isValid()) map.flyToBounds(bounds,{{padding:[40,40],maxZoom:16,duration:1}});
}}

/* ── Heatmap toggle ── */
function toggleHeat(){{
  if(!heatLayer)return;
  if(heatOn){{
    map.removeLayer(heatLayer);
    map.addLayer(mcluster);
    heatOn=false;
  }}else{{
    map.removeLayer(mcluster);
    map.addLayer(heatLayer);
    heatOn=true;
  }}
}}

/* ── Isochrone rings (approximate using circles with OSRM speed ~40km/h) ── */
function toggleIso(){{
  if(isoOn){{
    isoLayers.forEach(l=>map.removeLayer(l));
    isoLayers=[];
    isoOn=false;
    return;
  }}
  const speeds_kmh=40;
  const mins=[5,10,20];
  const colors=['#3fb950','#f59e0b','#ef4444'];
  mins.forEach((m,i)=>{{
    const radiusMeters=(speeds_kmh*1000/60)*m;
    const c=L.circle([userLat,userLon],{{
      radius:radiusMeters, color:colors[i], fillColor:colors[i],
      fillOpacity:.08, weight:2, dashArray:'6,4'
    }}).addTo(map);
    const label=L.marker([userLat,userLon-radiusMeters/111320],{{
      icon:L.divIcon({{html:`<div style="background:${{colors[i]}};color:#fff;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:700;white-space:nowrap">${{m}} min drive</div>`,className:''}})
    }}).addTo(map);
    isoLayers.push(c,label);
  }});
  isoOn=true;
}}

/* ── Search-this-area ── */
let panTimer=null;
map.on('moveend',function(){{
  clearTimeout(panTimer);
  panTimer=setTimeout(function(){{
    document.getElementById('searchAreaBtn').style.display='block';
  }},600);
}});

function searchThisArea(){{
  const c=map.getCenter();
  document.getElementById('searchAreaBtn').style.display='none';
  // Post message to parent Streamlit for re-search (best effort in iframe)
  try{{
    window.parent.postMessage({{type:'medifind_search_area',lat:c.lat,lon:c.lng}},'*');
  }}catch(e){{}}
  // Fallback: update user marker to new center
  drawUser(c.lat,c.lng);
}}

/* ── Layer switcher ── */
function swL(name,el){{
  if(curL===name)return;
  map.removeLayer(activeT);
  activeT=tileLayers[name].addTo(map);
  activeT.bringToBack();
  curL=name;
  document.querySelectorAll('.lbtn').forEach(b=>b.classList.remove('active'));
  el.classList.add('active');
}}

/* ── Route ── */
if(ROUTE&&ROUTE.length>0){{
  L.polyline(ROUTE,{{color:'#58a6ff',weight:5,opacity:.88,dashArray:'8,4'}}).addTo(map);
  const bounds=L.latLngBounds(ROUTE);
  map.fitBounds(bounds,{{padding:[40,40]}});
}}

/* ── Auto show isochrone ── */
if(SHOW_ISO) toggleIso();
</script>
</body>
</html>"""

    components.html(html_code, height=height + 4, scrolling=False)


# ─────────────────────────────────────────────────────────────────────────────
# GOOGLE-STYLE AUTOCOMPLETE SEARCH BAR
# ─────────────────────────────────────────────────────────────────────────────

def render_autocomplete_search() -> Optional[str]:
    """
    Renders a Google Maps-style search bar with:
    - Real-time Nominatim autocomplete suggestions
    - Voice input button (Web Speech API)
    - Returns selected location string or None
    """
    t = get_theme()

    # Voice search + autocomplete component
    components.html(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700&display=swap');
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:transparent;font-family:'Outfit',sans-serif}}
.search-wrap{{position:relative;width:100%}}
.search-row{{display:flex;gap:8px;align-items:center}}
#searchInput{{
  flex:1;padding:12px 16px;font-size:15px;font-family:'Outfit',sans-serif;
  background:{t['surface']};color:{t['text']};border:2px solid {t['border']};
  border-radius:12px;outline:none;transition:border .2s;
}}
#searchInput:focus{{border-color:{t['accent']};box-shadow:0 0 0 3px {t['accent']}22}}
#searchInput::placeholder{{color:{t['muted']}}}
.voice-btn{{width:44px;height:44px;border-radius:50%;border:2px solid {t['border']};
  background:{t['surface']};color:{t['text']};cursor:pointer;font-size:18px;
  display:flex;align-items:center;justify-content:center;transition:all .2s;flex-shrink:0}}
.voice-btn:hover,.voice-btn.listening{{border-color:{t['accent']};background:{t['accent']};color:#fff}}
.go-btn{{padding:12px 20px;background:{t['header_grad']};color:#fff;border:none;
  border-radius:12px;font-family:'Outfit',sans-serif;font-weight:700;font-size:14px;
  cursor:pointer;white-space:nowrap;transition:all .2s}}
.go-btn:hover{{filter:brightness(1.1);transform:translateY(-1px)}}
.dropdown{{position:absolute;top:52px;left:0;right:54px;background:{t['surface']};
  border:1.5px solid {t['border']};border-radius:12px;z-index:9999;
  box-shadow:0 12px 40px rgba(0,0,0,.4);display:none;overflow:hidden}}
.dditem{{padding:10px 16px;cursor:pointer;font-size:14px;color:{t['text']};
  border-bottom:1px solid {t['border']};display:flex;align-items:center;gap:10px;
  transition:background .12s}}
.dditem:last-child{{border-bottom:none}}
.dditem:hover{{background:{t['card']};color:{t['accent']}}}
.ddicon{{font-size:16px;flex-shrink:0}}
.geo-msg{{font-size:12px;color:{t['muted']};margin-top:5px;min-height:18px}}
</style>
<div class="search-wrap">
  <div class="search-row">
    <input id="searchInput" type="text"
      placeholder="{L('search_placeholder')}"
      oninput="onInput()" onkeydown="onKey(event)" autocomplete="off"/>
    <button class="voice-btn" id="voiceBtn" title="Voice Search" onclick="startVoice()">🎙️</button>
    <button class="go-btn" onclick="doSearch()">🔍</button>
  </div>
  <div class="dropdown" id="dropdown"></div>
  <div class="geo-msg" id="geoMsg"></div>
</div>

<script>
let suggestions = [];
let selIdx = -1;
let debounceT = null;

function onInput(){{
  clearTimeout(debounceT);
  const q = document.getElementById('searchInput').value.trim();
  if(q.length < 3){{ hideDD(); return; }}
  debounceT = setTimeout(()=>fetchSugg(q), 280);
}}

async function fetchSugg(q){{
  try{{
    const r = await fetch(`https://nominatim.openstreetmap.org/search?q=${{encodeURIComponent(q)}}&format=json&limit=8&addressdetails=1`,
      {{headers:{{'User-Agent':'MediFindPro/5.0'}}}});
    const data = await r.json();
    suggestions = data.map(d=>{{
      const a=d.address||{{}};
      const label=[d.display_name.split(',')[0],a.city||a.town||a.village||'',a.state||'',a.country||'']
        .filter(Boolean).join(', ').slice(0,75);
      return {{label, lat:parseFloat(d.lat), lon:parseFloat(d.lon), type:d.type||'place'}};
    }});
    renderDD();
  }}catch(e){{}}
}}

function renderDD(){{
  const dd = document.getElementById('dropdown');
  if(!suggestions.length){{hideDD();return;}}
  const icons={{'hospital':'🏥','clinic':'🏨','pharmacy':'💊','city':'🏙️','town':'🏘️','village':'🌳','road':'🛣️','residential':'🏠'}};
  dd.innerHTML = suggestions.map((s,i)=>
    `<div class="dditem" onclick="selectSugg(${{i}})" onmouseover="selIdx=${{i}}">
      <span class="ddicon">${{icons[s.type]||'📍'}}</span>
      <span>${{s.label}}</span>
    </div>`
  ).join('');
  dd.style.display='block';
  selIdx=-1;
}}

function hideDD(){{ document.getElementById('dropdown').style.display='none'; suggestions=[]; }}

function selectSugg(i){{
  const s=suggestions[i];
  document.getElementById('searchInput').value=s.label;
  hideDD();
  // Post to Streamlit via URL trick
  const msg=encodeURIComponent(JSON.stringify({{action:'select',label:s.label,lat:s.lat,lon:s.lon}}));
  window.parent.document.querySelectorAll('input[aria-label="__autocomplete_result__"]').forEach(el=>{{
    el.value=msg; el.dispatchEvent(new Event('input',{{bubbles:true}}));
  }});
  // Fallback: copy to clipboard
  try{{navigator.clipboard.writeText(s.lat.toFixed(6)+','+s.lon.toFixed(6));}}catch(e){{}}
  document.getElementById('geoMsg').textContent='✅ '+s.label+' — coordinates copied!';
}}

function onKey(e){{
  const dd=document.getElementById('dropdown');
  const items=dd.querySelectorAll('.dditem');
  if(e.key==='ArrowDown'){{selIdx=Math.min(selIdx+1,items.length-1);highlight(items);e.preventDefault();}}
  else if(e.key==='ArrowUp'){{selIdx=Math.max(selIdx-1,0);highlight(items);e.preventDefault();}}
  else if(e.key==='Enter'){{
    if(selIdx>=0&&selIdx<suggestions.length)selectSugg(selIdx);
    else doSearch();
    e.preventDefault();
  }}
  else if(e.key==='Escape') hideDD();
}}

function highlight(items){{
  items.forEach((el,i)=>el.style.background=i===selIdx?'{t["card"]}':'');
}}

function doSearch(){{
  const q=document.getElementById('searchInput').value.trim();
  if(!q)return;
  document.getElementById('geoMsg').textContent='🔄 Searching...';
  // Store in a hidden input that Streamlit can read
  try{{
    window.parent.document.querySelectorAll('[data-testid="stTextInput"] input').forEach(el=>{{
      if(el.placeholder && el.placeholder.includes('lat,lon')){{
        el.value=q; el.dispatchEvent(new Event('input',{{bubbles:true}}));
      }}
    }});
  }}catch(e){{}}
  document.getElementById('geoMsg').textContent='✅ Location set — click Search Now button above';
}}

document.addEventListener('click',function(e){{
  if(!e.target.closest('.search-wrap'))hideDD();
}});

/* ── Voice Search ── */
function startVoice(){{
  const btn=document.getElementById('voiceBtn');
  const msg=document.getElementById('geoMsg');
  if(!('webkitSpeechRecognition' in window||'SpeechRecognition' in window)){{
    msg.textContent='❌ Voice not supported in this browser (use Chrome/Edge)';return;
  }}
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  const r=new SR();
  r.lang='en-IN'; r.interimResults=false; r.maxAlternatives=1;
  btn.classList.add('listening');
  msg.textContent='🎙️ Listening...';
  r.onresult=function(e){{
    const txt=e.results[0][0].transcript;
    document.getElementById('searchInput').value=txt;
    msg.textContent='✅ Heard: "'+txt+'" — fetching suggestions...';
    btn.classList.remove('listening');
    fetchSugg(txt);
  }};
  r.onerror=function(){{btn.classList.remove('listening');msg.textContent='❌ Could not hear clearly. Try again.';}}
  r.onend=function(){{btn.classList.remove('listening');}}
  r.start();
}}
</script>
""", height=90, scrolling=False)

    # Normal text input for actual Streamlit control
    location = st.text_input(
        "📍 Location (type above or paste here)",
        placeholder="e.g. Jalandhar Punjab, or paste lat,lon",
        key="main_loc_v5",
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
        <div style="font-size:.82rem;opacity:.65;margin-bottom:.4rem">📍 {addr[:80]}</div>
        <div style="font-size:4rem;line-height:1.1">{icon}</div>
        <div style="font-size:2.8rem;font-weight:900;color:{t['text']}">{temp}°C</div>
        <div style="font-size:1rem;opacity:.75;margin-bottom:1rem">{desc}</div>
        <div style="display:flex;justify-content:center;gap:1.5rem;flex-wrap:wrap;font-size:.9rem;opacity:.9">
            <div>🌡 Feels <b>{feels}°C</b></div>
            <div>💧 Humidity <b>{humidity}%</b></div>
            <div>💨 Wind <b>{wind} km/h</b></div>
            <div>🌧 Rain <b>{rain_pct}%</b></div>
        </div>
    </div>""", unsafe_allow_html=True)

    daily = wx.get("daily", {})
    if daily.get("temperature_2m_max"):
        st.markdown("**📅 5-Day Forecast**")
        n       = min(5, len(daily["temperature_2m_max"]))
        fc_cols = st.columns(n)
        for i in range(n):
            dc   = daily.get("weathercode", [0]*n)[i]
            di, dd = WEATHER_CODES.get(dc, ("🌡","—"))
            ds   = (datetime.now() + timedelta(days=i)).strftime("%a %d")
            uv   = daily.get("uv_index_max",    [None]*n)[i]
            pr   = daily.get("precipitation_sum",[None]*n)[i]
            with fc_cols[i]:
                uv_html = f"<div style='font-size:.7rem;color:#f59e0b'>☀️ UV {uv:.0f}</div>" if uv else ""
                pr_html = f"<div style='font-size:.7rem;color:#60a5fa'>💧 {pr:.1f}mm</div>"  if pr else ""
                st.markdown(f"""
                <div class="fc-card">
                    <div style="font-size:.76rem;opacity:.6">{ds}</div>
                    <div style="font-size:1.9rem">{di}</div>
                    <div style="font-size:.84rem;font-weight:700">
                        {daily['temperature_2m_max'][i]:.0f}°/{daily['temperature_2m_min'][i]:.0f}°
                    </div>
                    <div style="font-size:.7rem;opacity:.6">{dd}</div>
                    {uv_html}{pr_html}
                </div>""", unsafe_allow_html=True)

    if aqi and aqi.get("hourly"):
        ha   = aqi["hourly"]
        pm25 = (ha.get("pm2_5",[None]) or [None])[0]
        pm10 = (ha.get("pm10",[None])  or [None])[0]
        us_v = (ha.get("us_aqi",[None])or [None])[0]
        if us_v is not None:
            if us_v <= 50:    cls, lab = "aqi-good", "Good 😊"
            elif us_v <= 100: cls, lab = "aqi-mod",  "Moderate 😐"
            elif us_v <= 150: cls, lab = "aqi-bad",  "Unhealthy (Sensitive) 😷"
            else:             cls, lab = "aqi-bad",  "Unhealthy ⚠️"
            a1,a2,a3,a4 = st.columns(4)
            a1.metric("🌬 US AQI",       us_v)
            a2.metric("🔬 PM2.5 μg/m³",  f"{pm25:.1f}" if pm25 else "—")
            a3.metric("🔬 PM10 μg/m³",   f"{pm10:.1f}" if pm10 else "—")
            with a4:
                st.markdown(f'<div class="{cls}" style="padding-top:1.1rem">{lab}</div>',
                            unsafe_allow_html=True)
            if us_v > 100:
                st.warning("⚠️ High AQI — wear N95 mask when visiting hospitals.")
    st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# FACILITY CARD  v5 — with star rating + open status + WhatsApp SOS
# ─────────────────────────────────────────────────────────────────────────────

def render_facility_card(h, user_coords, idx):
    t     = get_theme()
    icon  = AMENITY_ICONS.get(h.get("amenity",""), "🏥")
    color = AMENITY_COLORS.get(h.get("amenity",""), t["accent"])
    emg   = '<span class="tag-adv tag-danger">🚨 Emergency</span>' \
            if h.get("emergency") not in ["—","no",None,""] else ""
    wc    = '<span class="tag-adv tag-ok">♿ Accessible</span>' \
            if h.get("wheelchair") == "yes" else ""
    sp    = f'<div style="color:{t["muted"]};font-size:.82rem">🩺 {h["speciality"]}</div>' \
            if h.get("speciality","—") != "—" else ""
    web   = (f'<div style="margin-top:.3rem">🌐 <a href="{h["website"]}" target="_blank" '
             f'style="color:{color}">{h["website"][:50]}</a></div>') \
            if h.get("website","") not in ["","—"] else ""

    # Open status badge
    status = h.get("open_status","unknown")
    if status == "open":
        status_html = '<span class="tag-adv tag-ok">🟢 Open Now</span>'
    elif status == "closed":
        status_html = '<span class="tag-adv tag-danger">🔴 Closed</span>'
    else:
        status_html = '<span class="tag-adv tag-warn">🟡 Hours Unknown</span>'

    # Star rating
    ratings = st.session_state.get("ratings", {})
    cur_rating = ratings.get(h["name"], 0)
    stars_display = "⭐" * int(cur_rating) if cur_rating else "☆☆☆☆☆"

    # WhatsApp SOS link
    gmap_link = f"https://www.google.com/maps/dir/{user_coords[0]},{user_coords[1]}/{h['lat']},{h['lon']}"
    wa_msg    = f"🚨 Emergency! Nearest hospital: {h['name']}, Phone: {h.get('phone','—')}, Maps: {gmap_link}"
    wa_url    = f"https://wa.me/?text={requests.utils.quote(wa_msg)}"

    c1, c2, c3 = st.columns([5, 1, 1])
    with c1:
        st.markdown(f"""
        <div class="adv-card" style="border-left:4px solid {color}">
            <h4 style="color:{color} !important">{icon} {h['name']}</h4>
            <div style="margin-bottom:.6rem">
                <span class="tag-adv">{h.get('amenity','hospital').title()}</span>
                <span class="tag-adv tag-ok">📏 {h.get('Distance_km','?')} km</span>
                {status_html}{emg}{wc}
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:.25rem;font-size:.87rem">
                <div>📞 {h.get('phone','—')}</div>
                <div>⏰ {h.get('opening_hours','—')[:35]}</div>
                <div>📍 {h.get('addr_full','—')[:55]}</div>
                <div>🛏 Beds: {h.get('beds','—')} &nbsp;|&nbsp; 🏢 {h.get('operator','—')[:18]}</div>
            </div>
            {sp}{web}
            <div style="margin-top:.5rem;font-size:.85rem">
                ⭐ Rating: {stars_display}
                &nbsp;|&nbsp; <a href="{wa_url}" target="_blank" style="color:#25d366;font-weight:700">📱 WhatsApp SOS</a>
            </div>
        </div>""", unsafe_allow_html=True)
    with c2:
        if st.button("🚗 Route", key=f"qr_{idx}", help="Get directions"):
            st.session_state["quick_route_to"]          = h
            st.session_state["quick_route_from_coords"] = user_coords
            st.toast(f"Route to {h['name']} set! Go to 🚗 Directions tab.", icon="🗺️")
    with c3:
        rating_val = st.selectbox("⭐", [0,1,2,3,4,5],
                                   index=int(cur_rating),
                                   key=f"rate_{idx}",
                                   format_func=lambda x: "☆" if x==0 else "⭐"*x,
                                   label_visibility="collapsed")
        if rating_val != cur_rating:
            ratings[h["name"]] = rating_val
            st.session_state["ratings"] = ratings
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# AMBULANCE ETA PANEL
# ─────────────────────────────────────────────────────────────────────────────

def render_ambulance_eta(nearest_hospitals, user_coords):
    if not nearest_hospitals:
        return
    t = get_theme()
    st.markdown(f'<div class="section-banner">🚑 Ambulance ETA Estimator</div>', unsafe_allow_html=True)
    for h in nearest_hospitals[:3]:
        dist_km = h.get("Distance_km", 0)
        # Estimate: ambulance ~40 km/h in city
        eta_min = round((dist_km / 40) * 60, 1)
        pct     = min(int((dist_km / 5) * 100), 95)
        st.markdown(f"""
        <div class="adv-card" style="padding:.8rem 1.2rem">
            <div style="font-weight:700;color:{t['accent']}">🏥 {h['name']}</div>
            <div style="font-size:.88rem;opacity:.7">{dist_km} km away</div>
            <div style="font-size:1.1rem;font-weight:800;color:#ef4444">
                🚑 ETA ~{eta_min} min
            </div>
            <div class="eta-bar"><div class="eta-fill" style="width:{100-pct}%"></div></div>
        </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PANELS
# ─────────────────────────────────────────────────────────────────────────────

def panel_main_search():
    t = get_theme()
    st.markdown(f'<div class="section-banner">🏥 {L("title")}</div>', unsafe_allow_html=True)
    st.markdown(f"*{L('subtitle')}*")

    # ── Autocomplete search bar ──
    st.markdown("**🔍 Smart Search (type to see suggestions, 🎙️ for voice):**")
    location = render_autocomplete_search()

    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
    with c1:
        radius_km = st.selectbox(L("radius"), [2,5,10,15,20,30,50],
                                  format_func=lambda x: f"{x} km", index=2, key="main_rad_v5")
    with c2:
        blood_filter = st.selectbox(L("blood_filter"), BLOOD_GROUPS, key="blood_filt_v5")
    with c3:
        show_iso = st.checkbox("⏱ Drive Rings", False, key="show_iso_v5")
    with c4:
        st.markdown("<br>", unsafe_allow_html=True)
        go_btn = st.button(L("search_btn"), key="main_go_v5", type="primary", use_container_width=True)

    # ── Layer toggles ──
    st.markdown("**🗂 Map layers:**")
    lc = st.columns(7)
    show_hosp  = lc[0].checkbox("🏥 Hospitals",  True,  key="l_hosp_v5")
    show_clin  = lc[1].checkbox("🏨 Clinics",    True,  key="l_clin_v5")
    show_pharm = lc[2].checkbox("💊 Pharmacy",   True,  key="l_pharm_v5")
    show_lab   = lc[3].checkbox("🔬 Labs",       False, key="l_lab_v5")
    show_doc   = lc[4].checkbox("👨‍⚕️ Doctors",   False, key="l_doc_v5")
    show_dent  = lc[5].checkbox("🦷 Dentists",   False, key="l_dent_v5")
    show_blood = lc[6].checkbox("🩸 Blood Bank", False, key="l_blood_v5")

    if go_btn and location:
        coords = None
        parts  = location.replace(" ","").split(",")
        if len(parts) == 2:
            try: coords = (float(parts[0]), float(parts[1]))
            except ValueError: pass
        if not coords:
            with st.spinner("📍 Locating…"):
                coords = osm_geocode(location)
        if not coords:
            st.error("❌ Location not found. Try a city name or paste lat,lon.")
            return

        st.session_state["main_coords_v5"]  = coords
        st.session_state["main_loc_str_v5"] = location

        with st.spinner("🌤 Fetching weather + AQI…"):
            wx  = fetch_weather(coords[0], coords[1])
            aqi = fetch_aqi(coords[0], coords[1])
        if wx:
            render_weather(wx, aqi, coords)

        with st.spinner(f"🏥 Scanning {radius_km} km radius (4-query OSM)…"):
            results = fetch_osm_facilities(coords[0], coords[1], radius_m=radius_km*1000)

        for r in results:
            r["Distance_km"] = round(haversine_km(coords[0], coords[1], r["lat"], r["lon"]), 2)
        results.sort(key=lambda x: x["Distance_km"])
        st.session_state["main_results_v5"] = results
        st.session_state["osm_results"]     = results
        st.session_state["osm_coords"]      = coords

    coords  = st.session_state.get("main_coords_v5")
    results = st.session_state.get("main_results_v5", [])

    if not results or not coords:
        st.info("👆 Type a location, pick from suggestions, and click **Search Now**.")
        return

    # ── Build active filter set ──
    active = set()
    if show_hosp:  active |= {"hospital","nursing_home","medical_centre"}
    if show_clin:  active |= {"clinic","healthcare","centre"}
    if show_pharm: active |= {"pharmacy","chemist"}
    if show_lab:   active |= {"laboratory"}
    if show_doc:   active |= {"doctors","doctor"}
    if show_dent:  active |= {"dentist"}
    if show_blood: active |= {"blood_bank"}
    filtered = [r for r in results if r["amenity"] in active] if active else results

    # ── Blood group filter ──
    if blood_filter != "Any":
        filtered = [r for r in filtered if r.get("blood_bank") == "yes" or
                    "blood" in r.get("name","").lower()]

    # ── Open-now filter ──
    open_only = st.checkbox("🟢 Show Open Now Only", False, key="open_only_v5")
    if open_only:
        filtered = [r for r in filtered if r.get("open_status") == "open"]

    # ── Sort ──
    sort_by = st.radio("Sort by:", ["📏 Distance","⭐ Rating","🏥 Hospitals First"],
                       horizontal=True, key="sort_v5")
    if "Rating" in sort_by:
        ratings = st.session_state.get("ratings", {})
        filtered.sort(key=lambda x: -ratings.get(x["name"], 0))
    elif "Hospitals" in sort_by:
        filtered.sort(key=lambda x: (0 if x.get("amenity")=="hospital" else 1, x.get("Distance_km",99)))

    # ── Metrics ──
    m1,m2,m3,m4,m5,m6 = st.columns(6)
    m1.metric(L("total_found"),   len(results))
    m2.metric("✅ Visible",       len(filtered))
    m3.metric(L("nearest"),       f"{results[0]['Distance_km']} km" if results else "—")
    m4.metric(L("pharmacies"),    sum(1 for r in results if "pharmacy" in r.get("amenity","")))
    m5.metric(L("clinics"),       sum(1 for r in results if "clinic"   in r.get("amenity","")))
    m6.metric(L("open_now"),      sum(1 for r in results if r.get("open_status")=="open"))

    st.markdown("---")

    # ── Ambulance ETA ──
    hosps_only = [r for r in filtered if r.get("amenity")=="hospital"]
    if hosps_only:
        render_ambulance_eta(hosps_only[:3], coords)

    # ── MAP ──
    map_style = get_theme().get("map_style","dark")
    render_leaflet_map(filtered, coords, height=580, map_style=map_style,
                       show_isochrone=show_iso)

    # ── Cards ──
    st.markdown(
        f'<div class="section-banner">📋 {L("results")} — {min(25,len(filtered))} of {len(filtered)}</div>',
        unsafe_allow_html=True)

    if not filtered:
        st.warning("No results for selected filters.")
        return

    for i, h in enumerate(filtered[:25], 1):
        render_facility_card(h, coords, i)

    pdf = generate_pdf(filtered, st.session_state.get("main_loc_str_v5",""))
    if pdf:
        st.download_button(L("download_pdf"), data=pdf,
            file_name=f"medifind_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
            mime="application/pdf")


def panel_directions():
    t = get_theme()
    st.markdown('<div class="section-banner">🚗 Directions & Route Planner</div>', unsafe_allow_html=True)
    st.markdown("*Free turn-by-turn directions — global coverage.*")

    qr = st.session_state.get("quick_route_to")

    c1, c2 = st.columns(2)
    with c1:
        from_place = st.text_input(
            L("from_loc"),
            value=st.session_state.get("main_loc_str_v5",""),
            key="dir_from_v5",
            placeholder="e.g. Jalandhar Punjab",
        )
    with c2:
        default_to = (qr["name"] if qr else "")
        to_place = st.text_input(L("to_loc"), value=default_to,
                                  key="dir_to_v5", placeholder="e.g. Civil Hospital Ludhiana")

    mode_sel = st.radio("🚦 Travel mode",
                         [L("driving"), L("walking"), L("cycling")],
                         horizontal=True, key="dir_mode_v5")
    mode = ("foot" if L("walking") in mode_sel
            else "cycling" if L("cycling") in mode_sel else "driving")

    if st.button(L("get_directions"), key="dir_go_v5", type="primary"):
        from_c = osm_geocode(from_place)
        to_c   = (qr["lat"], qr["lon"]) if qr else osm_geocode(to_place)

        if not from_c:
            st.error("Starting location not found.")
            return
        if not to_c:
            st.error("Destination not found.")
            return

        with st.spinner("Calculating route…"):
            route = fetch_route(from_c[0], from_c[1], to_c[0], to_c[1], mode=mode)

        straight = haversine_km(from_c[0], from_c[1], to_c[0], to_c[1])
        r1,r2,r3,r4 = st.columns(4)
        if route:
            icon_m = "🚗" if mode=="driving" else ("🚶" if mode=="foot" else "🚴")
            r1.metric(f"{icon_m} Time",      f"{route['duration_min']} min")
            r2.metric("📍 Road Dist",         f"{route['distance_km']} km")
            r3.metric("📐 Straight",          f"{straight:.2f} km")
            speed = round(route['distance_km'] / (route['duration_min']/60), 1) if route['duration_min']>0 else 0
            r4.metric("⚡ Avg Speed",          f"{speed} km/h")
        else:
            r3.metric("📐 Straight Line",     f"{straight:.2f} km")

        if not route:
            st.error("Route not available. Try Google Maps link below.")
        else:
            route_pts = [[c[0],c[1]] for c in route["coords"]]
            mid_lat   = (from_c[0]+to_c[0])/2
            mid_lon   = (from_c[1]+to_c[1])/2
            dummy_fac = [
                {"name":"🏠 Start","lat":from_c[0],"lon":from_c[1],"amenity":"clinic",
                 "Distance_km":0,"phone":"—","opening_hours":"—","beds":"—",
                 "addr_full":"Start","emergency":"—","wheelchair":"—","open_status":"open"},
                {"name":"🏥 "+to_place[:40],"lat":to_c[0],"lon":to_c[1],"amenity":"hospital",
                 "Distance_km":round(straight,2),"phone":"—","opening_hours":"—","beds":"—",
                 "addr_full":to_place,"emergency":"—","wheelchair":"—","open_status":"unknown"},
            ]
            render_leaflet_map(dummy_fac, (mid_lat, mid_lon), height=460, route_coords=route_pts)

            if route["steps"]:
                st.markdown("**📋 Turn-by-Turn:**")
                for i, s in enumerate(route["steps"][:30], 1):
                    ds = f"{s['dist']:.0f} m" if s["dist"]<1000 else f"{s['dist']/1000:.1f} km"
                    st.markdown(f"""
                    <div class="dir-step">
                        <b>{i}.</b> {s['instr']}
                        {"onto <b>" + s['road'] + "</b>" if s['road'] else ""}
                        <span style="float:right;opacity:.55">{ds}</span>
                    </div>""", unsafe_allow_html=True)

            if route["duration_min"] > 30:
                st.info("⏰ Journey > 30 min — consider calling ahead.")
            elif route["duration_min"] < 5:
                st.success("✅ Very close — you can reach quickly in an emergency.")

        gmap = f"https://www.google.com/maps/dir/{from_c[0]},{from_c[1]}/{to_c[0]},{to_c[1]}"
        st.markdown(f"[🗺 Open full route in Google Maps ↗]({gmap})")


def panel_emergency_sos():
    t = get_theme()
    st.markdown('<div class="section-banner">🚨 Emergency SOS</div>', unsafe_allow_html=True)

    # Profile info if available
    prof = st.session_state.get("patient_profile", {})
    if prof.get("name"):
        st.info(f"👤 Profile: **{prof['name']}** | 🩸 {prof.get('blood_group','—')} | "
                f"💊 {prof.get('medications','—')[:50]}")

    st.markdown("""
    <div class="sos-panel">
        <h3 style="color:#ef4444;margin:0;font-size:1.4rem">🚨 EMERGENCY — Call 112 Immediately</h3>
        <p style="margin:.4rem 0 0;opacity:.85">Life-threatening? Do NOT wait — call emergency services NOW.</p>
    </div>""", unsafe_allow_html=True)

    st.markdown("### 📞 National Helplines")
    cols = st.columns(4)
    for i, (name, num) in enumerate(EMERGENCY_CONTACTS.items()):
        with cols[i%4]:
            tel_link = f"tel:{num.replace('-','')}"
            st.markdown(f"""
            <div class="adv-card" style="text-align:center;padding:1rem">
                <a href="{tel_link}" style="text-decoration:none">
                    <div style="font-size:1.6rem;font-weight:900;color:#ef4444">{num}</div>
                    <div style="font-size:.8rem;opacity:.7">{name}</div>
                    <div style="font-size:.7rem;color:#58a6ff;margin-top:.2rem">Tap to Call</div>
                </a>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🏥 Find Nearest Emergency Hospital")
    sos_loc = st.text_input("Your current location", key="sos_loc_v5",
                             value=st.session_state.get("main_loc_str_v5",""),
                             placeholder="e.g. Civil Lines, Jalandhar")

    if st.button(L("find_emergency"), key="sos_go_v5", type="primary"):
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
            render_leaflet_map(hosps[:10], coords, height=400)
            render_ambulance_eta(hosps[:3], coords)
            st.error(f"**{min(5,len(hosps))} nearest hospitals:**")
            for h in hosps[:5]:
                route = fetch_route(coords[0], coords[1], h["lat"], h["lon"])
                rt    = (f"🚗 **{route['duration_min']} min** ({route['distance_km']} km by road)"
                         if route else f"📏 {h['Distance_km']} km straight")
                gmap  = f"https://www.google.com/maps/dir/{coords[0]},{coords[1]}/{h['lat']},{h['lon']}"
                wa_msg = f"🚨 Emergency! Nearest hospital: {h['name']}, Maps: {gmap}"
                wa_url = f"https://wa.me/?text={requests.utils.quote(wa_msg)}"
                st.markdown(f"""
                <div class="adv-card" style="border-left:4px solid #ef4444">
                    <h4>🏥 {h['name']}</h4>
                    <div>{rt}</div>
                    <div>📞 {h.get('phone','—')} &nbsp;|&nbsp; 📍 {h.get('addr_full','—')[:50]}</div>
                    <div style="margin-top:.5rem">
                        <a href="{gmap}" target="_blank" style="color:#ef4444;font-weight:700">🗺 Google Maps →</a>
                        &nbsp;&nbsp;
                        <a href="{wa_url}" target="_blank" style="color:#25d366;font-weight:700">📱 WhatsApp SOS</a>
                    </div>
                </div>""", unsafe_allow_html=True)
        else:
            st.warning("No hospitals found. **Call 108 (Ambulance) immediately.**")


def panel_ai_chat():
    st.markdown(f'<div class="section-banner">{L("ai_title")}</div>', unsafe_allow_html=True)
    st.markdown("*Describe symptoms → triage guidance, specialist recommendation, urgency rating.*")
    st.caption("⚠️ Not a substitute for professional medical advice.")

    # Load patient profile context
    prof = st.session_state.get("patient_profile", {})
    prof_ctx = ""
    if prof.get("name"):
        prof_ctx = (f"Patient: {prof.get('name')}, Blood Group: {prof.get('blood_group','unknown')}, "
                    f"Allergies: {prof.get('allergies','none')}, Meds: {prof.get('medications','none')}. ")

    if "ai_chat_v5" not in st.session_state:
        st.session_state["ai_chat_v5"] = []

    SYSTEM = f"""You are a compassionate, expert medical triage assistant for MediFindPro.
{prof_ctx}
For any symptoms described:
1. Warmly acknowledge the concern.
2. List 2-3 possible conditions briefly (not a diagnosis).
3. Recommend the right specialist to see.
4. Rate urgency: 🟢 Non-urgent (within a week) | 🟡 Soon (within 48h) | 🔴 Emergency (go NOW).
5. Give 2-3 immediate home-care tips.
6. If blood group or allergies are provided, note any relevant cautions.
7. Always end: "Please consult a qualified doctor for proper diagnosis."
Be concise, clear, warm, never diagnose definitively."""

    for msg in st.session_state["ai_chat_v5"]:
        cls = "chat-user" if msg["role"]=="user" else "chat-bot"
        em  = "🧑" if msg["role"]=="user" else "🤖"
        st.markdown(f'<div class="{cls}">{em} {msg["content"]}</div>', unsafe_allow_html=True)

    # Voice input option
    st.markdown("*🎙️ Tip: Use the voice button in the Smart Finder to speak your symptoms too.*")
    user_input = st.chat_input(L("describe_symptoms"), key="ai_v5_input")
    if user_input:
        st.session_state["ai_chat_v5"].append({"role":"user","content":user_input})
        with st.spinner("Analysing symptoms…"):
            reply = call_gemini(st.session_state["ai_chat_v5"], system=SYSTEM)
        st.session_state["ai_chat_v5"].append({"role":"assistant","content":reply})
        st.rerun()

    if st.button(L("clear_chat"), key="clear_v5"):
        st.session_state["ai_chat_v5"] = []
        st.rerun()


def panel_patient_profile():
    t = get_theme()
    st.markdown(f'<div class="section-banner">{L("patient_profile")}</div>', unsafe_allow_html=True)
    st.markdown("*Your profile auto-fills emergency info and personalises AI responses.*")

    prof = st.session_state.get("patient_profile", {})

    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        with c1:
            name  = st.text_input(L("your_name"),  value=prof.get("name",""),  key="prof_name")
            age   = st.number_input("Age", 1, 120,  value=int(prof.get("age",25)), key="prof_age")
            bg    = st.selectbox(L("blood_group"),  BLOOD_GROUPS,
                                  index=BLOOD_GROUPS.index(prof.get("blood_group","Any")),
                                  key="prof_bg")
        with c2:
            allg  = st.text_area(L("allergies"),    value=prof.get("allergies",""), height=80, key="prof_allg")
            meds  = st.text_area(L("medications"),  value=prof.get("medications",""), height=80, key="prof_meds")
        emg_contact = st.text_input("Emergency Contact (name & phone)",
                                     value=prof.get("emg_contact",""), key="prof_emg")
        submitted = st.form_submit_button(L("save_profile"), type="primary")
        if submitted:
            st.session_state["patient_profile"] = {
                "name": name, "age": age, "blood_group": bg,
                "allergies": allg, "medications": meds, "emg_contact": emg_contact,
            }
            st.success(f"✅ Profile saved for {name}!")

    # Display current profile card
    prof = st.session_state.get("patient_profile", {})
    if prof.get("name"):
        t = get_theme()
        st.markdown(f"""
        <div class="profile-card">
            <h4>👤 {prof['name']} — Age {prof.get('age','?')}</h4>
            <div>🩸 Blood Group: <b>{prof.get('blood_group','—')}</b></div>
            <div>💊 Medications: {prof.get('medications','None')}</div>
            <div>⚠️ Allergies: {prof.get('allergies','None')}</div>
            <div>📞 Emergency Contact: {prof.get('emg_contact','—')}</div>
        </div>""", unsafe_allow_html=True)

        # WhatsApp medical card share
        wa_msg = (f"🏥 MEDICAL CARD\\n"
                  f"Name: {prof['name']}, Age: {prof.get('age','?')}\\n"
                  f"Blood: {prof.get('blood_group','—')}\\n"
                  f"Allergies: {prof.get('allergies','None')}\\n"
                  f"Meds: {prof.get('medications','None')}\\n"
                  f"Emergency Contact: {prof.get('emg_contact','—')}")
        wa_url = f"https://wa.me/?text={requests.utils.quote(wa_msg)}"
        st.markdown(f'<a href="{wa_url}" target="_blank" style="color:#25d366;font-weight:700;font-size:1rem">📱 Share Medical Card via WhatsApp</a>', unsafe_allow_html=True)


def panel_compare():
    st.markdown('<div class="section-banner">⚖️ Compare Hospitals</div>', unsafe_allow_html=True)
    results = st.session_state.get("osm_results", [])
    if not results:
        st.info("Run a search in **🏥 Smart Finder** first.")
        return
    names = [r["name"] for r in results[:30]]
    sel   = st.multiselect("Select hospitals to compare (2–4)", names, max_selections=4, key="cmp_v5")
    if len(sel) < 2:
        st.info("Select at least 2 hospitals.")
        return
    chosen  = [r for r in results if r["name"] in sel]
    ratings = st.session_state.get("ratings", {})
    fields  = [
        ("Type","amenity"),("Distance (km)","Distance_km"),("Status","open_status"),
        ("Phone","phone"),("Beds","beds"),("Opening Hours","opening_hours"),
        ("Emergency","emergency"),("Wheelchair","wheelchair"),
        ("Speciality","speciality"),("Operator","operator"),
        ("Blood Bank","blood_bank"),("Address","addr_full"),
    ]
    rows = ""
    for label, key in fields:
        row = f"<tr><td><b>{label}</b></td>"
        for h in chosen:
            val = h.get(key,"—")
            if isinstance(val,float): val = f"{val:.2f}"
            if val in [None,"","—","no"]: val = "—"
            if key=="open_status":
                val = "🟢 Open" if val=="open" else ("🔴 Closed" if val=="closed" else "🟡 Unknown")
            row += f"<td>{val}</td>"
        rows += row+"</tr>"
    # Add ratings row
    row = "<tr><td><b>⭐ Rating</b></td>"
    for h in chosen:
        r_val = ratings.get(h["name"],0)
        row  += f"<td>{'⭐'*int(r_val) if r_val else '—'}</td>"
    rows += row+"</tr>"
    headers = "<th>Field</th>"+"".join(f"<th>{h['name'][:20]}</th>" for h in chosen)
    st.markdown(f'<table class="compare-table"><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>',
                unsafe_allow_html=True)


def panel_favourites():
    st.markdown('<div class="section-banner">❤️ Saved Favourites</div>', unsafe_allow_html=True)
    if "favourites" not in st.session_state:
        st.session_state["favourites"] = []

    results = st.session_state.get("osm_results", [])
    if results:
        names  = [r["name"] for r in results[:30]]
        to_add = st.multiselect("➕ Add from last search", names, key="fav_add_v5")
        if st.button(L("save"), key="fav_save_v5"):
            added = 0
            for name in to_add:
                match = next((r for r in results if r["name"]==name), None)
                if match and name not in [f["name"] for f in st.session_state["favourites"]]:
                    st.session_state["favourites"].append(match)
                    added += 1
            st.success(f"Added {added} hospital(s).")

    favs = st.session_state["favourites"]
    if not favs:
        st.info("No favourites yet.")
        return
    coords = st.session_state.get("osm_coords")
    if coords:
        render_leaflet_map(favs, coords, height=340)
    for i, h in enumerate(favs):
        c1, c2 = st.columns([5, 1])
        icon   = AMENITY_ICONS.get(h.get("amenity",""), "🏥")
        with c1:
            status = h.get("open_status","unknown")
            stag   = "🟢 Open" if status=="open" else ("🔴 Closed" if status=="closed" else "🟡 Unknown")
            st.markdown(f"""
            <div class="adv-card" style="padding:.8rem">
                <h4>{icon} {h['name']}</h4>
                <div>📞 {h.get('phone','—')} &nbsp;|&nbsp; {stag} &nbsp;|&nbsp; 📏 {h.get('Distance_km','—')} km</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            if st.button("🗑", key=f"delfav_v5_{i}"):
                st.session_state["favourites"].pop(i)
                st.rerun()
    st.download_button(L("export_csv"),
        data=pd.DataFrame(favs).to_csv(index=False),
        file_name="my_hospitals.csv", mime="text/csv")


def panel_health_tips():
    st.markdown('<div class="section-banner">💡 Health Tips by Condition</div>', unsafe_allow_html=True)
    cond = st.selectbox("Select your condition", ["Default"]+sorted(HEALTH_TIPS.keys()), key="tips_v5")
    for tip in HEALTH_TIPS.get(cond, HEALTH_TIPS["Default"]):
        st.markdown(f'<div class="adv-card" style="padding:.75rem 1rem;margin:.35rem 0">{tip}</div>',
                    unsafe_allow_html=True)
    st.caption("Always follow your doctor's specific advice — these are general wellness guidelines.")


def panel_bed_estimator():
    st.markdown('<div class="section-banner">🛏️ Bed Availability Estimator</div>', unsafe_allow_html=True)
    st.markdown("*Heuristic estimate — always call to confirm.*")
    total = st.number_input("Total beds in hospital", 1, 5000, 200, 10, key="bed_total_v5")
    hour  = st.slider("Current hour (24h)", 0, 23, datetime.now().hour, key="bed_hour_v5")
    day   = st.radio("Day type", ["Weekday","Weekend","Holiday"], horizontal=True, key="bed_day_v5")
    seas  = st.radio("Season", ["Normal","Flu Season","Monsoon","COVID-like"], horizontal=True, key="bed_seas_v5")
    dept  = st.selectbox("Department", ["General","ICU","Emergency","Paediatrics","Maternity","Orthopaedic"], key="bed_dept_v5")
    if st.button("📊 Estimate Availability", key="bed_go_v5"):
        base = 0.72
        if day  == "Weekend":     base += 0.04
        if day  == "Holiday":     base -= 0.05
        if seas == "Flu Season":  base += 0.10
        if seas == "Monsoon":     base += 0.08
        if seas == "COVID-like":  base += 0.18
        if dept == "ICU":         base += 0.12
        if dept == "Emergency":   base += 0.08
        if 8  <= hour <= 11:      base += 0.05
        if 18 <= hour <= 21:      base += 0.03
        if 2  <= hour <= 6:       base -= 0.08
        base     = min(base, 0.99)
        occupied = int(total * base)
        avail    = total - occupied
        pct      = round((avail / total) * 100, 1)
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("🛏 Total", total)
        c2.metric("✅ Available", avail)
        c3.metric("🔴 Occupied", occupied)
        c4.metric("📊 Occupancy %", f"{round(base*100,1)}%")
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=pct,
            title={"text":f"Est. Availability % — {dept}","font":{"color":"#cccccc"}},
            gauge={
                "axis":{"range":[0,100]},
                "bar":{"color":"#3b82f6"},
                "steps":[{"range":[0,10],"color":"#fee2e2"},
                         {"range":[10,30],"color":"#fef3c7"},
                         {"range":[30,100],"color":"#d1fae5"}],
                "threshold":{"line":{"color":"red","width":4},"thickness":.75,"value":10},
            },
            number={"suffix":"%","font":{"color":"#cccccc"}},
        ))
        fig.update_layout(height=280, margin=dict(l=30,r=30,t=40,b=10),
                          paper_bgcolor="rgba(0,0,0,0)", font_color="#cccccc")
        st.plotly_chart(fig, use_container_width=True)
        if pct < 10:   st.error("🔴 Very low availability — call urgently or try another hospital.")
        elif pct < 30: st.warning("🟡 Limited beds — call and pre-book immediately.")
        else:          st.success("🟢 Reasonable availability expected.")


def panel_specialty_map(df_static):
    st.markdown('<div class="section-banner">📊 Specialty Demand Map</div>', unsafe_allow_html=True)
    if df_static is None or df_static.empty:
        st.info("Hospital CSV database not loaded. Pass df_static to render_advanced_features().")
        return
    if "Specialties" not in df_static.columns:
        st.warning("No 'Specialties' column found in database.")
        return
    spec = (df_static["Specialties"].fillna("").str.split(",")
            .explode().str.strip().replace("", np.nan).dropna())
    top = spec.value_counts().head(15).index.tolist()
    if not top:
        st.warning("No specialty data found.")
        return
    sel = st.selectbox("Select Specialty", top, key="spec_v5")
    sub = df_static[df_static["Specialties"].fillna("").str.contains(sel, case=False, na=False)]
    sc  = sub["State"].value_counts().reset_index()
    sc.columns = ["State","Count"]
    fig = px.bar(sc.head(20), x="Count", y="State", orientation="h",
                 title=f"Hospitals with {sel} by State",
                 color="Count", color_continuous_scale="Blues")
    fig.update_layout(height=460, yaxis={"categoryorder":"total ascending"},
                      paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                      font_color="#cccccc")
    st.plotly_chart(fig, use_container_width=True)
    if "Number_Doctor" in df_static.columns:
        dc = sub.groupby("State")["Number_Doctor"].sum().reset_index()
        dc.columns = ["State","Doctors"]
        fig2 = px.treemap(dc, path=["State"], values="Doctors",
                          title=f"Doctors for {sel}", color="Doctors",
                          color_continuous_scale="Viridis")
        fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def render_advanced_features(default_location: str = "", df_static=None):
    """
    Drop-in replacement for advanced_hospital_features.py v4.

    Usage in app.py:
        from advanced_hospital_features import render_advanced_features
        render_advanced_features(df_static=df)
    """
    # Session state defaults
    for k, v in [
        ("theme_name",      "🌙 Dark"),
        ("lang",            "en"),
        ("favourites",      []),
        ("ratings",         {}),
        ("ai_chat_v5",      []),
        ("main_results_v5", []),
        ("patient_profile", {}),
    ]:
        if k not in st.session_state:
            st.session_state[k] = v

    inject_theme()
    t = get_theme()

    # ── Hero ──
    st.markdown("---")
    st.markdown(f"""
    <div class="adv-hero">
        <h1>{L('title')}</h1>
        <p>{L('subtitle')}</p>
    </div>""", unsafe_allow_html=True)

    # ── Theme + Language row ──
    tc = st.columns(len(THEMES) + 4)
    for i, (tname, _) in enumerate(THEMES.items()):
        with tc[i]:
            is_active = st.session_state.get("theme_name") == tname
            if st.button(tname, key=f"theme_v5_{tname}", use_container_width=True,
                         type="primary" if is_active else "secondary"):
                st.session_state["theme_name"] = tname
                st.rerun()
    with tc[len(THEMES)]:
        if st.button("🇬🇧 EN", key="lang_en", use_container_width=True,
                     type="primary" if st.session_state.get("lang")=="en" else "secondary"):
            st.session_state["lang"]="en"; st.rerun()
    with tc[len(THEMES)+1]:
        if st.button("🇮🇳 HI", key="lang_hi", use_container_width=True,
                     type="primary" if st.session_state.get("lang")=="hi" else "secondary"):
            st.session_state["lang"]="hi"; st.rerun()
    with tc[len(THEMES)+2]:
        if st.button("🌾 PA", key="lang_pa", use_container_width=True,
                     type="primary" if st.session_state.get("lang")=="pa" else "secondary"):
            st.session_state["lang"]="pa"; st.rerun()

    st.markdown("---")

    tabs = st.tabs([
        "🏥 Smart Finder",
        "🚗 Directions",
        "🚨 Emergency SOS",
        "🤖 AI Assistant",
        "👤 Patient Profile",
        "⚖️ Compare",
        "❤️ Favourites",
        "💡 Health Tips",
        "🛏 Bed Estimator",
        "📊 Specialty Map",
    ])

    with tabs[0]: panel_main_search()
    with tabs[1]: panel_directions()
    with tabs[2]: panel_emergency_sos()
    with tabs[3]: panel_ai_chat()
    with tabs[4]: panel_patient_profile()
    with tabs[5]: panel_compare()
    with tabs[6]: panel_favourites()
    with tabs[7]: panel_health_tips()
    with tabs[8]: panel_bed_estimator()
    with tabs[9]: panel_specialty_map(df_static)

    st.markdown("---")
    st.markdown(
        '<div style="text-align:center;opacity:.3;font-size:.75rem;font-family:Outfit,sans-serif">'
        'MediFindPro v5.0 Ultra · OpenStreetMap · Open-Meteo · OSRM · Leaflet.js · Gemini'
        ' | Educational use only'
        '</div>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# STANDALONE RUN
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    st.set_page_config(
        page_title="MediFindPro v5 — Global Hospital Finder",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    render_advanced_features()