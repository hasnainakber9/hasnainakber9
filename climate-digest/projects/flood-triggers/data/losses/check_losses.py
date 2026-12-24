"""Sanity checks for losses.csv / losses_raw.csv. Run: python3 check_losses.py"""
import collections, csv, pathlib

HERE = pathlib.Path(__file__).parent
load = lambda n: list(csv.DictReader(open(HERE / n, newline="")))
best, raw = load("losses.csv"), load("losses_raw.csv")

dups = [k for k, n in collections.Counter((r["year"], r["province"], r["field"]) for r in best).items() if n > 1]
print("Duplicate rows in losses.csv:", dups or "none")

print("\nProvinces vs printed national total (tolerance 2%)")
g = collections.defaultdict(dict)
for r in best:
    g[(r["year"], r["field"])][r["province"]] = r["value"]
core = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Gilgit-Baltistan", "Azad Jammu and Kashmir"]
ok = 0
for (y, f), d in sorted(g.items()):
    if not d.get("Pakistan"):
        continue
    total = float(d["Pakistan"])
    parts = {p: float(v) for p, v in d.items() if p != "Pakistan" and v != ""}
    if not parts:
        continue
    s = sum(parts.values())
    missing = [p for p in core if p not in parts]
    if abs(s - total) <= 0.02 * total:
        ok += 1
    else:
        why = f"not all reported: {', '.join(missing)}" if missing else "ALL REPORTED - MISMATCH"
        print(f"  {y} {f}: provinces {s:,.0f} vs national {total:,.0f} ({why})")
print(f"  {ok} year-fields add up within 2%")

print("\nNational totals: chosen value vs other sources (same unit)")
for y in ["2010", "2011", "2012", "2014", "2015", "2022"]:
    for r in best:
        if r["year"] != y or r["province"] != "Pakistan" or r["value"] == "":
            continue
        others = [x for x in raw if (x["year"], x["province"], x["field"], x["unit"]) == (y, "Pakistan", r["field"], r["unit"])
                  and x["source_url"] != r["source_url"] and x["value"] != ""]
        txt = "; ".join(f"{float(x['value']):,.0f} [{x['source_title'][:28]}]" for x in others) or "no second source"
        flag = "  <-- differs" if any(float(x["value"]) != float(r["value"]) for x in others) else ""
        print(f"  {y} {r['field']}: {float(r['value']):,.0f} [{r['chosen_from'][:28]}] | {txt}{flag}")
