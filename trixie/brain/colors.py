"""Simple colour rules: which colours look good together."""
from __future__ import annotations

import colorsys


def _hsl(hex_color: str) -> tuple[float, float, float]:
    """Hex like "#C0592B" -> (hue in degrees, saturation 0-1, lightness 0-1)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    return hue * 360, sat, light


def is_neutral(hex_color: str) -> bool:
    """White, black, grey, navy, beige, tan, brown: they go with almost anything."""
    hue, sat, light = _hsl(hex_color)
    if sat < 0.18 or light < 0.15 or light > 0.9:
        return True
    if 200 <= hue <= 240 and light < 0.35:      # navy
        return True
    if 15 <= hue <= 45 and (sat < 0.6 or light < 0.4):  # beige, tan, khaki, brown
        return True
    return False


def hue_gap(a: str, b: str) -> float:
    """Distance between two hues on the colour wheel, 0 to 180."""
    gap = abs(_hsl(a)[0] - _hsl(b)[0]) % 360
    return min(gap, 360 - gap)


def pair_score(a: str, b: str) -> float:
    """How well two colours go together: 1 = great, 0 = okay, negative = clash."""
    if is_neutral(a) or is_neutral(b):
        return 1.0
    gap = hue_gap(a, b)
    if gap <= 30:        # close colours, e.g. two blues
        return 0.6
    if gap >= 150:       # opposite colours, e.g. rust and teal
        return 0.8
    if 60 <= gap <= 120:  # awkward middle, e.g. green and purple
        return -1.0
    return 0.0


def palette_score(colors: list[str]) -> float:
    """Average of every pair. Too many bold colours also costs a little."""
    if len(colors) < 2:
        return 1.0
    pairs = [pair_score(a, b) for i, a in enumerate(colors) for b in colors[i + 1:]]
    bold = sum(1 for c in colors if not is_neutral(c))
    penalty = 0.4 * max(0, bold - 2)
    return sum(pairs) / len(pairs) - penalty
