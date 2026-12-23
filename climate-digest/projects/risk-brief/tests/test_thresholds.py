import os

import pytest

import thresholds as T


@pytest.mark.parametrize("d10,d100,d500,want", [
    (0, 0, 0, "low"), (0, 0, 0.09, "low"), (0, 0, 0.1, "moderate"), (0, 0.49, 0.9, "moderate"),
    (0, 0.5, 0.9, "high"), (0.1, 0.3, 0.4, "high"), (0.49, 2, 3, "high"), (0.5, 2, 3, "very high"), (None, 1, 1, T.NO_DATA),
])
def test_flood_model(d10, d100, d500, want):
    assert T.class_flood_model(d10, d100, d500) == want


def test_flood_year_rule():
    assert T.is_flood_year(0.0, 0.02) and T.is_flood_year(0.05, 0.0)
    assert not T.is_flood_year(0.049, 0.019) and not T.is_flood_year(None, None)


@pytest.mark.parametrize("n,pixel,wide,want", [
    (0, False, 0, "low"), (1, False, 0.1, "moderate"), (1, False, 0.25, "high"), (2, False, 0.05, "high"),
    (3, False, 0.02, "very high"), (1, True, 0.02, "very high"), (None, False, 0, T.NO_DATA),
])
def test_flood_seen(n, pixel, wide, want):
    assert T.class_flood_seen(n, pixel, wide) == want


@pytest.mark.parametrize("d35,d40,want", [
    (0, 0, "low"), (29.9, 0, "low"), (30, 0, "moderate"), (89.9, 19.9, "moderate"), (90, 0, "high"), (50, 20, "high"),
    (200, 59.9, "high"), (200, 60, "very high"), (None, 5, T.NO_DATA),
])
def test_heat(d35, d40, want):
    assert T.class_heat(d35, d40) == want


def test_second_source_rule():
    assert T.second_source_disagrees(46, 122)          # Karachi-like: more than double and 30 days more
    assert not T.second_source_disagrees(179, 214)     # Jacobabad-like: higher, but not double
    assert not T.second_source_disagrees(0, 13)        # double, but fewer than 30 days apart
    assert not T.second_source_disagrees(None, 50)


@pytest.mark.parametrize("mm,want", [(39.9, "low"), (40, "moderate"), (69.9, "moderate"), (70, "high"), (99.9, "high"), (100, "very high"), (None, T.NO_DATA)])
def test_rain(mm, want):
    assert T.class_rain(mm) == want


@pytest.mark.parametrize("n,want", [(0, "low"), (1, "low"), (2, "moderate"), (3, "high"), (4, "very high"), (10, "very high")])
def test_drought(n, want):
    assert T.class_drought(n) == want


@pytest.mark.parametrize("label,want", [
    ("Low (<10%)", "low"), ("Low - Medium (10-20%)", "low"), ("Medium - High (20-40%)", "moderate"), ("High (40-80%)", "high"),
    ("Extremely High (>80%)", "very high"), ("Arid and Low Water Use", "very high"), ("No Data", T.NO_DATA), (None, T.NO_DATA),
])
def test_water_stress(label, want):
    assert T.class_water_stress(label) == want


def test_future():
    assert [T.class_future_heat(v) for v in (-1, 4.9, 5, 14.9, 15, 29.9, 30)] == ["low", "low", "moderate", "moderate", "high", "high", "very high"]
    assert [T.class_future_rain(v) for v in (-12, 4.9, 5, 10, 19.9, 20)] == ["low", "low", "moderate", "high", "high", "very high"]


@pytest.mark.parametrize("sea,elev,want", [
    (None, 3, "low"), (25, 3, "low"), (0.4, 3.8, "very high"), (5, 5, "high"), (19.9, 9.9, "high"), (2, 10, "moderate"),
    (2, 20, "low"), (2, None, T.NO_DATA),
])
def test_coast(sea, elev, want):
    assert T.class_coast(sea, elev) == want


def test_statistics():
    assert T.one_in_ten(list(range(1, 46))) == pytest.approx(41.4)
    assert T.one_in_ten([1, 2, 3]) is None
    up = T.trend(list(range(1991, 2026)), [10 + 2 * i for i in range(35)])
    assert up["word"] == "rising" and up["per_decade"] == pytest.approx(20)
    flat = T.trend(list(range(1991, 2026)), [0] * 35)
    assert flat["per_decade"] == 0 and flat["word"].startswith("no trend")
    noisy = T.trend(list(range(1991, 2026)), [5, 9] * 17 + [5])
    assert noisy["word"] == "no clear trend"


def test_every_indicator_has_all_fields():
    for t in T.TABLE:
        for k in ("key", "name", "measure", "low", "moderate", "high", "very_high", "source", "years", "grid", "limit"):
            assert t[k], (t.get("key"), k)


def test_thresholds_md_is_in_step():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "thresholds.md")
    with open(path, encoding="utf-8") as fh:
        assert fh.read() == T.to_markdown(), "run python3 thresholds.py"
