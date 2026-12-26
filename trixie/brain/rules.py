"""The style rules. Each hard rule returns a reason when an outfit breaks it."""
from __future__ import annotations

from dataclasses import dataclass

from .colors import is_neutral, palette_score
from .models import Category, Item, Request, Style


@dataclass(frozen=True)
class Occasion:
    label: str
    min_formality: int
    max_formality: int
    style: Style | None = None   # None = western or ethnic both fine


OCCASIONS: dict[str, Occasion] = {
    "casual": Occasion("Casual day out", 1, 3),
    "office": Occasion("Office", 3, 4, Style.WESTERN),
    "date": Occasion("Date night", 2, 4),
    "party": Occasion("Party", 2, 4),
    "wedding": Occasion("Wedding", 4, 5, Style.ETHNIC),
    "festive": Occasion("Festival or puja", 3, 5, Style.ETHNIC),
}

ETHNIC_ONLY_SHOES = {"juttis", "mojaris", "kolhapuris"}
SPORTY_SHOES = {"sneakers", "trainers", "sports shoes"}
OFFICE_SHOES = {"derbies", "oxfords", "brogues"}


def occasion_for(request: Request) -> Occasion:
    return OCCASIONS.get(request.occasion, OCCASIONS["casual"])


# ---------- hard rules: break one and the outfit is out ----------

def hard_rule_breaks(outfit: list[Item], request: Request) -> list[str]:
    occ = occasion_for(request)
    w = request.weather
    clothes = [i for i in outfit if i.category != Category.ACCESSORY]
    breaks: list[str] = []

    for item in clothes:
        if not occ.min_formality <= item.formality <= occ.max_formality:
            breaks.append(f"{item.name} is too {'casual' if item.formality < occ.min_formality else 'formal'} for {occ.label.lower()}")

    top = next((i for i in clothes if i.category == Category.TOP), None)
    bottom = next((i for i in clothes if i.category == Category.BOTTOM), None)
    shoes = next((i for i in clothes if i.category == Category.SHOES), None)

    if occ.style is not None and top is not None and top.style != occ.style:
        breaks.append(f"{occ.label} calls for {occ.style.value} wear, not a {top.kind}")

    if top and bottom and top.style == Style.ETHNIC and bottom.kind not in {"churidar", "pyjama", "dhoti", "jeans"}:
        breaks.append(f"A {top.kind} doesn't go with {bottom.kind}")
    if top and bottom and bottom.style == Style.ETHNIC and top.style != Style.ETHNIC:
        breaks.append(f"A {bottom.kind} needs a kurta on top")

    if shoes and top:
        if shoes.kind in ETHNIC_ONLY_SHOES and top.style != Style.ETHNIC:
            breaks.append(f"{shoes.kind.capitalize()} only go with ethnic wear")
        if shoes.kind in SPORTY_SHOES and top.style == Style.ETHNIC and occ.min_formality >= 4:
            breaks.append("Sneakers are too casual with a kurta at a wedding")

    if w.raining:
        for item in clothes:
            if not item.rain_ok:
                breaks.append(f"{item.name} will get ruined in the rain")

    if w.temp_c >= 30:
        for item in clothes:
            if item.warmth >= 3:
                breaks.append(f"{item.name} is too warm for {w.temp_c:.0f}°")

    return breaks


# ---------- soft scoring: higher is better ----------

def score(outfit: list[Item], request: Request) -> tuple[float, list[str]]:
    """Return a score and the plain-English reasons behind it."""
    occ = occasion_for(request)
    w = request.weather
    clothes = [i for i in outfit if i.category != Category.ACCESSORY]
    reasons: list[str] = []
    total = 0.0

    # 1. Colours
    pal = palette_score([i.color for i in clothes])
    total += 2.0 * pal
    if pal >= 0.8:
        reasons.append("The colours go well together")
    elif pal < 0:
        reasons.append("Some colours clash")

    # 2. Pieces at a similar level of dressiness
    levels = [i.formality for i in clothes]
    spread = max(levels) - min(levels)
    total += 1.0 - 0.5 * spread
    if spread == 0:
        reasons.append("Every piece is equally dressy")

    # 3. Right on target for the occasion
    target = (occ.min_formality + occ.max_formality) / 2
    avg = sum(levels) / len(levels)
    total += 1.0 - abs(avg - target) * 0.5

    # 4. Matching style: ethnic tops look best with ethnic shoes and jackets
    top = next((i for i in clothes if i.category == Category.TOP), None)
    if top is not None and top.style == Style.ETHNIC:
        matched = [i for i in clothes if i.category in (Category.SHOES, Category.LAYER) and i.style == Style.ETHNIC]
        total += 0.6 * len(matched)
        if any(i.category == Category.SHOES for i in matched):
            reasons.append("Ethnic from head to toe")
        if any(i.category == Category.SHOES and i.kind in OFFICE_SHOES for i in clothes):
            total -= 0.4

    # 5. Weather comfort
    warmth = sum(i.warmth for i in clothes)
    if w.temp_c < 18:
        total += 0.3 * warmth
        if any(i.category == Category.LAYER for i in clothes):
            reasons.append("A layer for the cold")
    elif w.temp_c >= 28:
        total -= 0.3 * max(0, warmth - len(clothes))
    if w.raining and all(i.rain_ok for i in clothes):
        reasons.append("Rain-ready")

    # 6. Freshness: prefer things not worn recently
    fresh = [i.days_since_worn for i in clothes]
    if all(d is None or d >= 7 for d in fresh):
        total += 0.5
    if any(d is not None and d <= 2 for d in fresh):
        total -= 0.8
        reasons.append("You wore part of this very recently")

    return round(total, 3), reasons


# ---------- accessories: add one only if it makes the outfit better ----------

ACCESSORY_FIT = {
    # kind: occasions where it adds something
    "watch": {"office", "date", "party", "wedding", "festive", "casual"},
    "ring": {"wedding", "festive", "party", "date"},
    "pendant": {"casual", "party", "festive", "date"},
    "spectacles": {"office", "casual", "date"},
    "bracelet": {"casual", "party", "festive"},
}


def metal(acc: Item) -> str | None:
    """Rough metal tone of an accessory: "gold", "silver" or None."""
    from .colors import _hsl
    hue, sat, light = _hsl(acc.color)
    if sat < 0.15 and light > 0.55:
        return "silver"
    if 35 <= hue <= 55 and sat >= 0.35:
        return "gold"
    return None


def accessory_gain(acc: Item, outfit: list[Item], request: Request) -> float:
    """How much one accessory improves the outfit. Zero or less means leave it out."""
    if request.occasion not in ACCESSORY_FIT.get(acc.kind, set()):
        return 0.0
    occ = occasion_for(request)
    gain = 0.4
    if not occ.min_formality <= acc.formality <= occ.max_formality:
        gain -= 0.5
    if metal(acc):          # gold and silver count as neutral metals
        return round(gain, 3)
    colors = [i.color for i in outfit if i.category != Category.ACCESSORY]
    if palette_score(colors + [acc.color]) < palette_score(colors):
        gain -= 0.3
    if not is_neutral(acc.color) and any(not is_neutral(c) for c in colors):
        gain -= 0.1
    return round(gain, 3)
