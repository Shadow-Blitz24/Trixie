"""Builds outfits from a wardrobe: try combinations, drop rule-breakers, rank the rest."""
from __future__ import annotations

from itertools import product

from .models import Category, Item, Outfit, Request
from .rules import accessory_gain, hard_rule_breaks, metal, score


def _by(wardrobe: list[Item], cat: Category) -> list[Item]:
    return [i for i in wardrobe if i.category == cat]


def candidates(wardrobe: list[Item], request: Request) -> list[Outfit]:
    """Every valid top + bottom + shoes (+ optional layer), scored."""
    tops, bottoms, shoes = _by(wardrobe, Category.TOP), _by(wardrobe, Category.BOTTOM), _by(wardrobe, Category.SHOES)
    layers: list[Item | None] = [None, *_by(wardrobe, Category.LAYER)]

    found: list[Outfit] = []
    for top, bottom, shoe, layer in product(tops, bottoms, shoes, layers):
        pieces = [top, bottom, shoe] + ([layer] if layer else [])
        if hard_rule_breaks(pieces, request):
            continue
        s, reasons = score(pieces, request)
        found.append(Outfit(items=pieces, score=s, reasons=reasons))
    return found


def add_accessories(outfit: Outfit, wardrobe: list[Item], request: Request) -> Outfit:
    """Add each accessory that improves the look: any number, one of each kind, one metal tone."""
    helpful = [(accessory_gain(a, outfit.items, request), a) for a in _by(wardrobe, Category.ACCESSORY)]
    helpful = [(g, a) for g, a in helpful if g > 0]

    def best_per_kind(allowed_metal: str | None) -> dict[str, tuple[float, Item]]:
        best: dict[str, tuple[float, Item]] = {}
        for gain, acc in helpful:
            if metal(acc) not in (None, allowed_metal):
                continue
            if gain > best.get(acc.kind, (0.0, acc))[0]:
                best[acc.kind] = (gain, acc)
        return best

    options = [best_per_kind(m) for m in ("gold", "silver")]
    chosen = max(options, key=lambda b: sum(g for g, _ in b.values()))
    extra = sum(g for g, _ in chosen.values())
    return Outfit(items=outfit.items + [a for _, a in chosen.values()], score=round(outfit.score + extra, 3), reasons=outfit.reasons)


def recommend(wardrobe: list[Item], request: Request, n: int = 3, include: list[int] | None = None) -> list[Outfit]:
    """The best n outfits.

    Looks with different tops come first so the choices feel different; if there are fewer tops than n,
    the rest are filled with other combinations. `include` = ids of pieces the user asked for by name.
    """
    ranked = sorted(candidates(wardrobe, request), key=lambda o: o.score, reverse=True)
    picks: list[Outfit] = []
    used_tops: set[int] = set()
    if include:  # the best look with the pieces the user named goes first; the others stay available
        wanted = set(include)
        with_them = next((o for o in ranked if wanted <= {i.id for i in o.items}), None)
        if with_them:
            picks.append(with_them)
            used_tops.add(with_them.items[0].id)
    for outfit in ranked:                      # first pass: one look per top
        if outfit.items[0].id in used_tops or outfit in picks:
            continue
        picks.append(outfit)
        used_tops.add(outfit.items[0].id)
        if len(picks) == n:
            break
    for outfit in ranked:                      # second pass: fill up with other combinations
        if len(picks) == n:
            break
        if outfit not in picks:
            picks.append(outfit)
    return [add_accessories(o, wardrobe, request) for o in picks]


def mentioned_items(wardrobe: list[Item], text: str) -> list[int]:
    """Pieces the user named, e.g. "black boots" -> the id of their black boots."""
    from .colors import COLOR_NAMES
    t = f" {text.lower()} "
    colors_said = [c for c in COLOR_NAMES if f" {c} " in t or f" {c}," in t]
    found = []
    for item in wardrobe:
        kind = item.kind.lower()
        kind_said = any(f" {w} " in t or f" {w}," in t or f" {w}." in t
                        for w in {kind, kind.rstrip("s"), kind + "s", item.name.lower()})
        if not kind_said:
            continue
        if colors_said and (item.color_name or "").lower() not in colors_said and not any(c in item.name.lower() for c in colors_said):
            continue
        found.append(item.id)
    # one piece per category, so "boots and sneakers" doesn't ask for two pairs of shoes at once
    seen, result = set(), []
    for item in wardrobe:
        if item.id in found and item.category not in seen:
            seen.add(item.category)
            result.append(item.id)
    return result


def missing_for(wardrobe: list[Item], request: Request) -> list[str]:
    """When nothing fits, say what is missing, e.g. "You haven't added any shoes yet"."""
    gaps = []
    for cat, label in [(Category.TOP, "tops"), (Category.BOTTOM, "bottoms"), (Category.SHOES, "shoes")]:
        pieces = _by(wardrobe, cat)
        if not pieces:
            gaps.append(f"You haven't added any {label} yet")
            continue
        ok = [p for p in pieces if not any("too" in b or "calls for" in b for b in hard_rule_breaks([p], request))]
        if not ok:
            gaps.append(f"None of your {label} suit this occasion")
    return gaps


def partial_look(wardrobe: list[Item], request: Request) -> Outfit | None:
    """Best top + bottom when there are no suitable shoes yet, so the user sees what's close."""
    best: Outfit | None = None
    for top, bottom in product(_by(wardrobe, Category.TOP), _by(wardrobe, Category.BOTTOM)):
        if hard_rule_breaks([top, bottom], request):
            continue
        s, reasons = score([top, bottom], request)
        if best is None or s > best.score:
            best = Outfit(items=[top, bottom], score=s, reasons=reasons)
    return best
