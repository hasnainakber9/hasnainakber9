"""Empty product stage: round marble-and-gold podiums under a pink arch, cherry blossom above, petals falling. For cosmetics, Women's Day, Mother's Day."""
import math
import numpy as np
import bpy
import kit
from hot.common import *
META = dict(category=8, title="Empty pink podium with cherry blossom and falling petals, product display stage for cosmetics and Mother's Day, seamless loop, 3D render",
    keywords="podium, product display, pink, stage, cosmetics, mother's day, women's day, cherry blossom, spring, mockup, empty, pedestal, platform, showcase, background, "
             "seamless loop, 3d render, animation, petals, falling, sakura, flowers, beauty, skincare, perfume, luxury, gold, pastel, arch, minimal, product presentation, "
             "advertising, sale, copy space, stand, elegant, feminine, valentine, romantic, looping, template, scene, abstract, march")
def blossom(name, mat, core):
    V, F, C = [], [], []; nu, nv = 9, 7
    for k in range(5):
        a = k * TAU / 5; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij"); w = .40 * np.sqrt(np.clip(1 - (1.7 * u - .78) ** 2, .015, 1)) * (.30 + .70 * np.clip(u * 2, 0, 1)); r = .05 + .92 * u - .10 * np.exp(-(v / .22) ** 2) * u ** 8; x, y, z = v * w, r, .30 * u ** 1.6 + .16 * v ** 2 * u - .05 * np.sin(u * 6 + k)
        q = np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z + .012 * k], -1).reshape(-1, 3); b = k * nu * nv; V.append(q); F += [(b + i * nv + j, b + i * nv + j + 1, b + (i + 1) * nv + j + 1, b + (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]; C.append(kit.mix((.92, .20, .34), (1, .80, .84), np.clip(u.ravel() * 1.7, 0, 1)))
    o = mesh(name, np.concatenate(V), F, mat, True, None, np.concatenate(C)); rng = np.random.default_rng(2)
    st = [np.array([[0, 0, .02], [.10 * math.cos(q), .10 * math.sin(q), .17], [.24 * math.cos(q) * s, .24 * math.sin(q) * s, .30]]) for q, s in zip(np.linspace(0, TAU, 14, endpoint=False), rng.uniform(.6, 1.15, 14))]
    tube(name + "st", st, .010, core, parent=o); d = ball(name + "d", core, 1, 1)
    for p in st: q = inst(d, tuple(p[-1]), scale=.026, parent=o); q.hide_render = False
    return hide(o)
def build(preview=False):
    rng = np.random.default_rng(12); g = gold("gold", (1.0, .62, .34), .20)
    wall = kit.plain("wall", (.90, .56, .58), rough=.85); wall2 = kit.plain("wall2", (.93, .64, .65), rough=.85); wall3 = kit.plain("wall3", (.95, .73, .72), rough=.85); floor = kit.plain("floor", (.90, .58, .60), rough=.32, coat=.25); cream = kit.plain("cream", (.94, .80, .77), rough=.70)
    marble, N, L = kit._new_mat("marble"); b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = .22; b.inputs["Coat Weight"].default_value = .4; tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.7; nz.inputs["Detail"].default_value = 7; nz.inputs["Distortion"].default_value = 1.6; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); E = cr.color_ramp.elements; E[0].position = .40; E[0].color = (.93, .82, .80, 1); E[1].position = .62; E[1].color = (.94, .84, .82, 1); e = E.new(.495); e.color = (.74, .50, .50, 1); e = E.new(.475); e.color = (.92, .80, .78, 1); e = E.new(.515); e.color = (.92, .80, .78, 1); L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); bpy.context.object.data.materials.append(floor)
    # three nested arches cut in thin walls, deepest one lit
    box = lambda w, h: np.array([(-w, -.02), (w, -.02), (w, h), (-w, h)]); round_arch = lambda w, spring: np.concatenate([[(w, -.01)], np.stack([w * np.cos(q := np.linspace(0, math.pi, 90)), spring + w * np.sin(q)], 1), [(-w, -.01)]])
    for w, sp, y, m in ((1.62, 1.62, 2.0, wall), (1.26, 1.56, 2.5, wall2)):
        cut("wall", [box(9, 7), round_arch(w, sp)], .22, m, .015, (0, y, 0)); A = round_arch(w + .012, sp); tube("trim", [np.column_stack([A[:, 0], np.full(len(A), y - .125), A[:, 1]])], .016, g)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.3, 2), rotation=(math.pi / 2, 0, 0)); q = bpy.context.object; q.scale = (12, 8, 1); q.data.materials.append(wall3)
    tube("sunring", [np.column_stack([.66 * np.cos(q := np.linspace(0, TAU, 120, endpoint=False)), np.full(120, 2.78), 1.72 + .66 * np.sin(q)])], .014, g, closed=True)
    # podiums
    def drum(x, y, r, z0, z1, mat, edge=.022):
        c = .018; o = lathe("drum", [(.001, z1), (r * .5, z1), (r - c * 1.4, z1), (r - c, z1)] + [(r - c + c * math.sin(q), z1 - c + c * math.cos(q)) for q in np.linspace(0, math.pi / 2, 9)[1:]] + [(r, z1 - c * 1.4), (r, z0 + .03), (r, z0)], mat, n=160); o.location = (x, y, 0); tr = tube("edge", [np.column_stack([x + (r + .002) * np.cos(q := np.linspace(0, TAU, 140, endpoint=False)), y + (r + .002) * np.sin(q), np.full(140, z0 + edge)])], edge * .62, g, closed=True); return o
    drum(0, .35, 1.30, 0, .15, cream); drum(0, .35, .95, .15, .33, marble); drum(0, .35, .62, .33, .56, cream)
    drum(-1.72, .70, .50, 0, .62, marble); drum(1.76, .85, .46, 0, .88, cream); drum(1.32, -.42, .33, 0, .22, marble); drum(-1.36, -.45, .28, 0, .15, cream)
    pearl = kit.plain("pearl", (.95, .82, .80), rough=.16, coat=1.0); P0 = ball("pearl", pearl, 1, 4); hide(P0)
    for x, y, r in ((1.32, -.42 , .115), (-1.02, -.88, .085), (-.80, -.98, .055), (1.86, -.55, .095), (-2.02, -.20, .13), (2.22, -.10, .06)): q = inst(P0, (x, y, r + (.22 if (x, y) == (1.32, -.42) else 0)), scale=r); q.hide_render = False
    gb = ball("gball", g, 1, 4); hide(gb)
    for x, y, z, r in ((-1.72, .70, .62, .15), (-.62, -1.00, 0, .045), (1.62, -.80, 0, .055)): q = inst(gb, (x, y, z + r), scale=r); q.hide_render = False
    # blossom branches from both top corners
    pet = kit.skin("petal", rough=.55, sheen=.15, sss=.10); core = kit.plain("stamen", (1, .72, .30), rough=.5); B = blossom("bl", pet, core); bark = kit.plain("bark", (.16, .060, .045), rough=.85); bud = ball("bud", kit.plain("budm", (.90, .16, .32), rough=.5), 1, 2); hide(bud); sway = []
    for sx, x0, y0, z0, sc in ((-1, -3.30, .55, 3.22, 1.0), (1, 3.35, .95, 3.30, .92)):
        piv = empty((x0, y0, z0)); sway.append((piv, 0 if sx < 0 else 2.1)); lines = []; tips = []
        main = np.array([[0, 0, 0], [.45, -.05, -.10], [.95, .05, -.36], [1.40, -.02, -.45], [1.85, .05, -.72]]); lines.append((spline([tuple(p) for p in main[:, [0, 2]]], 10), .030, 0.0))
        for q, dx, dz in ((.18, .42, .34), (.32, .30, -.55), (.50, .55, .12), (.62, .22, -.52), (.78, .48, .10), (.90, .26, -.40)):
            M = lines[0][0]; p = np.array(M[int(q * (len(M) - 1))]); e = p + (dx, dz); lines.append((spline([tuple(p), tuple(p + (dx * .45, dz * .70)), tuple(e)], 8), .014, rng.uniform(-.25, .1)))
        for l, r, dy in lines:
            l = np.array(l); y = np.linspace(0, dy, len(l)); C3 = np.column_stack([-sx * l[:, 0] * sc, y, l[:, 1] * sc]); cu = tube("twig", [C3], r * sc, bark, parent=piv)
            for sp in cu.data.splines: sp.points.foreach_set("radius", np.linspace(1.0, .35, len(C3)).astype(np.float32))
            n = 9 if r > .02 else 6
            for i in range(n):
                q = C3[int(len(C3) * (.25 + .75 * (i + rng.random() * .6) / n)) - 1] + rng.normal(0, .055, 3) + (0, -.05, 0); o = tree(B, tuple(q), (math.radians(90) + rng.normal(0, .55), rng.uniform(0, TAU), rng.normal(0, .55)), rng.uniform(.10, .165) * sc, piv); show(o)
            for i in range(3): q = C3[rng.integers(len(C3) // 3, len(C3))] + rng.normal(0, .06, 3); o = inst(bud, tuple(q), scale=(.024, .024, .034), parent=piv); o.hide_render = False
    # petals: resting and falling
    u, v = np.meshgrid(np.linspace(0, 1, 8), np.linspace(-1, 1, 7), indexing="ij"); w = .42 * np.sqrt(np.clip(1 - (1.7 * u - .78) ** 2, .015, 1)); p1 = mesh("fall", np.stack([v * w, u - .5 - .10 * np.exp(-(v / .22) ** 2) * u ** 8, .16 * v ** 2 + .14 * (u - .5) ** 2], -1).reshape(-1, 3), [(i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j) for i in range(7) for j in range(6)], pet, True, None, kit.mix((.95, .34, .46), (1, .76, .80), u.ravel())); hide(p1)
    for _ in range(95):
        x, y = rng.uniform(-3.4, 3.4), rng.uniform(-1.7, 1.6); d = math.hypot(x, y - .35)
        if d < 1.38 or any(math.hypot(x - a, y - b) < c for a, b, c in ((-1.72, .70, .56), (1.76, .85, .52), (1.32, -.42, .39), (-1.36, -.45, .34))): continue
        o = inst(p1, (x, y, .012), (rng.normal(0, .12), rng.normal(0, .12), rng.uniform(0, TAU)), rng.uniform(.07, .12)); o.hide_render = False
    fall = Drift(p1, 54, (-3.3, -1.6, .02), (3.3, 1.8, 3.9), (.06, .115), 6, -1, 1, .30)
    studio_world((1.0, .84, .84), .50, [(-1, (.80, .52, .54)), (0, (.85, .58, .58)), (.25, (.95, .72, .70)), (.5, (1.5, 1.3, 1.25)), (.7, (.85, .55, .55)), (1, (1.2, 1.0, 1.0))])
    kit.sun(42, -40, 2.3, 7, (1, .86, .76)); kit.area("front", (2.8, -5.5, 3.6), (0, .2, .7), 3.5, 120, (1, .88, .86)); point((0, 2.75, 1.0), 26, (1, .72, .62), .5)
    def update(t, cam):
        for p, ph in sway: swing(p, t, 1.4, ph)
        fall.pose(t)
    return dict(centre=(0, .3, 1.48), H=3.45, lens=50, fstop=1.6, elev=8, fill=1.0, focus=(0, -.2, .6), exposure=-.05, samples=14, view="Khronos PBR Neutral", update=update)
