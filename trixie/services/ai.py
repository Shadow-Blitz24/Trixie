"""Talking to Nemotron. The AI only understands requests and reads photos; the brain still picks the clothes.

Everything here has a fallback, so the app works with no API key or when the AI is down.
"""
from __future__ import annotations

import base64
import io
import json
import logging
import os
import re

from trixie.brain.rules import OCCASIONS

log = logging.getLogger("trixie.ai")

MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning")
# Reading clothing photos is off in V1: on NVIDIA's free tier the Omni model's photo route timed out
# and nemotron-nano-12b-v2-vl was retired (HTTP 410). Set NVIDIA_VISION_MODEL in .env to turn it on.
VISION_MODEL = os.getenv("NVIDIA_VISION_MODEL", "").strip()
BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")

CATEGORIES = {"top", "bottom", "shoes", "layer", "accessory"}
KINDS = {
    "top": ["shirt", "tee", "polo", "kurta", "overshirt"],
    "bottom": ["chinos", "jeans", "trousers", "shorts", "churidar", "pyjama"],
    "shoes": ["sneakers", "loafers", "derbies", "boots", "juttis", "mojaris"],
    "layer": ["jacket", "blazer", "nehru jacket", "overshirt"],
    "accessory": ["watch", "ring", "pendant", "spectacles", "bracelet"],
}


def enabled() -> bool:
    return bool(os.getenv("NVIDIA_API_KEY", "").strip())


def photos_enabled() -> bool:
    return enabled() and bool(VISION_MODEL)


def _ask(messages: list[dict], max_tokens: int = 1024, timeout: float = 40, model: str | None = None) -> str:
    """Send a chat to Nemotron and return its answer text (without any 'thinking' part).

    Thinking is switched off: these are quick, simple tasks, and thinking made photos time out.
    """
    from openai import BadRequestError, OpenAI  # imported here so the app starts even if this library breaks

    client = OpenAI(api_key=os.environ["NVIDIA_API_KEY"], base_url=BASE_URL, timeout=timeout, max_retries=0)
    args = dict(model=model or MODEL, messages=messages, temperature=0.2, max_tokens=max_tokens)
    try:
        resp = client.chat.completions.create(
            **args, extra_body={"top_k": 1, "chat_template_kwargs": {"enable_thinking": False}})
    except BadRequestError:  # a model that doesn't accept these settings: ask plainly
        resp = client.chat.completions.create(**args)
    text = resp.choices[0].message.content or ""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def extract_json(text: str) -> dict | None:
    """Pull the first {...} block out of a reply, even if the model wrapped it in words or ``` fences."""
    match = re.search(r"\{.*\}", text, flags=re.S)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


# ---------- understanding a request ----------

KEYWORDS = [
    ("wedding", ["wedding", "shaadi", "sangeet", "reception", "mehendi", "haldi", "baraat", "engagement"]),
    ("festive", ["puja", "pooja", "diwali", "festival", "eid", "holi", "navratri", "garba", "temple", "onam", "pongal"]),
    ("office", ["office", "work", "meeting", "interview", "presentation", "client", "conference"]),
    ("date", ["date", "dinner", "anniversary", "romantic"]),
    ("party", ["party", "club", "birthday", "night out", "drinks", "concert"]),
    ("casual", ["casual", "weekend", "brunch", "movie", "mall", "college", "travel", "coffee"]),
]


def guess_occasion(text: str) -> str:
    """No-AI fallback: spot an occasion from keywords."""
    t = text.lower()
    for occasion, words in KEYWORDS:
        if any(w in t for w in words):
            return occasion
    return "casual"


def parse_request(text: str) -> dict:
    """Turn "dress me for Rahul's wedding" into {"occasion": "wedding", "reply": "...", "used_ai": bool}."""
    text = text.strip()[:500]
    fallback = {"occasion": guess_occasion(text), "reply": "", "used_ai": False}
    if not enabled() or not text:
        return fallback
    options = ", ".join(OCCASIONS)
    try:
        answer = _ask([
            {"role": "system", "content": (
                "You are Trixie, a friendly personal stylist for men in India. "
                f"Classify the user's request into exactly one occasion from: {options}. "
                'Reply with JSON only, like {"occasion": "wedding", "reply": "A wedding! Let me dress you up."}. '
                "The reply is one short, warm sentence. Never suggest specific clothes.")},
            {"role": "user", "content": text},
        ], max_tokens=300)
    except Exception as e:  # network down, bad key, rate limit...
        log.warning("AI request failed: %s: %s", type(e).__name__, str(e)[:200])
        return fallback
    data = extract_json(answer) or {}
    occasion = str(data.get("occasion", "")).lower().strip()
    if occasion not in OCCASIONS:
        return fallback
    reply = str(data.get("reply", "")).strip()[:160]
    return {"occasion": occasion, "reply": reply, "used_ai": True}


# ---------- reading a clothing photo ----------

def shrink_photo(data: bytes, max_side: int = 640, max_bytes: int = 150_000) -> bytes:
    """Make the photo small enough to send (NVIDIA limits inline images), as JPEG."""
    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img.thumbnail((max_side, max_side))
    for quality in (82, 70, 58, 45):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        if buf.tell() <= max_bytes:
            return buf.getvalue()
        img.thumbnail((int(img.width * 0.8), int(img.height * 0.8)))
    return buf.getvalue()


def clean_tags(raw: dict) -> dict | None:
    """Keep only valid fields from the model's answer, so bad output can't break the wardrobe."""
    category = str(raw.get("category", "")).lower().strip()
    if category not in CATEGORIES:
        return None
    kind = str(raw.get("kind", "")).lower().strip()
    if kind not in KINDS[category]:
        kind = KINDS[category][0]
    color = str(raw.get("color", "")).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        color = "#808080"

    def clamp(v, lo, hi, default):
        try:
            return max(lo, min(hi, int(v)))
        except (TypeError, ValueError):
            return default

    unsure = raw.get("unsure", [])
    unsure = [str(u).lower() for u in unsure if isinstance(u, str)][:5] if isinstance(unsure, list) else []
    return {
        "name": str(raw.get("name", "")).strip()[:60] or f"{kind.capitalize()}",
        "category": category,
        "kind": kind,
        "color": color.upper(),
        "color_name": str(raw.get("color_name", "")).strip()[:30],
        "formality": clamp(raw.get("formality"), 1, 5, 3),
        "warmth": clamp(raw.get("warmth"), 1, 3, 1),
        "rain_ok": bool(raw.get("rain_ok", True)),
        "unsure": unsure,
    }


def tag_photo(data: bytes) -> dict | None:
    """Ask Nemotron what's in a clothing photo. Returns cleaned tags, or None if it couldn't tell."""
    if not photos_enabled():
        return None
    try:
        small = shrink_photo(data)
    except Exception:
        return None
    image_url = "data:image/jpeg;base64," + base64.b64encode(small).decode()
    kinds = "; ".join(f"{c}: {', '.join(k)}" for c, k in KINDS.items())
    prompt = (
        "This is a photo of one piece of men's clothing or an accessory. Describe it as JSON only, with keys: "
        'name (short, like "Navy chinos"), category (top, bottom, shoes, layer or accessory), '
        f"kind (one of — {kinds}), color (hex like #1F2A44), color_name, "
        "formality (1 gym, 2 casual, 3 smart casual, 4 formal, 5 wedding/festive), warmth (1 light, 2 medium, 3 heavy), "
        "rain_ok (false for suede, leather juttis or delicate fabric), unsure (list of keys you are not confident about). "
        'If it is not clothing, reply {"category": "none"}.'
    )
    try:
        answer = _ask([{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": image_url}},  # image first, as NVIDIA's vision docs suggest
            {"type": "text", "text": prompt},
        ]}], max_tokens=600, model=VISION_MODEL)
    except Exception as e:
        log.warning("Photo tagging failed: %s: %s", type(e).__name__, str(e)[:200])
        return None
    raw = extract_json(answer)
    return clean_tags(raw) if raw else None
