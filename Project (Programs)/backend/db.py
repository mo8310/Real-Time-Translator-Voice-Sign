import os
import sqlite3
from datetime import datetime, timezone
import bcrypt
from dotenv import load_dotenv

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BACKEND_DIR)
REPO_ROOT = os.path.dirname(PROJECT_DIR)
DB_PATH = os.environ.get("ISHARA_DB_PATH", os.path.join(PROJECT_DIR, "ishara.db"))


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not plain_password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def init_db():
    load_dotenv(os.path.join(REPO_ROOT, ".env"))
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'Student',
                preference TEXT NOT NULL DEFAULT 'Sign Language User',
                dob TEXT NOT NULL DEFAULT '',
                gender TEXT NOT NULL DEFAULT '',
                linkedin TEXT NOT NULL DEFAULT '',
                bio TEXT NOT NULL DEFAULT '',
                is_admin INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS translations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                mode TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()
    seed_users_from_env()


def seed_users_from_env():
    admin_email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD") or ""
    if admin_email and admin_password:
        if not get_user_by_email(admin_email):
            create_user(
                name="Alfy",
                email=admin_email,
                password=admin_password,
                role="Admin",
                preference="Sign Language User",
                gender="",
                is_admin=True,
            )

    test_email = (os.environ.get("TEST_USER_EMAIL") or "").strip().lower()
    test_password = os.environ.get("TEST_USER_PASSWORD") or ""
    test_name = (os.environ.get("TEST_USER_NAME") or "Ishara Test User").strip()
    if test_email and test_password:
        if not get_user_by_email(test_email):
            create_user(
                name=test_name,
                email=test_email,
                password=test_password,
                role="Student",
                preference="Sign Language User",
                gender="",
                is_admin=False,
            )


def _row_to_user(row):
    if not row:
        return None
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "preference": row["preference"],
        "dob": row["dob"],
        "gender": row["gender"],
        "linkedin": row["linkedin"],
        "bio": row["bio"],
        "is_admin": bool(row["is_admin"]),
        "created_at": row["created_at"],
    }


def get_user_by_id(user_id: int):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _row_to_user(row)


def get_user_by_email(email: str):
    if not email:
        return None
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
        return _row_to_user(row)


def create_user(
    name: str,
    email: str,
    password: str,
    role: str = "Student",
    preference: str = "Sign Language User",
    gender: str = "",
    is_admin: bool = False,
):
    clean_email = (email or "").strip().lower()
    if not name or not clean_email or not password:
        return None
    now = datetime.now(timezone.utc).isoformat()
    pw_hash = hash_password(password)
    try:
        with _connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO users (name, email, password_hash, role, preference, gender, is_admin, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name.strip(),
                    clean_email,
                    pw_hash,
                    role.strip() or "Student",
                    preference.strip() or "Sign Language User",
                    (gender or "").strip(),
                    1 if is_admin else 0,
                    now,
                ),
            )
            conn.commit()
            return get_user_by_id(cur.lastrowid)
    except sqlite3.IntegrityError:
        return None


def authenticate_user(email: str, password: str):
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        return None
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (clean_email,)
        ).fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            return None
        return _row_to_user(row)


def update_user_profile(
    user_id: int,
    name: str,
    role: str,
    preference: str,
    dob: str,
    gender: str,
    linkedin: str,
    bio: str,
):
    with _connect() as conn:
        conn.execute(
            """
            UPDATE users
            SET name = ?, role = ?, preference = ?, dob = ?, gender = ?, linkedin = ?, bio = ?
            WHERE id = ?
            """,
            (
                name.strip(),
                role.strip(),
                preference.strip(),
                (dob or "").strip(),
                (gender or "").strip(),
                (linkedin or "").strip(),
                (bio or "").strip(),
                user_id,
            ),
        )
        conn.commit()
    return get_user_by_id(user_id)


def update_user_password(user_id: int, current_password: str, new_password: str) -> bool:
    if not new_password or len(new_password) < 8:
        return False
    with _connect() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not row or not verify_password(current_password, row["password_hash"]):
            return False
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), user_id),
        )
        conn.commit()
    return True


def add_translation(user_id: int, mode: str, content: str):
    clean = (content or "").strip()
    if not user_id or not clean or clean == "--":
        return None
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO translations (user_id, mode, content, created_at) VALUES (?, ?, ?, ?)",
            (user_id, mode, clean, now),
        )
        conn.commit()
        return cur.lastrowid


def get_user_translations(user_id: int, limit: int = 25):
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, mode, content, created_at
            FROM translations
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def clear_user_translations(user_id: int):
    with _connect() as conn:
        conn.execute("DELETE FROM translations WHERE user_id = ?", (user_id,))
        conn.commit()
