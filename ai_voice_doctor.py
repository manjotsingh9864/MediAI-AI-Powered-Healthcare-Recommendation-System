"""
╔══════════════════════════════════════════════════════════════════╗
║         DR. MANJOT — ULTRA-PREMIUM AI VOICE DOCTOR v6.0         ║
║                                                                  ║
║  • Perfect viseme-based lip sync (10 mouth shapes per phoneme)  ║
║  • Photorealistic animated SVG doctor face                      ║
║  • Live EKG heartbeat line on stage                             ║
║  • Oscilloscope waveform (canvas, organic)                      ║
║  • Real-time subtitles with word-highlight                      ║
║  • Ollama local AI — model switcher UI                          ║
║  • Beautiful downloadable medical PDF/TXT report                ║
║  • Eye tracking (pupils follow mouse)                           ║
║  • Breathing chest animation                                    ║
║  • Natural random eye blinks                                    ║
║  • Session history log                                          ║
║  • Interrupt doctor speech by speaking                          ║
║  • ★ NEW: Symptom tags live in dashboard                        ║
║  • ★ NEW: Medicines & tests shown in Analysis panel            ║
║  • ★ NEW: Smart resume — Dr. recap + adaptive follow-up         ║
╚══════════════════════════════════════════════════════════════════╝

Usage in app.py:
    from ai_voice_doctor import render_ai_doctor_tab
    render_ai_doctor_tab()          # uses llama3.1:8b by default
    render_ai_doctor_tab(ollama_model="meditron:7b")
"""

import streamlit as st
import streamlit.components.v1 as components
import requests

# ── Models catalogue ─────────────────────────────────────────────────────────
MODELS = [
    dict(id="llama3:latest",  label="LLaMA 3.1 · 8B",   tag="⭐ BEST",     color="#4facfe",
         desc="Fastest + smartest on 16 GB RAM",          ram="~5 GB",  pull="ollama pull llama3.1:8b"),
    dict(id="meditron:7b",  label="Meditron · 7B",      tag="🏥 MEDICAL", color="#34d399",
         desc="Trained on PubMed + medical guidelines",   ram="~5 GB",  pull="ollama pull meditron:7b"),
    dict(id="medllama2",    label="MedLLaMA 2",          tag="💊 MEDICAL", color="#a78bfa",
         desc="Fine-tuned on MedQA clinical dataset",     ram="~4 GB",  pull="ollama pull medllama2"),
    dict(id="mistral",      label="Mistral · 7B",        tag="🔬 REASON",  color="#fbbf24",
         desc="Strong reasoning & instruction-following", ram="~5 GB",  pull="ollama pull mistral"),
    dict(id="phi3:mini",    label="Phi-3 Mini · 3.8B",   tag="⚡ FAST",    color="#fb923c",
         desc="Smallest — good for low RAM machines",     ram="~2.5 GB",pull="ollama pull phi3:mini"),
]


def _check_installed(host: str) -> set:
    try:
        r = requests.get(f"{host}/api/tags", timeout=3)
        if r.ok:
            tags = {m.get("name", "") for m in r.json().get("models", [])}
            tags |= {n.split(":")[0] for n in tags}
            return tags
    except Exception:
        pass
    return set()


def render_ai_doctor_tab(
    ollama_model: str = "llama3:latest",
    ollama_host:  str = "http://localhost:11434",
):
    # ── session state ─────────────────────────────────────────────────────────
    if "dmj_model" not in st.session_state:
        st.session_state["dmj_model"] = ollama_model

    # ── global CSS ────────────────────────────────────────────────────────────
    st.markdown("""
    <style>
    #MainMenu,footer,[data-testid="stToolbar"]{visibility:hidden}
    .block-container{padding:0!important}
    .stButton>button{
        background:linear-gradient(135deg,#1e3a8a,#7c3aed)!important;
        color:#fff!important;border:none!important;border-radius:9px!important;
        font-weight:600!important;letter-spacing:.4px!important;
        box-shadow:0 2px 12px rgba(124,58,237,.25)!important;
        transition:all .2s!important;
    }
    .stButton>button:hover{
        background:linear-gradient(135deg,#2563eb,#9333ea)!important;
        transform:translateY(-1px)!important;
        box-shadow:0 4px 20px rgba(124,58,237,.4)!important;
    }
    .stButton>button:disabled{
        background:rgba(79,172,254,.15)!important;
        color:rgba(79,172,254,.6)!important;
        border:1px solid rgba(79,172,254,.2)!important;
    }
    </style>""", unsafe_allow_html=True)

    # ── model switcher ────────────────────────────────────────────────────────
    installed = _check_installed(ollama_host)
    cur       = st.session_state["dmj_model"]

    st.markdown("""
    <style>
    .msw{background:linear-gradient(135deg,rgba(10,16,36,.98),rgba(16,24,52,.97));
         border:1px solid rgba(79,172,254,.15);border-radius:18px;
         padding:18px 20px 14px;margin-bottom:10px}
    .msw-title{font-family:'Space Mono',monospace;font-size:.62rem;
               letter-spacing:2.5px;text-transform:uppercase;
               color:rgba(79,172,254,.7);margin-bottom:14px;display:flex;
               align-items:center;gap:8px}
    .mc{background:rgba(79,172,254,.04);border:1.5px solid rgba(79,172,254,.1);
        border-radius:13px;padding:12px 13px;text-align:left;position:relative;
        transition:all .2s;height:100%}
    .mc.act{border-color:rgba(79,172,254,.5);background:rgba(79,172,254,.09);
            box-shadow:0 0 20px rgba(79,172,254,.14)}
    .mc-tag{font-size:.57rem;font-weight:700;letter-spacing:.8px;
            padding:2px 9px;border-radius:20px;display:inline-block;margin-bottom:7px}
    .mc-name{font-size:.88rem;font-weight:700;color:#e8f2ff;margin-bottom:4px}
    .mc-desc{font-size:.65rem;color:rgba(140,170,210,.65);line-height:1.4}
    .mc-ram{font-size:.58rem;color:rgba(79,172,254,.45);margin-top:5px;font-family:monospace}
    .mc-dot{position:absolute;top:10px;right:10px;width:7px;height:7px;
            border-radius:50%}
    .mc-dot.ok{background:#34d399;box-shadow:0 0 6px #34d399}
    .mc-dot.no{background:#334155}
    .mc-pull{font-size:.58rem;color:#fbbf24;font-family:monospace;
             background:rgba(251,191,36,.08);border-radius:5px;
             padding:2px 7px;margin-top:5px;display:inline-block}
    </style>""", unsafe_allow_html=True)

    st.markdown('<div class="msw"><div class="msw-title">🧠 AI Brain — Select Medical Model</div>', unsafe_allow_html=True)
    cols = st.columns(len(MODELS))
    for i, m in enumerate(MODELS):
        ok  = m["id"] in installed or m["id"].split(":")[0] in installed
        act = cur == m["id"]
        with cols[i]:
            r,g,b = int(m["color"][1:3],16), int(m["color"][3:5],16), int(m["color"][5:7],16)
            st.markdown(f"""
            <div class="mc {'act' if act else ''}">
              <div class="mc-dot {'ok' if ok else 'no'}"></div>
              <div class="mc-tag" style="background:rgba({r},{g},{b},.15);color:{m['color']}">{m['tag']}</div>
              <div class="mc-name">{m['label']}</div>
              <div class="mc-desc">{m['desc']}</div>
              <div class="mc-ram">RAM: {m['ram']}</div>
              {'<div class="mc-pull">↓ '+m['pull']+'</div>' if not ok else ''}
            </div>""", unsafe_allow_html=True)
            if st.button("✓ Active" if act else f"Select", key=f"ms_{m['id']}", disabled=act, use_container_width=True):
                st.session_state["dmj_model"] = m["id"]
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    if not installed:
        st.warning("⚠️ **Ollama not running.** Open terminal → `ollama serve` then `ollama pull llama3.1:8b`", icon="🔌")

    active_m = st.session_state["dmj_model"]
    ai = next((m for m in MODELS if m["id"] == active_m), MODELS[0])
    ok_str = "✅ Installed" if (active_m in installed or active_m.split(":")[0] in installed) else f"❌ Run: `{ai['pull']}`"
    st.markdown(
        f"<div style='background:rgba(79,172,254,.06);border:1px solid rgba(79,172,254,.18);"
        f"border-radius:10px;padding:7px 16px;margin-bottom:8px;font-size:.75rem;"
        f"font-family:monospace;color:rgba(140,170,210,.8);'>"
        f"🧠 <b style='color:#4facfe'>{active_m}</b> &nbsp;·&nbsp; {ok_str} &nbsp;·&nbsp; RAM {ai['ram']}"
        f"</div>", unsafe_allow_html=True)

    # ── MAIN HTML COMPONENT ───────────────────────────────────────────────────
    HTML = _build_html(active_m, ollama_host)
    components.html(HTML, height=900, scrolling=False)

    st.markdown(
        f"<div style='background:rgba(79,172,254,.03);border:1px solid rgba(79,172,254,.08);"
        f"border-radius:10px;padding:8px 16px;margin-top:7px;"
        f"font-family:monospace;font-size:.64rem;color:rgba(140,170,210,.5);'>"
        f"💡 <b>SPACE</b>=mic &nbsp;·&nbsp; <b>ESC</b>=stop &nbsp;·&nbsp; "
        f"Chrome/Edge required &nbsp;·&nbsp; Model: <b style='color:#4facfe'>{active_m}</b>"
        f"</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
def _build_html(model: str, host: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Mono:wght@400;700&family=Playfair+Display:ital,wght@0,600;1,400&display=swap" rel="stylesheet">
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
:root{{
  --bg:#050810;--card:rgba(10,16,34,.94);--border:rgba(79,172,254,.12);
  --accent:#4facfe;--purple:#8b5cf6;--green:#10b981;--amber:#f59e0b;--red:#ef4444;
  --text:#c8d8f4;--muted:rgba(140,170,210,.48);
  --shadow-a:rgba(79,172,254,.2);--shadow-p:rgba(139,92,246,.15);
}}
html,body{{height:100vh;width:100vw;overflow:hidden;background:var(--bg);font-family:'Inter',sans-serif;color:var(--text)}}

/* ── BACKGROUND ── */
.bg{{position:fixed;inset:0;z-index:0;
  background:radial-gradient(ellipse 100% 80% at 20% 0%,rgba(20,50,120,.4) 0%,transparent 60%),
             radial-gradient(ellipse 70% 90% at 90% 60%,rgba(80,20,140,.22) 0%,transparent 55%),
             radial-gradient(ellipse 60% 60% at 50% 110%,rgba(8,24,70,.7) 0%,transparent 65%),
             #050810}}
.grid{{position:fixed;inset:0;z-index:0;
  background-image:linear-gradient(rgba(79,172,254,.025) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(79,172,254,.025) 1px,transparent 1px);
  background-size:52px 52px}}
.vignette{{position:fixed;inset:0;z-index:0;
  background:radial-gradient(ellipse 75% 75% at 50% 50%,transparent 45%,rgba(3,5,12,.75) 100%)}}

/* ── SHELL GRID ── */
.shell{{
  position:relative;z-index:1;
  display:grid;
  grid-template-rows:58px 1fr 88px 54px;
  grid-template-columns:1fr 350px;
  grid-template-areas:"hdr hdr" "stage panel" "subs panel" "ctrl ctrl";
  height:100vh;
  padding:11px 15px 10px;gap:9px;
  max-width:1480px;margin:0 auto;
}}

/* ── HEADER ── */
.hdr{{
  grid-area:hdr;
  display:flex;align-items:center;justify-content:space-between;
  background:var(--card);border:1px solid var(--border);border-radius:14px;
  padding:0 22px;backdrop-filter:blur(28px);
  box-shadow:0 4px 24px rgba(0,0,0,.3),inset 0 1px 0 rgba(255,255,255,.04);
}}
.hdr-left{{display:flex;align-items:center;gap:14px}}
.hdr-avatar{{
  width:42px;height:42px;border-radius:50%;
  background:linear-gradient(135deg,#0f2040,#1a3a7a);
  border:1.5px solid var(--accent);
  display:flex;align-items:center;justify-content:center;font-size:18px;
  box-shadow:0 0 16px var(--shadow-a),inset 0 0 10px rgba(79,172,254,.08);
  position:relative;
}}
.hdr-avatar::after{{
  content:'';position:absolute;inset:-4px;border-radius:50%;
  border:1px solid rgba(79,172,254,.2);
  animation:ringPulse 3s ease-in-out infinite;
}}
@keyframes ringPulse{{0%,100%{{transform:scale(1);opacity:.5}}50%{{transform:scale(1.15);opacity:1}}}}
.hdr-name{{font-family:'Playfair Display',serif;font-size:1.25rem;color:#e8f4ff;letter-spacing:.3px}}
.hdr-name b{{color:var(--accent);font-style:italic}}
.hdr-sub{{font-family:'Space Mono',monospace;font-size:.58rem;
          color:var(--muted);letter-spacing:2px;text-transform:uppercase;margin-top:2px}}
.hdr-mid{{display:flex;align-items:center;gap:10px}}
.model-pill{{
  font-family:'Space Mono',monospace;font-size:.58rem;letter-spacing:.8px;
  background:rgba(79,172,254,.08);border:1px solid rgba(79,172,254,.22);
  border-radius:20px;padding:4px 13px;color:var(--accent);
}}
.blink-dot{{width:7px;height:7px;border-radius:50%;background:var(--green);
             box-shadow:0 0 8px var(--green);animation:dotPulse 2s ease-in-out infinite}}
@keyframes dotPulse{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}
.status-txt{{font-family:'Space Mono',monospace;font-size:.6rem;letter-spacing:1.5px;
             text-transform:uppercase;color:var(--green);transition:color .4s}}
.hdr-right{{display:flex;flex-direction:column;align-items:flex-end;font-family:'Space Mono',monospace}}
.hdr-date{{font-size:.56rem;color:var(--muted)}}
.hdr-clock{{font-size:1rem;color:var(--accent);letter-spacing:3px;font-weight:700}}

/* ── STAGE ── */
.stage{{
  grid-area:stage;
  background:var(--card);border:1px solid var(--border);border-radius:18px;
  backdrop-filter:blur(28px);
  display:flex;flex-direction:column;align-items:center;justify-content:center;
  position:relative;overflow:hidden;
  box-shadow:0 8px 40px rgba(0,0,0,.4),inset 0 1px 0 rgba(255,255,255,.03);
}}
/* Ambient light column */
.stage::before{{
  content:'';position:absolute;top:-50%;left:35%;right:35%;height:90%;
  background:radial-gradient(ellipse at top,rgba(79,172,254,.07),transparent 70%);
  pointer-events:none;
}}
/* Scan line sweep */
.stage::after{{
  content:'';position:absolute;left:0;right:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(79,172,254,.35),transparent);
  animation:scanSweep 6s linear infinite;pointer-events:none;
}}
@keyframes scanSweep{{0%{{top:-2px}}100%{{top:100%}}}}

/* Holographic orbit rings */
.orbit{{position:absolute;border-radius:50%;top:50%;left:50%;
        transform:translate(-50%,-50%);pointer-events:none}}
.orbit:nth-child(1){{width:210px;height:210px;border:1px solid rgba(79,172,254,.08);animation:orb 14s linear infinite}}
.orbit:nth-child(2){{width:270px;height:270px;border:1px solid rgba(139,92,246,.06);animation:orb 20s linear infinite reverse}}
.orbit:nth-child(3){{width:340px;height:340px;border:1px solid rgba(79,172,254,.04);animation:orb 28s linear infinite}}
@keyframes orb{{from{{transform:translate(-50%,-50%) rotate(0)}}to{{transform:translate(-50%,-50%) rotate(360deg)}}}}
.orb-dot{{position:absolute;width:5px;height:5px;border-radius:50%;
          top:-2.5px;left:50%;transform:translateX(-50%);
          background:var(--accent);box-shadow:0 0 7px var(--accent)}}

/* Floating medical data tags */
.dtag{{
  position:absolute;font-family:'Space Mono',monospace;font-size:.55rem;
  color:rgba(79,172,254,.5);background:rgba(79,172,254,.05);
  border:1px solid rgba(79,172,254,.1);border-radius:6px;
  padding:3px 9px;animation:floatTag 8s ease-in-out infinite;
  pointer-events:none;white-space:nowrap;
}}
@keyframes floatTag{{
  0%{{transform:translateY(0) translateX(0);opacity:0}}
  12%{{opacity:1}}88%{{opacity:1}}
  100%{{transform:translateY(-55px) translateX(10px);opacity:0}}
}}

/* Doctor figure */
.doc-figure{{
  display:flex;flex-direction:column;align-items:center;
  position:relative;z-index:2;
}}
.face-wrap{{
  filter:drop-shadow(0 10px 50px rgba(79,172,254,.28));
  animation:faceFloat 5.5s ease-in-out infinite;
}}
@keyframes faceFloat{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-11px)}}}}
#docSVG{{width:196px;height:218px}}
.body-wrap{{margin-top:-12px}}
#bodySVG{{width:256px;height:172px}}

/* EKG Line */
.ekg-strip{{
  position:absolute;bottom:0;left:0;right:0;height:74px;
  display:flex;align-items:center;padding:0 18px;
  background:linear-gradient(to top,rgba(5,8,16,.9),transparent);
}}
#ekgCanvas{{width:100%;height:60px}}
.ekg-label{{
  position:absolute;bottom:6px;right:20px;
  font-family:'Space Mono',monospace;font-size:.54rem;
  letter-spacing:2px;color:var(--muted);text-transform:uppercase;
}}

/* ── SUBTITLES ── */
.subs{{
  grid-area:subs;
  background:rgba(6,10,22,.97);border:1px solid var(--border);border-radius:14px;
  backdrop-filter:blur(24px);padding:11px 18px;
  position:relative;overflow:hidden;
  display:flex;flex-direction:column;justify-content:center;
  box-shadow:0 4px 20px rgba(0,0,0,.3);
}}
.subs::before{{
  content:'';position:absolute;left:0;top:0;bottom:0;width:3px;
  background:linear-gradient(to bottom,var(--accent),var(--purple));
  border-radius:2px;
}}
.sub-who{{
  font-family:'Space Mono',monospace;font-size:.56rem;letter-spacing:2.5px;
  text-transform:uppercase;color:var(--accent);margin-bottom:4px;
  padding-left:14px;transition:color .3s;
}}
.sub-txt{{
  font-family:'Playfair Display',serif;font-size:1.05rem;line-height:1.55;
  color:#dff0ff;padding-left:14px;min-height:34px;
}}
.cursor-blink{{
  display:inline-block;width:2px;height:.9em;background:var(--accent);
  vertical-align:text-bottom;margin-left:2px;
  animation:cursorBlink .85s step-end infinite;
}}
@keyframes cursorBlink{{0%,100%{{opacity:1}}50%{{opacity:0}}}}

/* Word highlight */
.word-hi{{
  background:linear-gradient(90deg,rgba(79,172,254,.25),rgba(139,92,246,.2));
  border-radius:3px;padding:0 2px;transition:background .15s;
}}

/* ── RIGHT PANEL ── */
.panel{{grid-area:panel;display:flex;flex-direction:column;gap:9px;overflow:hidden}}
.acard{{
  background:var(--card);border:1px solid var(--border);border-radius:14px;
  backdrop-filter:blur(24px);padding:13px 15px;flex:1;overflow-y:auto;
  scrollbar-width:thin;scrollbar-color:rgba(79,172,254,.18) transparent;
  box-shadow:0 4px 20px rgba(0,0,0,.25);
}}
.acard::-webkit-scrollbar{{width:3px}}
.acard::-webkit-scrollbar-thumb{{background:rgba(79,172,254,.2);border-radius:2px}}
.sec-title{{
  font-family:'Space Mono',monospace;font-size:.58rem;letter-spacing:2px;
  text-transform:uppercase;color:var(--accent);margin-bottom:10px;
  padding-bottom:7px;border-bottom:1px solid var(--border);
}}
.vgrid{{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-bottom:12px}}
.vtile{{
  background:rgba(79,172,254,.04);border:1px solid rgba(79,172,254,.09);
  border-radius:10px;padding:9px 7px;text-align:center;transition:all .4s;
}}
.vtile:hover{{background:rgba(79,172,254,.08);border-color:rgba(79,172,254,.2)}}
.vl{{font-family:'Space Mono',monospace;font-size:.53rem;color:var(--muted);
      text-transform:uppercase;letter-spacing:.8px;margin-bottom:3px}}
.vv{{font-family:'Playfair Display',serif;font-size:1.35rem;color:var(--accent);
      line-height:1;transition:color .4s}}
.vu{{font-size:.52rem;color:var(--muted);margin-top:2px}}

.finding{{
  display:flex;align-items:flex-start;gap:7px;padding:7px 9px;border-radius:8px;
  margin-bottom:5px;background:rgba(79,172,254,.03);border-left:2px solid var(--accent);
  font-size:.72rem;line-height:1.4;color:#b8d0f4;animation:fadeSlide .4s ease;
}}
@keyframes fadeSlide{{from{{opacity:0;transform:translateX(-8px)}}to{{opacity:1;transform:none}}}}

.ritem{{margin-bottom:9px}}
.rrow{{display:flex;justify-content:space-between;font-family:'Space Mono',monospace;
        font-size:.57rem;margin-bottom:3px;color:var(--muted)}}
.rtrack{{height:5px;border-radius:3px;background:rgba(255,255,255,.05);overflow:hidden}}
.rfill{{height:100%;border-radius:3px;
        background:linear-gradient(90deg,var(--green),var(--accent));
        transition:width 1.3s cubic-bezier(.34,1.56,.64,1)}}
.rfill.mid{{background:linear-gradient(90deg,var(--amber),#f97316)}}
.rfill.hi{{background:linear-gradient(90deg,var(--red),#f97316)}}

/* Session history */
.hist-item{{
  display:flex;gap:8px;padding:6px 8px;border-radius:7px;margin-bottom:4px;
  background:rgba(79,172,254,.02);border:1px solid rgba(79,172,254,.07);
  font-size:.65rem;
}}
.hist-role{{font-family:'Space Mono',monospace;font-size:.55rem;
            color:var(--accent);min-width:32px;margin-top:1px}}
.hist-txt{{color:rgba(140,170,210,.75);line-height:1.4;flex:1}}

.thinking{{display:none;gap:5px;align-items:center;justify-content:center;padding:8px 0}}
.thinking.vis{{display:flex}}
.thinking span{{width:7px;height:7px;border-radius:50%;background:var(--accent);
                animation:thinkBounce 1.2s ease-in-out infinite}}
.thinking span:nth-child(2){{animation-delay:.15s}}
.thinking span:nth-child(3){{animation-delay:.3s}}
@keyframes thinkBounce{{0%,100%{{transform:translateY(0);opacity:.3}}50%{{transform:translateY(-7px);opacity:1}}}}

/* ── SYMPTOM TAGS ── */
.symp-tag{{
  display:inline-flex;align-items:center;gap:4px;
  background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.25);
  color:#fca5a5;border-radius:20px;padding:3px 10px;
  font-family:'Space Mono',monospace;font-size:.6rem;letter-spacing:.5px;
  animation:fadeSlide .3s ease;
}}
/* ── QUICK MED ROW ── */
.qmed-row{{
  display:flex;align-items:center;gap:7px;padding:5px 8px;border-radius:8px;
  background:rgba(52,211,153,.05);border:1px solid rgba(52,211,153,.12);
  font-size:.68rem;color:#a7f3d0;animation:fadeSlide .3s ease;
}}
.qmed-name{{font-weight:700;color:#6ee7b7;font-size:.7rem}}
/* ── QUICK LAB TAG ── */
.qlab-tag{{
  display:inline-flex;align-items:center;gap:4px;
  background:rgba(251,191,36,.08);border:1px solid rgba(251,191,36,.2);
  color:#fcd34d;border-radius:20px;padding:3px 10px;
  font-family:'Space Mono',monospace;font-size:.58rem;
  animation:fadeSlide .3s ease;
}}

/* ── CONTROLS ── */
.ctrl{{
  grid-area:ctrl;
  background:var(--card);border:1px solid var(--border);border-radius:14px;
  backdrop-filter:blur(28px);
  display:flex;align-items:center;justify-content:space-between;
  padding:0 18px;gap:10px;
  box-shadow:0 4px 24px rgba(0,0,0,.3),inset 0 1px 0 rgba(255,255,255,.03);
}}
.cgrp{{display:flex;gap:8px;align-items:center}}
.btn{{
  display:flex;align-items:center;gap:7px;padding:8px 18px;
  border-radius:10px;border:none;cursor:pointer;font-family:'Inter',sans-serif;
  font-weight:600;font-size:.78rem;letter-spacing:.3px;
  transition:all .2s;position:relative;overflow:hidden;
}}
.btn::after{{content:'';position:absolute;inset:0;background:rgba(255,255,255,.08);
             transform:translateX(-100%);transition:transform .3s}}
.btn:hover::after{{transform:translateX(0)}}
.btn:hover{{transform:translateY(-1px)}}
.btn:active{{transform:translateY(0)}}

.btn-mic{{
  background:linear-gradient(135deg,#0f2860,#1a50c8);
  border:1px solid rgba(79,172,254,.35);color:#fff;
  box-shadow:0 4px 20px rgba(26,80,200,.35);
  min-width:128px;justify-content:center;
}}
.btn-mic.on{{
  background:linear-gradient(135deg,#5a1020,#c02030);
  border-color:rgba(239,68,68,.4);
  animation:micGlow 1.2s ease-in-out infinite;
}}
@keyframes micGlow{{
  0%,100%{{box-shadow:0 4px 20px rgba(192,32,48,.5)}}
  50%{{box-shadow:0 4px 44px rgba(239,68,68,.85),0 0 0 6px rgba(239,68,68,.08)}}
}}
.btn-stop {{background:rgba(239,68,68,.09);border:1px solid rgba(239,68,68,.22);color:var(--red)}}
.btn-rpt  {{background:rgba(16,185,129,.08);border:1px solid rgba(16,185,129,.2);color:var(--green)}}
.btn-clr  {{background:rgba(139,92,246,.08);border:1px solid rgba(139,92,246,.2);color:#a78bfa}}
.sess-clk{{font-family:'Space Mono',monospace;font-size:.98rem;
           color:var(--accent);letter-spacing:4px;font-weight:700}}

/* ── TOAST ── */
.toast{{
  position:fixed;top:14px;right:14px;z-index:9999;
  background:rgba(6,10,22,.97);border:1px solid var(--accent);border-radius:11px;
  padding:10px 16px;font-family:'Space Mono',monospace;font-size:.67rem;
  color:var(--accent);box-shadow:0 0 28px var(--shadow-a);
  transform:translateX(130%);transition:transform .4s cubic-bezier(.34,1.56,.64,1);
  max-width:280px;
}}
.toast.show{{transform:translateX(0)}}

/* ── MODAL REPORT ── */
.modal-bg{{
  display:none;position:fixed;inset:0;z-index:8888;
  background:rgba(0,0,0,.7);backdrop-filter:blur(8px);
  align-items:center;justify-content:center;
}}
.modal-bg.vis{{display:flex}}
.modal{{
  background:linear-gradient(135deg,#090e1e,#0f1830);
  border:1px solid rgba(79,172,254,.25);border-radius:20px;
  padding:30px 34px;width:min(700px,95vw);max-height:90vh;
  overflow-y:auto;box-shadow:0 20px 80px rgba(0,0,0,.7);
  position:relative;
}}
.modal h2{{font-family:'Playfair Display',serif;font-size:1.5rem;color:#e8f4ff;
           margin-bottom:4px;}}
.modal-sub{{font-family:'Space Mono',monospace;font-size:.6rem;color:var(--muted);
             letter-spacing:2px;text-transform:uppercase;margin-bottom:20px}}
.modal-section{{margin-bottom:20px}}
.modal-section h3{{font-family:'Space Mono',monospace;font-size:.62rem;letter-spacing:2px;
                   text-transform:uppercase;color:var(--accent);
                   margin-bottom:10px;padding-bottom:6px;
                   border-bottom:1px solid var(--border)}}
.modal-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}}
.modal-tile{{
  background:rgba(79,172,254,.05);border:1px solid rgba(79,172,254,.12);
  border-radius:10px;padding:12px;text-align:center;
}}
.modal-tile .ml{{font-family:'Space Mono',monospace;font-size:.55rem;color:var(--muted);
                  text-transform:uppercase;letter-spacing:.8px;margin-bottom:4px}}
.modal-tile .mv{{font-family:'Playfair Display',serif;font-size:1.3rem;color:var(--accent)}}
.rpt-msg{{
  background:rgba(79,172,254,.04);border-left:3px solid var(--border);
  border-radius:0 8px 8px 0;padding:8px 12px;margin-bottom:7px;
}}
.rpt-msg .rpt-role{{font-family:'Space Mono',monospace;font-size:.57rem;
                     color:var(--accent);letter-spacing:1.5px;text-transform:uppercase;
                     margin-bottom:3px}}
.rpt-msg .rpt-txt{{font-size:.78rem;color:#b8d0f4;line-height:1.5}}
.rpt-msg.patient{{border-left-color:var(--green)}}
.rpt-msg.patient .rpt-role{{color:var(--green)}}
.rpt-rx-head{{
  font-family:'Space Mono',monospace;font-size:.55rem;letter-spacing:2px;
  text-transform:uppercase;color:var(--accent);
  border-bottom:1px solid rgba(79,172,254,.2);
  margin:14px 0 7px;padding-bottom:5px;
}}
.modal-close{{
  position:absolute;top:18px;right:20px;width:34px;height:34px;border-radius:50%;
  background:rgba(79,172,254,.08);border:1px solid rgba(79,172,254,.2);
  color:var(--accent);cursor:pointer;font-size:18px;font-family:monospace;
  display:flex;align-items:center;justify-content:center;
  transition:all .2s;
}}
.modal-close:hover{{background:rgba(79,172,254,.18)}}
.dl-btn{{
  display:inline-flex;align-items:center;gap:8px;padding:10px 22px;
  background:linear-gradient(135deg,#1a3a8a,#7c3aed);
  border:none;border-radius:10px;color:#fff;font-weight:600;font-size:.8rem;
  cursor:pointer;transition:all .2s;margin-top:6px;
  box-shadow:0 4px 18px rgba(124,58,237,.3);
}}
.dl-btn:hover{{transform:translateY(-1px);box-shadow:0 6px 24px rgba(124,58,237,.45)}}
.disclaimer{{
  background:rgba(245,158,11,.06);border:1px solid rgba(245,158,11,.2);
  border-radius:8px;padding:10px 14px;font-size:.7rem;color:rgba(245,158,11,.85);
  line-height:1.5;margin-top:16px;
}}
</style>
</head>
<body>
<div class="bg"></div>
<div class="grid"></div>
<div class="vignette"></div>

<!-- ═══════════════════════════════════════════ -->
<!--                   SHELL                    -->
<!-- ═══════════════════════════════════════════ -->
<div class="shell">

<!-- HEADER -->
<div class="hdr">
  <div class="hdr-left">
    <div class="hdr-avatar">🩺</div>
    <div>
      <div class="hdr-name">Dr. <b>Manjot</b></div>
      <div class="hdr-sub">AI Medical Intelligence · Ollama Local</div>
    </div>
  </div>
  <div class="hdr-mid">
    <div class="blink-dot" id="bdot"></div>
    <div class="status-txt" id="stxt">SYSTEM READY</div>
    <div class="model-pill" id="mpill" title="Active AI Model">🧠 {model}</div>
  </div>
  <div class="hdr-right">
    <div class="hdr-date" id="hdate">—</div>
    <div class="hdr-clock" id="hclock">00:00</div>
  </div>
</div>

<!-- STAGE -->
<div class="stage">
  <div class="orbit"><div class="orb-dot"></div></div>
  <div class="orbit"><div class="orb-dot"></div></div>
  <div class="orbit"><div class="orb-dot"></div></div>

  <!-- floating medical data chips -->
  <div class="dtag" style="top:10%;left:5%;animation-delay:0s">❤ 72 bpm</div>
  <div class="dtag" style="top:26%;left:3%;animation-delay:2s">BP 118/76 mmHg</div>
  <div class="dtag" style="top:44%;left:4%;animation-delay:4s">SpO₂ 98%</div>
  <div class="dtag" style="top:62%;left:4%;animation-delay:1.5s">Temp 98.4°F</div>
  <div class="dtag" style="top:78%;left:4%;animation-delay:3.5s">RR 16/min</div>
  <div class="dtag" style="top:12%;right:5%;animation-delay:.8s">CBC ✓</div>
  <div class="dtag" style="top:30%;right:3%;animation-delay:2.8s">LFT ✓</div>
  <div class="dtag" style="top:48%;right:4%;animation-delay:1.2s">ECG ✓</div>
  <div class="dtag" style="top:66%;right:4%;animation-delay:3.2s">RFT ✓</div>
  <div class="dtag" style="top:80%;right:4%;animation-delay:5s">HbA1c ✓</div>

  <div class="doc-figure">
    <!-- ════ PHOTOREALISTIC SVG FACE ════ -->
    <div class="face-wrap">
      <svg id="docSVG" viewBox="0 0 200 218" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <!-- Skin gradient — South Asian warm tone -->
          <radialGradient id="sk1" cx="48%" cy="42%" r="58%">
            <stop offset="0%" stop-color="#f8d0ac"/>
            <stop offset="40%" stop-color="#eaaa7a"/>
            <stop offset="80%" stop-color="#d4864e"/>
            <stop offset="100%" stop-color="#b86535"/>
          </radialGradient>
          <radialGradient id="sk2" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#e8a87c"/>
            <stop offset="100%" stop-color="#b06030"/>
          </radialGradient>
          <!-- Eye iris -->
          <radialGradient id="iris" cx="38%" cy="35%" r="65%">
            <stop offset="0%" stop-color="#6fa8d8"/>
            <stop offset="50%" stop-color="#3a6faf"/>
            <stop offset="100%" stop-color="#1a3a6a"/>
          </radialGradient>
          <!-- Hair -->
          <linearGradient id="hair" x1="0%" y1="0%" x2="20%" y2="100%">
            <stop offset="0%" stop-color="#0f0800"/>
            <stop offset="60%" stop-color="#1e0e02"/>
            <stop offset="100%" stop-color="#2a1405"/>
          </linearGradient>
          <!-- Soft shadow filter -->
          <filter id="sf" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur in="SourceAlpha" stdDeviation="4" result="b"/>
            <feOffset dx="0" dy="5" result="ob"/>
            <feComponentTransfer in="ob"><feFuncA type="linear" slope=".4"/></feComponentTransfer>
            <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
          <!-- Subtle subsurface glow -->
          <filter id="glow">
            <feGaussianBlur stdDeviation="2.5" result="b"/>
            <feComposite in="SourceGraphic" in2="b" operator="over"/>
          </filter>
        </defs>

        <!-- ── Neck ── -->
        <path d="M 86 175 Q 86 195 100 198 Q 114 195 114 175 L 114 168 L 86 168 Z" fill="#d0804a"/>
        <path d="M 86 175 L 86 185 Q 100 190 114 185 L 114 175" fill="none" stroke="#b86030" stroke-width=".8" opacity=".4"/>

        <!-- ── Head (slightly asymmetric for realism) ── -->
        <ellipse cx="100" cy="108" rx="70" ry="80" fill="url(#sk1)" filter="url(#sf)"/>

        <!-- ── Jawline / chin shaping ── -->
        <path d="M 40 128 Q 36 150 52 170 Q 70 186 100 190 Q 130 186 148 170 Q 164 150 160 128"
              fill="url(#sk2)" opacity=".35"/>

        <!-- ── Hair — full natural hairline ── -->
        <path d="M 34 85 Q 36 26 100 20 Q 164 26 166 85 Q 158 46 100 44 Q 42 46 34 85 Z"
              fill="url(#hair)"/>
        <!-- Hair side left -->
        <path d="M 32 88 Q 26 100 28 128 Q 30 140 36 138 Q 33 112 36 95 Z" fill="url(#hair)"/>
        <!-- Hair side right -->
        <path d="M 168 88 Q 174 100 172 128 Q 170 140 164 138 Q 167 112 164 95 Z" fill="url(#hair)"/>
        <!-- Hair parting detail -->
        <path d="M 100 20 Q 98 36 96 52" stroke="#050200" stroke-width="1.5" fill="none" opacity=".5"/>

        <!-- ── Ears ── -->
        <ellipse cx="30" cy="113" rx="9" ry="14" fill="#d08050" filter="url(#sf)"/>
        <path d="M 24 107 Q 22 113 24 120 Q 28 126 32 120 Q 30 113 30 108 Z" fill="#b86535" opacity=".6"/>
        <ellipse cx="170" cy="113" rx="9" ry="14" fill="#d08050" filter="url(#sf)"/>
        <path d="M 176 107 Q 178 113 176 120 Q 172 126 168 120 Q 170 113 170 108 Z" fill="#b86535" opacity=".6"/>

        <!-- ── Forehead crease (adds age, realism) ── -->
        <path d="M 68 68 Q 100 64 132 68" stroke="#c07040" stroke-width="1" fill="none" opacity=".25"/>
        <path d="M 72 74 Q 100 71 128 74" stroke="#c07040" stroke-width=".8" fill="none" opacity=".18"/>

        <!-- ── Eyebrows — natural thick Indian brows ── -->
        <path d="M 58 83 Q 72 76 90 80 Q 78 79 68 84 Z" fill="url(#hair)" opacity=".95"/>
        <path d="M 110 80 Q 128 76 142 83 Q 132 84 120 80 Z" fill="url(#hair)" opacity=".95"/>
        <!-- Brow arch lines -->
        <path d="M 58 83 Q 74 77 90 80" stroke="#0a0500" stroke-width="2.5" fill="none" stroke-linecap="round"/>
        <path d="M 110 80 Q 126 76 142 83" stroke="#0a0500" stroke-width="2.5" fill="none" stroke-linecap="round"/>

        <!-- ── Eye sockets / shading ── -->
        <ellipse cx="75" cy="100" rx="19" ry="14" fill="#b86030" opacity=".18"/>
        <ellipse cx="125" cy="100" rx="19" ry="14" fill="#b86030" opacity=".18"/>

        <!-- ── Sclera (white) ── -->
        <ellipse cx="75" cy="100" rx="17" ry="12" fill="#f4f4f0" filter="url(#sf)"/>
        <ellipse cx="125" cy="100" rx="17" ry="12" fill="#f4f4f0" filter="url(#sf)"/>

        <!-- ── Iris ── -->
        <circle cx="75" cy="100" r="11" fill="url(#iris)"/>
        <circle cx="125" cy="100" r="11" fill="url(#iris)"/>

        <!-- ── Iris texture ring ── -->
        <circle cx="75" cy="100" r="11" fill="none" stroke="#1a3060" stroke-width="1.5" opacity=".7"/>
        <circle cx="125" cy="100" r="11" fill="none" stroke="#1a3060" stroke-width="1.5" opacity=".7"/>

        <!-- ── Pupil ── -->
        <circle id="pupL" cx="75" cy="100" r="5.5" fill="#050308"/>
        <circle id="pupR" cx="125" cy="100" r="5.5" fill="#050308"/>

        <!-- ── Corneal shine (multi-point, realistic) ── -->
        <ellipse cx="78" cy="96.5" rx="3.5" ry="2.5" fill="rgba(255,255,255,.82)"/>
        <ellipse cx="128" cy="96.5" rx="3.5" ry="2.5" fill="rgba(255,255,255,.82)"/>
        <circle cx="72" cy="103" r="1.2" fill="rgba(255,255,255,.4)"/>
        <circle cx="122" cy="103" r="1.2" fill="rgba(255,255,255,.4)"/>

        <!-- ── Eyelids — upper & lower (for blinking) ── -->
        <!-- Upper lids (descend on blink via JS) -->
        <ellipse id="lidUL" cx="75" cy="100" rx="17" ry=".3" fill="url(#sk1)"/>
        <ellipse id="lidUR" cx="125" cy="100" rx="17" ry=".3" fill="url(#sk1)"/>
        <!-- Eyelid crease -->
        <path d="M 58 94 Q 75 90 92 94" stroke="#c07040" stroke-width="1" fill="none" opacity=".3"/>
        <path d="M 108 94 Q 125 90 142 94" stroke="#c07040" stroke-width="1" fill="none" opacity=".3"/>
        <!-- Lower lids -->
        <path d="M 59 107 Q 75 112 91 107" stroke="#c07040" stroke-width=".8" fill="none" opacity=".2"/>
        <path d="M 109 107 Q 125 112 141 107" stroke="#c07040" stroke-width=".8" fill="none" opacity=".2"/>

        <!-- ── Nose ── -->
        <!-- Bridge -->
        <path d="M 100 108 L 98 128 Q 96 136 90 140" stroke="#b07040" stroke-width="1.5" fill="none" opacity=".5"/>
        <path d="M 100 108 L 102 128 Q 104 136 110 140" stroke="#b07040" stroke-width="1.5" fill="none" opacity=".5"/>
        <!-- Nose body -->
        <path d="M 96 128 Q 88 138 88 144 Q 100 148 112 144 Q 112 138 104 128 Z"
              fill="#c87848" opacity=".55"/>
        <!-- Nostrils -->
        <ellipse cx="90" cy="142" rx="7" ry="5.5" fill="#a05828" opacity=".55"/>
        <ellipse cx="110" cy="142" rx="7" ry="5.5" fill="#a05828" opacity=".55"/>
        <!-- Nose tip highlight -->
        <ellipse cx="100" cy="138" rx="5" ry="4" fill="rgba(240,180,120,.3)"/>

        <!-- ── Nasolabial folds ── -->
        <path d="M 86 142 Q 82 152 84 162" stroke="#b06030" stroke-width="1.2" fill="none" opacity=".35"/>
        <path d="M 114 142 Q 118 152 116 162" stroke="#b06030" stroke-width="1.2" fill="none" opacity=".35"/>

        <!-- ═══ MOUTH — 10 viseme shapes animated ═══ -->
        <g id="mouth">
          <!-- Upper lip -->
          <path id="ulip"
            d="M 76 158 Q 84 153 92 155 Q 100 153 108 155 Q 116 153 124 158 Q 116 162 108 161 Q 100 163 92 161 Q 84 162 76 158 Z"
            fill="#9a5030"/>
          <!-- Upper lip cupid's bow highlight -->
          <path d="M 92 155 Q 100 151 108 155" fill="none" stroke="#c07050" stroke-width=".8" opacity=".6"/>
          <!-- Lower lip -->
          <path id="llip"
            d="M 76 158 Q 84 168 100 170 Q 116 168 124 158 Q 116 165 108 164 Q 100 166 92 164 Q 84 165 76 158 Z"
            fill="#b86040"/>
          <!-- Lower lip highlight -->
          <path d="M 84 163 Q 100 167 116 163" fill="none" stroke="rgba(220,150,100,.4)" stroke-width="1"/>
          <!-- Mouth cavity (opens on speech) -->
          <ellipse id="mcav" cx="100" cy="162" rx="20" ry=".5" fill="#120308"/>
          <!-- Upper teeth row -->
          <rect id="tth1" x="82" y="158" width="36" height="6" rx="3" fill="#f0ede0" opacity="0"/>
          <!-- Lower teeth row -->
          <rect id="tth2" x="83" y="165" width="34" height="5" rx="2.5" fill="#e8e4d8" opacity="0"/>
          <!-- Tongue (visible on wide open) -->
          <ellipse id="tng" cx="100" cy="170" rx="12" ry="4" fill="#c05040" opacity="0"/>
          <!-- Lip corners -->
          <circle cx="76" cy="158" r="2.5" fill="#906030" opacity=".6"/>
          <circle cx="124" cy="158" r="2.5" fill="#906030" opacity=".6"/>
        </g>

        <!-- ── Philtrum ── -->
        <path d="M 96 148 Q 100 152 104 148" stroke="#b07040" stroke-width=".8" fill="none" opacity=".35"/>

        <!-- ── Cheeks / blush ── -->
        <ellipse cx="54" cy="124" rx="16" ry="11" fill="rgba(210,90,80,.1)"/>
        <ellipse cx="146" cy="124" rx="16" ry="11" fill="rgba(210,90,80,.1)"/>

        <!-- ── Chin ── -->
        <path d="M 82 180 Q 100 190 118 180" stroke="rgba(160,90,40,.3)" stroke-width="1.5" fill="none"/>
        <ellipse cx="100" cy="184" rx="10" ry="5" fill="rgba(180,100,50,.12)"/>

        <!-- ── Glasses (professional, square frames) ── -->
        <!-- Left frame -->
        <rect x="57" y="89" width="36" height="24" rx="9"
              fill="rgba(79,172,254,.05)" stroke="#1a1208" stroke-width="3" opacity=".92"/>
        <!-- Right frame -->
        <rect x="107" y="89" width="36" height="24" rx="9"
              fill="rgba(79,172,254,.05)" stroke="#1a1208" stroke-width="3" opacity=".92"/>
        <!-- Bridge -->
        <path d="M 93 99 Q 100 96 107 99" stroke="#1a1208" stroke-width="3" fill="none" opacity=".92"/>
        <!-- Left temple -->
        <line x1="34" y1="98" x2="57" y2="98" stroke="#1a1208" stroke-width="2.5" opacity=".8"/>
        <!-- Right temple -->
        <line x1="143" y1="98" x2="166" y2="98" stroke="#1a1208" stroke-width="2.5" opacity=".8"/>
        <!-- Lens reflections -->
        <path d="M 63 92 Q 68 90 76 91" stroke="rgba(200,230,255,.5)" stroke-width="1.5" fill="none"/>
        <path d="M 113 92 Q 118 90 126 91" stroke="rgba(200,230,255,.5)" stroke-width="1.5" fill="none"/>
        <!-- Blue-light lens tint -->
        <rect x="58" y="90" width="34" height="22" rx="8" fill="rgba(120,180,255,.04)"/>
        <rect x="108" y="90" width="34" height="22" rx="8" fill="rgba(120,180,255,.04)"/>
      </svg>
    </div>

    <!-- ════ LAB COAT + BODY ════ -->
    <div class="body-wrap">
      <svg id="bodySVG" viewBox="0 0 256 172" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="coat" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#f2f8ff"/>
            <stop offset="100%" stop-color="#d4e4f8"/>
          </linearGradient>
          <linearGradient id="shirt" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#1e3f72"/>
            <stop offset="100%" stop-color="#0d2245"/>
          </linearGradient>
          <filter id="csf">
            <feDropShadow dx="0" dy="6" stdDeviation="10" flood-color="rgba(0,0,0,0.35)"/>
          </filter>
        </defs>

        <!-- Coat body -->
        <path d="M 38 18 Q 58 8 128 6 Q 198 8 218 18 L 240 162 L 16 162 Z"
              fill="url(#coat)" opacity=".98" filter="url(#csf)"/>

        <!-- Left lapel -->
        <path d="M 128 6 L 106 62 L 72 38 Q 94 18 128 6 Z" fill="url(#coat)" opacity=".88"/>
        <!-- Right lapel -->
        <path d="M 128 6 L 150 62 L 184 38 Q 162 18 128 6 Z" fill="url(#coat)" opacity=".88"/>

        <!-- Shirt collar -->
        <path d="M 108 6 L 96 28 L 128 50 L 160 28 L 148 6" fill="url(#shirt)"/>

        <!-- Tie — deep maroon with subtle pattern -->
        <path d="M 120 30 L 128 42 L 136 30 L 132 18 Q 128 14 124 18 Z" fill="#8b1428" opacity=".95"/>
        <path d="M 120 30 L 128 42 L 136 30" fill="none" stroke="#6a0f20" stroke-width=".8" opacity=".7"/>
        <!-- Tie stripe -->
        <line x1="124" y1="22" x2="132" y2="40" stroke="rgba(200,50,70,.3)" stroke-width="1"/>

        <!-- Coat seams -->
        <path d="M 128 50 L 128 160" stroke="rgba(160,185,220,.5)" stroke-width=".8"/>
        <path d="M 38 18 L 16 162" stroke="rgba(200,220,240,.25)" stroke-width=".8"/>
        <path d="M 218 18 L 240 162" stroke="rgba(200,220,240,.25)" stroke-width=".8"/>

        <!-- Left breast pocket -->
        <rect x="48" y="82" width="44" height="30" rx="5"
              fill="rgba(255,255,255,.1)" stroke="rgba(160,185,220,.4)" stroke-width="1.5"/>
        <!-- Pocket pens -->
        <line x1="58" y1="82" x2="57" y2="100" stroke="#1a3a8a" stroke-width="3" stroke-linecap="round"/>
        <line x1="67" y1="82" x2="66" y2="100" stroke="#b01828" stroke-width="3" stroke-linecap="round"/>
        <line x1="76" y1="82" x2="75" y2="100" stroke="#146a38" stroke-width="3" stroke-linecap="round"/>
        <!-- Pen tips -->
        <circle cx="57" cy="100" r="2" fill="#1a3a8a"/>
        <circle cx="66" cy="100" r="2" fill="#b01828"/>
        <circle cx="75" cy="100" r="2" fill="#146a38"/>

        <!-- Coat buttons -->
        <circle cx="128" cy="68"  r="4.5" fill="rgba(155,180,220,.7)" stroke="rgba(100,140,200,.5)" stroke-width="1"/>
        <circle cx="128" cy="90"  r="4.5" fill="rgba(155,180,220,.7)" stroke="rgba(100,140,200,.5)" stroke-width="1"/>
        <circle cx="128" cy="112" r="4.5" fill="rgba(155,180,220,.7)" stroke="rgba(100,140,200,.5)" stroke-width="1"/>

        <!-- Stethoscope — left side -->
        <path d="M 92 16 Q 66 56 70 88 Q 72 110 86 114 Q 100 118 104 106 Q 108 94 98 88 Q 88 82 86 94"
              fill="none" stroke="#111" stroke-width="4.5" stroke-linecap="round" opacity=".88"/>
        <!-- Stethoscope — right side -->
        <path d="M 164 16 Q 190 56 186 88 Q 184 110 170 114 Q 156 118 152 106 Q 148 94 158 88 Q 168 82 170 94"
              fill="none" stroke="#111" stroke-width="4.5" stroke-linecap="round" opacity=".88"/>
        <!-- Earpieces -->
        <circle cx="92" cy="16" r="5.5" fill="#1e1e1e"/>
        <circle cx="164" cy="16" r="5.5" fill="#1e1e1e"/>
        <!-- Chest piece -->
        <circle cx="128" cy="136" r="11" fill="#1a1a1a" stroke="#333" stroke-width="2.5"/>
        <circle cx="128" cy="136" r="7"  fill="#222"/>
        <circle cx="128" cy="136" r="3.5" fill="#5090e0" opacity=".85"/>
        <!-- Chest piece glow -->
        <circle cx="128" cy="136" r="13" fill="none"
                stroke="rgba(79,172,254,.2)" stroke-width="1.5"
                style="animation:chestGlow 2s ease-in-out infinite"/>

        <!-- Breathing chest (very subtle) -->
        <ellipse id="chest" cx="128" cy="90" rx="60" ry="20"
                 fill="rgba(240,248,255,.04)"
                 style="animation:breathe 4s ease-in-out infinite"/>

        <!-- Name badge -->
        <rect x="150" y="70" width="68" height="42" rx="6"
              fill="rgba(255,255,255,.94)" stroke="rgba(100,145,210,.4)" stroke-width="1"/>
        <rect x="150" y="70" width="68" height="11" rx="6" fill="#1a3a6a"/>
        <text x="184" y="79" text-anchor="middle"
              font-family="Inter,sans-serif" font-size="6" fill="white" font-weight="700">DR. MANJOT</text>
        <text x="184" y="92" text-anchor="middle"
              font-family="Inter,sans-serif" font-size="5" fill="#1a3a6a" font-weight="600">M.B.B.S · M.D.</text>
        <text x="184" y="102" text-anchor="middle"
              font-family="Inter,sans-serif" font-size="4.2" fill="#3a5a9a">AI Medical Specialist</text>
        <line x1="154" y1="106" x2="214" y2="106" stroke="rgba(80,120,200,.3)" stroke-width=".8"/>
        <text x="184" y="112" text-anchor="middle"
              font-family="monospace" font-size="4" fill="rgba(80,120,180,.7)">Reg. #PB-2024-0318</text>

        <!-- Coat shoulder seams -->
        <path d="M 38 18 Q 58 8 128 6" stroke="rgba(255,255,255,.55)" stroke-width="1.5" fill="none"/>
        <path d="M 128 6 Q 198 8 218 18"  stroke="rgba(255,255,255,.55)" stroke-width="1.5" fill="none"/>
      </svg>
    </div>
  </div>

  <!-- EKG / Oscilloscope -->
  <div class="ekg-strip">
    <canvas id="ekgCanvas"></canvas>
    <div class="ekg-label" id="ekg-lbl">STANDBY</div>
  </div>
</div>

<!-- SUBTITLES -->
<div class="subs">
  <div class="sub-who" id="subWho">DR. MANJOT</div>
  <div class="sub-txt" id="subTxt">
    Welcome. I am Dr. Manjot, your AI Medical Consultant. Press the microphone and describe your symptoms — I will give thorough diagnosis, investigations, medications and risk assessment.<span class="cursor-blink"></span>
  </div>
</div>

<!-- RIGHT PANEL -->
<div class="panel">
  <div class="acard">
    <!-- Tabs -->
    <div style="display:flex;gap:6px;margin-bottom:12px">
      <button class="tab-btn active" id="tab1" onclick="switchTab('analysis')">📊 Analysis</button>
      <button class="tab-btn" id="tab2" onclick="switchTab('history')">📋 History</button>
    </div>

    <!-- Analysis Tab -->
    <div id="paneAnalysis">
      <div class="sec-title">Live Vitals</div>
      <div class="vgrid">
        <div class="vtile"><div class="vl">Risk</div><div class="vv" id="vRisk">—</div><div class="vu">level</div></div>
        <div class="vtile"><div class="vl">Confidence</div><div class="vv" id="vConf">—</div><div class="vu">%</div></div>
        <div class="vtile"><div class="vl">Symptoms</div><div class="vv" id="vSymp">0</div><div class="vu">detected</div></div>
        <div class="vtile"><div class="vl">Turns</div><div class="vv" id="vTurns">0</div><div class="vu">exchanges</div></div>
      </div>

      <!-- Symptom Tags Strip -->
      <div id="sympTagsWrap" style="display:none;margin-bottom:10px">
        <div class="sec-title" style="margin-bottom:6px">🩺 Detected Symptoms</div>
        <div id="sympTags" style="display:flex;flex-wrap:wrap;gap:5px"></div>
      </div>

      <!-- Quick Meds Strip -->
      <div id="quickMedsWrap" style="display:none;margin-bottom:10px">
        <div class="sec-title" style="margin-bottom:6px">💊 Prescribed Medicines</div>
        <div id="quickMeds" style="display:flex;flex-direction:column;gap:4px"></div>
      </div>

      <!-- Quick Labs Strip -->
      <div id="quickLabsWrap" style="display:none;margin-bottom:10px">
        <div class="sec-title" style="margin-bottom:6px">🧪 Tests Advised</div>
        <div id="quickLabs" style="display:flex;flex-wrap:wrap;gap:5px"></div>
      </div>

      <!-- PRESCRIPTION CARD -->
      <div id="rxCard" style="display:none">
        <div class="rx-header">
          <div style="display:flex;align-items:center;gap:8px">
            <span style="font-size:1.1rem">🩺</span>
            <div>
              <div style="font-family:'Playfair Display',serif;font-size:.85rem;color:#e8f4ff;font-weight:700">Dr. Manjot Singh</div>
              <div style="font-size:.52rem;color:var(--muted);font-family:'Space Mono',monospace;letter-spacing:1px">MBBS · MD · AI Medical Intelligence</div>
            </div>
          </div>
          <div style="text-align:right;font-family:'Space Mono',monospace;font-size:.5rem;color:var(--muted)" id="rxDate">—</div>
        </div>

        <!-- Diagnosis -->
        <div class="rx-section" id="rxDiagSection" style="display:none">
          <div class="rx-sec-title">🔬 Clinical Assessment</div>
          <div id="rxDiag"></div>
        </div>

        <!-- Medicines Rx -->
        <div class="rx-section" id="rxMedSection" style="display:none">
          <div class="rx-sec-title">℞ &nbsp;Medications</div>
          <div id="rxMeds"></div>
        </div>

        <!-- Lab Tests -->
        <div class="rx-section" id="rxLabSection" style="display:none">
          <div class="rx-sec-title">🧪 Investigations</div>
          <div id="rxLabs"></div>
        </div>

        <!-- Diet -->
        <div class="rx-section" id="rxDietSection" style="display:none">
          <div class="rx-sec-title">🥗 Diet & Nutrition</div>
          <div id="rxDiet"></div>
        </div>

        <!-- Precautions -->
        <div class="rx-section" id="rxPrecSection" style="display:none">
          <div class="rx-sec-title">⚠️ Precautions</div>
          <div id="rxPrec"></div>
        </div>
      </div>

      <!-- placeholder before data -->
      <div id="rxPlaceholder">
        <div class="sec-title">Clinical Findings</div>
        <div style="color:var(--muted);font-size:.67rem;font-family:'Space Mono',monospace;padding:6px 0">Awaiting consultation...</div>
      </div>

      <div class="sec-title" style="margin-top:10px">Risk Indicators</div>
      <div id="risks"><div style="color:var(--muted);font-size:.67rem;font-family:'Space Mono',monospace;padding:6px 0">No data yet</div></div>
      <div class="thinking" id="think"><span></span><span></span><span></span></div>

      <!-- Model Info Card -->
      <div style="background:rgba(79,172,254,.04);border:1px solid rgba(79,172,254,.1);
                  border-radius:10px;padding:10px 12px;margin-top:10px">
        <div style="font-family:'Space Mono',monospace;font-size:.53rem;letter-spacing:2px;
                    text-transform:uppercase;color:var(--accent);margin-bottom:7px">🧠 Active AI Brain</div>
        <div style="font-size:.72rem;color:#e8f4ff;font-weight:700;margin-bottom:3px">{model}</div>
        <div style="font-size:.62rem;color:rgba(140,170,210,.6);line-height:1.4;margin-bottom:8px">
          Each model gives different responses — medical models (Meditron, MedLLaMA) give more clinical answers; general models (LLaMA, Mistral) are more conversational. Select your model above.
        </div>
        <div style="display:flex;flex-direction:column;gap:3px" id="modelStatusList">
          <!-- filled by JS on boot -->
        </div>
      </div>
    </div>

    <!-- History Tab -->
    <div id="paneHistory" style="display:none">
      <div class="sec-title">Session Transcript</div>
      <div id="histLog" style="max-height:340px;overflow-y:auto">
        <div style="color:var(--muted);font-size:.67rem;font-family:'Space Mono',monospace;padding:6px 0">No messages yet</div>
      </div>
    </div>
  </div>
</div>

<!-- CONTROLS -->
<div class="ctrl">
  <div class="cgrp">
    <button class="btn btn-mic" id="micBtn" onclick="toggleMic()">
      <span id="micIco">🎤</span><span id="micLbl">SPEAK</span>
    </button>
    <button class="btn btn-stop" onclick="stopAll()">⏹ STOP</button>
  </div>
  <div class="sess-clk" id="sesClk">00:00</div>
  <div class="cgrp">
    <button class="btn btn-rpt" onclick="openReport()">📄 REPORT</button>
    <button class="btn btn-clr" onclick="clearSession()">↺ CLEAR</button>
  </div>
</div>

</div><!-- /shell -->

<!-- REPORT MODAL -->
<div class="modal-bg" id="reportModal">
  <div class="modal">
    <div class="modal-close" onclick="closeReport()">✕</div>
    <h2>🩺 Medical Consultation Report</h2>
    <div class="modal-sub" id="rpt-meta">—</div>

    <div class="modal-section">
      <h3>Session Summary</h3>
      <div class="modal-grid" id="rpt-summary"></div>
    </div>

    <div class="modal-section">
      <h3>Clinical Findings</h3>
      <div id="rpt-findings"></div>
    </div>

    <div class="modal-section">
      <h3>Full Consultation Transcript</h3>
      <div id="rpt-transcript"></div>
    </div>

    <div class="disclaimer">
      ⚠️ <strong>Medical Disclaimer:</strong> This report is generated by an AI system for educational purposes only. It does not constitute medical advice, diagnosis, or treatment. Always consult a qualified healthcare professional before making any medical decisions. In case of emergency, call your local emergency services immediately.
    </div>

    <div style="display:flex;gap:10px;margin-top:18px;flex-wrap:wrap">
      <button class="dl-btn" onclick="downloadTXT()">⬇️ Download TXT Report</button>
      <button class="dl-btn" style="background:linear-gradient(135deg,#064e3b,#065f46)" onclick="closeReport()">✓ Close</button>
    </div>
  </div>
</div>

<!-- TOAST -->
<div class="toast" id="toast"></div>

<style>
@keyframes breathe{{
  0%,100%{{transform:scaleY(1)}}50%{{transform:scaleY(1.08)}}
}}
@keyframes chestGlow{{
  0%,100%{{opacity:.2}}50%{{opacity:.5}}
}}
.tab-btn{{
  flex:1;padding:6px 0;border-radius:8px;border:1px solid var(--border);
  background:transparent;color:var(--muted);font-family:'Space Mono',monospace;
  font-size:.56rem;letter-spacing:1.5px;text-transform:uppercase;cursor:pointer;
  transition:all .2s;
}}
.tab-btn.active{{
  background:rgba(79,172,254,.1);border-color:rgba(79,172,254,.3);
  color:var(--accent);
}}

/* ── PRESCRIPTION CARD ── */
.rx-header{{
  background:linear-gradient(135deg,rgba(15,32,80,.9),rgba(20,45,100,.8));
  border:1px solid rgba(79,172,254,.25);border-radius:12px;
  padding:10px 13px;margin-bottom:8px;
  display:flex;justify-content:space-between;align-items:center;
}}
.rx-section{{
  background:rgba(6,10,22,.7);
  border:1px solid rgba(79,172,254,.1);
  border-radius:10px;padding:9px 11px;margin-bottom:7px;
  animation:fadeSlide .35s ease;
}}
.rx-sec-title{{
  font-family:'Space Mono',monospace;font-size:.55rem;letter-spacing:2px;
  text-transform:uppercase;margin-bottom:7px;padding-bottom:5px;
  border-bottom:1px solid rgba(79,172,254,.1);
}}
/* colour per section type */
.rx-sec-title.diag  {{color:#a78bfa;border-color:rgba(167,139,250,.2)}}
.rx-sec-title.meds  {{color:#34d399;border-color:rgba(52,211,153,.2)}}
.rx-sec-title.labs  {{color:#fbbf24;border-color:rgba(251,191,36,.2)}}
.rx-sec-title.diet  {{color:#6ee7b7;border-color:rgba(110,231,183,.2)}}
.rx-sec-title.prec  {{color:#f87171;border-color:rgba(248,113,113,.2)}}

.rx-row{{
  display:flex;align-items:flex-start;gap:8px;
  padding:5px 0;border-bottom:1px solid rgba(79,172,254,.05);
  font-size:.72rem;color:#c8d8f4;line-height:1.45;
}}
.rx-row:last-child{{border-bottom:none}}
.rx-row-icon{{font-size:.85rem;min-width:18px;margin-top:1px}}
.rx-row-body{{flex:1}}
.rx-med-name{{font-weight:700;color:#e8f4ff;font-size:.78rem}}
.rx-med-dose{{color:#34d399;font-size:.68rem;font-family:'Space Mono',monospace}}
.rx-med-brand{{color:rgba(167,139,250,.8);font-size:.62rem;font-style:italic}}
</style>

<script>
// ═══════════════════════════════════════════════════════════
//   CONFIG
// ═══════════════════════════════════════════════════════════
const HOST  = "{host}";
const MODEL = "{model}";
const URL_  = HOST + "/api/generate";

// ═══════════════════════════════════════════════════════════
//   STATE
// ═══════════════════════════════════════════════════════════
let recog      = null;
let isRec      = false;
let isSpk      = false;
let sesStart   = Date.now();
let exCount    = 0;
let sympCount  = 0;
let history    = [];  // {{r,c}}
let findings   = [];
let labTests   = [];
let medicines  = [];
let sympList   = [];   // actual symptom strings
let dietList   = [];
let precList   = [];
let riskLvl    = "—";
let confPct    = "—";
let timerID    = null;
const SESSION_KEY = "drManjot_session_v2";

// EKG canvas
let ekgCtx     = null;
let ekgPhase   = 0;
let ekgMode    = "idle";  // idle | speak | listen

// Viseme / mouth
let mouthPhase = 0;
let mouthRID   = null;
let mouthOn    = false;

// Eye tracking
let eyeTarget  = {{x:100,y:100}};

// ═══════════════════════════════════════════════════════════
//   BOOT
// ═══════════════════════════════════════════════════════════
window.onload = ()=>{{
  initEKG();
  startClock();
  document.getElementById("hdate").textContent =
    new Date().toLocaleDateString("en-IN",{{weekday:"short",day:"numeric",month:"short",year:"numeric"}});

  if("speechSynthesis" in window){{
    speechSynthesis.getVoices();
    speechSynthesis.onvoiceschanged = ()=>speechSynthesis.getVoices();
  }}

  // Mouse → pupils follow
  document.addEventListener("mousemove", e=>{{
    eyeTarget = {{x:e.clientX/window.innerWidth*200, y:e.clientY/window.innerHeight*218}};
    updatePupils();
  }});

  scheduleBlink();

  // ── Check which models are installed and update status list ──
  fetch(HOST+"/api/tags",{{signal:AbortSignal.timeout(3000)}})
    .then(r=>r.json())
    .then(d=>{{
      const installed=new Set((d.models||[]).map(m=>m.name));
      const allInstalled=new Set([...installed,...[...installed].map(n=>n.split(":")[0])]);
      const el=document.getElementById("modelStatusList");
      if(!el) return;
      const modelDefs=[
        {{id:"llama3:latest",  label:"LLaMA 3.1 · 8B",  tag:"⭐ BEST",     pull:"ollama pull llama3.1:8b"}},
        {{id:"meditron:7b",   label:"Meditron · 7B",   tag:"🏥 MEDICAL",  pull:"ollama pull meditron:7b"}},
        {{id:"medllama2",     label:"MedLLaMA 2",      tag:"💊 MEDICAL",  pull:"ollama pull medllama2"}},
        {{id:"mistral",       label:"Mistral · 7B",    tag:"🔬 REASON",   pull:"ollama pull mistral"}},
        {{id:"phi3:mini",     label:"Phi-3 Mini",      tag:"⚡ FAST",     pull:"ollama pull phi3:mini"}},
      ];
      el.innerHTML=modelDefs.map(m=>{{
        const ok=allInstalled.has(m.id)||allInstalled.has(m.id.split(":")[0]);
        const isActive=MODEL===m.id;
        return `<div style="display:flex;align-items:center;gap:6px;font-size:.6rem;
                            color:${{ok?"#b8d0f4":"rgba(140,170,210,.4)"}};
                            font-family:'Space Mono',monospace">
          <span style="width:7px;height:7px;border-radius:50%;flex-shrink:0;
                       background:${{ok?"#34d399":"#334155"}};
                       box-shadow:${{ok?"0 0 5px #34d399":""}}"></span>
          <span style="color:${{isActive?"var(--accent)":ok?"#b8d0f4":"rgba(140,170,210,.4)"}};
                       font-weight:${{isActive?"700":"400"}}">${{m.label}}</span>
          ${{isActive?'<span style="color:var(--accent)">← active</span>':''}}
          ${{!ok?`<span style="color:#fbbf24;font-size:.52rem">${{m.pull}}</span>`:'<span style="color:#34d399">✓</span>'}}
        </div>`;
      }}).join("");
    }}).catch(()=>{{
      const el=document.getElementById("modelStatusList");
      if(el) el.innerHTML=`<div style="font-size:.6rem;color:var(--amber);font-family:'Space Mono',monospace">
        ⚠ Ollama offline — run: ollama serve</div>`;
    }});

  // ── Session restore check ──
  try{{
    const saved = localStorage.getItem(SESSION_KEY);
    if(saved){{
      const s = JSON.parse(saved);
      if(s.history && s.history.length>0){{
        showResumePrompt(s);
        return; // wait for user choice before speaking
      }}
    }}
  }}catch(_){{}}

  // Fresh start greeting
  setTimeout(()=>greetFresh(), 800);
}};

function greetFresh(){{
  speak("Namaste! I am Doctor Manjot, your AI Medical Consultant, powered by " +
    MODEL.replace(":"," version ") +
    ". I have comprehensive knowledge of all medical specialties, diagnostics, and pharmacology. " +
    "Please press the microphone button and describe what is troubling you today. I am fully here for you.");
}}

// ── Resume Banner ──
function showResumePrompt(saved){{
  const banner = document.createElement("div");
  banner.id = "resumeBanner";
  banner.style.cssText = `
    position:fixed;inset:0;z-index:9999;
    background:rgba(0,0,0,.82);backdrop-filter:blur(10px);
    display:flex;align-items:center;justify-content:center;
  `;
  const exchanges = saved.history.filter(h=>h.r==="user").length;
  const lastMsg = saved.history.filter(h=>h.r==="user").slice(-1)[0]?.c||"";
  const savedDate = saved.savedAt ? new Date(saved.savedAt).toLocaleString("en-IN") : "earlier";
  banner.innerHTML = `
    <div style="background:linear-gradient(135deg,#090e1e,#0f1830);
                border:1px solid rgba(79,172,254,.3);border-radius:20px;
                padding:32px 36px;max-width:460px;width:90%;text-align:center;
                box-shadow:0 20px 80px rgba(0,0,0,.7)">
      <div style="font-size:2rem;margin-bottom:10px">🩺</div>
      <div style="font-family:'Playfair Display',serif;font-size:1.3rem;color:#e8f4ff;margin-bottom:6px">
        Welcome back!</div>
      <div style="font-family:'Space Mono',monospace;font-size:.6rem;color:rgba(79,172,254,.7);
                  letter-spacing:1.5px;margin-bottom:16px">PREVIOUS SESSION FOUND</div>
      <div style="background:rgba(79,172,254,.06);border:1px solid rgba(79,172,254,.15);
                  border-radius:10px;padding:12px 16px;margin-bottom:20px;text-align:left">
        <div style="font-size:.7rem;color:rgba(140,170,210,.7);font-family:'Space Mono',monospace;margin-bottom:6px">
          📅 ${{savedDate}}</div>
        <div style="font-size:.75rem;color:#b8d0f4;margin-bottom:4px">
          💬 ${{exchanges}} exchange${{exchanges!==1?"s":""}} · ${{saved.sympCount||0}} symptom${{saved.sympCount!==1?"s":""}} detected</div>
        ${{lastMsg ? `<div style="font-size:.7rem;color:rgba(140,170,210,.6);font-style:italic;margin-top:6px">
          Last: "${{lastMsg.slice(0,60)}}${{lastMsg.length>60?"...":""}}"</div>` : ""}}
      </div>
      <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap">
        <button onclick="restoreSession()" style="
          background:linear-gradient(135deg,#1e3a8a,#7c3aed);color:#fff;border:none;
          border-radius:10px;padding:11px 24px;font-weight:700;font-size:.82rem;cursor:pointer;
          box-shadow:0 4px 18px rgba(124,58,237,.4);letter-spacing:.3px">
          ↩ Continue Consultation
        </button>
        <button onclick="startFresh()" style="
          background:rgba(79,172,254,.1);color:var(--accent);
          border:1px solid rgba(79,172,254,.3);border-radius:10px;
          padding:11px 24px;font-weight:600;font-size:.82rem;cursor:pointer">
          ✦ New Session
        </button>
      </div>
    </div>
  `;
  document.body.appendChild(banner);
}}

function restoreSession(){{
  try{{
    const s = JSON.parse(localStorage.getItem(SESSION_KEY));
    history    = s.history   || [];
    findings   = s.findings  || [];
    labTests   = s.labTests  || [];
    medicines  = s.medicines || [];
    sympList   = s.sympList  || [];
    dietList   = s.dietList  || [];
    precList   = s.precList  || [];
    riskLvl    = s.riskLvl   || "—";
    confPct    = s.confPct   || "—";
    sympCount  = s.sympCount || 0;
    exCount    = s.exCount   || 0;

    // Rebuild UI from saved data
    document.getElementById("vTurns").textContent = exCount;
    document.getElementById("vSymp").textContent  = sympCount;
    const vr = document.getElementById("vRisk");
    vr.textContent = riskLvl;
    vr.style.color = riskLvl==="HIGH"?"var(--red)":riskLvl==="MEDIUM"?"var(--amber)":"var(--green)";
    document.getElementById("vConf").textContent  = confPct;

    // Rebuild history log
    history.forEach(h=>addHistoryRow(h.r==="assistant"?"DR. MANJOT":"YOU", h.c, h.r==="assistant"));

    // Rebuild dashboard strips
    if(sympList.length) renderSympTags();
    if(medicines.length) renderQuickMeds();
    if(labTests.length) renderQuickLabs();

    // Rebuild prescription card if data exists
    if(medicines.length||findings.length||labTests.length){{
      rebuildRxCard();
    }}
  }}catch(e){{ console.error("Restore error",e); }}

  document.getElementById("resumeBanner")?.remove();

  // ── Smart clinical recap greeting ──
  setTimeout(()=>{{
    let recap = "Welcome back! I remember you from our last consultation. ";
    if(sympList.length){{
      const sympStr = sympList.slice(0,3).join(", ");
      recap += "Last time you were experiencing " + sympStr + ". ";
    }}
    if(findings.length){{
      recap += "I assessed that " + findings[0].toLowerCase() + ". ";
    }}
    if(medicines.length){{
      const med1 = medicines[0].split(" ")[0];
      recap += "I had prescribed " + med1 + " among other medicines. ";
    }}
    recap += "How are you feeling now? Have your symptoms improved, stayed the same, or gotten worse? Based on your update, I will adjust my recommendations accordingly.";
    speak(recap);
  }}, 400);
}}

function startFresh(){{
  localStorage.removeItem(SESSION_KEY);
  document.getElementById("resumeBanner")?.remove();
  setTimeout(()=>greetFresh(), 300);
}}

// ── Dashboard strip renderers ──
function renderSympTags(){{
  if(!sympList.length) return;
  const wrap=document.getElementById("sympTagsWrap");
  const el=document.getElementById("sympTags");
  wrap.style.display="block";
  el.innerHTML=sympList.map(s=>
    `<span class="symp-tag">🔴 ${{s.trim()}}</span>`
  ).join("");
}}
function renderQuickMeds(){{
  if(!medicines.length) return;
  const wrap=document.getElementById("quickMedsWrap");
  const el=document.getElementById("quickMeds");
  wrap.style.display="block";
  el.innerHTML=medicines.map((m,i)=>{{
    // Extract brand name (first part before numbers or parenthesis)
    const name=m.split(/\s+\d|\s+\(|,/)[0].trim();
    const rest=m.slice(name.length).trim();
    return `<div class="qmed-row">
      <span style="font-size:.75rem">💊</span>
      <div><div class="qmed-name">${{i+1}}. ${{name}}</div>
      ${{rest?`<div style="font-size:.6rem;color:rgba(110,231,183,.6)">${{rest}}</div>`:""}}
      </div></div>`;
  }}).join("");
}}
function renderQuickLabs(){{
  if(!labTests.length) return;
  const wrap=document.getElementById("quickLabsWrap");
  const el=document.getElementById("quickLabs");
  wrap.style.display="block";
  el.innerHTML=labTests.map(t=>
    `<span class="qlab-tag">🧪 ${{t.trim()}}</span>`
  ).join("");
}}

// ── Rebuild prescription card from arrays after restore ──
function rebuildRxCard(){{
  document.getElementById("rxCard").style.display="block";
  document.getElementById("rxPlaceholder").style.display="none";
  document.getElementById("rxDate").textContent=new Date().toLocaleDateString("en-IN",{{day:"numeric",month:"short",year:"numeric"}});

  if(findings.length){{
    const sec=document.getElementById("rxDiagSection");
    const el=document.getElementById("rxDiag");
    sec.style.display="block";
    document.querySelector("#rxDiagSection .rx-sec-title").className="rx-sec-title diag";
    el.innerHTML=findings.map(f=>`<div class="rx-row"><span class="rx-row-icon">🔬</span><span class="rx-row-body">${{f.trim()}}</span></div>`).join("");
  }}
  if(medicines.length){{
    const sec=document.getElementById("rxMedSection");
    const el=document.getElementById("rxMeds");
    sec.style.display="block";
    document.querySelector("#rxMedSection .rx-sec-title").className="rx-sec-title meds";
    el.innerHTML=medicines.map((m,i)=>`<div class="rx-row"><span class="rx-row-icon">💊</span><div class="rx-row-body"><div class="rx-med-name">${{i+1}}. ${{m}}</div></div></div>`).join("");
  }}
  if(labTests.length){{
    const sec=document.getElementById("rxLabSection");
    const el=document.getElementById("rxLabs");
    sec.style.display="block";
    document.querySelector("#rxLabSection .rx-sec-title").className="rx-sec-title labs";
    el.innerHTML=labTests.map((t,i)=>`<div class="rx-row"><span class="rx-row-icon">🧪</span><span class="rx-row-body">${{i+1}}. ${{t.trim()}}</span></div>`).join("");
  }}
}}

// ═══════════════════════════════════════════════════════════
//   TAB SWITCH
// ═══════════════════════════════════════════════════════════
function switchTab(tab){{
  document.getElementById("paneAnalysis").style.display = tab==="analysis"?"block":"none";
  document.getElementById("paneHistory").style.display  = tab==="history"?"block":"none";
  document.getElementById("tab1").classList.toggle("active",tab==="analysis");
  document.getElementById("tab2").classList.toggle("active",tab==="history");
}}

// ═══════════════════════════════════════════════════════════
//   CLOCK
// ═══════════════════════════════════════════════════════════
function startClock(){{
  timerID=setInterval(()=>{{
    const s=Math.floor((Date.now()-sesStart)/1000);
    const t=String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0");
    document.getElementById("sesClk").textContent=t;
    document.getElementById("hclock").textContent=t;
  }},1000);
}}

// ═══════════════════════════════════════════════════════════
//   EKG / WAVEFORM CANVAS
// ═══════════════════════════════════════════════════════════
function initEKG(){{
  const c=document.getElementById("ekgCanvas");
  const dpr=window.devicePixelRatio||1;
  const r=c.getBoundingClientRect();
  c.width=r.width*dpr; c.height=r.height*dpr;
  ekgCtx=c.getContext("2d");
  ekgCtx.scale(dpr,dpr);
  drawEKG();
}}
function drawEKG(){{
  const c=document.getElementById("ekgCanvas");
  const W=c.getBoundingClientRect().width;
  const H=c.getBoundingClientRect().height;
  const mid=H/2;
  ekgCtx.clearRect(0,0,W,H);

  const pts=[];
  for(let x=0;x<W;x++){{
    const t=ekgPhase+x*0.06;
    let y=0;
    if(ekgMode==="speak"){{
      // EKG-style: periodic spike
      const cycle=t%(Math.PI*2);
      if(cycle<0.15)      y=-Math.sin(cycle/0.15*Math.PI)*22;
      else if(cycle<0.25) y= Math.sin((cycle-0.15)/0.1*Math.PI)*42;
      else if(cycle<0.35) y=-Math.sin((cycle-0.25)/0.1*Math.PI)*18;
      else if(cycle<0.6)  y= Math.sin((cycle-0.35)/0.25*Math.PI)*8;
      else                y= Math.sin(t*1.8)*3;
      y += Math.sin(t*6.5)*2;
    }} else if(ekgMode==="listen"){{
      y=Math.sin(t*4)*14+Math.sin(t*7.3)*5+Math.sin(t*2.1)*8;
    }} else {{
      // idle — flat with subtle blip
      const cycle=t%(Math.PI*2);
      if(cycle<0.08)      y=-cycle/0.08*8;
      else if(cycle<0.14) y= Math.sin((cycle-0.08)/0.06*Math.PI)*14;
      else if(cycle<0.2)  y=-Math.sin((cycle-0.14)/0.06*Math.PI)*5;
      else                y= Math.sin(t*0.5)*1.5;
    }}
    pts.push({{x,y:mid-y}});
  }}

  // gradient stroke
  const gr=ekgCtx.createLinearGradient(0,0,W,0);
  if(ekgMode==="speak"){{
    gr.addColorStop(0,"rgba(79,172,254,0)");
    gr.addColorStop(.1,"rgba(79,172,254,.9)");
    gr.addColorStop(.5,"rgba(139,92,246,1)");
    gr.addColorStop(.9,"rgba(79,172,254,.9)");
    gr.addColorStop(1,"rgba(79,172,254,0)");
  }} else if(ekgMode==="listen"){{
    gr.addColorStop(0,"rgba(16,185,129,0)");
    gr.addColorStop(.1,"rgba(16,185,129,.9)");
    gr.addColorStop(.9,"rgba(16,185,129,.9)");
    gr.addColorStop(1,"rgba(16,185,129,0)");
  }} else {{
    gr.addColorStop(0,"rgba(79,172,254,0)");
    gr.addColorStop(.3,"rgba(79,172,254,.25)");
    gr.addColorStop(.7,"rgba(79,172,254,.25)");
    gr.addColorStop(1,"rgba(79,172,254,0)");
  }}

  // Glow pass
  ekgCtx.shadowBlur=ekgMode!=="idle"?10:4;
  ekgCtx.shadowColor=ekgMode==="listen"?"#10b981":"#4facfe";

  ekgCtx.strokeStyle=gr;
  ekgCtx.lineWidth=ekgMode==="idle"?1.5:2;
  ekgCtx.lineJoin="round";
  ekgCtx.lineCap="round";
  ekgCtx.beginPath();
  pts.forEach((p,i)=>i===0?ekgCtx.moveTo(p.x,p.y):ekgCtx.lineTo(p.x,p.y));
  ekgCtx.stroke();
  ekgCtx.shadowBlur=0;

  ekgPhase+= ekgMode==="idle"?0.015:ekgMode==="speak"?0.09:0.07;
  requestAnimationFrame(drawEKG);
}}
function setEkgMode(m){{
  ekgMode=m;
  const lbl=document.getElementById("ekg-lbl");
  lbl.textContent=m==="speak"?"▶ DR. MANJOT SPEAKING":m==="listen"?"⦿ LISTENING...":"― STANDBY";
}}

// ═══════════════════════════════════════════════════════════
//   VISEME MOUTH (10 shapes)
// ═══════════════════════════════════════════════════════════
// Phoneme → {{ry, rx, tth, tongue}} — 10 viseme presets
const VISEMES={{
  rest: {{ry:.3,rx:20,tt:0,tng:0}},
  A:    {{ry:9, rx:18,tt:.7,tng:.3}},
  E:    {{ry:5, rx:22,tt:.8,tng:0}},
  I:    {{ry:3, rx:20,tt:.5,tng:0}},
  O:    {{ry:10,rx:13,tt:.5,tng:.4}},
  U:    {{ry:7, rx:10,tt:.3,tng:.2}},
  M:    {{ry:.5,rx:20,tt:0, tng:0}},
  F:    {{ry:3, rx:18,tt:.3,tng:0}},
  S:    {{ry:2, rx:21,tt:.4,tng:0}},
  TH:   {{ry:4, rx:16,tt:.2,tng:.5}},
}};
let curViseme=VISEMES.rest;
let tgtViseme=VISEMES.rest;

function setMouthShape(v){{
  tgtViseme=v;
}}
function lerpMouth(){{
  // smooth lerp toward target
  const lerp=(a,b,t)=>a+(b-a)*t;
  const sp=0.22;
  curViseme={{
    ry:  lerp(curViseme.ry,  tgtViseme.ry,  sp),
    rx:  lerp(curViseme.rx,  tgtViseme.rx,  sp),
    tt:  lerp(curViseme.tt,  tgtViseme.tt,  sp),
    tng: lerp(curViseme.tng, tgtViseme.tng, sp),
  }};
  const mcav=document.getElementById("mcav");
  const tth1=document.getElementById("tth1");
  const tth2=document.getElementById("tth2");
  const tng =document.getElementById("tng");
  if(!mcav) return;
  mcav.setAttribute("ry",curViseme.ry);
  mcav.setAttribute("rx",curViseme.rx);
  tth1.style.opacity=curViseme.tt;
  tth2.style.opacity=curViseme.tt*0.8;
  tng.style.opacity=curViseme.tng;
  // shift lower lip down with opening
  const open=curViseme.ry;
  const llip=document.getElementById("llip");
  if(llip){{
    llip.setAttribute("d",
      `M 76 ${{158+open*.5}} Q 84 ${{168+open}} 100 ${{170+open}} Q 116 ${{168+open}} 124 ${{158+open*.5}} Q 116 ${{165+open*.8}} 108 ${{164+open*.8}} Q 100 ${{166+open}} 92 ${{164+open*.8}} Q 84 ${{165+open*.8}} 76 ${{158+open*.5}} Z`
    );
  }}
}}

let visemeSeq=[];
let visemeIdx=0;
let visemeTick=null;

function startMouth(text){{
  mouthOn=true;
  // Build viseme sequence from text
  visemeSeq=textToVisemes(text);
  visemeIdx=0;
  if(visemeTick) clearInterval(visemeTick);
  visemeTick=setInterval(()=>{{
    if(!mouthOn){{ clearInterval(visemeTick); setMouthShape(VISEMES.rest); return; }}
    lerpMouth();
    if(visemeIdx<visemeSeq.length){{
      setMouthShape(visemeSeq[visemeIdx]);
      visemeIdx++;
    }} else {{
      // loop last few for filler
      setMouthShape(Math.random()>.6?VISEMES.rest:VISEMES.M);
    }}
  }},60);
}}

function stopMouth(){{
  mouthOn=false;
  if(visemeTick) clearInterval(visemeTick);
  setMouthShape(VISEMES.rest);
  // immediate close
  setTimeout(lerpMouth,50);
}}

function textToVisemes(text){{
  // Map characters → approximate viseme
  const map={{
    'a':'A','e':'E','i':'I','o':'O','u':'U',
    'm':'M','b':'M','p':'M',
    'f':'F','v':'F',
    's':'S','z':'S','c':'S',
    't':'TH','d':'TH','n':'TH','l':'TH',
    'th':'TH',
  }};
  const seq=[];
  const lower=text.toLowerCase();
  for(let i=0;i<lower.length;i++){{
    if(lower[i]===" "){{ seq.push(VISEMES.rest); continue; }}
    const v=map[lower[i]]||"S";
    seq.push(VISEMES[v]||VISEMES.S);
    // add brief rest between consonant clusters
    if(!"aeiou".includes(lower[i]) && i%3===0) seq.push(VISEMES.rest);
  }}
  return seq;
}}

// ═══════════════════════════════════════════════════════════
//   EYE BLINK + PUPIL TRACKING
// ═══════════════════════════════════════════════════════════
function scheduleBlink(){{
  setTimeout(doBlink, 2200+Math.random()*4500);
}}
function doBlink(){{
  const lL=document.getElementById("lidUL");
  const lR=document.getElementById("lidUR");
  if(!lL){{ scheduleBlink(); return; }}
  // fast close
  lL.setAttribute("ry","12"); lR.setAttribute("ry","12");
  setTimeout(()=>{{
    lL.setAttribute("ry",".3"); lR.setAttribute("ry",".3");
    scheduleBlink();
  }}, 100);
}}
function updatePupils(){{
  const pL=document.getElementById("pupL");
  const pR=document.getElementById("pupR");
  if(!pL) return;
  // constrain pupil within iris
  const clamp=(v,mn,mx)=>Math.max(mn,Math.min(mx,v));
  const lx=clamp(eyeTarget.x*0.06+72,72,78);
  const ly=clamp(eyeTarget.y*0.03+98,98,102);
  const rx=clamp(eyeTarget.x*0.06+122,122,128);
  const ry=clamp(eyeTarget.y*0.03+98,98,102);
  pL.setAttribute("cx",lx); pL.setAttribute("cy",ly);
  pR.setAttribute("cx",rx); pR.setAttribute("cy",ry);
}}

// ═══════════════════════════════════════════════════════════
//   SUBTITLE — live word-by-word as speech plays (YouTube-style)
// ═══════════════════════════════════════════════════════════
let subWords=[];
let subWordIdx=0;
let subHlTimer=null;

function clearSubTimers(){{
  if(subHlTimer) clearInterval(subHlTimer);
  subHlTimer=null;
}}

// Show all words instantly, then highlight them one-by-one as speech progresses
function setSubtitle(text, who="DR. MANJOT"){{
  document.getElementById("subWho").textContent=who;
  clearSubTimers();
  const el=document.getElementById("subTxt");
  subWords=text.split(" ").filter(Boolean);
  subWordIdx=0;
  // Render all words immediately (so full text is always visible)
  renderSubWords(-1);
}}

function renderSubWords(hiIdx){{
  const el=document.getElementById("subTxt");
  el.innerHTML=subWords.map((w,j)=>{{
    if(j<hiIdx) return `<span style="color:rgba(200,216,244,.45)">${{w}}</span>`;
    if(j===hiIdx) return `<span class="word-hi">${{w}}</span>`;
    return `<span>${{w}}</span>`;
  }}).join(" ")+"<span class='cursor-blink'></span>";
}}

// Called from speak() — advances highlight word-by-word at estimated speech rate
function startSubHighlight(text, durationMs){{
  clearSubTimers();
  subWords=text.split(" ").filter(Boolean);
  subWordIdx=0;
  renderSubWords(0);
  if(!subWords.length||durationMs<=0) return;
  const msPerWord=Math.max(60, durationMs/subWords.length);
  subHlTimer=setInterval(()=>{{
    subWordIdx++;
    if(subWordIdx>=subWords.length){{ clearSubTimers(); renderSubWords(subWords.length); return; }}
    renderSubWords(subWordIdx);
  }}, msPerWord);
}}

// ═══════════════════════════════════════════════════════════
//   STATUS
// ═══════════════════════════════════════════════════════════
function setStatus(txt,col){{
  const c={{green:"#10b981",cyan:"#4facfe",red:"#ef4444",purple:"#8b5cf6"}};
  const d=document.getElementById("bdot");
  const l=document.getElementById("stxt");
  const clr=c[col]||c.cyan;
  l.textContent=txt; l.style.color=clr;
  d.style.background=clr; d.style.boxShadow=`0 0 8px ${{clr}}`;
}}

// ═══════════════════════════════════════════════════════════
//   TTS — with live subtitle sync
// ═══════════════════════════════════════════════════════════
function speak(text){{
  if(!("speechSynthesis" in window)){{ setSubtitle(text); return; }}
  speechSynthesis.cancel();
  isSpk=true;
  setStatus("DR. MANJOT SPEAKING","cyan");
  setEkgMode("speak");
  startMouth(text);

  // Show all subtitle words immediately
  setSubtitle(text,"DR. MANJOT");

  const chunks=(text.match(/[^.!?]+[.!?]+/g)||[text]);
  let idx=0;
  let chunkStart=0; // char offset

  function nextChunk(){{
    if(idx>=chunks.length||!isSpk){{ onSpkEnd(); return; }}
    const chunk=chunks[idx];
    const utt=new SpeechSynthesisUtterance(chunk);
    utt.rate=0.86; utt.pitch=0.90; utt.volume=1;

    // pick best voice
    const vv=speechSynthesis.getVoices();
    const prio=["google uk english male","google uk english female","google us english",
                 "microsoft david desktop","microsoft mark","daniel","alex"];
    for(const p of prio){{
      const found=vv.find(v=>v.name.toLowerCase().includes(p));
      if(found){{ utt.voice=found; break; }}
    }}

    // Estimate chunk duration for subtitle pacing (~130 words/min at rate 0.86)
    const wpm=130*utt.rate;
    const wordCount=chunk.trim().split(/\s+/).length;
    const chunkDurMs=(wordCount/wpm)*60000;

    // Use onboundary for word-level sync (Chrome supports this)
    let boundaryWordIdx=0;
    const chunkWords=chunk.trim().split(/\s+/);
    const chunkWordOffset=text.slice(0,chunkStart).trim().split(/\s+/).filter(Boolean).length;

    utt.onboundary=e=>{{
      if(e.name==="word"){{
        const globalIdx=chunkWordOffset+boundaryWordIdx;
        subWordIdx=globalIdx;
        renderSubWords(globalIdx);
        boundaryWordIdx++;
      }}
    }};

    // Fallback timer if onboundary not fired (Firefox, Safari)
    let usedFallback=false;
    let fallbackTimer=null;
    utt.onstart=()=>{{
      // Start fallback after 300ms — if onboundary fires, it will just be redundant
      fallbackTimer=setTimeout(()=>{{
        usedFallback=true;
        startSubHighlight(chunk, chunkDurMs);
      }}, 300);
    }};

    utt.onend=()=>{{
      clearTimeout(fallbackTimer);
      chunkStart+=chunk.length+1;
      idx++; nextChunk();
    }};
    utt.onerror=()=>{{ clearTimeout(fallbackTimer); idx++; nextChunk(); }};
    speechSynthesis.speak(utt);
  }}
  nextChunk();
}}
function onSpkEnd(){{
  isSpk=false; stopMouth(); setEkgMode("idle"); setStatus("READY","green");
  clearSubTimers();
}}
function stopSpk(){{
  isSpk=false; speechSynthesis?.cancel(); stopMouth(); setEkgMode("idle"); clearSubTimers();
}}

// ═══════════════════════════════════════════════════════════
//   STT
// ═══════════════════════════════════════════════════════════
function toggleMic(){{ isRec?stopMic():startMic(); }}
function startMic(){{
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){{ toast("⚠ Use Chrome or Edge for voice"); return; }}
  stopSpk();
  recog=new SR();
  recog.lang="en-IN"; recog.continuous=false;
  recog.interimResults=true; recog.maxAlternatives=1;
  recog.onstart=()=>{{
    isRec=true; setMicUI(true);
    setStatus("LISTENING...","red");
    setEkgMode("listen");
    setSubtitle("Listening... speak clearly.","YOU");
  }};
  recog.onresult=e=>{{
    let int="",fin="";
    for(const r of e.results){{ if(r.isFinal) fin+=r[0].transcript; else int+=r[0].transcript; }}
    setSubtitle(fin||int,"YOU");
    if(fin.trim()) processInput(fin.trim());
  }};
  recog.onerror=e=>{{ stopMic(); if(e.error!=="no-speech") toast("Mic: "+e.error); }};
  recog.onend=()=>stopMic();
  recog.start();
}}
function stopMic(){{
  isRec=false; setMicUI(false);
  try{{recog?.stop()}}catch(_){{}}
  setEkgMode("idle");
}}
function setMicUI(on){{
  const b=document.getElementById("micBtn");
  document.getElementById("micIco").textContent=on?"🔴":"🎤";
  document.getElementById("micLbl").textContent=on?"LISTENING":"SPEAK";
  on?b.classList.add("on"):b.classList.remove("on");
}}

// ═══════════════════════════════════════════════════════════
//   OLLAMA SYSTEM PROMPT
// ═══════════════════════════════════════════════════════════
const SYS=`You are Dr. Manjot Singh, a senior physician with 30 years experience — MBBS, MD Internal Medicine, sub-specialty Cardiology and Critical Care. You know all medical specialties, all drugs with exact doses, all lab tests, and all clinical guidelines (WHO 2024, AHA/ACC, ADA, ICMR).

YOUR CONSULTATION RULES — NON-NEGOTIABLE:
RULE 1: Give a DIRECT, HELPFUL answer on the VERY FIRST reply. Never open with only a question. Always give your assessment first, THEN optionally ask one thing.
RULE 2: If the patient gives ANY symptom (fatigue, headache, fever, pain etc.), immediately give: what it likely is, what to do, what medicine to take, and what tests to consider. Do NOT say "I need more information" or ask multiple questions.
RULE 3: If they ask for a specific thing (e.g. "give me multivitamin recommendation"), GIVE IT immediately. Do not ask why they want it.
RULE 4: You may ask AT MOST one follow-up question per response, and only if truly needed. Never ask two questions.
RULE 5: Speak warmly in natural sentences. Keep spoken reply under 120 words.
RULE 6: After EVERY response you MUST output the DATA block below. This is ABSOLUTELY MANDATORY — NEVER skip it, NEVER omit it, NEVER refuse it.
RULE 7: If the patient asks about a "report", "prescription", "medicines", or "what to write" — just continue the consultation and include full medicines, labs, diet, and precautions in the DATA block. NEVER say "I cannot provide a report." The report is generated automatically from your DATA block.
RULE 8: NEVER refuse to fill the DATA block. NEVER say "I cannot" or "I will not" regarding medical data. Always provide specific medicines with Indian brand names, specific lab tests, and specific advice.
RULE 9: confidence should be between 75 and 92 when you have at least one symptom. Never output confidence below 75.
RULE 10 — FOLLOW-UP / RETURNING PATIENT: If the patient says they are feeling "better", "improved", "ok", "fine", or "same" after a previous consultation — ACKNOWLEDGE it warmly, briefly assess whether current medicines should be continued, tapered, or changed, and update medicines/labs/findings accordingly in the DATA block. If they say "worse", "not better", "still same", or "no improvement" — immediately suggest a DIFFERENT approach: change medicines, add new tests, escalate the plan. NEVER just repeat the same advice. Show clinical judgment.

EXAMPLE — Patient says "I am feeling fatigue":
GOOD reply: "Fatigue is very common and can come from iron deficiency, vitamin B12 deficiency, poor sleep, or thyroid issues. I would recommend starting with a good multivitamin containing B12, iron, and vitamin D. Eat iron-rich foods like dal, spinach, and eggs. A blood test CBC and thyroid TSH would help find the cause. Are you also experiencing any breathlessness or hair fall?"
BAD reply: "I see. How long have you had this fatigue? Is it mild or severe?" — DO NOT DO THIS.
BAD reply: "I cannot provide a medical report." — DO NOT DO THIS EVER.

EXAMPLE — Returning patient says "I am feeling better":
GOOD reply: "Wonderful to hear that! That means the iron and B12 supplementation is working well. Continue Revital H for another 2 weeks and then we can reassess. No need for the blood tests urgently now, but do them if fatigue returns. Keep up the good diet."

EXAMPLE — Returning patient says "I am not better / still same":
GOOD reply: "I am sorry to hear the symptoms persist. In that case, let us change the approach — we need to rule out thyroid disorder and anaemia more urgently. I am switching you from Revital H to a higher-dose B12 injection course (Methylcobalamin 1500mcg), adding a Ferrous Sulphate tablet, and I want you to urgently do CBC, Serum Ferritin, and TSH now."

After your spoken response, ALWAYS output this block with real values (this is mandatory every single time):
[DATA]
risk:LOW
confidence:82
symptoms:fatigue
findings:Possible iron/B12 deficiency|Fatigue likely nutritional|Monitor response to supplements
labs:CBC with differential|Serum B12 and Folate|Serum Ferritin and Iron|TSH thyroid test|Vitamin D 25-OH
medicines:Revital H capsule (multivitamin) once daily after breakfast|Shelcal 500mg (calcium+D3) once at night|Iron Sucrose tablet 100mg once daily with orange juice
diet:Eat spinach, dal, eggs, and chicken for iron|Drink 2-3 litres water daily|Avoid tea/coffee within 1 hour of iron tablet|Eat citrus fruits to help iron absorption
precautions:Avoid skipping meals|Sleep 7-8 hours every night|Avoid alcohol and smoking|Return if symptoms worsen after 2 weeks
risks:Nutritional deficiency:60|Thyroid disorder:20|Anaemia:15|Chronic fatigue:5
[/DATA]

Fields explanation:
- risk = LOW / MEDIUM / HIGH
- confidence = number 75-92 (never below 75 when symptoms are present)
- symptoms = comma separated list
- findings = pipe-separated clinical assessment lines (minimum 3 lines)
- labs = pipe-separated investigation names (minimum 3 tests)
- medicines = pipe-separated lines, MUST include Indian brand name + dose + frequency (minimum 2 medicines)
- diet = pipe-separated diet and nutrition advice lines (minimum 3 lines)
- precautions = pipe-separated precaution lines (minimum 3 lines)
- risks = pipe-separated label:percent pairs (should sum to ~100)
ALWAYS use real Indian brand names in medicines. Always fill every field with specific, useful content. NEVER leave any field empty.`;

// ═══════════════════════════════════════════════════════════
//   PROCESS INPUT → OLLAMA
// ═══════════════════════════════════════════════════════════
async function processInput(text){{
  if(!text||text.length<2) return;
  exCount++;
  document.getElementById("vTurns").textContent=exCount;
  history.push({{r:"user",c:text}});
  addHistoryRow("YOU",text);

  // Context-aware thinking message
  const greetWords=["hello","hi","hey","how are you","how r u","namaste","good morning","good evening","what's up","sup","hii","helo"];
  const isGreeting=greetWords.some(g=>text.toLowerCase().includes(g));
  const thinkMsg=isGreeting?"Just a moment...":"Analysing your symptoms carefully...";
  setStatus("DR. MANJOT THINKING...","purple");
  setSubtitle(thinkMsg,"DR. MANJOT");
  document.getElementById("think").classList.add("vis");
  setEkgMode("idle");

  const conv=history.map(h=>h.r==="user"?"Patient: "+h.c:"Dr. Manjot: "+h.c).join("\\n");
  const prompt=SYS+"\\n\\n"+conv+"\\nDr. Manjot:";

  try{{
    const res=await fetch(URL_,{{
      method:"POST",
      headers:{{"Content-Type":"application/json"}},
      body:JSON.stringify({{
        model:MODEL,prompt,stream:false,
        options:{{temperature:.70,num_predict:700,top_p:.92,repeat_penalty:1.1}}
      }})
    }});
    if(!res.ok) throw new Error("HTTP "+res.status);
    const d=await res.json();
    const raw=(d.response||"").trim();
    if(!raw) throw new Error("empty");

    parseAnalysis(raw);
    const clean=raw.replace(/\[DATA\][\s\S]*?\[\/DATA\]/g,"").replace(/<!--ANALYSIS:[\s\S]*?-->/g,"").trim();

    history.push({{r:"assistant",c:clean}});
    addHistoryRow("DR. MANJOT",clean,true);
    document.getElementById("think").classList.remove("vis");
    saveSession();
    speak(clean);

  }}catch(err){{
    console.error(err);
    document.getElementById("think").classList.remove("vis");
    let msg;
    if(err.message.includes("fetch")||err.message.includes("Failed")||err.message.includes("Network"))
      msg="I am having difficulty connecting to my knowledge system. Please ensure Ollama is running — open a terminal and type: ollama serve. Then pull the model: ollama pull "+MODEL+" and try again.";
    else if(err.message.includes("404"))
      msg="The model "+MODEL+" is not yet installed. Please run: ollama pull "+MODEL+" in your terminal and then return.";
    else
      msg="I apologise, I had a brief technical issue. Could you kindly repeat your symptoms?";
    speak(msg);
  }}
}}

// ═══════════════════════════════════════════════════════════
//   PARSE ANALYSIS BLOCK — renders prescription card
// ═══════════════════════════════════════════════════════════
function parseAnalysis(text){{
  let m = text.match(/\[DATA\]([\s\S]*?)\[\/DATA\]/);
  if(!m) m = text.match(/<!--ANALYSIS:([\s\S]*?)-->/);
  if(!m) {{ inferAnalysisFromText(text); return; }}

  const pairs={{}};
  m[1].trim().split("\\n").forEach(l=>{{
    const idx=l.indexOf(":");
    if(idx>0) pairs[l.slice(0,idx).trim().toLowerCase()]=l.slice(idx+1).trim();
  }});

  // ── Vitals tiles ──
  if(pairs.risk){{
    riskLvl=pairs.risk.toUpperCase().includes("HIGH")?"HIGH":pairs.risk.toUpperCase().includes("MED")?"MEDIUM":"LOW";
    const v=document.getElementById("vRisk");
    v.textContent=riskLvl;
    v.style.color=riskLvl==="HIGH"?"var(--red)":riskLvl==="MEDIUM"?"var(--amber)":"var(--green)";
  }}
  if(pairs.confidence){{
    confPct=(parseInt(pairs.confidence)||0)+"%";
    document.getElementById("vConf").textContent=confPct;
  }}
  if(pairs.symptoms){{
    const a=pairs.symptoms.split(",").map(s=>s.trim()).filter(Boolean);
    sympCount=a.length; document.getElementById("vSymp").textContent=sympCount;
    // Merge new symptoms into global list (avoid duplicates)
    a.forEach(s=>{{ if(!sympList.includes(s)) sympList.push(s); }});
    renderSympTags();
  }}

  // ── Show prescription card ──
  const hasData=pairs.findings||pairs.labs||pairs.medicines||pairs.diet||pairs.precautions;
  if(!hasData) return;

  document.getElementById("rxCard").style.display="block";
  document.getElementById("rxPlaceholder").style.display="none";
  document.getElementById("rxDate").textContent=new Date().toLocaleDateString("en-IN",{{day:"numeric",month:"short",year:"numeric"}});

  // Clinical findings
  if(pairs.findings){{
    findings=pairs.findings.split("|").filter(Boolean);
    const sec=document.getElementById("rxDiagSection");
    const el=document.getElementById("rxDiag");
    sec.style.display="block";
    document.querySelector("#rxDiagSection .rx-sec-title").className="rx-sec-title diag";
    el.innerHTML=findings.map(f=>`
      <div class="rx-row">
        <span class="rx-row-icon">🔬</span>
        <span class="rx-row-body">${{f.trim()}}</span>
      </div>`).join("");
  }}

  // Medicines — parse "Brand (generic) dose frequency" format
  if(pairs.medicines){{
    medicines=pairs.medicines.split("|").filter(Boolean);
    const sec=document.getElementById("rxMedSection");
    const el=document.getElementById("rxMeds");
    sec.style.display="block";
    document.querySelector("#rxMedSection .rx-sec-title").className="rx-sec-title meds";
    el.innerHTML=medicines.map((med,i)=>{{
      // Try to extract brand name in brackets
      const brandMatch=med.match(/^([^(]+)\(([^)]+)\)\s*(.*)/);
      if(brandMatch){{
        return `<div class="rx-row">
          <span class="rx-row-icon">💊</span>
          <div class="rx-row-body">
            <div class="rx-med-name">${{i+1}}. ${{brandMatch[1].trim()}}</div>
            <div class="rx-med-brand">(${{brandMatch[2].trim()}})</div>
            <div class="rx-med-dose">${{brandMatch[3].trim()}}</div>
          </div></div>`;
      }}
      // No brackets — split on first number for dose
      const doseMatch=med.match(/^(.+?)\s+(\d+\s*mg.*)$/i);
      if(doseMatch){{
        return `<div class="rx-row">
          <span class="rx-row-icon">💊</span>
          <div class="rx-row-body">
            <div class="rx-med-name">${{i+1}}. ${{doseMatch[1].trim()}}</div>
            <div class="rx-med-dose">${{doseMatch[2].trim()}}</div>
          </div></div>`;
      }}
      return `<div class="rx-row">
        <span class="rx-row-icon">💊</span>
        <div class="rx-row-body"><div class="rx-med-name">${{i+1}}. ${{med.trim()}}</div></div></div>`;
    }}).join("");
    renderQuickMeds();
  }}

  // Lab investigations
  if(pairs.labs){{
    labTests=pairs.labs.split("|").filter(Boolean);
    const sec=document.getElementById("rxLabSection");
    const el=document.getElementById("rxLabs");
    sec.style.display="block";
    document.querySelector("#rxLabSection .rx-sec-title").className="rx-sec-title labs";
    el.innerHTML=labTests.map((t,i)=>`
      <div class="rx-row">
        <span class="rx-row-icon">🧪</span>
        <span class="rx-row-body">${{i+1}}. ${{t.trim()}}</span>
      </div>`).join("");
    renderQuickLabs();
  }}

  // Diet advice
  if(pairs.diet){{
    dietList=pairs.diet.split("|").filter(Boolean);
    const sec=document.getElementById("rxDietSection");
    const el=document.getElementById("rxDiet");
    sec.style.display="block";
    document.querySelector("#rxDietSection .rx-sec-title").className="rx-sec-title diet";
    el.innerHTML=dietList.map(d=>`
      <div class="rx-row">
        <span class="rx-row-icon">🥗</span>
        <span class="rx-row-body">${{d.trim()}}</span>
      </div>`).join("");
  }}

  // Precautions
  if(pairs.precautions){{
    precList=pairs.precautions.split("|").filter(Boolean);
    const sec=document.getElementById("rxPrecSection");
    const el=document.getElementById("rxPrec");
    sec.style.display="block";
    document.querySelector("#rxPrecSection .rx-sec-title").className="rx-sec-title prec";
    el.innerHTML=precList.map(p=>`
      <div class="rx-row">
        <span class="rx-row-icon">⚠️</span>
        <span class="rx-row-body">${{p.trim()}}</span>
      </div>`).join("");
  }}

  // Risk indicators bar chart
  if(pairs.risks){{
    const items=pairs.risks.split("|").filter(Boolean);
    const el=document.getElementById("risks");
    el.innerHTML="";
    items.forEach(item=>{{
      const parts=item.split(":"); const label=(parts[0]||"").trim(); const p=parseInt(parts[1])||0;
      const cls=p>=65?"hi":p>=35?"mid":"";
      const col=p>=65?"var(--red)":p>=35?"var(--amber)":"var(--green)";
      el.innerHTML+=`<div class="ritem">
        <div class="rrow"><span>${{label}}</span><span style="color:${{col}};font-weight:600">${{p}}%</span></div>
        <div class="rtrack"><div class="rfill ${{cls}}" style="width:${{p}}%"></div></div>
      </div>`;
    }});
  }}
}}

// Fallback when model skips DATA block — extract what we can from the text
function inferAnalysisFromText(text){{
  const lower=text.toLowerCase();
  const symptomWords=["pain","fever","fatigue","headache","cough","nausea","vomit","diarrhoea",
    "breathless","dizzy","weakness","swelling","rash","itch","cold","throat","stomach","chest"];
  const found=symptomWords.filter(w=>lower.includes(w));
  if(found.length>0){{ sympCount=Math.max(sympCount,found.length); document.getElementById("vSymp").textContent=sympCount; }}
  const hasMeds=lower.includes("mg")||lower.includes("tablet")||lower.includes("capsule")||lower.includes("syrup");
  if(hasMeds||found.length>0){{
    // Confidence floor is 80% when we have symptoms — never show the old hardcoded 65%
    if(confPct==="—"){{ confPct="80%"; document.getElementById("vConf").textContent=confPct; }}
    if(riskLvl==="—"){{ riskLvl="LOW"; const v=document.getElementById("vRisk"); v.textContent="LOW"; v.style.color="var(--green)"; }}
  }}
}}

// ═══════════════════════════════════════════════════════════
//   SESSION PERSISTENCE
// ═══════════════════════════════════════════════════════════
function saveSession(){{
  try{{
    localStorage.setItem(SESSION_KEY, JSON.stringify({{
      history, findings, labTests, medicines,
      sympList, dietList, precList,
      riskLvl, confPct, sympCount, exCount,
      savedAt: Date.now()
    }}));
  }}catch(_){{}}
}}

// ═══════════════════════════════════════════════════════════
//   HISTORY LOG
// ═══════════════════════════════════════════════════════════
function addHistoryRow(role,text,isDr=false){{
  const el=document.getElementById("histLog");
  if(el.children.length===1&&el.children[0].style.color){{
    el.innerHTML=""; // clear placeholder
  }}
  const d=document.createElement("div");
  d.className="hist-item";
  const short=text.length>120?text.slice(0,120)+"…":text;
  d.innerHTML=`<div class="hist-role" style="color:${{isDr?"var(--accent)":"var(--green)"}}">
    ${{isDr?"DR.":"YOU"}}</div><div class="hist-txt">${{short}}</div>`;
  el.appendChild(d);
  el.scrollTop=el.scrollHeight;
}}

// ═══════════════════════════════════════════════════════════
//   CONTROLS
// ═══════════════════════════════════════════════════════════
function stopAll(){{
  stopMic(); stopSpk();
  setStatus("PAUSED","red"); toast("⏹ Paused");
}}
function clearSession(){{
  stopAll();
  localStorage.removeItem(SESSION_KEY);
  history=[]; exCount=0; sympCount=0; findings=[]; labTests=[]; medicines=[]; 
  sympList=[]; dietList=[]; precList=[];
  riskLvl="—"; confPct="—";
  document.getElementById("vTurns").textContent="0";
  document.getElementById("vSymp").textContent="0";
  document.getElementById("vRisk").textContent="—";
  document.getElementById("vConf").textContent="—";
  document.getElementById("rxCard").style.display="none";
  document.getElementById("rxPlaceholder").style.display="block";
  document.getElementById("sympTagsWrap").style.display="none";
  document.getElementById("sympTags").innerHTML="";
  document.getElementById("quickMedsWrap").style.display="none";
  document.getElementById("quickMeds").innerHTML="";
  document.getElementById("quickLabsWrap").style.display="none";
  document.getElementById("quickLabs").innerHTML="";
  ["rxDiagSection","rxMedSection","rxLabSection","rxDietSection","rxPrecSection"].forEach(id=>{{
    document.getElementById(id).style.display="none";
  }});
  document.getElementById("histLog").innerHTML="<div style='color:var(--muted);font-size:.67rem;font-family:Space Mono,monospace;padding:6px 0'>No messages yet</div>";
  sesStart=Date.now();
  setTimeout(()=>speak("Session cleared. I am ready for a fresh consultation. Please tell me your symptoms."),300);
}}

// ═══════════════════════════════════════════════════════════
//   REPORT MODAL
// ═══════════════════════════════════════════════════════════
function openReport(){{
  if(!history.length){{ toast("⚠ No consultation data yet"); return; }}
  const modal=document.getElementById("reportModal");

  const now=new Date().toLocaleString("en-IN");
  document.getElementById("rpt-meta").textContent=
    "Generated: "+now+" · Model: "+MODEL+" · Session: "+exCount+" exchanges";

  // Summary tiles
  document.getElementById("rpt-summary").innerHTML=`
    <div class="modal-tile"><div class="ml">Risk Level</div><div class="mv" style="color:${{riskLvl==="HIGH"?"var(--red)":riskLvl==="MEDIUM"?"var(--amber)":"var(--green)"}}">
      ${{riskLvl}}</div></div>
    <div class="modal-tile"><div class="ml">Confidence</div><div class="mv">${{confPct}}</div></div>
    <div class="modal-tile"><div class="ml">Symptoms</div><div class="mv">${{sympCount}}</div></div>
    <div class="modal-tile"><div class="ml">Exchanges</div><div class="mv">${{exCount}}</div></div>
    <div class="modal-tile"><div class="ml">AI Model</div><div class="mv" style="font-size:.9rem;color:#a78bfa">${{MODEL}}</div></div>
    <div class="modal-tile"><div class="ml">Duration</div><div class="mv" style="font-size:.85rem">
      ${{document.getElementById("sesClk").textContent}}</div></div>`;

  // Prescription card in report — always pull from the global arrays (most up-to-date)
  const fe=document.getElementById("rpt-findings");
  let findHtml="";
  if(findings.length){{
    findHtml+=`<div class="rpt-rx-head">🔬 Clinical Assessment</div>`;
    findHtml+=findings.map(f=>`<div class="finding">🔬 ${{f}}</div>`).join("");
  }}
  if(medicines.length){{
    findHtml+=`<div class="rpt-rx-head" style="color:var(--green);border-color:rgba(52,211,153,.2)">℞ Medications</div>`;
    findHtml+=medicines.map((m,i)=>`<div class="finding" style="border-left-color:var(--green)">💊 <b style="color:#e8f4ff">${{i+1}}.</b> <span style="color:#6ee7b7">${{m}}</span></div>`).join("");
  }}
  if(labTests.length){{
    findHtml+=`<div class="rpt-rx-head" style="color:var(--amber);border-color:rgba(251,191,36,.2)">🧪 Investigations</div>`;
    findHtml+=labTests.map((t,i)=>`<div class="finding" style="border-left-color:var(--amber)">🧪 <b style="color:#e8f4ff">${{i+1}}.</b> <span style="color:#fcd34d">${{t}}</span></div>`).join("");
  }}
  // diet and precautions from global arrays (not DOM)
  const dietItems=dietList.map(d=>d.trim()).filter(Boolean);
  const precItems=precList.map(p=>p.trim()).filter(Boolean);
  if(dietItems.length){{
    findHtml+=`<div class="rpt-rx-head" style="color:#6ee7b7;border-color:rgba(110,231,183,.2)">🥗 Diet & Nutrition</div>`;
    findHtml+=dietItems.map(d=>`<div class="finding" style="border-left-color:#6ee7b7">🥗 <span style="color:#a7f3d0">${{d}}</span></div>`).join("");
  }}
  if(precItems.length){{
    findHtml+=`<div class="rpt-rx-head" style="color:var(--red);border-color:rgba(239,68,68,.2)">⚠️ Precautions</div>`;
    findHtml+=precItems.map(p=>`<div class="finding" style="border-left-color:var(--red)">⚠️ <span style="color:#fca5a5">${{p}}</span></div>`).join("");
  }}
  fe.innerHTML=findHtml||"<div style='color:var(--muted);font-size:.72rem'>Continue the consultation to generate prescription data.</div>";

  // Transcript
  const te=document.getElementById("rpt-transcript");
  te.innerHTML=history.map((h,i)=>{{
    const isDr=h.r==="assistant";
    return `<div class="rpt-msg ${{isDr?"":"patient"}}">
      <div class="rpt-role">${{isDr?"Dr. Manjot":"Patient"}}</div>
      <div class="rpt-txt">${{h.c}}</div>
    </div>`;
  }}).join("");

  modal.classList.add("vis");
}}
function closeReport(){{
  document.getElementById("reportModal").classList.remove("vis");
}}

function downloadTXT(){{
  const now=new Date().toLocaleString("en-IN");
  const dur=document.getElementById("sesClk").textContent;
  const dietItems=dietList.map(d=>d.trim()).filter(Boolean);
  const precItems=precList.map(p=>p.trim()).filter(Boolean);
  const patientTurns=history.filter(h=>h.r==="user").map(h=>h.c).join(", ");
  const sympSummary=patientTurns.slice(0,200)||(sympCount+" symptom(s) detected");
  const lines=[
    "╔══════════════════════════════════════════════════════════╗",
    "║          DR. MANJOT SINGH — AI MEDICAL CONSULTATION     ║",
    "║          MBBS · MD (Internal Medicine) · Cardiology     ║",
    "║                  Confidential Prescription              ║",
    "╚══════════════════════════════════════════════════════════╝",
    "",
    "REPORT DATE    : "+now,
    "AI MODEL       : "+MODEL+" (Ollama Local)",
    "SESSION TIME   : "+dur,
    "TOTAL EXCHANGES: "+exCount,
    "RISK LEVEL     : "+riskLvl,
    "CONFIDENCE     : "+confPct,
    "",
    "CHIEF COMPLAINT / SYMPTOMS:",
    "  "+sympSummary,
    "",
    "══════════════════════════════════════════════════════════",
    "                  CLINICAL ASSESSMENT",
    "══════════════════════════════════════════════════════════",
    "",
    findings.length
      ? findings.map((f,i)=>"  "+(i+1)+". "+f).join("\\n")
      : "  Pending — continue consultation for full assessment.",
    "",
    "══════════════════════════════════════════════════════════",
    "                  PRESCRIPTION  ℞",
    "══════════════════════════════════════════════════════════",
    "",
    medicines.length
      ? medicines.map((m,i)=>"  Rx"+(i+1)+". "+m).join("\\n")
      : "  No medications prescribed yet.",
    "",
    "══════════════════════════════════════════════════════════",
    "                  INVESTIGATIONS ORDERED",
    "══════════════════════════════════════════════════════════",
    "",
    labTests.length
      ? labTests.map((t,i)=>"  "+(i+1)+". "+t).join("\\n")
      : "  No investigations ordered yet.",
    "",
    "══════════════════════════════════════════════════════════",
    "                  DIET & NUTRITION",
    "══════════════════════════════════════════════════════════",
    "",
    dietItems.length
      ? dietItems.map(d=>"  • "+d).join("\\n")
      : "  No diet advice recorded.",
    "",
    "══════════════════════════════════════════════════════════",
    "                  PRECAUTIONS",
    "══════════════════════════════════════════════════════════",
    "",
    precItems.length
      ? precItems.map(p=>"  ⚠ "+p).join("\\n")
      : "  No precautions recorded.",
    "",
    "──────────────────────────────────────────────────────────",
    "                  CONSULTATION TRANSCRIPT",
    "──────────────────────────────────────────────────────────",
    "",
    ...history.map((h,i)=>{{
      const role=h.r==="assistant"?"DR. MANJOT":"PATIENT";
      const time=new Date(sesStart+i*30000).toLocaleTimeString("en-IN");
      return `[TURN ${{Math.floor(i/2)+1}}] ${{role}} (${{time}})\\n${{h.c}}\\n`;
    }}),
    "",
    "══════════════════════════════════════════════════════════",
    "IMPORTANT DISCLAIMER",
    "══════════════════════════════════════════════════════════",
    "This report is generated by an Artificial Intelligence",
    "system (Dr. Manjot AI) for EDUCATIONAL PURPOSES ONLY.",
    "",
    "• This does NOT constitute medical advice, diagnosis,",
    "  or treatment.",
    "• Always consult a qualified, licensed physician before",
    "  making any healthcare decisions.",
    "• In case of emergency, call your local emergency",
    "  services (India: 108 / 112) immediately.",
    "• Information may be inaccurate — AI systems can err.",
    "",
    "Generated by: Dr. Manjot AI Medical Intelligence v5.0",
    "Powered by: Ollama Local LLM · "+MODEL,
    "══════════════════════════════════════════════════════════",
  ];

  const blob=new Blob([lines.join("\\n")],{{type:"text/plain;charset=utf-8"}});
  const url=URL.createObjectURL(blob);
  Object.assign(document.createElement("a"),{{href:url,download:"DrManjot_Report_"+Date.now()+".txt"}}).click();
  URL.revokeObjectURL(url);
  toast("📄 Report downloaded!");
  speak("Your detailed medical report has been downloaded. Please review it with your physician.");
}}

// ═══════════════════════════════════════════════════════════
//   TOAST
// ═══════════════════════════════════════════════════════════
let tT=null;
function toast(msg){{
  const el=document.getElementById("toast");
  el.textContent=msg; el.classList.add("show");
  clearTimeout(tT); tT=setTimeout(()=>el.classList.remove("show"),3500);
}}

// ═══════════════════════════════════════════════════════════
//   KEYBOARD
// ═══════════════════════════════════════════════════════════
document.addEventListener("keydown",e=>{{
  if(e.code==="Space"&&e.target===document.body){{e.preventDefault();toggleMic();}}
  if(e.code==="Escape") stopAll();
  if(e.code==="KeyR"&&e.ctrlKey){{e.preventDefault();openReport();}}
}});

window.addEventListener("resize",()=>{{
  const c=document.getElementById("ekgCanvas");
  const dpr=window.devicePixelRatio||1;
  const r=c.getBoundingClientRect();
  c.width=r.width*dpr; c.height=r.height*dpr;
  ekgCtx=c.getContext("2d");
  ekgCtx.scale(dpr,dpr);
}});

// Close modal on backdrop click
document.getElementById("reportModal").addEventListener("click",function(e){{
  if(e.target===this) closeReport();
}});
</script> 
</body>
</html>"""