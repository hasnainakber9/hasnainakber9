"""Every number in README.md against the result files."""
import csv, json, os
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); J = lambda f: json.load(open(f"{H}/out/{f}.json")); R = open(H + "/README.md").read(); C = lambda f: list(csv.DictReader(open(f"{H}/{f}.csv")))
JULY = C("out/punjab_rice_july")
def test_largest_day_of_each_july():
    for y in range(2021, 2027): assert f"| {'**' if y == 2026 else ''}{max(float(x['marked_km2']) for x in JULY if x['day'].startswith(str(y))):.0f}{'**' if y == 2026 else ''} |" in R
    assert max(JULY, key=lambda x: float(x["marked_km2"]))["day"] == "2026-07-27"
def test_more_than_twice(): v = {y: max(float(x["marked_km2"]) for x in JULY if x["day"].startswith(str(y))) for y in range(2021, 2027)}; assert v.pop(2026) > 2 * max(v.values())
def test_mask_deletes_the_flood(): r = J("punjab_rice"); assert round(100 * r["of_it_on_fields_wet_in_july_in_more_than_a_fifth_of_years"]) == 94 and round(100 * r["cropland_wet_in_july_in_more_than_a_fifth_of_years"]) == 69
def test_planned_result(): assert round(100 * J("results")["modis July"]["usual"]["recurring share of marked"]) == 16 == round(100 * J("results")["viirs July"]["usual"]["recurring share of marked"])
def test_quiet_at_planting(): q = [x for x in JULY if "2026-07-01" <= x["day"] <= "2026-07-19"]; assert round(max(float(x["marked_km2"]) for x in q)) == 23 and sum(float(x["clear_share"]) > .5 for x in q) >= 12
def test_clouds_hid_the_start(): assert all(float(x["clear_share"]) < .02 for x in JULY if "2026-07-20" <= x["day"] <= "2026-07-25")
def test_loose_index():
    s = J("size_test"); g, h = s["Gujranwala: flood, 20-27 July"], s["Sheikhpura: flood, 20-27 July"]; assert (g["years at or above 2026"], g["earlier years with a view"]) == (10, 13) and (h["years at or above 2026"], h["earlier years with a view"]) == (1, 14) and round(100 * s["Gujranwala: planting, 12-19 July"]["2026"]) == 29
    x = next(x for x in C("data/index_by_step_2026") if x["district"] == "Sheikhpura" and x["from"] == "2026-07-20"); assert round(100 * float(x["wet_share_of_clear"])) == 58 and float(x["wet_share_after_removing_usual_water"]) < .01
def test_cloudy_peaks():
    best = {y: max((x for x in JULY if x["day"].startswith(str(y))), key=lambda x: float(x["marked_km2"])) for y in (2021, 2022)}; assert [round(100 * float(best[y]["clear_share"])) for y in best] == [36, 18]
def test_acres(): assert round(43188 * 0.00404686) == 175
def test_second_test():
    s = J("size_rule"); assert s["rank_agreement"] == {"A": .43, "B": .54, "C": .21} and s["needless_alarms_in_ten_calm_province_years"] == {"A": 4, "B": 3, "C": 5}
    for x in ("| A. Plain size of the wet area | 0.43 | 4 |", "| B. The usual mask | **0.54** | **3** |", "| C. At least twice the largest other year | 0.21 | 5 |"): assert x in R
def test_exploration(): e = J("explore_size"); assert e["area above the median of the other years"] == .56 and e["four rice districts, largest July day, km2"]["2026"] == [911, 60] and e["95% range"]["B"] == [-.01, .86]
