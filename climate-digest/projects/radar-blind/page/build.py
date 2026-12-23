"""Fill template.html. python3 page/build.py SCENES -> page/index.html"""
import json
import sys

raw = open("page/data.json").read()
w = json.loads(raw)["world"]
pct = lambda v: f"{100 * v:.0f}%"  # noqa: E731
fill = dict(world=pct(w["hidden_where_people_live"]), flood=pct(w["hidden_in_flood_zone"]), covered=pct(w["people_covered"] / w["people"]), n_c="18", scenes=f"{int(sys.argv[1]):,}")
html = open("page/template.html").read()
for k, v in fill.items():
    html = html.replace("{{" + k + "}}", v)
html = html.replace("{{DATA}}", raw.replace("</", "<\\/"))
assert "{{" not in html.split('<script id="data"')[0]
open("page/index.html", "w").write(html)
print(fill, f"{len(html) / 1e6:.1f} MB")
