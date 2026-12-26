"""Parts shared by the seasonal and evergreen sets: flat cut shapes, tubes, turned shapes, lanterns, hearts, stars, drifting flakes.
Sets are built facing the camera, which looks along +y; x is right, z is up. Everything is generated here."""
import math
import numpy as np
import bpy
import kit
from mathutils import Vector
TAU = 2 * math.pi

def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob
def empty(loc=(0, 0, 0), parent=None, name="pivot"):
    o = link(bpy.data.objects.new(name, None), parent); o.location = loc; return o
def inst(ob, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    o = link(bpy.data.objects.new(ob.name, ob.data), parent); o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3 if np.isscalar(scale) else scale; return o
def tree(ob, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    """Linked copy of an object with all its children."""
    o = link(bpy.data.objects.new(ob.name, ob.data), parent); o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3 if np.isscalar(scale) else scale
    for c in ob.children: k = tree(c, c.location, c.rotation_euler, tuple(c.scale), o); k.color = c.color
    return o
def hide(ob):
    ob.hide_render = True
    for c in ob.children: hide(c)
    return ob
def mesh(name, V, F, mat, smooth=True, parent=None, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], [list(map(int, f)) for f in F]); me.update()
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth)); me.materials.append(mat); ob = link(bpy.data.objects.new(name, me), parent)
    if col is not None: kit.set_colour(ob, np.asarray(col, float))
    return ob
def lathe(name, prof, mat, n=48, smooth=True, parent=None, flute=None, col=None, turn=0.0):
    """Turned shape from (radius, z) pairs; n=8 with smooth=False gives an eight-sided lantern. flute(angle, i) scales the radius."""
    prof = np.asarray(prof, float); a = np.arange(n) / n * TAU + turn; m = len(prof)
    R = prof[:, 0][:, None] * (np.ones((m, n)) if flute is None else flute(a[None], prof[:, 1][:, None]) * np.ones((m, n)))
    V = np.stack([R * np.cos(a), R * np.sin(a), np.repeat(prof[:, 1][:, None], n, 1)], -1).reshape(-1, 3)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    c = None if col is None else np.repeat(np.array([col(z) for z in prof[:, 1]]), n, 0)
    ob = mesh(name, V, F, mat, smooth, parent, c)
    return ob
def spline(prof, k=12):
    """Smooth curve through profile points."""
    from scipy.interpolate import PchipInterpolator
    p = np.asarray(prof, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); u = np.linspace(0, s[-1], k * (len(p) - 1) + 1)
    return np.stack([PchipInterpolator(s, p[:, i])(u) for i in range(p.shape[1])], 1)

def cut(name, loops, depth, mat, bevel=0.0, loc=(0, 0, 0), parent=None, flat=False, bevel_res=2, spin=0.0):
    """A sheet cut to 2D outlines (inner loops become holes), standing upright and facing the camera (flat=True lies down)."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = depth / 2; cu.bevel_depth = bevel; cu.bevel_resolution = bevel_res
    for L in loops:
        L = np.asarray(L, float); s = cu.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = True
        s.points.foreach_set("co", np.concatenate([L, np.zeros((len(L), 1)), np.ones((len(L), 1))], 1).astype(np.float32).ravel())
    cu.materials.append(mat); ob = link(bpy.data.objects.new(name, cu), parent); ob.location = loc
    ob.rotation_euler = (0, 0, spin) if flat else (math.pi / 2, spin, 0); return ob
def tube(name, lines, r, mat, closed=False, loc=(0, 0, 0), parent=None, upright=True, res=3):
    """Round wire along 2D (upright) or 3D polylines."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    for L in lines:
        L = np.asarray(L, float)
        if L.shape[1] == 2: L = np.stack([L[:, 0], np.zeros(len(L)), L[:, 1]], 1)
        s = cu.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = closed; s.use_smooth = True
        s.points.foreach_set("co", np.concatenate([L, np.ones((len(L), 1))], 1).astype(np.float32).ravel())
    cu.materials.append(mat); ob = link(bpy.data.objects.new(name, cu), parent); ob.location = loc; return ob
def circle(r, n=64, c=(0, 0), a0=0.0, a1=TAU, end=False):
    a = np.linspace(a0, a1, n, endpoint=end); return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)
def star2d(k, R, r, rot=math.pi / 2, c=(0, 0)):
    a = np.arange(2 * k) * math.pi / k + rot; q = np.where(np.arange(2 * k) % 2 == 0, R, r); return np.stack([c[0] + q * np.cos(a), c[1] + q * np.sin(a)], 1)
def crescent2d(R=1.0, bite=0.80, shift=0.36, n=90, rot=0.0):
    """Outer circle minus a smaller one pushed toward +x."""
    d = shift; x = (R * R - bite * bite + d * d) / (2 * d); y = math.sqrt(max(R * R - x * x, 1e-9)); a = math.atan2(y, x); b = math.atan2(y, x - d)
    P = np.concatenate([circle(R, n, (0, 0), a, TAU - a, True), circle(bite, n, (d, 0), TAU - b, b, True)[1:-1]]); c, s = math.cos(rot), math.sin(rot); return P @ np.array([[c, s], [-s, c]])
def arch2d(w, h, spring, n=40, lobes=0, base=0.0):
    """Pointed keel arch, half-width w, total height h, straight up to `spring`; lobes > 0 scallops the curve."""
    u = np.linspace(0, 1, n * max(1, lobes)); hh = h - spring
    x = w * (1 - u ** 2.1) ** .62 * (1 - .10 * np.sin(np.pi * u) ** 2 * u); z = spring + hh * (u ** .92 * (1 - .16 * np.sin(np.pi * u ** 1.5)))
    P = np.stack([x, z], 1)
    if lobes:
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; Nn = np.stack([T[:, 1], -T[:, 0]], 1); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s /= s[-1]
        P = P + Nn * (np.abs(np.sin(np.pi * lobes * s)) - .3)[:, None] * w * .055 * np.minimum(1, (1 - s) * 8)[:, None]; P[-1] = (0, h)
    R = np.concatenate([[(w, base)], P]); L = R[::-1][1:] * [-1, 1]; return np.concatenate([R, L])

# ---------------------------------------------------------------------- materials
def gold(name="gold", colour=(1.0, .60, .20), rough=.20, bump=0.0):
    m = kit.plain(name, colour, rough=rough, metallic=1.0)
    if bump: kit.add_bump(m, "noise", 14, bump, .02, detail=3)
    return m
def glow(name, colour=None, strength=5.0, attr="col", by_object=False):
    """Light-emitting surface; colour from a vertex attribute, or fixed. by_object multiplies in the object's colour (for twinkling)."""
    m, N, L = kit._new_mat(name)
    for n in list(N): N.remove(n)
    o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength; L.new(e.outputs[0], o.inputs["Surface"])
    if colour is not None: e.inputs["Color"].default_value = (*colour, 1)
    else: a = N.new("ShaderNodeAttribute"); a.attribute_name = attr; L.new(a.outputs["Color"], e.inputs["Color"])
    if by_object:
        i = N.new("ShaderNodeObjectInfo"); q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY"; q.inputs[1].default_value = strength; sp = N.new("ShaderNodeSeparateColor"); L.new(i.outputs["Color"], sp.inputs[0]); L.new(sp.outputs[0], q.inputs[0]); L.new(q.outputs[0], e.inputs["Strength"])
    m.cycles.emission_sampling = "NONE"; return m
def point(loc, power, colour, radius=.15, parent=None, shadow=False):
    l = bpy.data.lights.new("lamp", "POINT"); l.energy = power; l.color = colour; l.shadow_soft_size = radius; l.use_shadow = shadow
    o = link(bpy.data.objects.new("lamp", l), parent); o.location = loc; return o
def gradient_plane(name, x0, x1, z0, z1, y, stops, strength=1.0):
    """Glowing backdrop with a vertical gradient: stops = [(z, rgb), ...]."""
    from scipy.interpolate import PchipInterpolator
    zs = np.linspace(z0, z1, 200); q = PchipInterpolator([s[0] for s in stops], [s[1] for s in stops], axis=0); C = np.clip(q(np.clip(zs, stops[0][0], stops[-1][0])), 0, None)   # smooth, so no line shows where one colour hands over
    V = np.array([(x, y, z) for z in zs for x in (x0, x1)]); F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(zs) - 1)]
    return mesh(name, V, F, glow(name, strength=strength), col=np.repeat(C, 2, 0))
def dim_world(colour, strength=1.0):
    w, N, L = kit.world("fill"); N["Background"].inputs[0].default_value = (*colour, 1); N["Background"].inputs[1].default_value = strength; return w

def studio_world(fill, strength, stops):
    """Soft even fill for matt surfaces; polished metal sees a vertical gradient instead: stops = [(elevation -1..1, rgb), ...]."""
    w, N, L = kit.world("studio"); tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sp.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1
    L.new(sp.outputs["Z"], mr.inputs["Value"]); r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = 0, (*stops[0][1], 1); e[1].position, e[1].color = 1, (*stops[-1][1], 1)
    for z, c in stops[1:-1]: e.new((z + 1) / 2).color = (*c, 1)
    L.new(mr.outputs[0], r.inputs["Fac"]); lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(lp.outputs["Is Glossy Ray"], mx.inputs["Factor"]); mx.inputs["A"].default_value = (*[c * strength for c in fill], 1); L.new(r.outputs["Color"], mx.inputs["B"])
    L.new(mx.outputs[2], N["Background"].inputs[0]); return w

# ---------------------------------------------------------------------- parts
def swing(p, t, amp=4.0, ph=0.0, k=1):
    p.rotation_euler = (math.radians(amp * .45) * math.sin(TAU * k * t + ph + 1.1), math.radians(amp) * math.sin(TAU * k * t + ph), 0)
def fanous(brass, light=(1.0, .42, .07), n=8, name="fanous", strength=1.7, foot=False):
    """Eight-sided arabesque lantern, about 1 tall, hanging from its origin; with foot=True it stands on a plinth .87 below."""
    root = empty(name=name); h, r = .40, .20; z1, z0 = -.36, -.36 - h; q = math.pi / n
    A = lambda pr, **k: lathe(name + "_p", pr, brass, parent=root, **k)
    A([(0.001, z1 + .03), (r * 1.20, z1 + .025), (r * 1.24, z1), (r * 1.10, z1 - .035), (r * .98, z1 - .04)], n=n, smooth=False, turn=q)
    if foot: A([(r * .98, z0 + .04), (r * 1.10, z0 + .035), (r * 1.22, z0), (r * 1.16, z0 - .03), (r * 1.16, z0 - .055), (r * 1.34, z0 - .070), (r * 1.34, z0 - .11), (.001, z0 - .11)], n=n, smooth=False, turn=q)
    else:
        A([(r * .98, z0 + .04), (r * 1.10, z0 + .035), (r * 1.24, z0), (r * 1.18, z0 - .03), (r * .75, z0 - .075), (r * .35, z0 - .11), (r * .16, z0 - .12)], n=n, smooth=False, turn=q)
        A(spline([(r * .16, z0 - .12), (r * .10, z0 - .14), (r * .22, z0 - .17), (r * .08, z0 - .20), (0.001, z0 - .235)], 8), n=24)
    fl = lambda a, z: 1 + .035 * np.cos(a * 16)
    A(spline([(r * .86, z1 + .02), (r * 1.0, z1 + .07), (r * .90, z1 + .13), (r * .48, z1 + .20), (r * .16, z1 + .255), (r * .10, z1 + .285), (r * .20, z1 + .305), (r * .06, z1 + .33), (0.001, z1 + .335)], 8), n=96, flute=fl)
    ring = tube(name + "_ring", [circle(.026, 24)], .0065, brass, closed=True, loc=(0, 0, 0), parent=root); ring.location = (0, 0, -.004)
    w = r * math.sin(q) * .985; ap = r * math.cos(q); hp = h / 2 - .035
    win = arch2d(w * .74, hp * 2 - .03, hp * 1.15, 14); win[:, 1] -= hp - .015
    panel = cut(name + "_pan", [[(-w, -hp), (w, -hp), (w, hp), (-w, hp)], win], .012, brass, .0035); hide(panel)
    # lattice: eight-pointed stars inside each window
    L = []
    for k in (-1.5, -.5, .5, 1.5):
        c = (0, k * w * 1.12 - .012); L.append(star2d(8, w * .56, w * .56 * .765, 0, c))
    lat = tube(name + "_lat", L, .0032, brass, closed=True, res=1); hide(lat)
    for i in range(n):
        a = i * TAU / n; zc = (z0 + z1) / 2
        p = empty((ap * math.sin(a), -ap * math.cos(a), zc), root); p.rotation_euler = (0, 0, a); inst(panel, parent=p, rot=(math.pi / 2, 0, 0)); inst(lat, (0, .010, 0), parent=p)
    post = tube(name + "_post", [[(r * math.sin(a), -r * math.cos(a), z0 + .02), (r * math.sin(a), -r * math.cos(a), z1 - .02)] for a in (np.arange(n) + .5) * TAU / n], .0085, brass, parent=root)
    col = lambda z: tuple(np.array(light) * (.28 + 1.05 * math.exp(-((z - (z0 + h * .42)) / (h * .30)) ** 2)))
    lathe(name + "_glass", [(ap * .90, z) for z in np.linspace(z0 + .02, z1 - .02, 24)], glow(name + "_light", strength=strength), n=n, turn=q, parent=root, col=col)
    return root
def lantern_cn(red, brass, light=(1.0, .10, .02), name="lantern", tassel=True, strength=1.5):
    """Round ribbed paper lantern with a tassel, about 1.5 tall, hanging from its origin."""
    root = empty(name=name); R, H, zc = .36, .27, -.46; v = np.linspace(-1, 1, 41); prof = np.stack([R * (1 - np.abs(v) ** 2.6 * .62), zc + H * v], 1)
    m, N, L = kit._new_mat(name + "_paper"); b = N["Principled BSDF"]; at = N.new("ShaderNodeAttribute"); at.attribute_name = "col"; b.inputs["Base Color"].default_value = (.44, .006, .006, 1); b.inputs["Roughness"].default_value = .42; b.inputs["Coat Weight"].default_value = .25
    L.new(at.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = strength; m.cycles.emission_sampling = "NONE"
    lathe(name + "_body", prof, m, n=144, parent=root, flute=lambda a, z: 1 - .055 * np.abs(np.cos(a * 9)) ** 3, col=lambda z: tuple(np.array(light) * (.10 + .95 * math.exp(-((z - zc + .02) / (H * .62)) ** 2))))
    top, bot = zc + H, zc - H; w = R * .40
    for z, s in ((top, 1), (bot, -1)):
        lathe(name + "_cap", spline([(w * 1.12, z - s * .010), (w * 1.18, z + s * .012), (w * 1.02, z + s * .030), (w * 1.02, z + s * .060), (w * 1.12, z + s * .072), (w * .9, z + s * .086), (0.001, z + s * .088)], 5), brass, parent=root)
    ribs = []
    for i in range(18):
        a = (i + .5) * TAU / 18; rr = prof[:, 0] * 1.004; ribs.append(np.stack([rr * np.cos(a), rr * np.sin(a), prof[:, 1]], 1))
    tube(name + "_rib", ribs, .0042, brass, parent=root, res=1); tube(name + "_cord", [[(0, 0, top + .08), (0, 0, 0)]], .007, brass, parent=root)
    if tassel:
        z = bot - .09; lathe(name + "_bead", spline([(.001, z - .01), (.030, z - .035), (.036, z - .06), (.028, z - .085), (.012, z - .10)], 6), brass, n=24, parent=root)
        rng = np.random.default_rng(3); S = []
        for i in range(70):
            a = rng.random() * TAU; q = math.sqrt(rng.random()); l = .42 + .03 * rng.random(); u = np.linspace(0, 1, 7); rr = .010 + (.020 + .030 * u ** .6) * q; S.append(np.stack([rr * np.cos(a), rr * np.sin(a), z - .095 - u * l], 1))
        tube(name + "_tas", S, .0040, red, parent=root, res=1); tube(name + "_cord2", [[(0, 0, bot - .08), (0, 0, z - .02)]], .006, brass, parent=root)
    return root
def heart_mesh(name, mat, n=56):
    """Plump heart, about 1 tall, facing the camera. A sphere mesh pushed out to the heart surface along each ray: the even
    triangles keep reflections clean, where a voxel surface left ripples in the gloss. n sets the detail (sphere level 5 or 6)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7 if n >= 56 else 6, radius=1); o = bpy.context.object; D, F = _arrays(o); bpy.data.objects.remove(o)
    D = D / np.linalg.norm(D, axis=1, keepdims=True); f = lambda r: ((r * r * (D[:, 0] ** 2 + 2.6 * D[:, 1] ** 2 + D[:, 2] ** 2) - 1) ** 3 - r ** 5 * (D[:, 0] ** 2 + .10 * D[:, 1] ** 2) * D[:, 2] ** 3)
    lo, hi = np.zeros(len(D)), np.full(len(D), 1.6)                    # f < 0 inside; the heart is star-shaped about its middle, so one crossing per ray
    for _ in range(40): m = (lo + hi) / 2; ins = f(m) < 0; lo = np.where(ins, m, lo); hi = np.where(ins, hi, m)
    V = D * lo[:, None] - [0, 0, .12]; V = kit._taubin(V, F, 60) * .42   # soften the cleft and the tip
    return mesh(name, V, F, mat)
def _arrays(o):
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); F = np.empty(len(me.polygons) * 3, int); me.polygons.foreach_get("vertices", F); return V.reshape(-1, 3), F.reshape(-1, 3)
def _inward(V, F): return np.einsum("ij,ij->i", np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), V[F].mean(1)).sum() < 0
def ball(name, mat, r=1.0, sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r); o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return hide(o)

class Drift:
    """n copies of an object drifting through a box and wrapping round: each moves a whole number of box heights per loop,
    shrinking to nothing at both ends so nothing pops. axis +1 rises, -1 falls."""
    def __init__(self, ob, n, lo, hi, size, seed=0, axis=-1, tumble=1, sway=.12, laps=(1,), keep=None, upright=None):
        r = np.random.default_rng(seed); self.lo, self.hi = np.array(lo, float), np.array(hi, float); P = r.random((n * 6, 3)); W = self.lo + P * (self.hi - self.lo)
        if keep is not None: P = P[keep(W)]
        self.P = P[:n]; n = len(self.P); self.s = size[0] + (size[1] - size[0]) * r.random(n) ** 2; self.ph = r.random((n, 4)) * TAU; self.k = r.choice(laps, n); self.tk = r.integers(0, tumble + 1, (n, 3)) * r.choice([-1, 1], (n, 3)); self.axis = axis; self.sway = sway; self.up = upright; self.obs = [inst(ob) for _ in range(n)]
        for o in self.obs: o.hide_render = False
    def pose(self, t):
        u = (self.P[:, 2] + self.axis * self.k * t) % 1.0; X = self.lo + np.stack([self.P[:, 0], self.P[:, 1], u], 1) * (self.hi - self.lo)
        X[:, 0] += self.sway * np.sin(TAU * t + self.ph[:, 0]); X[:, 1] += self.sway * .6 * np.sin(TAU * t + self.ph[:, 1]); s = self.s * np.clip(np.minimum(u, 1 - u) * 12, 1e-3, 1)
        for i, o in enumerate(self.obs): o.location = X[i]; o.scale = (s[i],) * 3; o.rotation_euler = tuple(self.ph[i, 1:] + TAU * self.tk[i] * t) if self.up is None else (self.up * math.sin(TAU * t + self.ph[i, 1]), self.up * math.sin(TAU * t + self.ph[i, 2]), 2.2 * self.up * math.sin(TAU * t + self.ph[i, 3]) + (self.ph[i, 0] - math.pi) * .25)
class Stars:
    """Twinkling points on a plane."""
    def __init__(self, n, x, z, y, size, seed=0, colour=(1, .93, .78), strength=9.0, keep=None):
        r = np.random.default_rng(seed); m = glow("star", colour, strength, by_object=True); b = ball("star", m, 1.0, 2); P = np.stack([r.uniform(*x, n * 3), np.full(n * 3, y), r.uniform(*z, n * 3)], 1)
        if keep is not None: P = P[keep(P)]
        P = P[:n]; s = size[0] + (size[1] - size[0]) * r.random(len(P)) ** 4; self.obs = [inst(b, p, scale=float(q)) for p, q in zip(P, s)]; self.ph = r.random(len(P)) * TAU; self.k = r.integers(1, 4, len(P))
    def pose(self, t):
        v = .62 + .38 * np.sin(TAU * self.k * t + self.ph)
        for o, q in zip(self.obs, v): o.color = (q, q, q, 1)
def show(ob):
    ob.hide_render = False
    for c in ob.children: show(c)
    return ob
def spline_loop(P, k=6):
    """Rounds the corners of a side profile while keeping its two end points."""
    return spline(P, k)
def dome_prof(r, h): return spline([(r, 0), (r * 1.07, h * .13), (r * 1.08, h * .27), (r * .97, h * .43), (r * .73, h * .60), (r * .40, h * .73), (r * .14, h * .84), (r * .035, h * .93), (.001, h)], 7)
def mosque(wall, dome, trim, lit, name="mosque"):
    """Domed hall with four minarets, about 3.4 wide, standing on z = 0 and facing the camera."""
    R = empty(name=name)
    def block(x, y, w, d, h, z=0.0):
        V = [(x + sx * w / 2, y + sy * d / 2, z + sz * h) for sz in (0, 1) for sy in (-1, 1) for sx in (-1, 1)]; mesh(name + "_b", V, [(0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6), (4, 5, 7, 6)], wall, False, R)
        tube(name + "_c", [[(x - w / 2 - .01, y - d / 2 - .01, z + h), (x + w / 2 + .01, y - d / 2 - .01, z + h)]], .016, trim, parent=R)
    def lathed(prof, m, x, y, z, n=64, fl=None): o = lathe(name + "_l", prof, m, n=n, parent=R, flute=fl); o.location = (x, y, z)
    block(0, 0, 1.5, 1.1, .62); block(0, 0, .96, .9, .22, .62); block(-1.12, .1, .78, .9, .44); block(1.12, .1, .78, .9, .44)
    lathed([(.40, 0), (.40, .12)], wall, 0, 0, .84); lathed(dome_prof(.40, .80), dome, 0, 0, .96, fl=lambda a, z: 1 + .012 * np.cos(a * 24))
    for x in (-1.12, 1.12): lathed([(.24, 0), (.24, .08)], wall, x, .1, .44); lathed(dome_prof(.24, .50), dome, x, .1, .52)
    for x in (-.60, .60): lathed([(.10, 0), (.10, .10)], wall, x, -.40, .62); lathed(dome_prof(.10, .24), dome, x, -.40, .72)
    for x, y, h in ((-1.72, .0, 1.95), (1.72, .0, 1.95), (-.82, .5, 2.35), (.82, .5, 2.35)):
        lathed([(.085, 0), (.075, h * .60), (.12, h * .615), (.12, h * .645), (.060, h * .65), (.056, h * .84), (.090, h * .85), (.090, h * .87), (.045, h * .875)], wall, x, y, 0, 24); lathed(dome_prof(.062, h * .16), dome, x, y, h * .87, 24)
    def window(x, y, z, w, h):
        a = arch2d(w, h, h * .55, 10); cut(name + "_w", [a], .012, lit, loc=(x, y, z), parent=R); tube(name + "_wt", [a], .007, trim, loc=(x, y - .008, z), parent=R, res=1)
    window(0, -.553, 0, .15, .46)
    for x in (-.60, -.38, .38, .60): window(x, -.553, .10, .062, .30)
    for x in (-.30, -.10, .10, .30): window(x, -.453, .66, .040, .13)
    for x in (-1.36, -1.12, -.90, .90, 1.12, 1.36): window(x, -.353, .08, .055, .24)
    return R
def rosette(name, r0, R, n, amp, mat, edge=None, parent=None):
    """Pleated paper fan opened to a full circle, facing the camera."""
    k = 2 * n; a = np.arange(k) / k * TAU; V = []
    for r, q in ((r0, .25), (R * .82, 1.0), (R, .92)): V += [(r * math.cos(x) * (1 if r < R or i % 2 == 0 else .955), (amp if i % 2 else -amp) * q, r * math.sin(x) * (1 if r < R or i % 2 == 0 else .955)) for i, x in enumerate(a)]
    V = np.array(V); F = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(2) for i in range(k)]; o = mesh(name, V, F, mat, False, parent)
    if edge: tube(name + "_e", [V[2 * k:]], R * .011, edge, closed=True, parent=o, res=1); tube(name + "_e2", [V[k:2 * k] * [1, 1, 1]], R * .006, edge, closed=True, parent=o, res=1)
    return o
