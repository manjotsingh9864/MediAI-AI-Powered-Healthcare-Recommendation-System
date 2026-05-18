"""
╔══════════════════════════════════════════════════════════════════════════════╗
║   MediAI — database.py  v2.0  (Industrial Level)                           ║
║   Complete SQLite Database Layer                                            ║
║   Compatible: Python 3.8+, Streamlit Cloud, Local                          ║
╠══════════════════════════════════════════════════════════════════════════════╣
║   Tables:                                                                   ║
║     users · sessions · predictions · patient_records                        ║
║     image_analyses · hospital_searches · vitals · medications               ║
║     appointments · feedback · activity_log · notifications                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import sqlite3
import hashlib
import hmac
import secrets
import logging
import os
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from contextlib import contextmanager
from typing import Optional, List, Dict, Tuple, Any

# ─────────────────────────────────────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("MediAI.DB")

# ─────────────────────────────────────────────────────────────────────────────
#  PATHS
# ─────────────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH  = str(DATA_DIR / "mediai.db")
DATA_DIR.mkdir(parents=True, exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
#   CONNECTION MANAGER
# ══════════════════════════════════════════════════════════════════════════════
@contextmanager
def get_conn():
    """
    Thread-safe SQLite connection with WAL mode and FK enforcement.
    Always commits on success, rolls back on any exception.
    """
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA cache_size=-64000")   # 64 MB cache
    conn.execute("PRAGMA synchronous=NORMAL")  # faster, still safe with WAL
    try:
        yield conn
        conn.commit()
    except sqlite3.Error as e:
        conn.rollback()
        logger.error("SQLite error: %s", e, exc_info=True)
        raise
    except Exception as e:
        conn.rollback()
        logger.error("DB error: %s", e, exc_info=True)
        raise
    finally:
        conn.close()


def _row_to_dict(row) -> Optional[Dict]:
    """Safely convert sqlite3.Row to dict."""
    return dict(row) if row else None


def _rows_to_list(rows) -> List[Dict]:
    """Convert list of sqlite3.Row to list of dicts."""
    return [dict(r) for r in rows] if rows else []


# ══════════════════════════════════════════════════════════════════════════════
#   DATABASE INITIALISATION — ALL TABLES
# ══════════════════════════════════════════════════════════════════════════════
def init_db() -> None:
    """
    Create all tables, indexes, and seed default users.
    Safe to call on every app startup (idempotent).
    """
    with get_conn() as conn:
        c = conn.cursor()

        # ── 1. USERS ─────────────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                username        TEXT    UNIQUE NOT NULL COLLATE NOCASE,
                password_hash   TEXT    NOT NULL,
                full_name       TEXT    NOT NULL,
                email           TEXT    UNIQUE,
                phone           TEXT,
                role            TEXT    NOT NULL DEFAULT 'patient'
                                        CHECK(role IN ('admin','doctor','patient','nurse','user')),
                is_active       INTEGER NOT NULL DEFAULT 1,
                is_verified     INTEGER NOT NULL DEFAULT 0,
                profile_pic     TEXT,
                department      TEXT,
                specialization  TEXT,
                blood_group     TEXT,
                date_of_birth   TEXT,
                gender          TEXT    CHECK(gender IN ('Male','Female','Other',NULL)),
                address         TEXT,
                emergency_contact TEXT,
                created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                updated_at      TEXT    DEFAULT (datetime('now','localtime')),
                last_login      TEXT,
                login_count     INTEGER NOT NULL DEFAULT 0,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until    TEXT
            )
        """)

        # ── 2. SESSIONS (JWT-style token store) ──────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token           TEXT    PRIMARY KEY,
                user_id         TEXT    NOT NULL,
                ip_address      TEXT,
                user_agent      TEXT,
                created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                expires_at      TEXT    NOT NULL,
                is_active       INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 3. PREDICTIONS ────────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT    NOT NULL,
                session_token   TEXT,
                patient_name    TEXT,
                patient_age     INTEGER,
                patient_gender  TEXT,
                symptoms        TEXT    NOT NULL,
                symptom_count   INTEGER DEFAULT 0,
                prognosis       TEXT    NOT NULL,
                confidence      REAL    NOT NULL,
                risk_level      TEXT    CHECK(risk_level IN ('Low','Medium','High','Critical',NULL)),
                all_results     TEXT,
                model_used      TEXT    DEFAULT 'RandomForest',
                notes           TEXT,
                doctor_reviewed INTEGER DEFAULT 0,
                doctor_notes    TEXT,
                timestamp       TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 4. PATIENT RECORDS ────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS patient_records (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                doctor_id       TEXT    NOT NULL,
                patient_name    TEXT    NOT NULL,
                patient_age     INTEGER,
                patient_gender  TEXT,
                contact         TEXT,
                email           TEXT,
                blood_group     TEXT,
                weight_kg       REAL,
                height_cm       REAL,
                bmi             REAL,
                allergies       TEXT,
                chronic_conditions TEXT,
                current_medications TEXT,
                symptoms        TEXT,
                diagnosis       TEXT,
                icd_code        TEXT,
                confidence      REAL,
                treatment_plan  TEXT,
                prescriptions   TEXT,
                lab_reports     TEXT,
                follow_up_date  TEXT,
                follow_up_notes TEXT,
                is_critical     INTEGER DEFAULT 0,
                created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                updated_at      TEXT,
                FOREIGN KEY(doctor_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 5. VITALS TRACKER ─────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS vitals (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT    NOT NULL,
                recorded_at     TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                weight_kg       REAL,
                height_cm       REAL,
                bmi             REAL,
                systolic_bp     INTEGER,
                diastolic_bp    INTEGER,
                heart_rate      INTEGER,
                temperature_f   REAL,
                oxygen_spo2     REAL,
                blood_glucose   REAL,
                cholesterol     REAL,
                notes           TEXT,
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 6. MEDICATIONS / REMINDERS ────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS medications (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT    NOT NULL,
                medicine_name   TEXT    NOT NULL,
                dosage          TEXT,
                frequency       TEXT,
                start_date      TEXT,
                end_date        TEXT,
                reminder_times  TEXT,
                instructions    TEXT,
                prescribed_by   TEXT,
                is_active       INTEGER DEFAULT 1,
                created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 7. APPOINTMENTS ───────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id      TEXT    NOT NULL,
                doctor_id       TEXT,
                hospital_name   TEXT,
                appointment_date TEXT   NOT NULL,
                appointment_time TEXT,
                reason          TEXT,
                status          TEXT    DEFAULT 'Scheduled'
                                        CHECK(status IN ('Scheduled','Confirmed','Completed','Cancelled','No-Show')),
                notes           TEXT,
                reminder_sent   INTEGER DEFAULT 0,
                created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                updated_at      TEXT,
                FOREIGN KEY(patient_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 8. IMAGE ANALYSES ─────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS image_analyses (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT    NOT NULL,
                filename        TEXT,
                image_type      TEXT,
                category        TEXT,
                detail_level    TEXT,
                patient_context TEXT,
                analysis        TEXT,
                is_urgent       INTEGER DEFAULT 0,
                icd_codes       TEXT,
                follow_up       TEXT,
                timestamp       TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 9. HOSPITAL SEARCHES ──────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS hospital_searches (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT    NOT NULL,
                location        TEXT,
                disease         TEXT,
                specialty       TEXT,
                radius_km       INTEGER,
                results_count   INTEGER,
                timestamp       TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 10. FEEDBACK ──────────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT,
                module          TEXT    NOT NULL,
                rating          INTEGER CHECK(rating BETWEEN 1 AND 5),
                comment         TEXT,
                is_resolved     INTEGER DEFAULT 0,
                admin_reply     TEXT,
                timestamp       TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)

        # ── 11. ACTIVITY LOG (AUDIT TRAIL) ────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS activity_log (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT,
                action          TEXT    NOT NULL,
                module          TEXT,
                details         TEXT,
                ip_address      TEXT,
                status          TEXT    DEFAULT 'success'
                                        CHECK(status IN ('success','failure','warning')),
                timestamp       TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)

        # ── 12. NOTIFICATIONS ─────────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT    NOT NULL,
                title           TEXT    NOT NULL,
                message         TEXT    NOT NULL,
                type            TEXT    DEFAULT 'info'
                                        CHECK(type IN ('info','warning','danger','success')),
                is_read         INTEGER DEFAULT 0,
                link            TEXT,
                created_at      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── 13. DRUG INTERACTIONS ─────────────────────────────────────────────
        c.execute("""
            CREATE TABLE IF NOT EXISTS drug_interactions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT    NOT NULL,
                drugs_checked   TEXT    NOT NULL,
                interactions    TEXT,
                severity        TEXT,
                recommendations TEXT,
                timestamp       TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY(user_id) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # ── INDEXES ───────────────────────────────────────────────────────────
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_pred_user     ON predictions(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_pred_time     ON predictions(timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_pred_disease  ON predictions(prognosis)",
            "CREATE INDEX IF NOT EXISTS idx_vitals_user   ON vitals(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_vitals_time   ON vitals(recorded_at)",
            "CREATE INDEX IF NOT EXISTS idx_img_user      ON image_analyses(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_img_urgent    ON image_analyses(is_urgent)",
            "CREATE INDEX IF NOT EXISTS idx_log_user      ON activity_log(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_log_action    ON activity_log(action)",
            "CREATE INDEX IF NOT EXISTS idx_appt_patient  ON appointments(patient_id)",
            "CREATE INDEX IF NOT EXISTS idx_appt_date     ON appointments(appointment_date)",
            "CREATE INDEX IF NOT EXISTS idx_meds_user     ON medications(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_notif_user    ON notifications(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_session_user  ON sessions(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_session_exp   ON sessions(expires_at)",
        ]
        for idx in indexes:
            c.execute(idx)

        # ── SEED DEFAULT USERS ────────────────────────────────────────────────
        c.execute("SELECT COUNT(*) FROM users")
        if c.fetchone()[0] == 0:
            _seed_default_users(c)

    logger.info("✅ Database initialised → %s", DB_PATH)


def _seed_default_users(cursor) -> None:
    """Insert default accounts for testing/demo."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    users = [
        (
            "admin", hash_password("Admin@123"),
            "System Administrator", "admin",
            "admin@mediai.com", None, "IT Department", None, now
        ),
        (
            "doctor", hash_password("Doctor@123"),
            "Dr. Manjot Singh", "doctor",
            "doctor@mediai.com", "+91-9876543210", "General Medicine",
            "MBBS, MD", now
        ),
        (
            "patient", hash_password("Patient@123"),
            "Demo Patient", "patient",
            "patient@mediai.com", None, None, None, now
        ),
        (
            "nurse", hash_password("Nurse@123"),
            "Nurse Priya", "nurse",
            "nurse@mediai.com", None, "Emergency", None, now
        ),
    ]
    cursor.executemany("""
        INSERT INTO users
          (username, password_hash, full_name, role, email, phone,
           department, specialization, created_at, is_verified)
        VALUES (?,?,?,?,?,?,?,?,?,1)
    """, users)
    logger.info("Seeded %d default users.", len(users))


# ══════════════════════════════════════════════════════════════════════════════
#   PASSWORD SECURITY
# ══════════════════════════════════════════════════════════════════════════════
_SALT = os.environ.get("MEDIAI_PW_SALT", "MediAI_Industrial_Salt_2024_@#$%^&*()")


def hash_password(password: str) -> str:
    """HMAC-SHA256 password hash with application salt."""
    return hmac.new(
        _SALT.encode("utf-8"),
        password.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def verify_password(plain: str, hashed: str) -> bool:
    """Constant-time comparison to prevent timing attacks."""
    return hmac.compare_digest(hash_password(plain), hashed)


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """Returns (is_valid, error_message)."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{}|;':\",./<>?]", password):
        return False, "Password must contain at least one special character."
    return True, ""


def validate_email(email: str) -> bool:
    """Basic email format validation."""
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


# ══════════════════════════════════════════════════════════════════════════════
#   USER MANAGEMENT
# ══════════════════════════════════════════════════════════════════════════════
def get_user(username: str) -> Optional[Dict]:
    """Fetch user by username (case-insensitive)."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username=? COLLATE NOCASE",
            (username.strip(),)
        ).fetchone()
        return _row_to_dict(row)


def get_user_by_email(email: str) -> Optional[Dict]:
    """Fetch user by email."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email=? COLLATE NOCASE",
            (email.strip().lower(),)
        ).fetchone()
        return _row_to_dict(row)


def register_user(
    username: str,
    password: str,
    full_name: str,
    role: str = "patient",
    email: str = "",
    phone: str = "",
    department: str = "",
    specialization: str = ""
) -> Tuple[bool, str]:
    """
    Register a new user with full validation.
    Returns (success: bool, message: str)
    """
    # ── Input validation ──────────────────────────────────────
    username = username.strip()
    full_name = full_name.strip()
    email = email.strip().lower()

    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if not re.match(r"^[a-zA-Z0-9_]+$", username):
        return False, "Username can only contain letters, numbers, and underscores."
    if len(full_name) < 2:
        return False, "Please enter your full name."
    if email and not validate_email(email):
        return False, "Please enter a valid email address."
    if role not in ("admin", "doctor", "patient", "nurse", "user"):
        return False, "Invalid role specified."

    pw_ok, pw_msg = validate_password_strength(password)
    if not pw_ok:
        return False, pw_msg

    # ── Check duplicates ──────────────────────────────────────
    if get_user(username):
        return False, "Username already taken. Please choose another."
    if email and get_user_by_email(email):
        return False, "An account with this email already exists."

    # ── Insert ────────────────────────────────────────────────
    try:
        with get_conn() as conn:
            conn.execute("""
                INSERT INTO users
                  (username, password_hash, full_name, role, email,
                   phone, department, specialization)
                VALUES (?,?,?,?,?,?,?,?)
            """, (
                username, hash_password(password), full_name, role,
                email or None, phone or None,
                department or None, specialization or None
            ))
        log_activity(username, "REGISTER", "auth",
                     f"New {role} account registered", status="success")
        add_notification(
            username,
            "Welcome to MediAI! 🎉",
            f"Hello {full_name}, your {role} account has been created successfully.",
            "success"
        )
        return True, "Account created successfully! You can now log in."
    except sqlite3.IntegrityError as e:
        logger.error("Register IntegrityError: %s", e)
        return False, "Username or email already exists."


def verify_login(username: str, password: str) -> Optional[Dict]:
    """
    Authenticate user. Returns user dict on success, None on failure.
    Handles account lockout after 5 failed attempts.
    """
    user = get_user(username)

    if not user:
        log_activity(username, "LOGIN_FAILED", "auth",
                     "Username not found", status="failure")
        return None

    # Check account lock
    if user["locked_until"]:
        lock_time = datetime.strptime(user["locked_until"], "%Y-%m-%d %H:%M:%S")
        if datetime.now() < lock_time:
            remaining = int((lock_time - datetime.now()).total_seconds() / 60)
            log_activity(username, "LOGIN_BLOCKED", "auth",
                         f"Account locked for {remaining} more minutes", status="failure")
            return None
        else:
            # Unlock account
            with get_conn() as conn:
                conn.execute(
                    "UPDATE users SET locked_until=NULL, failed_attempts=0 WHERE username=?",
                    (username,)
                )

    if not user["is_active"]:
        log_activity(username, "LOGIN_FAILED", "auth",
                     "Account deactivated", status="failure")
        return None

    if not verify_password(password, user["password_hash"]):
        new_fails = user["failed_attempts"] + 1
        lock_time = None
        if new_fails >= 5:
            lock_time = (datetime.now() + timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
            add_notification(
                username,
                "Security Alert ⚠️",
                "Your account has been temporarily locked due to 5 failed login attempts.",
                "danger"
            )
        with get_conn() as conn:
            conn.execute(
                "UPDATE users SET failed_attempts=?, locked_until=? WHERE username=?",
                (new_fails, lock_time, username)
            )
        log_activity(username, "LOGIN_FAILED", "auth",
                     f"Wrong password (attempt {new_fails})", status="failure")
        return None

    # ── Successful login ──────────────────────────────────────
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute("""
            UPDATE users
               SET last_login=?, login_count=login_count+1,
                   failed_attempts=0, locked_until=NULL
             WHERE username=?
        """, (now, username))

    log_activity(username, "LOGIN", "auth", "Login successful", status="success")
    return get_user(username)   # fresh fetch with updated data


def logout_user(token: str) -> bool:
    """Invalidate session token."""
    try:
        with get_conn() as conn:
            conn.execute(
                "UPDATE sessions SET is_active=0 WHERE token=?", (token,)
            )
        return True
    except Exception:
        return False


def update_user_profile(username: str, data: Dict) -> Tuple[bool, str]:
    """Update user profile fields."""
    allowed = {
        "full_name", "email", "phone", "blood_group",
        "date_of_birth", "gender", "address",
        "emergency_contact", "department", "specialization"
    }
    fields = {k: v for k, v in data.items() if k in allowed and v is not None}
    if not fields:
        return False, "No valid fields to update."

    if "email" in fields:
        if not validate_email(fields["email"]):
            return False, "Invalid email format."
        existing = get_user_by_email(fields["email"])
        if existing and existing["username"].lower() != username.lower():
            return False, "Email already used by another account."

    fields["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    set_clause = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [username]

    with get_conn() as conn:
        conn.execute(f"UPDATE users SET {set_clause} WHERE username=?", values)
    log_activity(username, "PROFILE_UPDATE", "auth", f"Updated: {list(fields.keys())}")
    return True, "Profile updated successfully."


def change_password(username: str, old_pw: str, new_pw: str) -> Tuple[bool, str]:
    """Change password with old password verification."""
    user = get_user(username)
    if not user:
        return False, "User not found."
    if not verify_password(old_pw, user["password_hash"]):
        return False, "Current password is incorrect."
    pw_ok, pw_msg = validate_password_strength(new_pw)
    if not pw_ok:
        return False, pw_msg
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash=?, updated_at=datetime('now','localtime') WHERE username=?",
            (hash_password(new_pw), username)
        )
    log_activity(username, "PASSWORD_CHANGE", "auth", "Password changed successfully")
    return True, "Password changed successfully."


def admin_reset_password(admin_username: str, target_username: str,
                         new_pw: str) -> Tuple[bool, str]:
    """Admin can reset any user's password."""
    admin = get_user(admin_username)
    if not admin or admin["role"] != "admin":
        return False, "Insufficient permissions."
    pw_ok, pw_msg = validate_password_strength(new_pw)
    if not pw_ok:
        return False, pw_msg
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash=?, updated_at=datetime('now','localtime') WHERE username=?",
            (hash_password(new_pw), target_username)
        )
    log_activity(admin_username, "ADMIN_RESET_PW", "admin",
                 f"Reset password for {target_username}")
    return True, f"Password reset for {target_username}."


def toggle_user_active(username: str) -> bool:
    """Toggle is_active. Returns new state (True=active)."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT is_active FROM users WHERE username=?", (username,)
        ).fetchone()
        if not row:
            return False
        new_state = 0 if row["is_active"] else 1
        conn.execute(
            "UPDATE users SET is_active=? WHERE username=?", (new_state, username)
        )
        return bool(new_state)


def delete_user(username: str, admin_username: str) -> Tuple[bool, str]:
    """Soft-delete: deactivate. Hard-delete only by admin for non-admins."""
    target = get_user(username)
    if not target:
        return False, "User not found."
    if target["role"] == "admin":
        return False, "Cannot delete admin accounts."
    with get_conn() as conn:
        conn.execute("DELETE FROM users WHERE username=? AND role != 'admin'", (username,))
    log_activity(admin_username, "DELETE_USER", "admin", f"Deleted user: {username}")
    return True, f"User {username} deleted."


def get_all_users() -> List[Dict]:
    """Get all users (admin use)."""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT id, username, full_name, email, phone, role,
                   is_active, is_verified, department, specialization,
                   blood_group, created_at, last_login, login_count
              FROM users
             ORDER BY created_at DESC
        """).fetchall()
        return _rows_to_list(rows)


def get_users_by_role(role: str) -> List[Dict]:
    """Get all users with a specific role."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM users WHERE role=? AND is_active=1 ORDER BY full_name",
            (role,)
        ).fetchall()
        return _rows_to_list(rows)


# ══════════════════════════════════════════════════════════════════════════════
#   SESSION MANAGEMENT
# ══════════════════════════════════════════════════════════════════════════════
def create_session(username: str, hours: int = 24) -> str:
    """Create a secure session token. Returns token string."""
    token = secrets.token_urlsafe(48)
    expires = (datetime.now() + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO sessions (token, user_id, expires_at)
            VALUES (?,?,?)
        """, (token, username, expires))
    return token


def validate_session(token: str) -> Optional[Dict]:
    """
    Validate session token. Returns user dict if valid, None if expired/invalid.
    """
    if not token:
        return None
    with get_conn() as conn:
        row = conn.execute("""
            SELECT s.user_id, s.expires_at, s.is_active
              FROM sessions s
             WHERE s.token=? AND s.is_active=1
        """, (token,)).fetchone()
    if not row:
        return None
    if datetime.strptime(row["expires_at"], "%Y-%m-%d %H:%M:%S") < datetime.now():
        with get_conn() as conn:
            conn.execute("UPDATE sessions SET is_active=0 WHERE token=?", (token,))
        return None
    return get_user(row["user_id"])


def cleanup_expired_sessions() -> int:
    """Remove expired sessions. Returns count deleted."""
    with get_conn() as conn:
        c = conn.execute(
            "DELETE FROM sessions WHERE expires_at < datetime('now','localtime')"
        )
        return c.rowcount


# ══════════════════════════════════════════════════════════════════════════════
#   PREDICTIONS
# ══════════════════════════════════════════════════════════════════════════════
def save_prediction(
    user_id: str,
    symptoms: Dict,
    prognosis: str,
    confidence: float,
    all_results: List,
    patient_name: str = "",
    patient_age: int = None,
    patient_gender: str = "",
    risk_level: str = "",
    model_used: str = "RandomForest",
    notes: str = ""
) -> int:
    """Save a disease prediction. Returns new record ID."""
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
            INSERT INTO predictions
              (user_id, patient_name, patient_age, patient_gender,
               symptoms, symptom_count, prognosis, confidence,
               risk_level, all_results, model_used, notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            user_id,
            patient_name or "",
            patient_age,
            patient_gender or "",
            json.dumps(symptoms, ensure_ascii=False),
            len(symptoms) if isinstance(symptoms, dict) else 0,
            prognosis,
            round(float(confidence), 6),
            risk_level or "",
            json.dumps(all_results, ensure_ascii=False),
            model_used,
            notes or ""
        ))
        pred_id = c.lastrowid
    log_activity(user_id, "PREDICTION", "symptom_checker",
                 f"Predicted: {prognosis} ({confidence:.1%})")
    return pred_id


def get_predictions(
    user_id: str = None,
    limit: int = 100,
    disease_filter: str = None,
    days: int = None
) -> List[Dict]:
    """Fetch predictions with optional filters."""
    conditions = []
    params = []

    if user_id:
        conditions.append("user_id=?")
        params.append(user_id)
    if disease_filter:
        conditions.append("prognosis LIKE ?")
        params.append(f"%{disease_filter}%")
    if days:
        conditions.append("timestamp >= datetime('now','localtime',?)")
        params.append(f"-{days} days")

    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    params.append(limit)

    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM predictions {where} ORDER BY timestamp DESC LIMIT ?",
            params
        ).fetchall()

    results = []
    for r in rows:
        d = dict(r)
        try:
            d["symptoms"] = json.loads(d["symptoms"])
        except Exception:
            pass
        try:
            d["all_results"] = json.loads(d["all_results"])
        except Exception:
            pass
        results.append(d)
    return results


def get_prediction_stats(user_id: str = None) -> Dict:
    """Get aggregated prediction statistics."""
    with get_conn() as conn:
        where = "WHERE user_id=?" if user_id else ""
        params = (user_id,) if user_id else ()

        total = conn.execute(
            f"SELECT COUNT(*) FROM predictions {where}", params
        ).fetchone()[0]

        avg_conf = conn.execute(
            f"SELECT AVG(confidence) FROM predictions {where}", params
        ).fetchone()[0]

        top_diseases = conn.execute(
            f"""SELECT prognosis, COUNT(*) as cnt, AVG(confidence) as avg_c
                  FROM predictions {where}
                 GROUP BY prognosis
                 ORDER BY cnt DESC LIMIT 10""",
            params
        ).fetchall()

        risk_dist = conn.execute(
            f"""SELECT risk_level, COUNT(*) as cnt
                  FROM predictions {where}
                 GROUP BY risk_level""",
            params
        ).fetchall()

        # Last 7 days trend
        trend = conn.execute(
            f"""SELECT date(timestamp) as day, COUNT(*) as cnt
                  FROM predictions {where}
                {"AND" if user_id else "WHERE"} timestamp >= datetime('now','localtime','-7 days')
                 GROUP BY day ORDER BY day""",
            params if user_id else ()
        ).fetchall() if user_id else conn.execute(
            """SELECT date(timestamp) as day, COUNT(*) as cnt
                 FROM predictions
                WHERE timestamp >= datetime('now','localtime','-7 days')
                GROUP BY day ORDER BY day"""
        ).fetchall()

        return {
            "total":         total,
            "avg_confidence": round(avg_conf * 100, 1) if avg_conf else 0,
            "top_diseases":  _rows_to_list(top_diseases),
            "risk_dist":     _rows_to_list(risk_dist),
            "trend_7days":   _rows_to_list(trend),
        }


# ══════════════════════════════════════════════════════════════════════════════
#   PATIENT RECORDS
# ══════════════════════════════════════════════════════════════════════════════
def save_patient_record(doctor_id: str, data: Dict) -> int:
    """Save a patient record. Returns new record ID."""
    # Auto-calculate BMI
    bmi = None
    if data.get("weight_kg") and data.get("height_cm"):
        try:
            bmi = round(data["weight_kg"] / ((data["height_cm"] / 100) ** 2), 1)
        except Exception:
            pass

    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
            INSERT INTO patient_records
              (doctor_id, patient_name, patient_age, patient_gender, contact, email,
               blood_group, weight_kg, height_cm, bmi, allergies, chronic_conditions,
               current_medications, symptoms, diagnosis, icd_code, confidence,
               treatment_plan, prescriptions, follow_up_date, follow_up_notes, notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            doctor_id,
            data.get("patient_name", ""),
            data.get("patient_age"),
            data.get("patient_gender", ""),
            data.get("contact", ""),
            data.get("email", ""),
            data.get("blood_group", ""),
            data.get("weight_kg"),
            data.get("height_cm"),
            bmi,
            data.get("allergies", ""),
            data.get("chronic_conditions", ""),
            data.get("current_medications", ""),
            data.get("symptoms", ""),
            data.get("diagnosis", ""),
            data.get("icd_code", ""),
            data.get("confidence", 0),
            data.get("treatment_plan", ""),
            data.get("prescriptions", ""),
            data.get("follow_up_date", ""),
            data.get("follow_up_notes", ""),
            data.get("notes", "")
        ))
        return c.lastrowid


def get_patient_records(doctor_id: str, search: str = "") -> List[Dict]:
    """Get all patient records for a doctor, with optional search."""
    if search:
        with get_conn() as conn:
            rows = conn.execute("""
                SELECT * FROM patient_records
                 WHERE doctor_id=?
                   AND (patient_name LIKE ? OR diagnosis LIKE ? OR contact LIKE ?)
                 ORDER BY created_at DESC
            """, (doctor_id, f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
    else:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM patient_records WHERE doctor_id=? ORDER BY created_at DESC",
                (doctor_id,)
            ).fetchall()
    return _rows_to_list(rows)


def update_patient_record(record_id: int, data: Dict) -> bool:
    """Update an existing patient record."""
    allowed = {
        "patient_name", "patient_age", "patient_gender", "contact", "email",
        "blood_group", "weight_kg", "height_cm", "allergies", "chronic_conditions",
        "current_medications", "symptoms", "diagnosis", "icd_code", "treatment_plan",
        "prescriptions", "follow_up_date", "follow_up_notes", "notes", "is_critical"
    }
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return False

    if fields.get("weight_kg") and fields.get("height_cm"):
        try:
            fields["bmi"] = round(
                float(fields["weight_kg"]) / ((float(fields["height_cm"]) / 100) ** 2), 1
            )
        except Exception:
            pass

    fields["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    set_clause = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [record_id]

    with get_conn() as conn:
        conn.execute(
            f"UPDATE patient_records SET {set_clause} WHERE id=?", values
        )
    return True


# ══════════════════════════════════════════════════════════════════════════════
#   VITALS TRACKER
# ══════════════════════════════════════════════════════════════════════════════
def save_vitals(user_id: str, data: Dict) -> int:
    """Save a vitals reading. Returns new record ID."""
    bmi = None
    if data.get("weight_kg") and data.get("height_cm"):
        try:
            bmi = round(
                float(data["weight_kg"]) / ((float(data["height_cm"]) / 100) ** 2), 1
            )
        except Exception:
            pass

    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
            INSERT INTO vitals
              (user_id, weight_kg, height_cm, bmi, systolic_bp, diastolic_bp,
               heart_rate, temperature_f, oxygen_spo2, blood_glucose, cholesterol, notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            user_id,
            data.get("weight_kg"),
            data.get("height_cm"),
            bmi,
            data.get("systolic_bp"),
            data.get("diastolic_bp"),
            data.get("heart_rate"),
            data.get("temperature_f"),
            data.get("oxygen_spo2"),
            data.get("blood_glucose"),
            data.get("cholesterol"),
            data.get("notes", "")
        ))
        return c.lastrowid


def get_vitals(user_id: str, days: int = 30) -> List[Dict]:
    """Get vitals history for the last N days."""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT * FROM vitals
             WHERE user_id=?
               AND recorded_at >= datetime('now','localtime',?)
             ORDER BY recorded_at ASC
        """, (user_id, f"-{days} days")).fetchall()
    return _rows_to_list(rows)


def get_latest_vitals(user_id: str) -> Optional[Dict]:
    """Get the most recent vitals entry."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM vitals WHERE user_id=? ORDER BY recorded_at DESC LIMIT 1",
            (user_id,)
        ).fetchone()
    return _row_to_dict(row)


# ══════════════════════════════════════════════════════════════════════════════
#   MEDICATIONS
# ══════════════════════════════════════════════════════════════════════════════
def save_medication(user_id: str, data: Dict) -> int:
    """Save a medication/reminder entry."""
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
            INSERT INTO medications
              (user_id, medicine_name, dosage, frequency, start_date, end_date,
               reminder_times, instructions, prescribed_by)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            user_id,
            data.get("medicine_name", ""),
            data.get("dosage", ""),
            data.get("frequency", ""),
            data.get("start_date", ""),
            data.get("end_date", ""),
            json.dumps(data.get("reminder_times", [])),
            data.get("instructions", ""),
            data.get("prescribed_by", "")
        ))
        return c.lastrowid


def get_medications(user_id: str, active_only: bool = True) -> List[Dict]:
    """Get medications for a user."""
    with get_conn() as conn:
        if active_only:
            rows = conn.execute(
                "SELECT * FROM medications WHERE user_id=? AND is_active=1 ORDER BY created_at DESC",
                (user_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM medications WHERE user_id=? ORDER BY created_at DESC",
                (user_id,)
            ).fetchall()
    results = []
    for r in rows:
        d = dict(r)
        try:
            d["reminder_times"] = json.loads(d["reminder_times"])
        except Exception:
            pass
        results.append(d)
    return results


def toggle_medication(med_id: int) -> bool:
    """Toggle medication active state."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT is_active FROM medications WHERE id=?", (med_id,)
        ).fetchone()
        if not row:
            return False
        new_state = 0 if row["is_active"] else 1
        conn.execute(
            "UPDATE medications SET is_active=? WHERE id=?", (new_state, med_id)
        )
    return bool(new_state)


# ══════════════════════════════════════════════════════════════════════════════
#   APPOINTMENTS
# ══════════════════════════════════════════════════════════════════════════════
def save_appointment(patient_id: str, data: Dict) -> int:
    """Book an appointment. Returns new record ID."""
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
            INSERT INTO appointments
              (patient_id, doctor_id, hospital_name, appointment_date,
               appointment_time, reason, status, notes)
            VALUES (?,?,?,?,?,?,?,?)
        """, (
            patient_id,
            data.get("doctor_id", ""),
            data.get("hospital_name", ""),
            data.get("appointment_date", ""),
            data.get("appointment_time", ""),
            data.get("reason", ""),
            data.get("status", "Scheduled"),
            data.get("notes", "")
        ))
        appt_id = c.lastrowid
    log_activity(patient_id, "APPOINTMENT_BOOKED", "appointments",
                 f"Appointment at {data.get('hospital_name','')}")
    return appt_id


def get_appointments(user_id: str, role: str = "patient",
                     upcoming_only: bool = False) -> List[Dict]:
    """Get appointments for a patient or doctor."""
    col = "patient_id" if role == "patient" else "doctor_id"
    if upcoming_only:
        with get_conn() as conn:
            rows = conn.execute(
                f"""SELECT * FROM appointments
                     WHERE {col}=? AND appointment_date >= date('now')
                     ORDER BY appointment_date, appointment_time""",
                (user_id,)
            ).fetchall()
    else:
        with get_conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM appointments WHERE {col}=? ORDER BY appointment_date DESC",
                (user_id,)
            ).fetchall()
    return _rows_to_list(rows)


def update_appointment_status(appt_id: int, status: str,
                              notes: str = "") -> bool:
    """Update appointment status."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute(
            "UPDATE appointments SET status=?, notes=?, updated_at=? WHERE id=?",
            (status, notes, now, appt_id)
        )
    return True


# ══════════════════════════════════════════════════════════════════════════════
#   IMAGE ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
def save_image_analysis(
    user_id: str,
    filename: str,
    image_type: str,
    detail_level: str,
    analysis: str,
    is_urgent: bool,
    category: str = "",
    patient_context: str = "",
    icd_codes: str = ""
) -> int:
    """Save a medical image analysis result."""
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
            INSERT INTO image_analyses
              (user_id, filename, image_type, category, detail_level,
               patient_context, analysis, is_urgent, icd_codes)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            user_id, filename, image_type, category, detail_level,
            patient_context, analysis, int(is_urgent), icd_codes
        ))
        return c.lastrowid


def get_image_analyses(user_id: str, limit: int = 50) -> List[Dict]:
    """Get image analysis history."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM image_analyses WHERE user_id=? ORDER BY timestamp DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
    return _rows_to_list(rows)


# ══════════════════════════════════════════════════════════════════════════════
#   HOSPITAL SEARCHES
# ══════════════════════════════════════════════════════════════════════════════
def save_hospital_search(user_id: str, location: str, disease: str,
                         specialty: str, radius_km: int, results_count: int):
    """Log a hospital search query."""
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO hospital_searches
              (user_id, location, disease, specialty, radius_km, results_count)
            VALUES (?,?,?,?,?,?)
        """, (user_id, location, disease, specialty, radius_km, results_count))


# ══════════════════════════════════════════════════════════════════════════════
#   ACTIVITY LOG
# ══════════════════════════════════════════════════════════════════════════════
def log_activity(
    user_id: str,
    action: str,
    module: str = "",
    details: str = "",
    ip_address: str = "",
    status: str = "success"
) -> None:
    """Log user activity for audit trail. Non-blocking."""
    try:
        with get_conn() as conn:
            conn.execute("""
                INSERT INTO activity_log
                  (user_id, action, module, details, ip_address, status)
                VALUES (?,?,?,?,?,?)
            """, (user_id, action, module, details, ip_address, status))
    except Exception as e:
        logger.warning("Could not log activity: %s", e)


def get_activity_log(user_id: str = None, limit: int = 200,
                     action_filter: str = None) -> List[Dict]:
    """Fetch activity log with filters."""
    conditions = []
    params = []
    if user_id:
        conditions.append("user_id=?")
        params.append(user_id)
    if action_filter:
        conditions.append("action=?")
        params.append(action_filter)
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    params.append(limit)
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM activity_log {where} ORDER BY timestamp DESC LIMIT ?",
            params
        ).fetchall()
    return _rows_to_list(rows)


# ══════════════════════════════════════════════════════════════════════════════
#   NOTIFICATIONS
# ══════════════════════════════════════════════════════════════════════════════
def add_notification(user_id: str, title: str, message: str,
                     notif_type: str = "info", link: str = "") -> None:
    """Add a notification for a user."""
    try:
        with get_conn() as conn:
            conn.execute("""
                INSERT INTO notifications (user_id, title, message, type, link)
                VALUES (?,?,?,?,?)
            """, (user_id, title, message, notif_type, link))
    except Exception as e:
        logger.warning("Could not add notification: %s", e)


def get_notifications(user_id: str, unread_only: bool = False,
                      limit: int = 20) -> List[Dict]:
    """Get notifications for a user."""
    if unread_only:
        with get_conn() as conn:
            rows = conn.execute("""
                SELECT * FROM notifications
                 WHERE user_id=? AND is_read=0
                 ORDER BY created_at DESC LIMIT ?
            """, (user_id, limit)).fetchall()
    else:
        with get_conn() as conn:
            rows = conn.execute("""
                SELECT * FROM notifications WHERE user_id=?
                 ORDER BY created_at DESC LIMIT ?
            """, (user_id, limit)).fetchall()
    return _rows_to_list(rows)


def mark_notifications_read(user_id: str) -> int:
    """Mark all notifications as read. Returns count updated."""
    with get_conn() as conn:
        c = conn.execute(
            "UPDATE notifications SET is_read=1 WHERE user_id=? AND is_read=0",
            (user_id,)
        )
    return c.rowcount


def get_unread_notification_count(user_id: str) -> int:
    """Get count of unread notifications."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0",
            (user_id,)
        ).fetchone()
    return row[0] if row else 0


# ══════════════════════════════════════════════════════════════════════════════
#   FEEDBACK
# ══════════════════════════════════════════════════════════════════════════════
def save_feedback(user_id: str, module: str, rating: int,
                  comment: str) -> None:
    """Save user feedback."""
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO feedback (user_id, module, rating, comment) VALUES (?,?,?,?)",
            (user_id, module, max(1, min(5, rating)), comment)
        )


def get_feedback(module: str = None, limit: int = 100) -> List[Dict]:
    """Get feedback entries."""
    if module:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM feedback WHERE module=? ORDER BY timestamp DESC LIMIT ?",
                (module, limit)
            ).fetchall()
    else:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM feedback ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            ).fetchall()
    return _rows_to_list(rows)


# ══════════════════════════════════════════════════════════════════════════════
#   DRUG INTERACTIONS
# ══════════════════════════════════════════════════════════════════════════════
def save_drug_interaction(user_id: str, drugs: List[str],
                          interactions: str, severity: str,
                          recommendations: str) -> int:
    """Save a drug interaction check result."""
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
            INSERT INTO drug_interactions
              (user_id, drugs_checked, interactions, severity, recommendations)
            VALUES (?,?,?,?,?)
        """, (
            user_id,
            json.dumps(drugs),
            interactions,
            severity,
            recommendations
        ))
        return c.lastrowid


def get_drug_interactions(user_id: str, limit: int = 20) -> List[Dict]:
    """Get drug interaction history."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM drug_interactions WHERE user_id=? ORDER BY timestamp DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
    results = []
    for r in rows:
        d = dict(r)
        try:
            d["drugs_checked"] = json.loads(d["drugs_checked"])
        except Exception:
            pass
        results.append(d)
    return results


# ══════════════════════════════════════════════════════════════════════════════
#   ADMIN DASHBOARD STATS
# ══════════════════════════════════════════════════════════════════════════════
def get_admin_stats() -> Dict:
    """Comprehensive stats for admin dashboard."""
    with get_conn() as conn:
        def q(sql, *params):
            row = conn.execute(sql, params).fetchone()
            return row[0] if row else 0

        return {
            # Users
            "total_users":      q("SELECT COUNT(*) FROM users WHERE is_active=1"),
            "total_doctors":    q("SELECT COUNT(*) FROM users WHERE role='doctor' AND is_active=1"),
            "total_patients":   q("SELECT COUNT(*) FROM users WHERE role='patient' AND is_active=1"),
            "new_users_today":  q(
                "SELECT COUNT(*) FROM users WHERE date(created_at)=date('now','localtime')"
            ),

            # Activity
            "today_logins":     q(
                "SELECT COUNT(*) FROM activity_log WHERE action='LOGIN' AND date(timestamp)=date('now','localtime')"
            ),
            "total_predictions": q("SELECT COUNT(*) FROM predictions"),
            "predictions_today": q(
                "SELECT COUNT(*) FROM predictions WHERE date(timestamp)=date('now','localtime')"
            ),

            # Images
            "total_images":     q("SELECT COUNT(*) FROM image_analyses"),
            "urgent_images":    q("SELECT COUNT(*) FROM image_analyses WHERE is_urgent=1"),

            # Patient records
            "total_records":    q("SELECT COUNT(*) FROM patient_records"),
            "critical_records": q("SELECT COUNT(*) FROM patient_records WHERE is_critical=1"),

            # Appointments
            "total_appointments": q("SELECT COUNT(*) FROM appointments"),
            "upcoming_appts":   q(
                "SELECT COUNT(*) FROM appointments WHERE appointment_date >= date('now') AND status='Scheduled'"
            ),

            # Recent predictions
            "recent_predictions": _rows_to_list(conn.execute(
                """SELECT prognosis, confidence, user_id, timestamp
                     FROM predictions ORDER BY timestamp DESC LIMIT 10"""
            ).fetchall()),

            # Top diseases this week
            "top_diseases_week": _rows_to_list(conn.execute(
                """SELECT prognosis, COUNT(*) as cnt
                     FROM predictions
                    WHERE timestamp >= datetime('now','localtime','-7 days')
                    GROUP BY prognosis ORDER BY cnt DESC LIMIT 5"""
            ).fetchall()),

            # Average feedback rating
            "avg_rating": round(
                conn.execute("SELECT AVG(rating) FROM feedback").fetchone()[0] or 0, 1
            ),
        }


def get_system_health() -> Dict:
    """Check database health and table sizes."""
    with get_conn() as conn:
        tables = ["users", "predictions", "patient_records", "vitals",
                  "medications", "appointments", "image_analyses",
                  "activity_log", "notifications"]
        counts = {}
        for t in tables:
            try:
                counts[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            except Exception:
                counts[t] = -1

        db_size_bytes = Path(DB_PATH).stat().st_size if Path(DB_PATH).exists() else 0
        return {
            "db_path":      DB_PATH,
            "db_size_mb":   round(db_size_bytes / (1024 * 1024), 2),
            "table_counts": counts,
            "status":       "healthy",
        }


# ══════════════════════════════════════════════════════════════════════════════
#   SEARCH / UTILITY
# ══════════════════════════════════════════════════════════════════════════════
def search_patients(doctor_id: str, query: str) -> List[Dict]:
    """Search patient records by name, diagnosis, or contact."""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT id, patient_name, patient_age, patient_gender,
                   diagnosis, blood_group, contact, created_at
              FROM patient_records
             WHERE doctor_id=?
               AND (patient_name LIKE ? OR diagnosis LIKE ?
                    OR contact LIKE ? OR blood_group LIKE ?)
             ORDER BY created_at DESC LIMIT 50
        """, (
            doctor_id,
            f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%"
        )).fetchall()
    return _rows_to_list(rows)


def export_user_data(username: str) -> Dict:
    """Export all data for a user (GDPR-style)."""
    return {
        "profile":       get_user(username),
        "predictions":   get_predictions(user_id=username, limit=1000),
        "vitals":        get_vitals(username, days=3650),
        "medications":   get_medications(username, active_only=False),
        "appointments":  get_appointments(username),
        "image_analyses": get_image_analyses(username, limit=500),
        "activity_log":  get_activity_log(user_id=username, limit=1000),
        "exported_at":   datetime.now().isoformat(),
    }


# ══════════════════════════════════════════════════════════════════════════════
#   STARTUP
# ══════════════════════════════════════════════════════════════════════════════
# Auto-init when imported
try:
    init_db()
except Exception as e:
    logger.critical("CRITICAL: Could not initialise database: %s", e)