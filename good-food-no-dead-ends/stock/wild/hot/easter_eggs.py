"""Easter: painted and gilded eggs bobbing round a white porcelain bunny in a spring-green nest of grass and flowers. Room for text above."""
import math
import numpy as np
import bpy
import kit
from hot.common import *
from hot.goat_gold import cloud2d
META = dict(category=8, title="Easter background with white bunny and colourful painted eggs in pastel spring meadow, copy space, seamless loop, 3D render",
    keywords="easter, easter background, easter eggs, bunny, rabbit, spring, pastel, painted eggs, happy easter, flowers, grass, meadow, cute, copy space, seamless loop, 3d render, "
             "animation, holiday, celebration, colorful, gold egg, egg hunt, sunday, greeting, card, kids, festive, decoration, april, march, season, nature, blue sky, clouds, "
             "motion background, looping, sweet, pink, yellow, banner, template, cartoon")

def egg(name, pattern, mat, n=240, m=170):
    v = np.linspace(0, math.pi, m); z = -.50 * np.cos(v); r = .365 * np.sin(v) * (1 + .15 * np.cos(v)); a = np.arange(n) / n * TAU
    V = np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), np.repeat(z[:, None], n, 1)], -1).reshape(-1, 3); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    A, Z = np.meshgrid(a, z / .5, indexing="xy"); return mesh(name, V, F, mat, col=pattern(A.ravel(), Z.ravel()))
def paint(base, *marks):
    def f(a, z):
        C = np.tile(np.array(base, float), (len(a), 1))
        for c, w in marks: C = kit.mix(C, c, np.clip(w(a, z), 0, 1))
        return C
    return f
step = lambda x, s=.02: kit.smoothstep(-s, s, x)
band = lambda c, w: (lambda a, z: step(w - np.abs(z - c)))
zig = lambda c, w, k, h: (lambda a, z: step(w - np.abs(z - c - h * (np.abs(((a * k / TAU) % 1) - .5) * 4 - 1))))
def dots(c, k, r, off=0.0): return lambda a, z: step(r - np.hypot((((a / TAU * k + off) % 1) - .5) * TAU / k * .36 * 2 * np.sqrt(np.clip(1 - z * z, .05, 1)), z - c), .015)

def bunny():
    E, K, B = kit.ellipsoid, kit.cone, kit.Body; b = B(); b.add(E((0, 0, .42), (.36, .33, .42))); b.add(E((0, -.02, .99), (.325, .29, .285)), k=.08)
    for s in (-1, 1):
        b.add(E((.13 * s, -.25, .90), (.10, .08, .075)), k=.06); b.add(E((.20 * s, -.25, .10), (.12, .20, .095), (0, 0, 8 * s)), k=.05); b.add(E((.17 * s, -.30, .50), (.075, .085, .13), (28, 0, 0)), k=.05)
    b.add(E((0, .32, .22), (.12, .12, .12)), k=.03); return b
def ear(): 
    E, B = kit.ellipsoid, kit.Body; b = B(); b.add(E((0, 0, .33), (.092, .055, .36))); b.sub(E((0, -.065, .34), (.055, .035, .27)), k=.03); return b

def build(preview=False):
    por = kit.plain("porcelain", (.90, .86, .84), rough=.28, coat=.6, sss=.15); shell = kit.skin("shell", rough=.30, sss=.05, coat=.55); gd = gold("gold", (1.0, .62, .26), .18); vox = .016 if preview else .009
    W, PK, YE, MI, BL, LI = (1, .97, .93), (1, .34, .46), (1, .72, .16), (.26, .80, .56), (.22, .58, .95), (.60, .42, .95)
    pats = [paint(PK, (W, zig(.0, .07, 9, .09)), (YE, band(.38, .035)), (YE, band(-.38, .035)), (W, dots(.60, 9, .05)), (W, dots(-.60, 9, .05))), paint(BL, (W, band(0, .22)), (PK, zig(0, .045, 8, .10)), (YE, dots(.42, 10, .055)), (YE, dots(-.42, 10, .055))),
            paint(YE, *[(W, dots(c, 9, .062, o)) for c, o in ((-.66, 0), (-.33, .5), (0, 0), (.33, .5), (.66, 0))]), paint(MI, (W, band(.30, .05)), (W, band(-.30, .05)), (LI, band(0, .16)), (W, dots(0, 9, .06))), paint(LI, (W, zig(.28, .035, 10, .07)), (W, zig(-.28, .035, 10, .07)), (YE, dots(0, 9, .075)), (W, band(.62, .03)), (W, band(-.62, .03))),
            paint(W, *[(c, band(z, .055)) for c, z in ((PK, -.6), (YE, -.3), (MI, 0), (BL, .3), (LI, .6))])]
    E = [hide(egg(f"egg{i}", p, shell)) for i, p in enumerate(pats)]; E.append(hide(egg("goldegg", paint((1, 1, 1)), gd)))
    # sky, hills, paper clouds
    gradient_plane("sky", -14, 14, -4, 9, 11.0, [(-4, (1.0, .84, .80)), (.8, (1.0, .82, .80)), (2.6, (.58, .84, 1.0)), (5.5, (.26, .62, .95)), (9, (.2, .5, .9))], 1.10); wm = kit.plain("cloud", (.98, .95, .95), rough=.9); clouds = []
    rng = np.random.default_rng(3)
    for x, y, z, s, ph in ((-3.6, 8, 3.25, 1.0, 0), (3.5, 8.4, 3.55, 1.15, 2), (-.6, 9.5, 2.55, .65, 4), (5.6, 9.6, 2.45, .7, 1), (-6.2, 9.6, 2.5, .8, 3)):
        c = kit.Body(); [c.add(kit.ellipsoid((q, rng.normal(0, .06), abs(rng.normal(0, .08)) + .22 * math.cos(q * 1.25)), (.48 - .16 * abs(q) / 1.1,) * 3), k=.10) for q in np.linspace(-1.0, 1.0, 6)]; c.cut(kit.box((0, 0, .75), (3, 2, .86), round_=.05), k=.12)
        o, _, _ = kit.mesh("cloud", c, .045 if preview else .028, 6); o.data.materials.append(wm); o.scale = (s,) * 3; o.location = (x, y, z); o.visible_shadow = False; clouds.append((o, x, ph))   # no hard shadow of one cloud on the next
    hill = lambda x, y: .28 * np.exp(-((x + 2.6) / 1.7) ** 2 - ((y - 2.2) / 1.8) ** 2) + .24 * np.exp(-((x - 2.9) / 1.6) ** 2 - ((y - 2.6) / 1.7) ** 2) + .05 * np.sin(x * 1.3 + 1) * np.cos(y * .9) - .02 * np.maximum(y - 3.5, 0) ** 2
    gm = kit.plain("lawn", (.22, .50, .085), rough=.9); gr = kit.ground_mesh("lawn", 16, 160, hill, gm); far = kit.plain("lawn2", (.34, .62, .20), rough=.95)
    kit.ground_mesh("hill2", 1, 90, lambda x, y: .5 * np.exp(-((x + .15) / .22) ** 2 - (y / .3) ** 2) + .42 * np.exp(-((x - .22) / .20) ** 2 - (y / .3) ** 2) - .08, far); h2 = bpy.context.object; h2.scale = (18, 5, 1.7); h2.location = (0, 7.2, -.35)
    # grass: three swaying groups of curved blades
    grass = kit.strand_mat("grass", rough=.55, sss=.05); n = 5200 if preview else 15000; P = np.stack([rng.uniform(-4.6, 4.6, n), -2.0 + 6.4 * rng.random(n) ** 1.35], 1); keep = np.hypot(P[:, 0], (P[:, 1] - .15) * 1.2) > .52; P = P[keep]; n = len(P); L_ = rng.uniform(.10, .24, n) * (1 - .3 * np.exp(-(P[:, 0] / 1.8) ** 2)); D = np.stack([rng.normal(0, .30, n), rng.normal(-.05, .28, n), np.ones(n)], 1); D /= np.linalg.norm(D, axis=1)[:, None]
    col = kit.mix((.16, .46, .05), (.52, .78, .14), rng.random(n)); R = np.column_stack([P, hill(P[:, 0], P[:, 1]) - .01]); kit.strands("grass", R, D, L_, .0085, grass, col, segs=4, droop=.35, tip=.12)
    # flowers
    pet = kit.skin("petal", rough=.6, sheen=.2); fl = []; proto = []
    for c, k, cc in (((1, .95, .92), 9, (1, .62, .06)), ((1, .46, .56), 6, (1, .80, .2)), ((1, .80, .22), 7, (.85, .32, .04)), ((.68, .56, 1.0), 6, (1, .85, .3))):
        V, F, C = [], [], []; 
        for i in range(k):
            a = i * TAU / k; u, v = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 5), indexing="ij"); w = (.62 / k * 2.6) * np.sin(np.pi * np.clip(u * .88 + .06, 0, 1)) ** .7 * .5; r = .10 + .42 * u; x, y, z = v * w, r, .05 * u ** 2 - .05 * v ** 2 * u; q = np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z], -1).reshape(-1, 3); b = len(V) * 30; V.append(q); F += [(b + g_ * 5 + h, b + g_ * 5 + h + 1, b + (g_ + 1) * 5 + h + 1, b + (g_ + 1) * 5 + h) for g_ in range(5) for h in range(4)]; C.append(np.tile(c, (30, 1)))
        o = mesh("flower", np.concatenate(V), F, pet, True, None, np.concatenate(C)); d = ball("disc", kit.plain("discm", cc, rough=.7), 1, 2); q = inst(d, (0, 0, .03), scale=(.13, .13, .07), parent=o); proto.append(hide(o))
    for i in range(74):
        for _ in range(50):
            x, y = rng.uniform(-3.7, 3.7), -1.35 + 4.8 * rng.random() ** 1.2
            if np.hypot(x, (y - .1) * 1.0) > .95: break
        o = tree(proto[rng.integers(4)], (x, y, float(hill(np.array([x]), np.array([y]))[0]) + rng.uniform(.13, .22)), (rng.uniform(.35, .95), rng.uniform(-.3, .3), rng.uniform(-.5, .5)), rng.uniform(.18, .32)); show(o); fl.append((o, tuple(o.rotation_euler), rng.random() * TAU))
    # bunny
    root = empty((0, .15, .0)); o, V, N = kit.mesh("bunny", bunny(), vox, 8, parent=root); o.data.materials.append(por); head_z = 1.18; ears = []; pink = kit.plain("innerear", (1, .46, .50), rough=.5, sss=.2); blk = kit.plain("eye", (.012, .008, .010), rough=.05, coat=1)
    e0, V, N = kit.mesh("ear", ear(), vox * .5, 6); e0.data.materials.append(por); e0.data.materials.append(pink); hide(e0); idx = np.array([p.center[1] < -.012 and (p.center[0] / .050) ** 2 + ((p.center[2] - .34) / .245) ** 2 < 1 for p in e0.data.polygons]); e0.data.polygons.foreach_set("material_index", idx.astype(np.int32))
    for s in (-1, 1): p = empty((.125 * s, .02, head_z), root); q = inst(e0, parent=p); q.hide_render = False; ears.append((p, s))
    bl = ball("ball", blk, 1, 3)
    for s in (-1, 1): q = inst(bl, (.125 * s, -.266, 1.040), scale=(.040, .024, .052), parent=root); q.hide_render = False; w = ball("hl", glow("hl", (1, 1, 1), 1.3), 1, 2); w = inst(w, (.125 * s - .012, -.291, 1.060), scale=.0095, parent=root); w.hide_render = False
    nz = ball("nose", kit.plain("nosem", (1, .32, .40), rough=.25, coat=.5), 1, 3); q = inst(nz, (0, -.338, .955), scale=(.036, .022, .024), parent=root); q.hide_render = False
    for s in (-1, 1): ck = inst(ball("cheek", kit.plain("cheekm", (1, .55, .58), rough=.6), 1, 3), (.175 * s, -.232, .950), scale=(.045, .016, .030), parent=root); ck.rotation_euler = (0, 0, .45 * s); ck.hide_render = False
    bow = kit.plain("bow", (.98, .26, .40), rough=.35, coat=.3)
    for s in (-1, 1): q = inst(ball("loop", bow, 1, 3), (.085 * s, -.315, .735), (0, .30 * s, .2 * s), (.085, .035, .055), root); q.hide_render = False
    q = inst(ball("knot", bow, 1, 3), (0, -.335, .735), scale=(.030, .028, .034), parent=root); q.hide_render = False
    tube("ribbon", [np.stack([.235 * np.cos(q := np.linspace(0, TAU, 60, endpoint=False)), .235 * np.sin(q) - .06, .745 + .0 * q], 1)], .024, bow, closed=True, parent=root)
    # eggs: in the grass, and a ring of them floating
    lay = [(-.95, -.30, .92, 0, 12, 0), (1.0, -.25, .95, 1, -14, 1.3), (-1.72, .10, .80, 2, 16, 2.0), (1.80, .20, .82, 6, -10, 2.9), (-.52, -.95, .62, 3, -20, 3.6), (.62, -.90, .64, 4, 22, 4.4), (-2.55, -.35, .74, 5, -14, 5.1), (2.60, -.45, .72, 3, 18, .6), (-1.55, -.95, .52, 6, 14, 1.1), (1.62, -1.0, .54, 2, -18, 2.4), (-2.45, 1.25, .85, 4, 10, 3.1), (2.65, 1.35, .88, 0, -12, 4.0), (-3.35, .7, .8, 1, -8, 5.7), (3.5, .75, .8, 5, 12, .2)]
    eggs = []
    for x, y, s, k, tilt, ph in lay: p = empty((x, y, float(hill(np.array([x]), np.array([y]))[0]) + .43 * s)); p.rotation_euler = (math.radians(-6), math.radians(tilt), 0); q = inst(E[k], scale=s, parent=p); q.hide_render = False; eggs.append((p, q, p.location.z, ph, {0: 9, 1: 2, 2: 9, 3: 9, 4: 1, 5: 12, 6: 12}[k]))
    hz = lambda x, y: float(hill(np.array([x]), np.array([y]))[0])
    for o, _, _ in fl:                                                 # slide any flower that grew into an egg out to its edge
        x, y, z = o.location; up = z - hz(x, y); r = .52 * o.scale[0]; moved = False
        for _ in range(12):
            for ex, ey, s, *_ in lay:
                d = math.hypot(x - ex, y - ey); need = .40 * s + r
                if d < need: k = need / max(d, 1e-3); x, y, moved = ex + (x - ex) * k, ey + (y - ey) * k, True
        if moved: o.location = (x, y, hz(x, y) + up)
    # butterflies of light: small drifting petals
    pt = mesh("fleck", [(0, 0, -.5), (.32, .06, 0), (0, 0, .5), (-.32, .06, 0)], [(0, 1, 2, 3)], glow("fleckm", (1, .72, .78), .95)); hide(pt); fall = Drift(pt, 34, (-3.6, -1.2, .1), (3.6, 4.0, 3.9), (.03, .065), 4, -1, 1, .35)
    studio_world((.62, .80, 1.0), .62, [(-1, (.20, .42, .10)), (-.1, (.34, .56, .20)), (.05, (.95, .85, .78)), (.35, (.95, .95, 1.0)), (.6, (.50, .74, 1.0)), (1, (1.2, 1.2, 1.2))]); kit.sun(46, -38, 2.7, 5, (1, .92, .80)); kit.area("front", (2.5, -6, 3), (0, 0, .8), 4, 170, (1, .92, .90))
    def update(t, cam):
        hop = math.sin(TAU * t); root.scale = (1 - .012 * hop, 1 - .012 * hop, 1 + .018 * hop); root.rotation_euler = (0, math.radians(1.6) * math.sin(TAU * t + .8), math.radians(5) * math.sin(TAU * t))
        for p, s in ears: tw = max(0.0, math.sin(TAU * t * 1 + (0 if s < 0 else .5))) ** 6; p.rotation_euler = (math.radians(-6 + 3 * math.sin(TAU * t)), math.radians(s * (9 + 4 * math.sin(TAU * t + 1) + 9 * tw)), math.radians(-8 * s))
        for p, q, z, ph, k in eggs: p.location.z = z + .030 + .030 * math.sin(TAU * t + ph); q.rotation_euler = (0, 0, ph + (TAU / 9 if k == 9 else TAU / k) * t)
        for o, r, ph in fl: o.rotation_euler = (r[0] + .07 * math.sin(TAU * t + ph), r[1] + .06 * math.sin(TAU * t + ph + 1), r[2])
        for o, x, ph in clouds: o.location.x = x + .12 * math.sin(TAU * t + ph)
        fall.pose(t)
    return dict(centre=(0, .2, 1.30), H=3.35, lens=45, fstop=2.0, elev=7, fill=1.0, focus=(0, -.1, .9), exposure=-.15, samples=14, view="Khronos PBR Neutral", update=update)
