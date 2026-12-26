"""Tests for the AI and weather helpers. No network or API key needed."""
import io

from trixie.services import ai, weather


def test_guess_occasion_without_ai():
    assert ai.guess_occasion("Dress me for Rahul's sangeet") == "wedding"
    assert ai.guess_occasion("job interview tomorrow") == "office"
    assert ai.guess_occasion("Diwali puja at home") == "festive"
    assert ai.guess_occasion("something nice") == "casual"


def test_parse_request_falls_back_when_no_key(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    result = ai.parse_request("birthday party tonight")
    assert result == {"occasion": "party", "reply": "", "used_ai": False}


def test_parse_request_ignores_made_up_occasions(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test")
    monkeypatch.setattr(ai, "_ask", lambda *a, **k: '{"occasion": "space-gala", "reply": "Hi"}')
    assert ai.parse_request("wedding reception")["occasion"] == "wedding"  # falls back to keywords


def test_parse_request_survives_a_network_error(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test")

    def boom(*a, **k):
        raise ConnectionError("offline")
    monkeypatch.setattr(ai, "_ask", boom)
    assert ai.parse_request("office meeting")["occasion"] == "office"


def test_extract_json_handles_fences_and_chatter():
    assert ai.extract_json('Sure!\n```json\n{"occasion": "date"}\n```') == {"occasion": "date"}
    assert ai.extract_json("no json here") is None


def test_clean_tags_fixes_bad_values():
    tags = ai.clean_tags({"category": "bottom", "kind": "skirt", "color": "navy", "formality": 9, "warmth": "x",
                          "name": "Navy chinos", "unsure": ["color", 5]})
    assert tags["kind"] == "chinos"        # unknown kind -> first valid kind
    assert tags["color"] == "#808080"      # not a hex code -> grey
    assert tags["formality"] == 5 and tags["warmth"] == 1
    assert tags["unsure"] == ["color"]
    assert ai.clean_tags({"category": "none"}) is None


def test_shrink_photo_is_small_enough():
    from PIL import Image
    big = Image.new("RGB", (4000, 3000), (31, 42, 68))
    buf = io.BytesIO()
    big.save(buf, format="PNG")
    small = ai.shrink_photo(buf.getvalue())
    assert len(small) <= 150_000
    assert max(Image.open(io.BytesIO(small)).size) <= 640


def test_weather_parsing():
    rainy = weather.parse_current({"current": {"temperature_2m": 24.36, "precipitation": 1.2, "weather_code": 61}})
    assert rainy.raining and rainy.temp_c == 24.4
    clear = weather.parse_current({"current": {"temperature_2m": 31, "precipitation": 0, "weather_code": 1},
                                   "daily": {"precipitation_probability_max": [10]}})
    assert not clear.raining


def test_city_labels_drop_repeats():
    cities = weather.parse_cities({"results": [{"name": "Delhi", "admin1": "Delhi", "country": "India",
                                                "latitude": 28.65, "longitude": 77.23}]})
    assert cities[0]["label"] == "Delhi, India"


def test_photo_reading_is_off_without_a_vision_model(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test")
    monkeypatch.setattr(ai, "VISION_MODEL", "")
    called = []
    monkeypatch.setattr(ai, "_ask", lambda *a, **k: called.append(1) or "{}")
    assert ai.tag_photo(b"not used") is None
    assert called == []          # no request is sent at all
