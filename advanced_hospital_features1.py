"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   MEDIFIND PRO — Advanced Hospital Recommendation System v4.0               ║
║   Drop-in replacement for advanced_hospital_features.py                     ║
╚══════════════════════════════════════════════════════════════════════════════╝

FIXES vs v3:
  ✅ GLOBAL geocoding (removed countrycodes:"in" restriction — was the root bug)
  ✅ Leaflet.js map via st.components — Dark / Light / Satellite / Topo / Hybrid
  ✅ Minimap (always visible, collapsible)
  ✅ Marker clustering (handles 500+ results cleanly)
  ✅ Current location detection (works inside Streamlit iframe)
  ✅ Directions open Google Maps with real coordinates
  ✅ 4-query OSM strategy (more results than before)
  ✅ All original panels preserved and upgraded

USAGE (in your app.py):
    from advanced_hospital_features import render_advanced_features
    render_advanced_features(df_static=df)          # df optional

APIs (ALL FREE):
  - Nominatim      — global geocoding
  - Overpass API   — OSM hospitals, pharmacies, labs
  - Open-Meteo     — weather + AQI
  - OSRM           — turn-by-turn routing
  - Gemini (opt.)  — AI triage chat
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
    "hospital":     "#ef4444", "clinic":        "#3b82f6",
    "doctors":      "#8b5cf6", "pharmacy":      "#10b981",
    "laboratory":   "#f59e0b", "dentist":       "#ec4899",
    "healthcare":   "#06b6d4", "nursing_home":  "#f97316",
    "medical_centre":"#84cc16","blood_bank":    "#ef4444",
    "chemist":      "#10b981", "doctor":        "#8b5cf6",
}
AMENITY_ICONS = {
    "hospital":"🏥","clinic":"🏨","doctors":"👨‍⚕️","pharmacy":"💊",
    "laboratory":"🔬","dentist":"🦷","healthcare":"🩺",
    "nursing_home":"🏠","medical_centre":"🏪",
    "blood_bank":"🩸","chemist":"💊","doctor":"👨‍⚕️",
}


# ─────────────────────────────────────────────────────────────────────────────
# API HELPERS
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(ttl=600)
def osm_geocode(place: str) -> Optional[Tuple[float, float]]:
    """Global geocoding — NO country restriction."""
    # Try as-is first, then with common suffixes
    attempts = [place, place + " city", place + " centre"]
    for q in attempts:
        try:
            r = requests.get(
                f"{NOMINATIM_URL}/search",
                params={"q": q, "format": "json", "limit": 1, "addressdetails": 1},
                headers={"User-Agent": "MediFindPro/4.0 (educational)"},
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
            headers={"User-Agent": "MediFindPro/4.0"},
            timeout=8,
        )
        a = r.json().get("address", {})
        parts = [a.get("road",""), a.get("suburb",""), a.get("city",""), a.get("state","")]
        return ", ".join(p for p in parts if p) or f"{lat:.4f}, {lon:.4f}"
    except Exception:
        return f"{lat:.4f}, {lon:.4f}"


@st.cache_data(ttl=300)
def fetch_osm_facilities(lat: float, lon: float, radius_m: int = 15000) -> List[Dict]:
    """4-query OSM strategy for maximum global coverage."""
    queries = [
        # Q1 — Standard amenity tags
        f"""[out:json][timeout:60];
(
  node["amenity"~"hospital|clinic|doctors|pharmacy|laboratory|dentist|healthcare|nursing_home|medical_centre|blood_bank"](around:{radius_m},{lat},{lon});
  way["amenity"~"hospital|clinic|doctors|pharmacy|laboratory|dentist|healthcare|nursing_home|medical_centre"](around:{radius_m},{lat},{lon});
  relation["amenity"~"hospital|clinic|pharmacy"](around:{radius_m},{lat},{lon});
);
out center tags;""",

        # Q2 — healthcare=* key
        f"""[out:json][timeout:60];
(
  node["healthcare"](around:{radius_m},{lat},{lon});
  way["healthcare"](around:{radius_m},{lat},{lon});
);
out center tags;""",

        # Q3 — shop=chemist + building=hospital + office=doctor
        f"""[out:json][timeout:60];
(
  node["shop"="chemist"](around:{min(radius_m, 15000)},{lat},{lon});
  way["shop"="chemist"](around:{min(radius_m, 15000)},{lat},{lon});
  node["building"="hospital"](around:{radius_m},{lat},{lon});
  way["building"="hospital"](around:{radius_m},{lat},{lon});
  node["office"="doctor"](around:{radius_m},{lat},{lon});
);
out center tags;""",

        # Q4 — Name-based fuzzy catch for unlabelled facilities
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
                r = requests.post(
                    server, data={"data": query}, timeout=50,
                    headers={"User-Agent": "MediFindPro/4.0"},
                )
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

            # Determine amenity type
            amenity = tags.get("amenity") or tags.get("healthcare")
            if not amenity and tags.get("shop") == "chemist":
                amenity = "pharmacy"
            if not amenity and tags.get("building") == "hospital":
                amenity = "hospital"
            if not amenity and tags.get("office") == "doctor":
                amenity = "doctors"
            if not amenity and tags.get("emergency") == "yes":
                amenity = "hospital"
            if not amenity:
                nm = name.lower()
                if "hospital" in nm or "infirmary" in nm: amenity = "hospital"
                elif "clinic"  in nm: amenity = "clinic"
                elif "pharma"  in nm or "chemist" in nm: amenity = "pharmacy"
                else: amenity = "clinic"

            results.append({
                "name":          name,
                "lat":           float(clat),
                "lon":           float(clon),
                "amenity":       amenity,
                "phone":         (tags.get("phone") or tags.get("contact:phone") or
                                  tags.get("phone:mobile") or "—"),
                "website":       tags.get("website") or tags.get("contact:website") or "",
                "beds":          tags.get("beds", "—"),
                "opening_hours": tags.get("opening_hours", "—"),
                "emergency":     tags.get("emergency", "—"),
                "operator":      tags.get("operator", "—"),
                "wheelchair":    tags.get("wheelchair", "—"),
                "speciality":    tags.get("healthcare:speciality", "—"),
                "addr_full":     ", ".join(filter(None, [
                    tags.get("addr:housenumber",""), tags.get("addr:street",""),
                    tags.get("addr:city",""),        tags.get("addr:state",""),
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
        pdf.cell(0, 12, "MediFindPro — Hospital Report", ln=True, align="C")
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
            for d in [
                f"Type: {h.get('amenity','—')}",
                f"Phone: {h.get('phone','—')}",
                f"Beds: {h.get('beds','—')}",
                f"Hours: {h.get('opening_hours','—')}",
                f"Distance: {h.get('Distance_km','—')} km",
            ]:
                pdf.cell(8); pdf.cell(0, 4, d, ln=True)
            pdf.ln(2)
        return bytes(pdf.output())
    except Exception:
        return b""


# ─────────────────────────────────────────────────────────────────────────────
# LEAFLET MAP  (rendered via st.components.v1.html)
# ─────────────────────────────────────────────────────────────────────────────

def render_leaflet_map(
    facilities: List[Dict],
    user_coords: Tuple[float, float],
    height: int = 560,
    map_style: str = "dark",
    route_coords: Optional[List] = None,
) -> None:
    """
    Renders a full Leaflet.js map with:
      - 5 tile layers: Dark/Light/Satellite/Topo/Hybrid
      - Marker clustering
      - Minimap
      - Custom pin icons per facility type
      - Route polyline overlay (optional)
    """
    t = get_theme()

    # Serialize data for JS
    facilities_json = json.dumps([
        {
            "name":    f["name"],
            "lat":     f["lat"],
            "lon":     f["lon"],
            "amenity": f.get("amenity","clinic"),
            "phone":   f.get("phone","—"),
            "hours":   f.get("opening_hours","—"),
            "beds":    f.get("beds","—"),
            "dist":    f.get("Distance_km","?"),
            "addr":    f.get("addr_full","—"),
            "emg":     f.get("emergency","—"),
            "wc":      f.get("wheelchair","—"),
        }
        for f in facilities
    ])
    route_json = json.dumps(route_coords or [])
    ulat, ulon = user_coords
    init_layer = "dark" if map_style == "dark" else "light"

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
body{{background:#0d1117;font-family:system-ui,sans-serif}}
#map{{width:100%;height:{height}px}}
.layer-ctrl{{position:absolute;top:10px;right:10px;z-index:900;
  background:rgba(13,17,23,.92);border:1px solid #30363d;
  border-radius:10px;overflow:hidden;backdrop-filter:blur(6px)}}
.lbtn{{display:flex;align-items:center;gap:7px;padding:7px 13px;cursor:pointer;
  font-size:12px;font-weight:500;color:#e6edf3;border-bottom:1px solid #30363d;
  transition:background .15s}}
.lbtn:last-child{{border-bottom:none}}
.lbtn:hover{{background:rgba(88,166,255,.15)}}
.lbtn.active{{color:#58a6ff;background:rgba(88,166,255,.12)}}
.ldot{{width:10px;height:10px;border-radius:50%;flex-shrink:0}}
.leaflet-popup-content-wrapper{{background:#1c2128 !important;color:#e6edf3 !important;
  border:1px solid #30363d !important;border-radius:12px !important;
  box-shadow:0 8px 32px rgba(0,0,0,.6) !important}}
.leaflet-popup-tip{{background:#1c2128 !important}}
.leaflet-popup-content{{margin:12px 14px !important;min-width:190px}}
.pname{{font-weight:700;font-size:14px;margin-bottom:5px;color:#e6edf3}}
.prow{{font-size:12px;color:#8b949e;margin:3px 0}}
.prow b{{color:#e6edf3}}
.pbtn{{display:inline-block;margin-top:8px;margin-right:5px;padding:5px 11px;
  border-radius:7px;border:none;cursor:pointer;font-size:12px;font-weight:600}}
.pbtn-dir{{background:#58a6ff;color:#fff}}
.pbtn-sos{{background:#f85149;color:#fff}}
</style>
</head>
<body>
<div id="map"></div>
<div class="layer-ctrl" id="layerCtrl">
  <div class="lbtn active" data-l="dark" onclick="swL('dark',this)">
    <div class="ldot" style="background:#1c2128;border:1px solid #444"></div>Dark
  </div>
  <div class="lbtn" data-l="light" onclick="swL('light',this)">
    <div class="ldot" style="background:#f0f6ff;border:1px solid #aaa"></div>Light
  </div>
  <div class="lbtn" data-l="sat" onclick="swL('sat',this)">
    <div class="ldot" style="background:#2d4a3e"></div>Satellite
  </div>
  <div class="lbtn" data-l="topo" onclick="swL('topo',this)">
    <div class="ldot" style="background:#b8d8a0"></div>Topo
  </div>
  <div class="lbtn" data-l="hybrid" onclick="swL('hybrid',this)">
    <div class="ldot" style="background:linear-gradient(135deg,#2d4a3e 50%,#b8d8a0 50%)"></div>Hybrid
  </div>
</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<script src="https://unpkg.com/leaflet-minimap@3.6.1/dist/Control.MiniMap.min.js"></script>
<script>
const FACILITIES = {facilities_json};
const ROUTE      = {route_json};
const ULAT       = {ulat};
const ULON       = {ulon};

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

const tileLayers = {{
  dark:   L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',
            {{attribution:'© OSM © CARTO',maxZoom:19}}),
  light:  L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png',
            {{attribution:'© OSM © CARTO',maxZoom:19}}),
  sat:    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}',
            {{attribution:'© Esri',maxZoom:19}}),
  topo:   L.tileLayer('https://{{s}}.tile.opentopomap.org/{{z}}/{{x}}/{{y}}.png',
            {{attribution:'© OpenTopoMap',maxZoom:17}}),
  hybrid: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}',
            {{attribution:'© Esri',maxZoom:19}}),
}};

let curL = '{init_layer}';
let activeT = null;

const map = L.map('map',{{zoomControl:false,attributionControl:true}})
  .setView([ULAT, ULON], 14);

activeT = tileLayers[curL].addTo(map);

// Marker cluster group
const mcluster = L.markerClusterGroup({{
  chunkedLoading: true,
  spiderfyOnMaxZoom: true,
  showCoverageOnHover: false,
  maxClusterRadius: 55,
  iconCreateFunction(c) {{
    const n = c.getChildCount();
    const sz = n < 10 ? 30 : n < 50 ? 36 : 44;
    return L.divIcon({{
      html: `<div style="width:${{sz}}px;height:${{sz}}px;background:#58a6ff;color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:${{Math.round(sz*.4)}}px;border:3px solid rgba(255,255,255,.35);box-shadow:0 2px 14px rgba(0,0,0,.5)">${{n}}</div>`,
      className:'', iconSize:[sz,sz]
    }});
  }}
}});
map.addLayer(mcluster);

// Minimap
const miniTile = L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{attribution:''}});
const miniMap  = new L.Control.MiniMap(miniTile,{{
  toggleDisplay:true, position:'bottomleft',
  width:130, height:90, zoomLevelOffset:-5, minimized:false
}}).addTo(map);

// Layer switcher
function swL(name, el) {{
  if(curL===name) return;
  map.removeLayer(activeT);
  activeT = tileLayers[name].addTo(map);
  activeT.bringToBack();
  curL = name;
  document.querySelectorAll('.lbtn').forEach(b=>b.classList.remove('active'));
  el.classList.add('active');
  miniMap.changeLayer(L.tileLayer(tileLayers[name]._url,{{attribution:''}}));
}}

// Custom pin icon
function mkIcon(type) {{
  const c = COLORS[type] || '#3b82f6';
  const e = EMOJIS[type] || '🏥';
  const sz = 30;
  return L.divIcon({{
    html: `<div style="width:${{sz}}px;height:${{sz}}px;background:${{c}};border-radius:50% 50% 50% 4px;transform:rotate(-45deg);border:2.5px solid rgba(255,255,255,.55);box-shadow:0 3px 14px rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center"><span style="transform:rotate(45deg);font-size:13px;line-height:1">${{e}}</span></div>`,
    className:'', iconSize:[sz,sz], iconAnchor:[sz/2,sz]
  }});
}}

// Add facility markers
FACILITIES.forEach(f => {{
  const color  = COLORS[f.amenity]  || '#3b82f6';
  const emoji  = EMOJIS[f.amenity]  || '🏥';
  const dist   = typeof f.dist === 'number' ? f.dist.toFixed(1)+' km' : f.dist+' km';
  const marker = L.marker([f.lat, f.lon], {{icon: mkIcon(f.amenity)}});
  const gmap   = `https://www.google.com/maps/search/?api=1&query=${{f.lat}},${{f.lon}}`;
  marker.bindPopup(`
    <div class="pname">${{emoji}} ${{f.name}}</div>
    <div class="prow"><span style="color:${{color}};font-weight:600">${{f.amenity}}</span> · ${{dist}}</div>
    ${{f.phone && f.phone!=='—' ? '<div class="prow">📞 <b>'+f.phone+'</b></div>' : ''}}
    ${{f.hours && f.hours!=='—' ? '<div class="prow">⏰ '+f.hours.slice(0,35)+'</div>' : ''}}
    ${{f.beds  && f.beds !=='—' ? '<div class="prow">🛏 '+f.beds+' beds</div>'        : ''}}
    ${{f.addr  && f.addr !=='—' ? '<div class="prow">📍 '+f.addr.slice(0,55)+'</div>' : ''}}
    ${{f.emg   && f.emg  !=='—' && f.emg!=='no' ? '<div class="prow" style="color:#f85149">🚨 Emergency</div>' : ''}}
    <div>
      <a href="${{gmap}}" target="_blank" class="pbtn pbtn-dir">🚗 Directions</a>
    </div>
  `, {{maxWidth:270}});
  mcluster.addLayer(marker);
}});

// User location pulse
L.circleMarker([ULAT, ULON], {{
  radius:16, color:'#3fb950', fillColor:'#3fb950', fillOpacity:.18, weight:3
}}).addTo(map).bindPopup('<b>📍 Your search location</b>');
L.circleMarker([ULAT, ULON], {{
  radius:7, color:'#3fb950', fillColor:'#3fb950', fillOpacity:1, weight:2
}}).addTo(map);

// Route overlay
if(ROUTE && ROUTE.length > 0) {{
  L.polyline(ROUTE, {{color:'#58a6ff', weight:5, opacity:.85, dashArray:'8,4'}}).addTo(map);
}}

// Zoom controls (custom)
L.control.zoom({{position:'topright'}}).addTo(map);
</script>
</body>
</html>
"""
    components.html(html_code, height=height + 4, scrolling=False)


# ─────────────────────────────────────────────────────────────────────────────
# GEOLOCATION BUTTON (works inside Streamlit)
# ─────────────────────────────────────────────────────────────────────────────

def render_geolocation_button():
    t = get_theme()
    components.html(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@600&display=swap');
  #geo-wrap{{font-family:'Outfit',sans-serif;display:flex;align-items:center;gap:12px;margin:6px 0 10px}}
  #geo-btn{{background:{t['header_grad']};color:#fff;border:none;border-radius:10px;
    padding:8px 18px;font-size:14px;font-weight:600;cursor:pointer;
    box-shadow:0 4px 16px rgba(0,0,0,.25);transition:all .2s;font-family:'Outfit',sans-serif}}
  #geo-btn:hover{{filter:brightness(1.1);transform:translateY(-1px)}}
  #geo-msg{{font-size:13px;color:{t['muted']}}}
</style>
<div id="geo-wrap">
  <button id="geo-btn" onclick="detect()">📍 Detect My Current Location</button>
  <span id="geo-msg"></span>
</div>
<script>
function detect(){{
  var msg=document.getElementById('geo-msg');
  msg.textContent='🔄 Detecting…';
  if(!navigator.geolocation){{msg.textContent='❌ Not supported';return;}}
  navigator.geolocation.getCurrentPosition(function(p){{
    var lat=p.coords.latitude.toFixed(6),lon=p.coords.longitude.toFixed(6);
    msg.textContent='✅ '+lat+', '+lon+' — copy & paste into location box above';
    try{{navigator.clipboard.writeText(lat+', '+lon);}}catch(e){{}}
  }},function(e){{msg.textContent='❌ '+e.message;}},{{enableHighAccuracy:true,timeout:12000}});
}}
</script>""", height=54)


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

    # 5-day forecast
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

    # AQI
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
                st.warning("⚠️ High AQI — wear N95 when visiting hospitals if you have respiratory conditions.")
    st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# FACILITY CARD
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

    c1, c2 = st.columns([6, 1])
    with c1:
        st.markdown(f"""
        <div class="adv-card" style="border-left:4px solid {color}">
            <h4 style="color:{color} !important">{icon} {h['name']}</h4>
            <div style="margin-bottom:.6rem">
                <span class="tag-adv">{h.get('amenity','hospital').title()}</span>
                <span class="tag-adv tag-ok">📏 {h.get('Distance_km','?')} km</span>
                {emg}{wc}
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:.25rem;font-size:.87rem">
                <div>📞 {h.get('phone','—')}</div>
                <div>⏰ {h.get('opening_hours','—')}</div>
                <div>📍 {h.get('addr_full','—')[:55]}</div>
                <div>🛏 Beds: {h.get('beds','—')} &nbsp;|&nbsp; 🏢 {h.get('operator','—')[:20]}</div>
            </div>
            {sp}{web}
        </div>""", unsafe_allow_html=True)
    with c2:
        if st.button("🚗 Route", key=f"qr_{idx}", help="Get directions"):
            st.session_state["quick_route_to"]          = h
            st.session_state["quick_route_from_coords"] = user_coords
            st.toast(f"Route to {h['name']} set! Go to 🚗 Directions tab.", icon="🗺️")


# ─────────────────────────────────────────────────────────────────────────────
# PANELS
# ─────────────────────────────────────────────────────────────────────────────

def panel_main_search():
    t = get_theme()
    st.markdown('<div class="section-banner">🏥 Smart Hospital & Facility Finder</div>',
                unsafe_allow_html=True)
    st.markdown("*Enter any city worldwide → live weather → hospitals & pharmacies on interactive map*")

    c1, c2, c3 = st.columns([3, 1, 1])
    with c1:
        location = st.text_input(
            "📍 Your location",
            placeholder="Any city worldwide — e.g. Montreal Canada, London, Dubai, or paste lat,lon",
            key="main_loc_v4",
            help="Global search — type any city, address, or paste coordinates",
        )
    with c2:
        radius_km = st.selectbox("Radius", [2, 5, 10, 15, 20, 30, 50],
                                  format_func=lambda x: f"{x} km", index=2, key="main_rad_v4")
    with c3:
        st.markdown("<br>", unsafe_allow_html=True)
        go_btn = st.button("🔍 Search Now", key="main_go_v4", type="primary", use_container_width=True)

    render_geolocation_button()

    # Layer toggles
    st.markdown("**🗂 Toggle map layers:**")
    lc = st.columns(6)
    show_hosp  = lc[0].checkbox("🏥 Hospitals",  True,  key="l_hosp_v4")
    show_clin  = lc[1].checkbox("🏨 Clinics",    True,  key="l_clin_v4")
    show_pharm = lc[2].checkbox("💊 Pharmacies", True,  key="l_pharm_v4")
    show_lab   = lc[3].checkbox("🔬 Labs",       False, key="l_lab_v4")
    show_doc   = lc[4].checkbox("👨‍⚕️ Doctors",   False, key="l_doc_v4")
    show_dent  = lc[5].checkbox("🦷 Dentists",   False, key="l_dent_v4")

    if go_btn and location:
        coords = None
        # Try parsing as lat,lon
        parts = location.replace(" ", "").split(",")
        if len(parts) == 2:
            try:
                coords = (float(parts[0]), float(parts[1]))
            except ValueError:
                pass
        if not coords:
            with st.spinner("📍 Locating…"):
                coords = osm_geocode(location)

        if not coords:
            st.error("❌ Location not found. Try a more specific name (e.g. 'Montreal, Quebec, Canada') or paste lat,lon.")
            return

        st.session_state["main_coords_v4"]  = coords
        st.session_state["main_loc_str_v4"] = location

        with st.spinner("🌤 Fetching weather…"):
            wx  = fetch_weather(coords[0], coords[1])
            aqi = fetch_aqi(coords[0], coords[1])
        if wx:
            render_weather(wx, aqi, coords)

        with st.spinner(f"🏥 Scanning {radius_km} km radius (4-query OSM)…"):
            results = fetch_osm_facilities(coords[0], coords[1], radius_m=radius_km*1000)

        for r in results:
            r["Distance_km"] = round(haversine_km(coords[0], coords[1], r["lat"], r["lon"]), 2)
        results.sort(key=lambda x: x["Distance_km"])
        st.session_state["main_results_v4"] = results
        st.session_state["osm_results"]     = results
        st.session_state["osm_coords"]      = coords

    coords  = st.session_state.get("main_coords_v4")
    results = st.session_state.get("main_results_v4", [])

    if not results or not coords:
        st.info("👆 Enter any location worldwide and click **Search Now** to begin.")
        return

    # Build active filter set
    active = set()
    if show_hosp:  active |= {"hospital","nursing_home","medical_centre","blood_bank"}
    if show_clin:  active |= {"clinic","healthcare","centre"}
    if show_pharm: active |= {"pharmacy","chemist"}
    if show_lab:   active |= {"laboratory"}
    if show_doc:   active |= {"doctors","doctor"}
    if show_dent:  active |= {"dentist"}
    filtered = [r for r in results if r["amenity"] in active] if active else results

    # Metrics row
    m1,m2,m3,m4,m5 = st.columns(5)
    m1.metric("🏥 Total Found",  len(results))
    m2.metric("✅ Visible",      len(filtered))
    m3.metric("📏 Nearest",      f"{results[0]['Distance_km']} km" if results else "—")
    m4.metric("💊 Pharmacies",   sum(1 for r in results if "pharmacy" in r.get("amenity","")))
    m5.metric("🏨 Clinics",      sum(1 for r in results if "clinic"   in r.get("amenity","")))

    st.markdown("---")

    # Map style follows theme
    map_style = get_theme().get("map_style","dark")
    render_leaflet_map(filtered, coords, height=560, map_style=map_style)

    # Cards
    st.markdown(
        f'<div class="section-banner">📋 Results — {min(20,len(filtered))} of {len(filtered)} shown</div>',
        unsafe_allow_html=True)

    if not filtered:
        st.warning("No results for selected layers. Enable more types above.")
        return

    for i, h in enumerate(filtered[:20], 1):
        render_facility_card(h, coords, i)

    pdf = generate_pdf(filtered, st.session_state.get("main_loc_str_v4",""), "All")
    if pdf:
        st.download_button(
            "📥 Download PDF Report", data=pdf,
            file_name=f"hospitals_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
            mime="application/pdf",
        )


def panel_directions():
    t = get_theme()
    st.markdown('<div class="section-banner">🚗 Directions & Route Planner</div>', unsafe_allow_html=True)
    st.markdown("*Free turn-by-turn directions — works globally.*")

    qr = st.session_state.get("quick_route_to")

    c1, c2 = st.columns(2)
    with c1:
        from_place = st.text_input(
            "🏠 From (your location)",
            value=st.session_state.get("main_loc_str_v4",""),
            key="dir_from_v4",
            placeholder="e.g. Times Square, New York",
        )
    with c2:
        default_to = (qr["name"] if qr else "")
        to_place = st.text_input(
            "🏥 To (hospital / address)",
            value=default_to, key="dir_to_v4",
            placeholder="e.g. Fortis Hospital, Ludhiana",
        )

    mode_sel = st.radio("🚦 Travel mode", ["🚗 Driving","🚶 Walking"], horizontal=True, key="dir_mode_v4")
    mode     = "foot" if "Walking" in mode_sel else "driving"

    if st.button("📍 Get Directions", key="dir_go_v4", type="primary"):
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
        r1,r2,r3 = st.columns(3)
        if route:
            r1.metric(f"{'🚗' if mode=='driving' else '🚶'} Time", f"{route['duration_min']} min")
            r2.metric("📍 Road Distance", f"{route['distance_km']} km")
        r3.metric("📐 Straight Line", f"{straight:.2f} km")

        if not route:
            st.error("Could not calculate route. Try different addresses.")
            return

        # Draw route on Leaflet map
        route_pts = [[c[0],c[1]] for c in route["coords"]]
        mid_lat   = (from_c[0]+to_c[0])/2
        mid_lon   = (from_c[1]+to_c[1])/2
        dummy_fac = [
            {"name":"Start","lat":from_c[0],"lon":from_c[1],"amenity":"clinic",
             "Distance_km":0,"phone":"—","opening_hours":"—","beds":"—",
             "addr_full":"Start","emergency":"—","wheelchair":"—"},
            {"name":to_place,"lat":to_c[0],"lon":to_c[1],"amenity":"hospital",
             "Distance_km":round(straight,2),"phone":"—","opening_hours":"—","beds":"—",
             "addr_full":to_place,"emergency":"—","wheelchair":"—"},
        ]
        render_leaflet_map(dummy_fac, (mid_lat, mid_lon),
                           height=460, route_coords=route_pts)

        # Turn-by-turn
        if route["steps"]:
            st.markdown("**📋 Turn-by-Turn Directions:**")
            for i, s in enumerate(route["steps"][:30], 1):
                ds = f"{s['dist']:.0f} m" if s["dist"]<1000 else f"{s['dist']/1000:.1f} km"
                st.markdown(f"""
                <div class="dir-step">
                    <b>{i}.</b> {s['instr']}
                    {"onto <b>" + s['road'] + "</b>" if s['road'] else ""}
                    <span style="float:right;opacity:.55">{ds}</span>
                </div>""", unsafe_allow_html=True)

        if route["duration_min"] > 30:
            st.info("⏰ Journey > 30 min — consider calling ahead to confirm availability.")
        if route["duration_min"] < 5:
            st.success("✅ Very close — you can reach quickly in an emergency.")

        gmap = f"https://www.google.com/maps/dir/{from_c[0]},{from_c[1]}/{to_c[0]},{to_c[1]}"
        st.markdown(f"[🗺 Open full route in Google Maps]({gmap})")


def panel_emergency_sos():
    t = get_theme()
    st.markdown('<div class="section-banner">🚨 Emergency SOS</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="sos-panel">
        <h3 style="color:#ef4444;margin:0;font-size:1.4rem">🚨 EMERGENCY — Call 112 Immediately</h3>
        <p style="margin:.4rem 0 0;opacity:.85">For life-threatening situations do not wait — call emergency services.</p>
    </div>""", unsafe_allow_html=True)

    st.markdown("### 📞 National Helplines")
    cols = st.columns(4)
    for i, (name, num) in enumerate(EMERGENCY_CONTACTS.items()):
        with cols[i%4]:
            st.markdown(f"""
            <div class="adv-card" style="text-align:center;padding:1rem">
                <div style="font-size:1.6rem;font-weight:900;color:#ef4444">{num}</div>
                <div style="font-size:.8rem;opacity:.7">{name}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🏥 Find Nearest Emergency Hospital")
    sos_loc = st.text_input(
        "Your current location", key="sos_loc_v4",
        value=st.session_state.get("main_loc_str_v4",""),
        placeholder="e.g. Civil Lines, Amritsar",
    )
    if st.button("🚑 Find Emergency Hospitals NOW", key="sos_go_v4", type="primary"):
        coords = osm_geocode(sos_loc)
        if not coords:
            st.error("Location not found. Please call 108 directly.")
            return
        with st.spinner("Finding nearest emergency hospitals…"):
            results = fetch_osm_facilities(coords[0], coords[1], radius_m=25000)

        hosps = [r for r in results if r.get("amenity") in ("hospital","nursing_home","medical_centre")]
        for r in hosps:
            r["Distance_km"] = round(haversine_km(coords[0], coords[1], r["lat"], r["lon"]), 2)
        hosps.sort(key=lambda x: x["Distance_km"])

        if hosps:
            render_leaflet_map(hosps[:10], coords, height=380)
            st.error(f"Showing {min(5,len(hosps))} nearest hospitals:")
            for h in hosps[:5]:
                route = fetch_route(coords[0], coords[1], h["lat"], h["lon"])
                rt    = (f"🚗 **{route['duration_min']} min** ({route['distance_km']} km by road)"
                         if route else f"📏 {h['Distance_km']} km straight line")
                gmap  = f"https://www.google.com/maps/dir/{coords[0]},{coords[1]}/{h['lat']},{h['lon']}"
                st.markdown(f"""
                <div class="adv-card" style="border-left:4px solid #ef4444">
                    <h4>🏥 {h['name']}</h4>
                    <div>{rt}</div>
                    <div>📞 {h.get('phone','—')} &nbsp;|&nbsp; 📍 {h.get('addr_full','—')}</div>
                    <div><a href="{gmap}" target="_blank" style="color:#ef4444">🗺 Open in Google Maps →</a></div>
                </div>""", unsafe_allow_html=True)
        else:
            st.warning("No hospitals found nearby. Call **108** (Ambulance) immediately.")


def panel_ai_chat():
    st.markdown('<div class="section-banner">🤖 AI Health Assistant</div>', unsafe_allow_html=True)
    st.markdown("*Describe symptoms → triage guidance, specialist rec, urgency rating.*")
    st.caption("⚠️ Not a substitute for professional medical advice.")

    if "ai_chat_v4" not in st.session_state:
        st.session_state["ai_chat_v4"] = []

    SYSTEM = """You are a compassionate, knowledgeable medical triage assistant.
For any symptoms described:
1. Warmly acknowledge the concern.
2. List 2-3 possible conditions briefly.
3. Recommend the right specialist to see.
4. Rate urgency: 🟢 Non-urgent (within a week) | 🟡 Soon (within 48h) | 🔴 Emergency (go now).
5. Give 2-3 immediate home-care tips.
6. Always end: "Please consult a qualified doctor for proper diagnosis."
Be concise, clear, never diagnose definitively. Always be kind and reassuring."""

    for msg in st.session_state["ai_chat_v4"]:
        cls = "chat-user" if msg["role"]=="user" else "chat-bot"
        em  = "🧑" if msg["role"]=="user" else "🤖"
        st.markdown(f'<div class="{cls}">{em} {msg["content"]}</div>', unsafe_allow_html=True)

    user_input = st.chat_input("Describe your symptoms here…", key="ai_v4_input")
    if user_input:
        st.session_state["ai_chat_v4"].append({"role":"user","content":user_input})
        with st.spinner("Analysing…"):
            reply = call_gemini(st.session_state["ai_chat_v4"], system=SYSTEM)
        st.session_state["ai_chat_v4"].append({"role":"assistant","content":reply})
        st.rerun()

    if st.button("🗑 Clear Chat", key="clear_v4"):
        st.session_state["ai_chat_v4"] = []
        st.rerun()


def panel_compare():
    st.markdown('<div class="section-banner">⚖️ Compare Hospitals</div>', unsafe_allow_html=True)
    results = st.session_state.get("osm_results", [])
    if not results:
        st.info("Run a search in **🏥 Smart Finder** first, then return here.")
        return
    names = [r["name"] for r in results[:30]]
    sel   = st.multiselect("Select hospitals to compare (2–4)", names, max_selections=4, key="cmp_v4")
    if len(sel) < 2:
        st.info("Select at least 2 hospitals.")
        return
    chosen = [r for r in results if r["name"] in sel]
    fields = [
        ("Type","amenity"),("Distance (km)","Distance_km"),("Phone","phone"),
        ("Beds","beds"),("Opening Hours","opening_hours"),("Emergency","emergency"),
        ("Wheelchair","wheelchair"),("Speciality","speciality"),
        ("Operator","operator"),("Address","addr_full"),
    ]
    rows = ""
    for label, key in fields:
        row = f"<tr><td><b>{label}</b></td>"
        for h in chosen:
            val = h.get(key,"—")
            if isinstance(val,float): val = f"{val:.2f}"
            if val in [None,"","—","no"]: val = "—"
            row += f"<td>{val}</td>"
        rows += row+"</tr>"
    headers = "<th>Field</th>"+"".join(f"<th>{h['name'][:22]}</th>" for h in chosen)
    st.markdown(f'<table class="compare-table"><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>',
                unsafe_allow_html=True)


def panel_favourites():
    st.markdown('<div class="section-banner">❤️ Saved Favourites</div>', unsafe_allow_html=True)
    if "favourites" not in st.session_state:
        st.session_state["favourites"] = []

    results = st.session_state.get("osm_results", [])
    if results:
        names  = [r["name"] for r in results[:30]]
        to_add = st.multiselect("➕ Add from last search", names, key="fav_add_v4")
        if st.button("💾 Save", key="fav_save_v4"):
            added = 0
            for name in to_add:
                match = next((r for r in results if r["name"]==name), None)
                if match and name not in [f["name"] for f in st.session_state["favourites"]]:
                    st.session_state["favourites"].append(match)
                    added += 1
            st.success(f"Added {added} hospital(s) to favourites.")

    favs = st.session_state["favourites"]
    if not favs:
        st.info("No favourites yet.")
        return
    for i, h in enumerate(favs):
        c1, c2 = st.columns([5, 1])
        icon   = AMENITY_ICONS.get(h.get("amenity",""), "🏥")
        with c1:
            st.markdown(f"""
            <div class="adv-card" style="padding:.8rem">
                <h4>{icon} {h['name']}</h4>
                <div>📞 {h.get('phone','—')} &nbsp;|&nbsp; ⏰ {h.get('opening_hours','—')} &nbsp;|&nbsp; 📏 {h.get('Distance_km','—')} km</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            if st.button("🗑", key=f"delfav_v4_{i}"):
                st.session_state["favourites"].pop(i)
                st.rerun()
    st.download_button(
        "📥 Export CSV",
        data=pd.DataFrame(favs).to_csv(index=False),
        file_name="my_hospitals.csv",
        mime="text/csv",
    )


def panel_health_tips():
    st.markdown('<div class="section-banner">💡 Health Tips by Condition</div>', unsafe_allow_html=True)
    cond = st.selectbox("Select your condition", ["Default"]+sorted(HEALTH_TIPS.keys()), key="tips_v4")
    for tip in HEALTH_TIPS.get(cond, HEALTH_TIPS["Default"]):
        st.markdown(f'<div class="adv-card" style="padding:.75rem 1rem;margin:.35rem 0">{tip}</div>',
                    unsafe_allow_html=True)
    st.caption("Always follow your doctor's specific advice — these are general wellness guidelines.")


def panel_bed_estimator():
    st.markdown('<div class="section-banner">🛏️ Bed Availability Estimator</div>', unsafe_allow_html=True)
    st.markdown("*Heuristic estimate — call to confirm.*")
    total = st.number_input("Total beds in hospital", 1, 5000, 200, 10, key="bed_total_v4")
    hour  = st.slider("Current hour (24h)", 0, 23, datetime.now().hour, key="bed_hour_v4")
    day   = st.radio("Day type", ["Weekday","Weekend","Holiday"], horizontal=True, key="bed_day_v4")
    seas  = st.radio("Season", ["Normal","Flu Season","Monsoon"], horizontal=True, key="bed_seas_v4")
    if st.button("📊 Estimate Availability", key="bed_go_v4"):
        base = 0.72
        if day  == "Weekend":    base += 0.04
        if day  == "Holiday":    base -= 0.05
        if seas == "Flu Season": base += 0.10
        if seas == "Monsoon":    base += 0.08
        if 8  <= hour <= 11:     base += 0.05
        if 18 <= hour <= 21:     base += 0.03
        if 2  <= hour <= 6:      base -= 0.08
        base     = min(base, 0.97)
        occupied = int(total * base)
        avail    = total - occupied
        pct      = round((avail / total) * 100, 1)
        c1,c2,c3 = st.columns(3)
        c1.metric("🛏 Total", total)
        c2.metric("✅ Available", avail)
        c3.metric("🔴 Occupied", occupied)
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=pct,
            title={"text":"Est. Availability %","font":{"color":"#cccccc"}},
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
        if pct < 10:  st.error("🔴 Very low availability — call urgently.")
        elif pct < 30: st.warning("🟡 Limited — call and pre-book.")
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
    sel = st.selectbox("Select Specialty", top, key="spec_v4")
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
    Call from your app.py:

        from advanced_hospital_features import render_advanced_features
        render_advanced_features(df_static=df)   # df is optional
    """
    # Session state defaults
    for k, v in [
        ("theme_name", "🌙 Dark"),
        ("favourites",     []),
        ("ai_chat_v4",     []),
        ("main_results_v4",[]),
    ]:
        if k not in st.session_state:
            st.session_state[k] = v

    inject_theme()

    st.markdown("---")
    st.markdown("""
    <div class="adv-hero">
        <h1>⚡ MediFindPro — Global Hospital & Facility Finder</h1>
        <p>Real-time OpenStreetMap · Leaflet Maps with Satellite & Dark modes · Live Weather + AQI
        · Turn-by-Turn Directions · Emergency SOS · AI Triage</p>
    </div>""", unsafe_allow_html=True)

    # Theme switcher
    st.markdown("**🎨 Theme:**")
    th_cols = st.columns(len(THEMES))
    for i, (tname, _) in enumerate(THEMES.items()):
        with th_cols[i]:
            is_active = st.session_state.get("theme_name") == tname
            if st.button(tname, key=f"theme_v4_{tname}", use_container_width=True,
                         type="primary" if is_active else "secondary"):
                st.session_state["theme_name"] = tname
                st.rerun()

    st.markdown("---")

    tabs = st.tabs([
        "🏥 Smart Finder",
        "🚗 Directions",
        "🚨 Emergency SOS",
        "🤖 AI Assistant",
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
    with tabs[4]: panel_compare()
    with tabs[5]: panel_favourites()
    with tabs[6]: panel_health_tips()
    with tabs[7]: panel_bed_estimator()
    with tabs[8]: panel_specialty_map(df_static)

    st.markdown("---")
    st.markdown(
        '<div style="text-align:center;opacity:.3;font-size:.75rem;font-family:Outfit,sans-serif">'
        'OpenStreetMap · Open-Meteo · OSRM · Leaflet.js · Gemini  |  Educational use only'
        '</div>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# STANDALONE RUN
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    st.set_page_config(
        page_title="MediFindPro — Global Hospital Finder",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    render_advanced_features()