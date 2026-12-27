import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import switch as s

def months(y0, y1, last=12):
    return [(y, m) for y in range(y0, y1 + 1) for m in range(1, 13) if (y, m) <= (y1, last)]

def test_parse_season():
    assert s.parse_season("6-9") == (6, 4) and s.parse_season("11-3") == (11, 5) and s.parse_season("12-3") == (12, 4) and s.parse_season("4-4") == (4, 1)

def test_season_totals_inside_one_year():
    ms = months(2000, 2001); x = np.array([[m for _, m in ms]], float)
    y, t = s.season_totals(x, ms, 6, 4)
    assert list(y) == [2000, 2001] and list(t[0]) == [30, 30]

def test_season_over_new_year_drops_the_unfinished_one():
    ms = months(2000, 2002, 11); x = np.array([[100 * (y - 2000) + m for y, m in ms]], float)
    y, t = s.season_totals(x, ms, 11, 5)            # Nov 2000 to Mar 2001, Nov 2001 to Mar 2002; Nov 2002 is not finished
    assert list(y) == [2000, 2001] and t[0, 0] == 11 + 12 + 101 + 102 + 103

def test_identical_records_change_nothing():
    x = np.random.default_rng(0).gamma(4, 50, (6, 45)); r = s.compare(x, x.copy(), 5)
    assert r["k"] == 9 and (r["planned"] == 9).all() and (r["fires"] == 9).all() and (r["same"] == 1).all() and np.allclose(r["wetter"], 0) and np.allclose(r["old_threshold"], r["new_threshold"])

def test_wetter_record_fires_less_and_drier_record_fires_more():
    x = np.random.default_rng(1).gamma(4, 50, (20, 45))
    assert (s.compare(x, x * 1.3, 5)["fires"] < 9).all() and (s.compare(x, x * .7, 5)["fires"] > 9).all()
    r = s.compare(x, x * 1.3, 5); assert np.allclose(r["new_threshold"], 1.3 * r["old_threshold"]) and (r["same"] == 1).all()

def test_new_threshold_fires_as_planned():
    g = np.random.default_rng(2); a, b = g.gamma(4, 50, (30, 27)), g.gamma(4, 60, (30, 27)); r = s.compare(a, b, 5)
    assert r["k"] == 5 and ((b <= r["new_threshold"][:, None]).sum(1) == 5).all()

def test_rounding_of_k_matches_javascript():
    x = np.ones((1, 45)) * 100 + np.arange(45); assert [s.compare(x, x, n)["k"] for n in (3, 4, 5, 6, 10)] == [15, 11, 9, 8, 5]     # 4.5 rounds up

def test_a_tie_at_the_level_counts_once_more():
    x = np.array([[100., 90, 90, 80, 200, 210, 220, 230, 240, 250]]); y = np.array([[150., 60, 70, 65, 200, 210, 220, 230, 240, 250]])
    r = s.compare(x, y, 5)                            # 2nd driest of ten = 90, but three seasons are at or below 90
    assert r["k"] == 2 and r["planned"][0] == 3 and r["new_threshold"][0] == 70 and r["fires"][0] == 3 and r["ratio"][0] == 1

def test_deserts_and_gaps_are_not_used():
    x = np.full((3, 30), 200.) + np.arange(30); x[0] = 5; x[1, 3] = np.nan
    assert list(s.compare(x, x, 5)["usable"]) == [False, False, True]

def test_threshold_range_holds_the_threshold():
    x = np.random.default_rng(3).gamma(4, 50, (10, 45)); k = 9; lo, hi = s.threshold_range(x, k); t = s.kth_driest(x, k)
    assert (lo <= t).all() and (hi >= t).all() and (hi > lo).all()

def test_rank_corr():
    a = np.array([[1., 2, 3, 4], [1, 2, 3, 4]]); b = np.array([[10., 20, 30, 40], [4, 3, 2, 1]]); assert np.allclose(s.rank_corr(a, b), [1, -1])
