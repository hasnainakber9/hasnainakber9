// Where should the next visits go? The simple version of ../simple.py, in plain JavaScript.
// next(places, count) -> indexes of the next places. places: [{lat, lon, people, homes}], homes: number once visited, null before, "no" if it could not be reached.
const Engine = (() => {
  const START = [0.85, 28, 0.22], MEAN = 2.5, SHIFT = 4, R = Math.PI / 180;
  const km = (a, b) => { const x = Math.sin((a.lat - b.lat) * R / 2), y = Math.sin((a.lon - b.lon) * R / 2); return 12742 * Math.asin(Math.sqrt(Math.min(1, x * x + Math.cos(a.lat * R) * Math.cos(b.lat * R) * y * y))); };
  function chol(A, n) { // lower triangle, in place, row by row
    for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) {
      let s = A[i * n + j]; for (let k = 0; k < j; k++) s -= A[i * n + k] * A[j * n + k];
      if (i === j) { if (s <= 0) return false; A[i * n + i] = Math.sqrt(s); } else A[i * n + j] = s / A[j * n + j];
    }
    return true;
  }
  const down = (L, n, b) => { for (let i = 0; i < n; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= L[i * n + k] * b[k]; b[i] = s / L[i * n + i]; } return b; };
  const up = (L, n, b) => { for (let i = n - 1; i >= 0; i--) { let s = b[i]; for (let k = i + 1; k < n; k++) s -= L[k * n + i] * b[k]; b[i] = s / L[i * n + i]; } return b; };
  function cov(D, n, t) { const A = new Float64Array(n * n); for (let i = 0; i < n * n; i++) A[i] = SHIFT + t[0] * Math.exp(-D[i] / t[1]); for (let i = 0; i < n; i++) A[i * n + i] += t[2]; return A; }
  function simplex(f, x0) { // Nelder-Mead, 80 steps
    let S = [x0, ...x0.map((_, i) => x0.map((v, j) => j === i ? v + 0.3 : v))].map(x => ({ x, f: f(x) })); const n = x0.length;
    for (let it = 0; it < 80; it++) {
      S.sort((a, b) => a.f - b.f); if (S[n].f - S[0].f < 0.05) break;
      const c = x0.map((_, j) => S.slice(0, n).reduce((s, p) => s + p.x[j], 0) / n), at = k => { const x = c.map((v, j) => v + k * (S[n].x[j] - v)); return { x, f: f(x) }; };
      let r = at(-1); if (r.f < S[0].f) { const e = at(-2); S[n] = e.f < r.f ? e : r; } else if (r.f < S[n - 1].f) S[n] = r;
      else { const k = at(r.f < S[n].f ? -0.5 : 0.5); if (k.f < Math.min(r.f, S[n].f)) S[n] = k; else S = S.map((p, i) => { if (!i) return p; const x = p.x.map((v, j) => (v + S[0].x[j]) / 2); return { x, f: f(x) }; }); }
    }
    return S.sort((a, b) => a.f - b.f)[0].x;
  }
  function settings(P, r) {
    let I = r.map((_, i) => i); if (I.length > 150) { let s = 7; const u = () => (s = s * 16807 % 2147483647) / 2147483647; for (let i = I.length - 1; i > 0; i--) { const j = Math.floor(u() * (i + 1)); [I[i], I[j]] = [I[j], I[i]]; } I = I.slice(0, 150); }
    const n = I.length, D = new Float64Array(n * n); for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) D[i * n + j] = D[j * n + i] = km(P[I[i]], P[I[j]]);
    const f = x => { const t = x.map(Math.exp), A = cov(D, n, t); if (!chol(A, n)) return 1e9; const b = down(A, n, Float64Array.from(I, i => r[i])); let v = 0; for (let i = 0; i < n; i++) v += b[i] * b[i] / 2 + Math.log(A[i * n + i]); return x.reduce((s, q, j) => s + (q - Math.log(START[j])) ** 2 / 0.98, v); };
    return simplex(f, START.map(Math.log)).map(Math.exp);
  }
  // expected damaged homes for every place, from what was seen so far
  function expect(places) {
    const V = places.filter(p => typeof p.homes === "number" && p.people > 0); if (!V.length) return { score: places.map(p => p.people), t: START, first: true };
    const n = V.length, r = V.map(p => Math.log1p(p.homes / p.people * 1000) - MEAN), t = settings(V, r), D = new Float64Array(n * n);
    for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) D[i * n + j] = D[j * n + i] = km(V[i], V[j]);
    const A = cov(D, n, t); chol(A, n); const w = up(A, n, down(A, n, Float64Array.from(r)));
    const score = places.map(p => {
      if (p.homes !== null) return -1; const k = Float64Array.from(V, v => SHIFT + t[0] * Math.exp(-km(v, p) / t[1])); let m = MEAN; for (let i = 0; i < n; i++) m += k[i] * w[i];
      const b = down(A, n, k); let v = SHIFT + t[0]; for (let i = 0; i < n; i++) v -= b[i] * b[i];
      return Math.max(0, Math.exp(m + (Math.max(0, v) + t[2]) / 2) - 1) * p.people + p.people * 1e-6;
    });
    return { score, t, first: false };
  }
  function next(places, count) { const e = expect(places); return { ...e, order: places.map((p, i) => i).filter(i => places[i].homes === null && places[i].people > 0).sort((a, b) => e.score[b] - e.score[a]).slice(0, count) }; }
  return { next, km };
})();
if (typeof module !== "undefined") module.exports = Engine;
