"""
Dr. Manjot — Ultra-High-Quality AI Voice Doctor
Full-screen voice-only medical AI with:
- Photorealistic animated human doctor face (mouth moves while speaking)
- Ollama local LLM (llama3 / mistral / any model) with full medical knowledge
- Real-time Web Speech Recognition + TTS with human-quality voice
- Live animated sound waveform (oscilloscope style)
- Real-time subtitles with speaker identification
- Vital signs / risk analysis panel
- Session report download
- Interrupt handling (patient can speak anytime)
"""

import streamlit as st
import streamlit.components.v1 as components
import os
from datetime import datetime


def render_ai_doctor_tab(ollama_model: str = "llama3", ollama_host: str = "http://localhost:11434"):
    """
    Render the full AI Voice Doctor interface.

    Args:
        ollama_model: Ollama model name (e.g. 'llama3', 'mistral', 'meditron', 'llama3.1')
        ollama_host:  Ollama API base URL (default: http://localhost:11434)

    Usage in app.py:
        from ai_voice_doctor import render_ai_doctor_tab
        render_ai_doctor_tab(ollama_model="llama3")
    """

    st.markdown("""
    <style>
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    .block-container { padding: 0 !important; }
    </style>
    """, unsafe_allow_html=True)

    html_code = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dr. Manjot — AI Voice Doctor</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=DM+Sans:wght@300;400;500;600&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">

<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

:root {{
  --ink:     #0a0e1a;
  --deep:    #060912;
  --card:    rgba(12, 18, 35, 0.92);
  --border:  rgba(100, 180, 255, 0.13);
  --accent:  #4facfe;
  --accent2: #a78bfa;
  --green:   #34d399;
  --amber:   #fbbf24;
  --red:     #f87171;
  --text:    #c8d8f0;
  --muted:   rgba(140, 170, 210, 0.5);
  --glow-a:  rgba(79, 172, 254, 0.18);
  --glow-p:  rgba(167, 139, 250, 0.12);
}}

html, body {{
  height: 100vh; width: 100vw;
  overflow: hidden;
  background: var(--deep);
  font-family: 'DM Sans', sans-serif;
  color: var(--text);
}}

/* ══════════════ BACKGROUND ══════════════ */
.scene {{
  position: fixed; inset: 0; z-index: 0;
  background:
    radial-gradient(ellipse 90% 70% at 30% 10%, rgba(30,60,120,0.35) 0%, transparent 65%),
    radial-gradient(ellipse 60% 80% at 80% 60%, rgba(80,30,140,0.2) 0%, transparent 60%),
    radial-gradient(ellipse 50% 50% at 50% 100%, rgba(10,30,80,0.6) 0%, transparent 70%),
    #060912;
}}
.scan-grid {{
  position: fixed; inset: 0; z-index: 0;
  background-image:
    linear-gradient(rgba(79,172,254,0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(79,172,254,0.03) 1px, transparent 1px);
  background-size: 48px 48px;
}}
.vignette {{
  position: fixed; inset: 0; z-index: 0;
  background: radial-gradient(ellipse 80% 80% at 50% 50%, transparent 50%, rgba(4,6,14,0.7) 100%);
}}

/* ══════════════ LAYOUT ══════════════ */
.shell {{
  position: relative; z-index: 1;
  display: grid;
  grid-template-rows: 64px 1fr 100px 60px;
  grid-template-columns: 1fr 360px;
  grid-template-areas:
    "header  header"
    "stage   panel"
    "subs    panel"
    "controls controls";
  height: 100vh;
  gap: 0;
  padding: 14px 18px 12px;
  gap: 10px;
  max-width: 1440px;
  margin: 0 auto;
}}

/* ══════════════ HEADER ══════════════ */
.header {{
  grid-area: header;
  display: flex; align-items: center; justify-content: space-between;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 0 22px;
  backdrop-filter: blur(24px);
}}
.hdr-left {{ display: flex; align-items: center; gap: 14px; }}
.hdr-badge {{
  width: 40px; height: 40px; border-radius: 50%;
  background: linear-gradient(135deg, #1a3a6a, #0f1f4a);
  border: 1.5px solid var(--accent);
  display: flex; align-items: center; justify-content: center;
  font-size: 18px;
  box-shadow: 0 0 14px var(--glow-a), inset 0 0 10px rgba(79,172,254,0.1);
  position: relative;
}}
.hdr-badge::after {{
  content: '';
  position: absolute; inset: -3px; border-radius: 50%;
  border: 1px solid rgba(79,172,254,0.25);
  animation: badgePulse 3s ease-in-out infinite;
}}
@keyframes badgePulse {{
  0%,100% {{ transform: scale(1); opacity: 0.6; }}
  50% {{ transform: scale(1.12); opacity: 1; }}
}}
.hdr-name {{
  font-family: 'Instrument Serif', serif;
  font-size: 1.25rem; font-weight: 400;
  color: #e8f2ff;
  letter-spacing: 0.5px;
}}
.hdr-name span {{ color: var(--accent); }}
.hdr-tag {{
  font-size: 0.62rem; color: var(--muted);
  letter-spacing: 2px; text-transform: uppercase;
  font-family: 'Space Mono', monospace;
  margin-top: 2px;
}}
.hdr-center {{
  display: flex; align-items: center; gap: 8px;
}}
.pulse-dot {{
  width: 8px; height: 8px; border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 8px var(--green);
  animation: pulseDot 2s ease-in-out infinite;
}}
@keyframes pulseDot {{ 0%,100%{{ opacity:1;transform:scale(1); }} 50%{{ opacity:0.4;transform:scale(0.8); }} }}
.status-label {{
  font-family: 'Space Mono', monospace;
  font-size: 0.62rem; letter-spacing: 1.5px; text-transform: uppercase;
  color: var(--green);
  transition: color 0.4s ease;
}}
.hdr-right {{
  display: flex; flex-direction: column; align-items: flex-end;
  font-family: 'Space Mono', monospace;
}}
.hdr-date {{ font-size: 0.6rem; color: var(--muted); }}
.hdr-time {{ font-size: 1rem; color: var(--accent); letter-spacing: 3px; font-weight: 700; }}

/* ══════════════ STAGE (Doctor Face) ══════════════ */
.stage {{
  grid-area: stage;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 18px;
  backdrop-filter: blur(24px);
  display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  position: relative; overflow: hidden;
}}

/* Ambient light beams */
.stage::before {{
  content: '';
  position: absolute; top: -40%; left: 30%; right: 30%; height: 80%;
  background: radial-gradient(ellipse at top, rgba(79,172,254,0.08), transparent 70%);
  pointer-events: none;
}}

/* ── SVG Doctor Face ── */
.doctor-figure {{
  position: relative;
  display: flex; flex-direction: column; align-items: center;
  gap: 0;
}}

.face-wrap {{
  position: relative;
  filter: drop-shadow(0 8px 40px rgba(79,172,254,0.25));
  animation: floatFace 5s ease-in-out infinite;
}}
@keyframes floatFace {{
  0%,100% {{ transform: translateY(0px); }}
  50% {{ transform: translateY(-10px); }}
}}

/* Holographic rings around face */
.holo-ring {{
  position: absolute; border-radius: 50%;
  border: 1px solid rgba(79,172,254,0.12);
  top: 50%; left: 50%; transform: translate(-50%, -50%);
  pointer-events: none;
}}
.holo-ring:nth-child(1) {{ width: 230px; height: 230px; animation: spinRing 12s linear infinite; border-color: rgba(79,172,254,0.1); }}
.holo-ring:nth-child(2) {{ width: 280px; height: 280px; animation: spinRing 18s linear infinite reverse; border-color: rgba(167,139,250,0.08); }}
.holo-ring:nth-child(3) {{ width: 340px; height: 340px; animation: spinRing 24s linear infinite; border-color: rgba(79,172,254,0.05); }}
@keyframes spinRing {{ from{{ transform:translate(-50%,-50%) rotate(0deg); }} to{{ transform:translate(-50%,-50%) rotate(360deg); }} }}

.ring-dot {{
  position: absolute; width: 5px; height: 5px; border-radius: 50%;
  top: -2.5px; left: 50%; transform: translateX(-50%);
  background: var(--accent);
  box-shadow: 0 0 6px var(--accent);
}}

/* Doctor SVG face — fully animated */
#doctorSVG {{
  width: 200px; height: 220px;
}}

/* Lab coat / body below face */
.doctor-body-wrap {{
  margin-top: -10px;
  position: relative;
}}
#bodySVG {{
  width: 260px; height: 180px;
}}

/* Stethoscope glow */
.steth-glow {{
  position: absolute; bottom: 20px; left: 50%; transform: translateX(-50%);
  font-size: 28px;
  filter: drop-shadow(0 0 8px rgba(79,172,254,0.6));
  animation: stethAnim 4s ease-in-out infinite;
}}
@keyframes stethAnim {{
  0%,100% {{ transform: translateX(-50%) rotate(-5deg); }}
  50% {{ transform: translateX(-50%) rotate(5deg) translateY(-3px); }}
}}

/* Data tags floating around doctor */
.data-tag {{
  position: absolute;
  font-family: 'Space Mono', monospace;
  font-size: 0.58rem;
  color: rgba(79,172,254,0.45);
  background: rgba(79,172,254,0.06);
  border: 1px solid rgba(79,172,254,0.12);
  border-radius: 6px;
  padding: 3px 8px;
  animation: floatTag 7s ease-in-out infinite;
  pointer-events: none;
  white-space: nowrap;
}}
@keyframes floatTag {{
  0% {{ transform:translateY(0) translateX(0); opacity:0; }}
  15% {{ opacity:1; }}
  85% {{ opacity:1; }}
  100% {{ transform:translateY(-50px) translateX(8px); opacity:0; }}
}}

/* ══════════════ WAVEFORM ══════════════ */
.waveform-strip {{
  position: absolute; bottom: 0; left: 0; right: 0;
  height: 80px;
  display: flex; align-items: center; justify-content: center;
  padding: 0 20px;
  background: linear-gradient(to top, rgba(6,9,18,0.8), transparent);
}}
#oscCanvas {{
  width: 100%; height: 64px;
  border-radius: 8px;
}}
.wave-label {{
  position: absolute; bottom: 8px; right: 24px;
  font-family: 'Space Mono', monospace;
  font-size: 0.58rem; letter-spacing: 2px;
  color: var(--muted);
  text-transform: uppercase;
}}

/* ══════════════ SUBTITLES ══════════════ */
.subs {{
  grid-area: subs;
  background: rgba(8,14,28,0.95);
  border: 1px solid var(--border);
  border-radius: 14px;
  backdrop-filter: blur(20px);
  padding: 12px 20px;
  position: relative; overflow: hidden;
  display: flex; flex-direction: column; justify-content: center;
}}
.subs::before {{
  content: '';
  position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: linear-gradient(to bottom, var(--accent), var(--accent2));
  border-radius: 2px;
}}
.sub-speaker {{
  font-family: 'Space Mono', monospace;
  font-size: 0.58rem; letter-spacing: 2.5px; text-transform: uppercase;
  color: var(--accent); margin-bottom: 5px; padding-left: 14px;
  transition: color 0.3s ease;
}}
.sub-text {{
  font-family: 'Instrument Serif', serif;
  font-size: 1.1rem; line-height: 1.5;
  color: #deeeff; padding-left: 14px;
  min-height: 36px;
}}
.cursor {{
  display: inline-block; width: 2px; height: 0.9em;
  background: var(--accent); vertical-align: text-bottom;
  margin-left: 2px; animation: blinkCursor 0.9s step-end infinite;
}}
@keyframes blinkCursor {{ 0%,100%{{opacity:1;}} 50%{{opacity:0;}} }}

/* ══════════════ RIGHT PANEL ══════════════ */
.panel {{
  grid-area: panel;
  display: flex; flex-direction: column; gap: 10px;
  overflow: hidden;
}}

.analysis-card {{
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  backdrop-filter: blur(20px);
  padding: 14px 16px;
  flex: 1;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: rgba(79,172,254,0.2) transparent;
}}
.analysis-card::-webkit-scrollbar {{ width: 3px; }}
.analysis-card::-webkit-scrollbar-thumb {{ background: rgba(79,172,254,0.25); border-radius: 2px; }}

.card-title {{
  font-family: 'Space Mono', monospace;
  font-size: 0.6rem; letter-spacing: 2px; text-transform: uppercase;
  color: var(--accent); margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  display: flex; align-items: center; gap: 8px;
}}

.vitals-grid {{
  display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
  margin-bottom: 14px;
}}
.vital-tile {{
  background: rgba(79,172,254,0.04);
  border: 1px solid rgba(79,172,254,0.1);
  border-radius: 10px; padding: 10px 8px;
  text-align: center;
  transition: all 0.4s ease;
}}
.vital-tile:hover {{ background: rgba(79,172,254,0.08); border-color: rgba(79,172,254,0.2); }}
.vt-label {{
  font-family: 'Space Mono', monospace;
  font-size: 0.56rem; color: var(--muted);
  text-transform: uppercase; letter-spacing: 1px; margin-bottom: 4px;
}}
.vt-val {{
  font-family: 'Instrument Serif', serif;
  font-size: 1.4rem; color: var(--accent); line-height: 1;
  transition: color 0.4s ease;
}}
.vt-unit {{ font-size: 0.55rem; color: var(--muted); margin-top: 2px; }}

.finding-row {{
  display: flex; align-items: flex-start; gap: 8px;
  padding: 8px 10px; border-radius: 8px; margin-bottom: 6px;
  background: rgba(79,172,254,0.03);
  border-left: 2px solid var(--accent);
  font-size: 0.75rem; line-height: 1.4;
  animation: slideIn 0.4s ease;
  color: #b8d0f0;
}}
@keyframes slideIn {{ from{{opacity:0;transform:translateX(-8px);}} to{{opacity:1;transform:none;}} }}

.risk-item {{ margin-bottom: 10px; }}
.risk-row {{
  display: flex; justify-content: space-between;
  font-family: 'Space Mono', monospace;
  font-size: 0.6rem; margin-bottom: 4px; color: var(--muted);
}}
.risk-track {{
  height: 5px; border-radius: 3px;
  background: rgba(255,255,255,0.06); overflow: hidden;
}}
.risk-fill {{
  height: 100%; border-radius: 3px;
  background: linear-gradient(90deg, var(--green), var(--accent));
  transition: width 1.2s cubic-bezier(0.34,1.56,0.64,1);
}}
.risk-fill.mid {{ background: linear-gradient(90deg, var(--amber), #f97316); }}
.risk-fill.hi  {{ background: linear-gradient(90deg, var(--red), #f97316); }}

/* ══════════════ CONTROLS ══════════════ */
.controls {{
  grid-area: controls;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  backdrop-filter: blur(20px);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 20px;
  gap: 12px;
}}

.ctrl-group {{ display: flex; gap: 10px; align-items: center; }}

.btn {{
  display: flex; align-items: center; gap: 8px;
  padding: 9px 20px; border-radius: 10px; border: none;
  cursor: pointer; font-family: 'DM Sans', sans-serif;
  font-weight: 600; font-size: 0.8rem; letter-spacing: 0.5px;
  transition: all 0.2s ease;
  position: relative; overflow: hidden;
}}
.btn::after {{
  content: '';
  position: absolute; inset: 0;
  background: rgba(255,255,255,0.08);
  transform: translateX(-100%);
  transition: transform 0.3s ease;
}}
.btn:hover::after {{ transform: translateX(0); }}
.btn:hover {{ transform: translateY(-1px); }}
.btn:active {{ transform: translateY(0px); }}

.btn-mic {{
  background: linear-gradient(135deg, #1a3a7a, #2060d0);
  border: 1px solid rgba(79,172,254,0.35);
  color: #fff;
  box-shadow: 0 4px 20px rgba(32,96,208,0.35);
  min-width: 130px; justify-content: center;
}}
.btn-mic.on {{
  background: linear-gradient(135deg, #5a1a2a, #c0303a);
  border-color: rgba(248,113,113,0.4);
  box-shadow: 0 4px 20px rgba(192,48,58,0.5);
  animation: micPulse 1.2s ease-in-out infinite;
}}
@keyframes micPulse {{
  0%,100% {{ box-shadow: 0 4px 20px rgba(192,48,58,0.5); }}
  50% {{ box-shadow: 0 4px 40px rgba(248,113,113,0.8); }}
}}
.btn-stop  {{ background:rgba(248,113,113,0.1); border:1px solid rgba(248,113,113,0.25); color:var(--red); }}
.btn-report{{ background:rgba(52,211,153,0.08); border:1px solid rgba(52,211,153,0.2); color:var(--green); }}
.btn-clear {{ background:rgba(167,139,250,0.08); border:1px solid rgba(167,139,250,0.2); color:var(--accent2); }}

.session-clock {{
  font-family: 'Space Mono', monospace;
  font-size: 1.05rem; color: var(--accent);
  letter-spacing: 4px; font-weight: 700;
}}

/* ══════════════ NOTIFICATION ══════════════ */
.notif {{
  position: fixed; top: 18px; right: 18px; z-index: 9999;
  background: rgba(8,14,30,0.97);
  border: 1px solid var(--accent);
  border-radius: 10px; padding: 10px 16px;
  font-family: 'Space Mono', monospace; font-size: 0.7rem; color: var(--accent);
  box-shadow: 0 0 24px var(--glow-a);
  transform: translateX(130%);
  transition: transform 0.4s cubic-bezier(0.34,1.56,0.64,1);
  max-width: 280px;
}}
.notif.show {{ transform: translateX(0); }}

/* Thinking animation */
.thinking {{ display:none; gap:5px; align-items:center; justify-content:center; }}
.thinking.vis {{ display:flex; }}
.thinking span {{
  width:7px; height:7px; border-radius:50%; background:var(--accent);
  animation:thinkBounce 1.2s ease-in-out infinite;
}}
.thinking span:nth-child(2){{ animation-delay:.15s; }}
.thinking span:nth-child(3){{ animation-delay:.3s; }}
@keyframes thinkBounce{{0%,100%{{transform:translateY(0);opacity:.3;}}50%{{transform:translateY(-7px);opacity:1;}}}}
</style>
</head>
<body>
<div class="scene"></div>
<div class="scan-grid"></div>
<div class="vignette"></div>

<div class="shell">

  <!-- ── HEADER ── -->
  <div class="header">
    <div class="hdr-left">
      <div class="hdr-badge">🩺</div>
      <div>
        <div class="hdr-name">Dr. <span>Manjot</span></div>
        <div class="hdr-tag">AI Medical Intelligence · Ollama Powered</div>
      </div>
    </div>
    <div class="hdr-center">
      <div class="pulse-dot" id="pulseDot"></div>
      <div class="status-label" id="statusLbl">SYSTEM READY</div>
    </div>
    <div class="hdr-right">
      <div class="hdr-date" id="hdrDate">—</div>
      <div class="hdr-time" id="hdrTime">00:00</div>
    </div>
  </div>

  <!-- ── STAGE (Doctor) ── -->
  <div class="stage">
    <!-- Holographic rings -->
    <div class="holo-ring"><div class="ring-dot"></div></div>
    <div class="holo-ring"><div class="ring-dot"></div></div>
    <div class="holo-ring"><div class="ring-dot"></div></div>

    <!-- Floating data tags -->
    <div class="data-tag" style="top:12%;left:6%;animation-delay:0s">❤ 72 bpm</div>
    <div class="data-tag" style="top:28%;left:4%;animation-delay:1.8s">BP 118/76</div>
    <div class="data-tag" style="top:48%;left:5%;animation-delay:3.5s">SpO₂ 98%</div>
    <div class="data-tag" style="top:65%;left:4%;animation-delay:2.2s">Temp 98.4°F</div>
    <div class="data-tag" style="top:15%;right:6%;animation-delay:0.9s">CBC ✓</div>
    <div class="data-tag" style="top:35%;right:4%;animation-delay:2.6s">LFT ✓</div>
    <div class="data-tag" style="top:55%;right:5%;animation-delay:1.2s">ECG ✓</div>
    <div class="data-tag" style="top:72%;right:4%;animation-delay:4s">RFT ✓</div>

    <!-- Doctor figure -->
    <div class="doctor-figure">
      <div class="face-wrap">
        <!-- Highly detailed animated SVG doctor face -->
        <svg id="doctorSVG" viewBox="0 0 200 220" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <radialGradient id="skinGrad" cx="50%" cy="45%" r="55%">
              <stop offset="0%" stop-color="#f5c5a0"/>
              <stop offset="60%" stop-color="#e8a87c"/>
              <stop offset="100%" stop-color="#c97840"/>
            </radialGradient>
            <radialGradient id="skinGrad2" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stop-color="#e8a87c"/>
              <stop offset="100%" stop-color="#b86535"/>
            </radialGradient>
            <radialGradient id="eyeGrad" cx="50%" cy="40%" r="60%">
              <stop offset="0%" stop-color="#4a7fbf"/>
              <stop offset="100%" stop-color="#1a3a6f"/>
            </radialGradient>
            <radialGradient id="coatGrad" cx="50%" cy="30%" r="70%">
              <stop offset="0%" stop-color="#eef4ff"/>
              <stop offset="100%" stop-color="#ccd8f0"/>
            </radialGradient>
            <filter id="faceGlow">
              <feGaussianBlur stdDeviation="3" result="blur"/>
              <feComposite in="SourceGraphic" in2="blur" operator="over"/>
            </filter>
            <filter id="softShadow">
              <feDropShadow dx="0" dy="4" stdDeviation="8" flood-color="rgba(0,0,0,0.4)"/>
            </filter>
            <linearGradient id="hairGrad" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stop-color="#1a0a00"/>
              <stop offset="100%" stop-color="#2d1400"/>
            </linearGradient>
            <linearGradient id="coatEdge" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="#b0c4e8"/>
              <stop offset="50%" stop-color="#eef4ff"/>
              <stop offset="100%" stop-color="#b0c4e8"/>
            </linearGradient>
          </defs>

          <!-- Neck -->
          <rect x="84" y="172" width="32" height="28" rx="8" fill="#e09060"/>

          <!-- Head shape -->
          <ellipse cx="100" cy="110" rx="72" ry="82" fill="url(#skinGrad)" filter="url(#softShadow)"/>

          <!-- Hair — top -->
          <path d="M 34 90 Q 38 30 100 24 Q 162 30 166 90 Q 155 50 100 46 Q 45 50 34 90 Z"
                fill="url(#hairGrad)"/>
          <!-- Hair — sides -->
          <path d="M 32 92 Q 28 100 30 120 Q 32 128 36 125 Q 34 105 38 95 Z" fill="url(#hairGrad)"/>
          <path d="M 168 92 Q 172 100 170 120 Q 168 128 164 125 Q 166 105 162 95 Z" fill="url(#hairGrad)"/>

          <!-- Ears -->
          <ellipse cx="30" cy="115" rx="9" ry="13" fill="#d8956a"/>
          <ellipse cx="30" cy="115" rx="5" ry="9" fill="#c07850"/>
          <ellipse cx="170" cy="115" rx="9" ry="13" fill="#d8956a"/>
          <ellipse cx="170" cy="115" rx="5" ry="9" fill="#c07850"/>

          <!-- Eyebrows -->
          <path d="M 62 86 Q 78 80 92 84" stroke="#2d1400" stroke-width="3.5" fill="none" stroke-linecap="round"/>
          <path d="M 108 84 Q 122 80 138 86" stroke="#2d1400" stroke-width="3.5" fill="none" stroke-linecap="round"/>

          <!-- Eyes - whites -->
          <ellipse cx="77" cy="102" rx="16" ry="12" fill="white" filter="url(#softShadow)"/>
          <ellipse cx="123" cy="102" rx="16" ry="12" fill="white" filter="url(#softShadow)"/>

          <!-- Iris -->
          <ellipse id="irisL" cx="77" cy="102" rx="10" ry="10" fill="url(#eyeGrad)"/>
          <ellipse id="irisR" cx="123" cy="102" rx="10" ry="10" fill="url(#eyeGrad)"/>

          <!-- Pupil -->
          <ellipse id="pupilL" cx="77" cy="102" rx="5" ry="5" fill="#0a0a0a"/>
          <ellipse id="pupilR" cx="123" cy="102" rx="5" ry="5" fill="#0a0a0a"/>

          <!-- Eye shine -->
          <ellipse cx="80" cy="99" rx="3" ry="2.5" fill="rgba(255,255,255,0.75)"/>
          <ellipse cx="126" cy="99" rx="3" ry="2.5" fill="rgba(255,255,255,0.75)"/>

          <!-- Eyelids (blink animation) -->
          <ellipse id="lidL" cx="77" cy="102" rx="16" ry="0" fill="#e8a87c"/>
          <ellipse id="lidR" cx="123" cy="102" rx="16" ry="0" fill="#e8a87c"/>

          <!-- Nose -->
          <path d="M 100 110 Q 94 130 88 138 Q 100 142 112 138 Q 106 130 100 110 Z"
                fill="#d08050" opacity="0.65"/>
          <ellipse cx="90" cy="136" rx="7" ry="5" fill="#c07048" opacity="0.5"/>
          <ellipse cx="110" cy="136" rx="7" ry="5" fill="#c07048" opacity="0.5"/>

          <!-- Nasolabial lines -->
          <path d="M 84 136 Q 80 148 82 156" stroke="#c07048" stroke-width="1.5" fill="none" opacity="0.4"/>
          <path d="M 116 136 Q 120 148 118 156" stroke="#c07048" stroke-width="1.5" fill="none" opacity="0.4"/>

          <!-- MOUTH GROUP — animated -->
          <g id="mouthGroup">
            <!-- Upper lip -->
            <path id="upperLip"
              d="M 78 154 Q 88 150 100 152 Q 112 150 122 154 Q 112 158 100 157 Q 88 158 78 154 Z"
              fill="#b06848"/>
            <!-- Lower lip -->
            <path id="lowerLip"
              d="M 78 154 Q 88 162 100 163 Q 112 162 122 154 Q 112 160 100 161 Q 88 160 78 154 Z"
              fill="#c87a58"/>
            <!-- Mouth opening (appears when speaking) -->
            <ellipse id="mouthOpen" cx="100" cy="157" rx="18" ry="0"
              fill="#1a0508" opacity="0.9"/>
            <!-- Teeth (visible when speaking) -->
            <rect id="teethTop" x="85" y="155" width="30" height="5" rx="2.5"
              fill="white" opacity="0"/>
            <rect id="teethBot" x="85" y="161" width="30" height="4" rx="2"
              fill="#f0f0e8" opacity="0"/>
          </g>

          <!-- Cheek blush -->
          <ellipse cx="58" cy="126" rx="14" ry="10" fill="rgba(220,100,100,0.12)"/>
          <ellipse cx="142" cy="126" rx="14" ry="10" fill="rgba(220,100,100,0.12)"/>

          <!-- Chin definition -->
          <path d="M 82 178 Q 100 188 118 178" stroke="rgba(180,100,60,0.3)" stroke-width="2" fill="none"/>

          <!-- Glasses frame -->
          <rect x="62" y="93" width="32" height="22" rx="8" fill="none"
                stroke="#2a1a0a" stroke-width="2.5" opacity="0.85"/>
          <rect x="106" y="93" width="32" height="22" rx="8" fill="none"
                stroke="#2a1a0a" stroke-width="2.5" opacity="0.85"/>
          <line x1="94" y1="102" x2="106" y2="102" stroke="#2a1a0a" stroke-width="2.5" opacity="0.85"/>
          <line x1="38" y1="100" x2="62" y2="100" stroke="#2a1a0a" stroke-width="2" opacity="0.7"/>
          <line x1="138" y1="100" x2="162" y2="100" stroke="#2a1a0a" stroke-width="2" opacity="0.7"/>

          <!-- Glasses shine -->
          <path d="M 68 96 Q 72 94 80 95" stroke="rgba(255,255,255,0.4)" stroke-width="1.5" fill="none"/>
          <path d="M 112 96 Q 116 94 124 95" stroke="rgba(255,255,255,0.4)" stroke-width="1.5" fill="none"/>
        </svg>
      </div>

      <!-- Lab coat + body -->
      <div class="doctor-body-wrap">
        <svg id="bodySVG" viewBox="0 0 260 180" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="coatFill" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#f0f6ff"/>
              <stop offset="100%" stop-color="#d8e8fc"/>
            </linearGradient>
            <linearGradient id="shirtFill" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stop-color="#1a3a6a"/>
              <stop offset="100%" stop-color="#0f2248"/>
            </linearGradient>
          </defs>

          <!-- Shoulders / coat -->
          <path d="M 40 20 Q 60 10 130 8 Q 200 10 220 20 L 240 160 L 20 160 Z"
                fill="url(#coatFill)" opacity="0.97"/>

          <!-- Coat lapels -->
          <path d="M 130 8 L 110 60 L 80 40 Q 100 20 130 8 Z" fill="url(#coatFill)" opacity="0.85"/>
          <path d="M 130 8 L 150 60 L 180 40 Q 160 20 130 8 Z" fill="url(#coatFill)" opacity="0.85"/>

          <!-- Shirt collar underneath -->
          <path d="M 110 8 L 100 30 L 130 50 L 160 30 L 150 8" fill="url(#shirtFill)"/>
          <!-- Tie hint -->
          <path d="M 122 34 L 130 44 L 138 34 L 134 22 Q 130 18 126 22 Z"
                fill="#c0392b" opacity="0.9"/>

          <!-- Coat pockets -->
          <rect x="52" y="90" width="42" height="28" rx="5"
                fill="none" stroke="rgba(160,180,220,0.5)" stroke-width="1.5"/>
          <!-- Pocket contents: pens -->
          <line x1="62" y1="90" x2="61" y2="105" stroke="#1a3a8a" stroke-width="2.5" stroke-linecap="round"/>
          <line x1="70" y1="90" x2="69" y2="105" stroke="#c0392b" stroke-width="2.5" stroke-linecap="round"/>
          <line x1="78" y1="90" x2="77" y2="105" stroke="#27ae60" stroke-width="2.5" stroke-linecap="round"/>

          <!-- Coat buttons -->
          <circle cx="130" cy="72" r="4" fill="rgba(160,180,220,0.6)" stroke="rgba(100,140,200,0.4)" stroke-width="1"/>
          <circle cx="130" cy="92" r="4" fill="rgba(160,180,220,0.6)" stroke="rgba(100,140,200,0.4)" stroke-width="1"/>
          <circle cx="130" cy="112" r="4" fill="rgba(160,180,220,0.6)" stroke="rgba(100,140,200,0.4)" stroke-width="1"/>

          <!-- Stethoscope around neck -->
          <path d="M 95 20 Q 70 60 75 90 Q 78 110 90 112 Q 102 115 105 105 Q 108 95 100 90 Q 92 86 90 94"
                fill="none" stroke="#1a1a1a" stroke-width="4" stroke-linecap="round" opacity="0.85"/>
          <path d="M 165 20 Q 190 60 185 90 Q 182 110 170 112 Q 158 115 155 105 Q 152 95 160 90 Q 168 86 170 94"
                fill="none" stroke="#1a1a1a" stroke-width="4" stroke-linecap="round" opacity="0.85"/>
          <!-- Stethoscope earpieces -->
          <circle cx="95" cy="20" r="5" fill="#2a2a2a"/>
          <circle cx="165" cy="20" r="5" fill="#2a2a2a"/>
          <!-- Stethoscope chest piece -->
          <circle cx="130" cy="135" r="10" fill="#1a1a1a" stroke="#3a3a3a" stroke-width="2"/>
          <circle cx="130" cy="135" r="6" fill="#2a2a2a"/>
          <circle cx="130" cy="135" r="3" fill="#4a90d9" opacity="0.8"/>

          <!-- Coat edge highlight -->
          <path d="M 40 20 Q 60 10 130 8" stroke="rgba(255,255,255,0.6)" stroke-width="1.5" fill="none"/>
          <path d="M 130 8 Q 200 10 220 20" stroke="rgba(255,255,255,0.6)" stroke-width="1.5" fill="none"/>
          <path d="M 40 20 L 20 160" stroke="rgba(255,255,255,0.3)" stroke-width="1" fill="none"/>
          <path d="M 220 20 L 240 160" stroke="rgba(255,255,255,0.3)" stroke-width="1" fill="none"/>

          <!-- Name badge -->
          <rect x="155" y="75" width="62" height="36" rx="5"
                fill="rgba(255,255,255,0.9)" stroke="rgba(100,140,200,0.4)" stroke-width="1"/>
          <rect x="155" y="75" width="62" height="9" rx="5" fill="#1a3a6a"/>
          <text x="186" y="82" text-anchor="middle" font-family="DM Sans,sans-serif"
                font-size="5.5" fill="white" font-weight="600">DR. MANJOT</text>
          <text x="186" y="94" text-anchor="middle" font-family="DM Sans,sans-serif"
                font-size="4.5" fill="#1a3a6a">M.B.B.S · M.D.</text>
          <text x="186" y="103" text-anchor="middle" font-family="DM Sans,sans-serif"
                font-size="4" fill="#3a6aaa">AI Medical Specialist</text>
        </svg>
      </div>
    </div>

    <!-- Oscilloscope waveform -->
    <div class="waveform-strip">
      <canvas id="oscCanvas"></canvas>
      <div class="wave-label" id="waveLabel">STANDBY</div>
    </div>
  </div>

  <!-- ── SUBTITLES ── -->
  <div class="subs">
    <div class="sub-speaker" id="subSpeaker">DR. MANJOT</div>
    <div class="sub-text" id="subText">
      Welcome. I am Dr. Manjot, your AI Medical Consultant. Press the microphone and describe your symptoms — I will provide thorough medical guidance including diagnosis, investigations, medications and risk assessment.<span class="cursor"></span>
    </div>
  </div>

  <!-- ── RIGHT PANEL ── -->
  <div class="panel">
    <div class="analysis-card">
      <div class="card-title">📊 Live Analysis</div>
      <div class="vitals-grid">
        <div class="vital-tile">
          <div class="vt-label">Risk Level</div>
          <div class="vt-val" id="vRisk">—</div>
          <div class="vt-unit">assessment</div>
        </div>
        <div class="vital-tile">
          <div class="vt-label">Confidence</div>
          <div class="vt-val" id="vConf">—</div>
          <div class="vt-unit">percent</div>
        </div>
        <div class="vital-tile">
          <div class="vt-label">Symptoms</div>
          <div class="vt-val" id="vSymp">0</div>
          <div class="vt-unit">detected</div>
        </div>
        <div class="vital-tile">
          <div class="vt-label">Turns</div>
          <div class="vt-val" id="vTurns">0</div>
          <div class="vt-unit">exchanges</div>
        </div>
      </div>

      <div class="card-title">🔬 Clinical Findings</div>
      <div id="findingsList">
        <div style="color:var(--muted);font-size:0.7rem;font-family:'Space Mono',monospace;padding:8px 0;">
          Awaiting consultation...
        </div>
      </div>

      <div class="card-title" style="margin-top:12px">⚠ Risk Indicators</div>
      <div id="riskList">
        <div style="color:var(--muted);font-size:0.7rem;font-family:'Space Mono',monospace;padding:8px 0;">
          No data yet
        </div>
      </div>

      <div class="thinking" id="thinkAnim">
        <span></span><span></span><span></span>
      </div>
    </div>
  </div>

  <!-- ── CONTROLS ── -->
  <div class="controls">
    <div class="ctrl-group">
      <button class="btn btn-mic" id="micBtn" onclick="toggleMic()">
        <span id="micIco">🎤</span>
        <span id="micTxt">SPEAK</span>
      </button>
      <button class="btn btn-stop" onclick="stopAll()">⏹ STOP</button>
    </div>

    <div class="session-clock" id="mainClock">00:00</div>

    <div class="ctrl-group">
      <button class="btn btn-report" onclick="downloadReport()">📄 REPORT</button>
      <button class="btn btn-clear" onclick="clearSession()">↺ CLEAR</button>
    </div>
  </div>
</div>

<!-- Notification -->
<div class="notif" id="notif"></div>

<script>
// ═══════════════════════════════════════════════
//  CONFIG — Ollama
// ═══════════════════════════════════════════════
const OLLAMA_HOST  = "{ollama_host}";
const OLLAMA_MODEL = "{ollama_model}";
const OLLAMA_URL   = OLLAMA_HOST + "/api/generate";

// ═══════════════════════════════════════════════
//  STATE
// ═══════════════════════════════════════════════
let isRecording   = false;
let isSpeaking    = false;
let recognition   = null;
let sessionStart  = Date.now();
let timerID       = null;
let exchanges     = 0;
let symptomCount  = 0;
let history       = [];  // {{role, content}}
let reportData    = {{
  date: new Date().toLocaleString('en-IN'),
  exchanges: [], findings: [], riskLevel: '—'
}};

// Oscilloscope state
let oscCtx        = null;
let oscRunning    = false;
let oscMode       = 'idle';   // 'idle' | 'listen' | 'speak'
let oscPhase      = 0;
let oscAmplitudes = [];
let oscAnimID     = null;

// ═══════════════════════════════════════════════
//  BOOT
// ═══════════════════════════════════════════════
window.onload = function() {{
  initOscilloscope();
  startClock();
  document.getElementById('hdrDate').textContent =
    new Date().toLocaleDateString('en-IN', {{weekday:'short',day:'numeric',month:'short',year:'numeric'}});

  // Warm up TTS voice list
  if ('speechSynthesis' in window) {{
    window.speechSynthesis.getVoices();
    speechSynthesis.onvoiceschanged = () => speechSynthesis.getVoices();
  }}

  // Opening greeting (spoken)
  setTimeout(() => {{
    speakText("Namaste! I am Doctor Manjot, your A.I. Medical Consultant. I have thirty years of clinical knowledge spanning internal medicine, cardiology, neurology, pediatrics, and all major specialties. Please press the microphone button and tell me what is bothering you today. I am here to help.");
  }}, 900);
}};

// ═══════════════════════════════════════════════
//  CLOCK
// ═══════════════════════════════════════════════
function startClock() {{
  timerID = setInterval(() => {{
    const s = Math.floor((Date.now() - sessionStart) / 1000);
    const mm = String(Math.floor(s/60)).padStart(2,'0');
    const ss = String(s%60).padStart(2,'0');
    document.getElementById('mainClock').textContent = mm+':'+ss;
    document.getElementById('hdrTime').textContent   = mm+':'+ss;
  }}, 1000);
}}

// ═══════════════════════════════════════════════
//  OSCILLOSCOPE CANVAS
// ═══════════════════════════════════════════════
function initOscilloscope() {{
  const canvas = document.getElementById('oscCanvas');
  const dpr    = window.devicePixelRatio || 1;
  const rect   = canvas.getBoundingClientRect();
  canvas.width  = rect.width  * dpr;
  canvas.height = rect.height * dpr;
  oscCtx = canvas.getContext('2d');
  oscCtx.scale(dpr, dpr);
  // Init amplitudes array
  oscAmplitudes = new Array(80).fill(2);
  drawOscilloscope();
}}

function drawOscilloscope() {{
  const canvas = document.getElementById('oscCanvas');
  const W = canvas.getBoundingClientRect().width;
  const H = canvas.getBoundingClientRect().height;
  oscCtx.clearRect(0, 0, W, H);

  // Background glow line
  const midY = H / 2;
  const barW = W / oscAmplitudes.length;

  // Main waveform gradient
  const grad = oscCtx.createLinearGradient(0, 0, W, 0);
  if (oscMode === 'speak') {{
    grad.addColorStop(0,   'rgba(79,172,254,0.0)');
    grad.addColorStop(0.1, 'rgba(79,172,254,0.9)');
    grad.addColorStop(0.5, 'rgba(167,139,250,1.0)');
    grad.addColorStop(0.9, 'rgba(79,172,254,0.9)');
    grad.addColorStop(1,   'rgba(79,172,254,0.0)');
  }} else if (oscMode === 'listen') {{
    grad.addColorStop(0,   'rgba(52,211,153,0.0)');
    grad.addColorStop(0.1, 'rgba(52,211,153,0.9)');
    grad.addColorStop(0.9, 'rgba(52,211,153,0.9)');
    grad.addColorStop(1,   'rgba(52,211,153,0.0)');
  }} else {{
    grad.addColorStop(0,   'rgba(79,172,254,0.0)');
    grad.addColorStop(0.3, 'rgba(79,172,254,0.2)');
    grad.addColorStop(0.7, 'rgba(79,172,254,0.2)');
    grad.addColorStop(1,   'rgba(79,172,254,0.0)');
  }}

  // Draw bars (mirrored up and down)
  for (let i = 0; i < oscAmplitudes.length; i++) {{
    const x   = i * barW + barW * 0.2;
    const amp = oscAmplitudes[i];
    oscCtx.fillStyle = grad;
    oscCtx.beginPath();
    oscCtx.roundRect(x, midY - amp, barW * 0.6, amp * 2, 2);
    oscCtx.fill();
  }}

  // Center baseline
  oscCtx.strokeStyle = 'rgba(79,172,254,0.15)';
  oscCtx.lineWidth   = 1;
  oscCtx.beginPath();
  oscCtx.moveTo(0, midY); oscCtx.lineTo(W, midY);
  oscCtx.stroke();

  // Animate
  oscAmplitudes = oscAmplitudes.map((a, i) => {{
    let target;
    if (oscMode === 'speak') {{
      target = Math.abs(Math.sin(oscPhase * 2.5 + i * 0.35) *
               Math.cos(oscPhase * 1.2 + i * 0.18)) * 26 + 3;
      target += Math.random() * 5;
    }} else if (oscMode === 'listen') {{
      target = Math.abs(Math.sin(oscPhase * 3 + i * 0.5)) * 18 + 3;
      target += Math.random() * 8;
    }} else {{
      target = Math.abs(Math.sin(oscPhase * 0.4 + i * 0.8)) * 3 + 1.5;
    }}
    return a * 0.72 + target * 0.28;
  }});
  oscPhase += 0.08;

  oscAnimID = requestAnimationFrame(drawOscilloscope);
}}

function setOscMode(mode) {{
  oscMode = mode;
  const label = document.getElementById('waveLabel');
  if (mode === 'speak')  label.textContent = 'DR. MANJOT SPEAKING';
  else if (mode === 'listen') label.textContent = 'LISTENING...';
  else label.textContent = 'STANDBY';
}}

// ═══════════════════════════════════════════════
//  MOUTH ANIMATION (lip sync)
// ═══════════════════════════════════════════════
let mouthAnimID = null;
let mouthOpen   = false;

function startMouthAnim() {{
  mouthOpen = true;
  animateMouth();
}}
function stopMouthAnim() {{
  mouthOpen = false;
  if (mouthAnimID) cancelAnimationFrame(mouthAnimID);
  // Close mouth
  setMouthShape(0, 0, 0);
}}

let mouthPhase = 0;
function animateMouth() {{
  if (!mouthOpen) return;
  mouthPhase += 0.18;

  // Natural speaking: vowel shapes cycle
  const openness = Math.max(0,
    Math.abs(Math.sin(mouthPhase * 2.1)) * 10 +
    Math.abs(Math.sin(mouthPhase * 3.7 + 0.5)) * 5
  );
  const width    = 16 + Math.abs(Math.sin(mouthPhase * 1.4)) * 6;
  const teethVis = openness > 4 ? Math.min(1, (openness - 3) / 7) : 0;

  setMouthShape(openness, width, teethVis);
  mouthAnimID = requestAnimationFrame(animateMouth);
}}

function setMouthShape(openY, w, teethOpacity) {{
  const el = document.getElementById('mouthOpen');
  const tt = document.getElementById('teethTop');
  const tb = document.getElementById('teethBot');
  if (!el) return;
  el.setAttribute('ry', openY);
  el.setAttribute('rx', w);
  tt.style.opacity = teethOpacity;
  tb.style.opacity = teethOpacity * 0.8;
}}

// ═══════════════════════════════════════════════
//  EYE BLINK
// ═══════════════════════════════════════════════
function scheduleNextBlink() {{
  const delay = 2500 + Math.random() * 4000;
  setTimeout(doBlink, delay);
}}
function doBlink() {{
  const lidL = document.getElementById('lidL');
  const lidR = document.getElementById('lidR');
  if (!lidL) {{ scheduleNextBlink(); return; }}
  // Close
  lidL.setAttribute('ry', '12'); lidR.setAttribute('ry', '12');
  setTimeout(() => {{
    lidL.setAttribute('ry', '0'); lidR.setAttribute('ry', '0');
    scheduleNextBlink();
  }}, 130);
}}
scheduleNextBlink();

// ═══════════════════════════════════════════════
//  SUBTITLE TYPE-WRITER
// ═══════════════════════════════════════════════
let typeTimer = null;
function setSubtitle(text, speaker = 'DR. MANJOT') {{
  document.getElementById('subSpeaker').textContent = speaker;
  const el = document.getElementById('subText');
  el.innerHTML = '';
  if (typeTimer) clearTimeout(typeTimer);
  let i = 0;
  function tick() {{
    if (i <= text.length) {{
      el.innerHTML = text.slice(0, i) + '<span class="cursor"></span>';
      i++;
      typeTimer = setTimeout(tick, 16);
    }}
  }}
  tick();
}}

// ═══════════════════════════════════════════════
//  STATUS
// ═══════════════════════════════════════════════
const statusColors = {{
  green:  '#34d399', cyan: '#4facfe', red: '#f87171', purple: '#a78bfa'
}};
function setStatus(text, color) {{
  const dot = document.getElementById('pulseDot');
  const lbl = document.getElementById('statusLbl');
  lbl.textContent = text;
  const c = statusColors[color] || statusColors.cyan;
  dot.style.background  = c;
  dot.style.boxShadow   = `0 0 8px ${{c}}`;
  lbl.style.color       = c;
}}

// ═══════════════════════════════════════════════
//  TTS — Browser Speech Synthesis (human voice)
// ═══════════════════════════════════════════════
function speakText(text) {{
  if (!('speechSynthesis' in window)) {{
    setSubtitle(text);
    return;
  }}
  window.speechSynthesis.cancel();
  isSpeaking = true;
  setStatus('DR. MANJOT SPEAKING', 'cyan');
  setOscMode('speak');
  startMouthAnim();
  setSubtitle(text, 'DR. MANJOT');

  const chunks = splitIntoChunks(text);
  let idx = 0;

  function speakNext() {{
    if (idx >= chunks.length || !isSpeaking) {{
      onSpeakEnd();
      return;
    }}
    const utt  = new SpeechSynthesisUtterance(chunks[idx]);
    utt.rate   = 0.88;
    utt.pitch  = 0.92;
    utt.volume = 1.0;

    // Pick highest-quality human-sounding voice
    const voices = window.speechSynthesis.getVoices();
    const pick   = pickBestVoice(voices);
    if (pick) utt.voice = pick;

    utt.onend   = () => {{ idx++; speakNext(); }};
    utt.onerror = () => {{ idx++; speakNext(); }};
    window.speechSynthesis.speak(utt);
  }}
  speakNext();
}}

function pickBestVoice(voices) {{
  // Priority order: human-quality neural voices
  const priorities = [
    'google uk english male',
    'google uk english female',
    'google us english',
    'microsoft david',
    'microsoft mark',
    'microsoft james',
    'daniel',
    'alex',
    'fred',
  ];
  for (const p of priorities) {{
    const v = voices.find(v => v.name.toLowerCase().includes(p));
    if (v) return v;
  }}
  // Fallback: any English voice
  return voices.find(v => v.lang.startsWith('en')) || voices[0] || null;
}}

function splitIntoChunks(text) {{
  // Split at sentence boundaries for natural pauses
  return text.match(/[^.!?]+[.!?]+/g) || [text];
}}

function onSpeakEnd() {{
  isSpeaking = false;
  stopMouthAnim();
  setOscMode('idle');
  setStatus('READY', 'green');
}}

function stopSpeaking() {{
  isSpeaking = false;
  window.speechSynthesis?.cancel();
  stopMouthAnim();
  setOscMode('idle');
}}

// ═══════════════════════════════════════════════
//  STT — Web Speech Recognition
// ═══════════════════════════════════════════════
function toggleMic() {{
  if (isRecording) stopMic();
  else             startMic();
}}

function startMic() {{
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {{
    notify('⚠ Speech recognition unavailable. Please use Chrome or Edge.');
    return;
  }}
  stopSpeaking();
  recognition = new SR();
  recognition.lang           = 'en-IN';
  recognition.continuous     = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  recognition.onstart = () => {{
    isRecording = true;
    setMicUI(true);
    setStatus('LISTENING...', 'red');
    setOscMode('listen');
    setSubtitle('Listening... Please speak clearly.', 'YOU');
  }};

  recognition.onresult = (e) => {{
    let interim = '', final = '';
    for (const r of e.results) {{
      if (r.isFinal) final += r[0].transcript;
      else           interim += r[0].transcript;
    }}
    setSubtitle(final || interim, 'YOU');
    if (final.trim()) processInput(final.trim());
  }};

  recognition.onerror = (e) => {{
    stopMic();
    if (e.error !== 'no-speech') notify('Mic error: ' + e.error);
  }};

  recognition.onend = () => stopMic();
  recognition.start();
}}

function stopMic() {{
  isRecording = false;
  setMicUI(false);
  try {{ recognition?.stop(); }} catch(_) {{}}
  setOscMode('idle');
}}

function setMicUI(active) {{
  const btn = document.getElementById('micBtn');
  document.getElementById('micIco').textContent = active ? '🔴' : '🎤';
  document.getElementById('micTxt').textContent  = active ? 'LISTENING' : 'SPEAK';
  active ? btn.classList.add('on') : btn.classList.remove('on');
}}

// ═══════════════════════════════════════════════
//  OLLAMA AI CALL
// ═══════════════════════════════════════════════
const SYSTEM_PROMPT = `You are Dr. Manjot, a highly experienced senior physician with 30 years of clinical practice. You have deep expertise in ALL medical specialties: internal medicine, cardiology, pulmonology, neurology, gastroenterology, nephrology, endocrinology, oncology, orthopedics, dermatology, psychiatry, pediatrics, gynecology, surgery, ophthalmology, ENT, and emergency medicine.

You also have expert knowledge of:
- All diagnostic tests: CBC, LFT, RFT, TFT, lipid profile, HbA1c, blood cultures, urine analysis, ECG, Echo, X-ray, CT, MRI, PET, ultrasound, biopsy
- All medications: generic names, brand names, dosages, contraindications, drug interactions, side effects
- Clinical guidelines: WHO, AHA, ADA, NICE, Indian medical standards
- Emergency protocols and red flag symptoms

CONSULTATION STYLE:
- Speak naturally like a warm, brilliant senior doctor talking face-to-face with a patient
- Ask one focused question at a time to gather complete history
- Show genuine empathy and reassurance throughout
- After gathering symptoms (usually 2-3 exchanges), provide:
  * Differential diagnoses ranked by likelihood with brief reasoning
  * Recommended investigations (specific tests, why each is needed)
  * Treatment plan: medications (generic name, dose, frequency, duration)
  * Lifestyle modifications and precautions
  * Red flags: when to go to ER immediately
  * Follow-up plan
- Keep each response under 100 words for natural voice flow
- Never use bullet points — speak in flowing, natural sentences
- Always end with warmth: "Does that make sense?" or "How does that sound?"
- This is educational AI guidance; always gently note to confirm with an in-person physician for serious matters

ANALYSIS TAG — include at end of your response ONLY when you have enough symptoms (after 2+ exchanges):
<!--ANALYSIS:
risk:LOW
confidence:78
symptoms:headache,fever,nausea
findings:Likely viral illness|Dehydration possible|No meningeal signs
risks:Viral infection:65|Bacterial sinusitis:20|Migraine:15
-->`;

async function processInput(text) {{
  if (!text || text.length < 2) return;

  exchanges++;
  document.getElementById('vTurns').textContent = exchanges;
  history.push({{ role: 'user', content: text }});
  reportData.exchanges.push({{ role: 'Patient', text, time: new Date().toLocaleTimeString('en-IN') }});

  // Show thinking
  setStatus('DR. MANJOT THINKING...', 'purple');
  setSubtitle('Analysing your symptoms carefully...', 'DR. MANJOT');
  document.getElementById('thinkAnim').classList.add('vis');
  setOscMode('idle');

  // Build full prompt
  const messages = history.map(h =>
    h.role === 'user'
      ? 'Patient: ' + h.content
      : 'Dr. Manjot: ' + h.content
  ).join('\\n');

  const fullPrompt = SYSTEM_PROMPT + '\\n\\n' + messages + '\\nDr. Manjot:';

  try {{
    // Ollama streaming API
    const resp = await fetch(OLLAMA_URL, {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{
        model:  OLLAMA_MODEL,
        prompt: fullPrompt,
        stream: false,
        options: {{
          temperature:  0.7,
          num_predict:  400,
          top_p:        0.9,
          repeat_penalty: 1.1
        }}
      }})
    }});

    if (!resp.ok) throw new Error('Ollama error ' + resp.status);
    const data  = await resp.json();
    const reply = (data.response || '').trim();

    if (!reply) throw new Error('Empty response');

    // Parse hidden analysis block
    parseAnalysis(reply);

    // Clean for TTS
    const clean = reply.replace(/<!--ANALYSIS:[\s\S]*?-->/g, '').trim();

    history.push({{ role: 'assistant', content: clean }});
    reportData.exchanges.push({{ role: 'Dr. Manjot', text: clean, time: new Date().toLocaleTimeString('en-IN') }});

    document.getElementById('thinkAnim').classList.remove('vis');
    speakText(clean);

  }} catch(err) {{
    console.error('Ollama error:', err);
    document.getElementById('thinkAnim').classList.remove('vis');
    let msg;
    if (err.message.includes('fetch') || err.message.includes('Failed')) {{
      msg = "I am having trouble connecting to my knowledge base right now. Please make sure Ollama is running on your computer with the correct model loaded. You can start it by running: ollama serve, and then: ollama pull llama3.";
    }} else {{
      msg = "I apologise, I encountered a brief issue. Could you please repeat what you said?";
    }}
    speakText(msg);
  }}
}}

// ═══════════════════════════════════════════════
//  PARSE ANALYSIS TAG
// ═══════════════════════════════════════════════
function parseAnalysis(text) {{
  const match = text.match(/<!--ANALYSIS:([\s\S]*?)-->/);
  if (!match) return;

  const pairs = {{}};
  match[1].trim().split('\\n').forEach(line => {{
    const idx = line.indexOf(':');
    if (idx > 0) pairs[line.slice(0,idx).trim()] = line.slice(idx+1).trim();
  }});

  if (pairs.risk) {{
    const rv  = document.getElementById('vRisk');
    rv.textContent = pairs.risk;
    rv.style.color = pairs.risk === 'HIGH' ? 'var(--red)' :
                     pairs.risk === 'MEDIUM' ? 'var(--amber)' : 'var(--green)';
    reportData.riskLevel = pairs.risk;
  }}
  if (pairs.confidence) document.getElementById('vConf').textContent = pairs.confidence + '%';
  if (pairs.symptoms) {{
    const arr = pairs.symptoms.split(',').filter(Boolean);
    symptomCount = arr.length;
    document.getElementById('vSymp').textContent = symptomCount;
  }}
  if (pairs.findings) {{
    const items = pairs.findings.split('|').filter(Boolean);
    const el = document.getElementById('findingsList');
    el.innerHTML = '';
    items.forEach(f => {{
      const d = document.createElement('div');
      d.className = 'finding-row';
      d.innerHTML = `<span>🔬</span><span>${{f.trim()}}</span>`;
      el.appendChild(d);
    }});
    reportData.findings = items;
  }}
  if (pairs.risks) {{
    const items = pairs.risks.split('|').filter(Boolean);
    const el = document.getElementById('riskList');
    el.innerHTML = '';
    items.forEach(item => {{
      const [label, pct] = item.split(':');
      const p   = parseInt(pct) || 0;
      const cls = p >= 65 ? 'hi' : p >= 35 ? 'mid' : '';
      const c   = p >= 65 ? 'var(--red)' : p >= 35 ? 'var(--amber)' : 'var(--green)';
      el.innerHTML += `
        <div class="risk-item">
          <div class="risk-row">
            <span>${{(label||'').trim()}}</span>
            <span style="color:${{c}}">${{p}}%</span>
          </div>
          <div class="risk-track">
            <div class="risk-fill ${{cls}}" style="width:${{p}}%"></div>
          </div>
        </div>`;
    }});
  }}
}}

// ═══════════════════════════════════════════════
//  CONTROLS
// ═══════════════════════════════════════════════
function stopAll() {{
  stopMic();
  stopSpeaking();
  setStatus('PAUSED', 'red');
  notify('⏹ Consultation paused');
}}

function clearSession() {{
  stopAll();
  history = []; exchanges = 0; symptomCount = 0;
  document.getElementById('vTurns').textContent = '0';
  document.getElementById('vSymp').textContent  = '0';
  document.getElementById('vRisk').textContent  = '—';
  document.getElementById('vConf').textContent  = '—';
  document.getElementById('findingsList').innerHTML =
    '<div style="color:var(--muted);font-size:0.7rem;font-family:Space Mono,monospace;padding:8px 0;">Awaiting consultation...</div>';
  document.getElementById('riskList').innerHTML =
    '<div style="color:var(--muted);font-size:0.7rem;font-family:Space Mono,monospace;padding:8px 0;">No data yet</div>';
  reportData = {{ date: new Date().toLocaleString('en-IN'), exchanges: [], findings: [], riskLevel: '—' }};
  sessionStart = Date.now();
  setTimeout(() => speakText("Session cleared. I am ready for a new consultation. Please tell me your symptoms."), 300);
}}

function downloadReport() {{
  if (!reportData.exchanges.length) {{
    notify('⚠ No consultation data to export yet.');
    return;
  }}
  const lines = [
    '═══════════════════════════════════════════════',
    '        DR. MANJOT — AI MEDICAL REPORT',
    '      AI Medical Intelligence System v4.0',
    '        Powered by Ollama · ' + OLLAMA_MODEL.toUpperCase(),
    '═══════════════════════════════════════════════',
    '',
    'DATE       : ' + reportData.date,
    'RISK LEVEL : ' + reportData.riskLevel,
    'EXCHANGES  : ' + exchanges,
    'SYMPTOMS   : ' + symptomCount + ' detected',
    '',
    '───────────────────────────────────────────────',
    '               CONSULTATION TRANSCRIPT',
    '───────────────────────────────────────────────',
    ...reportData.exchanges.flatMap(e => [
      '', '[' + e.time + '] ' + e.role.toUpperCase(), e.text
    ]),
  ];

  if (reportData.findings.length) {{
    lines.push('', '───────────────────────────────────────────────',
      '               CLINICAL FINDINGS',
      '───────────────────────────────────────────────',
      ...reportData.findings.map(f => '• ' + f));
  }}

  lines.push('', '═══════════════════════════════════════════════',
    'DISCLAIMER: This report is AI-generated for',
    'educational purposes. Consult a qualified',
    'physician before making any medical decisions.',
    '═══════════════════════════════════════════════');

  const blob = new Blob([lines.join('\\n')], {{type:'text/plain'}});
  const url  = URL.createObjectURL(blob);
  const a    = Object.assign(document.createElement('a'), {{
    href: url, download: 'DrManjot_Report_' + Date.now() + '.txt'
  }});
  a.click();
  URL.revokeObjectURL(url);
  notify('📄 Medical report downloaded!');
  speakText("Your medical report has been downloaded. Please review it carefully and consult your physician in person.");
}}

// ═══════════════════════════════════════════════
//  NOTIFICATION
// ═══════════════════════════════════════════════
let notifTimer = null;
function notify(msg) {{
  const el = document.getElementById('notif');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(notifTimer);
  notifTimer = setTimeout(() => el.classList.remove('show'), 3500);
}}

// ═══════════════════════════════════════════════
//  KEYBOARD SHORTCUTS
// ═══════════════════════════════════════════════
document.addEventListener('keydown', e => {{
  if (e.code === 'Space' && e.target === document.body) {{
    e.preventDefault(); toggleMic();
  }}
  if (e.code === 'Escape') stopAll();
}});

// Resize canvas when window resizes
window.addEventListener('resize', () => {{
  const canvas = document.getElementById('oscCanvas');
  const dpr    = window.devicePixelRatio || 1;
  const rect   = canvas.getBoundingClientRect();
  canvas.width  = rect.width  * dpr;
  canvas.height = rect.height * dpr;
  oscCtx = canvas.getContext('2d');
  oscCtx.scale(dpr, dpr);
}});
</script>
</body>
</html>"""

    components.html(html_code, height=860, scrolling=False)

    # Tips bar below
    st.markdown("""
    <div style="background:rgba(79,172,254,0.04);border:1px solid rgba(79,172,254,0.1);
    border-radius:10px;padding:10px 18px;margin-top:8px;
    font-family:'Space Mono',monospace;font-size:0.68rem;color:rgba(140,170,210,0.55);">
    💡 <b>Shortcuts:</b> &nbsp;SPACE = toggle mic &nbsp;·&nbsp; ESC = stop &nbsp;·&nbsp;
    Requires Chrome/Edge for voice &nbsp;·&nbsp;
    Ollama must be running: <code>ollama serve</code> then <code>ollama pull llama3</code>
    </div>
    """, unsafe_allow_html=True)