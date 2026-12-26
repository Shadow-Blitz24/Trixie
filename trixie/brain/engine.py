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


def recommend(wardrobe: list[Item], request: Request, n: int = 3) -> list[Outfit]:
    """The best n outfits, each with a different top so the choices feel different."""
    ranked = sorted(candidates(wardrobe, request), key=lambda o: o.score, reverse=True)
    picks: list[Outfit] = []
    used_tops: set[int] = set()
    for outfit in ranked:
        top_id = outfit.items[0].id
        if top_id in used_tops:
            continue
        picks.append(add_accessories(outfit, wardrobe, request))
        used_tops.add(top_id)
        if len(picks) == n:
            break
    return picks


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
