"""Saves users and their wardrobes in a local SQLite file (trixie.db)."""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from trixie.brain.models import Category, Item, Style

DEFAULT_DB = Path(__file__).resolve().parents[2] / "trixie.db"


def db_path() -> Path:
    return Path(os.getenv("TRIXIE_DB", DEFAULT_DB))


@contextmanager
def connect(path: Path | None = None):
    conn = sqlite3.connect(path or db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    city          TEXT DEFAULT '',
    lat           REAL,
    lon           REAL
);
CREATE TABLE IF NOT EXISTS items (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    category   TEXT NOT NULL,
    kind       TEXT NOT NULL,
    color      TEXT NOT NULL,
    color_name TEXT DEFAULT '',
    style      TEXT NOT NULL DEFAULT 'western',
    formality  INTEGER NOT NULL,
    warmth     INTEGER NOT NULL DEFAULT 1,
    rain_ok    INTEGER NOT NULL DEFAULT 1,
    times_worn INTEGER NOT NULL DEFAULT 0,
    last_worn  TEXT,
    photo      TEXT
);
"""


def _repair_colors(c: sqlite3.Connection) -> None:
    """Early versions saved the colour picker's default navy even when the user typed another colour name."""
    from trixie.brain.colors import hex_for
    rows = c.execute("SELECT id, color_name FROM items WHERE color = '#1F2A44' AND color_name != ''").fetchall()
    for row in rows:
        real = hex_for(row["color_name"])
        if real and real != "#1F2A44":
            c.execute("UPDATE items SET color = ? WHERE id = ?", (real, row["id"]))


def init_db(path: Path | None = None) -> None:
    with connect(path) as c:
        c.executescript(SCHEMA)
        cols = {r["name"] for r in c.execute("PRAGMA table_info(items)")}
        if "photo" not in cols:  # databases made before photos existed
            c.execute("ALTER TABLE items ADD COLUMN photo TEXT")
        _repair_colors(c)
        ucols = {r["name"] for r in c.execute("PRAGMA table_info(users)")}
        for col in ("lat", "lon"):  # databases made before live weather existed
            if col not in ucols:
                c.execute(f"ALTER TABLE users ADD COLUMN {col} REAL")


# ---------- users ----------

def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()


def create_user(email: str, name: str, password: str, path: Path | None = None) -> int:
    """Make an account. Raises ValueError if the email is taken or the password is too short."""
    email = email.strip().lower()
    if len(password) < 8:
        raise ValueError("Use at least 8 characters for your password")
    salt = secrets.token_hex(16)
    try:
        with connect(path) as c:
            cur = c.execute(
                "INSERT INTO users (email, name, password_hash, salt) VALUES (?, ?, ?, ?)",
                (email, name.strip(), _hash(password, salt), salt),
            )
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("An account with this email already exists") from None


def check_login(email: str, password: str, path: Path | None = None) -> dict | None:
    """Return the user if the email and password match, else None."""
    with connect(path) as c:
        row = c.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
    if row and hmac.compare_digest(row["password_hash"], _hash(password, row["salt"])):
        return {"id": row["id"], "email": row["email"], "name": row["name"]}
    return None


def get_user(user_id: int, path: Path | None = None) -> dict | None:
    with connect(path) as c:
        row = c.execute("SELECT id, email, name, city, lat, lon FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def set_city(user_id: int, label: str, lat: float, lon: float, path: Path | None = None) -> None:
    with connect(path) as c:
        c.execute("UPDATE users SET city = ?, lat = ?, lon = ? WHERE id = ?", (label[:120], lat, lon, user_id))


# ---------- wardrobe ----------

def _to_item(row: sqlite3.Row, today: date) -> Item:
    days = (today - date.fromisoformat(row["last_worn"])).days if row["last_worn"] else None
    return Item(
        id=row["id"], name=row["name"], category=Category(row["category"]), kind=row["kind"],
        color=row["color"], color_name=row["color_name"], style=Style(row["style"]),
        formality=row["formality"], warmth=row["warmth"], rain_ok=bool(row["rain_ok"]),
        times_worn=row["times_worn"], days_since_worn=days, photo=row["photo"],
    )


def add_item(user_id: int, item: dict, path: Path | None = None) -> int:
    """Save a new piece. `item` has the same fields as brain.models.Item, minus id."""
    checked = Item(id=0, **item)  # validates the fields before saving
    with connect(path) as c:
        cur = c.execute(
            """INSERT INTO items (user_id, name, category, kind, color, color_name, style,
                                  formality, warmth, rain_ok, photo)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, checked.name, checked.category.value, checked.kind, checked.color,
             checked.color_name, checked.style.value, checked.formality, checked.warmth, int(checked.rain_ok),
             checked.photo),
        )
        return cur.lastrowid


def list_items(user_id: int, path: Path | None = None, today: date | None = None) -> list[Item]:
    today = today or date.today()
    with connect(path) as c:
        rows = c.execute("SELECT * FROM items WHERE user_id = ? ORDER BY times_worn DESC, id", (user_id,)).fetchall()
    return [_to_item(r, today) for r in rows]


def delete_item(user_id: int, item_id: int, path: Path | None = None) -> bool:
    with connect(path) as c:
        cur = c.execute("DELETE FROM items WHERE id = ? AND user_id = ?", (item_id, user_id))
        return cur.rowcount == 1


def mark_worn(user_id: int, item_ids: list[int], on: date | None = None, path: Path | None = None) -> None:
    """Record that these pieces were worn (used for 'rarely worn' and avoiding repeats)."""
    on = on or date.today()
    with connect(path) as c:
        c.executemany(
            "UPDATE items SET times_worn = times_worn + 1, last_worn = ? WHERE id = ? AND user_id = ?",
            [(on.isoformat(), i, user_id) for i in item_ids],
        )
