"""Builds outfits from a wardrobe: try combinations, drop rule-breakers, rank the rest."""
from __future__ import annotations

import re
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


def recommend(wardrobe: list[Item], request: Request, n: int = 3, include: list[int] | None = None,
              exclude: list[int] | None = None) -> list[Outfit]:
    """The best n outfits.

    Looks with different tops come first so the choices feel different; if there are fewer tops than n,
    the rest are filled with other combinations. `include` = ids of pieces the user asked for by name
    (every look uses them, if they can fit at all),
    `exclude` = ids of pieces they said not to use (these never appear, accessories included).
    """
    if exclude:
        wardrobe = [i for i in wardrobe if i.id not in set(exclude)]
    ranked = sorted(candidates(wardrobe, request), key=lambda o: o.score, reverse=True)
    if include:
        # Every look must use the pieces the user asked for. Only if none of them fit
        # (say the boots break a rule for this occasion) do we fall back to the best looks without them.
        wanted = set(include)
        with_them = [o for o in ranked if wanted <= {i.id for i in o.items}]
        ranked = with_them or ranked
    picks: list[Outfit] = []
    used_tops: set[int] = set()
    for outfit in ranked:                      # first pass: one look per top
        if outfit.items[0].id in used_tops:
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


NEGATIONS = ("without", "no", "not", "never", "except", "avoid", "skip", "excluding", "instead of",
             "other than", "don't want", "dont want", "don't use", "dont use", "no more")


# General words people use for a whole group, e.g. "brown shoes" should find brown loafers.
CATEGORY_WORDS = {
    Category.TOP: ("top", "tops"),
    Category.BOTTOM: ("pants", "pant", "bottoms", "bottom", "trouser"),
    Category.SHOES: ("shoes", "shoe", "footwear"),
    Category.LAYER: ("layer", "layers", "outerwear"),
    Category.ACCESSORY: ("accessory", "accessories"),
}


# Clothing words Trixie knows even when the user doesn't own one, so "black loafers" can be reported as missing.
KNOWN_KINDS = {
    "shirt", "shirts", "tee", "tees", "t-shirt", "polo", "kurta", "overshirt", "sweatshirt", "hoodie",
    "chinos", "jeans", "trousers", "shorts", "churidar", "pyjama",
    "sneakers", "loafers", "derbies", "oxfords", "brogues", "boots", "juttis", "mojaris", "kolhapuris",
    "jacket", "blazer", "nehru jacket", "watch", "ring", "pendant", "spectacles", "bracelet",
}

FILLER = {"my", "the", "a", "an", "your", "some", "any", "pair", "of", "that", "this"}


def _words_for(item: Item) -> set[str]:
    kind = item.kind.lower()
    return {kind, kind.rstrip("s"), kind + "s", item.name.lower(), *CATEGORY_WORDS.get(item.category, ())}


def _colour_before(text: str, pos: int) -> str | None:
    """The colour said just before a clothing word: "navy shirt" -> navy. Skips words like "my" and "the"."""
    from .colors import COLOR_NAMES
    for word in reversed(text[:pos].split()[-3:]):
        if word in COLOR_NAMES:
            return word
        if word not in FILLER:
            return None
    return None


def _mentions(wardrobe: list[Item], text: str) -> list[tuple[int, str, list[Item]]]:
    """Each clothing word in the text, with the pieces it points to.

    "navy shirt and black loafers" -> [(pos, "navy shirt", [navy shirts]), (pos, "black loafers", [black loafers])]
    A colour only applies to the word right after it, so "black" in "black loafers" can't pick a black shirt.
    The list of pieces is empty when the user has nothing that matches.
    """
    from .colors import COLOR_NAMES
    vocab = {w for item in wardrobe for w in _words_for(item)} | {w for ws in CATEGORY_WORDS.values() for w in ws} | KNOWN_KINDS
    found = sorted(((m.start(), m.end(), w) for w in vocab for m in re.finditer(rf"\b{re.escape(w)}\b", text)),
                   key=lambda x: (x[0], -(x[1] - x[0])))
    result, taken_until = [], -1
    for start, end, word in found:
        if start < taken_until:          # inside a longer match, e.g. "shoes" in "brown formal shoes"
            continue
        taken_until = end
        named_colour = next((c for c in COLOR_NAMES if re.search(rf"\b{c}\b", word)), None)
        colour = named_colour or _colour_before(text, start)
        pieces = [it for it in wardrobe if word in _words_for(it) and (
            colour is None or (it.color_name or "").lower() == colour or colour in it.name.lower())]
        label = word if named_colour or not colour else f"{colour} {word}"
        result.append((start, label, pieces))
    return result


def _split(text: str):
    """Parts of the message, each with where its "without"-type word is (None if it has none)."""
    for clause in re.split(r"[,.;!?]|\bbut\b", text.lower()):
        cue = min((m.start() for n in NEGATIONS for m in re.finditer(rf"\b{re.escape(n)}\b", clause)), default=None)
        yield clause, cue


def named_pieces(wardrobe: list[Item], text: str) -> tuple[list[int], list[int]]:
    """Pieces the user wants and doesn't want.

    "a casual look with my black boots" -> ([boots], [])
    "an outfit without black sneakers"  -> ([], [sneakers])
    "no sneakers, but use my boots"     -> ([boots], [sneakers])
    A "without"-type word applies to what follows it, up to the next comma, full stop or "but".
    """
    include, exclude = [], []
    for clause, cue in _split(text):
        for pos, _, pieces in _mentions(wardrobe, clause):
            target = exclude if cue is not None and pos > cue else include
            if target is include:
                pieces = pieces[:1]       # "my shoes" means one pair, not all of them at once
            target.extend(it.id for it in pieces)
    exclude = list(dict.fromkeys(exclude))
    include = [i for i in dict.fromkeys(include) if i not in exclude]
    # one wanted piece per category, so "boots and sneakers" doesn't ask for two pairs of shoes at once
    seen, wanted = set(), []
    for item in wardrobe:
        if item.id in include and item.category not in seen:
            seen.add(item.category)
            wanted.append(item.id)
    return wanted, exclude


def not_found(wardrobe: list[Item], text: str) -> list[str]:
    """Things the user asked for that aren't in their wardrobe, e.g. ["navy shirt"]."""
    return [label for clause, cue in _split(text) for pos, label, pieces in _mentions(wardrobe, clause)
            if not pieces and (cue is None or pos < cue)]


def mentioned_items(wardrobe: list[Item], text: str) -> list[int]:
    """Just the pieces the user wants (kept for older callers)."""
    return named_pieces(wardrobe, text)[0]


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
