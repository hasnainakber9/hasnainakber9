import json
import re

import report
import screen
from conftest import SETTINGS, fake_raw


def make_results(tmp_path):
    sites = [{"id": "s01", "name": "Test <Plant> & Co", "lat": 28.28, "lon": 68.44, "note": ""},
             {"id": "s02", "name": "Second site", "lat": 31.5, "lon": 74.3, "note": ""}]
    results = {"meta": {"tool": "t", "version": "0.1", "client": "", "created": "2026-12-23", "settings": SETTINGS,
                        "seconds_per_part": {}, "rejected": [{"row": 4, "name": "Delhi", "reason": "The point is outside Pakistan."}]},
               "sites": [screen.derive(sites[0], fake_raw(), SETTINGS), screen.derive(sites[1], fake_raw(hot=5, flood22=0.0, rain=20.0), SETTINGS)]}
    (tmp_path / "results.json").write_text(json.dumps(results), encoding="utf-8")
    return results


def test_derive_classes():
    s = screen.derive({"id": "s01", "name": "x", "lat": 28.28, "lon": 68.44, "note": ""}, fake_raw(), SETTINGS)["indicators"]
    assert s["flood_model"]["class"] == "high"                      # 0.7 m within 500 m in the 1-in-100 year flood
    assert s["flood_seen"]["class"] == "high" and s["flood_seen"]["n_years"] == 2
    assert [y["year"] for y in s["flood_seen"]["years"]] == [2010, 2022]
    assert s["heat"]["class"] == "very high" and s["heat"]["last10"]["40"] == 90
    assert s["rain"]["class"] == "moderate"
    assert s["drought"]["n_dry_last10"] == 4 and s["drought"]["class"] == "very high"   # rain years 2022-2025 at 50%
    assert s["water_stress"]["class"] == "very high"
    assert s["future"]["ssp245"]["heat"]["median"] == 12 and s["future"]["ssp245"]["heat"]["class"] == "moderate"
    assert s["future"]["ssp585"]["heat"]["class"] == "very high" and s["future"]["ssp585"]["rain"]["median"] == 25
    assert s["coast"]["class"] == "low" and not s["coast"]["coastal"]


def test_missing_parts_do_not_break_derive():
    s = screen.derive({"id": "s01", "name": "x", "lat": 28.28, "lon": 68.44, "note": ""}, {"flood_model": None, "heat": {}}, SETTINGS)
    assert s["indicators"] == {}


def test_build_writes_self_contained_pages(tmp_path):
    results = make_results(tmp_path)
    assert report.build(str(tmp_path)) == 3
    files = sorted(p.name for p in tmp_path.glob("*.html"))
    assert files[0] == "index.html" and len(files) == 3
    for name in files:
        text = (tmp_path / name).read_text(encoding="utf-8")
        assert text.startswith("<!DOCTYPE html>")
        assert not re.search(r"<script|<link|<img|@import|url\(|src=|https?://", text), name   # nothing loaded from anywhere
        assert "[[TODO: contact]]" in text and "not an engineering flood study" in text
        assert "—" not in text                                                                  # no em dashes
    site = (tmp_path / report.site_file(results["sites"][0])).read_text(encoding="utf-8")
    assert "Test &lt;Plant&gt; &amp; Co" in site and "<Plant>" not in site                     # names are escaped
    assert site.count("<svg class=\"chart\"") >= 6
    for word in ("River flood (modelled)", "Extreme heat", "Heavy rain", "Failed rains", "Water stress", "Hotter days by the 2040s", "What this cannot tell you"):
        assert word in site
    index = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "2 sites screened" in index and "Rows left out" in index and "Delhi" in index
    assert "combined score" in index


def test_summary_csv(tmp_path):
    results = make_results(tmp_path)
    rows = screen.write_summary(results, str(tmp_path / "summary.csv"))
    assert len(rows) == 2 and rows[0]["heat_class"] == "very high" and rows[1]["heat_class"] == "high"
    assert rows[0]["flood_years_seen"] == "2010 2022"
    assert not any("score" in k for k in rows[0])                                               # no combined score column


def test_chart_helpers():
    assert report.ticks(0, 87)[-1] >= 87 and report.ticks(0, 0)[0] == 0
    svg = report.column_chart([2000, 2001], [1.0, None], "mm", "label", refs=[(0.5, "ref")])
    assert svg.startswith("<svg") and "ref" in svg
    assert "circle" in report.chip("low") and "no data" in report.chip("no data")


def test_failed_rains_near_the_line_are_marked_not_firm():
    """Four years at 72% of normal: 0 failed years with a 70% line, 4 with an 80% line. The report has to say so."""
    raw = fake_raw()
    for y in range(1999, 2026):
        raw["rain"][f"ry_{y}"] = 100.0 if y < 2022 else 70.0          # mean 95.6, so the last four years are at 73%
    s = screen.derive({"id": "s01", "name": "x", "lat": 28.28, "lon": 68.44, "note": ""}, raw, SETTINGS)
    assert s["indicators"]["drought"]["n_dry_last10"] == 4 and s["indicators"]["drought"]["firm"] is False
    assert any("not firm" in f and "with a 70% line the count would be 0" in f for f in s["flags"])


def test_failed_rains_far_from_the_line_carry_no_warning():
    s = screen.derive({"id": "s01", "name": "x", "lat": 28.28, "lon": 68.44, "note": ""}, fake_raw(), SETTINGS)
    assert "firm" not in s["indicators"]["drought"] and not any("not firm" in f for f in s["flags"])


def flood_case(relief, up, depth):
    raw = fake_raw()
    raw["flood_model"].update({"fl_site_rp100": 0, "fl_site_rp500": 0, "fl_max_rp100": depth, "fl_max_rp500": depth})
    raw["small_rivers"] = {"up_km2": up, "relief_5km": relief}
    return screen.derive({"id": "s01", "name": "Hill village", "lat": 34.6, "lon": 72.4, "note": ""}, raw, SETTINGS)


def test_hill_site_with_low_river_rating_gets_the_flash_flood_note(tmp_path):
    s = flood_case(1469, 59.4, 0)                                    # like Malik Pur in Buner, hit in August 2025
    assert s["indicators"]["flood_model"]["class"] == "low" and s["indicators"]["flood_model"]["flash_floods_covered"] is False
    note = [f for f in s["flags"] if f.startswith("Flash floods are not covered")]
    assert len(note) == 1 and "drains about 59 km²" in note[0] and "does not mean safe" in note[0]
    assert "not covered, see the notes" in report.glance_rows(s)[0][1]
    assert "say nothing about flash floods" in " ".join(report.flood_words(s["indicators"]["flood_model"], None))
    assert screen.summary_row(s)["flash_floods_covered"] == "no"
    assert "(it drains about 12,800 km²) is in the maps, but its side streams are not" in " ".join(flood_case(2395, 12819, 0)["flags"])   # Gilgit
    assert "smaller ones can flood too" in " ".join(flood_case(1580, 1.6, 0)["flags"])                    # Qadar Nagar: only a tiny stream on the map


def test_no_flash_flood_note_in_the_plains_or_where_the_river_is_rated():
    for s in (flood_case(13, 35.2, 0), flood_case(1929, 2939, 17.5)):                                      # flat land; a large mapped river
        assert "flash_floods_covered" not in s["indicators"]["flood_model"] and not any("Flash floods" in f for f in s["flags"])
        assert screen.summary_row(s)["flash_floods_covered"] is None
