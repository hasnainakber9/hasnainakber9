"""A register of forecasts that cannot be changed quietly afterwards.
python3 seal.py add entry.json      seal a forecast: copies its files to sealed/, stores their SHA-256 and the time, and chains it to the entry before
python3 seal.py check               are all sealed files unchanged, and is the chain whole?
python3 seal.py score ID score.json add the result (once; the forecast itself is never touched)
python3 seal.py table               write the table in README.md
A changed file, a removed entry or a changed rule breaks a hash. No other packages needed."""
import datetime as dt, hashlib, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REG = os.environ.get("REGISTER", HERE + "/register.json"); ROOT = os.path.dirname(HERE)
NEED = ["id", "title", "files", "forecast", "baseline", "rule", "score_after"]; SEALED = NEED + ["sealed_utc", "note", "hashes", "previous"]

def at(f): return os.path.join(os.path.dirname(REG), f)
def sha(f): return hashlib.sha256(open(at(f), "rb").read()).hexdigest()
def chain(e): return hashlib.sha256(json.dumps({k: e.get(k) for k in SEALED}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def load(): return json.load(open(REG)) if os.path.exists(REG) else []
def save(r): json.dump(r, open(REG, "w"), indent=1, ensure_ascii=False)

def add(e, now=None):
    r = load(); miss = [k for k in NEED if not e.get(k)]; now = now or dt.datetime.now(dt.timezone.utc)
    if miss: raise SystemExit(f"missing: {', '.join(miss)}")
    if any(x["id"] == e["id"] for x in r): raise SystemExit(f"{e['id']} is already sealed. Give a new forecast a new id.")
    if e["score_after"] <= now.date().isoformat(): raise SystemExit("the result is already due: too late to seal")
    d = os.path.join(os.path.dirname(REG), "sealed", e["id"]); os.makedirs(d, exist_ok=True)          # own copies: the originals are rewritten at every rerun
    copies = [shutil.copy(os.path.join(ROOT, f), d) for f in e["files"]]; e = e | {"files": [os.path.relpath(c, os.path.dirname(REG)) for c in copies]}
    e = {k: e.get(k) for k in NEED + ["note"]} | {"sealed_utc": now.strftime("%Y-%m-%d %H:%M"), "hashes": {f: sha(f) for f in e["files"]}, "previous": r[-1]["seal"] if r else None}
    e["seal"] = chain(e); save(r + [e]); return e

def check():
    bad, prev = [], None
    for e in load():
        if e["previous"] != prev: bad.append(f"{e['id']}: an entry before it was changed or removed")
        if chain(e) != e["seal"]: bad.append(f"{e['id']}: its text, rule or date was changed after sealing")
        for f, h in e["hashes"].items():
            if not os.path.exists(at(f)): bad.append(f"{e['id']}: {f} is missing")
            elif sha(f) != h: bad.append(f"{e['id']}: {f} was changed after sealing")
        prev = e["seal"]
    return bad

def score(i, s, now=None):
    r = load(); e = next((x for x in r if x["id"] == i), None); today = (now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    if not e: raise SystemExit(f"no forecast {i}")
    if e.get("score"): raise SystemExit(f"{i} already has a score. Old scores stay.")
    if today < e["score_after"]: raise SystemExit(f"{i} can be scored from {e['score_after']}")
    if check(): raise SystemExit("the register is broken, see: python3 seal.py check")
    e["score"] = s | {"scored": today}; save(r)

def table():
    p = HERE + "/README.md"; t = open(p).read(); a, b = "<!-- table -->", "<!-- end -->"
    rows = ["| Forecast | What it says | Compared with | Score from | Result |", "|---|---|---|---|---|"] + [f"| **{e['title']}**<br>sealed {e['sealed_utc']} UTC, `{e['seal'][:12]}` | {e['forecast']} | {e['baseline']} | {e['score_after']} | {(e.get('score') or {}).get('text', 'open')} |" for e in load()]
    open(p, "w").write(t[:t.index(a) + len(a)] + "\n" + "\n".join(rows) + "\n" + t[t.index(b):])

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "check"
    if c == "add": e = add(json.load(open(sys.argv[2]))); print("sealed", e["id"], e["seal"])
    elif c == "score": score(sys.argv[2], json.load(open(sys.argv[3]))); print("scored")
    elif c == "table": table()
    else: bad = check(); print("\n".join(bad) if bad else f"{len(load())} forecasts, nothing changed"); sys.exit(bool(bad))
