import datetime as dt, importlib.util, json, os, pytest
HERE = os.path.dirname(os.path.abspath(__file__)); UTC = dt.timezone.utc; T0, T1 = dt.datetime(2026, 12, 27, 12, tzinfo=UTC), dt.datetime(2027, 2, 1, tzinfo=UTC)

@pytest.fixture
def s(tmp_path):
    m = importlib.util.module_from_spec(sp := importlib.util.spec_from_file_location("seal", HERE + "/../seal.py")); sp.loader.exec_module(m); m.REG, m.ROOT = str(tmp_path / "r.json"), str(tmp_path)
    for n in "ab": (tmp_path / f"{n}.csv").write_text(f"{n},1\n")
    for n in "ab": m.add(entry(n), T0)
    return m
def entry(n, **k): return {"id": n, "title": n, "files": [f"{n}.csv"], "forecast": "1", "baseline": "0", "rule": "nearer", "score_after": "2027-01-15"} | k
def edit(s, f): r = json.load(open(s.REG)); f(r); json.dump(r, open(s.REG, "w"))

def test_clean(s): assert s.check() == [] and len(s.load()) == 2
def test_changed_file(s): open(s.ROOT + "/sealed/a/a.csv", "a").write("x"); assert "a.csv was changed" in s.check()[0]
def test_original_may_change(s): open(s.ROOT + "/a.csv", "a").write("x"); assert s.check() == []
def test_missing_file(s): os.remove(s.ROOT + "/sealed/b/b.csv"); assert "missing" in s.check()[0]
def test_changed_rule(s): edit(s, lambda r: r[0].update(rule="further")); assert "was changed after sealing" in s.check()[0]
def test_changed_date(s): edit(s, lambda r: r[1].update(sealed_utc="2026-01-01 00:00")); assert s.check()
def test_removed_entry(s): edit(s, lambda r: r.pop(0)); assert "removed" in s.check()[0]
def test_resealed_entry_breaks_next(s):
    def f(r): r[0]["rule"] = "further"; r[0]["seal"] = s.chain(r[0])
    edit(s, f); assert any("b: an entry before it" in x for x in s.check())
def test_no_second_seal(s):
    with pytest.raises(SystemExit): s.add(entry("a"), T0)
def test_too_late(s):
    with pytest.raises(SystemExit): s.add(entry("c", files=["a.csv"], score_after="2026-12-27"), T0)
def test_needs_a_rule(s):
    with pytest.raises(SystemExit): s.add(entry("c", files=["a.csv"], rule=""), T0)
def test_score_waits_and_is_final(s):
    with pytest.raises(SystemExit): s.score("a", {"text": "won"}, T0)
    s.score("a", {"text": "lost"}, T1); assert s.check() == []
    with pytest.raises(SystemExit): s.score("a", {"text": "won"}, T1)
def test_no_score_on_a_broken_register(s):
    open(s.ROOT + "/sealed/a/a.csv", "a").write("x")
    with pytest.raises(SystemExit): s.score("a", {"text": "won"}, T1)
