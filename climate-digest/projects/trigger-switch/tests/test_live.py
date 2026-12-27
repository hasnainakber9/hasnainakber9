"""The rules of the two live programmes, checked on made-up rain and on the saved results. No network."""
import csv, json, os, sys
import numpy as np
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, HERE)
import live as l

def test_mauritania_adds_up_to_the_five_dates():
    assert list(l.cumulative([1] * 12)) == [4, 6, 8, 10, 12]           # 20 and 31 July, 10, 20 and 31 August
    p = [2] * 12; assert not l.mauritania_fires([4] * 12).any()        # 16, 24, 32, 40, 48 mm: never below a limit
    assert list(l.mauritania_fires(p)) == [False, True, True, True, True]   # 8, 12, 16, 20, 24 mm
    assert not l.mauritania_fires([6.6 / 4] * 12, [6.6] + [0] * 4)[0]      # exactly at the limit is not below it

def test_malawi_thirty_day_windows():
    p = np.zeros(32); p[0] = 60; w = l.thirty_days(p)
    assert w.shape == (14,) and w[0] == 60 and (w[1:] == 0).all()      # rain of 1 to 5 November is only in the window that ends on 30 November
    assert np.allclose(l.thirty_days(np.ones((3, 32))), 6) and len(l.MWI_ENDS) == 14 and all(len(v) == 14 for v in l.MWI_AVERAGES.values())
    assert l.driest_share(np.array([50., 20, 90]), [100, 100, 100]) == 20

def test_saved_replay():
    L = json.load(open(os.path.join(HERE, "data", "live.json"))); m, w = L["mauritania"], L["malawi"]
    assert [y for y in m["years_v2"] if y <= 2025] == list(l.MRT_UN_YEARS)                  # same years as the UN's own table
    assert w["averages_match"]["v2"]["gap_pct"] < 3 < w["averages_match"]["v3"]["gap_pct"]    # the printed averages are version 2
    assert (w["averages_match"]["v2"]["from_year"], w["averages_match"]["v2"]["to_year"]) == (1992, 2021)
    rows = list(csv.DictReader(open(os.path.join(HERE, "data", "live_malawi.csv"))))
    assert len(rows) == 8 * 45 and sum(r["pays_v2"] == "True" for r in rows) == w["pays_v2"] and sum(r["pays_v3"] == "True" for r in rows) == w["pays_v3"]
    for r in rows:
        assert (float(r["driest_30_days_pct_v2"]) < float(r["limit_pct"])) == (r["pays_v2"] == "True")
