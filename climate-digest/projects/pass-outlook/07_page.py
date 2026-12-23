"""Step 7. Build page/index.html: one self-contained file (inline data, inline SVG, no external scripts, fonts or network calls).

Reads out/outlook_2027.csv, out/snow_free_dates.csv, out/hindcast_skill.csv, out/ground_truth_comparison.csv,
out/ground_truth_summary.csv, out/definition_sensitivity.csv, out/extra_checks.csv and data/roads.csv.
Run: python3 07_page.py     (06_outlook.py runs it for you)
"""
import html, json, os
import numpy as np, pandas as pd
import lib
from lib import ROADS, FDATES, O, HERE

SEASON = 2027
out = pd.read_csv(os.path.join(O, f"outlook_{SEASON}.csv")).set_index("road")
dates = pd.read_csv(os.path.join(O, "snow_free_dates.csv"))
d1 = dates[(dates.source == "merged") & (dates.definition == "D1")].pivot(index="year", columns="road", values="doy")
skill = pd.read_csv(os.path.join(O, "hindcast_skill.csv"))
gt = pd.read_csv(os.path.join(O, "ground_truth_comparison.csv"))
gts = pd.read_csv(os.path.join(O, "ground_truth_summary.csv")).set_index("road")
sens = pd.read_csv(os.path.join(O, "definition_sensitivity.csv")).set_index("road")
roads = pd.read_csv(os.path.join(lib.D, "roads.csv")).set_index("road")
extra = pd.read_csv(os.path.join(O, "extra_checks.csv"))
run_date = pd.Timestamp(out.run_date.iloc[0]); fd = out.forecast_date.iloc[0]
esc = html.escape
day = lambda doy: lib.dm(doy, SEASON)
X0, X1, W, LEFT, RIGHT = 91, 227, 760, 150, 16          # 1 Apr to 15 Aug


def x(doy):
    return LEFT + (W - LEFT - RIGHT) * (float(doy) - X0) / (X1 - X0)


def strip_chart():
    row_h, top = 64, 34
    H = top + row_h * len(ROADS) + 30
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Snow-free date of each road in each year from 2001 to 2026, with the usual window and the {SEASON} estimate">']
    for lab, doy in (("1 Apr", 91), ("1 May", 121), ("1 Jun", 152), ("1 Jul", 182), ("1 Aug", 213)):
        s.append(f'<line class="grid" x1="{x(doy):.1f}" y1="{top - 8}" x2="{x(doy):.1f}" y2="{H - 26}"/>')
        s.append(f'<text class="axis" x="{x(doy):.1f}" y="{H - 10}" text-anchor="middle">{lab}</text>')
    for i, road in enumerate(ROADS):
        yc = top + row_h * i + row_h / 2
        o = out.loc[road]; name = roads.loc[road, "name"]
        s.append(f'<text class="rowlab" x="0" y="{yc - 2:.0f}">{esc(name)}</text>')
        s.append(f'<text class="rowsub" x="0" y="{yc + 13:.0f}">usual {o.usual_p10} to {o.usual_p90}</text>')
        s.append(f'<rect class="band" x="{x(o.usual_p10_doy):.1f}" y="{yc - 13}" width="{x(o.usual_p90_doy) - x(o.usual_p10_doy):.1f}" height="26" rx="4"'
                 f' data-tip="{esc(name)}: usual window {o.usual_p10} to {o.usual_p90} (middle 8 of 10 years)"/>')
        s.append(f'<line class="median" x1="{x(o.usual_median_doy):.1f}" y1="{yc - 16}" x2="{x(o.usual_median_doy):.1f}" y2="{yc + 16}"/>')
        # 2027 estimate: a bracket above the band
        ye = yc - 21
        s.append(f'<g class="est" data-tip="{esc(name)}, {SEASON} estimate: {o.window_from} to {o.window_to}, centre {o.estimate} ({esc(o.basis)})">'
                 f'<line x1="{x(o.window_from_doy):.1f}" y1="{ye}" x2="{x(o.window_to_doy):.1f}" y2="{ye}"/>'
                 f'<line x1="{x(o.window_from_doy):.1f}" y1="{ye - 4}" x2="{x(o.window_from_doy):.1f}" y2="{ye + 4}"/>'
                 f'<line x1="{x(o.window_to_doy):.1f}" y1="{ye - 4}" x2="{x(o.window_to_doy):.1f}" y2="{ye + 4}"/>'
                 f'<rect x="{x(o.estimate_doy) - 4:.1f}" y="{ye - 4}" width="8" height="8"/></g>')
        # past years: dots, nudged up or down when two fall within 2 days
        ys = d1[road].dropna().sort_values(); last, k = -99, 0
        for yr, doy in ys.items():
            k = k + 1 if doy - last < 2.5 else 0; last = doy
            off = [0, -7, 7, -3.5, 3.5][k % 5]
            s.append(f'<circle class="yr" cx="{x(doy):.1f}" cy="{yc + off:.1f}" r="4" tabindex="0" data-tip="{esc(name)} {yr}: snow cleared about {lib.dm(doy, yr)}"/>')
        for _, r in gt[gt.road == road].iterrows():
            rd = pd.Timestamp(r.opening_date).dayofyear; cx, cy = x(rd), yc + 22
            s.append(f'<path class="rep" d="M{cx:.1f} {cy - 5} L{cx + 5:.1f} {cy} L{cx:.1f} {cy + 5} L{cx - 5:.1f} {cy} Z" tabindex="0"'
                     f' data-tip="{esc(name)} {r.year}: reported open {pd.Timestamp(r.opening_date).strftime("%-d %b")} ({esc(str(r.opened_for))}; {esc(str(r.publisher))})"/>')
    s.append("</svg>")
    return "\n".join(s)


def skill_chart():
    Wc, Hc, l, r, t, b = 520, 230, 46, 150, 16, 34
    pm = skill[skill.road == "pooled (4 roads)"].set_index(["model", "fdate"])
    ser = [("M0 average date", "avg", "Usual date"), ("M1 snowfall so far", "mod", "Snowfall model")]
    vals = {m: [pm.loc[(m, f), "mae_model"] for f in FDATES] for m, _, _ in ser}
    ymax = 14
    xs = lambda i: l + (Wc - l - r) * i / 3; ysc = lambda v: t + (Hc - t - b) * (1 - v / ymax)
    s = [f'<svg class="chart small" viewBox="0 0 {Wc} {Hc}" role="img" aria-label="Average error in days of the usual date and of the snowfall model, by forecast date, four roads pooled">']
    for v in (0, 4, 8, 12):
        s.append(f'<line class="grid" x1="{l}" y1="{ysc(v):.1f}" x2="{Wc - r}" y2="{ysc(v):.1f}"/><text class="axis" x="{l - 6}" y="{ysc(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for i, f in enumerate(FDATES):
        s.append(f'<text class="axis" x="{xs(i):.1f}" y="{Hc - 12}" text-anchor="middle">{f}</text>')
    s.append(f'<text class="axis" x="{l - 34}" y="{t + 4}" text-anchor="start">days</text>')
    for m, cls, lab in ser:
        pts = " ".join(f"{xs(i):.1f},{ysc(v):.1f}" for i, v in enumerate(vals[m]))
        s.append(f'<polyline class="ln {cls}" points="{pts}"/>')
        for i, (f, v) in enumerate(zip(FDATES, vals[m])):
            s.append(f'<circle class="pt {cls}" cx="{xs(i):.1f}" cy="{ysc(v):.1f}" r="4.5" tabindex="0" data-tip="{lab}, forecast of {f}: average error {v:.1f} days"/>')
        dy = -8 if vals[m][-1] >= max(v[-1] for v in vals.values()) else 14
        s.append(f'<text class="endlab" x="{xs(3) + 10:.1f}" y="{ysc(vals[m][-1]) + dy / 2 + 2:.1f}">{lab} {vals[m][-1]:.1f}</text>')
    s.append("</svg>")
    return "\n".join(s)


def outlook_rows():
    rows = []
    for road in ROADS:
        o = out.loc[road]
        if o.basis == "usual window":
            lean = {"later": "leans later", "earlier": "leans earlier", "mixed": "no clear lean"}[o.lean]
            est = f"{o.window_from} to {o.window_to}<br><span class='sub'>same as usual<br>{lean} (untested)</span>"
            conf = f"Low. The test for {fd} found no proven skill."
        else:
            est = f"{o.window_from} to {o.window_to}<br><span class='sub'>centre {o.estimate}, {abs(o.days_vs_usual):.0f} days {'later' if o.days_vs_usual > 0 else 'earlier'} than usual</span>"
            conf = "Medium. The model beat the usual date in the test."
        if road == "khunjerab":
            conf += " The border opens by agreement, not by snow."
        if isinstance(o.get("opening_from"), str) and o.opening_from:
            est += (f"<br><span class='sub'>reported openings ran {abs(o.opening_shift_days):.0f} days {'earlier' if o.opening_shift_days < 0 else 'later'}:"
                    f"<br>opening {o.opening_from} to {o.opening_to}</span>")
        rows.append(f"<tr><th scope='row'>{esc(o['name'])}<br><span class='sub'>{esc(roads.loc[road, 'route'])}, top {roads.loc[road, 'top_elev_m']:,} m</span></th>"
                    f"<td class='nw'>{o.usual_p10} to {o.usual_p90}<br><span class='sub'>middle date {o.usual_median}</span></td><td class='nw'>{est}</td><td>{conf}</td><td class='nw'>{run_date.strftime('%-d %b %Y')}</td></tr>")
    return "\n".join(rows)


def odds_rows():
    marks = [("15 Apr", 105), ("1 May", 121), ("15 May", 135), ("1 Jun", 152), ("15 Jun", 166), ("1 Jul", 182), ("15 Jul", 196)]
    head = "".join(f"<th>{m}</th>" for m, _ in marks)
    body = []
    for road in ROADS:
        y = d1[road].dropna()
        body.append(f"<tr><th scope='row'>{esc(roads.loc[road, 'name'])}</th>" + "".join(f"<td>{int((y <= d).sum())}</td>" for _, d in marks) + "</tr>")
    return head, "\n".join(body), int(d1.notna().sum().min())


def skill_rows():
    m1 = skill[(skill.model == "M1 snowfall so far") & (skill.road == "pooled (4 roads)")].set_index("fdate")
    words = {"useful": "Useful", "not useful": "Not useful", "unclear": "Unclear"}
    return "\n".join(f"<tr><th scope='row'>{f}</th><td>{m1.loc[f, 'mae_average']:.1f}</td><td>{m1.loc[f, 'mae_model']:.1f}</td>"
                     f"<td>{100 * m1.loc[f, 'gain']:+.0f}% ({100 * m1.loc[f, 'gain_p5']:+.0f} to {100 * m1.loc[f, 'gain_p95']:+.0f})</td><td>{words[m1.loc[f, 'verdict']]}</td></tr>" for f in FDATES)


def reported_rows():
    rows = []
    for _, r in gt.sort_values(["road", "year"], ascending=[True, False]).iterrows():
        diff = r.report_minus_D1_days
        rel = f"{abs(diff):.0f} days {'before' if diff < 0 else 'after'}" if diff != 0 else "same day"
        rows.append(f"<tr><th scope='row'>{esc(roads.loc[r.road, 'name'])} {r.year}</th><td>{pd.Timestamp(r.opening_date).strftime('%-d %b')}"
                    f"{' (date of report)' if r.date_basis == 'report date' else ''}</td><td>{esc(str(r.opened_for))}</td><td>{r.D1_date}</td><td>{rel}</td>"
                    f"<td><a href='{esc(r.url)}' rel='noopener'>{esc(str(r.publisher))}</a></td></tr>")
    return "\n".join(rows)


def build():
    b = gts.loc["babusar"] if "babusar" in gts.index else None
    oh, ob, nyears = odds_rows()
    m1p = skill[(skill.model == "M1 snowfall so far") & (skill.road == "pooled (4 roads)")].set_index("fdate")
    leans = [out.loc[r, "lean"] for r in lib.POOLED]
    lean_txt = ("The three models all lean later than usual for Babusar Top, Deosai, Shandur and Burzil." if all(v == "later" for v in leans) else
                "The three models all lean earlier than usual." if all(v == "earlier" for v in leans) else "The models do not agree on a direction.")
    n_model = int((out.basis != "usual window").sum())
    short1 = (f"It is too early to say more than the usual dates. In a test on 26 past years, what is known by {fd} did not predict the date clearly better than the plain average."
              if n_model == 0 else f"For {n_model} of the 5 roads the snowfall model passed the test for {fd}, so their window is shifted and narrowed.")
    en = extra[extra.check.str.startswith("El Nino winters") & extra.road.isin(lib.POOLED)]
    table_rows = "\n".join(f"<tr><th scope='row'>{yr}</th>" + "".join(f"<td>{lib.dm(d1.loc[yr, r], yr)}</td>" for r in ROADS) + "</tr>" for yr in d1.index[::-1])
    data = {"updated": run_date.strftime("%Y-%m-%d"), "forecast_date": fd,
            "outlook": json.loads(out.reset_index()[["road", "name", "usual_p10", "usual_median", "usual_p90", "window_from", "estimate", "window_to", "basis", "lean"]].to_json(orient="records")),
            "snow_free_day_of_year": {r: {int(k): (None if pd.isna(v) else int(v)) for k, v in d1[r].items()} for r in ROADS}}
    t = open(os.path.join(HERE, "page", "template.html")).read()
    rep = {
        "{{UPDATED}}": run_date.strftime("%-d %B %Y"), "{{FDATE}}": fd, "{{SEASON}}": str(SEASON),
        "{{OUTLOOK_ROWS}}": outlook_rows(), "{{STRIP}}": strip_chart(), "{{SKILL_CHART}}": skill_chart(), "{{SKILL_ROWS}}": skill_rows(),
        "{{ODDS_HEAD}}": oh, "{{ODDS_ROWS}}": ob, "{{NYEARS}}": str(nyears), "{{REPORTED_ROWS}}": reported_rows(), "{{YEAR_ROWS}}": table_rows,
        "{{YEAR_HEAD}}": "".join(f"<th>{esc(roads.loc[r, 'name'])}</th>" for r in ROADS),
        "{{LEAN}}": lean_txt, "{{SHORT1}}": short1,
        "{{ELNINO}}": (f"In the {int(en.n.iloc[0])} El Niño winters since 2001, the snow cleared {en.value.min():.0f} to {en.value.max():.0f} days later than in other winters on these four roads. "
                       "That is a pattern in a small sample, not a tested forecast." if len(en) else ""),
        "{{BAB_N}}": str(int(b.n_years)) if b is not None else "0",
        "{{BAB_DIFF}}": (f"{abs(b.mean_report_minus_D1):.0f} days {'before' if b.mean_report_minus_D1 < 0 else 'after'}" if b is not None else ""),
        "{{BAB_CORR}}": f"{b.corr_D1:.2f}" if b is not None else "", "{{BAB_SD}}": f"{b.sd_D1:.0f}" if b is not None else "",
        "{{DEC_GAIN}}": f"{100 * m1p.loc['23 Dec', 'gain']:+.0f}%", "{{APR_GAIN}}": f"{100 * m1p.loc['1 Apr', 'gain']:+.0f}%",
        "{{AVG_ERR}}": f"{m1p.loc['23 Dec', 'mae_average']:.0f}",
        "{{DATA_JSON}}": json.dumps(data, separators=(",", ":")),
    }
    for k, v in rep.items():
        t = t.replace(k, v)
    open(os.path.join(HERE, "page", "index.html"), "w").write(t)
    print("page/index.html", len(t) // 1024, "KB")


if __name__ == "__main__":
    build()
