"""Tests for the outfit brain. Run with: pytest"""
import pytest

from trixie.brain.colors import is_neutral, pair_score
from trixie.brain.engine import mentioned_items, missing_for, partial_look, recommend
from trixie.brain.models import Category as C
from trixie.brain.models import Item, Request, Style, Weather
from trixie.brain.rules import hard_rule_breaks


def item(id, name, cat, kind, color, formality, **kw):
    return Item(id=id, name=name, category=cat, kind=kind, color=color, formality=formality, **kw)


@pytest.fixture
def wardrobe():
    return [
        item(1, "White oxford shirt", C.TOP, "shirt", "#F7F7F2", 3),
        item(2, "Olive tee", C.TOP, "tee", "#6B7A3A", 1),
        item(3, "Green silk kurta", C.TOP, "kurta", "#1E6B4E", 5, style=Style.ETHNIC),
        item(4, "Navy chinos", C.BOTTOM, "chinos", "#1F2A44", 3),
        item(5, "Blue jeans", C.BOTTOM, "jeans", "#3B5A8C", 2),
        item(6, "Cream churidar", C.BOTTOM, "churidar", "#EFE6D2", 5, style=Style.ETHNIC),
        item(7, "White sneakers", C.SHOES, "sneakers", "#F2F2F2", 2),
        item(8, "Tan suede loafers", C.SHOES, "loafers", "#B07A4A", 3, rain_ok=False),
        item(9, "Brown juttis", C.SHOES, "juttis", "#6B3E1F", 5, style=Style.ETHNIC, rain_ok=False),
        item(10, "Tan Nehru jacket", C.LAYER, "nehru jacket", "#C4955C", 5, style=Style.ETHNIC, warmth=2),
        item(11, "Gold watch", C.ACCESSORY, "watch", "#C9A24A", 4),
        item(12, "Silver ring", C.ACCESSORY, "ring", "#C0C0C0", 4),
        item(13, "Black leather derbies", C.SHOES, "derbies", "#1A1A1A", 4),
        item(14, "Gold ring", C.ACCESSORY, "ring", "#D4AF37", 4),
    ]


# ---------- colours ----------

def test_navy_and_white_count_as_neutral():
    assert is_neutral("#1F2A44")
    assert is_neutral("#F7F7F2")


def test_orange_and_magenta_clash():
    assert pair_score("#E8732A", "#C026D3") < 0


# ---------- hard rules ----------

def test_juttis_never_go_with_a_shirt(wardrobe):
    shirt, chinos, juttis = wardrobe[0], wardrobe[3], wardrobe[8]
    breaks = hard_rule_breaks([shirt, chinos, juttis], Request(occasion="casual"))
    assert any("ethnic" in b for b in breaks)


def test_suede_is_out_when_it_rains(wardrobe):
    shirt, chinos, loafers = wardrobe[0], wardrobe[3], wardrobe[7]
    rainy = Request(occasion="office", weather=Weather(raining=True))
    assert any("rain" in b for b in hard_rule_breaks([shirt, chinos, loafers], rainy))


def test_tee_is_too_casual_for_office(wardrobe):
    tee, chinos, sneakers = wardrobe[1], wardrobe[3], wardrobe[6]
    assert any("too casual" in b for b in hard_rule_breaks([tee, chinos, sneakers], Request(occasion="office")))


# ---------- recommendations ----------

def test_wedding_look_is_kurta_churidar_juttis(wardrobe):
    looks = recommend(wardrobe, Request(occasion="wedding"))
    assert looks, "Expected at least one wedding look"
    kinds = {i.kind for i in looks[0].items}
    assert {"kurta", "churidar", "juttis"} <= kinds


def test_office_in_the_rain_avoids_suede(wardrobe):
    looks = recommend(wardrobe, Request(occasion="office", weather=Weather(raining=True)))
    assert looks, "Expected at least one office look"
    for look in looks:
        assert all(i.rain_ok for i in look.items if i.category != C.ACCESSORY)


def test_different_tops_come_first(wardrobe):
    looks = recommend(wardrobe, Request(occasion="casual"), n=3)
    tops = [look.items[0].id for look in looks]
    casual_tops = {1, 2}                       # the shirt and the tee; the silk kurta is too dressy
    assert set(tops[:2]) == casual_tops        # both tops are shown before any top repeats
    assert len(looks) == 3                     # and the third look is still filled in


def test_accessories_only_when_they_help(wardrobe):
    office = recommend(wardrobe, Request(occasion="office"))[0]
    kinds = {i.kind for i in office.items}
    assert "watch" in kinds          # a watch suits the office
    assert "ring" not in kinds       # a ring adds nothing there


def test_no_heavy_layers_in_the_heat(wardrobe):
    for look in recommend(wardrobe, Request(occasion="festive", weather=Weather(temp_c=34))):
        assert all(i.warmth < 3 for i in look.items)


def test_says_what_is_missing_when_nothing_fits():
    only_casual = [
        item(1, "Olive tee", C.TOP, "tee", "#6B7A3A", 1),
        item(2, "Blue jeans", C.BOTTOM, "jeans", "#3B5A8C", 2),
        item(3, "White sneakers", C.SHOES, "sneakers", "#F2F2F2", 2),
    ]
    assert recommend(only_casual, Request(occasion="wedding")) == []
    assert missing_for(only_casual, Request(occasion="wedding"))


def test_accessories_keep_one_metal_tone(wardrobe):
    look = recommend(wardrobe, Request(occasion="wedding"))[0]
    names = [i.name for i in look.items]
    assert "Gold watch" in names and "Gold ring" in names
    assert "Silver ring" not in names


def test_no_shoes_says_so_and_still_shows_top_and_bottom():
    no_shoes = [
        item(1, "Black tee", C.TOP, "tee", "#1A1A1A", 1),
        item(2, "Black jeans", C.BOTTOM, "jeans", "#1A1A1A", 2),
    ]
    req = Request(occasion="casual")
    assert recommend(no_shoes, req) == []
    assert "You haven't added any shoes yet" in missing_for(no_shoes, req)
    assert partial_look(no_shoes, req).names() == ["Black tee", "Black jeans"]


@pytest.fixture
def mikeys():
    """A real wardrobe from testing: one casual top, so only one look before the fix."""
    return [
        item(17, "black tee", C.TOP, "tee", "#1A1A1A", 2, color_name="black"),
        item(18, "black kurta", C.TOP, "kurta", "#1A1A1A", 5, style=Style.ETHNIC, color_name="black"),
        item(19, "black jeans", C.BOTTOM, "jeans", "#1A1A1A", 2, color_name="black"),
        item(20, "white sneaker", C.SHOES, "sneakers", "#F7F7F2", 3, color_name="white"),
        item(21, "black boots", C.SHOES, "boots", "#1A1A1A", 3, color_name="black"),
    ]


def test_more_looks_when_there_is_only_one_top(mikeys):
    looks = recommend(mikeys, Request(occasion="casual"))
    assert len(looks) == 2   # tee + jeans with sneakers, and with boots


def test_named_pieces_are_found(mikeys):
    assert mentioned_items(mikeys, "a casual look with my black boots") == [21]
    assert mentioned_items(mikeys, "something with the white sneakers") == [20]
    assert mentioned_items(mikeys, "dinner tonight") == []


def test_named_pieces_come_first_but_other_looks_stay(mikeys):
    looks = recommend(mikeys, Request(occasion="casual"), include=[21])
    assert "black boots" in looks[0].names()
    assert len(looks) == 2 and "white sneaker" in looks[1].names()
