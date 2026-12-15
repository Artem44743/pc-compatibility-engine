import hashlib
import hmac
import secrets
import sqlite3
import time
import jwt
from typing import Any

from .catalog import database_path

SESSION_COOKIE = "pc_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 7


def ensure_auth_tables() -> None:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_builds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_build_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                build_id INTEGER NOT NULL REFERENCES saved_builds(id) ON DELETE CASCADE,
                category TEXT NOT NULL,
                component_id TEXT NOT NULL,
                component_name TEXT NOT NULL,
                price INTEGER NOT NULL
            )
            """
        )
        columns = {row[1] for row in connection.execute("PRAGMA table_info(users)").fetchall()}
        if "display_name" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN display_name TEXT NOT NULL DEFAULT ''")
        if "role" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
        connection.execute("CREATE TABLE IF NOT EXISTS auth_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        connection.execute("INSERT OR IGNORE INTO auth_settings VALUES ('jwt_secret', ?)", (secrets.token_hex(32),))
        connection.execute("CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_saved_builds_user ON saved_builds(user_id)")
        connection.commit()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=64)
    return f"scrypt${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, salt_hex, digest_hex = stored_hash.split("$", 2)
        if algorithm != "scrypt":
            return False
        expected = bytes.fromhex(digest_hex)
        actual = bytes.fromhex(_hash_password(password, bytes.fromhex(salt_hex)).split("$", 2)[2])
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def create_user(email: str, display_name: str, password: str) -> dict[str, Any]:
    ensure_auth_tables()
    email = normalize_email(email)
    now = int(time.time())
    password_hash = _hash_password(password)
    try:
        with sqlite3.connect(database_path()) as connection:
            cursor = connection.execute(
                "INSERT INTO users(email, display_name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (email, display_name.strip(), password_hash, now),
            )
            user_id = cursor.lastrowid
            connection.commit()
    except sqlite3.IntegrityError as error:
        raise ValueError("Пользователь с таким email уже зарегистрирован.") from error
    return {"id": user_id, "email": email, "name": display_name.strip()}


def authenticate_user(email: str, password: str) -> dict[str, Any] | None:
    ensure_auth_tables()
    with sqlite3.connect(database_path()) as connection:
        row = connection.execute(
            "SELECT id, email, display_name, password_hash FROM users WHERE email = ? COLLATE NOCASE",
            (normalize_email(email),),
        ).fetchone()
    if not row or not _verify_password(password, row[3]):
        return None
    return {"id": row[0], "email": row[1], "name": row[2] or row[1].split("@", 1)[0]}


def create_session(user_id: int) -> str:
    ensure_auth_tables()
    token = secrets.token_urlsafe(32)
    with sqlite3.connect(database_path()) as connection:
        connection.execute(
            "INSERT INTO sessions(token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user_id, int(time.time()) + SESSION_TTL_SECONDS),
        )
        connection.commit()
    return token


def get_user_by_session(token: str | None) -> dict[str, Any] | None:
    ensure_auth_tables()
    if not token:
        return None
    now = int(time.time())
    with sqlite3.connect(database_path()) as connection:
        connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        row = connection.execute(
            """
            SELECT users.id, users.email, users.display_name, users.role
            FROM sessions JOIN users ON users.id = sessions.user_id
            WHERE sessions.token = ? AND sessions.expires_at > ?
            """,
            (token, now),
        ).fetchone()
        connection.commit()
    return {"id": row[0], "email": row[1], "name": row[2] or row[1].split("@", 1)[0], "role": row[3]} if row else None


def issue_access_token(user_id: int) -> str:
    session = create_session(user_id)
    with sqlite3.connect(database_path()) as connection:
        secret = connection.execute("SELECT value FROM auth_settings WHERE key = 'jwt_secret'").fetchone()[0]
    now = int(time.time())
    return jwt.encode({"sub": str(user_id), "jti": session, "iat": now, "exp": now + SESSION_TTL_SECONDS}, secret, algorithm="HS256")


def verify_access_token(token: str | None) -> tuple[dict[str, Any] | None, str | None]:
    ensure_auth_tables()
    if not token:
        return None, None
    with sqlite3.connect(database_path()) as connection:
        secret = connection.execute("SELECT value FROM auth_settings WHERE key = 'jwt_secret'").fetchone()[0]
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "iat", "sub", "jti"]})
        user = get_user_by_session(payload["jti"])
        if user and str(user["id"]) == payload["sub"]:
            return user, payload["jti"]
    except (jwt.PyJWTError, KeyError, TypeError):
        pass
    return None, None


def delete_session(token: str | None) -> None:
    if not token:
        return
    ensure_auth_tables()
    with sqlite3.connect(database_path()) as connection:
        connection.execute("DELETE FROM sessions WHERE token = ?", (token,))
        connection.commit()


def save_build(user_id: int, name: str, components: list[dict[str, Any]]) -> int:
    ensure_auth_tables()
    now = int(time.time())
    with sqlite3.connect(database_path()) as connection:
        cursor = connection.execute(
            "INSERT INTO saved_builds(user_id, name, created_at) VALUES (?, ?, ?)",
            (user_id, name.strip(), now),
        )
        build_id = cursor.lastrowid
        connection.executemany(
            """
            INSERT INTO saved_build_items(build_id, category, component_id, component_name, price)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (build_id, item["category"], item["id"], item["name"], item["price"])
                for item in components
            ],
        )
        connection.commit()
    return build_id


def list_saved_builds(user_id: int) -> list[dict[str, Any]]:
    ensure_auth_tables()
    with sqlite3.connect(database_path()) as connection:
        builds = connection.execute(
            "SELECT id, name, created_at FROM saved_builds WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (user_id,),
        ).fetchall()
        items = connection.execute(
            """
            SELECT saved_build_items.build_id, category, component_id, component_name, price
            FROM saved_build_items JOIN saved_builds ON saved_builds.id = saved_build_items.build_id
            WHERE saved_builds.user_id = ? ORDER BY saved_build_items.id
            """,
            (user_id,),
        ).fetchall()
    grouped: dict[int, list[dict[str, Any]]] = {}
    for build_id, category, component_id, component_name, price in items:
        grouped.setdefault(build_id, []).append(
            {"category": category, "id": component_id, "name": component_name, "price": price}
        )
    return [
        {
            "id": build_id,
            "name": name,
            "created_at": created_at,
            "items": grouped.get(build_id, []),
            "total_price": sum(item["price"] for item in grouped.get(build_id, [])),
        }
        for build_id, name, created_at in builds
    ]


def delete_saved_build(user_id: int, build_id: int) -> bool:
    ensure_auth_tables()
    with sqlite3.connect(database_path()) as connection:
        cursor = connection.execute("DELETE FROM saved_builds WHERE id = ? AND user_id = ?", (build_id, user_id))
        connection.commit()
    return cursor.rowcount > 0
