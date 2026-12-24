"""Writes page/index.html from the result files (no network, one file)."""
import json, os
import pandas as pd
import analyse as A
H = A.HERE; d = A.table("houses_damaged"); d = d[d.province.isin(A.MAIN)]; R = pd.read_csv(os.path.join(H, "out", "results.csv")); R = R[R.measure == "houses_damaged"].set_index("trigger"); P = pd.read_csv(os.path.join(H, "out", "practical.csv")).set_index("check"); S = pd.read_csv(os.path.join(H, "out", "stress.csv")).set_index("check")
rows = {}
for t in A.TRIG:
    rows[t] = {}
    for p, g in d.groupby("province"):
        n = A.n_pay(len(g)); pay, bad = set(g.nlargest(n, t).year), set(g.nlargest(n, "loss_rate").year); rows[t][p] = {int(y): ("hit" if y in pay and y in bad else "miss" if y in bad else "extra" if y in pay else "calm") for y in g.year}
loss = {p: {int(r.year): [int(r.loss), round(r.loss_rate, 2)] for r in g.itertuples()} for p, g in d.groupby("province")}
data = dict(rows=rows, loss=loss, order=A.MAIN, years=list(range(2008, 2026)), score={t: [round(100 * R.loc[t, k]) for k in ("loss_covered", "lo90", "hi90", "right_payouts")] for t in A.TRIG}, chance=round(100 * R.loc["water", "chance"]))
pc = lambda t, k, c="loss_covered": f"{100 * t.loc[k, c]:.0f}%"
early = [("28 August", "seen to 28 Aug"), ("14 September", "seen to 14 Sep"), ("30 September", "seen to 30 Sep"), ("31 October", "seen to 31 Oct (the planned trigger)")]
html = open(os.path.join(H, "page", "template.html")).read()
rep = {"__DATA__": json.dumps(data, separators=(",", ":")), "__EARLY__": "".join(f'<div class="bar"><span>{a}</span><i style="width:{100 * P.loc[k, "loss_covered"]:.0f}%"></i><b>{pc(P, k)}</b></div>' for a, k in early), "__STRESS__": "".join(f"<tr><td>{n}</td>" + "".join(f"<td>{100 * S.loc[k, t + '_covered']:.0f}%</td>" for t in ("water", "rain", "runoff")) + f"<td>{100 * S.loc[k, 'chance']:.0f}%</td></tr>" for n, k in (("As planned", "as planned"), ("Without 2010 and 2022", "without 2010 and 2022"), ("Without the four biggest years", "without 2010, 2011, 2022 and 2025"), ("Without shaky loss figures", "without weak rows (2008, 2009, 2012 Bal., 2015 KP)"), ("Paying one year in five", "line set to pay 1 year in 5.0"), ("Gilgit-Baltistan and Azad Kashmir", "Gilgit-Baltistan and Azad Kashmir"))), "__AQUA__": pc(P, "aqua")}
for k, v in rep.items(): html = html.replace(k, v)
open(os.path.join(H, "page", "index.html"), "w").write(html); print(len(html) // 1000, "KB")
