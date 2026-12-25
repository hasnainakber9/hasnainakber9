"""Lunar New Year stage with an empty round centre: pleated paper fans turning slowly, plum blossom, lanterns and falling petals.
No zodiac animal, so it sells every year. Each fan turns by a whole number of its own pleats per loop."""
import math
import numpy as np
import kit
from hot.common import *
from hot.goat_gold import cloud2d
META = dict(category=8, title="Chinese New Year background with red paper fans, lanterns and plum blossom, empty centre for text, seamless loop, 3D render",
    keywords="chinese new year, lunar new year, background, red, gold, paper fan, lantern, plum blossom, spring festival, copy space, seamless loop, 3d render, animation, "
             "celebration, holiday, asian, festive, frame, greeting, template, festival, petals, flowers, prosperity, luck, traditional, decoration, motion background, looping, "
             "china, oriental, tet, vietnamese new year, mid autumn festival, stage, podium, empty, luxury, elegant, 2027, invitation, culture, banner")

def blossom(petal, brass):
    """Five-petalled plum flower, about 1 across, facing the camera."""
    R = empty(name="blossom"); u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 9), indexing="ij"); w = .255 * np.sqrt(np.clip(1 - (1.84 * u - .88) ** 2, .02, 1)) * (.35 + .65 * np.clip(u * 2.2, 0, 1)); r = .05 + .45 * u - .035 * v ** 2 * u
    P = np.stack([v * w, -(.10 * u ** 1.6 + .10 * v ** 2 * u) + .03 * np.sin(u * 3), r], -1).reshape(-1, 3); F = [(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j) for i in range(8) for j in range(8)]
    C = kit.mix((.95, .10, .16), (1.0, .62, .62), np.clip(u.ravel() * 1.5 - .15, 0, 1)); V, Q, K = [], [], []
    for k in range(5):
        a = k * TAU / 5; c, s = math.cos(a), math.sin(a); V.append(np.stack([P[:, 0] * c + P[:, 2] * s, P[:, 1] - .004 * k, P[:, 2] * c - P[:, 0] * s], 1)); Q += [tuple(i + k * 81 for i in f) for f in F]; K.append(C)
    mesh("petals", np.concatenate(V), Q, petal, True, R, np.concatenate(K)); rng = np.random.default_rng(1); st = []
    for i in range(14): a = i * TAU / 14; q = .10 + .05 * rng.random(); st.append([(0, 0, 0), (q * .6 * math.cos(a), -.07, q * .6 * math.sin(a)), (q * math.cos(a), -.12, q * math.sin(a))])
    tube("stamen", st, .0045, brass, parent=R, res=1); d = ball("anther", brass, .014, 1)
    for s_ in st: o = inst(d, s_[-1], parent=R); o.hide_render = False
    o = inst(d, (0, -.02, 0), scale=2.6, parent=R); o.hide_render = False; return R

def build(preview=False):
    g = gold("trim", (1.0, .60, .22), .26); red = kit.plain("tassel", (.40, .005, .005), rough=.45); paper = [kit.plain(f"paper{i}", c, rough=.75) for i, c in enumerate([(.50, .010, .009), (.36, .007, .008), (.22, .004, .006), (.70, .030, .022)])]; gp = gold("goldpaper", (1.0, .60, .24), .42)
    cut("wall", [[(-9, -3), (9, -3), (9, 6), (-9, 6)]], .1, paper[1], loc=(0, 2.6, 0)); C = (0, 1.75)
    for R, y, m, r in ((1.95, 2.35, 2, .020), (1.72, 2.10, 1, .016), (1.50, 1.90, 0, .040)): cut("disc", [circle(R, 180, C)], .12, paper[m], .014, loc=(0, y, 0)); tube("rim", [circle(R - .01, 180, C)], r, g, closed=True, loc=(0, y - .075, 0))
    tube("rays", [np.array([[C[0] + q * math.cos(a), C[1] + q * math.sin(a)] for q in (2.12, 5.2)]) for a in np.arange(96) / 96 * TAU], .0045, g, loc=(0, 2.53, 0), res=1)
    fans = []
    for x, z, R, y, n, m, k, sd in ((-2.55, .55, .98, 1.25, 30, 3, 2, 1), (-3.35, 1.65, .82, 1.65, 26, 2, 1, -1), (-1.78, .02, .66, .85, 24, 4, 1, -1), (-3.15, -.10, .78, .75, 26, 0, 1, 1), 
                                    (2.55, .55, .98, 1.25, 30, 3, 2, -1), (3.35, 1.65, .82, 1.65, 26, 2, 1, 1), (1.78, .02, .66, .85, 24, 4, 1, 1), (3.15, -.10, .78, .75, 26, 0, 1, -1)):
        mt = gp if m == 4 else paper[m]; f = rosette("fan", R * .10, R, n, R * .055, mt, g if m != 4 else None); f.location = (x, y, z); fans.append((f, sd * k * TAU / n))
        c = lathe("cap", spline([(.001, .05), (.09, .045), (.14, .02), (.15, 0), (.15, -.02)], 5), g if m != 4 else paper[0], n=40, parent=f); c.rotation_euler = (math.pi / 2, 0, 0); c.scale = (R * 1.15,) * 3; c.location = (0, -R * .06, 0)
        rosette("fan_in", R * .10, R * .50, n, R * .03, gp if m != 4 else paper[3], None, f).location = (0, -R * .055, 0)
    clouds = []
    for x0, x1, base, hh, y, m, sd, n, d, ph in ((-5.6, -.75, -.55, .75, .35, 1, 5, 6, .10, 0), (.75, 5.6, -.55, .75, .35, 1, 12, 6, .10, 2.4), (-5.2, -1.2, -.72, .55, -.15, 0, 15, 6, .14, 1.4), (1.2, 5.2, -.72, .55, -.15, 0, 21, 6, .14, 3.6)):
        P, E = cloud2d(x0, x1, base, hh, sd, n); e = empty((0, y, 0)); cut("cloud", [P], .08, paper[m], .012, parent=e); tube("edge", [E], .012, g, loc=(0, -.05, 0), parent=e, res=2); clouds.append((e, d, ph))
    F = hide(lantern_cn(red, g, strength=.42)); hang = []
    for x, y, z, s, ph in ((-2.75, .1, 3.22, 1.0, 0), (-1.90, .8, 3.62, .72, 1.9), (-3.48, .7, 3.60, .80, 3.3)):
        pv = empty((x, y, 5.2)); L = tree(F, (0, 0, z - 5.2), scale=s, parent=pv); show(L); tube("cord", [[(0, 0, 0), (0, 0, z - 5.2)]], .008, g, parent=pv); point((0, -.5, z - 5.2 - .5 * s), 8 * s, (1, .22, .08), .3, pv); hang.append((pv, ph))
    # plum branch from the upper right
    bark = kit.plain("bark", (.035, .010, .006), rough=.6); br = empty((4.05, .30, 3.72)); rng = np.random.default_rng(11); pts = np.array([(0, 0, 0), (-.55, .02, -.12), (-1.0, -.03, -.42), (-1.50, .0, -.55), (-2.0, .03, -.88), (-2.42, 0, -.95)]); tw = []
    main = spline(pts, 8); cu = tube("branch", [main], .040, bark, parent=br); sp = cu.data.splines[0]
    for i, q in enumerate(sp.points): q.radius = 1.25 - 1.0 * i / len(main)
    for i, (dx, dz) in ((9, (-.35, -.55)), (15, (-.25, .50)), (21, (-.42, -.50)), (27, (-.35, .42)), (32, (-.30, -.42))): b0 = main[i]; tw.append(spline(np.array([b0, b0 + [dx * .45, -.05, dz * .55], b0 + [dx, -.04, dz]]), 6))
    tube("twigs", tw, .014, bark, parent=br); pm = kit.skin("petal", rough=.5, sss=.0, sheen=.2); B = hide(blossom(pm, g)); bud = ball("bud", kit.plain("bud_m", (.75, .06, .09), rough=.45), 1, 2); fl = []
    for c in [main[i] for i in (4, 10, 13, 18, 22, 26, 30, 36, 40)] + [t[j] for t in tw for j in (4, 8, 12)]:
        o = tree(B, tuple(c + [rng.normal(0, .03), -.06 - .05 * rng.random(), rng.normal(0, .03)]), (rng.uniform(-.5, .5), rng.uniform(0, TAU), rng.uniform(-.55, .55)), rng.uniform(.26, .42), br); show(o)
    for i in range(16): t = tw[rng.integers(5)] if i % 2 else main; c = t[rng.integers(3, len(t))]; o = inst(bud, tuple(c + rng.normal(0, .045, 3)), scale=rng.uniform(.022, .04), parent=br); o.hide_render = False
    pt = mesh("petal_f", [(0, 0, -.5), (.32, .08, -.15), (.36, .10, .22), (.12, .02, .46), (0, .05, .38), (-.12, .02, .46), (-.36, .10, .22), (-.32, .08, -.15)], [(0, 1, 2, 3, 4, 5, 6, 7)], kit.plain("petal_fm", (1.0, .40, .42), rough=.5)); hide(pt)
    fall = Drift(pt, 70, (-3.9, -1.2, -.9), (3.9, 1.5, 4.6), (.045, .10), 4, -1, 1, .30, keep=lambda W: np.hypot(W[:, 0], W[:, 2] * 5.5 - 2.6) > 0)
    studio_world((.75, .16, .08), .14, [(-1, (.30, .02, .01)), (-.12, (.12, .012, .006)), (.02, (.55, .26, .10)), (.22, (1.25, 1.0, .72)), (.48, (.40, .24, .12)), (.75, (1.5, 1.25, .95)), (1, (1.1, .9, .7))])
    kit.area("key", (-3.4, -5.0, 5.2), (0, 1, 1.5), 2.4, 620, (1, .87, .70)); kit.area("fill", (4.6, -4.6, 2.4), (0, 1, 1.4), 3.0, 230, (1, .72, .54)); kit.area("spot", (0, -2.4, 4.6), (0, 2.0, 1.7), 1.2, 120, (1, .80, .60))
    def update(t, cam):
        for f, a in fans: f.rotation_euler = (0, a * t, 0)
        for i, (pv, ph) in enumerate(hang): swing(pv, t, 2.4 + .4 * (i % 3), ph)
        for e, d, ph in clouds: e.location.x = d * math.sin(TAU * t + ph)
        br.rotation_euler = (0, math.radians(1.1) * math.sin(TAU * t), math.radians(.8) * math.sin(TAU * t + 1.4)); fall.pose(t)
    return dict(centre=(0, .8, 1.62), H=3.95, lens=55, fstop=5.0, elev=2, fill=1.0, focus=(0, .8, 1.6), exposure=-.30, samples=14, view="Khronos PBR Neutral", update=update)
