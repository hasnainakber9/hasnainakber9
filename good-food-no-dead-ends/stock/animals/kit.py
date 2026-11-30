"""Modelling kit for the procedural animal stock set (Blender Cycles, real-world metres, subject standing on z = 0).

Bodies are signed distance fields (smooth unions of ellipsoids and round cones, smooth subtractions) meshed with
marching cubes, then coloured per vertex in numpy (spots, stripes, gradients). On top: wet eyes with real irises and
pupils, fur/spines as Cycles curves with per-strand colour, feather blades for wings and tails, and a plumage shader.
Everything is generated here: no downloaded models, textures, HDRIs or AI generators.
"""
import math, os
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

# ====================================================================== SDF primitives (numpy, points P: (n, 3))
def _rot(r):
    if r is None: return np.eye(3)
    r = np.asarray(r, float)
    if r.shape == (3, 3): return r
    from mathutils import Euler
    return np.array(Euler([math.radians(x) for x in r], "XYZ").to_matrix())

def sphere(c, r):
    c = np.asarray(c, float)
    return (lambda P: np.linalg.norm(P - c, axis=1) - r), (c - r, c + r)

def ellipsoid(c, radii, rot=None):
    """Inigo Quilez' ellipsoid bound. rot: euler degrees (XYZ) or a 3x3 matrix (local -> world)."""
    c = np.asarray(c, float); R = np.asarray(radii, float); M = _rot(rot)
    def f(P):
        q = (P - c) @ M
        k0 = np.linalg.norm(q / R, axis=1); k1 = np.linalg.norm(q / (R * R), axis=1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-12)
    e = np.abs(M) @ R
    return f, (c - e, c + e)

def cone(a, b, ra, rb):
    """Round cone (capsule with different end radii) from a to b."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    ba = b - a; l2 = ba @ ba; rr = ra - rb; a2 = l2 - rr * rr; il2 = 1.0 / l2
    def f(P):
        pa = P - a; y = pa @ ba; z = y - l2
        x = pa * l2 - y[:, None] * ba; x2 = np.einsum("ij,ij->i", x, x); y2 = y * y * l2; z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d1 = np.sqrt(x2 + z2) * il2 - rb; d0 = np.sqrt(x2 + y2) * il2 - ra
        dm = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - ra
        return np.where(np.sign(z) * a2 * z2 > k, d1, np.where(np.sign(y) * a2 * y2 < k, d0, dm))
    lo = np.minimum(a - ra, b - rb); hi = np.maximum(a + ra, b + rb)
    return f, (lo, hi)

def box(c, half, rot=None, round_=0.0):
    c = np.asarray(c, float); h = np.asarray(half, float) - round_; M = _rot(rot)
    def f(P):
        q = np.abs((P - c) @ M) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - round_
    e = np.abs(M) @ (h + round_)
    return f, (c - e, c + e)

def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)

def smax(a, b, k):
    return -smin(-a, -b, k)

class Body:
    """A list of SDF operations applied in order: add (smooth union), sub (smooth subtraction), cut (intersection).
    Every added primitive carries a label; label weights at the surface drive colouring."""
    def __init__(self): self.ops = []
    def add(self, prim, label="body", k=0.0):  self.ops.append(("add", prim, label, k)); return self
    def sub(self, prim, k=0.0):                self.ops.append(("sub", prim, None, k)); return self
    def cut(self, prim, k=0.0):                self.ops.append(("cut", prim, None, k)); return self
    def tube(self, pts, radii, label="body", k=0.0, kj=None):
        """A tapered tube through points (round cones end to end, joints blended by kj)."""
        for i in range(len(pts) - 1):
            self.add(cone(pts[i], pts[i + 1], radii[i], radii[i + 1]), label, k if i == 0 else (kj if kj is not None else 0.0))
        return self
    def bounds(self):
        lo = np.full(3, 1e9); hi = np.full(3, -1e9)
        for op, (f, (l, h)), lab, k in self.ops:
            if op == "add": lo = np.minimum(lo, l); hi = np.maximum(hi, h)
        return lo, hi
    def eval(self, P):
        d = None
        for op, (f, _), lab, k in self.ops:
            v = f(P)
            if d is None: d = v
            elif op == "add": d = smin(d, v, k)
            elif op == "sub": d = smax(d, -v, k)
            else: d = smax(d, v, k)
        return d
    def labels(self, P, width):
        """Soft label weights at points P: each added primitive pulls its label in exp(-distance / width)."""
        W = {}
        best = np.full(len(P), 1e9)
        ds = []
        for op, (f, _), lab, k in self.ops:
            if op != "add": continue
            v = np.maximum(f(P), 0); ds.append((lab, v)); best = np.minimum(best, v)
        for lab, v in ds:
            W[lab] = W.get(lab, 0) + np.exp(-(v - best) / width)
        tot = sum(W.values())
        return {k: v / tot for k, v in W.items()}

# ====================================================================== meshing
def _taubin(V, F, it=8, lam=0.5, mu=-0.53):
    from scipy import sparse
    n = len(V); i = np.concatenate([F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]); j = np.concatenate([F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]])
    A = sparse.coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)).tocsr(); A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    for _ in range(it):
        for s in (lam, mu):
            V = V + s * (A @ V / deg[:, None] - V)
    return V

def mesh(name, body, voxel, smooth=8, pad=None, parent=None):
    """Mesh a Body by marching cubes at the given voxel size (metres); returns the object and its vertex positions/normals."""
    from skimage.measure import marching_cubes
    lo, hi = body.bounds()
    pad = pad if pad is not None else voxel * 3 + max([k for op, _, _, k in body.ops] + [0]) * 0.5   # smooth unions bulge past the primitives
    lo = lo - pad; hi = hi + pad
    shape = np.ceil((hi - lo) / voxel).astype(int) + 1
    xs = [lo[i] + np.arange(shape[i]) * voxel for i in range(3)]
    vol = np.empty(shape, np.float32)
    for ix in range(0, shape[0], 16):   # slabs keep memory small
        X, Y, Z = np.meshgrid(xs[0][ix:ix + 16], xs[1], xs[2], indexing="ij")
        vol[ix:ix + 16] = body.eval(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)).reshape(X.shape)
    V, F, _, _ = marching_cubes(vol, 0.0, spacing=(voxel,) * 3, gradient_direction="ascent")
    V = V + lo
    if smooth: V = _taubin(V, F, smooth)
    # outward winding check
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g = V[F].mean(1)
    dd = body.eval(g + fn / (np.linalg.norm(fn, axis=1)[:, None] + 1e-12) * voxel * 0.5)
    if (dd < 0).mean() > 0.5: F = F[:, ::-1]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    N = np.empty(len(V) * 3); me.vertices.foreach_get("normal", N)
    return ob, V, N.reshape(-1, 3)

def set_colour(ob, rgb, name="col"):
    me = ob.data; a = me.color_attributes.get(name) or me.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([np.clip(rgb, 0, None), np.ones((len(rgb), 1))], 1).astype(np.float32)
    a.data.foreach_set("color", rgba.ravel())

def set_attr(ob, vals, name):
    me = ob.data; a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(vals, np.float32))

def subsurf(ob, levels=1):
    m = ob.modifiers.new("subsurf", "SUBSURF"); m.levels = levels; m.render_levels = levels
    m.use_limit_surface = False   # the limit-surface evaluator costs ~100 kB per vertex on marching-cubes meshes (17k verts -> 1.8 GB)
    return m

# ====================================================================== noise in numpy (for colour patterns)
def vnoise(P, scale, seed=0, octaves=3):
    """Smooth value noise in 3D (trilinear on a hashed lattice), roughly 0..1."""
    rng = np.random.default_rng(seed); tab = rng.random(4096); out = np.zeros(len(P)); amp = 1.0; tot = 0
    for o in range(octaves):
        q = P * scale * (2 ** o) + o * 17.3; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
        def h(dx, dy, dz): return tab[((i[:, 0] + dx) * 73856093 ^ (i[:, 1] + dy) * 19349663 ^ (i[:, 2] + dz) * 83492791) % 4096]
        c = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    c = c + w * h(dx, dy, dz)
        out += c * amp; tot += amp; amp *= 0.5
    return out / tot

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def mix(a, b, t):
    a = np.asarray(a, float); b = np.asarray(b, float); t = np.asarray(t, float)
    if t.ndim == 1: t = t[:, None]
    return a * (1 - t) + b * t

# ====================================================================== materials
def _new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree.nodes, m.node_tree.links

def skin(name, rough=0.45, sss=0.1, sss_radius=(1.0, 0.4, 0.2), sss_scale=0.002, coat=0.0, coat_rough=0.1, sheen=0.0,
         sheen_rough=0.4, ior=1.45, spec=0.5, rough_attr=None, thin_film=0.0, transmission=0.0, colour_attr="col"):
    """Principled skin/shell/plumage material whose base colour is the mesh's per-vertex 'col' attribute."""
    m, N, L = _new_mat(name); b = N["Principled BSDF"]
    at = N.new("ShaderNodeAttribute"); at.attribute_name = colour_attr; L.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if rough_attr:
        ra = N.new("ShaderNodeAttribute"); ra.attribute_name = rough_attr; L.new(ra.outputs["Fac"], b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = sss_radius; b.inputs["Subsurface Scale"].default_value = sss_scale
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = sheen_rough
    b.inputs["IOR"].default_value = ior; b.inputs["Specular IOR Level"].default_value = spec
    if thin_film:
        try: b.inputs["Thin Film Thickness"].default_value = thin_film; b.inputs["Thin Film IOR"].default_value = 1.5
        except KeyError: pass
    if transmission: b.inputs["Transmission Weight"].default_value = transmission
    return m

def add_bump(m, kind, scale, strength, dist, stretch=(1, 1, 1), coord="Object", detail=4.0):
    """Chain a procedural relief onto a material's normal: noise | pores | scales | feathers | wrinkles."""
    nt = m.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
    L.new(tc.outputs[coord], mp.inputs["Vector"]); v = mp.outputs[0]
    if kind == "noise":
        t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail; L.new(v, t.inputs["Vector"]); h = t.outputs["Fac"]
    elif kind == "pores":
        t = N.new("ShaderNodeTexVoronoi"); t.inputs["Scale"].default_value = scale; L.new(v, t.inputs["Vector"])
        r = N.new("ShaderNodeMapRange"); r.inputs["From Max"].default_value = 0.25; L.new(t.outputs["Distance"], r.inputs["Value"]); h = r.outputs["Result"]
    elif kind in ("scales", "feathers"):
        t = N.new("ShaderNodeTexVoronoi"); t.feature = "DISTANCE_TO_EDGE" if kind == "scales" else "F1"; t.inputs["Scale"].default_value = scale
        t.inputs["Randomness"].default_value = 0.7; L.new(v, t.inputs["Vector"])
        r = N.new("ShaderNodeMapRange"); r.inputs["From Max"].default_value = 0.2 if kind == "scales" else 0.6; L.new(t.outputs["Distance"], r.inputs["Value"]); h = r.outputs["Result"]
    else:  # wrinkles: stretched noise ridges
        t = N.new("ShaderNodeTexWave"); t.inputs["Scale"].default_value = scale; t.inputs["Distortion"].default_value = 6.0; t.inputs["Detail"].default_value = 3
        L.new(v, t.inputs["Vector"]); h = t.outputs["Fac"]
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = dist
    L.new(h, bp.inputs["Height"])
    if b.inputs["Normal"].is_linked: L.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"]); return bp

def plain(name, colour, rough=0.5, metallic=0.0, coat=0.0, transmission=0.0, ior=1.45, sss=0.0, alpha=1.0):
    m, N, L = _new_mat(name); b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metallic
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Transmission Weight"].default_value = transmission; b.inputs["IOR"].default_value = ior
    b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Alpha"].default_value = alpha
    return m

def hair_mat(name, rough=0.3, radial=0.3, coat=0.0, colour_attr="col"):
    """Principled Hair whose colour comes from the per-strand 'col' attribute."""
    m, N, L = _new_mat(name)
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); h = N.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "COLOR"
    at = N.new("ShaderNodeAttribute"); at.attribute_name = colour_attr; L.new(at.outputs["Color"], h.inputs["Color"])
    h.inputs["Roughness"].default_value = rough; h.inputs["Radial Roughness"].default_value = radial
    try: h.inputs["Coat"].default_value = coat
    except KeyError: pass
    L.new(h.outputs[0], out.inputs["Surface"]); return m

def strand_mat(name, rough=0.45, sss=0.0, colour_attr="col", coat=0.0):
    """Principled BSDF on curves (for spines, quills, grass): reads per-strand colour; Intercept gives root->tip."""
    m, N, L = _new_mat(name); b = N["Principled BSDF"]
    at = N.new("ShaderNodeAttribute"); at.attribute_name = colour_attr; L.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Coat Weight"].default_value = coat
    return m

# ====================================================================== surface sampling, fur, spines
def surface_samples(ob, n, seed=0, mask=None):
    """n points on the mesh surface (world space), area-weighted; mask(P, N) -> 0..1 density keeps some of them.
    Returns points, normals, triangle ids."""
    dg = bpy.context.evaluated_depsgraph_get(); oe = ob.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(oe.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    tri = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
    oe.to_mesh_clear()
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]; cr = np.cross(b - a, c - a); ar = np.linalg.norm(cr, axis=1) + 1e-30; nrm = cr / ar[:, None]
    rng = np.random.default_rng(seed); m = int(n * 2.5) if mask else n
    t = rng.choice(len(tri), m, p=ar / ar.sum()); u, v = rng.random(m), rng.random(m); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = a[t] + (b[t] - a[t]) * u[:, None] + (c[t] - a[t]) * v[:, None]; Nn = nrm[t]
    if mask:
        keep = rng.random(m) < np.clip(mask(P, Nn), 0, 1); P, Nn, t = P[keep][:n], Nn[keep][:n], t[keep][:n]
    return P, Nn, t

def strands(name, roots, dirs, lengths, radius, mat, colours, segs=4, curl=None, droop=0.0, tip=0.15, parent=None, radius_root=None):
    """Curves from roots along dirs (unit), length per strand, tapering to tip*radius; curl(u) -> extra offset direction
    as (n, 3) per segment fraction (callable (u)->(n,3)), droop pulls toward -z. colours: (n,3)."""
    n = len(roots); us = np.linspace(0, 1, segs)
    pts = np.empty((n, segs, 3))
    for k, u in enumerate(us):
        off = dirs * (lengths * u)[:, None]
        if curl is not None: off = off + curl(u) * lengths[:, None] * u * u
        off[:, 2] -= droop * lengths * u * u
        pts[:, k] = roots + off
    cv = bpy.data.hair_curves.new(name); cv.add_curves([segs] * n)
    cv.position_data.foreach_set("vector", pts.astype(np.float32).ravel())
    r0 = radius_root if radius_root is not None else radius
    rad = np.tile((r0 * (1 - us) + radius * us) * (1 - (1 - tip) * us ** 1.5), n).astype(np.float32)
    ra = cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", rad)
    ca = cv.attributes.new("col", "FLOAT_COLOR", "CURVE")
    ca.data.foreach_set("color", np.concatenate([np.clip(colours, 0, None), np.ones((n, 1))], 1).astype(np.float32).ravel())
    cv.materials.append(mat)
    ob = bpy.data.objects.new(name, cv); bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def comb(P, Nn, flow, lift=0.25, jitter=0.2, seed=0):
    """Fur direction: the flow field (n,3) projected onto the surface, lifted off it by `lift`, with random jitter."""
    rng = np.random.default_rng(seed)
    t = flow - Nn * np.einsum("ij,ij->i", flow, Nn)[:, None]; t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    d = t * (1 - lift) + Nn * lift + rng.normal(size=P.shape) * jitter
    return d / (np.linalg.norm(d, axis=1)[:, None] + 1e-12)

# ====================================================================== eyes
def eye(name, centre, radius, look, iris=((0.5, 0.3, 0.05), (0.2, 0.1, 0.02)), pupil="round", pupil_size=0.45,
        sclera=None, iris_size=0.85, rim=(0.02, 0.015, 0.01), parent=None, subdiv=5, seed=0):
    """A glossy eyeball: iris (radial streaks, darker rim), pupil (round | vslit | hslit), clear wet coat.
    iris_size is the iris angular radius as a fraction of the visible hemisphere; sclera None = all iris (birds, frogs)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    f = Vector(look).normalized(); up = Vector((0, 0, 1)) if abs(f.z) < 0.9 else Vector((0, 1, 0))
    x = up.cross(f).normalized(); z = f.cross(x)
    ob.matrix_world = Matrix.Translation(Vector(centre)) @ Matrix((x, f, z)).transposed().to_4x4()
    if parent: ob.parent = parent; ob.matrix_parent_inverse = parent.matrix_world.inverted()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) / radius
    th = np.arccos(np.clip(co[:, 1], -1, 1)) / (math.pi / 2)     # 0 at the front pole, 1 at the equator
    ang = np.arctan2(co[:, 2], co[:, 0])
    rng = np.random.default_rng(seed); streak = np.interp(ang, np.linspace(-math.pi, math.pi, 97), rng.random(97))
    t = np.clip(th / iris_size, 0, 1)
    c = mix(iris[0], iris[1], smoothstep(0.2, 1.0, t)) * (0.75 + 0.5 * streak)[:, None]
    c = mix(c, rim, smoothstep(0.85, 1.0, t))
    if sclera is not None: c = np.where((th > iris_size)[:, None], np.asarray(sclera, float), c)
    else: c = np.where((th > iris_size)[:, None], np.asarray(rim, float), c)
    if pupil == "vslit": pd = np.hypot(co[:, 0] / 0.32, co[:, 2] / 1.0)
    elif pupil == "hslit": pd = np.hypot(co[:, 0] / 1.0, co[:, 2] / 0.45)
    else: pd = np.hypot(co[:, 0], co[:, 2])
    pm = smoothstep(pupil_size * 0.72, pupil_size * 0.78, pd)
    c = mix(np.full_like(c, 0.004), c, pm * (co[:, 1] > 0) + (co[:, 1] <= 0))
    set_colour(ob, c)
    m = skin(name + "_mat", rough=0.25, sss=0.0, coat=1.0, coat_rough=0.01, ior=1.38, spec=0.6)
    me.materials.append(m)
    return ob

# ====================================================================== feathers
def feather_mesh(name, items, mat, parent=None):
    """items: dicts with root, dir, side (unit vectors), length, width, curve (bend toward -normal), colour fn(u, v)->rgb or rgb,
    asym (vane asymmetry), notch. Each feather is a curved blade with a raised rachis; one mesh, per-vertex colour."""
    verts = []; faces = []; cols = []
    nu, nv = 14, 7
    for it in items:
        r = np.asarray(it["root"], float); d = np.asarray(it["dir"], float); d /= np.linalg.norm(d)
        s = np.asarray(it["side"], float); s = s - d * (s @ d); s /= np.linalg.norm(s); nrm = np.cross(d, s)
        Lh, W, bend = it["length"], it["width"], it.get("curve", 0.08); asym = it.get("asym", 0.0); col = it["colour"]
        base = len(verts)
        for i in range(nu):
            u = i / (nu - 1)
            w = W * (np.sin(math.pi * min(1, u * 1.15) ** 0.7) * (1 - 0.2 * u)) if u < 0.98 else W * 0.05
            w = max(w, W * 0.04)
            c = r + d * Lh * u + nrm * (-bend * Lh * u * u)
            for j in range(nv):
                v = j / (nv - 1) * 2 - 1
                ww = w * (1 + asym * np.sign(v)) * 0.5
                p = c + s * ww * v + nrm * (Lh * 0.012 * (1 - abs(v)) ** 4 + Lh * 0.02 * v * v * 0.3)
                verts.append(p)
                cols.append(col(u, v) if callable(col) else col)
        for i in range(nu - 1):
            for j in range(nv - 1):
                a0 = base + i * nv + j; faces.append((a0, a0 + 1, a0 + nv + 1, a0 + nv))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    set_colour(ob, np.asarray(cols, float)); me.materials.append(mat)
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = min(it["length"] for it in items) * 0.01; so.offset = 0
    return ob

def feather_mat(name, sheen=0.4, rough=0.55, thin_film=0.0):
    m = skin(name, rough=rough, sss=0.05, sss_scale=0.001, sheen=sheen, sheen_rough=0.35, thin_film=thin_film)
    # barbs: fine stripes across the vane
    add_bump(m, "wrinkles", 400.0, 0.25, 0.0004, coord="UV" if False else "Object")
    return m

# ====================================================================== camera, orbit, render
def camera(centre, H, lens=85, fstop=4.0, elev=20.0, fill=0.5, res=(1920, 1080), dist=None, sensor=36.0):
    sc = bpy.context.scene; W, Hpx = res
    cd = bpy.data.cameras.new("cam"); cd.lens = lens; cd.sensor_width = sensor
    cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    vfov = 2 * math.atan(sensor * Hpx / W / 2 / lens)
    d = dist or (H / fill) / 2 / math.tan(vfov / 2)
    el = math.radians(elev); c = Vector(centre)
    cam.location = c + Vector((0, -d * math.cos(el), d * math.sin(el)))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = (c - cam.location).length
    cd.clip_start = d * 0.01; cd.clip_end = d * 400
    return cam

def orbit(cam, centre, frames, start_angle=0.0, degrees=360.0):
    sc = bpy.context.scene
    piv = bpy.data.objects.new("orbit", None); sc.collection.objects.link(piv); piv.location = centre
    bpy.context.view_layer.update()   # so piv.matrix_world holds the location before it is inverted below
    cam.parent = piv; cam.matrix_parent_inverse = Matrix.Translation(Vector(centre)).inverted()   # matrix_world is stale until a depsgraph update
    piv.rotation_euler = (0, 0, math.radians(start_angle)); piv.keyframe_insert("rotation_euler", index=2, frame=1)
    piv.rotation_euler = (0, 0, math.radians(start_angle + degrees)); piv.keyframe_insert("rotation_euler", index=2, frame=frames + 1)
    linear(piv); return piv

def linear(ob):
    act = ob.animation_data.action
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    except AttributeError:
        for fc in act.fcurves:
            for k in fc.keyframe_points: k.interpolation = "LINEAR"

def render_settings(res, samples, exposure=0.0, look="AgX - Medium High Contrast"):
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.fps = 25
    c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.015
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 10; c.transmission_bounces = 10; c.transparent_max_bounces = 16
    c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 0.5
    sc.cycles_curves.shape = "THICK"; sc.cycles_curves.subdivisions = 2
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = look; sc.view_settings.exposure = exposure
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "8"
    r.use_persistent_data = True

def world(name="world"):
    w = bpy.data.worlds.new(name); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    return w, w.node_tree.nodes, w.node_tree.links

def gradient_world(top, horizon, bottom=None, strength=1.0, blotch=None):
    """A sky/backdrop that varies with direction (z): bottom -> horizon -> top; optional soft colour blotches
    (list of rgb) so the out-of-focus background has some structure."""
    w, N, L = world("grad"); tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].position = 0.0; el[0].color = (*(bottom or horizon), 1); el[1].position = 1.0; el[1].color = (*top, 1)
    e = el.new(0.5); e.color = (*horizon, 1)
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
    L.new(sep.outputs["Z"], mr.inputs["Value"]); L.new(mr.outputs["Result"], cr.inputs["Fac"])
    col = cr.outputs["Color"]
    if blotch:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0; nz.inputs["Detail"].default_value = 4; L.new(tc.outputs["Generated"], nz.inputs["Vector"])
        c2 = N.new("ShaderNodeValToRGB"); e2 = c2.color_ramp.elements; e2[0].color = (*blotch[0], 1); e2[1].color = (*blotch[-1], 1)
        for i, bc in enumerate(blotch[1:-1]): e2.new((i + 1) / (len(blotch) - 1)).color = (*bc, 1)
        L.new(nz.outputs["Fac"], c2.inputs["Fac"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        L.new(col, mx.inputs["A"]); L.new(c2.outputs["Color"], mx.inputs["B"]); col = mx.outputs[2]
    bg = N["Background"]; bg.inputs["Strength"].default_value = strength; L.new(col, bg.inputs["Color"])
    return w

def sun(elev_deg, az_deg, strength=4.0, angle_deg=1.0, colour=(1, 0.96, 0.9)):
    l = bpy.data.lights.new("sun", "SUN"); l.energy = strength; l.angle = math.radians(angle_deg); l.color = colour
    o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o)
    e, a = math.radians(elev_deg), math.radians(az_deg)
    d = Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); return o

def area(name, loc, target, size, power, colour=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.energy = power; l.color = colour
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o

def ground_mesh(name, size, res, height_fn, mat):
    """A displaced grid (height_fn(x, y) -> z, numpy) with smooth shading."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size); g = bpy.context.object; g.name = name
    co = np.empty(len(g.data.vertices) * 3); g.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    co[:, 2] = height_fn(co[:, 0], co[:, 1]); g.data.vertices.foreach_set("co", co.ravel()); g.data.update()
    for p in g.data.polygons: p.use_smooth = True
    g.data.materials.append(mat); return g
