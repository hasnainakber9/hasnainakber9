"""AI processor on a dark circuit board: light pulses run along the copper into and out of the chip. Every trace carries its own distance
along the path, and the shader draws the pulses from that distance and the loop time, so the pattern returns to itself."""
import math
import numpy as np
import bpy
import kit
from hot.common import *
META = dict(category=19, title="AI chip processor on circuit board with glowing blue data pulses, artificial intelligence technology background, seamless loop, 3D render",
    keywords="artificial intelligence, ai, chip, processor, circuit board, technology, cpu, microchip, semiconductor, data, background, blue, glowing, computer, digital, "
             "seamless loop, 3d render, animation, machine learning, neural network, hardware, electronics, innovation, futuristic, future, motherboard, gpu, computing, "
             "cyber, network, big data, cloud computing, quantum, tech, science, engineering, copy space, looping, motion background, data center, automation, robotics, science fiction")

def strips(paths, w, z):
    """Flat ribbons with mitred corners; returns vertices, faces and distance along each path."""
    V, F, D, I = [], [], [], []; n0 = 0
    for k, P in enumerate(paths):
        P = np.asarray(P, float); T = np.diff(P, axis=0); L = np.linalg.norm(T, axis=1); T = T / L[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); M = np.concatenate([[N[0]], N[:-1] + N[1:], [N[-1]]]); M[1:-1] /= (np.einsum("ij,ij->i", M[1:-1], N[1:]))[:, None] + 1e-9
        # split long runs so the pulse gradient is carried by the vertices' own distance
        s = np.concatenate([[0], np.cumsum(L)]); W_ = w * (1.0 if np.isscalar(w) else 1); V.append(np.concatenate([np.column_stack([P + M * W_, np.full(len(P), z)]), np.column_stack([P - M * W_, np.full(len(P), z)])])); m = len(P)
        F += [(n0 + i, n0 + i + 1, n0 + m + i + 1, n0 + m + i) for i in range(m - 1)]; D.append(np.tile(s, 2)); I.append(np.full(2 * m, k)); n0 += 2 * m
    return np.concatenate(V), F, np.concatenate(D), np.concatenate(I)

def build(preview=False):
    rng = np.random.default_rng(8); C = 1.05                                                  # half-size of the chip's footprint
    paths = []; pins = 15
    for side in range(4):
        for i in range(pins):
            u = (i - (pins - 1) / 2) / ((pins - 1) / 2) * C * .84; sgn = 1 if u >= 0 else -1; r0 = C + .02; a = .25 + .42 * abs(u) / C + rng.uniform(0, .12); spread = (abs(u) * 1.55 + rng.uniform(0, .25)) * sgn
            P = [(u, r0), (u, r0 + a)]; d = abs(spread); P.append((u + sgn * d, r0 + a + d)); run = rng.uniform(.6, 1.6); P.append((P[-1][0], P[-1][1] + run))
            j = rng.uniform(.25, .8) * rng.choice([-1, 1, sgn]); P.append((P[-1][0] + j, P[-1][1] + abs(j))); P.append((P[-1][0], P[-1][1] + rng.uniform(1.0, 6.0))); q = side * math.pi / 2; c, s = math.cos(q), math.sin(q); paths.append(np.array(P) @ np.array([[c, s], [-s, c]]))
    # background copper that carries no data
    dull = []
    for _ in range(210):
        x, y = rng.uniform(-9, 9), rng.uniform(-6, 12)
        if max(abs(x), abs(y)) < 2.2: continue
        a = rng.integers(0, 4) * math.pi / 2; P = [np.array([x, y])]; 
        for k in range(rng.integers(2, 5)): P.append(P[-1] + rng.uniform(.3, 1.6) * np.array([math.cos(a), math.sin(a)])); a += rng.choice([-1, 1]) * math.pi / 4
        if min(max(abs(p[0]), abs(p[1])) for p in P) > 1.9: dull.append(np.array(P))
    board = kit.plain("board", (.0035, .010, .026), rough=.42, coat=.35); bpy.ops.mesh.primitive_plane_add(size=1); b = bpy.context.object; b.scale = (40, 40, 1); b.location = (0, 4, 0); b.data.materials.append(board); kit.add_bump(board, "noise", 60, .12, .01, detail=2)
    copper = kit.plain("copper", (.012, .060, .15), rough=.30, metallic=.8); V, F, _, _ = strips(dull, .013, .004); mesh("dull", V, F, copper, False)
    # live traces: dim copper + pulses drawn from distance and time
    V, F, D, I = strips(paths, .019, .007); live = mesh("live", V, F, kit.plain("tmp", (0, 0, 0)), False); n = len(paths); warm = rng.random(n) < .16; dirn = rng.choice([1, -1], n); kit.set_attr(live, D, "dist"); kit.set_attr(live, rng.random(n)[I], "ph"); kit.set_attr(live, dirn[I].astype(float), "dir"); kit.set_attr(live, warm[I].astype(float), "warm"); kit.set_attr(live, (rng.integers(1, 3, n))[I].astype(float), "laps")
    m, N, L = kit._new_mat("live"); live.data.materials[0] = m; bs = N["Principled BSDF"]; bs.inputs["Base Color"].default_value = (.02, .12, .30, 1); bs.inputs["Metallic"].default_value = .7; bs.inputs["Roughness"].default_value = .3
    def at(k): a = N.new("ShaderNodeAttribute"); a.attribute_name = k; return a.outputs["Fac"]
    def M(op, x, y=None, z=None):
        q = N.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    clock = N.new("ShaderNodeValue"); SP = 2.6                                               # one pulse every 2.6 units; each trace moves by 1 or 2 whole pulses per loop
    x = M("FRACT", M("ADD", M("SUBTRACT", M("MULTIPLY", M("DIVIDE", at("dist"), SP), at("dir")), M("MULTIPLY", clock.outputs[0], at("laps"))), M("ADD", at("ph"), 8.0)))
    tail = M("POWER", x, 7.0); headp = M("POWER", x, 60.0); lvl = M("ADD", M("ADD", M("MULTIPLY", tail, 5.0), M("MULTIPLY", headp, 9.0)), .22)
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(at("warm"), mx.inputs["Factor"]); mx.inputs["A"].default_value = (.02, .36, 1.0, 1); mx.inputs["B"].default_value = (.62, .10, 1.0, 1); L.new(mx.outputs[2], bs.inputs["Emission Color"]); L.new(lvl, bs.inputs["Emission Strength"]); m.cycles.emission_sampling = "NONE"
    # vias at the ends, chip package, gold pads
    ring = lathe("via", [(.016, .004), (.022, .010), (.042, .010), (.046, .004)], gold("viag", (1, .62, .28), .3), n=20); hide(ring); hot = glow("viaglow", (.05, .45, 1.0), 3.0)
    for P in paths: o = inst(ring, (P[-1][0], P[-1][1], 0)); o.hide_render = False
    for P in dull:
        for e in (P[0], P[-1]): o = inst(ring, (e[0], e[1], 0), scale=.8); o.hide_render = False
    def slab(name, hx, hy, z0, z1, r, mat, bev=.02, loc=(0, 0)):
        a = np.linspace(0, math.pi / 2, 7); c = [(sx * (hx - r) + r * math.cos(q + k * math.pi / 2), sy * (hy - r) + r * math.sin(q + k * math.pi / 2)) for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for q in a]
        o = cut(name, [np.array(c)], z1 - z0 - 2 * bev, mat, bev, flat=True); o.location = (loc[0], loc[1], (z0 + z1) / 2); return o
    dark = kit.plain("package", (.010, .016, .030), rough=.38, coat=.3); lid = kit.plain("lid", (.030, .040, .062), rough=.24, metallic=1.0); kit.add_bump(lid, "noise", 30, .02, .01, stretch=(1, 14, 1)); black = kit.plain("ic", (.008, .010, .014), rough=.45); pad = gold("pad", (1, .62, .28), .26)
    slab("sub", C, C, .0, .10, .05, dark); slab("frame", C * .80, C * .80, .10, .20, .07, lid, .025); slab("die", C * .60, C * .60, .20, .235, .05, dark, .010)
    pd = slab("padp", .026, .055, 0, .022, .006, pad, .004); hide(pd)
    for side in range(4):
        for i in range(pins): u = (i - (pins - 1) / 2) / ((pins - 1) / 2) * C * .84; q = side * math.pi / 2; o = inst(pd, (u * math.cos(q) - (C + .035) * math.sin(q), u * math.sin(q) + (C + .035) * math.cos(q), .012), (0, 0, q)); o.hide_render = False
    cy = glow("cyan", (.04, .42, 1.0), 5.5, by_object=True); vi = glow("violet", (.46, .10, 1.0), 4.0, by_object=True); lit = []
    def frame2d(h, r=.05): a = np.linspace(0, math.pi / 2, 7); return np.array([(sx * (h - r) + r * math.cos(q + k * math.pi / 2), sy * (h - r) + r * math.sin(q + k * math.pi / 2)) for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for q in a])
    def ring3(h, z, r, mat, ph): o = tube("ring", [np.column_stack([frame2d(h), np.full(28, z)])], r, mat, closed=True); lit.append((o, ph, .30)); return o
    ring3(C * .66, .204, .010, cy, 0); ring3(C * .90, .104, .007, vi, 1.6); ring3(C * .515, .238, .0045, cy, 2.4)
    # the letters, cut as solid shapes
    h, w, k_ = .235, .20, .066
    A = [(-w, -h), (-w * .33 / 1.0 * .30 - .0, h), (w * .33 * .30, h), (w, -h), (w - k_ * 1.15, -h), (w * .52, -h * .42), (-w * .52, -h * .42), (-w + k_ * 1.15, -h)]; Ah = [(-w * .385, -h * .10), (0, h * .62), (w * .385, -h * .10)]; Il = [(-k_ / 2, -h), (k_ / 2, -h), (k_ / 2, h), (-k_ / 2, h)]; white = glow("letters", (.55, .86, 1.0), 4.2, by_object=True)
    for L_, x in (([A, Ah], -.105), ([Il], .215)): o = cut("letter", [np.array(q, float) * 1.18 for q in L_], .012, white, .003, flat=True, loc=(x, 0, .246)); lit.append((o, .8, .16))
    # die texture: fine glowing ticks round the letters
    tick = []
    for side in range(4):
        for i in range(22):
            u = (i - 10.5) / 10.5 * C * .44; q = side * math.pi / 2; r0, r1 = C * .475, C * (.44 - .05 * rng.random()); tick.append([(u * math.cos(q) - r * math.sin(q), u * math.sin(q) + r * math.cos(q), .2375) for r in (r0, r1)])
    o = tube("ticks", tick, .0035, cy, res=1); lit.append((o, 3.0, .3))
    # other parts on the board
    leg = kit.plain("tin", (.55, .58, .62), rough=.3, metallic=1.0); cap = lathe("cap", spline([(0, .34), (.10, .34), (.125, .325), (.13, .30), (.13, .08), (.118, .06), (.13, .04), (.13, 0)], 5), kit.plain("capm", (.05, .08, .14), rough=.28, metallic=.9), n=40); hide(cap); placed = [(0, 0, 2.3)]
    def free(x, y, r):
        if any(math.hypot(x - a, y - b) < r + c for a, b, c in placed): return False
        placed.append((x, y, r)); return True
    for x, y, a, b_ in ((-3.7, 1.3, .55, .38), (3.8, 2.0, .42, .62), (-3.2, 4.8, .62, .62), (3.4, 5.6, .75, .45), (-5.6, 3.2, .5, .7), (6.0, 4.0, .5, .5), (.3, 5.9, .85, .40), (-4.4, -1.4, .42, .55), (4.6, -1.1, .55, .36), (-6.8, .3, .5, .5), (7.0, 1.2, .5, .7)):
        placed.append((x, y, max(a, b_) + .15)); slab("ic", a, b_, .03, .17, .03, black, .012, (x, y)); 
        for s in (-1, 1):
            for i in range(int(a / .065)): u = (i - (int(a / .065) - 1) / 2) * .13; o = inst(pd, (x + u, y + s * (b_ + .035), .012), scale=(.75, .9, 1)); o.hide_render = False; o.data = pd.data
    for _ in range(400):
        x, y = rng.uniform(-8, 8), rng.uniform(-3, 9)
        if rng.random() < .30 and free(x, y, .17): o = inst(cap, (x, y, 0), scale=rng.uniform(.7, 1.15)); o.hide_render = False
        elif free(x, y, .10):
            q = rng.choice([0, math.pi / 2]); o = slab("smd", .055, .032, .004, .05, .006, black, .005, (x, y)); o.rotation_euler = (0, 0, q)
            for s in (-1, 1): e = slab("end", .014, .034, .003, .052, .005, leg, .004, (x + s * .05 * math.cos(q), y + s * .05 * math.sin(q))); e.rotation_euler = (0, 0, q)
    leds = []; ld = ball("led", glow("led", (.05, .50, 1.0), 9.0, by_object=True), .022, 2)
    for _ in range(300):
        x, y = rng.uniform(-7, 7), rng.uniform(-2.5, 9)
        if free(x, y, .09): o = inst(ld, (x, y, .02)); o.hide_render = False; leds.append((o, rng.random() * TAU, rng.integers(1, 4)))
        if len(leds) >= 46: break
    mote = ball("mote", glow("mote", (.10, .55, 1.0), 5), 1, 1); dust = Drift(mote, 90, (-4, -2.6, .1), (4, 5, 2.8), (.004, .013), 8, +1, 0, .3)
    studio_world((.03, .10, .30), .25, [(-1, (0, 0, 0)), (.0, (.006, .020, .055)), (.12, (.03, .12, .32)), (.35, (.012, .035, .10)), (.62, (.10, .26, .55)), (.72, (.02, .05, .12)), (1, (.05, .12, .28))])
    kit.area("key", (-3.5, -2.0, 5.5), (0, .3, 0), 2.5, 150, (.55, .76, 1.0)); kit.area("rim", (3.8, 6.0, 3.0), (0, .4, 0), 2.0, 210, (.45, .30, 1.0)).visible_glossy = False; kit.area("back", (-4, 9, 4.5), (0, 3, 0), 4.0, 260, (.10, .42, 1.0)).visible_glossy = False; core = point((0, 0, .75), 14, (.10, .48, 1.0), .35); core.visible_glossy = False   # else the lid mirrors it as a disc under the letters
    def update(t, cam):
        clock.outputs[0].default_value = t % 1.0
        for o, ph, a in lit: v = 1 - a + a * math.sin(TAU * t + ph); o.color = (v, v, v, 1)
        for o, ph, k in leds: v = .5 + .5 * math.sin(TAU * k * t + ph); o.color = (v * v, v, v, 1)
        core.data.energy = 14 + 3.5 * math.sin(TAU * t + .4); dust.pose(t)
    return dict(centre=(.0, .55, .12), H=3.0, lens=50, fstop=.40, elev=38, fill=1.0, start=-24, focus=(0, -.1, .2), exposure=.25, samples=14, look="AgX - High Contrast", update=update)
