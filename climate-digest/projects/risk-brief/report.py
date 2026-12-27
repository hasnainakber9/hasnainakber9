"""Write the reports from out/results.json: one page per site and a portfolio summary.

Usage:  python3 report.py out/        (screen.py calls this for you)
Output: out/index.html                the portfolio summary
        out/site-01-<name>.html ...   one report per site
Every page is one self-contained HTML file: inline CSS, inline SVG charts, no scripts, no fonts or images from the
network. Print them to PDF with `node print_pdf.js out/`.

Chart rules followed here: one axis per chart, thin marks, grey dashed reference lines that carry their name and
number, a legend whenever there are two or more series, text never in a series colour, and class colours always
paired with a shape and a word.
"""
import html
import json
import math
import os
import re
import sys

import thresholds as T

HERE = os.path.dirname(os.path.abspath(__file__))
esc = html.escape
CONTACT = "[[TODO: contact]]"

CLASS_STYLE = {            # class -> (css name, shape drawn in the chip)
    "low": ("low", "circle"), "moderate": ("moderate", "triangle"), "high": ("high", "diamond"),
    "very high": ("veryhigh", "square"), T.NO_DATA: ("nodata", "dash"),
}

CSS = """
:root { color-scheme: light;
  --page:#f9f9f9; --surface:#ffffff; --ink:#191919; --ink2:#666666; --grid:#e7e7e7; --axis:#c2c2c2; --line:#d9d9d9;
  --s1:#257de0; --s2:#f47230; --s3:#00b894; --wash:#eaf2fc;
  --low:#0aac23; --moderate:#fbb315; --high:#f18a59; --veryhigh:#dc3c3d; --nodata:#9c9c9c; }
@media screen and (prefers-color-scheme: dark) { :root { color-scheme: dark;
  --page:#0b0b0b; --surface:#191919; --ink:#efefef; --ink2:#9c9c9c; --grid:#303030; --axis:#474747; --line:#3a3a3a;
  --s1:#338ced; --s2:#e76624; --s3:#00a888; --wash:#1d2a3a; } }
* { box-sizing: border-box; }
body { margin:0; background:var(--page); color:var(--ink); font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; }
.wrap { max-width: 860px; margin: 0 auto; padding: 28px 18px 56px; }
h1 { font-size: 1.9rem; line-height:1.15; margin: 4px 0 6px; }
h2 { font-size: 1.2rem; margin: 0 0 4px; }
h3 { font-size: 1rem; margin: 14px 0 4px; }
p { margin: 6px 0; max-width: 72ch; }
.eyebrow { font-size:.78rem; letter-spacing:.06em; text-transform:uppercase; color:var(--ink2); margin:0; }
.meta { color:var(--ink2); font-size:.92rem; }
.card { background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:16px 18px; margin:14px 0; }
.card.notice { border-left:4px solid var(--axis); }
table { border-collapse: collapse; width:100%; font-size:.92rem; }
th, td { text-align:left; padding:7px 10px 7px 0; border-top:1px solid var(--line); vertical-align:top; }
thead th { border-top:0; color:var(--ink2); font-weight:600; font-size:.8rem; }
td.num, th.num { text-align:right; font-variant-numeric: tabular-nums; white-space:nowrap; }
.chip { display:inline-flex; align-items:center; gap:6px; white-space:nowrap; font-weight:600; }
.chip svg { flex:none; }
.small { font-size:.86rem; color:var(--ink2); }
.limit { border-top:1px solid var(--line); margin-top:10px; padding-top:8px; font-size:.88rem; }
.limit b { font-weight:600; }
.src { font-size:.84rem; color:var(--ink2); }
.legend { display:flex; flex-wrap:wrap; gap:4px 16px; font-size:.84rem; color:var(--ink2); margin:6px 0 2px; }
.legend span { display:inline-flex; align-items:center; gap:6px; }
.key { width:14px; height:3px; border-radius:2px; display:inline-block; }
.key.box { height:10px; width:10px; border-radius:2px; }
.keydot { width:9px; height:9px; border-radius:50%; display:inline-block; }
svg.chart { width:100%; height:auto; display:block; }
svg text { font-family: system-ui,-apple-system,"Segoe UI",sans-serif; }
ul { margin:6px 0; padding-left:1.2em; max-width:72ch; }
li { margin:3px 0; }
a { color: inherit; }
details { margin-top:8px; font-size:.86rem; }
summary { cursor:pointer; color:var(--ink2); }
.matrix { font-size:.76rem; table-layout:fixed; } .matrix td, .matrix th { padding:6px 4px 6px 0; overflow-wrap:anywhere; } .matrix th:first-child { width:19%; } .matrix .chip { overflow-wrap:normal; font-weight:500; } .matrix tbody th { font-weight:600; } .matrix thead th { font-size:inherit; overflow-wrap:normal; hyphens:auto; } .matrix .chip { flex-direction:column; align-items:flex-start; gap:2px; white-space:normal; }
.grid2 { display:grid; grid-template-columns: 1fr 1fr; gap:14px; }
@media (max-width:640px) { .grid2 { grid-template-columns:1fr; } }
.scroll { overflow-x:auto; }
footer { color:var(--ink2); font-size:.84rem; margin-top:22px; }
@media print {
  body { background:#fff; font-size:10.5pt; }
  .wrap { max-width:none; padding:0; }
  .card { break-inside: avoid; border-color:#ccc; }
  h2 { break-after: avoid; }
  details { display:none; }
  .matrix { font-size:7.2pt; }
  a { text-decoration:none; }
}
@page { size: A4; margin: 14mm 13mm; }
"""


# ---------------------------------------------------------------- small helpers
def num(v, nd=0, unit=""):
    if v is None:
        return "no data"
    s = f"{v:,.{nd}f}"
    if nd and float(s.replace(",", "")) == 0:
        s = f"{0:.{nd}f}"
    return s + (("&nbsp;" + unit) if unit else "")


def signed(v, nd=1, unit=""):
    if v is None:
        return "no data"
    s = f"{v:+,.{nd}f}"
    if float(s.replace(",", "")) == 0:
        s = f"{0:.{nd}f}"
    return s + (("&nbsp;" + unit) if unit else "")


def chip(cls):
    css, shape = CLASS_STYLE.get(cls, CLASS_STYLE[T.NO_DATA])
    marks = {
        "circle": '<circle cx="7" cy="7" r="5.5"/>', "triangle": '<path d="M7 1.5 13 12.5H1z"/>',
        "diamond": '<path d="M7 1 13 7 7 13 1 7z"/>', "square": '<rect x="1.5" y="1.5" width="11" height="11" rx="1.5"/>',
        "dash": '<rect x="2" y="6" width="10" height="2" rx="1"/>',
    }
    return (f'<span class="chip"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" '
            f'style="fill:var(--{css})">{marks[shape]}</svg>{esc(cls)}</span>')


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48] or "site"


def site_file(s):
    return f"site-{s['id'][1:]}-{slug(s['name'])}.html"


def ticks(lo, hi, n=4):
    """Round tick values that cover lo..hi."""
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    start = math.floor(lo / step) * step
    out, v = [], start
    while v < hi + step * 0.999:
        out.append(round(v, 10))
        v += step
    return out


def tick_label(v):
    return f"{v:,.0f}" if abs(v - round(v)) < 1e-9 else f"{v:,.1f}"


# ---------------------------------------------------------------- charts (inline SVG)
W, PAD_L, PAD_R, PAD_T, PAD_B = 680, 46, 178, 24, 26


def _frame(height, ymin, ymax, x_labels, y_unit, right=PAD_R):
    """Axes, hairline grid and tick labels. Returns (svg parts, y(), plot width)."""
    tk = ticks(ymin, ymax)
    lo, hi = tk[0], tk[-1]
    ph = height - PAD_T - PAD_B
    pw = W - PAD_L - right
    y = lambda v: PAD_T + ph * (1 - (v - lo) / (hi - lo))
    parts = []
    for t in tk:
        parts.append(f'<line x1="{PAD_L}" x2="{PAD_L + pw}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
        parts.append(f'<text x="{PAD_L - 6}" y="{y(t) + 4:.1f}" text-anchor="end" font-size="11" fill="var(--ink2)">{tick_label(t)}</text>')
    parts.append(f'<line x1="{PAD_L}" x2="{PAD_L + pw}" y1="{y(lo):.1f}" y2="{y(lo):.1f}" stroke="var(--axis)" stroke-width="1"/>')
    for xpos, lab in x_labels(pw):
        parts.append(f'<text x="{xpos:.1f}" y="{height - 8}" text-anchor="middle" font-size="11" fill="var(--ink2)">{esc(str(lab))}</text>')
    parts.append(f'<text x="6" y="11" font-size="11" fill="var(--ink2)">{esc(y_unit)}</text>')
    return parts, y, pw


def _refs(parts, refs, y, pw):
    """Dashed grey reference lines with their name and number at the right end."""
    used = []
    for value, label in refs:
        if value is None:
            continue
        yy = y(value)
        ty = yy + 4
        for u in used:                       # keep labels of close lines apart
            if abs(ty - u) < 12:
                ty = u + 12 if ty >= u else u - 12
        used.append(ty)
        parts.append(f'<line x1="{PAD_L}" x2="{PAD_L + pw}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="var(--ink2)" stroke-width="1.5" stroke-dasharray="6 4"/>')
        parts.append(f'<text x="{PAD_L + pw + 6}" y="{ty:.1f}" font-size="11" fill="var(--ink2)">{esc(label)}</text>')


def _svg(height, parts, label):
    return (f'<svg class="chart" viewBox="0 0 {W} {height}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title>{"".join(parts)}</svg>')


def line_chart(years, series, y_unit, label, height=230):
    """series: [(name, values, css colour variable)]. Lines are named at their right end."""
    vals = [v for _, vs, _ in series for v in vs if v is not None]
    ymax = max(vals + [1])
    x_labels = lambda pw: [(PAD_L + pw * (yr - years[0]) / (years[-1] - years[0]), yr) for yr in years if yr % 5 == 0]
    parts, y, pw = _frame(height, 0, ymax, x_labels, y_unit)
    x = lambda yr: PAD_L + pw * (yr - years[0]) / (years[-1] - years[0])
    ends = []
    for name, vs, colour in series:
        pts = [(x(yr), y(v)) for yr, v in zip(years, vs) if v is not None]
        if not pts:
            continue
        d = "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in pts)
        parts.append(f'<path d="{d}" fill="none" stroke="var({colour})" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        for (a, b), yr, v in zip(pts, [yr for yr, v in zip(years, vs) if v is not None], [v for v in vs if v is not None]):
            parts.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="6" fill="transparent"><title>{esc(name)}, {yr}: {v:g} days</title></circle>')
        parts.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4" fill="var({colour})" stroke="var(--surface)" stroke-width="2"/>')
        ends.append([pts[-1][1] + 4, name])
    ends.sort()
    for i in range(1, len(ends)):                # end labels that would collide are pushed apart
        if ends[i][0] - ends[i - 1][0] < 13:
            ends[i][0] = ends[i - 1][0] + 13
    for ty, name in ends:
        parts.append(f'<text x="{PAD_L + pw + 10}" y="{ty:.1f}" font-size="11" fill="var(--ink)">{esc(name)}</text>')
    return _svg(height, parts, label)


def column_chart(years, values, y_unit, label, refs=(), flag=None, unit_word="", height=220, year_label=str, colours=("--s1", "--s2")):
    """Thin columns, one per year. refs: [(value, label)]. flag: list of booleans for columns drawn in the second colour."""
    vals = [v for v in values if v is not None]
    ymax = max(vals + [r[0] for r in refs if r[0] is not None] + [1])
    n = len(years)
    x_labels = lambda pw: [(PAD_L + pw * (i + 0.5) / n, year_label(yr)) for i, yr in enumerate(years) if yr % 5 == 0]
    parts, y, pw = _frame(height, 0, ymax, x_labels, y_unit)
    bw = min(24, pw / n - 2)
    base = y(0)
    for i, (yr, v) in enumerate(zip(years, values)):
        if v is None:
            continue
        cx = PAD_L + pw * (i + 0.5) / n
        top = y(v)
        h = max(base - top, 0)
        r = min(4, bw / 2, h)
        colour = colours[1] if (flag and flag[i]) else colours[0]
        d = (f"M{cx - bw / 2:.1f} {base:.1f} V{top + r:.1f} Q{cx - bw / 2:.1f} {top:.1f} {cx - bw / 2 + r:.1f} {top:.1f} "
             f"H{cx + bw / 2 - r:.1f} Q{cx + bw / 2:.1f} {top:.1f} {cx + bw / 2:.1f} {top + r:.1f} V{base:.1f} Z")
        parts.append(f'<path d="{d}" fill="var({colour})"><title>{esc(year_label(yr))}: {v:g} {esc(unit_word)}</title></path>')
    _refs(parts, refs, y, pw)
    return _svg(height, parts, label)


def depth_chart(site, near, label, height=200):
    """Modelled flood depth: two bars (at the site, deepest within 500 m) for each of three floods."""
    groups = [("1-in-10 year", "10"), ("1-in-100 year", "100"), ("1-in-500 year", "500")]
    vals = [v for d in (site, near) for v in d.values() if v is not None]
    ymax = max(vals + [1.0])
    x_labels = lambda pw: [(PAD_L + pw * (i + 0.5) / 3, g[0] + " flood") for i, g in enumerate(groups)]
    parts, y, pw = _frame(height, 0, ymax, x_labels, "metres", right=178)
    base, bw = y(0), 24
    for i, (_, k) in enumerate(groups):
        cx = PAD_L + pw * (i + 0.5) / 3
        for j, (d, colour, name) in enumerate(((site, "--s1", "at the site"), (near, "--s2", "deepest within 500 m"))):
            v = d.get(k)
            if v is None:
                continue
            x0 = cx - bw - 1 + j * (bw + 2)
            top = y(v)
            h = max(base - top, 0)
            r = min(4, h)
            if h > 0:
                dd = (f"M{x0:.1f} {base:.1f} V{top + r:.1f} Q{x0:.1f} {top:.1f} {x0 + r:.1f} {top:.1f} H{x0 + bw - r:.1f} "
                      f"Q{x0 + bw:.1f} {top:.1f} {x0 + bw:.1f} {top + r:.1f} V{base:.1f} Z")
                parts.append(f'<path d="{dd}" fill="var({colour})"><title>{esc(groups[i][0])} flood, {name}: {v:.2f} m</title></path>')
            parts.append(f'<text x="{x0 + bw / 2:.1f}" y="{top - 4:.1f}" text-anchor="middle" font-size="11" fill="var(--ink)">{v:.1f}</text>')
    _refs(parts, [(T.FLOOD_DEPTH_M, f"{T.FLOOD_DEPTH_M} m: about knee height")], y, pw)
    return _svg(height, parts, label)


def dot_chart(rows, unit, label, height=None):
    """rows: [(row label, {model: value}, median)]. One dot per model, a tick and a number for the median."""
    vals = [v for _, d, _ in rows for v in d.values()]
    if not vals:
        return ""
    lo, hi = min(vals + [0]), max(vals + [0])
    tk = ticks(lo, hi, 5)
    lo, hi = tk[0], tk[-1]
    left, right = 122, 112
    pw = W - left - right
    rh = 44
    height = height or (PAD_T + rh * len(rows) + 30)
    x = lambda v: left + pw * (v - lo) / (hi - lo)
    parts = []
    bottom = PAD_T + rh * len(rows)
    for t in tk:
        parts.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{PAD_T}" y2="{bottom}" stroke="var(--grid)" stroke-width="1"/>')
        parts.append(f'<text x="{x(t):.1f}" y="{bottom + 16}" text-anchor="middle" font-size="11" fill="var(--ink2)">{tick_label(t)}</text>')
    parts.append(f'<line x1="{x(0):.1f}" x2="{x(0):.1f}" y1="{PAD_T}" y2="{bottom}" stroke="var(--axis)" stroke-width="1"/>')
    parts.append(f'<text x="{left + pw + 8}" y="{bottom + 16}" font-size="11" fill="var(--ink2)">{esc(unit)}</text>')
    for i, (name, d, med) in enumerate(rows):
        cy = PAD_T + rh * (i + 0.5)
        colour = "--s1" if i == 0 else "--s2"
        parts.append(f'<text x="{left - 10}" y="{cy + 4:.1f}" text-anchor="end" font-size="12" fill="var(--ink)">{esc(name)}</text>')
        if d:
            parts.append(f'<line x1="{x(min(d.values())):.1f}" x2="{x(max(d.values())):.1f}" y1="{cy:.1f}" y2="{cy:.1f}" stroke="var(--axis)" stroke-width="2"/>')
        for m, v in sorted(d.items(), key=lambda kv: kv[1]):
            parts.append(f'<circle cx="{x(v):.1f}" cy="{cy:.1f}" r="5" fill="var({colour})" stroke="var(--surface)" stroke-width="2"><title>{esc(m)}: {v:+.1f} {esc(unit)}</title></circle>')
        if med is not None:
            parts.append(f'<line x1="{x(med):.1f}" x2="{x(med):.1f}" y1="{cy - 13:.1f}" y2="{cy + 13:.1f}" stroke="var(--ink)" stroke-width="2"/>')
            parts.append(f'<text x="{x(med):.1f}" y="{cy - 16:.1f}" text-anchor="middle" font-size="11" fill="var(--ink)">median {med:+.1f}</text>')
    return _svg(height, parts, label)


def stress_strip(label):
    """WRI's five bands as a strip, the site's band marked."""
    bands = ["Low", "Low to medium", "Medium to high", "High", "Extremely high"]
    idx = {"low (": 0, "low -": 1, "medium": 2, "high": 3, "extremely": 4}
    t = (label or "").lower()
    at = next((v for k, v in idx.items() if t.startswith(k)), None)
    shades = ["#cce3fd", "#84b9f3", "#519ced", "#1b64be", "#0e3d7e"]
    parts, bw = [], (W - 20) / 5
    for i, b in enumerate(bands):
        x0 = 10 + i * bw
        parts.append(f'<rect x="{x0 + 1:.1f}" y="22" width="{bw - 2:.1f}" height="14" rx="3" fill="{shades[i]}"/>')
        parts.append(f'<text x="{x0 + bw / 2:.1f}" y="52" text-anchor="middle" font-size="11" fill="var(--ink2)">{b}</text>')
        if at == i:
            parts.append(f'<path d="M{x0 + bw / 2 - 6:.1f} 8 h12 l-6 10z" fill="var(--ink)"/>')
            parts.append(f'<text x="{x0 + bw / 2 + 12:.1f}" y="16" font-size="11" fill="var(--ink)">this sub-basin</text>')
    return _svg(60, parts, f"WRI Aqueduct baseline water stress band: {label}")


_outline_cache = None


def pakistan_map(sites, height=330):
    """Outline of Pakistan with one numbered dot per site."""
    global _outline_cache
    if _outline_cache is None:
        with open(os.path.join(HERE, "data", "pakistan_outline.geojson"), encoding="utf-8") as fh:
            _outline_cache = json.load(fh)["features"][0]["geometry"]["coordinates"][0]
    ring = _outline_cache
    x0, x1, y0, y1 = 60.5, 78.2, 23.4, 37.3
    k = math.cos(math.radians(30))
    w = 420
    sx = w / ((x1 - x0) * k)
    h = (y1 - y0) * sx
    px = lambda lon: 10 + (lon - x0) * k * sx
    py = lambda lat: 10 + (y1 - lat) * sx
    d = "M" + " L".join(f"{px(a):.1f} {py(b):.1f}" for a, b in ring) + " Z"
    parts = [f'<path d="{d}" fill="var(--wash)" stroke="var(--axis)" stroke-width="1"/>']
    for i, s in enumerate(sites, start=1):
        parts.append(f'<circle cx="{px(s["lon"]):.1f}" cy="{py(s["lat"]):.1f}" r="9" fill="var(--s1)" stroke="var(--surface)" stroke-width="2"><title>{i}. {esc(s["name"])}</title></circle>')
        parts.append(f'<text x="{px(s["lon"]):.1f}" y="{py(s["lat"]) + 3.5:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#ffffff">{i}</text>')
    return (f'<svg class="chart" viewBox="0 0 {w + 20} {h + 20:.0f}" role="img" aria-label="Map of Pakistan with the screened sites" '
            f'style="max-width:440px"><title>Map of Pakistan with the screened sites</title>{"".join(parts)}</svg>')


# ---------------------------------------------------------------- words for each indicator
def _years_list(ys):
    ys = [str(y) for y in ys]
    return ys[0] if len(ys) == 1 else ", ".join(ys[:-1]) + " and " + ys[-1]


def flood_words(fm, fs):
    out = []
    if fm:
        n, s = fm["near_m"], fm["site_m"]
        if not any((n.get(k) or 0) >= T.FLOOD_WET_M for k in ("10", "100", "500")):
            out.append("The river flood maps show no water at the site or within 500 m, even in the 1-in-500 year flood."
                       + (f" But the maps start at rivers that drain about {T.MAPS_START_KM2} km². They say nothing about flash floods from smaller ones."
                          if fm.get("flash_floods_covered") is False else ""))
        else:
            out.append(f"In the 1-in-100 year flood the maps put up to {num(n.get('100'), 1, 'm')} of water within 500 m of the site "
                       f"and {num(s.get('100'), 1, 'm')} at the site's own cell. In the 1-in-10 year flood the deepest water "
                       f"within 500 m is {num(n.get('10'), 1, 'm')}, in the 1-in-500 year flood {num(n.get('500'), 1, 'm')}.")
    if fm and fs and fm["class"] != T.NO_DATA and fs["class"] != T.NO_DATA:
        m_hi, s_hi = T.RANK[fm["class"]] >= 2, T.RANK[fs["class"]] >= 1
        if m_hi and not s_hi:
            out.append("The model shows deep water but satellites saw no flood near the site in 2000-2022. The model has no "
                       "embankments or barrages in it and may follow a drain or a protected channel. Ask people who know the site.")
        elif s_hi and T.RANK[fm["class"]] <= 1:
            out.append("Satellites saw flood water although the river model shows little or none. That points to rain ponding, "
                       "canal or embankment breaches or hill torrents, which the river model leaves out.")
    return out


def seen_words(fs):
    if not fs:
        return []
    out = []
    if fs["n_years"] == 0:
        out.append("Satellites saw no flood water on normally dry land near the site in any year from 2000 to 2022.")
    else:
        ys = [y["year"] for y in fs["years"]]
        out.append(f"Satellites saw flood water on normally dry land near the site in {_years_list(ys)}.")
    r = fs["radar_2022"]
    out.append(f"In the flood of August-September 2022, radar saw water on {num(100 * (r['share_2km'] or 0), 1)}% of the land within 2 km "
               f"and on {num(100 * (r['share_500m'] or 0), 1)}% within 500 m.")
    if fs.get("site_pixel_years"):
        out.append(f"The site's own pixel was under water in {_years_list(fs['site_pixel_years'])}.")
    if (fs.get("occurrence_max_500m_pct") or 0) >= 50:
        out.append("There is a river, canal, pond or sea inlet that holds water most of the time within 500 m.")
    return out


def heat_words(h):
    if not h:
        return []
    b, l = h["base"], h["last10"]
    t40 = h["trend"]["40"]
    out = [f"In 2016-2025 the site's grid cell had on average {num(l.get('35'))} days a year at 35 °C or hotter, {num(l.get('40'))} at 40 °C or "
           f"hotter and {num(l.get('45'))} at 45 °C or hotter. The 1991-2020 means were {num(b.get('35'))}, {num(b.get('40'))} and {num(b.get('45'))} days."]
    if t40.get("per_decade") is not None and t40.get("p") is not None:
        out.append(f"Days at 40 °C or hotter: {t40['word']} over 1991-2025 ({signed(t40['per_decade'])} days per decade).")
    a = h.get("adjusted_last10")
    if a:
        out.append(f"After the height adjustment the 2016-2025 means are {num(a.get('35'))}, {num(a.get('40'))} and {num(a.get('45'))} days. "
                   "Treat this as a rough estimate: deep valleys heat up more than the adjustment allows.")
    s2 = h.get("second_source")
    if s2:
        c, e = s2["chirts"], s2["era5_land_same_years"]
        out.append(f"Second source, {s2['years']}: CHIRTS-daily gives {num(c.get('35'))} days at 35 °C or hotter and {num(c.get('40'))} at 40 °C or hotter; "
                   f"ERA5-Land gives {num(e.get('35'))} and {num(e.get('40'))} for the same years."
                   + (" The gap is wide, so the class uses the second source." if s2["disagrees"] else ""))
    out.append(f"The class rests on: {h['basis']}.")
    return out


def rain_words(r):
    if not r:
        return []
    t = r["trend"]
    out = [f"The wettest day of the year brought {num(r['mean_base_mm'])}&nbsp;mm on average in 1999-2025 ({num(r['mean_last10_mm'])}&nbsp;mm in 2016-2025). "
           f"About one year in ten it reached {num(r['one_in_ten_mm'])}&nbsp;mm or more. The wettest day in the record is "
           f"{num(r['max_mm'])}&nbsp;mm, in {r['max_year']}."]
    if t.get("per_decade") is not None:
        out.append(f"Trend over 1999-2025: {t['word']} ({signed(t['per_decade'])} mm per decade).")
    p = r.get("pentad") or {}
    if p.get("one_in_ten_mm") is not None:
        out.append(f"The wettest five-day step of the year reaches {num(p['one_in_ten_mm'])}&nbsp;mm about one year in ten. "
                   "CHIRPS is built in five-day steps, so this figure is firmer than the daily one.")
    return out


def drought_words(d):
    if not d or d.get("base_mm") is None:
        return []
    return [f"A normal rain year (July to June, mean of 1999-2025) brings {num(d['base_mm'])}&nbsp;mm at this site. "
            f"{d['n_dry_last10']} of the last ten rain years brought under 75% of that. "
            f"Over the whole record the count is {d['n_dry_all']} of {d['n_years_all']} years."]


def stress_words(w):
    if not w:
        return []
    if not w.get("label"):
        return ["WRI Aqueduct has no value for this point."]
    out = [f"WRI Aqueduct puts the sub-basin around the site in its band \"{esc(w['label'])}\"."]
    if w["label"].lower().startswith("arid"):
        out.append("That band means little water is available and little is used. WRI gives it the same top score as extremely high stress.")
    elif w.get("ratio") is not None:
        out.append(f"The modelled ratio of water withdrawn to renewable supply is {w['ratio']:.2f} (1.00 means all of it).")
    return out


def future_words(f):
    if not f:
        return []
    out = []
    for kind, unit, what in (("heat", "days a year at 40 °C or hotter", "more"), ("rain", "% in the typical wettest day of the year", "change")):
        bits = []
        for sc, name in (("ssp245", "middle pathway (SSP2-4.5)"), ("ssp585", "high pathway (SSP5-8.5)")):
            s = f.get(sc, {}).get(kind) or {}
            if s.get("median") is None:
                continue
            bits.append(f"{signed(s['median'])} under the {name}, range {signed(s['min'])} to {signed(s['max'])}, "
                        f"{s['n_rising']} of {s['n_models']} models show a rise")
        if bits:
            out.append(f"By the 2040s ({f['future_years']} against {f['baseline_years']}), {unit}: " + "; ".join(bits) + ".")
    b = f.get("baseline_median") or {}
    if b.get("d40") is not None:
        out.append(f"In the models' own 1995-2014 baseline the cell has {num(b['d40'])} days a year at 40 °C or hotter and a typical "
                   f"wettest day of {num(b['rx_mm'])}&nbsp;mm. These differ from the ERA5-Land and CHIRPS figures above because the "
                   "projections use another reference dataset and a 25 km grid. Use the change, not the level.")
    return out


def coast_words(c):
    if not c:
        return []
    if not c["coastal"]:
        return ["The site is more than 20 km from the sea, so this section does not apply."]
    return [f"The site is about {num(c['sea_km'], 1, 'km')} from the sea. The ground surface is about {num(c['elev_m'])}&nbsp;m above sea level "
            "in the Copernicus surface model.",
            "Global mean sea level is rising and will keep rising through this century under every emissions pathway "
            "(IPCC, Sixth Assessment Report, Working Group I, Summary for Policymakers, B.5). This screen gives no local "
            "sea-level figure and models no tides, storm surge or cyclones. For a site classed high or very high, ask for a "
            "coastal flood study that uses tide-gauge and surge data."]


# ---------------------------------------------------------------- page pieces
def page(title, body):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title>'
            f'<style>{CSS}</style></head><body><div class="wrap">{body}</div></body></html>\n')


def section(key, cls, words, chart="", legend="", extra="", sub_classes=None):
    t = T.BY_KEY[key]
    head = f'<h2>{esc(t["name"])}</h2>'
    cl = (" &nbsp; ".join(f"{esc(n)}: {chip(c)}" for n, c in sub_classes) if sub_classes else chip(cls))
    return (f'<section class="card" id="{key}">{head}<p>{cl}</p>'
            + "".join(f"<p>{w}</p>" for w in words) + legend + chart + extra
            + f'<p class="limit"><b>What this cannot tell you.</b> {esc(t["limit"])}</p>'
            + f'<p class="src">Source: {esc(t["source"])}. Years: {esc(t["years"])}. Grid: {esc(t["grid"])}.</p></section>')


def legend(items, box=False):
    return '<div class="legend">' + "".join(
        f'<span><i class="key{" box" if box else ""}" style="background:var({c})"></i>{esc(n)}</span>' for n, c in items) + "</div>"


def glance_rows(s):
    """[(indicator name, reading, class)] for the table at the top of a site report and for the portfolio matrix."""
    i = s["indicators"]
    rows = []
    fm = i.get("flood_model")
    if fm:
        rows.append(("River flood (modelled)", f"{num(fm['near_m'].get('100'), 1, 'm')} within 500 m in the 1-in-100 year flood"
                     + (". Flash floods from small rivers are not covered, see the notes" if fm.get("flash_floods_covered") is False else ""), fm["class"]))
    fs = i.get("flood_seen")
    if fs:
        yrs = ", ".join(str(y["year"]) for y in fs["years"]) or "none"
        rows.append(("Flood water seen by satellite", f"Flood years 2000-2022: {yrs}", fs["class"]))
    h = i.get("heat")
    if h:
        rows.append(("Extreme heat", f"{num(h['last10'].get('40'))} days a year at 40 °C or hotter, {num(h['last10'].get('35'))} at 35 °C (ERA5-Land, 2016-2025)"
                     + ("" if h["basis"].startswith("ERA5-Land, ") else f". Class from {esc(h['basis'])}"), h["class"]))
    r = i.get("rain")
    if r:
        rows.append(("Heavy rain", f"{num(r['one_in_ten_mm'])}&nbsp;mm on the wettest day, about 1 year in 10", r["class"]))
    d = i.get("drought")
    if d:
        rows.append(("Failed rains", f"{d.get('n_dry_last10', 'no data')} of the last 10 rain years under 75% of normal"
                     + (" (not firm: they lie just under the line, see the notes)" if d.get("firm") is False else ""), d["class"]))
    w = i.get("water_stress")
    if w:
        rows.append(("Water stress", f"WRI band: {esc(w.get('label') or 'no data')}", w["class"]))
    f = i.get("future")
    if f:
        for sc, name in (("ssp245", "middle pathway"), ("ssp585", "high pathway")):
            a, b = f[sc]["heat"], f[sc]["rain"]
            if a.get("median") is not None:
                rows.append((f"Hotter days by the 2040s, {name}", f"{signed(a['median'])} days a year at 40 °C or hotter (range {signed(a['min'])} to {signed(a['max'])})", a["class"]))
            if b.get("median") is not None:
                rows.append((f"Heavier wettest day by the 2040s, {name}", f"{signed(b['median'])}% (range {signed(b['min'])}% to {signed(b['max'])}%)", b["class"]))
    c = i.get("coast")
    if c:
        rows.append(("Low-lying coast", (f"{num(c['sea_km'], 1, 'km')} from the sea, about {num(c['elev_m'])}&nbsp;m above sea level" if c["coastal"] else "More than 20 km from the sea"), c["class"]))
    return rows


NOT_THIS = ("This is a first screening from public global datasets. It is not an engineering flood study, not a site "
            "survey and not assurance of any disclosure. It shows where to look harder. Before you spend money on "
            "protection, or sign a disclosure, have the high and very high items checked on the ground.")


def site_page(s, meta):
    i = s["indicators"]
    S = meta["settings"]
    body = [f'<p class="eyebrow">Climate risk screen for sites in Pakistan · site report</p><h1>{esc(s["name"])}</h1>',
            f'<p class="meta">Latitude {s["lat"]:.4f}, longitude {s["lon"]:.4f} · screened on {esc(meta["created"])}'
            + (f' · prepared for {esc(meta["client"])}' if meta.get("client") else "") + f' · version {esc(meta["version"])}</p>',
            f'<div class="card notice"><p><b>What this is.</b> {NOT_THIS}</p><p>Classes are low, moderate, high and very high. '
            'They come from fixed cut points (see "How the classes are set" at the end). There is no combined score.</p></div>']
    rows = "".join(f"<tr><th scope='row'>{esc(n)}</th><td>{r}</td><td>{chip(c)}</td></tr>" for n, r, c in glance_rows(s))
    body.append(f'<section class="card"><h2>At a glance</h2><div class="scroll"><table><thead><tr><th>Indicator</th><th>Reading</th><th>Class</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div></section>')
    if s["flags"]:
        body.append('<section class="card notice"><h2>Read with care at this site</h2><ul>' + "".join(f"<li>{esc(f)}</li>" for f in s["flags"]) + "</ul></section>")

    fm, fs = i.get("flood_model"), i.get("flood_seen")
    if fm:
        body.append(section("flood_model", fm["class"], flood_words(fm, fs),
                            depth_chart(fm["site_m"], fm["near_m"], "Modelled river flood depth at the site and within 500 m"),
                            legend([("at the site's own 90 m cell", "--s1"), ("deepest within 500 m", "--s2")], box=True),
                            '<p class="small">A 1-in-100 year flood has a 1% chance of happening in any one year. Over 30 years the chance of at least one is about 26%.</p>'))
    if fs:
        yrs = list(range(S["water_years"][0], S["water_years"][1] + 1)) + [2022]
        vals = [100 * (fs["yearly_share_2km"].get(str(y)) or 0) for y in yrs[:-1]] + [100 * (fs["radar_2022"]["share_2km"] or 0)]
        vals = [round(v, 1) for v in vals]
        flood_set = {y["year"] for y in fs["years"]}
        chart = column_chart(yrs, vals, "% of land", "Share of normally dry land within 2 km under water, by year",
                             refs=[(100 * T.FLOOD_YEAR_SHARE_2KM, "2%: counts as a flood year")], flag=[y in flood_set for y in yrs],
                             unit_word="% of the land within 2 km", height=190)
        body.append(section("flood_seen", fs["class"], seen_words(fs), chart,
                            legend([("year without flood water by the rule", "--s1"), ("flood year", "--s2")], box=True),
                            '<p class="small">2000-2021 from Landsat, 2022 from Sentinel-1 radar. A year can also count through the 500 m test, which this chart does not show.</p>'))
    h = i.get("heat")
    if h:
        se = h["series"]
        chart = line_chart(se["years"], [("35 °C or hotter", se["d35"], "--s1"), ("40 °C or hotter", se["d40"], "--s2"), ("45 °C or hotter", se["d45"], "--s3")],
                           "days a year", "Days a year at or above 35, 40 and 45 degrees Celsius, 1991 to 2025, ERA5-Land")
        body.append(section("heat", h["class"], heat_words(h), chart,
                            legend([("35 °C or hotter", "--s1"), ("40 °C or hotter", "--s2"), ("45 °C or hotter", "--s3")])))
    r = i.get("rain")
    if r:
        se = r["series"]
        chart = column_chart(se["years"], se["rx"], "mm", "Wettest day of each year, 1999 to 2025, CHIRPS version 3",
                             refs=[(r["one_in_ten_mm"], f"1 year in 10: {num(r['one_in_ten_mm'])} mm"), (r["mean_base_mm"], f"mean 1991-2020: {num(r['mean_base_mm'])} mm")],
                             unit_word="mm on the wettest day")
        body.append(section("rain", r["class"], rain_words(r), chart))
    d = i.get("drought")
    if d and d.get("series"):
        se = d["series"]
        chart = column_chart(se["years"], se["pct"], "% of normal", "Rain in each rain year as a percentage of the 1999 to 2025 mean",
                             refs=[(100, "normal: 100%"), (75, "75%: under this the rains failed")], flag=[(p is not None and p < 75) for p in se["pct"]],
                             unit_word="% of normal", year_label=lambda y: f"{y}/{str(y + 1)[2:]}")
        body.append(section("drought", d["class"], drought_words(d), chart,
                            legend([("75% of normal or more", "--s1"), ("under 75%: failed rains", "--s2")], box=True)))
    w = i.get("water_stress")
    if w:
        body.append(section("water_stress", w["class"], stress_words(w), stress_strip(w.get("label")) if w.get("label") else ""))
    f = i.get("future")
    if f:
        names = (("ssp245", "Middle pathway (SSP2-4.5)"), ("ssp585", "High pathway (SSP5-8.5)"))
        short = {"ssp245": "SSP2-4.5 (middle)", "ssp585": "SSP5-8.5 (high)"}
        heat_rows = [(short[sc], f[sc]["heat"].get("per_model") or {}, f[sc]["heat"].get("median")) for sc, n in names]
        rain_rows = [(short[sc], f[sc]["rain"].get("per_model") or {}, f[sc]["rain"].get("median")) for sc, n in names]
        words = future_words(f)
        defs = ('<p class="small">SSP2-4.5 is a middle pathway: emissions stay near today\'s level to mid-century and then fall. '
                'SSP5-8.5 is a high pathway: emissions keep rising. One dot is one climate model. Models: ' + esc(", ".join(f["models"])) + ".</p>")
        body.append(section("future_heat", None, words[:1] + words[2:], dot_chart(heat_rows, "more days a year", "Change in days a year at 40 degrees Celsius or hotter by the 2040s, per climate model"),
                            extra=defs, sub_classes=[(n, f[sc]["heat"]["class"]) for sc, n in names]))
        body.append(section("future_rain", None, words[1:2], dot_chart(rain_rows, "% change", "Change in the typical wettest day of the year by the 2040s, per climate model"),
                            sub_classes=[(n, f[sc]["rain"]["class"]) for sc, n in names]))
    c = i.get("coast")
    if c:
        body.append(section("coast", c["class"], coast_words(c)))
    body.append(method_block(meta))
    body.append(f'<footer>Climate risk screen for sites in Pakistan, version {esc(meta["version"])}. Screened on {esc(meta["created"])}. '
                f'Questions or orders: {CONTACT}</footer>')
    return page(f'{s["name"]}: climate risk screen', "".join(body))


def method_block(meta):
    rows = "".join(f"<tr><th scope='row'>{esc(t['name'])}</th><td>{esc(t['low'])}</td><td>{esc(t['moderate'])}</td><td>{esc(t['high'])}</td><td>{esc(t['very_high'])}</td></tr>" for t in T.TABLE)
    return (f'<section class="card" id="method"><h2>How the classes are set</h2><p>The cut points are fixed and the same for every site. '
            'They are choices made for a first screening in Pakistan, not an official standard. The full rules are in thresholds.md.</p>'
            f'<div class="scroll"><table><thead><tr><th>Indicator</th><th>{chip("low")}</th><th>{chip("moderate")}</th><th>{chip("high")}</th><th>{chip("very high")}</th></tr></thead><tbody>{rows}</tbody></table></div>'
            '<h3>How to use this in a sustainability report</h3>'
            '<p>IFRS S2 asks a company to describe its climate-related physical risks (paragraph 10) and to assess its climate '
            'resilience with scenario analysis (paragraph 22). This screen gives site-level evidence for the first and a first input '
            'for the second: the change by the 2040s under two emissions pathways. It does not put a money value on any risk.</p>'
            '<h3>Data credits</h3><p class="small">Flood maps and surface water: European Commission, Joint Research Centre (source: EC JRC/Google). '
            'Contains modified Copernicus Sentinel data (2021, 2022). Generated using Copernicus Climate Change Service information (2026); '
            'neither the European Commission nor ECMWF is responsible for any use of it. Rainfall and second heat source: Climate Hazards Center, '
            'UC Santa Barbara (CHIRPS v3, CHIRTS-daily). Water stress: World Resources Institute, Aqueduct 4.0. Size of streams: HydroSHEDS (Lehner, Verdin and Jarvis 2008; © World Wildlife Fund). Climate projections: NASA NEX-GDDP-CMIP6. '
            'Elevation: Copernicus DEM, © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA, all rights reserved; '
            'SRTM (NASA JPL). Processing: Google Earth Engine.</p></section>')


def index_page(results):
    meta, sites = results["meta"], results["sites"]
    cols = ["River flood (modelled)", "Flood water seen by satellite", "Extreme heat", "Heavy rain", "Failed rains", "Water stress",
            "Hotter days by the 2040s, high pathway", "Heavier wettest day by the 2040s, high pathway", "Low-lying coast"]
    short = ["River flood, modelled", "Flood seen, 2000-2022", "Extreme heat", "Heavy rain", "Failed rains", "Water stress",
             "Hotter days 2040s, high pathway", "Wettest day 2040s, high pathway", "Low-lying coast"]
    head = "".join(f"<th>{esc(c)}</th>" for c in short)
    trs = []
    for n, s in enumerate(sites, start=1):
        g = {name: cls for name, _, cls in glance_rows(s)}
        tds = "".join(f"<td>{chip(g[c]) if c in g else '<span class=small>not run</span>'}</td>" for c in cols)
        trs.append(f'<tr><th scope="row">{n}. <a href="{esc(site_file(s))}">{esc(s["name"])}</a></th>{tds}</tr>')
    counts = []
    for c, sh in zip(cols, short):
        hi = sum(1 for s in sites for name, _, cls in glance_rows(s) if name == c and cls in ("high", "very high"))
        counts.append(f"<li>{esc(sh)}: {hi} of {len(sites)} sites are classed high or very high.</li>")
    rejected = meta.get("rejected") or []
    rej = ("<section class='card notice'><h2>Rows left out</h2><ul>" + "".join(f"<li>Row {r['row']}, {esc(r['name'])}: {esc(r['reason'])}</li>" for r in rejected) + "</ul></section>") if rejected else ""
    body = [f'<p class="eyebrow">Climate risk screen for sites in Pakistan · portfolio summary</p><h1>{len(sites)} sites screened</h1>',
            f'<p class="meta">Screened on {esc(meta["created"])}' + (f' · prepared for {esc(meta["client"])}' if meta.get("client") else "") + f' · version {esc(meta["version"])}</p>',
            f'<div class="card notice"><p><b>What this is.</b> {NOT_THIS}</p></div>',
            f'<section class="card"><h2>Where the sites are</h2><div class="grid2"><div>{pakistan_map(sites)}</div><div><ol>'
            + "".join(f'<li><a href="{esc(site_file(s))}">{esc(s["name"])}</a></li>' for s in sites) + "</ol></div></div></section>",
            f'<section class="card"><h2>One class per indicator, no combined score</h2><div class="scroll"><table class="matrix"><thead><tr><th>Site</th>{head}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
            '<p class="small">Each class comes from a fixed cut point. The middle-pathway results for the 2040s are in each site report and in summary.csv.</p></section>',
            f'<section class="card"><h2>What stands out</h2><ul>{"".join(counts)}</ul></section>', rej, method_block(meta),
            f'<footer>Climate risk screen for sites in Pakistan, version {esc(meta["version"])}. Numbers behind this page: summary.csv and results.json. '
            f'Questions or orders: {CONTACT}</footer>']
    return page("Climate risk screen: portfolio summary", "".join(body))


def build(out_dir):
    with open(os.path.join(out_dir, "results.json"), encoding="utf-8") as fh:
        results = json.load(fh)
    for name in os.listdir(out_dir):            # drop reports left from an earlier run with other sites
        if re.fullmatch(r"site-\d+-.*\.html", name):
            os.remove(os.path.join(out_dir, name))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(index_page(results))
    for s in results["sites"]:
        with open(os.path.join(out_dir, site_file(s)), "w", encoding="utf-8") as fh:
            fh.write(site_page(s, results["meta"]))
    return len(results["sites"]) + 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 report.py <folder with results.json>")
    print("wrote", build(sys.argv[1]), "pages")
