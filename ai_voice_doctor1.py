"""
AI Voice Doctor - Dr. Manjot
Full-screen voice-only medical AI system with real-time speech recognition,
natural TTS, interrupt handling, waveform animations, subtitle display,
and downloadable medical reports.
"""

import streamlit as st
import streamlit.components.v1 as components
import os
import json
from datetime import datetime

def render_ai_doctor_tab():
    """Render the full AI Voice Doctor interface."""

    # Inject CSS to hide Streamlit chrome for full-screen feel
    st.markdown("""
    <style>
    /* Hide footer and menu for immersion */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }

    .voice-doctor-wrapper {
        position: relative;
        width: 100%;
        min-height: 90vh;
        background: #000;
        border-radius: 20px;
        overflow: hidden;
    }
    </style>
    """, unsafe_allow_html=True)

    # Get Gemini API key from environment
    gemini_api_key = os.getenv("GEMINI_API_KEY", "")

    # Full HTML/JS/CSS Voice Doctor App
    html_code = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dr. Manjot - AI Voice Doctor</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;600;700&family=Share+Tech+Mono&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

  :root {{
    --cyan: #00f5ff;
    --blue: #0066ff;
    --purple: #8b00ff;
    --green: #00ff88;
    --red: #ff3355;
    --gold: #ffd700;
    --bg: #000408;
    --panel: rgba(0, 20, 40, 0.85);
    --border: rgba(0, 245, 255, 0.2);
    --glow: 0 0 20px rgba(0, 245, 255, 0.4);
  }}

  body {{
    margin: 0;
    font-family: 'Rajdhani', sans-serif;
    background: var(--bg);
    color: #e0f7ff;
    overflow: hidden;
    height: 100vh;
    width: 100vw;
  }}

  /* ──────────────── BACKGROUND ──────────────── */
  .bg-layer {{
    position: fixed; inset: 0; z-index: 0;
    background:
      radial-gradient(ellipse 80% 60% at 50% 0%, rgba(0,102,255,0.15) 0%, transparent 70%),
      radial-gradient(ellipse 60% 80% at 100% 50%, rgba(139,0,255,0.1) 0%, transparent 60%),
      radial-gradient(ellipse 60% 80% at 0% 50%, rgba(0,245,255,0.08) 0%, transparent 60%),
      #000408;
  }}

  .grid-lines {{
    position: fixed; inset: 0; z-index: 0;
    background-image:
      linear-gradient(rgba(0,245,255,0.04) 1px, transparent 1px),
      linear-gradient(90deg, rgba(0,245,255,0.04) 1px, transparent 1px);
    background-size: 60px 60px;
    animation: gridPulse 8s ease-in-out infinite;
  }}
  @keyframes gridPulse {{
    0%,100% {{ opacity: 0.6; }}
    50% {{ opacity: 1; }}
  }}

  /* ──────────────── LAYOUT ──────────────── */
  .app {{
    position: relative; z-index: 1;
    display: grid;
    grid-template-rows: auto 1fr auto auto;
    height: 100vh;
    padding: 16px 20px 12px;
    gap: 10px;
    max-width: 1400px;
    margin: 0 auto;
  }}

  /* ──────────────── HEADER ──────────────── */
  .header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 20px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    backdrop-filter: blur(20px);
  }}
  .dr-identity {{
    display: flex; align-items: center; gap: 14px;
  }}
  .dr-avatar {{
    width: 54px; height: 54px;
    border-radius: 50%;
    border: 2px solid var(--cyan);
    box-shadow: 0 0 16px rgba(0,245,255,0.5);
    background: linear-gradient(135deg, #001a40, #003366);
    display: flex; align-items: center; justify-content: center;
    font-size: 24px;
    position: relative;
    overflow: hidden;
  }}
  .dr-avatar::after {{
    content: '';
    position: absolute; inset: 0;
    border-radius: 50%;
    background: conic-gradient(var(--cyan), var(--blue), var(--purple), var(--cyan));
    opacity: 0;
    animation: avatarGlow 2s ease-in-out infinite;
  }}
  @keyframes avatarGlow {{
    0%,100% {{ opacity: 0; transform: scale(1); }}
    50% {{ opacity: 0.3; transform: scale(1.05); }}
  }}
  .dr-info h1 {{
    font-family: 'Orbitron', monospace;
    font-size: 1.2rem; font-weight: 900;
    background: linear-gradient(90deg, var(--cyan), var(--blue));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    letter-spacing: 2px;
  }}
  .dr-info p {{
    font-size: 0.72rem; color: rgba(0,245,255,0.6);
    letter-spacing: 1.5px; text-transform: uppercase;
    font-family: 'Share Tech Mono', monospace;
  }}
  .status-bar {{
    display: flex; align-items: center; gap: 16px;
  }}
  .status-dot {{
    width: 10px; height: 10px; border-radius: 50%;
    background: var(--green);
    box-shadow: 0 0 8px var(--green);
    animation: statusBlink 2s ease-in-out infinite;
  }}
  @keyframes statusBlink {{
    0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }}
  }}
  .status-text {{
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.7rem; color: var(--green);
    letter-spacing: 1px;
  }}
  .session-info {{
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.65rem; color: rgba(0,245,255,0.4);
    text-align: right;
  }}

  /* ──────────────── MAIN AREA ──────────────── */
  .main-area {{
    display: grid;
    grid-template-columns: 1fr 340px;
    gap: 12px;
    min-height: 0;
  }}

  /* ──────────────── DOCTOR PANEL ──────────────── */
  .doctor-panel {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 16px;
    backdrop-filter: blur(20px);
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    position: relative; overflow: hidden;
    padding: 20px;
  }}

  /* Holographic scan line */
  .doctor-panel::before {{
    content: '';
    position: absolute; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--cyan), transparent);
    animation: scanLine 4s linear infinite;
    opacity: 0.5;
  }}
  @keyframes scanLine {{
    0% {{ top: -2px; }}
    100% {{ top: 100%; }}
  }}

  /* Doctor hologram figure */
  .doctor-hologram {{
    position: relative;
    width: 220px; height: 280px;
    display: flex; flex-direction: column;
    align-items: center; justify-content: flex-end;
  }}

  .doctor-body {{
    width: 130px; height: 200px;
    background: linear-gradient(160deg, rgba(0,245,255,0.08), rgba(0,102,255,0.12));
    border: 1px solid rgba(0,245,255,0.25);
    border-radius: 60px 60px 40px 40px;
    position: relative;
    display: flex; align-items: flex-start; justify-content: center;
    padding-top: 10px;
    box-shadow: inset 0 0 30px rgba(0,245,255,0.05), 0 0 40px rgba(0,245,255,0.1);
    animation: bodyFloat 4s ease-in-out infinite;
  }}
  @keyframes bodyFloat {{
    0%,100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-8px); }}
  }}

  .doctor-head {{
    width: 70px; height: 70px;
    border-radius: 50%;
    background: linear-gradient(135deg, rgba(0,245,255,0.15), rgba(0,102,255,0.2));
    border: 2px solid rgba(0,245,255,0.4);
    position: absolute;
    top: -35px;
    box-shadow: 0 0 20px rgba(0,245,255,0.3), 0 0 60px rgba(0,245,255,0.1);
    display: flex; align-items: center; justify-content: center;
    font-size: 28px;
    animation: headFloat 4s ease-in-out infinite;
  }}
  @keyframes headFloat {{
    0%,100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-8px); }}
  }}

  .stethoscope {{
    position: absolute;
    top: 40px; left: 50%;
    transform: translateX(-50%);
    font-size: 20px;
    opacity: 0.8;
    animation: stethFloat 4s ease-in-out infinite;
  }}
  @keyframes stethFloat {{
    0%,100% {{ transform: translateX(-50%) rotate(0deg); }}
    50% {{ transform: translateX(-50%) rotate(5deg) translateY(-4px); }}
  }}

  /* Orbit rings */
  .orbit-ring {{
    position: absolute;
    border-radius: 50%;
    border: 1px solid rgba(0,245,255,0.15);
    animation: orbit 8s linear infinite;
  }}
  .orbit-ring:nth-child(1) {{ width: 180px; height: 180px; top:50%; left:50%; transform:translate(-50%,-50%); animation-duration: 8s; }}
  .orbit-ring:nth-child(2) {{ width: 240px; height: 240px; top:50%; left:50%; transform:translate(-50%,-50%); animation-duration: 12s; animation-direction: reverse; }}
  .orbit-ring:nth-child(3) {{ width: 300px; height: 300px; top:50%; left:50%; transform:translate(-50%,-50%); animation-duration: 16s; border-color: rgba(139,0,255,0.1); }}

  @keyframes orbit {{
    from {{ transform: translate(-50%,-50%) rotate(0deg); }}
    to {{ transform: translate(-50%,-50%) rotate(360deg); }}
  }}

  .orbit-dot {{
    position: absolute;
    width: 6px; height: 6px;
    border-radius: 50%;
    background: var(--cyan);
    box-shadow: 0 0 8px var(--cyan);
    top: -3px; left: 50%;
    transform: translateX(-50%);
  }}

  /* Waveform */
  .waveform-container {{
    width: 100%; margin-top: 20px;
    display: flex; flex-direction: column; align-items: center; gap: 8px;
  }}
  .waveform {{
    display: flex; align-items: center; justify-content: center;
    gap: 3px; height: 60px; width: 100%;
  }}
  .wave-bar {{
    width: 4px; border-radius: 2px;
    background: linear-gradient(to top, var(--blue), var(--cyan));
    box-shadow: 0 0 6px rgba(0,245,255,0.4);
    transition: height 0.1s ease;
    height: 4px;
  }}
  .wave-bar.active {{
    animation: waveAnim 0.5s ease-in-out infinite;
  }}
  @keyframes waveAnim {{
    0%,100% {{ transform: scaleY(1); }}
    50% {{ transform: scaleY(3); }}
  }}

  .speaking-label {{
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.65rem;
    color: rgba(0,245,255,0.5);
    letter-spacing: 2px;
    text-transform: uppercase;
  }}

  /* Data particles floating around doctor */
  .data-particle {{
    position: absolute;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.55rem;
    color: rgba(0,245,255,0.3);
    animation: floatData 6s ease-in-out infinite;
    pointer-events: none;
  }}
  @keyframes floatData {{
    0% {{ transform: translateY(0) translateX(0); opacity: 0; }}
    20% {{ opacity: 1; }}
    80% {{ opacity: 1; }}
    100% {{ transform: translateY(-60px) translateX(20px); opacity: 0; }}
  }}

  /* ──────────────── RIGHT PANEL ──────────────── */
  .right-panel {{
    display: flex; flex-direction: column; gap: 10px;
  }}

  .analysis-panel {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    backdrop-filter: blur(20px);
    padding: 14px;
    flex: 1;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: rgba(0,245,255,0.3) transparent;
  }}

  .panel-title {{
    font-family: 'Orbitron', monospace;
    font-size: 0.65rem;
    color: var(--cyan);
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid var(--border);
  }}

  .vital-grid {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
    margin-bottom: 12px;
  }}
  .vital-card {{
    background: rgba(0,245,255,0.04);
    border: 1px solid rgba(0,245,255,0.12);
    border-radius: 8px;
    padding: 8px;
    text-align: center;
  }}
  .vital-card .v-label {{
    font-size: 0.6rem; color: rgba(0,245,255,0.5);
    text-transform: uppercase; letter-spacing: 1px;
    font-family: 'Share Tech Mono', monospace;
  }}
  .vital-card .v-value {{
    font-family: 'Orbitron', monospace;
    font-size: 1.1rem;
    color: var(--cyan);
    font-weight: 700;
  }}
  .vital-card .v-unit {{
    font-size: 0.55rem; color: rgba(0,245,255,0.4);
  }}

  .diagnosis-item {{
    display: flex; align-items: flex-start; gap: 8px;
    padding: 8px;
    background: rgba(0,245,255,0.03);
    border-radius: 8px;
    margin-bottom: 6px;
    border-left: 2px solid var(--cyan);
    font-size: 0.78rem;
    line-height: 1.4;
    animation: fadeIn 0.5s ease;
  }}
  @keyframes fadeIn {{ from {{ opacity:0; transform:translateX(-10px); }} to {{ opacity:1; transform:none; }} }}

  .diagnosis-icon {{ font-size: 14px; flex-shrink: 0; margin-top: 1px; }}

  .risk-bar-wrap {{
    margin-bottom: 10px;
  }}
  .risk-label {{
    display: flex; justify-content: space-between;
    font-size: 0.65rem; margin-bottom: 3px;
    font-family: 'Share Tech Mono', monospace;
  }}
  .risk-bar {{
    height: 6px; border-radius: 3px;
    background: rgba(255,255,255,0.08);
    overflow: hidden;
  }}
  .risk-fill {{
    height: 100%; border-radius: 3px;
    background: linear-gradient(90deg, var(--green), var(--cyan));
    transition: width 1s ease;
  }}
  .risk-fill.medium {{ background: linear-gradient(90deg, #ffaa00, #ff6600); }}
  .risk-fill.high {{ background: linear-gradient(90deg, var(--red), #ff6600); }}

  /* ──────────────── SUBTITLE AREA ──────────────── */
  .subtitle-area {{
    background: rgba(0,10,20,0.9);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 20px;
    min-height: 64px;
    position: relative;
    overflow: hidden;
  }}
  .subtitle-area::before {{
    content: '';
    position: absolute; left: 0; top: 0; bottom: 0;
    width: 3px;
    background: linear-gradient(to bottom, var(--cyan), var(--purple));
    border-radius: 2px;
  }}
  .subtitle-text {{
    font-family: 'Rajdhani', sans-serif;
    font-size: 1.05rem;
    font-weight: 600;
    color: #e8f8ff;
    line-height: 1.5;
    padding-left: 10px;
    min-height: 32px;
  }}
  .subtitle-speaker {{
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.6rem;
    color: var(--cyan);
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 4px;
    padding-left: 10px;
  }}
  .typing-cursor {{
    display: inline-block;
    width: 2px; height: 1em;
    background: var(--cyan);
    animation: blink 1s step-end infinite;
    vertical-align: text-bottom;
    margin-left: 2px;
  }}
  @keyframes blink {{ 0%,100%{{ opacity:1; }} 50%{{ opacity:0; }} }}

  /* ──────────────── CONTROLS ──────────────── */
  .controls {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    backdrop-filter: blur(20px);
    padding: 12px 20px;
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px;
  }}

  .ctrl-group {{
    display: flex; gap: 10px; align-items: center;
  }}

  .ctrl-btn {{
    display: flex; align-items: center; gap: 8px;
    padding: 10px 20px;
    border-radius: 10px;
    border: none; cursor: pointer;
    font-family: 'Rajdhani', sans-serif;
    font-weight: 700; font-size: 0.85rem;
    letter-spacing: 1px; text-transform: uppercase;
    transition: all 0.2s ease;
    position: relative; overflow: hidden;
  }}
  .ctrl-btn::after {{
    content: '';
    position: absolute; inset: 0;
    background: rgba(255,255,255,0.1);
    transform: translateX(-100%);
    transition: transform 0.3s ease;
  }}
  .ctrl-btn:hover::after {{ transform: translateX(0); }}

  .btn-mic {{
    background: linear-gradient(135deg, #003366, #0066ff);
    border: 1px solid rgba(0,102,255,0.4);
    color: #fff;
    box-shadow: 0 0 20px rgba(0,102,255,0.3);
  }}
  .btn-mic:hover {{ box-shadow: 0 0 30px rgba(0,102,255,0.6); transform: translateY(-1px); }}
  .btn-mic.recording {{
    background: linear-gradient(135deg, #330000, #ff3355);
    border-color: rgba(255,51,85,0.4);
    box-shadow: 0 0 20px rgba(255,51,85,0.5);
    animation: recPulse 1s ease-in-out infinite;
  }}
  @keyframes recPulse {{
    0%,100% {{ box-shadow: 0 0 20px rgba(255,51,85,0.5); }}
    50% {{ box-shadow: 0 0 40px rgba(255,51,85,0.9); }}
  }}

  .btn-stop {{
    background: rgba(255,51,85,0.1);
    border: 1px solid rgba(255,51,85,0.3);
    color: var(--red);
  }}
  .btn-stop:hover {{ background: rgba(255,51,85,0.2); box-shadow: 0 0 20px rgba(255,51,85,0.3); }}

  .btn-report {{
    background: linear-gradient(135deg, rgba(0,255,136,0.1), rgba(0,245,255,0.1));
    border: 1px solid rgba(0,255,136,0.3);
    color: var(--green);
  }}
  .btn-report:hover {{ background: rgba(0,255,136,0.2); box-shadow: 0 0 20px rgba(0,255,136,0.3); }}

  .btn-clear {{
    background: rgba(139,0,255,0.1);
    border: 1px solid rgba(139,0,255,0.3);
    color: #c084fc;
  }}
  .btn-clear:hover {{ background: rgba(139,0,255,0.2); }}

  .mic-pulse-ring {{
    position: absolute;
    width: 14px; height: 14px;
    border-radius: 50%;
    border: 2px solid var(--red);
    animation: ringExpand 1s ease-out infinite;
    top: 50%; left: 20px; transform: translateY(-50%);
    display: none;
  }}
  .recording .mic-pulse-ring {{ display: block; }}
  @keyframes ringExpand {{
    0% {{ transform: translateY(-50%) scale(1); opacity: 1; }}
    100% {{ transform: translateY(-50%) scale(2.5); opacity: 0; }}
  }}

  /* Timer */
  .session-timer {{
    font-family: 'Orbitron', monospace;
    font-size: 1rem;
    color: var(--cyan);
    letter-spacing: 3px;
  }}

  /* ──────────────── NOTIFICATIONS ──────────────── */
  .notification {{
    position: fixed; top: 20px; right: 20px; z-index: 9999;
    background: rgba(0,20,40,0.95);
    border: 1px solid var(--cyan);
    border-radius: 10px;
    padding: 12px 18px;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.75rem;
    color: var(--cyan);
    box-shadow: 0 0 20px rgba(0,245,255,0.2);
    transform: translateX(120%);
    transition: transform 0.4s cubic-bezier(0.34,1.56,0.64,1);
    max-width: 300px;
  }}
  .notification.show {{ transform: translateX(0); }}

  /* Scrollbar */
  ::-webkit-scrollbar {{ width: 4px; }}
  ::-webkit-scrollbar-track {{ background: transparent; }}
  ::-webkit-scrollbar-thumb {{ background: rgba(0,245,255,0.3); border-radius: 2px; }}

  /* Loading spinner */
  .thinking-dots span {{
    display: inline-block;
    width: 6px; height: 6px; border-radius: 50%;
    background: var(--cyan);
    margin: 0 2px;
    animation: thinkDot 1.2s ease-in-out infinite;
  }}
  .thinking-dots span:nth-child(2) {{ animation-delay: 0.2s; }}
  .thinking-dots span:nth-child(3) {{ animation-delay: 0.4s; }}
  @keyframes thinkDot {{
    0%,100% {{ transform: translateY(0); opacity: 0.3; }}
    50% {{ transform: translateY(-6px); opacity: 1; }}
  }}
</style>
</head>
<body>

<div class="bg-layer"></div>
<div class="grid-lines"></div>

<div class="app">

  <!-- HEADER -->
  <div class="header">
    <div class="dr-identity">
      <div class="dr-avatar">🩺</div>
      <div class="dr-info">
        <h1>DR. MANJOT</h1>
        <p>AI Medical Intelligence System · v3.0</p>
      </div>
    </div>
    <div class="status-bar">
      <div class="status-dot" id="statusDot"></div>
      <div class="status-text" id="statusText">SYSTEM READY</div>
    </div>
    <div class="session-info">
      <div id="sessionDate">–</div>
      <div id="sessionTimer" class="session-timer">00:00</div>
    </div>
  </div>

  <!-- MAIN AREA -->
  <div class="main-area">

    <!-- DOCTOR PANEL -->
    <div class="doctor-panel">
      <div class="orbit-ring"><div class="orbit-dot"></div></div>
      <div class="orbit-ring"><div class="orbit-dot"></div></div>
      <div class="orbit-ring"><div class="orbit-dot"></div></div>

      <!-- Floating data particles -->
      <div class="data-particle" style="top:20%;left:8%;animation-delay:0s">BP: 120/80</div>
      <div class="data-particle" style="top:40%;left:5%;animation-delay:1.5s">HR: 72bpm</div>
      <div class="data-particle" style="top:60%;left:7%;animation-delay:3s">SpO2: 98%</div>
      <div class="data-particle" style="top:25%;right:8%;animation-delay:0.8s">CBC ✓</div>
      <div class="data-particle" style="top:50%;right:6%;animation-delay:2.2s">LFT ✓</div>
      <div class="data-particle" style="top:70%;right:8%;animation-delay:1s">ECG ✓</div>

      <div class="doctor-hologram">
        <div class="doctor-body">
          <div class="doctor-head">👨‍⚕️</div>
          <div class="stethoscope">🩺</div>
        </div>
      </div>

      <div class="waveform-container">
        <div class="waveform" id="waveform">
          <!-- bars injected by JS -->
        </div>
        <div class="speaking-label" id="waveLabel">STANDBY</div>
      </div>
    </div>

    <!-- RIGHT PANEL -->
    <div class="right-panel">
      <div class="analysis-panel">
        <div class="panel-title">📊 Real-Time Analysis</div>

        <div class="vital-grid">
          <div class="vital-card">
            <div class="v-label">Risk Level</div>
            <div class="v-value" id="vRisk">–</div>
            <div class="v-unit">assessment</div>
          </div>
          <div class="vital-card">
            <div class="v-label">Confidence</div>
            <div class="v-value" id="vConf">–</div>
            <div class="v-unit">percent</div>
          </div>
          <div class="vital-card">
            <div class="v-label">Symptoms</div>
            <div class="v-value" id="vSymp">0</div>
            <div class="v-unit">detected</div>
          </div>
          <div class="vital-card">
            <div class="v-label">Exchanges</div>
            <div class="v-value" id="vExch">0</div>
            <div class="v-unit">turns</div>
          </div>
        </div>

        <div class="panel-title" style="margin-top:6px">🔬 Findings</div>
        <div id="diagnosisList" style="min-height:60px;">
          <div style="color:rgba(0,245,255,0.3);font-size:0.72rem;font-family:'Share Tech Mono',monospace;padding:8px;">
            Awaiting consultation...
          </div>
        </div>

        <div class="panel-title" style="margin-top:6px">⚠️ Risk Indicators</div>
        <div id="riskBars">
          <div style="color:rgba(0,245,255,0.3);font-size:0.72rem;font-family:'Share Tech Mono',monospace;padding:8px;">
            No data yet
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- SUBTITLE AREA -->
  <div class="subtitle-area">
    <div class="subtitle-speaker" id="speakerLabel">DR. MANJOT</div>
    <div class="subtitle-text" id="subtitleText">
      Hello! I am Dr. Manjot, your AI Medical Consultant. Press the microphone button and describe your symptoms. I will analyse them and provide complete medical guidance including medications, tests, precautions and risk assessment.<span class="typing-cursor"></span>
    </div>
  </div>

  <!-- CONTROLS -->
  <div class="controls">
    <div class="ctrl-group">
      <button class="ctrl-btn btn-mic" id="micBtn" onclick="toggleMic()">
        <span id="micIcon">🎤</span>
        <span id="micLabel">SPEAK</span>
        <div class="mic-pulse-ring"></div>
      </button>
      <button class="ctrl-btn btn-stop" onclick="stopAll()">⏹ STOP</button>
    </div>

    <div class="session-timer" id="mainTimer">00:00</div>

    <div class="ctrl-group">
      <button class="ctrl-btn btn-report" onclick="downloadReport()">📄 REPORT</button>
      <button class="ctrl-btn btn-clear" onclick="clearSession()">🗑 CLEAR</button>
    </div>
  </div>
</div>

<!-- Notification -->
<div class="notification" id="notification"></div>

<script>
// ─────────────────────────────────────────────
//  GLOBALS
// ─────────────────────────────────────────────
const GEMINI_API_KEY = "{gemini_api_key}";
const GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=" + GEMINI_API_KEY;

let isRecording = false;
let isSpeaking = false;
let recognition = null;
let currentUtterance = null;
let sessionStartTime = Date.now();
let timerInterval = null;
let exchangeCount = 0;
let symptomCount = 0;
let conversationHistory = [];
let sessionReport = {{
  date: new Date().toLocaleString(),
  exchanges: [],
  findings: [],
  riskLevel: "Unknown",
  recommendations: []
}};

// ─────────────────────────────────────────────
//  INIT
// ─────────────────────────────────────────────
window.onload = function() {{
  buildWaveform();
  startTimer();
  document.getElementById("sessionDate").textContent = new Date().toLocaleDateString("en-IN", {{
    weekday: "short", day: "numeric", month: "short", year: "numeric"
  }});
  // Greet
  setTimeout(() => {{
    speakText("Hello! I am Doctor Manjot, your AI Medical Consultant. Please press the microphone and tell me your symptoms. I will provide complete medical guidance.");
  }}, 800);
}};

// ─────────────────────────────────────────────
//  WAVEFORM
// ─────────────────────────────────────────────
function buildWaveform() {{
  const wf = document.getElementById("waveform");
  wf.innerHTML = "";
  for (let i = 0; i < 48; i++) {{
    const bar = document.createElement("div");
    bar.className = "wave-bar";
    bar.id = "wb" + i;
    wf.appendChild(bar);
  }}
}}

function animateWaveform(active) {{
  const bars = document.querySelectorAll(".wave-bar");
  if (active) {{
    document.getElementById("waveLabel").textContent = isSpeaking ? "DR. MANJOT SPEAKING" : "LISTENING...";
    bars.forEach((b, i) => {{
      b.style.animation = "";
      const h = Math.random() * 40 + 6;
      b.style.height = h + "px";
      b.style.animationDelay = (i * 0.04) + "s";
    }});
    waveInterval = setInterval(() => {{
      bars.forEach(b => {{
        const h = Math.random() * 44 + 4;
        b.style.height = h + "px";
      }});
    }}, 120);
  }} else {{
    if (window.waveInterval) clearInterval(window.waveInterval);
    bars.forEach(b => {{ b.style.height = "4px"; }});
    document.getElementById("waveLabel").textContent = "STANDBY";
  }}
}}

// ─────────────────────────────────────────────
//  TIMER
// ─────────────────────────────────────────────
function startTimer() {{
  timerInterval = setInterval(() => {{
    const elapsed = Math.floor((Date.now() - sessionStartTime) / 1000);
    const m = String(Math.floor(elapsed / 60)).padStart(2, "0");
    const s = String(elapsed % 60).padStart(2, "0");
    document.getElementById("mainTimer").textContent = m + ":" + s;
    document.getElementById("sessionTimer").textContent = m + ":" + s;
  }}, 1000);
}}

// ─────────────────────────────────────────────
//  SUBTITLE
// ─────────────────────────────────────────────
function setSubtitle(text, speaker = "DR. MANJOT") {{
  document.getElementById("speakerLabel").textContent = speaker;
  const el = document.getElementById("subtitleText");
  el.innerHTML = "";
  let i = 0;
  function typeChar() {{
    if (i < text.length) {{
      el.innerHTML = text.slice(0, ++i) + '<span class="typing-cursor"></span>';
      setTimeout(typeChar, 18);
    }} else {{
      el.innerHTML = text + '<span class="typing-cursor"></span>';
    }}
  }}
  typeChar();
}}

// ─────────────────────────────────────────────
//  TTS — Web Speech API
// ─────────────────────────────────────────────
function speakText(text) {{
  if (!('speechSynthesis' in window)) {{
    setSubtitle(text);
    return;
  }}
  stopSpeaking();
  isSpeaking = true;
  setStatus("DR. MANJOT SPEAKING", "cyan");
  animateWaveform(true);
  setSubtitle(text, "DR. MANJOT");

  // Chunk for smoother playback
  const chunks = chunkText(text);
  let idx = 0;

  function speakChunk() {{
    if (idx >= chunks.length || !isSpeaking) {{
      isSpeaking = false;
      animateWaveform(false);
      setStatus("READY", "green");
      return;
    }}
    const utt = new SpeechSynthesisUtterance(chunks[idx]);
    utt.rate = 0.92;
    utt.pitch = 0.95;
    utt.volume = 1;
    // Pick best voice
    const voices = window.speechSynthesis.getVoices();
    const preferred = voices.find(v =>
      v.name.toLowerCase().includes("daniel") ||
      v.name.toLowerCase().includes("alex") ||
      v.name.toLowerCase().includes("david") ||
      v.name.toLowerCase().includes("google uk") ||
      (v.lang === "en-IN" || v.lang === "en-GB" || v.lang === "en-US")
    );
    if (preferred) utt.voice = preferred;
    utt.onend = () => {{ idx++; speakChunk(); }};
    utt.onerror = () => {{ idx++; speakChunk(); }};
    currentUtterance = utt;
    window.speechSynthesis.speak(utt);
  }}
  speakChunk();
}}

function chunkText(text) {{
  // Split on sentence boundaries
  return text.match(/[^.!?]+[.!?]+/g) || [text];
}}

function stopSpeaking() {{
  isSpeaking = false;
  if (window.speechSynthesis) window.speechSynthesis.cancel();
  animateWaveform(false);
}}

// ─────────────────────────────────────────────
//  STT — Web Speech Recognition
// ─────────────────────────────────────────────
function toggleMic() {{
  if (isRecording) {{
    stopMic();
  }} else {{
    startMic();
  }}
}}

function startMic() {{
  if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {{
    showNotification("⚠️ Browser doesn't support speech recognition. Use Chrome.");
    return;
  }}
  stopSpeaking(); // interrupt doctor if speaking

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SR();
  recognition.lang = "en-IN";
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  recognition.onstart = () => {{
    isRecording = true;
    setMicState(true);
    setStatus("LISTENING...", "red");
    animateWaveform(true);
    setSubtitle("Listening... Please speak clearly.", "YOU");
  }};

  recognition.onresult = (e) => {{
    let interim = "", final = "";
    for (let r of e.results) {{
      if (r.isFinal) final += r[0].transcript;
      else interim += r[0].transcript;
    }}
    setSubtitle((final || interim), "YOU");
    if (final) processUserInput(final.trim());
  }};

  recognition.onerror = (e) => {{
    stopMic();
    if (e.error !== "no-speech") {{
      showNotification("Mic error: " + e.error);
    }}
  }};

  recognition.onend = () => {{
    stopMic();
  }};

  recognition.start();
}}

function stopMic() {{
  isRecording = false;
  setMicState(false);
  if (recognition) {{ try {{ recognition.stop(); }} catch(e) {{}} }}
  animateWaveform(false);
}}

function setMicState(active) {{
  const btn = document.getElementById("micBtn");
  document.getElementById("micIcon").textContent = active ? "🔴" : "🎤";
  document.getElementById("micLabel").textContent = active ? "LISTENING" : "SPEAK";
  if (active) btn.classList.add("recording");
  else btn.classList.remove("recording");
}}

// ─────────────────────────────────────────────
//  AI — Gemini API
// ─────────────────────────────────────────────
const SYSTEM_PROMPT = `You are Dr. Manjot, a highly experienced and empathetic senior physician with 30 years of clinical experience. You are consulting a patient via voice interface.

CRITICAL RULES:
- Speak naturally and warmly like a real doctor in a clinic
- Ask one focused question at a time to gather information
- After gathering symptoms, provide:
  1. Possible diagnosis with confidence percentage
  2. Recommended lab tests (with why each is needed)
  3. Medications (generic names, dosage, duration)
  4. Precautions and lifestyle advice
  5. Risk level: LOW / MEDIUM / HIGH
  6. When to see a specialist urgently
- Keep responses conversational, warm, and clear
- Do not use bullet points in speech — speak in flowing sentences
- Always add empathy phrases naturally
- Never refuse to answer medical questions — give educational guidance
- Know ALL medical knowledge: internal medicine, surgery, pediatrics, cardiology, neurology, orthopedics, dermatology, gynecology, psychiatry, pharmacology, lab values, imaging
- After full analysis, end with: "I have completed my analysis. Would you like me to prepare your medical report?"
- Always mention: this is AI guidance, please consult in person for serious conditions.
- Keep responses under 120 words per turn for natural conversation flow.

ANALYSIS FORMAT — after gathering symptoms, include in your response (as JSON comment at end for parsing):
<!--ANALYSIS:
risk:LOW|MEDIUM|HIGH
confidence:0-100
symptoms:comma,separated,list
findings:finding1|finding2|finding3
risks:condition:percent|condition:percent
-->`;

async function processUserInput(text) {{
  if (!text || text.length < 2) return;

  exchangeCount++;
  document.getElementById("vExch").textContent = exchangeCount;

  conversationHistory.push({{ role: "user", parts: [{{ text }}] }});
  sessionReport.exchanges.push({{ role: "Patient", text, time: new Date().toLocaleTimeString() }});

  // Show thinking
  setStatus("DR. MANJOT THINKING...", "purple");
  setSubtitle("Analysing your symptoms...", "DR. MANJOT");
  animateWaveform(true);

  // Build messages for Gemini
  const messages = [
    {{ role: "user", parts: [{{ text: SYSTEM_PROMPT }}] }},
    {{ role: "model", parts: [{{ text: "Understood. I am Dr. Manjot, ready to consult." }}] }},
    ...conversationHistory
  ];

  try {{
    const resp = await fetch(GEMINI_URL, {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{
        contents: messages,
        generationConfig: {{
          temperature: 0.7,
          maxOutputTokens: 512,
          topP: 0.9
        }}
      }})
    }});

    if (!resp.ok) throw new Error("API error " + resp.status);
    const data = await resp.json();
    let reply = data.candidates?.[0]?.content?.parts?.[0]?.text || "I apologise, let me reconsider. Please repeat your symptoms.";

    // Parse hidden analysis block
    parseAnalysis(reply);

    // Clean for speech (remove the JSON comment)
    const cleanReply = reply.replace(/<!--ANALYSIS:[\s\S]*?-->/g, "").trim();

    conversationHistory.push({{ role: "model", parts: [{{ text: cleanReply }}] }});
    sessionReport.exchanges.push({{ role: "Dr. Manjot", text: cleanReply, time: new Date().toLocaleTimeString() }});

    speakText(cleanReply);

  }} catch(err) {{
    console.error(err);
    const fallback = "I'm having a connectivity issue. Please check your internet connection and try again.";
    speakText(fallback);
  }}
}}

// ─────────────────────────────────────────────
//  ANALYSIS PARSING
// ─────────────────────────────────────────────
function parseAnalysis(text) {{
  const match = text.match(/<!--ANALYSIS:([\s\S]*?)-->/);
  if (!match) return;

  const block = match[1].trim();
  const lines = {{}};
  block.split("\\n").forEach(line => {{
    const [k, v] = line.split(":").map(s => s.trim());
    if (k && v) lines[k] = v;
  }});

  if (lines.risk) {{
    document.getElementById("vRisk").textContent = lines.risk;
    document.getElementById("vRisk").style.color =
      lines.risk === "HIGH" ? "var(--red)" :
      lines.risk === "MEDIUM" ? "#ffaa00" : "var(--green)";
    sessionReport.riskLevel = lines.risk;
  }}
  if (lines.confidence) {{
    document.getElementById("vConf").textContent = lines.confidence + "%";
  }}
  if (lines.symptoms) {{
    const syms = lines.symptoms.split(",").filter(Boolean);
    symptomCount = syms.length;
    document.getElementById("vSymp").textContent = symptomCount;
  }}
  if (lines.findings) {{
    const items = lines.findings.split("|").filter(Boolean);
    const list = document.getElementById("diagnosisList");
    list.innerHTML = "";
    items.forEach(item => {{
      const div = document.createElement("div");
      div.className = "diagnosis-item";
      div.innerHTML = `<span class="diagnosis-icon">🔬</span><span>${{item.trim()}}</span>`;
      list.appendChild(div);
    }});
    sessionReport.findings = items;
  }}
  if (lines.risks) {{
    const riskItems = lines.risks.split("|").filter(Boolean);
    const rb = document.getElementById("riskBars");
    rb.innerHTML = "";
    riskItems.forEach(item => {{
      const parts = item.split(":");
      if (parts.length < 2) return;
      const label = parts[0].trim();
      const pct = parseInt(parts[1]) || 0;
      const cls = pct >= 70 ? "high" : pct >= 40 ? "medium" : "";
      rb.innerHTML += `
        <div class="risk-bar-wrap">
          <div class="risk-label">
            <span>${{label}}</span>
            <span style="color:${{cls==="high"?"var(--red)":cls==="medium"?"#ffaa00":"var(--green)"}}">
              ${{pct}}%
            </span>
          </div>
          <div class="risk-bar">
            <div class="risk-fill ${{cls}}" style="width:${{pct}}%"></div>
          </div>
        </div>`;
    }});
  }}
}}

// ─────────────────────────────────────────────
//  STATUS
// ─────────────────────────────────────────────
function setStatus(text, color) {{
  const dot = document.getElementById("statusDot");
  const txt = document.getElementById("statusText");
  txt.textContent = text;
  const colors = {{
    green: "#00ff88", cyan: "#00f5ff", red: "#ff3355", purple: "#c084fc"
  }};
  const c = colors[color] || "#00f5ff";
  dot.style.background = c;
  dot.style.boxShadow = `0 0 8px ${{c}}`;
  txt.style.color = c;
}}

// ─────────────────────────────────────────────
//  CONTROLS
// ─────────────────────────────────────────────
function stopAll() {{
  stopMic();
  stopSpeaking();
  setStatus("STOPPED", "red");
  showNotification("⏹ Consultation paused");
}}

function clearSession() {{
  stopAll();
  conversationHistory = [];
  exchangeCount = 0; symptomCount = 0;
  document.getElementById("vExch").textContent = "0";
  document.getElementById("vSymp").textContent = "0";
  document.getElementById("vRisk").textContent = "–";
  document.getElementById("vConf").textContent = "–";
  document.getElementById("diagnosisList").innerHTML = '<div style="color:rgba(0,245,255,0.3);font-size:0.72rem;font-family:Share Tech Mono,monospace;padding:8px;">Awaiting consultation...</div>';
  document.getElementById("riskBars").innerHTML = '<div style="color:rgba(0,245,255,0.3);font-size:0.72rem;font-family:Share Tech Mono,monospace;padding:8px;">No data yet</div>';
  sessionReport = {{ date: new Date().toLocaleString(), exchanges: [], findings: [], riskLevel: "Unknown", recommendations: [] }};
  sessionStartTime = Date.now();
  setTimeout(() => speakText("Session cleared. Ready for a new consultation. Please describe your symptoms."), 300);
}}

// ─────────────────────────────────────────────
//  REPORT DOWNLOAD
// ─────────────────────────────────────────────
function downloadReport() {{
  if (sessionReport.exchanges.length === 0) {{
    showNotification("⚠️ No consultation data to export yet.");
    return;
  }}

  const lines = [];
  lines.push("════════════════════════════════════════════════");
  lines.push("         DR. MANJOT AI MEDICAL REPORT");
  lines.push("      AI Medical Intelligence System v3.0");
  lines.push("════════════════════════════════════════════════");
  lines.push("");
  lines.push("DATE & TIME : " + sessionReport.date);
  lines.push("RISK LEVEL  : " + sessionReport.riskLevel);
  lines.push("EXCHANGES   : " + exchangeCount);
  lines.push("SYMPTOMS    : " + symptomCount + " detected");
  lines.push("");
  lines.push("────────────────────────────────────────────────");
  lines.push("                 CONSULTATION LOG");
  lines.push("────────────────────────────────────────────────");
  sessionReport.exchanges.forEach(ex => {{
    lines.push("");
    lines.push("[" + ex.time + "] " + ex.role.toUpperCase());
    lines.push(ex.text);
  }});

  if (sessionReport.findings.length > 0) {{
    lines.push("");
    lines.push("────────────────────────────────────────────────");
    lines.push("                CLINICAL FINDINGS");
    lines.push("────────────────────────────────────────────────");
    sessionReport.findings.forEach(f => lines.push("• " + f));
  }}

  lines.push("");
  lines.push("════════════════════════════════════════════════");
  lines.push("DISCLAIMER: This report is generated by AI for");
  lines.push("educational purposes only. Please consult a");
  lines.push("qualified physician for medical decisions.");
  lines.push("════════════════════════════════════════════════");

  const content = lines.join("\\n");
  const blob = new Blob([content], {{ type: "text/plain" }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "DrManjot_MedicalReport_" + Date.now() + ".txt";
  a.click();
  URL.revokeObjectURL(url);
  showNotification("📄 Report downloaded successfully!");
  speakText("Your medical report has been downloaded. Please review it and consult a physician in person.");
}}

// ─────────────────────────────────────────────
//  NOTIFICATION
// ─────────────────────────────────────────────
function showNotification(msg) {{
  const n = document.getElementById("notification");
  n.textContent = msg;
  n.classList.add("show");
  setTimeout(() => n.classList.remove("show"), 3500);
}}

// Load voices early
if ('speechSynthesis' in window) {{
  window.speechSynthesis.getVoices();
  window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
}}

// Interrupt: if user speaks while doctor talks, stop doctor
document.addEventListener("keydown", (e) => {{
  if (e.code === "Space") {{ e.preventDefault(); toggleMic(); }}
  if (e.code === "Escape") stopAll();
}});
</script>
</body>
</html>
"""

    # Render the full HTML component
    components.html(html_code, height=820, scrolling=False)

    # Download helper note
    st.markdown("""
    <div style="background:rgba(0,245,255,0.05);border:1px solid rgba(0,245,255,0.15);
    border-radius:10px;padding:10px 16px;margin-top:8px;
    font-family:monospace;font-size:0.72rem;color:rgba(0,245,255,0.5);">
    💡 <b>Tips:</b> Press <kbd>SPACE</kbd> to toggle mic · <kbd>ESC</kbd> to stop · 
    Speak naturally — Dr. Manjot will interrupt if needed · Requires Chrome for best voice experience
    </div>
    """, unsafe_allow_html=True)