"""Endless dive into a dragon's eye. Every pupil holds the next complete eye: scaled lids open, the slit narrows, then
gapes, and the camera falls through it into the next one.

Construction: one eye (scales, lids, wet margin, iris relief + strands, cornea) built in unit size around a limit point O.
Level j is that eye scaled about O by s = S0 * K**lam with lam = 2t - j, so one loop crosses two levels (the two colourings).
Everything about a level (scale, roll, lid opening, pupil, brightness) is a function of lam only: t = 1 is t = 0 relabelled.
Each level carries its own camera-space lights through light linking, so nothing ever shadows the levels behind it."""
import math
import numpy as np
import bpy
import kit
from mathutils import Matrix, Vector

META = dict(stills=('Blue and violet dragon eye with slit pupil framed by crimson reptile scales, macro', 'Yellow and orange dragon eye with slit pupil framed by green reptile scales, macro'),
    title="Endless zoom into a dragon eye, each slit pupil opening onto another scaled reptile eye, seamless loop, 3D render",
    keywords="dragon eye, infinite zoom, reptile eye, seamless loop, animation, 3d render, surreal, slit pupil, eye, iris, "
             "scales, macro, close up, hypnotic, dragon, fantasy, creature, monster, tunnel, fractal, droste effect, recursive, "
             "infinity, eyelid opening, gold, emerald, crimson, violet, turquoise, vj loop, trippy, psychedelic, mythical, "
             "snake eye, lizard, crocodile eye, pupil dilation, vision, looking, mystery, dark, magic, background, abstract, "
             "motion graphics, cgi, visual effects",
)

K = 5.0            # scale ratio between nested eyes
D = 4.0            # camera distance to the limit point
S0 = 0.150 * D     # scale of the "hero" eye (lam = 0): iris about 80 % of the frame height
C = 0.55           # iris plane in front of O, unit eye
RI = 1.30          # iris radius
ROLL = math.radians(-26.0)   # twist per level
NSLOT = 8
ss = kit.smoothstep

# ------------------------------------------------------------------------------------------------ curves of lam
def bump(x, c, w): return math.exp(-((x - c) / w) ** 2)
def sst(a, b, x): x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def openness(l):
    """Closed far away, snaps open with an overshoot, settles; a half blink before the dive."""
    o = 0.03 + 0.97 * sst(-1.32, -0.80, l)
    return o + 0.10 * bump(l, -0.72, 0.09) - 0.42 * bump(l, -0.34, 0.12) + 0.08 * sst(0.0, 0.5, l)
def pupil(l):
    """(half width, half height) of the slit."""
    w = 0.30 - 0.185 * sst(-0.85, -0.45, l) + 0.05 * bump(l, -0.28, 0.07) - 0.03 * bump(l, -0.12, 0.08)
    d = sst(-0.10, 0.52, l)
    return w + (0.80 - w) * d ** 1.15, 0.80 + 0.06 * d
def bright(l): return sst(-2.15, -0.75, l) ** 1.5 * (1 - 0.86 * sst(0.16, 0.60, l))

# ------------------------------------------------------------------------------------------------ the fixed face of one eye
AX, AZ = 1.08, 0.94
def face(x, z):
    """How far the skin stands toward the camera (unit eye) at (x, z)."""
    r = np.hypot(x / AX, z / AZ); th = np.arctan2(z, x)
    dome = 0.62 + 0.30 * (1 - (np.hypot(x, z) / 1.5) ** 2)
    up = 0.5 + 0.5 * np.sin(th)
    fun = 0.50 + 0.36 * np.maximum(r - 1.2, 0) + (0.12 + 0.26 * up ** 1.5) * np.exp(-((r - 2.0) / 0.30) ** 2) - 0.10 * np.exp(-((r - 1.55) / 0.13) ** 2)
    fun = fun + 0.12 * np.exp(-((r - 3.0) / 0.45) ** 2) * (0.5 + 0.5 * np.cos(3 * th + 0.6))
    return -kit.smin(-dome, -fun, 0.12)
def margin(ph, o):
    c, s = np.cos(ph), np.sin(ph); a = np.abs(s) ** 1.22
    x = 1.33 * c
    zo = np.where(s > 0, 0.86 * a * (1 + 0.16 * c), -0.90 * a * (1 - 0.10 * c)) + 0.07 * c
    zc = -0.16 * (1 - c * c) + 0.07 * c
    return x, zc + np.asarray(o) * (zo - zc)
RFIX = 1.95
def skin_xz(ph, r, o):
    """Material point (angle, rest radius) -> (x, z) for lid opening o; fixed beyond RFIX."""
    mx, mz = margin(ph, o); w = np.clip((r - 1.0) / (RFIX - 1.0), 0, 1); q = np.maximum(r, RFIX)
    ex, ez = AX * np.cos(ph) * q, AZ * np.sin(ph) * q
    return mx + (ex - mx) * w, mz + (ez - mz) * w
def skin_pt(ph, r, o, lift=0.0):
    x, z = skin_xz(ph, r, o); return np.stack([x, -(face(x, z) + lift), z], -1)

# ------------------------------------------------------------------------------------------------ mesh helpers
def new_mesh(name, V, Q, mat, link=True):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); Q = np.asarray(Q, np.int32)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(Q.size); me.loops.foreach_set("vertex_index", Q.ravel())
    me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", np.arange(len(Q), dtype=np.int32) * Q.shape[1])
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.materials.append(mat); return me
def grid_faces(n, m, wrap_n=True, base=0, flip=False):
    i = np.arange(n if wrap_n else n - 1)[:, None]; j = np.arange(m - 1)[None]
    a = i * m + j; b = ((i + 1) % n) * m + j
    q = np.stack([a, b, b + 1, a + 1], -1).reshape(-1, 4) + base
    return q[:, ::-1] if flip else q
class _O:   # kit.set_colour wants an object
    def __init__(s, me): s.data = me
def colour(me, c, name="col"): kit.set_colour(_O(me), np.asarray(c), name)
def attr(me, v, name): kit.set_attr(_O(me), v, name)
def cyl(ph, r, R, k): return np.stack([np.cos(ph) * R, np.sin(ph) * R, r * k], -1).reshape(-1, 3)

# ------------------------------------------------------------------------------------------------ scales
def scale_template(nx=13, ny=15):
    """(a, q, granule height, plate height, e, keel, faces) of one scale; q runs from its root to its free tip."""
    p, q = np.meshgrid(np.sin(np.linspace(-1, 1, nx) * math.pi / 2) * 0.35 + np.linspace(-1, 1, nx) * 0.65, np.linspace(-1, 1, ny), indexing="ij")
    wid = np.where(q > 0, (1 - np.clip(q, 0, 1) ** 2.3) ** 0.62, (1 - np.abs(np.clip(q, -1, 0)) ** 5) ** 0.5)
    e = np.maximum(np.abs(p), np.abs(q)); a = p * np.maximum(wid, 0.03)
    slope = 0.30 * (q + 0.6) / 1.6 - 0.30 * (e > 0.99)
    keel = np.exp(-np.abs(a / 0.12) ** 1.5) * ss(-0.9, 0.2, q) * (1 - ss(0.75, 1.0, q))
    h1 = 0.28 * (1 - e ** 6) ** 0.5 * (0.50 + 0.50 * (1 - a ** 2)) + 0.06 * keel + slope
    h2 = 0.115 * (1 - e ** 9) ** 0.5 * (0.70 + 0.30 * (1 - np.abs(a) ** 1.4)) + 0.17 * keel + slope * 1.12
    return a.ravel(), q.ravel(), h1.ravel(), h2.ravel(), e.ravel(), keel.ravel(), grid_faces(nx, ny, wrap_n=False)

def lattice(rng):
    N = 54; st = 0.074; rows = []
    r = 1.075; k = 0
    while r < 6.6:
        ph = (np.arange(N) + 0.5 * (k % 2)) / N * 2 * math.pi
        rows.append(np.stack([ph, np.full(N, r), np.full(N, k)], 1)); r *= math.exp(st); k += 1
    L = np.concatenate(rows)
    ph, r = L[:, 0], L[:, 1]; far = ss(1.25, 1.9, r)
    n1 = kit.vnoise(cyl(ph, np.log(r), 1.6, 3), 1.0, 5); n2 = kit.vnoise(cyl(ph, np.log(r), 1.6, 3), 1.0, 6)
    L[:, 0] += far * ((n1 - 0.5) * 0.20 + rng.normal(size=len(r)) * 0.006); L[:, 1] *= np.exp(far * ((n2 - 0.5) * 0.16 + rng.normal(size=len(r)) * 0.006))
    size = np.pi / N * (1 + rng.normal(size=len(r)) * 0.05)
    return L, size, st

def scales_at(L, size, st, T, o, horn):
    """All scale vertices (n * nt, 3) for lid opening o."""
    a, q, h1, h2, e, keel, _ = T; n = len(L); fl = ss(1.35, 2.0, L[:, 1])[:, None]; h = h1[None] * (1 - fl) + h2[None] * fl
    ph = L[:, 0:1] + a[None] * size[:, None] * 1.16
    r = L[:, 1:2] * np.exp(q[None] * st * (0.98 + 0.25 * horn[:, None]))
    P = skin_pt(ph, r, o)
    c0 = skin_pt(L[:, 0], L[:, 1], o); du = skin_pt(L[:, 0] + 0.02, L[:, 1], o) - c0; dv = skin_pt(L[:, 0], L[:, 1] * 1.03, o) - c0
    N = np.cross(du, dv); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; N *= np.sign(-N[:, 1:2] + 1e-9)
    sz = L[:, 1] * size
    H = h * sz[:, None]
    spike = np.exp(-(a / 0.42) ** 2)[None] * np.clip((q[None] + 0.7) / 1.5, 0, 1) ** 1.8 * horn[:, None] * sz[:, None] * 2.3
    out = np.stack([np.cos(L[:, 0]), np.zeros(n), np.sin(L[:, 0])], 1)
    return (P + N[:, None] * (H + spike * 0.8)[..., None] + out[:, None] * (spike * 0.75)[..., None]).reshape(-1, 3)

PAL = [dict(skin=((0.002, 0.035, 0.040), (0.004, 0.170, 0.105), (0.020, 0.50, 0.16)), edge=(0.95, 0.52, 0.12), rim=(0.05, 0.02, 0.012), wet=(0.07, 0.035, 0.012),
            iris=((0.60, 0.03, 0.005), (1.0, 0.26, 0.005), (1.0, 0.62, 0.03), (0.22, 0.50, 0.03), (0.003, 0.09, 0.06)), strand=((1.0, 0.45, 0.04), (0.55, 0.62, 0.05)), fleck=(1.0, 0.52, 0.08),
            key=(1.0, 0.90, 0.76), rimL=(0.15, 0.75, 1.0), kick=(1.0, 0.45, 0.12)),
       dict(skin=((0.030, 0.003, 0.012), (0.20, 0.010, 0.030), (0.55, 0.040, 0.050)), edge=(1.0, 0.36, 0.16), rim=(0.03, 0.008, 0.02), wet=(0.10, 0.012, 0.03),
            iris=((0.01, 0.05, 0.60), (0.00, 0.35, 1.0), (0.05, 0.90, 0.85), (0.30, 0.05, 0.95), (0.10, 0.003, 0.20)), strand=((0.10, 0.75, 1.0), (0.40, 0.12, 1.0)), fleck=(1.0, 0.60, 0.14),
            key=(1.0, 0.92, 0.84), rimL=(0.75, 0.25, 1.0), kick=(1.0, 0.25, 0.25))]

def scale_uv(L, T, rng):
    n = len(L); nt = len(T[0]); return np.stack([np.tile(T[0], n), np.tile(T[1], n), np.repeat(rng.random(n) * 40, nt)], 1)
def vec_attr(me, v, name): a = me.attributes.new(name, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(v, np.float32).ravel())
def scale_colours(L, T, pal, rng, horn):
    a, q, _, _, e, keel, _ = T; n = len(L); r = L[:, 1]; ph = L[:, 0]
    blot = kit.vnoise(cyl(ph, np.log(r), 1.4, 2.2), 1.3, 9); tone = np.clip(ss(0.3, 0.7, blot) * 0.8 + rng.random(n) * 0.35, 0, 1)
    s0, s1, s2 = pal["skin"]
    base = kit.mix(kit.mix(np.tile(s0, (n, 1)), s1, np.clip(tone * 1.6, 0, 1)), s2, np.clip(tone * 1.5 - 0.6, 0, 1))
    ring = np.exp(-((r - 1.10) / 0.06) ** 2) * 0.35
    base = kit.mix(base, pal["edge"], np.clip(ring, 0, 0.8))
    vig = (1 - 0.88 * ss(1.4, 3.7, r)) * 0.70       # dark, but still coloured, toward the rim of the tunnel
    c = np.repeat(base[:, None], len(a), 1)
    hb = (horn[:, None] * ss(-0.2, 1.0, q)[None])[..., None]; c = c * (1 - 0.75 * np.clip(horn, 0, 1)[:, None, None]) * (1 - hb) + np.asarray(pal['edge']) * hb * 0.55
    ed = (np.exp(-((e - 0.90) / 0.07) ** 2) * ss(-0.6, 0.4, q) * 0.60 + keel * 0.26)[None, :, None]
    c = c * (1 - ed) + np.asarray(pal["edge"]) * ed * 0.9
    c = c * (0.35 + 0.65 * ss(-1, 0.1, q))[None, :, None] * np.where(e > 0.99, 0.15, 1)[None, :, None]
    return (c * vig[:, None, None]).reshape(-1, 3)

# ------------------------------------------------------------------------------------------------ iris
def lens_edge(ph, w, h):
    """Slit outline by angle parameter: pointed at top and bottom when narrow, rounder when wide."""
    rnd = min(1, max(0, (w - 0.12) / 0.62)); p = 1.75 - 0.75 * rnd; c, s = np.cos(ph), np.sin(ph)
    return w * np.sign(c) * np.abs(c) ** p, h * s
NPH, NU, NLIP = 1200, 120, 8
ROWS = ((0.46, 24, 0.15), (0.66, 31, 0.12), (0.18, 22, 0.075), (0.83, 37, 0.07))      # crypt rows: radius, count, half length
rid = lambda n: 1 - np.abs(2 * n - 1)
def crypts(seed):
    rng = np.random.default_rng(seed); out = []
    for row, (uc, nc, lu) in enumerate(ROWS):
        cen = np.sort(((np.arange(nc) + 0.5 * (row % 2) + rng.normal(size=nc) * 0.20) / nc * 2 * math.pi) % (2 * math.pi)); sz = rng.uniform(0.0, 1.0, nc) ** 1.3 * 0.85 + 0.15
        out.append((cen, uc + rng.normal(size=nc) * 0.045, sz * 0.31 * 2 * math.pi / nc, lu * np.sqrt(sz)))
    return out
def part(ph, u, CR, fibre=False):
    """Fibres part around the crypts: returns the moved angle, how deep inside a crypt the point was, and how close to a rim."""
    ph = ph % (2 * math.pi); move = np.zeros_like(ph); ins = np.zeros_like(ph); rim = np.zeros_like(ph)
    for cen, cu, hw, hl in CR:
        i = np.searchsorted(cen, ph) % len(cen)
        for j in (i, i - 1):
            d = np.angle(np.exp(1j * (ph - cen[j]))) / hw[j]
            if fibre:   # a fibre passes a crypt on one side only: the side it is on at the crypt's middle
                k = np.clip(np.round((cu[j] - u[:, :1]) / (u[:, -1:] - u[:, :1]) * (u.shape[1] - 1)).astype(int), 0, u.shape[1] - 1); row = np.arange(len(u))[:, None]
                side = np.sign(np.angle(np.exp(1j * (ph[row, k] - cen[j]))) + 1e-9); d = side * np.maximum(d * side, 0.0) + side * 1e-6
            g = np.sqrt(np.clip(1 - ((u - cu[j]) / hl[j]) ** 2, 0, 1)); t = np.minimum(np.abs(d), 2.2); nd = g + t * (2.2 - g) / 2.2
            move += np.where(np.abs(d) < 2.2, np.sign(d) * (nd - t) * hw[j], 0); ins = np.maximum(ins, 1 - ss(0.55, 1.05, np.abs(d) + 1 - g)); rim = np.maximum(rim, g * np.exp(-((nd - 1) / 0.35) ** 2) * (np.abs(d) < 2.2))
    return ph + move, ins, rim
def coll_at(f, seed): return 0.31 + 0.030 * np.sin(f * 9 + 1) + 0.05 * (kit.vnoise(cyl(f, 0 * f, 3, 0), 2.0, seed + 7) - 0.5)
def bed(v): return C - 0.17 * (1 - v) ** 1.4 - 0.05 * ss(0.92, 1.0, v)              # deeper toward the pupil
STOPS = np.array([0, 0.22, 0.40, 0.66, 0.92])
def ramp(vv, P): return np.stack([np.interp(vv, STOPS, [p[k] for p in P]) for k in range(3)], -1)
def iris_fields(seed, pal, preview):
    """The dark floor of the iris: low relief that the fibres (strand_fields) lie on."""
    nph, nu = (800, 80) if preview else (NPH, NU); CR = crypts(seed)
    ph = np.arange(nph) / nph * 2 * math.pi; u = np.linspace(0, 1, nu); PH, U = np.meshgrid(ph, u, indexing="ij"); f = PH.ravel(); v = U.ravel()
    R = 9.0; n2 = kit.vnoise(cyl(f, v, R, 1.0), 5.0, seed + 3, 2); n3 = kit.vnoise(cyl(f, v, R, 14), 1.0, seed + 4, 3); fib = rid(n2) ** 1.6
    _, cry, _ = part(f, v, CR); colr = np.exp(-((v - coll_at(f, seed)) / 0.05) ** 2)
    rel = 0.018 * fib - 0.10 * cry + 0.040 * colr + 0.012 * n3 + 0.03 * ss(0.05, 0.0, v); fun = bed(v) - 0.012
    c = ramp(np.clip(v + (n3 - 0.5) * 0.22, 0, 1), pal["iris"]); c = c * (0.10 + 0.34 * fib)[:, None] * (1 - 0.35 * cry)[:, None]
    c = c * (1 - 0.90 * ss(0.86, 1.0, v))[:, None] * (0.10 + 0.90 * ss(0.0, 0.07, v))[:, None]
    # inner lip: rolls back into the hole
    k = np.arange(1, NLIP + 1)[::-1] / NLIP; lip_u = np.tile(-0.05 * np.sin(k * math.pi) + 0.05 * k, nph); lip_y = np.tile(0.17 * k ** 1.3, nph)
    U2 = np.concatenate([lip_u.reshape(nph, NLIP), U], 1); top = (fun + rel).reshape(nph, nu)
    F2 = np.concatenate([top[:, :1] - lip_y.reshape(nph, NLIP), top], 1)
    C2 = np.concatenate([np.tile(c.reshape(nph, nu, 3)[:, :1] * 0.12, (1, NLIP, 1)), c.reshape(nph, nu, 3)], 1)
    return dict(ph=ph, U=U2, F=F2, col=C2.reshape(-1, 3), met=np.zeros(U2.size), faces=grid_faces(nph, nu + NLIP), CR=CR)
def iris_lod(I, k):
    """The same relief on every k-th fibre and radius (still finer than a pixel at the size it is used)."""
    n, m = I["F"].shape; j = np.unique(np.r_[np.arange(0, m, k), m - 1]); C2 = I["col"].reshape(n, m, 3)[::k][:, j]
    return dict(ph=I["ph"][::k], U=I["U"][::k][:, j], F=I["F"][::k][:, j], col=C2.reshape(-1, 3), met=I["met"].reshape(n, m)[::k][:, j].ravel(), faces=grid_faces(len(I["ph"][::k]), len(j)))
def iris_pose(I, w, h):
    px, pz = lens_edge(I["ph"], w, h); ox, oz = RI * np.cos(I["ph"]), RI * np.sin(I["ph"]); U = I["U"]
    out = np.empty((*U.shape, 3), np.float32); out[..., 0] = px[:, None] + (ox - px)[:, None] * U; out[..., 2] = pz[:, None] + (oz - pz)[:, None] * U; out[..., 1] = -I["F"]
    return out
def strand_fields(seed, pal, CR, preview):
    """Several thousand fibres in three layers, combed from the pupil to the rim, parting around the crypts, plus gold flecks (short fat strands)."""
    rng = np.random.default_rng(seed + 50); m = 20; w = np.linspace(0, 1, m)[None]; out = []; R = 9.0; P = pal["iris"]
    def layer(n, u0, u1, r0, r1, lo_, hi_, kind):
        ph = (np.arange(n) + rng.random(n) * 0.9) / n * 2 * math.pi; ph = ph[:, None]; u = u0[:, None] + (u1 - u0)[:, None] * w; f = np.broadcast_to(ph, u.shape)
        flat = lambda a, k, sc, sd, oc=2: kit.vnoise(cyl(a.ravel(), u.ravel(), R, k), sc, sd, oc).reshape(u.shape)
        env = np.sin(np.clip(u, 0, 1) * math.pi) ** 0.7
        f = f + (flat(f, 7, 0.6, seed + 1) - 0.5) * 0.10 * env + (flat(f, 9, 1.7, seed + 2) - 0.5) * 0.032 * env          # neighbours sway together: bundles
        f = f + 0.0035 * env * np.sin(u * rng.uniform(16, 42, n)[:, None] + rng.random(n)[:, None] * 7)
        crimp = ss(0.40, 0.62, u) * (1 - ss(0.88, 1, u)); f = f + 0.0045 * crimp * np.sin(u * 95 + 9 * flat(f, 0, 0.9, seed + 8))
        f, ins, rim = part(f, u, CR, True); coll = coll_at(f.ravel(), seed).reshape(u.shape); colr = np.exp(-((u - coll) / 0.055) ** 2)
        hgt = lo_ + (hi_ - lo_) * rng.random(n)[:, None]
        F = bed(u) + hgt * np.sin(np.clip(w * 1.0, 0.0, 1) * math.pi) ** 0.35 + 0.052 * colr + 0.024 * rim - 0.035 * ins + 0.013 * crimp * np.sin(u * 52 + 5 * flat(f, 0, 0.5, seed + 9)) - 0.03 * ss(0.05, 0.0, u)
        vv = np.clip(u + (rng.random(n)[:, None] - 0.5) * 0.12 + (flat(f, 5, 0.9, seed + 5) - 0.5) * 0.34, 0, 1); c = ramp(vv, P)
        tone = rng.random(n)[:, None] ** 1.5; bundle = flat(f, 1.0, 2.4, seed + 6); br = (0.10 + 1.25 * tone) * (0.25 + 1.5 * ss(0.30, 0.72, bundle)) * (0.42 + 0.95 * np.exp(-((u - 0.27) / 0.26) ** 2))
        if kind: c = kit.mix(c.reshape(-1, 3), np.asarray(pal["strand"][0]) * 1.0, 0.45 * np.exp(-((u.ravel() - 0.36) / 0.2) ** 2)).reshape(c.shape); br = 0.35 + 0.65 * br
        c = c * (br * (1 + 0.5 * colr + 0.55 * rim) * (1 - 0.94 * ss(0.84, 0.99, u)) * (0.05 + 0.95 * ss(0.0, 0.10, u)))[..., None]
        rad = (r0 + (r1 - r0) * rng.random(n)[:, None] ** 2) * (0.35 + 0.65 * np.sin(np.linspace(0.05, 0.97, m) * math.pi)[None] ** 0.6) * (0.75 + 0.5 * u)
        out.append((f, u, F, np.clip(c, 0, 1.2), rad, np.zeros(u.shape)))
    q = 0.6 if preview else 1.0; n = int(2600 * q); layer(n, rng.uniform(0.0, 0.03, n), rng.uniform(0.90, 0.99, n), 0.0036 / q ** 0.5, 0.0062 / q ** 0.5, 0.000, 0.020, 0)
    n = int(1500 * q); a = rng.uniform(0.0, 0.42, n); layer(n, a, np.minimum(a + rng.uniform(0.30, 0.60, n), 0.97), 0.0036 / q ** 0.5, 0.0075 / q ** 0.5, 0.016, 0.040, 1)
    n = int(230 * q); a = rng.uniform(0.01, 0.34, n); layer(n, a, a + rng.uniform(0.34, 0.58, n), 0.0070, 0.0125, 0.036, 0.062, 1)          # stout trabeculae on top
    n = 420; uf = np.clip(0.52 + 0.22 * rng.normal(size=n), 0.12, 0.88); pf = rng.random(n) * 2 * math.pi; pf = pf + 0.10 * np.sin(pf * 7 + uf * 9); L_ = rng.uniform(0.004, 0.022, n)      # flecks: clustered, lying on the fibres
    u = uf[:, None] + L_[:, None] * (w - 0.5) * 2; f, _, _ = part(np.broadcast_to(pf[:, None], u.shape) + 0.012 * rng.normal(size=(n, 1)) * w, u, CR); F = bed(u) + rng.uniform(0.022, 0.050, n)[:, None]
    c = np.broadcast_to(np.asarray(pal["fleck"]), (n, m, 3)) * rng.uniform(0.45, 1.0, (n, 1, 1)); out.append((f, u, F, c, rng.uniform(0.0035, 0.0105, n)[:, None] * np.sin(np.linspace(0.12, math.pi - 0.12, m))[None] ** 0.5, np.ones(u.shape)))
    f, u, F, c, rad, met = (np.concatenate([o[k] for o in out]) for k in range(6)); return dict(ph=f, u=u, F=F, col=c, rad=rad, met=met, n=len(f), m=m)
def strand_pose(S, w, h):
    px, pz = lens_edge(S["ph"], w, h); out = np.empty((*S["u"].shape, 3), np.float32)
    out[..., 0] = px + (RI * np.cos(S["ph"]) - px) * S["u"]; out[..., 2] = pz + (RI * np.sin(S["ph"]) - pz) * S["u"]; out[..., 1] = -S["F"]; return out

# ------------------------------------------------------------------------------------------------ materials
def principled(name, **kw):
    m = kit.skin(name, **{k: v for k, v in kw.items() if k in ("rough", "sss", "sss_scale", "coat", "coat_rough", "thin_film", "spec", "ior")})
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]
def iris_mat(name):
    m, N, L, b = principled(name, rough=0.34, sss=0.0, coat=0.35, coat_rough=0.18, spec=0.5)
    at = next(n for n in N if n.type == "ATTRIBUTE"); me = N.new("ShaderNodeAttribute"); me.attribute_name = "met"
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.10; mr.inputs["To Max"].default_value = 1.0; L.new(me.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs[0], b.inputs["Metallic"])
    oi = N.new("ShaderNodeObjectInfo"); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(at.outputs["Color"], mx.inputs["A"]); L.new(oi.outputs["Color"], mx.inputs["B"]); L.new(mx.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.45
    m.cycles.emission_sampling = "NONE"   # a glow, not a light: a million emissive triangles would swamp the light tree
    return m
def scale_mat():
    """Keratin: striations running to the tip, growth lines, worn pits, colour that shifts at grazing angles. Coordinates are per scale."""
    m, N, L, b = principled("scales", rough=0.33, sss=0.0, coat=0.30, coat_rough=0.14, spec=0.5); b.inputs["Metallic"].default_value = 0.40
    def nd(t, **kw):
        n = N.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def mth(op, a, c=None, d=None):
        n = nd("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, c, d)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    uv = nd("ShaderNodeAttribute", attribute_name="suv")
    def noise(scale, detail):
        mp = nd("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; L.new(uv.outputs["Vector"], mp.inputs["Vector"]); n = nd("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = detail; L.new(mp.outputs[0], n.inputs["Vector"]); return n.outputs["Fac"]
    stri = noise((9.0, 0.8, 1.0), 2.0); worn = noise((2.2, 2.2, 1.0), 3.0); s = nd("ShaderNodeSeparateXYZ"); L.new(uv.outputs["Vector"], s.inputs[0])
    ring = mth("SINE", mth("ADD", mth("MULTIPLY", s.outputs[1], 24.0), mth("ADD", mth("MULTIPLY", mth("MULTIPLY", s.outputs[0], s.outputs[0]), 9.0), mth("MULTIPLY", worn, 5.0))))
    h = mth("ADD", mth("MULTIPLY", stri, 1.0), mth("ADD", mth("MULTIPLY", ring, 0.055), mth("MULTIPLY", worn, 0.5)))
    oi = nd("ShaderNodeObjectInfo"); bp = nd("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.75; L.new(mth("MULTIPLY", oi.outputs["Alpha"], 0.030), bp.inputs["Distance"]); L.new(h, bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    at = next(n for n in N if n.type == "ATTRIBUTE" and n.attribute_name == "col"); lw = nd("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.35; hs = nd("ShaderNodeHueSaturation"); L.new(at.outputs["Color"], hs.inputs["Color"])
    L.new(mth("ADD", 0.5, mth("SUBTRACT", mth("MULTIPLY", lw.outputs["Facing"], 0.16), mth("MULTIPLY", worn, 0.05))), hs.inputs["Hue"]); L.new(mth("ADD", 0.35, mth("MULTIPLY", stri, 1.35)), hs.inputs["Value"])
    L.new(hs.outputs[0], b.inputs["Base Color"]); L.new(mth("ADD", 0.16, mth("MULTIPLY", worn, 0.46)), b.inputs["Roughness"]); return m
def cornea_mat():
    m, N, L = kit._new_mat("cornea"); N.remove(N["Principled BSDF"])
    tr = N.new("ShaderNodeBsdfTransparent"); gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.05
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.42; oi = N.new("ShaderNodeObjectInfo"); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    L.new(fr.outputs[0], mu.inputs[0]); L.new(oi.outputs["Color"], mu.inputs[1]); mx = N.new("ShaderNodeMixShader")
    L.new(mu.outputs[0], mx.inputs["Fac"]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], N["Material Output"].inputs["Surface"]); return m

# ------------------------------------------------------------------------------------------------ build
def soften(o, power=1.0):
    """Area light that fades toward its edges, so its reflection is a soft gradient instead of a hard white shape."""
    l = o.data; l.use_nodes = True; N, L = l.node_tree.nodes, l.node_tree.links; e = next(n for n in N if n.type == "EMISSION"); g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Parametric"], s.inputs[0]); f = []
    for k in (0, 1):
        a = N.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[0].default_value = 1; L.new(s.outputs[k], a.inputs[1]); m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; L.new(s.outputs[k], m.inputs[0]); L.new(a.outputs[0], m.inputs[1]); f.append(m.outputs[0])
    m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; L.new(f[0], m.inputs[0]); L.new(f[1], m.inputs[1]); p = N.new("ShaderNodeMath"); p.operation = "POWER"; L.new(m.outputs[0], p.inputs[0]); p.inputs[1].default_value = power
    q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY"; L.new(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = 36.0 ** power; L.new(q.outputs[0], e.inputs["Strength"]); return o

def build(preview=False):
    sc = bpy.context.scene
    T = scale_template(11, 13) if preview else scale_template(15, 17)
    skin_m = scale_mat()
    sheet_m = kit.skin("sheet", rough=0.9, sss=0.0, spec=0.05); wet_m = kit.skin("wet", rough=0.22, sss=0.15, sss_scale=0.05, coat=1.0, coat_rough=0.04)
    ir_m = iris_mat("iris"); st_m = iris_mat("strands"); st_m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.0
    cor_m = cornea_mat()
    KEYS = np.linspace(0.0, 1.15, 9)
    ngw = 360; nlp = 1008; lph = np.arange(nlp) / nlp * 2 * math.pi; NL = 18; NB = 84
    wph = np.arange(ngw) / ngw * 2 * math.pi
    # wet lid margin: a rounded lip that tucks under against the eyeball
    lt = np.linspace(-0.5, 1.12, NL) * math.pi; bead = np.abs(np.sin(lph * NB / 2 + 0.25 * np.sin(5 * lph))) ** 0.55; brow = ss(0.12, 0.40, lt / math.pi) * (1 - ss(0.95, 1.12, lt / math.pi))
    def lip_pose(o):
        mx, mz = margin(lph, o); ex, ez = skin_xz(lph, np.full(nlp, 1.12), o)
        d = np.stack([ex - mx, ez - mz], 1); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-6
        rr = 0.034 * (1 + 0.14 * np.sin(3 * lph + 1) + 0.05 * np.sin(17 * lph))[:, None] * (1 + (0.62 * bead[:, None] - 0.30) * brow[None])
        x = mx[:, None] + d[:, :1] * rr * (1 - np.cos(lt))[None]; z = mz[:, None] + d[:, 1:] * rr * (1 - np.cos(lt))[None]
        F = face(mx, mz)[:, None] + 0.010 + rr * np.sin(lt)[None] * 1.1
        return np.stack([x, -F, z], -1).reshape(-1, 3)
    def lip_col(pal, seed):
        n = kit.vnoise(cyl(lph, 0 * lph, 6, 0), 1.2, seed); c = kit.mix(np.tile(np.asarray(pal["skin"][1]) * 0.9, (nlp, 1)), np.asarray(pal["edge"]) * 0.55, ss(0.35, 0.75, n)); wet = np.asarray(pal["wet"]) * 0.8
        k = brow[None, :, None]; return (wet[None, None] * (1 - k) + (c[:, None] * (0.12 + 0.88 * bead ** 1.5)[:, None, None]) * k).reshape(-1, 3)
    parts = []
    for pi, pal in enumerate(PAL):
        rng = np.random.default_rng(21 + pi); L, size, st = lattice(rng)
        up = 0.5 + 0.5 * np.sin(L[:, 0]); row = L[:, 2].astype(int)
        horn = np.where((row == 7) & (up > 0.55), ss(0.5, 0.85, up), 0) + np.where((row == 10) & (np.arange(len(L)) % 2 == 0), 0.45, 0) + np.where((row == 14) & (np.arange(len(L)) % 2 == 0), 0.6, 0)
        cols = scale_colours(L, T, pal, rng, horn); nt = len(T[0])
        lid = L[:, 1] < RFIX * 1.02; LL, LO = L[lid], L[~lid]; cl = cols.reshape(len(L), nt, 3)
        fq = lambda n: (T[6][None] + np.arange(n)[:, None, None] * nt).reshape(-1, 4)
        lidK = np.stack([scales_at(LL, size[lid], st, T, o, horn[lid]) for o in KEYS]).astype(np.float32)
        out_me = new_mesh(f"skin_out{pi}", scales_at(LO, size[~lid], st, T, 1.0, horn[~lid]), fq(len(LO)), skin_m); colour(out_me, cl[~lid].reshape(-1, 3)); suv = scale_uv(L, T, rng).reshape(len(L), nt, 3); vec_attr(out_me, suv[~lid], "suv")
        # dark sheet under the scales
        rs = np.exp(np.linspace(math.log(1.0), math.log(6.9), 70)); PHs, Rs = np.meshgrid(wph, rs, indexing="ij")
        sheetK = np.stack([skin_pt(PHs, Rs, o, -0.012 * np.minimum(Rs, 2)).reshape(-1, 3) for o in KEYS]).astype(np.float32)
        lipK = np.stack([lip_pose(o) for o in KEYS]).astype(np.float32)
        I = iris_fields(100 + 37 * pi, pal, preview); S = strand_fields(100 + 37 * pi, pal, I["CR"], preview)
        parts.append(dict(lidK=lidK, lidF=fq(len(LL)), lidC=cl[lid].reshape(-1, 3), lidU=suv[lid], out=out_me, sheetK=sheetK, sheetF=grid_faces(ngw, 70), lipK=lipK, lipF=grid_faces(nlp, NL), lipC=lip_col(pal, 60 + pi), I=[I, iris_lod(I, 2), iris_lod(I, 5)], S=S, pal=pal))
    # cornea + limbus: a dome shared by all
    a = np.arange(96) / 96 * 2 * math.pi; rr = np.linspace(0, 1.5, 40); A, RR = np.meshgrid(a, rr, indexing="ij")
    dome = np.stack([np.cos(A) * RR, -(0.60 + 0.30 * (1 - (RR / 1.5) ** 2)), np.sin(A) * RR], -1).reshape(-1, 3)
    cor_me = new_mesh("cornea", dome, grid_faces(96, 40), cor_m)
    # sclera: dark wet wall between iris rim and lids
    rr = np.linspace(1.25, 1.75, 16); A, RR = np.meshgrid(a, rr, indexing="ij"); scl = np.stack([np.cos(A) * RR, -(C - 0.02 + 0.03 * np.sin((RR - 1.25) * 4)), np.sin(A) * RR], -1).reshape(-1, 3)

    def blend(Kx, o):
        x = np.clip((o - KEYS[0]) / (KEYS[-1] - KEYS[0]) * (len(KEYS) - 1), 0, len(KEYS) - 1.001); i = int(x); f = np.float32(x - i); return Kx[i] * (1 - f) + Kx[i + 1] * f
    slots = []; POSED = 4
    for j in range(NSLOT):
        P = parts[j % 2]; pal = P["pal"]
        root = bpy.data.objects.new(f"lvl{j}", None); sc.collection.objects.link(root)
        coll = bpy.data.collections.new(f"lvl{j}"); obs = {}
        src = slots[j - 2] if j >= POSED + 2 else None      # deep levels share the resting meshes
        def add(key, me):
            ob = bpy.data.objects.new(f"{key}{j}", me); sc.collection.objects.link(ob); coll.objects.link(ob); ob.parent = root; obs[key] = ob
            ob.visible_glossy = False; ob.visible_diffuse = False; ob.visible_transmission = False
            return ob
        o0, (w0, h0) = openness(-5), pupil(-5)
        if src: [add(k, src["obs"][k].data) for k in ("lid", "sheet", "lip", "iris", "strands", "sclera")]
        else:
            me = new_mesh("lid", blend(P["lidK"], o0), P["lidF"], skin_m); colour(me, P["lidC"]); vec_attr(me, P["lidU"], "suv"); add("lid", me)
            me = new_mesh("sheet", blend(P["sheetK"], o0), P["sheetF"], sheet_m); colour(me, np.tile(np.asarray(pal["rim"]) * 0.5, (len(me.vertices), 1))); add("sheet", me)
            me = new_mesh("lip", blend(P["lipK"], o0), P["lipF"], wet_m); colour(me, P["lipC"]); add("lip", me)
            lods = []
            for I in P["I"]: me = new_mesh("iris", iris_pose(I, w0, h0).reshape(-1, 3), I["faces"], ir_m); colour(me, I["col"]); attr(me, I["met"], "met"); lods.append(me)
            add("iris", lods[2])
            me = new_mesh("sclera", scl, grid_faces(96, 16), wet_m); colour(me, np.tile(np.asarray(pal["rim"]) * 0.4, (len(scl), 1))); add("sclera", me)
            S = P["S"]; cv = bpy.data.hair_curves.new("strands"); cv.add_curves([S["m"]] * S["n"]); cv.position_data.foreach_set("vector", strand_pose(S, w0, h0).ravel())
            ra = cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", S["rad"].astype(np.float32).ravel())
            ca = cv.attributes.new("col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([S["col"], np.ones((S["n"], S["m"], 1))], 2).astype(np.float32).ravel()); cv.materials.append(st_m)
            ma = cv.attributes.new("met", "FLOAT", "POINT"); ma.data.foreach_set("value", S["met"].astype(np.float32).ravel())
            add("strands", cv)
        add("out", P["out"]); co = add("cornea", cor_me); co.visible_shadow = False
        lights = []
        def lamp(nm, loc, size, power, col, sy=None):
            lo = kit.area(f"{nm}{j}", loc, (0, -0.2, 0), size, power, col); lo.visible_camera = False
            if sy: lo.data.shape = "RECTANGLE"; lo.data.size_y = sy; soften(lo, 0.7)
            lo.light_linking.receiver_collection = coll; lo.light_linking.blocker_collection = coll; lights.append((lo, power))
        lamp("key", (-1.7, -3.8, 1.9), 0.62, 120.0, pal["key"], 1.0)
        lamp("rim", (4.8, -2.7, -1.5), 1.1, 300.0, pal["rimL"], 3.2)
        lamp("kick", (-2.9, -1.7, -1.7), 0.8, 60.0, pal["kick"], 1.6)
        lamp("top", (0.6, -1.9, 3.1), 1.8, 35.0, pal["key"], 0.5)
        slots.append(dict(root=root, obs=obs, lights=lights, P=P, posed=src is None, hist=None, lods=None if src else lods))
    # reflections only: a soft studio sky for the corneas and the coat
    w = kit.gradient_world(top=(0.55, 0.62, 0.75), horizon=(0.02, 0.025, 0.05), bottom=(0.16, 0.07, 0.03), strength=0.32)
    v = w.cycles_visibility; v.camera = False; v.diffuse = False; v.scatter = False; v.transmission = False; v.glossy = True
    sc.cycles.max_bounces = 1; sc.cycles.transparent_max_bounces = 12

    def put(me, co):
        if isinstance(me, bpy.types.Mesh): me.vertices.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel()); me.update()
        else: me.position_data.foreach_set("vector", np.ascontiguousarray(co, np.float32).ravel()); me.update_tag()
    LMAX = 0.74      # by then the opened pupil is wider than the frame
    import os, time; DBG = os.environ.get("EYE_DBG", "")
    def update(t, cam):
        t_ = time.time()
        if "R" in DBG: sc.cycles_curves.shape = "RIBBONS"
        if "1" in DBG: sc.cycles_curves.subdivisions = 1
        cam.matrix_world = Matrix.Translation((0, -D, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        for j, s in enumerate(slots):
            l = 2 * t - j + 0.45; sca = S0 * K ** l; vis = l < LMAX; b = bright(l) if vis else 0; vis = vis and b > 1e-4
            s["root"].matrix_world = Matrix.Rotation(-ROLL * l, 4, "Y") @ Matrix.Scale(sca, 4)
            for k, ob in s["obs"].items():
                ob.hide_render = not vis or (l < -1.36 and k in ('iris', 'strands', 'cornea', 'sclera')); ob.color = (b, b, b, sca)
            fade = 1 - sst(-0.02, 0.27, l); s["obs"]["cornea"].color = (fade, fade, fade, 1)
            if l > 0.78: s["obs"]["cornea"].hide_render = True
            for lo, pw in s["lights"]: lo.data.energy = pw * b; lo.hide_render = b < 1e-4
            if s["posed"] and vis:
                o = openness(l); w, h = pupil(l); P = s["P"]
                g = 0 if l > -0.62 else 1 if l > -1.30 else 2; key = (round(o, 5), round(w, 5), round(h, 5), g)
                if key == s["hist"]: continue
                s["hist"] = key; ob = s["obs"]
                put(ob["lid"].data, blend(P["lidK"], o)); put(ob["sheet"].data, blend(P["sheetK"], o)); put(ob["lip"].data, blend(P["lipK"], o))
                ob["iris"].data = s["lods"][g]; put(s["lods"][g], iris_pose(P["I"][g], w, h)); put(ob["strands"].data, strand_pose(P["S"], w, h))
        if "S" in DBG:
            for q in slots: q["obs"]["strands"].hide_render = True
        if "K" in DBG:
            for q in slots: q["obs"]["lid"].hide_render = q["obs"]["out"].hide_render = True
        if "A" in DBG:
            for q in slots:
                for ob in q["obs"].values(): ob.hide_render = True
        if "C" in DBG:
            for q in slots: q["obs"]["cornea"].hide_render = True
        if "L" in DBG:
            for q in slots:
                for lo, _ in q["lights"]: lo.light_linking.blocker_collection = None
        if "Z" in DBG:
            for q in slots:
                for lo, _ in q["lights"]: lo.light_linking.blocker_collection = None; lo.light_linking.receiver_collection = None
        if "O" in DBG: cam.data.dof.use_dof = False
        if "B" in DBG: sc.cycles.max_bounces = 0
        if "D" in DBG: sc.cycles.use_denoising = False
        if "Q" in DBG: sc.cycles.denoising_quality = "BALANCED"
        if "F" in DBG: sc.cycles.denoising_quality = "FAST"
        if DBG: print(f"frame update {time.time() - t_:.2f}s", flush=True)
    return dict(centre=(0, 0, 0), H=1.0, lens=50, fstop=5.6, elev=0, dist=D, exposure=0.0, samples=3, own_bounces=True, focus=(0, -0.30, 0), start=0, update=update)
