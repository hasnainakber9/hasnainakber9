"""Eid / Ramadan hall: three keel arches cut out of emerald walls, gold star lattice, swinging brass lanterns, crescent over a
mosque skyline. The middle of the arch is left clear for a greeting."""
import math
import numpy as np
import bpy
import kit
from hot.common import *
META = dict(category=8, title="Eid and Ramadan background with golden lanterns, crescent moon and emerald arch, copy space, seamless loop, 3D render",
    keywords="eid mubarak, ramadan, eid al fitr, ramadan kareem, islamic, lantern, crescent moon, mosque, background, arch, copy space, gold, emerald, green, seamless loop, "
             "3d render, animation, greeting, celebration, holiday, muslim, arabic, arabesque, geometric pattern, festival, eid al adha, 2027, motion background, looping, "
             "decoration, luxury, elegant, night, stars, fanous, religion, islam, iftar, invitation, traditional, ornament, holy month, template, middle east")

def build(preview=False):
    g = gold(rough=.22); g2 = gold("gold_soft", (1.0, .64, .26), .34)
    W = [kit.plain(f"wall{i}", c, rough=.75) for i, c in enumerate([(.004, .105, .066), (.003, .070, .052), (.002, .042, .040)])]
    X0, Z1 = 5.2, 4.8; wall = lambda: [(-X0, -.2), (X0, -.2), (X0, Z1), (-X0, Z1)]
    A = [arch2d(2.02, 3.62, 1.55, 40, 7), arch2d(1.80, 3.34, 1.50, 40), arch2d(1.62, 3.10, 1.45, 40, 9)]
    for i, (a, y) in enumerate(zip(A, (1.2, 1.75, 2.3))):
        cut(f"wall{i}", [wall(), a], .26, W[i], .012, loc=(0, y, 0)); tube(f"trim{i}", [a * [1.0, 1.0]], (.030, .018, .022)[i], g, loc=(0, y - .15, 0))
    o = A[0].copy(); tube("trim_out", [arch2d(2.17, 3.84, 1.58, 40)], .012, g, loc=(0, 1.055, 0))
    # star-and-cross lattice, as raised gold wire, kept off the arch
    p = .62; S = []; big = arch2d(2.20, 3.90, 1.6, 40)
    from skimage.measure import points_in_poly
    for i in range(-9, 10):
        for j in range(-1, 9):
            c = np.array([(i) * p, j * p + .12]); s = star2d(8, p / 2, p / 2 * .765, 0, c)
            if points_in_poly(np.concatenate([s, c[None]]), big).any() or abs(c[0]) < .1 and c[1] < 3.9: continue
            S.append(s); S.append(star2d(8, p * .20, p * .20 * .765, 0, c))
    tube("lattice", S, .0085, g2, closed=True, loc=(0, 1.062, 0), res=2)
    # sky, crescent, skyline
    gradient_plane("sky", -7, 7, -1, 6, 8.0, [(-1, (.02, .20, .16)), (.6, (.10, .34, .22)), (1.3, (.030, .20, .17)), (2.6, (.005, .060, .075)), (6, (.001, .012, .030))], 1.0)
    moon = empty((0, 4.6, 2.70)); cr = cut("moon", [crescent2d(.44, .37, .155, rot=math.radians(32))], .07, gold("moon_gold", (1, .66, .26), .26), .020, parent=moon)
    st = cut("moonstar", [star2d(5, .115, .048, math.pi / 2)], .035, g, .008, parent=moon, loc=(.165, 0, .10))
    halo = glow("halo", strength=1.0); 
    dome = lambda x, r, z: np.concatenate([[(x + r, z)], np.stack([x + r * np.array([1.06, 1.08, .96, .72, .40, .14, .03, 0]), z + r * np.array([.22, .45, .72, .98, 1.18, 1.36, 1.55, 1.85])], 1), np.stack([x - r * np.array([.03, .14, .40, .72, .96, 1.08, 1.06]), z + r * np.array([1.55, 1.36, 1.18, .98, .72, .45, .22])], 1), [(x - r, z)]])
    sil = kit.plain("sil", (.001, .020, .020), rough=.9); far = kit.plain("sil_far", (.004, .055, .048), rough=.9)
    for mat, y, items in ((far, 7.0, [(-1.7, .34, .55), (.75, .42, .62), (2.2, .30, .5)]), (sil, 6.0, [(-.95, .46, .50), (-.35, .22, .42), (-1.55, .22, .42), (1.35, .36, .45)])):
        for x, r, z in items: cut("dome", [spline_loop(dome(x, r * .88, z * .88))], .05, mat, loc=(0, y, 0)); cut("base", [[(x - r * 1.1, -.5), (x + r * 1.1, -.5), (x + r * 1.1, z * .88 + .01), (x - r * 1.1, z * .88 + .01)]], .05, mat, loc=(0, y, 0))
    for x, y, h, mat in ((-2.15, 6.0, 1.75, sil), (.25, 6.0, 1.55, sil), (1.95, 6.05, 1.70, sil), (-.05, 7.05, 1.35, far), (1.5, 7.05, 1.45, far)):
        lathe("minaret", spline([(.075, -.5), (.070, h * .62), (.11, h * .63), (.11, h * .66), (.055, h * .67), (.052, h * .88), (.085, h * .89), (.085, h * .91), (.05, h * .92), (.055, h * .97), (.004, h * 1.10), (.001, h * 1.16)], 4), mat, n=20).location = (x, y, 0)
    win = glow("win", (1.0, .52, .14), 5.0); rng = np.random.default_rng(4)
    for x, z in [(-1.15, .30), (-.95, .30), (-.75, .30), (1.2, .27), (1.35, .27), (1.5, .27), (-1.55, .26), (-.35, .26), (.25, 1.0), (-2.15, 1.12), (1.95, 1.09)]:
        a = arch2d(.026, .11, .055, 8); cut("window", [a], .005, win, loc=(x, 5.93 if abs(x) not in (.25, 2.15, 1.95) else 5.90, z))
    cut("citywall", [[(-3, -.5), (3, -.5), (3, .22), (-3, .22)]], .05, far, loc=(0, 7.1, 0))
    stars = Stars(150, (-3.2, 3.2), (1.0, 4.6), 7.8, (.006, .026), 5, keep=lambda P: np.hypot(P[:, 0], P[:, 2] - 3.6) > .1)
    # floor: polished stone with a gold line
    fl = kit.plain("floor", (.004, .060, .042), rough=.13, coat=.4); bpy.ops.mesh.primitive_plane_add(size=1); f = bpy.context.object; f.scale = (12, 11, 1); f.location = (0, 1.0, 0); f.data.materials.append(fl)
    tube("floor_line", [[(-6, .75, .001), (6, .75, .001)], [(-6, .66, .001), (6, .66, .001)]], .006, g)
    # lanterns
    F = hide(fanous(g)); FF = hide(fanous(g, foot=True)); hang = []
    for x, y, z, s, ph in ((-2.62, .05, 2.55, 1.30, .0), (-1.98, .55, 3.28, .86, 1.7), (-3.40, .45, 3.35, .95, 3.0), (2.62, .05, 2.80, 1.20, 2.2), (1.98, .55, 3.42, .80, 4.1), (3.42, .40, 2.75, 1.0, .9)):
        pv = empty((x, y, 5.2)); L = tree(F, (0, 0, z - 5.2), scale=s, parent=pv); show(L); tube("chain", [[(0, 0, 0), (0, 0, z - 5.2)]], .007, g, parent=pv); point((0, -.15, z - 5.2 - .55 * s), 9 * s, (1, .55, .2), .2, pv); hang.append((pv, ph))
    for x, y, s in ((-2.9, .15, 1.0), (2.95, .2, 1.05), (3.55, -.15, .7), (-3.6, -.1, .72)):
        L = tree(FF, (x, y, .87 * s), scale=s); show(L); point((x, y - .3, .45 * s), 7 * s, (1, .55, .2), .2)
    mote = ball("mote", glow("mote", (1, .50, .14), 3.5), 1, 1); dust = Drift(mote, 90, (-4.2, -1.6, -.1), (4.2, 3.2, 4.6), (.0035, .012), 8, +1, 0, .22)
    studio_world((.10, .30, .24), .10, [(-1, (.01, .05, .04)), (-.1, (.02, .06, .05)), (.05, (.30, .24, .16)), (.35, (.9, .74, .52)), (.6, (.25, .2, .15)), (1, (.8, .7, .5))])
    kit.area("key", (-3.5, -5.5, 5.6), (0, 1, 1.6), 3.2, 420, (1, .86, .64)); kit.area("fill", (4.5, -5, 3.0), (0, 1, 1.5), 4.0, 210, (.62, .92, .85)); kit.area("inner", (0, 3.6, 5.2), (0, 2.0, 1.0), 2.0, 110, (.5, .95, .85))
    kit.area("moonlight", (0, 2.9, 4.4), (0, 4.6, 2.7), 1.0, 60, (1, .82, .55))
    def update(t, cam):
        for i, (pv, ph) in enumerate(hang): swing(pv, t, 1.9 + .5 * (i % 3), ph)
        moon.rotation_euler = (0, 0, math.radians(9) * math.sin(TAU * t)); moon.location.z = 2.72 + .025 * math.sin(TAU * t + 1); stars.pose(t); dust.pose(t)
    return dict(centre=(0, 1.0, 1.77), H=4.15, lens=50, fstop=5.6, elev=2.5, fill=1.0, focus=(0, .6, 1.8), exposure=-.05, samples=14, look="AgX - High Contrast", update=update)
