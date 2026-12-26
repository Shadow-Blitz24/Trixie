"""A sample wardrobe so the app has something to show on first run."""
from __future__ import annotations

from pathlib import Path

from .db import add_item, connect, create_user, init_db

DEMO_EMAIL = "demo@trixie.app"
DEMO_NAME = "Arjun"

SAMPLE_WARDROBE = [
    # name, category, kind, color, color_name, style, formality, warmth, rain_ok
    ("White oxford shirt", "top", "shirt", "#F7F7F2", "white", "western", 3, 1, True),
    ("Sky blue shirt", "top", "shirt", "#9CC3E6", "sky blue", "western", 3, 1, True),
    ("Olive tee", "top", "tee", "#6B7A3A", "olive", "western", 1, 1, True),
    ("Black tee", "top", "tee", "#1A1A1A", "black", "western", 1, 1, True),
    ("Green silk kurta", "top", "kurta", "#1E6B4E", "green", "ethnic", 5, 1, True),
    ("Navy chinos", "bottom", "chinos", "#1F2A44", "navy", "western", 3, 1, True),
    ("Beige chinos", "bottom", "chinos", "#D8C4A0", "beige", "western", 3, 1, True),
    ("Blue jeans", "bottom", "jeans", "#3B5A8C", "blue", "western", 2, 2, True),
    ("Cream churidar", "bottom", "churidar", "#EFE6D2", "cream", "ethnic", 5, 1, True),
    ("White sneakers", "shoes", "sneakers", "#F2F2F2", "white", "western", 2, 1, True),
    ("Black leather derbies", "shoes", "derbies", "#1A1A1A", "black", "western", 4, 1, True),
    ("Brown juttis", "shoes", "juttis", "#6B3E1F", "brown", "ethnic", 5, 1, False),
    ("Tan Nehru jacket", "layer", "nehru jacket", "#C4955C", "tan", "ethnic", 5, 2, True),
    ("Denim jacket", "layer", "jacket", "#4A6A9A", "denim", "western", 2, 2, True),
    ("Gold-tone watch", "accessory", "watch", "#C9A24A", "gold", "western", 4, 1, True),
    ("Black spectacles", "accessory", "spectacles", "#1A1A1A", "black", "western", 3, 1, True),
]


def ensure_demo_user(path: Path | None = None) -> int:
    """Create the demo account with the sample wardrobe, once. Returns its user id.

    The demo account has a random password nobody knows; you open it with the
    "Try the demo" button, not by typing a password.
    """
    init_db(path)
    with connect(path) as c:
        row = c.execute("SELECT id FROM users WHERE email = ?", (DEMO_EMAIL,)).fetchone()
    if row:
        return row["id"]
    import secrets
    uid = create_user(DEMO_EMAIL, DEMO_NAME, secrets.token_urlsafe(24), path)
    for name, cat, kind, color, cname, style, formality, warmth, rain_ok in SAMPLE_WARDROBE:
        add_item(uid, dict(name=name, category=cat, kind=kind, color=color, color_name=cname, style=style,
                           formality=formality, warmth=warmth, rain_ok=rain_ok), path)
    return uid
