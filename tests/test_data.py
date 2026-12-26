"""Tests for wardrobe storage. Each test uses its own throwaway database."""
from datetime import date, timedelta

import pytest

from trixie.brain.engine import recommend
from trixie.brain.models import Request
from trixie.data.db import add_item, check_login, create_user, delete_item, init_db, list_items, mark_worn
from trixie.data.seed import SAMPLE_WARDROBE, ensure_demo_user


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "test.db"
    init_db(path)
    return path


def test_sign_up_and_log_in(db):
    create_user("Arjun@Example.com", "Arjun", "goodpassword", db)
    assert check_login("arjun@example.com", "goodpassword", db)["name"] == "Arjun"
    assert check_login("arjun@example.com", "wrongpassword", db) is None


def test_password_is_not_stored_as_plain_text(db):
    from trixie.data.db import connect
    create_user("a@b.com", "A", "goodpassword", db)
    with connect(db) as c:
        stored = c.execute("SELECT password_hash FROM users").fetchone()[0]
    assert "goodpassword" not in stored


def test_short_password_and_duplicate_email_are_refused(db):
    with pytest.raises(ValueError):
        create_user("a@b.com", "A", "short", db)
    create_user("a@b.com", "A", "goodpassword", db)
    with pytest.raises(ValueError):
        create_user("A@B.com", "A", "goodpassword", db)


def test_add_list_and_delete(db):
    uid = create_user("a@b.com", "A", "goodpassword", db)
    item_id = add_item(uid, dict(name="Navy chinos", category="bottom", kind="chinos", color="#1F2A44", formality=3), db)
    assert [i.name for i in list_items(uid, db)] == ["Navy chinos"]
    assert delete_item(uid, item_id, db)
    assert list_items(uid, db) == []


def test_users_only_see_their_own_clothes(db):
    a = create_user("a@b.com", "A", "goodpassword", db)
    b = create_user("b@b.com", "B", "goodpassword", db)
    item_id = add_item(a, dict(name="Olive tee", category="top", kind="tee", color="#6B7A3A", formality=1), db)
    assert list_items(b, db) == []
    assert not delete_item(b, item_id, db)   # B can't delete A's tee


def test_bad_item_is_rejected(db):
    uid = create_user("a@b.com", "A", "goodpassword", db)
    with pytest.raises(ValueError):
        add_item(uid, dict(name="Odd", category="hat", kind="cap", color="#000000", formality=9), db)


def test_wearing_updates_counts_and_days(db):
    uid = create_user("a@b.com", "A", "goodpassword", db)
    item_id = add_item(uid, dict(name="Olive tee", category="top", kind="tee", color="#6B7A3A", formality=1), db)
    today = date(2026, 12, 26)
    mark_worn(uid, [item_id], on=today - timedelta(days=3), path=db)
    tee = list_items(uid, db, today=today)[0]
    assert tee.times_worn == 1 and tee.days_since_worn == 3


def test_demo_wardrobe_is_created_once_and_works_with_the_brain(db):
    uid = ensure_demo_user(db)
    assert ensure_demo_user(db) == uid
    wardrobe = list_items(uid, db)
    assert len(wardrobe) == len(SAMPLE_WARDROBE)
    for occasion in ["casual", "office", "wedding"]:
        assert recommend(wardrobe, Request(occasion=occasion)), f"No {occasion} look from the demo wardrobe"


def test_demo_wedding_look_uses_juttis_not_office_shoes(db):
    from trixie.brain.models import Weather
    uid = ensure_demo_user(db)
    look = recommend(list_items(uid, db), Request(occasion="wedding", weather=Weather(temp_c=26)))[0]
    kinds = {i.kind for i in look.items}
    assert "juttis" in kinds and "derbies" not in kinds


def test_saving_a_city(db):
    from trixie.data.db import get_user, set_city
    uid = create_user("a@b.com", "A", "goodpassword", db)
    set_city(uid, "Bengaluru, Karnataka, India", 12.97, 77.59, db)
    user = get_user(uid, db)
    assert user["city"].startswith("Bengaluru") and user["lat"] == 12.97


def test_wrong_default_colours_are_repaired(db):
    from trixie.data.db import connect
    uid = create_user("a@b.com", "A", "goodpassword", db)
    add_item(uid, dict(name="white sneaker", category="shoes", kind="sneakers", color="#1F2A44",
                       color_name="white", formality=3), db)
    add_item(uid, dict(name="navy chinos", category="bottom", kind="chinos", color="#1F2A44",
                       color_name="navy", formality=3), db)
    init_db(db)
    colors = {i.name: i.color for i in list_items(uid, db)}
    assert colors == {"white sneaker": "#F7F7F2", "navy chinos": "#1F2A44"}
