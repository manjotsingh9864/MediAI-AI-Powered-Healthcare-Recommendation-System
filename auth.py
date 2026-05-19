"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   MediAI — auth.py  v2.0  (Industrial Level)                               ║
║   Complete Authentication & Authorization Layer                             ║
║   Features:                                                                 ║
║     ✅ Login / Register / Logout                                            ║
║     ✅ Role-based access (Admin / Doctor / Nurse / Patient)                 ║
║     ✅ Session token management                                             ║
║     ✅ Account lockout after 5 failed attempts                              ║
║     ✅ Profile update & password change                                     ║
║     ✅ Admin user management panel                                          ║
║     ✅ Notification bell                                                    ║
║     ✅ Cinematic dark-mode UI                                               ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import streamlit as st
from datetime import datetime
from typing import Optional
import time

# Import database layer
from database import (
    verify_login, register_user, get_user,
    create_session, validate_session, logout_user,
    change_password, update_user_profile, admin_reset_password,
    toggle_user_active, delete_user, get_all_users, get_users_by_role,
    get_notifications, mark_notifications_read, get_unread_notification_count,
    get_prediction_stats, get_vitals, get_medications,
    log_activity, add_notification, get_admin_stats, get_activity_log,
    save_feedback,
)

# ─────────────────────────────────────────────────────────────────────────────
#  ROLE CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
ROLE_CONFIG = {
    "admin": {
        "icon":  "🛡️",
        "color": "#ef4444",
        "label": "Administrator",
        "tabs":  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],   # all tabs
    },
    "doctor": {
        "icon":  "👨‍⚕️",
        "color": "#3b82f6",
        "label": "Doctor",
        "tabs":  [0, 1, 2, 3, 4, 7, 8, 9, 10],
    },
    "nurse": {
        "icon":  "🩺",
        "color": "#10b981",
        "label": "Nurse",
        "tabs":  [0, 1, 2, 4, 7, 8],
    },
    "patient": {
        "icon":  "🧑‍🤝‍🧑",
        "color": "#8b5cf6",
        "label": "Patient",
        "tabs":  [0, 1, 2, 4, 7, 8, 9],
    },
    "user": {
        "icon":  "👤",
        "color": "#6b7280",
        "label": "User",
        "tabs":  [0, 1, 2, 4, 8],
    },
}


# ══════════════════════════════════════════════════════════════════════════════
#   CSS INJECTION — CINEMATIC DARK MEDICAL UI
# ══════════════════════════════════════════════════════════════════════════════
def _inject_auth_css() -> None:
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500;600&display=swap');

    /* ── Global Reset ── */
    html, body, [data-testid="stAppViewContainer"],
    [data-testid="stMain"], .main {
        background: #060a12 !important;
        font-family: 'DM Sans', sans-serif !important;
    }
    header[data-testid="stHeader"] { display: none !important; }
    [data-testid="stSidebar"] { display: none !important; }
    .block-container { padding: 0 !important; max-width: 100% !important; }

    /* ── Auth wrapper ── */
    .auth-page {
        min-height: 100vh;
        background: #060a12;
        display: flex;
        align-items: center;
        justify-content: center;
        position: relative;
        overflow: hidden;
    }

    /* Animated mesh background */
    .auth-bg {
        position: fixed;
        inset: 0;
        z-index: 0;
        background: #060a12;
    }
    .auth-grid {
        position: fixed;
        inset: 0;
        z-index: 0;
        background-image:
            linear-gradient(rgba(59,130,246,.04) 1px, transparent 1px),
            linear-gradient(90deg, rgba(59,130,246,.04) 1px, transparent 1px);
        background-size: 48px 48px;
    }

    /* ── Auth card ── */
    .auth-card {
        position: relative;
        z-index: 10;
        background: rgba(10, 16, 34, 0.92);
        border: 1px solid rgba(59,130,246,.2);
        border-radius: 28px;
        padding: 48px 52px;
        width: min(520px, 96vw);
        box-shadow:
            0 0 0 1px rgba(255,255,255,.03),
            0 32px 80px rgba(0,0,0,.7),
            0 0 80px rgba(59,130,246,.07);
        backdrop-filter: blur(24px);
    }

    /* ── Logo area ── */
    .auth-logo {
        text-align: center;
        margin-bottom: 36px;
    }
    .auth-logo-icon {
        font-size: 3.2rem;
        display: block;
        margin-bottom: 8px;
        filter: drop-shadow(0 0 20px rgba(59,130,246,.6));
        animation: iconFloat 4s ease-in-out infinite;
    }
    @keyframes iconFloat {
        0%, 100% { transform: translateY(0); }
        50%       { transform: translateY(-8px); }
    }
    .auth-logo-title {
        font-family: 'Syne', sans-serif;
        font-size: 2.1rem;
        font-weight: 800;
        background: linear-gradient(135deg, #3b82f6, #8b5cf6, #10b981);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        letter-spacing: -0.5px;
        margin: 0;
    }
    .auth-logo-sub {
        font-size: .82rem;
        color: rgba(148,163,184,.6);
        margin-top: 4px;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        font-weight: 500;
    }

    /* ── Tab pills (Login / Register) ── */
    .auth-tabs {
        display: flex;
        gap: 6px;
        background: rgba(255,255,255,.04);
        border-radius: 14px;
        padding: 5px;
        margin-bottom: 32px;
    }
    .auth-tab {
        flex: 1;
        text-align: center;
        padding: 10px;
        border-radius: 10px;
        font-size: .88rem;
        font-weight: 600;
        cursor: pointer;
        transition: all .22s;
        color: rgba(148,163,184,.7);
        border: 1.5px solid transparent;
    }
    .auth-tab.active {
        background: linear-gradient(135deg, #1e3a8a, #4c1d95);
        color: #e2e8f0;
        border-color: rgba(59,130,246,.3);
        box-shadow: 0 4px 16px rgba(59,130,246,.2);
    }

    /* ── Input fields ── */
    .stTextInput > div > div > input,
    .stSelectbox > div > div,
    .stTextArea > div > div > textarea {
        background: rgba(15,23,42,.8) !important;
        border: 1.5px solid rgba(51,65,85,.8) !important;
        border-radius: 12px !important;
        color: #e2e8f0 !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: .92rem !important;
        transition: border-color .18s, box-shadow .18s !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #3b82f6 !important;
        box-shadow: 0 0 0 3px rgba(59,130,246,.15) !important;
    }
    .stTextInput label, .stSelectbox label, .stTextArea label,
    [data-testid="stWidgetLabel"] {
        color: rgba(148,163,184,.9) !important;
        font-size: .82rem !important;
        font-weight: 600 !important;
        letter-spacing: .02em !important;
    }

    /* ── Buttons ── */
    .stButton > button {
        background: linear-gradient(135deg, #1e40af, #6d28d9) !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 12px 24px !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: .92rem !important;
        font-weight: 700 !important;
        width: 100% !important;
        transition: all .22s !important;
        letter-spacing: .02em !important;
        box-shadow: 0 4px 20px rgba(59,130,246,.3) !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 32px rgba(59,130,246,.45) !important;
        filter: brightness(1.08) !important;
    }
    .stButton > button:active { transform: translateY(0) !important; }

    /* ── Streamlit alert boxes ── */
    .stAlert { border-radius: 12px !important; }

    /* ── Role badge ── */
    .role-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .04em;
        text-transform: uppercase;
    }

    /* ── Top navbar ── */
    .mediai-navbar {
        position: sticky;
        top: 0;
        z-index: 999;
        background: rgba(6,10,18,.96);
        border-bottom: 1px solid rgba(59,130,246,.12);
        backdrop-filter: blur(20px);
        padding: 0 28px;
        height: 62px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 4px 24px rgba(0,0,0,.4);
    }
    .nav-brand {
        font-family: 'Syne', sans-serif;
        font-size: 1.4rem;
        font-weight: 800;
        background: linear-gradient(135deg, #3b82f6, #8b5cf6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin: 0;
    }
    .nav-user-info {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: .85rem;
        color: #94a3b8;
    }
    .nav-avatar {
        width: 38px;
        height: 38px;
        border-radius: 50%;
        background: linear-gradient(135deg, #1e40af, #6d28d9);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
        box-shadow: 0 0 16px rgba(59,130,246,.35);
        border: 2px solid rgba(59,130,246,.3);
        flex-shrink: 0;
    }
    .notif-bell {
        position: relative;
        font-size: 1.2rem;
        cursor: pointer;
    }
    .notif-count {
        position: absolute;
        top: -6px;
        right: -8px;
        background: #ef4444;
        color: white;
        border-radius: 50%;
        width: 16px;
        height: 16px;
        font-size: .6rem;
        font-weight: 700;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    /* ── Profile card ── */
    .profile-card {
        background: linear-gradient(135deg, rgba(10,16,34,.9), rgba(15,23,42,.9));
        border: 1px solid rgba(59,130,246,.18);
        border-radius: 20px;
        padding: 28px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px rgba(0,0,0,.3);
        position: relative;
        overflow: hidden;
    }
    .profile-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        background: linear-gradient(90deg, #3b82f6, #8b5cf6, #10b981);
    }

    /* ── Admin user table ── */
    .user-row {
        background: rgba(15,23,42,.6);
        border: 1px solid rgba(51,65,85,.5);
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 12px;
        transition: all .18s;
    }
    .user-row:hover {
        border-color: rgba(59,130,246,.3);
        background: rgba(15,23,42,.9);
    }

    /* ── Divider ── */
    .auth-divider {
        text-align: center;
        position: relative;
        margin: 20px 0;
        color: rgba(100,116,139,.5);
        font-size: .78rem;
        letter-spacing: .08em;
    }
    .auth-divider::before, .auth-divider::after {
        content: '';
        position: absolute;
        top: 50%;
        width: 40%;
        height: 1px;
        background: rgba(51,65,85,.5);
    }
    .auth-divider::before { left: 0; }
    .auth-divider::after  { right: 0; }

    /* ── Stat card ── */
    .auth-stat {
        background: rgba(15,23,42,.7);
        border: 1px solid rgba(51,65,85,.4);
        border-radius: 14px;
        padding: 18px;
        text-align: center;
    }
    .auth-stat-val {
        font-family: 'Syne', sans-serif;
        font-size: 1.8rem;
        font-weight: 800;
        color: #3b82f6;
    }
    .auth-stat-lbl {
        font-size: .72rem;
        color: rgba(100,116,139,.8);
        text-transform: uppercase;
        letter-spacing: .08em;
        margin-top: 2px;
    }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 4px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(59,130,246,.25); border-radius: 4px; }
    </style>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#   SESSION HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def _set_session(user: dict) -> None:
    """Write user data into Streamlit session_state."""
    token = create_session(user["username"])
    st.session_state["auth_token"]    = token
    st.session_state["logged_in"]     = True
    st.session_state["user"]          = user["username"]
    st.session_state["user_name"]     = user["full_name"]
    st.session_state["user_email"]    = user.get("email", "")
    st.session_state["role"]          = user["role"]
    st.session_state["user_id"]       = user["id"]
    st.session_state["login_time"]    = datetime.now().strftime("%H:%M")


def _clear_session() -> None:
    """Wipe auth-related keys from session_state."""
    token = st.session_state.get("auth_token")
    if token:
        logout_user(token)
    for key in [
        "auth_token", "logged_in", "user", "user_name",
        "user_email", "role", "user_id", "login_time",
        "sidebar_selected_tab", "history",
    ]:
        st.session_state.pop(key, None)


def is_logged_in() -> bool:
    """Check if a valid session exists."""
    if not st.session_state.get("logged_in"):
        return False
    token = st.session_state.get("auth_token")
    if not token:
        return False
    user = validate_session(token)
    if not user:
        _clear_session()
        return False
    return True


def current_user() -> Optional[dict]:
    """Return current user dict from DB, or None."""
    username = st.session_state.get("user")
    if username:
        return get_user(username)
    return None


def require_role(*roles: str) -> bool:
    """Return True if logged-in user has one of the given roles."""
    return st.session_state.get("role") in roles


# ══════════════════════════════════════════════════════════════════════════════
#   LOGIN FORM
# ══════════════════════════════════════════════════════════════════════════════
def _render_login_form() -> None:
    with st.form("login_form", clear_on_submit=False):
        st.markdown(
            "<p style='color:rgba(148,163,184,.7);font-size:.82rem;"
            "margin-bottom:20px;text-align:center'>"
            "Sign in to access your MediAI dashboard</p>",
            unsafe_allow_html=True
        )
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input("Password", type="password",
                                 placeholder="Enter your password")

        # Demo credentials hint
        st.markdown("""
        <div style='background:rgba(59,130,246,.07);border:1px solid rgba(59,130,246,.15);
        border-radius:10px;padding:10px 14px;margin:8px 0;font-size:.75rem;
        color:rgba(148,163,184,.7);'>
        <b style='color:#3b82f6'>Demo accounts:</b><br>
        🛡️ admin / Admin@123 &nbsp;·&nbsp;
        👨‍⚕️ doctor / Doctor@123 &nbsp;·&nbsp;
        🧑 patient / Patient@123
        </div>""", unsafe_allow_html=True)

        submitted = st.form_submit_button("🔐 Sign In", use_container_width=True)

        if submitted:
            if not username.strip() or not password:
                st.error("Please enter both username and password.")
                return

            with st.spinner("Authenticating…"):
                user = verify_login(username.strip(), password)

            if user:
                _set_session(user)
                role_cfg = ROLE_CONFIG.get(user["role"], ROLE_CONFIG["user"])
                st.success(
                    f"Welcome back, **{user['full_name']}**! "
                    f"{role_cfg['icon']} {role_cfg['label']}"
                )
                time.sleep(0.6)
                st.rerun()
            else:
                # Give informative error without revealing lockout details
                u = get_user(username.strip())
                if u and u.get("locked_until"):
                    st.error(
                        "🔒 Account temporarily locked due to multiple failed attempts. "
                        "Please try again in 30 minutes or contact admin."
                    )
                elif u and not u["is_active"]:
                    st.error("❌ Account deactivated. Please contact the administrator.")
                else:
                    st.error("❌ Invalid username or password.")


# ══════════════════════════════════════════════════════════════════════════════
#   REGISTER FORM
# ══════════════════════════════════════════════════════════════════════════════
def _render_register_form() -> None:
    with st.form("register_form", clear_on_submit=False):
        st.markdown(
            "<p style='color:rgba(148,163,184,.7);font-size:.82rem;"
            "margin-bottom:20px;text-align:center'>"
            "Create your MediAI account</p>",
            unsafe_allow_html=True
        )

        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full Name *", placeholder="Dr. Amandeep Singh")
        with col2:
            username = st.text_input("Username *", placeholder="amandeep_s")

        col3, col4 = st.columns(2)
        with col3:
            email = st.text_input("Email", placeholder="you@hospital.com")
        with col4:
            phone = st.text_input("Phone", placeholder="+91-XXXXXXXXXX")

        role = st.selectbox(
            "Account Type *",
            ["patient", "doctor", "nurse", "user"],
            format_func=lambda r: {
                "patient": "🧑 Patient",
                "doctor":  "👨‍⚕️ Doctor",
                "nurse":   "🩺 Nurse",
                "user":    "👤 General User"
            }.get(r, r)
        )

        if role == "doctor":
            col5, col6 = st.columns(2)
            with col5:
                department = st.text_input("Department", placeholder="Cardiology")
            with col6:
                specialization = st.text_input("Qualification", placeholder="MBBS, MD")
        else:
            department = ""
            specialization = ""

        col7, col8 = st.columns(2)
        with col7:
            password = st.text_input("Password *", type="password",
                                     placeholder="Min 8 chars, A-Z, 0-9, !@#")
        with col8:
            confirm_pw = st.text_input("Confirm Password *", type="password",
                                       placeholder="Re-enter password")

        st.markdown("""
        <p style='font-size:.72rem;color:rgba(100,116,139,.7);margin:4px 0 12px'>
        Password must be 8+ chars with uppercase, lowercase, digit & special character.
        </p>""", unsafe_allow_html=True)

        submitted = st.form_submit_button("✅ Create Account", use_container_width=True)

        if submitted:
            # Client-side validation
            if not full_name.strip() or not username.strip() or not password:
                st.error("Please fill in all required fields (*).")
                return
            if password != confirm_pw:
                st.error("Passwords do not match.")
                return

            with st.spinner("Creating account…"):
                ok, msg = register_user(
                    username=username.strip(),
                    password=password,
                    full_name=full_name.strip(),
                    role=role,
                    email=email.strip(),
                    phone=phone.strip(),
                    department=department,
                    specialization=specialization
                )

            if ok:
                st.success(f"✅ {msg} Please switch to the **Sign In** tab.")
            else:
                st.error(f"❌ {msg}")


# ══════════════════════════════════════════════════════════════════════════════
#   MAIN AUTH PAGE
# ══════════════════════════════════════════════════════════════════════════════
def render_login() -> None:
    """
    Render the full authentication page.
    Call this at the top of app.py when user is not logged in.

    Usage:
        from auth import render_login, is_logged_in
        if not is_logged_in():
            render_login()
            st.stop()
    """
    _inject_auth_css()

    # Animated background
        # Load s.png as base64
    import base64
    try:
        with open("s.png", "rb") as f:
            bg_b64 = base64.b64encode(f.read()).decode()
        bg_style = f"url('data:image/png;base64,{bg_b64}')"
    except Exception:
        bg_style = "none"

    st.markdown(f"""
    <style>
    .auth-bg {{
        position: fixed;
        inset: 0;
        z-index: 0;
        background-image: {bg_style};
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        filter: brightness(0.35);
    }}
    </style>
    <div class="auth-bg"></div>
    <div class="auth-grid"></div>
    """, unsafe_allow_html=True)
    

    # Center the card
    _, center, _ = st.columns([1, 2, 1])

    with center:
        # Logo
        st.markdown("""
        <div class="auth-logo">
            <span class="auth-logo-icon">🩺</span>
            <h1 class="auth-logo-title">MediAI</h1>
            <p class="auth-logo-sub">AI Medical Recommendation System</p>
        </div>
        """, unsafe_allow_html=True)

        # Tab state
        if "auth_tab" not in st.session_state:
            st.session_state["auth_tab"] = "login"

        col_login, col_reg = st.columns(2)
        with col_login:
            if st.button(
                "🔐 Sign In",
                key="tab_login",
                use_container_width=True,
                type="primary" if st.session_state["auth_tab"] == "login" else "secondary"
            ):
                st.session_state["auth_tab"] = "login"
                st.rerun()
        with col_reg:
            if st.button(
                "📝 Register",
                key="tab_register",
                use_container_width=True,
                type="primary" if st.session_state["auth_tab"] == "register" else "secondary"
            ):
                st.session_state["auth_tab"] = "register"
                st.rerun()

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

        # Render active tab
        if st.session_state["auth_tab"] == "login":
            _render_login_form()
        else:
            _render_register_form()

        # Footer
        st.markdown("""
        <div style='text-align:center;margin-top:28px;
        font-size:.72rem;color:rgba(100,116,139,.5);'>
            🔒 Secured · For educational & research use only<br>
            <span style='color:rgba(100,116,139,.35)'>MediAI v2.0 © 2024</span>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#   TOP NAVIGATION BAR (shown after login)
# ══════════════════════════════════════════════════════════════════════════════
def render_navbar() -> None:
    """
    Render the sticky top navigation bar.
    Call this at the top of every authenticated page.
    """
    user = st.session_state.get("user", "?")
    name = st.session_state.get("user_name", user)
    role = st.session_state.get("role", "user")
    role_cfg = ROLE_CONFIG.get(role, ROLE_CONFIG["user"])

    unread = get_unread_notification_count(user)
    notif_badge = (
        f'<span class="notif-count">{unread}</span>'
        if unread > 0 else ""
    )

    short_name = name.split()[0] if name else user
    login_time = st.session_state.get("login_time", "")

    st.markdown(f"""
    <div class="mediai-navbar">
        <div style="display:flex;align-items:center;gap:14px">
            <span style="font-size:1.6rem;filter:drop-shadow(0 0 12px #3b82f6)">🩺</span>
            <h1 class="nav-brand">MediAI</h1>
        </div>
        <div class="nav-user-info">
            <span style="font-size:.75rem;color:rgba(100,116,139,.5)">
                Logged in {login_time}
            </span>
            <div class="notif-bell">🔔{notif_badge}</div>
            <span style="background:rgba(15,23,42,.8);border:1px solid rgba(51,65,85,.6);
            border-radius:8px;padding:3px 10px;font-size:.78rem;
            color:{role_cfg['color']};font-weight:700;">
                {role_cfg['icon']} {role_cfg['label']}
            </span>
            <div class="nav-avatar">{role_cfg['icon']}</div>
            <span style="color:#e2e8f0;font-weight:600">{short_name}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#   PROFILE PAGE
# ══════════════════════════════════════════════════════════════════════════════
def render_profile_page() -> None:
    """Full profile management page."""
    _inject_auth_css()
    username = st.session_state.get("user")
    user = get_user(username)
    if not user:
        st.error("User not found.")
        return

    role_cfg = ROLE_CONFIG.get(user["role"], ROLE_CONFIG["user"])

    # ── Profile header ────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="profile-card">
        <div style="display:flex;align-items:center;gap:18px;margin-bottom:16px">
            <div style="width:64px;height:64px;border-radius:50%;
            background:linear-gradient(135deg,#1e40af,#6d28d9);
            display:flex;align-items:center;justify-content:center;
            font-size:2rem;box-shadow:0 0 24px rgba(59,130,246,.4);
            border:2px solid rgba(59,130,246,.3);">
                {role_cfg['icon']}
            </div>
            <div>
                <h2 style="margin:0;font-family:'Syne',sans-serif;
                font-size:1.5rem;font-weight:800;color:#e2e8f0;">
                    {user['full_name']}
                </h2>
                <div style="display:flex;gap:8px;margin-top:6px;flex-wrap:wrap">
                    <span class="role-badge" style="background:rgba(59,130,246,.12);
                    color:{role_cfg['color']};border:1px solid {role_cfg['color']}33;">
                        {role_cfg['icon']} {role_cfg['label']}
                    </span>
                    <span style="font-size:.78rem;color:rgba(100,116,139,.6);">
                        @{user['username']} · Member since {user['created_at'][:10]}
                    </span>
                </div>
            </div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px">
            <div class="auth-stat">
                <div class="auth-stat-val">{user['login_count']}</div>
                <div class="auth-stat-lbl">Total Logins</div>
            </div>
            <div class="auth-stat">
                <div class="auth-stat-val">{user.get('last_login','—')[:10] if user.get('last_login') else '—'}</div>
                <div class="auth-stat-lbl">Last Login</div>
            </div>
            <div class="auth-stat">
                <div class="auth-stat-val">{'✅' if user['is_active'] else '❌'}</div>
                <div class="auth-stat-lbl">Account Status</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs([
        "📝 Edit Profile", "🔒 Change Password",
        "🔔 Notifications", "📊 My Stats"
    ])

    # ── Tab 1: Edit profile ───────────────────────────────────────────────────
    with tab1:
        with st.form("edit_profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                full_name = st.text_input("Full Name", value=user.get("full_name",""))
                email     = st.text_input("Email",     value=user.get("email","") or "")
                phone     = st.text_input("Phone",     value=user.get("phone","") or "")
                blood_grp = st.selectbox(
                    "Blood Group",
                    ["", "A+","A-","B+","B-","O+","O-","AB+","AB-"],
                    index=(["","A+","A-","B+","B-","O+","O-","AB+","AB-"]
                           .index(user.get("blood_group","") or ""))
                )
            with c2:
                gender = st.selectbox(
                    "Gender",
                    ["", "Male","Female","Other"],
                    index=(["","Male","Female","Other"]
                           .index(user.get("gender","") or ""))
                )
                dob     = st.text_input("Date of Birth (YYYY-MM-DD)",
                                        value=user.get("date_of_birth","") or "")
                dept    = st.text_input("Department",
                                        value=user.get("department","") or "")
                spec    = st.text_input("Specialization",
                                        value=user.get("specialization","") or "")
            address = st.text_area("Address", value=user.get("address","") or "",
                                   height=70)
            emg_contact = st.text_input("Emergency Contact (Name & Phone)",
                                        value=user.get("emergency_contact","") or "")

            if st.form_submit_button("💾 Save Changes", use_container_width=True):
                ok, msg = update_user_profile(username, {
                    "full_name": full_name, "email": email, "phone": phone,
                    "blood_group": blood_grp, "gender": gender,
                    "date_of_birth": dob, "department": dept,
                    "specialization": spec, "address": address,
                    "emergency_contact": emg_contact
                })
                if ok:
                    st.success(msg)
                    st.session_state["user_name"] = full_name
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(msg)

    # ── Tab 2: Change password ─────────────────────────────────────────────────
    with tab2:
        with st.form("change_pw_form"):
            old_pw  = st.text_input("Current Password", type="password")
            new_pw  = st.text_input("New Password",     type="password",
                                    placeholder="Min 8 chars, A-Z, 0-9, !@#")
            conf_pw = st.text_input("Confirm New Password", type="password")

            st.markdown("""
            <ul style='font-size:.78rem;color:rgba(100,116,139,.7);margin:4px 0 14px;
            padding-left:18px;'>
                <li>At least 8 characters</li>
                <li>One uppercase + one lowercase letter</li>
                <li>One digit &amp; one special character</li>
            </ul>""", unsafe_allow_html=True)

            if st.form_submit_button("🔒 Update Password", use_container_width=True):
                if new_pw != conf_pw:
                    st.error("New passwords do not match.")
                else:
                    ok, msg = change_password(username, old_pw, new_pw)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

    # ── Tab 3: Notifications ───────────────────────────────────────────────────
    with tab3:
        notifs = get_notifications(username, limit=30)
        if not notifs:
            st.info("No notifications yet.")
        else:
            if st.button("✅ Mark All as Read"):
                mark_notifications_read(username)
                st.rerun()
            for n in notifs:
                color_map = {
                    "info": "#3b82f6", "success": "#10b981",
                    "warning": "#f59e0b", "danger": "#ef4444"
                }
                icon_map = {
                    "info": "ℹ️", "success": "✅",
                    "warning": "⚠️", "danger": "🚨"
                }
                color = color_map.get(n["type"], "#3b82f6")
                icon  = icon_map.get(n["type"], "ℹ️")
                opacity = "1" if not n["is_read"] else "0.55"
                st.markdown(f"""
                <div style="background:rgba(15,23,42,.7);border:1px solid {color}33;
                border-left:3px solid {color};border-radius:10px;
                padding:12px 16px;margin-bottom:8px;opacity:{opacity};">
                    <div style="font-weight:700;color:#e2e8f0;font-size:.9rem;
                    margin-bottom:3px">{icon} {n['title']}</div>
                    <div style="color:rgba(148,163,184,.8);font-size:.82rem">
                        {n['message']}
                    </div>
                    <div style="font-size:.7rem;color:rgba(100,116,139,.5);margin-top:6px">
                        {n['created_at']}
                    </div>
                </div>
                """, unsafe_allow_html=True)

    # ── Tab 4: My stats ────────────────────────────────────────────────────────
    with tab4:
        stats = get_prediction_stats(user_id=username)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Predictions", stats["total"])
        c2.metric("Avg Confidence",    f"{stats['avg_confidence']}%")
        c3.metric("Unique Diseases",   len(stats["top_diseases"]))

        if stats["top_diseases"]:
            st.markdown("**Top Predicted Diseases**")
            for d in stats["top_diseases"][:5]:
                st.markdown(f"""
                <div style="background:rgba(15,23,42,.6);border:1px solid rgba(51,65,85,.4);
                border-radius:10px;padding:10px 16px;margin-bottom:6px;
                display:flex;justify-content:space-between;align-items:center;">
                    <span style="color:#e2e8f0;font-weight:600">{d['prognosis']}</span>
                    <span style="background:rgba(59,130,246,.15);color:#3b82f6;
                    border-radius:20px;padding:2px 12px;font-size:.78rem;font-weight:700">
                        {d['cnt']} times
                    </span>
                </div>
                """, unsafe_allow_html=True)

        # Feedback section
        st.markdown("---")
        st.markdown("**Rate this Platform**")
        with st.form("feedback_form_profile"):
            module = st.selectbox("Module",
                ["General", "Symptom Checker", "Disease Explorer",
                 "Medical Image Analyzer", "AI Voice Doctor", "Hospital Finder"])
            rating = st.slider("Rating", 1, 5, 4)
            comment = st.text_area("Comment (optional)", height=70)
            if st.form_submit_button("Submit Feedback"):
                save_feedback(username, module, rating, comment)
                st.success("Thank you for your feedback! ⭐")


# ══════════════════════════════════════════════════════════════════════════════
#   ADMIN USER MANAGEMENT PANEL
# ══════════════════════════════════════════════════════════════════════════════
def render_admin_panel() -> None:
    """Full admin management panel. Only for role='admin'."""
    if not require_role("admin"):
        st.error("🚫 Access denied. Admin only.")
        return

    _inject_auth_css()
    username = st.session_state.get("user", "admin")

    st.markdown("""
    <h2 style='font-family:Syne,sans-serif;font-size:1.8rem;font-weight:800;
    color:#e2e8f0;margin-bottom:4px'>🛡️ Admin Control Panel</h2>
    <p style='color:rgba(100,116,139,.7);font-size:.85rem;margin-bottom:20px'>
        User management, system stats & audit trail
    </p>""", unsafe_allow_html=True)

    # ── System Stats ──────────────────────────────────────────────────────────
    stats = get_admin_stats()
    cols = st.columns(7)
    metrics = [
        ("👤 Users",        stats["total_users"]),
        ("👨‍⚕️ Doctors",  stats["total_doctors"]),
        ("🧑 Patients",    stats["total_patients"]),
        ("🔮 Predictions", stats["total_predictions"]),
        ("🔬 Images",      stats["total_images"]),
        ("📅 Appointments",stats["total_appointments"]),
        ("⭐ Avg Rating",  stats["avg_rating"]),
    ]
    for col, (label, val) in zip(cols, metrics):
        col.metric(label, val)

    st.markdown("---")

    atab1, atab2, atab3, atab4, atab5 = st.tabs([
        "👥 Users", "➕ Add User",
        "📊 Recent Activity", "🏆 Top Diseases",
        "⚙️ System"
    ])

    # ── Tab 1: Users list ─────────────────────────────────────────────────────
    with atab1:
        search = st.text_input("🔍 Search users by name/email/role",
                               key="admin_search_users")
        all_users = get_all_users()
        if search:
            all_users = [
                u for u in all_users
                if search.lower() in u["username"].lower()
                or search.lower() in (u.get("full_name","")).lower()
                or search.lower() in (u.get("email","") or "").lower()
                or search.lower() in u.get("role","").lower()
            ]

        st.markdown(
            f"<p style='color:rgba(100,116,139,.6);font-size:.8rem'>"
            f"Showing {len(all_users)} users</p>",
            unsafe_allow_html=True
        )

        for u in all_users:
            rc = ROLE_CONFIG.get(u["role"], ROLE_CONFIG["user"])
            is_self = u["username"] == username
            status_color = "#10b981" if u["is_active"] else "#ef4444"

            with st.expander(
                f"{rc['icon']} {u['full_name']}  (@{u['username']})  "
                f"· {'🟢' if u['is_active'] else '🔴'}"
            ):
                c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
                with c1:
                    st.markdown(
                        f"**Email:** {u.get('email','—') or '—'}<br>"
                        f"**Role:** {rc['icon']} {rc['label']}<br>"
                        f"**Created:** {u['created_at'][:10]}",
                        unsafe_allow_html=True
                    )
                with c2:
                    st.markdown(
                        f"**Logins:** {u['login_count']}<br>"
                        f"**Last Login:** {(u.get('last_login') or '—')[:16]}<br>"
                        f"**Dept:** {u.get('department','—') or '—'}",
                        unsafe_allow_html=True
                    )
                with c3:
                    if not is_self:
                        btn_label = "🔴 Deactivate" if u["is_active"] else "🟢 Activate"
                        if st.button(btn_label, key=f"toggle_{u['username']}",
                                     use_container_width=True):
                            new_state = toggle_user_active(u["username"])
                            log_activity(
                                username, "ADMIN_TOGGLE_USER", "admin",
                                f"{'Activated' if new_state else 'Deactivated'} {u['username']}"
                            )
                            st.rerun()
                with c4:
                    if not is_self and u["role"] != "admin":
                        with st.form(f"reset_pw_{u['username']}"):
                            new_pw = st.text_input("New PW", type="password",
                                                   key=f"rpw_{u['username']}")
                            if st.form_submit_button("🔑 Reset PW"):
                                ok, msg = admin_reset_password(username,
                                                               u["username"], new_pw)
                                if ok:
                                    st.success(msg)
                                else:
                                    st.error(msg)

    # ── Tab 2: Add user ───────────────────────────────────────────────────────
    with atab2:
        with st.form("admin_add_user"):
            c1, c2 = st.columns(2)
            with c1:
                new_un  = st.text_input("Username *")
                new_fn  = st.text_input("Full Name *")
                new_em  = st.text_input("Email")
                new_ph  = st.text_input("Phone")
            with c2:
                new_rl  = st.selectbox("Role",
                    ["patient", "doctor", "nurse", "user", "admin"])
                new_dept = st.text_input("Department")
                new_spec = st.text_input("Specialization")
                new_pw2 = st.text_input("Password *", type="password")

            if st.form_submit_button("➕ Create User", use_container_width=True):
                if not new_un or not new_fn or not new_pw2:
                    st.error("Username, Full Name and Password are required.")
                else:
                    ok, msg = register_user(
                        new_un, new_pw2, new_fn, new_rl,
                        new_em, new_ph, new_dept, new_spec
                    )
                    if ok:
                        st.success(msg)
                        log_activity(username, "ADMIN_CREATE_USER", "admin",
                                     f"Created user: {new_un} ({new_rl})")
                    else:
                        st.error(msg)

    # ── Tab 3: Activity log ───────────────────────────────────────────────────
    with atab3:
        log = get_activity_log(limit=50)
        for entry in log:
            status_col = {
                "success": "#10b981",
                "failure": "#ef4444",
                "warning": "#f59e0b"
            }.get(entry.get("status","success"), "#6b7280")
            st.markdown(f"""
            <div style="background:rgba(15,23,42,.6);border:1px solid rgba(51,65,85,.3);
            border-left:3px solid {status_col};border-radius:8px;
            padding:8px 14px;margin-bottom:5px;display:flex;
            justify-content:space-between;align-items:center;font-size:.82rem;">
                <span>
                    <b style="color:#e2e8f0">@{entry.get('user_id','?')}</b>
                    <span style="color:rgba(100,116,139,.6);margin:0 8px">·</span>
                    <span style="color:{status_col}">{entry.get('action','?')}</span>
                    <span style="color:rgba(100,116,139,.5);margin-left:8px">
                        [{entry.get('module','')}]
                    </span>
                    <span style="color:rgba(100,116,139,.7);margin-left:8px">
                        {entry.get('details','')[:60]}
                    </span>
                </span>
                <span style="color:rgba(100,116,139,.4);font-size:.72rem;white-space:nowrap">
                    {entry.get('timestamp','')[:16]}
                </span>
            </div>
            """, unsafe_allow_html=True)

    # ── Tab 4: Top diseases ────────────────────────────────────────────────────
    with atab4:
        for d in stats.get("top_diseases_week", []):
            st.markdown(f"""
            <div style="background:rgba(15,23,42,.6);border:1px solid rgba(51,65,85,.4);
            border-radius:10px;padding:10px 16px;margin-bottom:6px;
            display:flex;justify-content:space-between;">
                <span style="color:#e2e8f0;font-weight:600">{d['prognosis']}</span>
                <span style="color:#3b82f6;font-weight:700">{d['cnt']} predictions this week</span>
            </div>
            """, unsafe_allow_html=True)

        if stats.get("recent_predictions"):
            st.markdown("**Recent Predictions**")
            for p in stats["recent_predictions"]:
                st.markdown(f"""
                <div style="background:rgba(15,23,42,.5);border-radius:8px;
                padding:8px 14px;margin-bottom:4px;font-size:.82rem;
                display:flex;justify-content:space-between;">
                    <span>
                        <b style="color:#8b5cf6">@{p['user_id']}</b>
                        <span style="color:rgba(100,116,139,.5);margin:0 6px">→</span>
                        <span style="color:#e2e8f0">{p['prognosis']}</span>
                        <span style="background:rgba(59,130,246,.12);color:#3b82f6;
                        border-radius:12px;padding:1px 8px;margin-left:8px;font-size:.72rem">
                            {p['confidence']:.1%}
                        </span>
                    </span>
                    <span style="color:rgba(100,116,139,.4);font-size:.72rem">
                        {p['timestamp'][:16]}
                    </span>
                </div>
                """, unsafe_allow_html=True)

    # ── Tab 5: System ─────────────────────────────────────────────────────────
    with atab5:
        from database import get_system_health
        health = get_system_health()
        st.markdown(f"""
        <div style="background:rgba(16,185,129,.08);border:1px solid rgba(16,185,129,.2);
        border-radius:12px;padding:16px 20px;margin-bottom:16px">
            <span style="color:#10b981;font-weight:700;font-size:1rem">
                ✅ Database Status: {health['status'].upper()}
            </span><br>
            <span style="color:rgba(100,116,139,.7);font-size:.82rem">
                Path: {health['db_path']}<br>
                Size: {health['db_size_mb']} MB
            </span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("**Table Row Counts:**")
        cols = st.columns(4)
        for i, (table, count) in enumerate(health["table_counts"].items()):
            cols[i % 4].metric(table.replace("_", " ").title(), count)


# ══════════════════════════════════════════════════════════════════════════════
#   LOGOUT BUTTON (reusable widget)
# ══════════════════════════════════════════════════════════════════════════════
def render_logout_button(sidebar: bool = True) -> None:
    """
    Render a logout button.
    Set sidebar=False to place it inline instead of in st.sidebar.
    """
    container = st.sidebar if sidebar else st

    with container:
        col1, col2 = st.columns([3, 1]) if not sidebar else (st.sidebar, None)
        target = col1 if not sidebar else container

        with target:
            if st.button("🚪 Logout", key="global_logout_btn", use_container_width=True):
                name = st.session_state.get("user_name", "User")
                _clear_session()
                st.success(f"Goodbye, {name}! Logged out successfully.")
                time.sleep(0.6)
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#   PERMISSION DECORATORS / GUARDS
# ══════════════════════════════════════════════════════════════════════════════
def admin_only(func):
    """Decorator: only allow admins to access a Streamlit page/function."""
    def wrapper(*args, **kwargs):
        if not require_role("admin"):
            st.error("🚫 Access denied. This section requires Administrator privileges.")
            st.stop()
        return func(*args, **kwargs)
    return wrapper


def doctor_only(func):
    """Decorator: only allow doctors and admins."""
    def wrapper(*args, **kwargs):
        if not require_role("admin", "doctor"):
            st.error("🚫 Access denied. This section requires Doctor or Admin privileges.")
            st.stop()
        return func(*args, **kwargs)
    return wrapper


def authenticated(func):
    """Decorator: ensure user is logged in."""
    def wrapper(*args, **kwargs):
        if not is_logged_in():
            render_login()
            st.stop()
        return func(*args, **kwargs)
    return wrapper


# ══════════════════════════════════════════════════════════════════════════════
#   QUICK INTEGRATION GUIDE (for app.py)
# ══════════════════════════════════════════════════════════════════════════════
"""
── HOW TO WIRE INTO app.py ────────────────────────────────────────────────────

1. At the VERY TOP of app.py (before any other rendering):

    from auth import (
        render_login, is_logged_in, render_navbar,
        render_logout_button, render_admin_panel,
        render_profile_page, require_role
    )
    from database import init_db
    init_db()   # already called on import, but explicit is fine

    # ── Auth Gate ──
    if not is_logged_in():
        render_login()
        st.stop()

    # ── Authenticated from here ──
    render_navbar()

2. In your sidebar add:

    render_logout_button(sidebar=True)

    if require_role("admin"):
        if st.sidebar.button("🛡️ Admin Panel"):
            st.session_state["sidebar_selected_tab"] = 99

3. Add profile & admin tabs to your tab routing:

    if st.session_state["sidebar_selected_tab"] == 99:
        render_admin_panel()

    if st.session_state["sidebar_selected_tab"] == "profile":
        render_profile_page()

4. In prediction save (symptom_input.py), replace old sqlite call with:

    from database import save_prediction
    save_prediction(
        user_id    = st.session_state["user"],
        symptoms   = selected_symptoms_with_severity,
        prognosis  = predictions[0][0],
        confidence = predictions[0][1],
        all_results = predictions,
        risk_level = "High" if predictions[0][1] > 0.7 else "Medium",
    )

───────────────────────────────────────────────────────────────────────────────
"""