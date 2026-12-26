"""The shapes of the data the outfit brain works with."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    TOP = "top"
    BOTTOM = "bottom"
    SHOES = "shoes"
    LAYER = "layer"          # jackets, Nehru jackets, overshirts
    ACCESSORY = "accessory"  # watches, rings, pendants, spectacles


class Style(str, Enum):
    WESTERN = "western"
    ETHNIC = "ethnic"        # kurta, churidar, juttis, Nehru jacket


class Item(BaseModel):
    """One piece of clothing or accessory the user owns."""

    id: int
    name: str
    category: Category
    kind: str                          # e.g. "shirt", "kurta", "loafers", "watch"
    color: str                         # hex, e.g. "#1F2A44"
    color_name: str = ""
    style: Style = Style.WESTERN
    formality: int = Field(ge=1, le=5)  # 1 = gym, 3 = smart casual, 5 = black tie / wedding
    warmth: int = Field(default=1, ge=1, le=3)  # 1 = light, 3 = heavy
    rain_ok: bool = True               # False for suede, juttis and similar
    times_worn: int = 0
    days_since_worn: int | None = None  # None = never worn
    photo: str | None = None           # file name of the user's photo, if any


class Weather(BaseModel):
    temp_c: float = 26
    raining: bool = False


class Request(BaseModel):
    """What the user asked for."""

    occasion: str = "casual"           # see OCCASIONS in rules.py
    weather: Weather = Weather()


class Outfit(BaseModel):
    items: list[Item]
    score: float
    reasons: list[str] = []

    def names(self) -> list[str]:
        return [i.name for i in self.items]
