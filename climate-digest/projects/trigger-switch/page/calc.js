// The arithmetic of the page. Same rules as ../switch.py; tests/test_page.py checks that both give the same numbers.
const Calc = (() => {
  const A = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_';
  const at = new Map([...A].map((c, i) => [c, i]));
  // two characters per month -> whole millimetres
  const decode = s => Array.from({length: s.length / 2}, (_, i) => at.get(s[2 * i]) * 64 + at.get(s[2 * i + 1]));
  const sum = v => v.reduce((a, b) => a + b, 0), mean = v => sum(v) / v.length;
  const kth = (v, k) => [...v].sort((a, b) => a - b)[k - 1];

  // Season totals. first = [year, month] of the first value. The year of a season is the one in which it starts.
  function seasons(v, first, a, b, from, to) {
    const len = (b - a + 12) % 12 + 1, years = [], out = [];
    for (let y = from; y <= to; y++) {
      const i = (y - first[0]) * 12 + a - first[1];
      if (i < 0 || i + len > v.length) continue;
      years.push(y);
      out.push(sum(v.slice(i, i + len)));
    }
    return {years, out};
  }

  // old level from version 2, how often it fires on version 3, and the new level. n = "once in n seasons"
  function check(v2, v3, first, a, b, from, to, n) {
    const o = seasons(v2, first, a, b, from, to), w = seasons(v3, first, a, b, from, to);
    const N = o.years.length, old = kth(o.out, Math.max(1, Math.floor(N / n + .5))), m = mean(o.out);
    const k = o.out.filter(x => x <= old).length;                 // how often the old level fired on version 2 (more when seasons tie)
    return {years: o.years, a: o.out, b: w.out, seasons: N, k, old, neu: kth(w.out, k), fires: w.out.filter(x => x <= old).length, mean: m, usable: m >= 50};
  }

  // the same for a level that the reader types in
  function level(r, L) {
    const planned = r.a.filter(x => x <= L).length;
    return {level: L, planned, fires: r.b.filter(x => x <= L).length, neu: planned ? kth(r.b, planned) : null};
  }

  // how firm is a level: middle 80% when the seasons are drawn again at random (fixed seed, so it does not jump)
  function range(v, k, draws = 1000) {
    let s = 20261227;
    const rnd = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const q = Array.from({length: draws}, () => kth(v.map(() => v[Math.floor(rnd() * v.length)]), k)).sort((a, b) => a - b);
    return [q[Math.floor(draws * .1)], q[Math.floor(draws * .9)]];
  }
  return {decode, seasons, check, level, range, mean, kth};
})();
if (typeof module !== 'undefined') module.exports = Calc;
