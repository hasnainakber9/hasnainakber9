import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SETTINGS = {"buffer_m": 500, "wide_m": 2000, "return_periods": [10, 100, 500], "heat_c": [35, 40, 45],
            "heat_years": [1991, 2025], "base_years": [1991, 2020], "last10": [2016, 2025], "heat_check_years": [2007, 2016],
            "rain_years": [1999, 2025], "rain_base": [1999, 2025], "rain_last10": [2016, 2025], "dry_share": 0.75,
            "water_years": [2000, 2021], "future_base": [1995, 2014], "future_2040s": [2036, 2055],
            "scenarios": ["ssp245", "ssp585"], "models": ["A", "B", "C", "D", "E"], "datasets": {}}


def fake_raw(hot=90, flood22=0.3, rain=60.0):
    """Raw readings for one made-up site, shaped like the answers of hazards.py. No network."""
    heat = {"heat_filled": 0, "cell_elev_m": 60, "site_elev_m": 58}
    for y in range(1991, 2026):
        heat.update({f"h35_{y}": 180, f"h40_{y}": hot, f"h45_{y}": 10})
    rainrow = {}
    for i, y in enumerate(range(1999, 2026)):
        rainrow.update({f"rx_{y}": rain + (i % 5), f"r5_{y}": 2 * rain, f"ry_{y}": 100.0 if y < 2022 else 50.0})
    water = {"occ_site": 0, "occ_max500": 3, "perm_share500": 0.0, "s1_site": 0, "s1_share500": 0.0, "s1_share2km": flood22}
    for y in range(2000, 2022):
        water.update({f"wy_{y}": 0.0, f"wk_{y}": 0.03 if y == 2010 else 0.0, f"ws_{y}": 0})
    models = {m: {"hist": {"d40": 80.0, "rx": 40.0}, "ssp245": {"d40": 90.0 + i, "rx": 44.0}, "ssp585": {"d40": 115.0 + i, "rx": 50.0}}
              for i, m in enumerate("ABCDE")}
    return {
        "flood_model": {"fl_site_rp10": 0, "fl_site_rp100": 0.2, "fl_site_rp500": 0.6, "fl_max_rp10": 0.0, "fl_max_rp100": 0.7,
                        "fl_max_rp500": 1.2, "fl_perm500": 0.0, "fl_spurious": 0},
        "small_rivers": {"up_km2": 0.8, "relief_5km": 13.0},
        "water_observed": water, "heat": heat, "heat_check": {"ch35": 200.0, "ch40": 100.0, "ch45": 20.0}, "rain": rainrow,
        "water_stress": {"aq_bws_label": "Extremely High (>80%)", "aq_bws_raw": 2.5, "aq_bws_cat": 4, "aq_pfaf_id": 1, "aq_dist_m": 0},
        "future": {"models": models}, "coast": {"sea_km": None, "elev_m": 60.0},
    }
