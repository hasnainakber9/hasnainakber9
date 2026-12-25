"""Year of the Goat: a polished gold goat on a red lacquer drum in front of a gold moon gate, paper-cut clouds, ribbed lanterns and a
slow fall of gold leaf. The goat lifts and lowers its head and the drum turns a few degrees each way, so the light runs over the metal."""
import math
import numpy as np
import bpy
import kit
from hot.common import *
META = dict(category=8, title="Golden goat statue with red lanterns and clouds, Lunar New Year 2027 Year of the Goat, seamless loop, 3D render",
    keywords="year of the goat, chinese new year, lunar new year, 2027, goat, golden goat, zodiac, chinese zodiac, spring festival, lantern, red, gold, ram, sheep, "
             "seamless loop, 3d render, animation, background, celebration, holiday, asian, fortune, prosperity, wealth, luck, clouds, statue, traditional, festive, "
             "greeting, copy space, festival, culture, oriental, china, luxury, animal, horns, decoration, motion background, looping, tet, vietnamese new year")

def goat():
    """Standing goat, about 1.5 tall, nose toward +x. Returns (body, head pivot) as smooth meshes in one gold skin."""
    E, K, B = kit.ellipsoid, kit.cone, kit.Body
    b = B(); b.add(E((-.02, 0, .90), (.52, .255, .285), (0, -3, 0)), k=0); b.add(E((.34, 0, .94), (.28, .245, .325), (0, 18, 0)), k=.12); b.add(E((-.40, 0, .92), (.25, .235, .275)), k=.12)
    b.add(E((-.02, 0, .76), (.40, .225, .235)), k=.12); b.add(E((.40, 0, .74), (.17, .15, .20)), k=.12)
    b.tube([(.42, 0, 1.06), (.56, 0, 1.24), (.66, 0, 1.42)], [.205, .165, .125], k=.14, kj=.06)               # neck
    for s in (-1, 1):
        y = .130 * s                                                                                      # front legs, then hind legs with a hock
        b.tube([(.38, y, .84), (.385, y * 1.02, .50), (.40, y, .20), (.405, y, .075)], [.125, .072, .046, .050], k=.09, kj=.02)
        b.add(E((.388, y, .47), (.064, .060, .070)), k=.03); b.add(K((.415, y, .058), (.437, y, .022), .056, .062), k=.012)
        b.tube([(-.42, y * 1.02, .90), (-.40, y * 1.12, .66), (-.52, y * 1.05, .42), (-.485, y, .20), (-.48, y, .075)], [.18, .118, .056, .046, .050], k=.10, kj=.03)
        b.add(E((-.525, y * 1.05, .43), (.054, .050, .062)), k=.03); b.add(K((-.47, y, .058), (-.448, y, .022), .056, .062), k=.012)
    b.tube([(-.61, 0, 1.05), (-.72, 0, 1.17), (-.75, 0, 1.28)], [.075, .068, .020], k=.05, kj=.03)           # short raised tail
    for s in (-1, 1): 
        for x in (.415, -.465): b.sub(kit.box((x + .055, .130 * s, .012), (.05, .006, .05)), k=.006)       # cloven hooves
    # hair: combed grooves over flanks, chest and rump
    h = B(); c = np.array([.66, 0, 1.42]); P = lambda x, z, y=0.0: (c[0] + x, y, c[2] + z)
    h.add(E(P(.02, .07), (.150, .108, .125), (0, 20, 0)), k=0); h.tube([P(.08, .06), P(.20, -.02), P(.285, -.085)], [.095, .072, .056], k=.06, kj=.04)
    h.add(E(P(.29, -.09), (.062, .056, .046), (0, 30, 0)), k=.03); h.add(K(P(-.02, -.06), P(.12, -.04), .085, .06), k=.05)
    h.add(K(P(0, 0), P(-.03, -.10), .09, .095), k=.05)
    for s in (-1, 1):
        h.add(E(P(.105, .10, .070 * s), (.042, .026, .030)), k=.03)                                      # brow
        h.tube([P(-.02, .085, .085 * s), P(-.055, .055, .185 * s), P(-.075, -.015, .265 * s)], [.030, .040, .012], k=.025, kj=.03)   # ears
        h.sub(kit.sphere(P(.318, -.082, .030 * s), .011), k=.008)
    h.add(E(P(.225, -.098), (.075, .046, .034), (0, 30, 0)), k=.03); h.sub(kit.box(P(.300, -.128), (.070, .08, .0030), (0, 24, 0)), k=.007)                               # mouth line
    h.tube([P(.205, -.10), P(.195, -.19), P(.150, -.32)], [.052, .040, .007], k=.045, kj=.03)            # beard
    return b, h, c

def horn(s, c):
    """Ridged horn sweeping up and back in a long curve."""
    u = np.linspace(0, 1, 150); a = u * 2.45; R = .235
    x = -.005 - R * .95 * (1 - np.cos(a)) * 1.0; z = .118 + R * 1.18 * np.sin(a) * 1.05; y = s * (.052 + .155 * u ** 1.2)
    C = np.stack([x, y, z], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; r = .050 * (1 - u) ** .75 + .004; r = r * (1 + .10 * np.abs(np.sin(u * 15 * math.pi)) ** .6 * (u < .82))
    S = np.cross(T, [0, 1.0, 0]); S /= np.linalg.norm(S, axis=1)[:, None]; N_ = np.cross(T, S); n = 28; q = np.arange(n) / n * TAU
    V = (C[:, None] + (S[:, None] * np.cos(q)[None, :, None] * 1.12 + N_[:, None] * np.sin(q)[None, :, None] * .84) * r[:, None, None]).reshape(-1, 3)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(u) - 1) for j in range(n)]; return V, F

def cloud2d(x0, x1, base, h, seed, n=7):
    """Paper cloud bank: the upper edge is the outline of overlapping circles, rolling down at the end nearest the middle."""
    r = np.random.default_rng(seed); w = (x1 - x0) / n; R = w * r.uniform(.66, .98, n); c = np.linspace(x0 + w * .3, x1 - w * .3, n) + r.uniform(-.2, .2, n) * w; near = np.abs(c) / max(abs(x0), abs(x1))
    zc = base + h * r.uniform(.35, .8, n) * np.clip((near - near.min()) / .30, 0, 1) ** .7 - R * .35; e = np.argmin(np.abs(c)); c[e] = math.copysign(min(abs(x0), abs(x1)) + R[e], c[e]); lo = base - 1.2; X = np.linspace(x0, x1, 1400)
    Z = np.max([np.where(np.abs(X - a) < q, b + np.sqrt(np.maximum(q * q - (X - a) ** 2, 0)), lo) for a, q, b in zip(c, R, zc)], 0)
    i = 0 if x0 > 0 else -1; side = np.linspace(lo, Z[i], 12); P = np.stack([X, Z], 1); ends = np.stack([np.full(12, X[i]), side], 1)
    P = np.concatenate([ends[:-1], P]) if i == 0 else np.concatenate([P, ends[::-1][1:]]); return np.concatenate([[(P[0, 0], lo - 2)], P, [(P[-1, 0], lo - 2)]]), P

def build(preview=False):
    g = gold("goat_gold", (1.0, .56, .17), .16); g2 = gold("trim", (1.0, .60, .22), .26); red = kit.plain("lacquer", (.17, .002, .002), rough=.30); red.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .22; paper = [kit.plain(f"paper{i}", c, rough=.72) for i, c in enumerate([(.46, .008, .008), (.34, .007, .008), (.24, .004, .006)])]
    # goat
    root = empty((0, 0, .46)); vox = .012 if preview else .0062; b, h, c = goat(); eye_m = kit.plain("eye", (.006, .003, .002), rough=.05, coat=1)
    ob, V, N = kit.mesh("goat", b, vox, 10, parent=root); ob.data.materials.append(g)
    # combed wool: shallow flowing grooves pressed into the flanks and chest
    f = np.clip((V[:, 2] - .46) / .14, 0, 1) * np.clip((1.36 - V[:, 2]) / .16, 0, 1) * np.clip((.70 - V[:, 0]) / .1, 0, 1)
    lock = np.zeros(len(V))
    for q, (fx, tilt, amp) in enumerate(((46, .9, 1.0), (83, -.5, .45))):                                 # strands lean back on the flank and forward on the chest
        bend = .10 * kit.vnoise(V * [1, 1, .5], 5, 3 + q, 2) + tilt * .10 * (V[:, 2] - .9) + .16 * np.clip(V[:, 0] - .1, 0, 1) * (V[:, 2] - 1.0); lock += amp * np.abs(np.sin((V[:, 0] + bend) * fx + np.abs(V[:, 1]) * 9)) ** .55
    hem = .5 + .5 * np.sin(V[:, 0] * 23 + 2 * kit.vnoise(V, 6, 9, 1)); V2 = V + N * (f * (.0105 * (lock - 1.0)))[:, None]; V2[:, 2] -= f * np.clip((.80 - V[:, 2]) / .12, 0, 1) * .045 * hem; ob.data.vertices.foreach_set("co", V2.astype(np.float32).ravel()); ob.data.update()
    head = empty(tuple(c + [-.04, 0, -.06]), root); head.scale = (1.16,) * 3; inv = -(c + [-.04, 0, -.06])
    ho, _, _ = kit.mesh("head", h, vox * .75, 8, parent=head); ho.data.materials.append(g); ho.location = tuple(inv)
    for s in (-1, 1):
        HV, HF = horn(s, c); mesh("horn", HV, HF, g2, parent=head).location = (.04, 0, .06)
        e = ball("eye", eye_m, .034, 3); e.hide_render = False; e.parent = head; e.location = (.112 + .04, .076 * s, .070 + .06)
    collar = tube("collar", [np.stack([.10 * np.cos(q := np.linspace(0, TAU, 48, endpoint=False)) * 1.18, .10 * np.sin(q) * 1.18, .0 * q], 1)], .016, red, closed=True, parent=root); collar.scale = (1.42, 1.42, 1); collar.location = (.60, 0, 1.31); collar.rotation_euler = (0, math.radians(28), 0)
    bell = ball("bell", g2, .045, 3); bell.hide_render = False; bell.parent = root; bell.location = (.775, 0, 1.195)
    # drum
    lathe("drum", spline([(0, .455), (.98, .455), (1.02, .44), (1.03, .40), (1.03, .10), (1.03, .05), (1.06, .0)], 6), red, n=128)
    for z in (.425, .075): tube("band", [np.stack([1.035 * np.cos(q := np.linspace(0, TAU, 128, endpoint=False)), 1.035 * np.sin(q), q * 0 + z], 1)], .022, g2, closed=True)
    studs = ball("stud", g2, .026, 2); ring = empty((0, 0, 0))
    for i in range(32): a = i * TAU / 32; o = inst(studs, (1.03 * math.cos(a), 1.03 * math.sin(a), .25), parent=ring); o.hide_render = False
    lathe("step", spline([(0, .02), (1.55, .02), (1.6, .0), (1.61, -.06), (1.62, -.2)], 5), paper[1], n=128); tube("stepband", [np.stack([1.60 * np.cos(q := np.linspace(0, TAU, 160, endpoint=False)), 1.60 * np.sin(q), q * 0 + .005], 1)], .014, g2, closed=True)
    # moon gate, wall, sunburst rays
    cut("wall", [[(-9, -2), (9, -2), (9, 7), (-9, 7)]], .1, paper[1], loc=(0, 3.4, 0))
    cut("disc", [circle(1.62, 160, (0, 1.62))], .10, paper[0], .02, loc=(0, 2.6, 0)); tube("gate", [circle(1.66, 160, (0, 1.62))], .050, g2, closed=True, loc=(0, 2.5, 0)); tube("gate2", [circle(1.80, 160, (0, 1.62))], .014, g2, closed=True, loc=(0, 2.55, 0)); tube("gate3", [circle(1.46, 160, (0, 1.62))], .010, g2, closed=True, loc=(0, 2.52, 0))
    # wave-scale pattern pressed in the wall
    S = []; r0 = .46
    for j in range(-1, 14):
        for i in range(-12, 13):
            cx, cz = (i + .5 * (j % 2)) * r0 * 2, j * r0 * .5 - .4
            if math.hypot(cx, cz - 1.62) < 2.25: continue
            for q in (1.0, .70, .40): S.append(circle(r0 * q, 26, (cx, cz), math.pi * .165 if q == 1 else .30, math.pi * (.835) if q == 1 else math.pi - .30, True))
    tube("scales", S, .0060, g2, loc=(0, 3.34, 0), res=1)
    clouds = []
    for i, (x0, x1, base, hh, y, m, sd, n, drift, ph) in enumerate(((-6.2, -.9, .05, 1.15, 2.05, 2, 3, 6, .10, 0), (1.0, 6.3, .0, 1.25, 2.05, 2, 8, 6, .10, 2.0), (-6.0, -1.3, -.15, .80, 1.35, 1, 5, 6, .14, 1.0), (1.5, 6.0, -.20, .90, 1.3, 1, 12, 6, .14, 3.4), (-5.6, -1.55, -.35, .62, .55, 0, 15, 6, .18, 2.2), (1.7, 5.6, -.35, .58, .5, 0, 21, 6, .18, .4))):
        P, edge = cloud2d(x0, x1, base, hh, sd, n); e = empty((0, y, 0)); cut("cloud", [P], .09, paper[m], .014, parent=e); tube("edge", [edge], .013, g2, loc=(0, -.055, 0), parent=e, res=2); clouds.append((e, drift, ph))
    # lanterns
    F = hide(lantern_cn(red, g2, strength=.42)); hang = []
    for x, y, z, s, ph in ((-2.30, .9, 3.05, 1.05, 0), (-3.15, .3, 2.45, 1.20, 1.9), (-1.55, 1.7, 3.55, .72, 3.6), (2.30, .9, 3.20, 1.0, 2.6), (3.15, .3, 2.62, 1.22, 4.6), (1.60, 1.7, 3.62, .70, 1.0)):
        pv = empty((x, y, 5.0)); L = tree(F, (0, 0, z - 5.0), scale=s, parent=pv); show(L); tube("cord", [[(0, 0, 0), (0, 0, z - 5.0)]], .008, g2, parent=pv); point((0, -.5, z - 5 - .5 * s), 10 * s, (1, .22, .08), .3, pv); hang.append((pv, ph))
    # gold leaf
    leaf_m = gold("leaf", (1, .62, .22), .30); rng = np.random.default_rng(2); q = np.array([(-1, -.6), (.2, -.8), (1, -.2), (.7, .7), (-.3, .8), (-.9, .3)]); leaf = mesh("leaf", np.stack([q[:, 0], q[:, 1], .25 * q[:, 0] * q[:, 1]], 1), [(0, 1, 2, 3, 4, 5)], leaf_m, smooth=False); hide(leaf)
    fall = Drift(leaf, 120, (-3.8, -1.3, -.3), (3.8, 2.2, 4.4), (.010, .026), 6, -1, 2, .20, keep=lambda W: np.hypot(W[:, 0], W[:, 1] + .3) > .95)
    studio_world((.75, .16, .08), .13, [(-1, (.10, .03, .008)), (-.12, (.10, .03, .008)), (.02, (.55, .26, .10)), (.22, (1.25, 1.0, .72)), (.48, (.40, .24, .12)), (.75, (1.5, 1.25, .95)), (1, (1.1, .9, .7))])
    kit.area("key", (-3.2, -4.6, 4.8), (0, 0, 1.3), 2.6, 560, (1, .86, .66)); kit.area("fill", (4.2, -4.2, 2.4), (0, 0, 1.2), 3.0, 230, (1, .72, .52)); kit.area("top", (0, .6, 4.9), (0, .1, 1), 1.8, 130, (1, .88, .66)); kit.area("rimL", (-2.4, 2.1, 2.6), (0, 0, 1.4), 1.0, 120, (1, .62, .32)); kit.area("rimR", (2.4, 2.1, 2.6), (0, 0, 1.4), 1.0, 120, (1, .62, .32))
    kit.area("wash", (0, .4, -.2), (0, 3.4, 2.2), 2.5, 60, (1, .30, .12)).visible_glossy = False
    def update(t, cam):
        root.rotation_euler = (0, 0, math.radians(-33 + 11 * math.sin(TAU * t))); ring.rotation_euler = (0, 0, math.radians(11 * math.sin(TAU * t)))
        head.rotation_euler = (math.radians(3) * math.sin(TAU * t + .6), math.radians(-3 + 6 * math.sin(TAU * t + 2.0)), math.radians(-10 + 7 * math.sin(TAU * t + 1.2)))
        for i, (pv, ph) in enumerate(hang): swing(pv, t, 2.2 + .4 * (i % 3), ph)
        for e, d, ph in clouds: e.location.x = d * math.sin(TAU * t + ph)
        fall.pose(t)
    return dict(centre=(0, 0, 1.50), H=3.35, lens=55, fstop=4.5, elev=3, fill=1.0, focus=(0, -.2, 1.4), exposure=-.35, samples=14, view="Khronos PBR Neutral", update=update)
