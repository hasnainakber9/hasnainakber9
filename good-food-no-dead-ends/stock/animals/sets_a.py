"""Forest-floor settings for the snail and the hedgehog: damp soil, fallen autumn leaves, moss cushions, twigs,
and an out-of-focus woodland backdrop. All procedural; sizes in metres from the subject's height H."""
import math
import numpy as np
import bpy
import kit

def soil_mat(name="soil", wet=0.0):
    m, N, L = kit._new_mat(name); b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 60.0; n1.inputs["Detail"].default_value = 10; L.new(tc.outputs["Object"], n1.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].color = (0.020, 0.013, 0.008, 1); el[1].color = (0.11, 0.075, 0.045, 1); e = el.new(0.5); e.color = (0.05, 0.034, 0.02, 1)
    L.new(n1.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    vo = N.new("ShaderNodeTexNoise"); vo.inputs["Scale"].default_value = 400.0; vo.inputs["Detail"].default_value = 8; L.new(tc.outputs["Object"], vo.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.001
    L.new(vo.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.9 - 0.4 * wet; b.inputs["Coat Weight"].default_value = 0.3 * wet
    return m

def ground(H, extent=40, res=220, relief=0.25, seed=3):
    rng = np.random.default_rng(seed); from scipy import ndimage
    n = res + 1; f = ndimage.gaussian_filter(rng.normal(size=(n, n)), 6) * 0.25 + ndimage.gaussian_filter(rng.normal(size=(n, n)), 20) * 2.5
    S = H * extent
    def h(x, y):
        i = np.clip(((x / S + 0.5) * res).astype(int), 0, res); j = np.clip(((y / S + 0.5) * res).astype(int), 0, res)
        z = f[j, i] * H * relief
        r = np.hypot(x, y); return z * np.clip(r / (H * 1.5), 0, 1)
    return kit.ground_mesh("ground", S, res, h, soil_mat(wet=0.5)), h

def leaf_shapes(kind, nu=13, nv=9):
    """Outline half-width (0..1) along the midrib u for an oak, a beech and a birch-like leaf."""
    u = np.linspace(0, 1, nu)
    if kind == "oak":
        w = np.sin(np.pi * u) ** 0.7 * (0.75 + 0.25 * np.cos(u * np.pi * 10)) * 0.42
    elif kind == "beech":
        w = np.sin(np.pi * u ** 0.85) ** 0.9 * 0.36
    else:
        w = np.sin(np.pi * u ** 0.7) ** 1.1 * 0.40
    return u, np.maximum(w, 0.01), np.linspace(-1, 1, nv)

AUTUMN = [(0.26, 0.10, 0.025), (0.40, 0.20, 0.04), (0.18, 0.08, 0.025), (0.50, 0.30, 0.07), (0.12, 0.06, 0.025),
          (0.33, 0.14, 0.03), (0.22, 0.15, 0.07), (0.45, 0.12, 0.03)]
DAMP = [(0.075, 0.038, 0.014), (0.11, 0.05, 0.016), (0.055, 0.032, 0.014), (0.15, 0.08, 0.024), (0.09, 0.06, 0.028), (0.045, 0.028, 0.012)]

def leaves(H, n, inner, outer, size=(0.6, 1.2), seed=5, hfn=None, palette=AUTUMN, avoid=None, curl=0.25, name="leaves", wet=0.0):
    """Fallen leaves: curled blades lying on the ground with midrib and vein colour, as one mesh with per-vertex colour.
    size: leaf length range as a multiple of H. avoid: (cx, cy, rx, ry) ellipse to keep clear (where the animal is)."""
    rng = np.random.default_rng(seed); verts = []; faces = []; cols = []
    kinds = ["oak", "beech", "birch"]
    for i in range(n):
        for _ in range(20):
            r = H * (inner + (outer - inner) * rng.random() ** 1.5); a = rng.random() * 2 * math.pi
            cx, cy = r * math.cos(a), r * math.sin(a)
            if avoid is None or ((cx - avoid[0]) / avoid[2]) ** 2 + ((cy - avoid[1]) / avoid[3]) ** 2 > 1: break
        L = H * (size[0] + (size[1] - size[0]) * rng.random()); kind = kinds[rng.integers(3)]
        u, w, v = leaf_shapes(kind); nu, nv = len(u), len(v)
        rot = rng.random() * 2 * math.pi; c1 = (rng.random() - 0.3) * curl; c2 = (rng.random() - 0.5) * curl * 0.8; tw = (rng.random() - 0.5) * 0.4
        base_c = np.array(palette[rng.integers(len(palette))]) * (0.75 + 0.5 * rng.random())
        b0 = len(verts)
        for iu in range(nu):
            for iv in range(nv):
                lx = (u[iu] - 0.5) * L; ly = v[iv] * w[iu] * L
                lz = c1 * (v[iv] ** 2) * w[iu] * L + c2 * (u[iu] - 0.5) ** 2 * L + tw * v[iv] * (u[iu] - 0.5) * L * 0.3
                X = cx + lx * math.cos(rot) - ly * math.sin(rot); Y = cy + lx * math.sin(rot) + ly * math.cos(rot)
                Z = (hfn(np.array([X]), np.array([Y]))[0] if hfn else 0) + lz + H * 0.004 + i * H * 0.00004
                verts.append((X, Y, Z))
                vein = math.exp(-(v[iv] / 0.08) ** 2) * 0.6 + 0.25 * (math.cos((u[iu] * 7 - abs(v[iv]) * 2.5) * math.pi) > 0.9)
                edge = abs(v[iv]) ** 3 * 0.4
                c = base_c * (1 - edge) + np.array((0.09, 0.05, 0.02)) * edge
                cols.append(c * (1 - 0.15 * vein) + np.array((0.55, 0.42, 0.2)) * 0.15 * vein)
        for iu in range(nu - 1):
            for iv in range(nv - 1):
                q = b0 + iu * nv + iv; faces.append((q, q + nv, q + nv + 1, q + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    kit.set_colour(ob, np.asarray(cols))
    m = kit.skin(name + "_mat", rough=0.62 - 0.3 * wet, sss=0.15, sss_radius=(1.0, 0.5, 0.2), sss_scale=H * 0.01, spec=0.35, coat=0.5 * wet, coat_rough=0.2)
    kit.add_bump(m, "noise", 80.0 / H, 0.5, H * 0.003, detail=8); kit.add_bump(m, "wrinkles", 25.0 / H, 0.3, H * 0.002)
    # decay: darker blotches and pale bleached patches over the per-leaf colour
    N_, L_ = m.node_tree.nodes, m.node_tree.links; b_ = N_["Principled BSDF"]; src = b_.inputs["Base Color"].links[0].from_socket
    tc = N_.new("ShaderNodeTexCoord"); nz = N_.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0 / H; nz.inputs["Detail"].default_value = 6
    L_.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N_.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position = 0.35; e[0].color = (0.35, 0.3, 0.25, 1); e[1].position = 0.65; e[1].color = (1.25, 1.2, 1.1, 1)
    L_.new(nz.outputs["Fac"], cr.inputs["Fac"])
    mx = N_.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    L_.new(src, mx.inputs["A"]); L_.new(cr.outputs["Color"], mx.inputs["B"]); L_.new(mx.outputs[2], b_.inputs["Base Color"])
    me.materials.append(m)
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = H * 0.006
    return ob

def moss(H, n, inner, outer, hfn, seed=8, avoid=None, length=0.05, patchy=0.5):
    """Moss cushions: dense short green curves in patches, with a few taller sporophyte stalks."""
    rng = np.random.default_rng(seed)
    pts = rng.random((n * 3, 2)) * 2 - 1; r = np.hypot(pts[:, 0], pts[:, 1]); pts = pts[r < 1] * H * outer
    keep = np.hypot(pts[:, 0], pts[:, 1]) > H * inner
    if avoid is not None: keep &= ((pts[:, 0] - avoid[0]) / avoid[2]) ** 2 + ((pts[:, 1] - avoid[1]) / avoid[3]) ** 2 > 1
    P3 = np.c_[pts, np.zeros(len(pts))]
    dens = kit.vnoise(P3, 1.0 / (H * 1.2), seed) ; keep &= dens > patchy
    pts = pts[keep][:n]; m = len(pts)
    z = hfn(pts[:, 0], pts[:, 1])
    roots = np.c_[pts, z]
    d = np.c_[rng.normal(size=(m, 2)) * 0.25, np.ones(m)]; d /= np.linalg.norm(d, axis=1)[:, None]
    lens = H * length * (0.5 + rng.random(m)) * (0.6 + 0.8 * dens[keep][:m])
    cols = kit.mix((0.05, 0.16, 0.02), (0.22, 0.38, 0.05), rng.random(m) ** 2)
    mat = kit.strand_mat("moss", rough=0.6, sss=0.2)
    return kit.strands("moss", roots, d, lens, H * 0.0035, mat, cols, segs=3, droop=0.1, tip=0.4)

def twigs(H, n, inner, outer, hfn, seed=11, avoid=None):
    rng = np.random.default_rng(seed); B = kit.Body(); m = kit.plain("bark", (0.035, 0.025, 0.017), rough=0.85)
    objs = []
    for i in range(n):
        for _ in range(20):
            r = H * (inner + (outer - inner) * rng.random()); a = rng.random() * 2 * math.pi; cx, cy = r * math.cos(a), r * math.sin(a)
            if avoid is None or ((cx - avoid[0]) / avoid[2]) ** 2 + ((cy - avoid[1]) / avoid[3]) ** 2 > 1: break
        L = H * (1 + 3 * rng.random()); rot = rng.random() * math.pi; rad = H * (0.015 + 0.025 * rng.random())
        p0 = np.array((cx - L / 2 * math.cos(rot), cy - L / 2 * math.sin(rot), 0.0)); p1 = np.array((cx + L / 2 * math.cos(rot), cy + L / 2 * math.sin(rot), 0.0))
        p0[2] = hfn(p0[:1], p0[1:2])[0] + rad * 0.6; p1[2] = hfn(p1[:1], p1[1:2])[0] + rad * 0.6
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=rad, depth=L, location=tuple((p0 + p1) / 2))
        o = bpy.context.object; o.rotation_euler = (0, math.pi / 2 - math.atan2(p1[2] - p0[2], L), rot)
        for p in o.data.polygons: p.use_smooth = True
        o.data.materials.append(m); objs.append(o)
    return objs

def woodland_world(strength=1.0, warm=False):
    """Out-of-focus woodland: dark trunks and green/amber canopy light as soft blotches over a sky gradient."""
    if warm:
        blotch = [(0.05, 0.035, 0.02), (0.25, 0.16, 0.06), (0.55, 0.38, 0.14), (1.4, 1.1, 0.6)]
        return kit.gradient_world((0.55, 0.45, 0.30), (0.30, 0.22, 0.12), (0.06, 0.04, 0.02), strength, blotch)
    blotch = [(0.04, 0.05, 0.03), (0.18, 0.26, 0.10), (0.45, 0.58, 0.25), (1.3, 1.4, 0.9)]
    return kit.gradient_world((0.50, 0.58, 0.42), (0.22, 0.28, 0.15), (0.05, 0.05, 0.03), strength, blotch)

def mossy_ground(H, extent=24, res=260, seed=3, cushion=0.45, clear=None):
    """Damp soil with raised moss cushions: the cushions are part of the ground mesh (green, velvety shader with a fine
    fuzz bump); moss_fuzz() adds real strands on the nearby cushions for the silhouette. clear: (cx, cy, rx, ry) bare patch."""
    rng = np.random.default_rng(seed); from scipy import ndimage
    n = res + 1; S = H * extent
    f = ndimage.gaussian_filter(rng.normal(size=(n, n)), 5) * 0.4 + ndimage.gaussian_filter(rng.normal(size=(n, n)), 18) * 3.0
    mm = ndimage.gaussian_filter(rng.normal(size=(n, n)), 9); mm = (mm - mm.mean()) / mm.std()
    def idx(x, y):
        return np.clip(((y / S + 0.5) * res).round().astype(int), 0, res), np.clip(((x / S + 0.5) * res).round().astype(int), 0, res)
    def mask(x, y):
        j, i = idx(x, y); m = np.clip((mm[j, i] - (1 - cushion) * 0.8) * 2.0, 0, 1)
        if clear is not None:
            m = m * np.clip(((x - clear[0]) / clear[2]) ** 2 + ((y - clear[1]) / clear[3]) ** 2 - 1, 0, 1) ** 0.5
        return m
    def h(x, y):
        j, i = idx(x, y); z = f[j, i] * H * 0.12
        return z * np.clip(np.hypot(x, y) / (H * 1.6), 0, 1) + mask(x, y) * H * 0.10
    g = kit.ground_mesh("ground", S, res, h, None)
    co = np.empty(len(g.data.vertices) * 3); g.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    mk = mask(co[:, 0], co[:, 1])
    nz = kit.vnoise(co, 1 / (H * 0.15), 4)
    soil = kit.mix((0.035, 0.024, 0.014), (0.075, 0.05, 0.03), nz)
    mossc = kit.mix((0.025, 0.07, 0.008), (0.12, 0.24, 0.025), kit.vnoise(co, 1 / (H * 0.12), 5, 4) ** 1.5)
    kit.set_colour(g, kit.mix(soil, mossc, kit.smoothstep(0.1, 0.5, mk)))
    m = kit.skin("ground_mat", rough=0.7, sss=0.0, spec=0.3, coat=0.25, coat_rough=0.25)
    kit.add_bump(m, "noise", 1 / (H * 0.012), 0.6, H * 0.002, detail=6)
    g.data.materials.clear(); g.data.materials.append(m)
    return g, h, mask

def moss_fuzz(H, n, outer, hfn, mask, seed=8, length=0.07):
    rng = np.random.default_rng(seed)
    pts = (rng.random((n * 4, 2)) * 2 - 1) * H * outer; pts = pts[np.hypot(pts[:, 0], pts[:, 1]) < H * outer]
    mk = mask(pts[:, 0], pts[:, 1]); pts = pts[rng.random(len(pts)) < mk ** 2][:n]; m = len(pts)
    roots = np.c_[pts, hfn(pts[:, 0], pts[:, 1]) - H * 0.004]
    d = np.c_[rng.normal(size=(m, 2)) * 0.35, np.ones(m)]; d /= np.linalg.norm(d, axis=1)[:, None]
    lens = H * length * (0.5 + rng.random(m))
    cols = kit.mix((0.03, 0.09, 0.01), (0.18, 0.32, 0.035), rng.random(m) ** 1.5)
    mat = kit.strand_mat("moss", rough=0.6, sss=0.2)
    return kit.strands("moss", roots, d, lens, H * 0.004, mat, cols, segs=3, droop=0.15, tip=0.5)

def coat_follow(m):
    """Let the clear coat follow the same bump as the base layer (wet skin, glossy shells): link Normal -> Coat Normal."""
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if b.inputs["Normal"].is_linked: m.node_tree.links.new(b.inputs["Normal"].links[0].from_socket, b.inputs["Coat Normal"])
