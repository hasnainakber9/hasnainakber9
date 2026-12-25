"""The check for the simple version: the places of a flood swap positions, so neighbours mean nothing. Run on 25 December 2026, after a reader asked for it.

python3 simple_swapped.py [number of swaps, 5] -> out/simple_swapped.json. The gain without a swap is worked out again first and has to be the one in out/simple.json."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from run import km, load
from simple import order


def play(a):
    flood, n, h, p, swap = a
    if swap:
        p = np.random.default_rng(swap).permutation(p)
    N, z = len(n), np.log1p(h / n * 1000)
    total = int(np.ceil(.2 * N))
    tens = np.diff(np.unique(np.r_[0, np.round(np.linspace(0, total, 11)).astype(int)]))
    got = lambda s: h[s].sum() / h.sum()  # noqa: E731
    return {"flood": flood, "swap": swap, "people": got(np.argsort(-n, kind="stable")[:total]), "ten rounds": got(order(n, z, km(p, p), tens))}


if __name__ == "__main__":
    a, K = load(), int(sys.argv[1]) if len(sys.argv) > 1 else 5
    F = [(f, g.people.to_numpy(float), g.homes_damaged.to_numpy(float), g[["lon", "lat"]].to_numpy()) for f, g in a.groupby("flood")]
    with ProcessPoolExecutor(3) as ex:
        d = pd.DataFrame(ex.map(play, [f + (s,) for s in range(K + 1) for f in F], chunksize=4))
    d["storm"], d["gain"] = d.flood.map(a.groupby("flood").storm.first()), d["ten rounds"] - d.people
    rng = np.random.default_rng(1)

    def ci(x):
        g = x.groupby("storm").gain.agg(["sum", "size"]).to_numpy()
        s = g[rng.integers(0, len(g), (4000, len(g)))].sum(1)
        w = s[:, 0] / s[:, 1]
        return [round(100 * q, 1) for q in (x.gain.mean(), np.quantile(w, .025), np.quantile(w, .975))]
    s = d[d.swap > 0]
    res = {"floods": len(F), "gain with the true positions": ci(d[d.swap == 0]), "gain with swapped positions, mean of all swaps": ci(s.groupby(["flood", "storm"], as_index=False).gain.mean()), "each swap": {int(k): ci(x) for k, x in s.groupby("swap")}}
    assert res["gain with the true positions"][0] == json.load(open("out/simple.json"))["minus people"]["ten rounds"][0]
    json.dump(res, open("out/simple_swapped.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
