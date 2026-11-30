"""Monarch butterfly (Danaus plexippus, about 9.5 cm wingspan) resting on a purple coneflower, slowly opening and
closing its wings (two beats per loop, so the loop is seamless). Wings are painted in numpy: orange cells, black
veins, black borders with two rows of white spots, black apex with orange and white spots; slightly translucent,
paler underneath. Fuzzy black body with white spots, clubbed antennae. Garden bokeh with more coneflowers behind."""
import math
import numpy as np
import bpy
import kit
import env
from scipy import ndimage
from skimage.draw import polygon as fill_poly, line as draw_line

META = dict(
    title="Monarch butterfly opening its wings on a purple coneflower, macro 3D render",
    keywords="monarch butterfly, butterfly, insect, coneflower, echinacea, flower, garden, summer, macro, wings, orange, "
             "black, pollinator, pollination, migration, wildlife, animal, nature, spring, bloom, meadow, beauty, delicate, "
             "colourful, close up, biodiversity, conservation, endangered, ecology, biology, entomology, education, "
             "danaus plexippus, nectar, bokeh, depth of field, background, 3d render, cgi, realistic, orbit, 360, "
             "seamless loop, animation",
)

PX = 420   # texture pixels per cm

def _closed(pts, n=400):
    """Closed Catmull-Rom through pts, n samples."""
    P = np.asarray(pts, float); k = len(P); out = []
    for t in np.linspace(0, k, n, endpoint=False):
        i = int(t); u = t - i; p0, p1, p2, p3 = P[(i - 1) % k], P[i % k], P[(i + 1) % k], P[(i + 2) % k]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)

def _paint(outline, veins, root, outer_from, apex=None, hind=False, seed=0):
    """Paint one wing. outline: closed control points (cm); veins: polylines (cm); returns (image rgba linear, bbox)."""
    poly = _closed(outline); x0, y0 = poly.min(0) - 0.1; x1, y1 = poly.max(0) + 0.1
    W, H = int((x1 - x0) * PX), int((y1 - y0) * PX)
    def pix(p): return (np.asarray(p)[..., 1] - y0) * PX, (np.asarray(p)[..., 0] - x0) * PX   # row, col
    inside = np.zeros((H, W), bool); rr, cc = fill_poly(*pix(poly), shape=(H, W)); inside[rr, cc] = True
    din = ndimage.distance_transform_edt(inside) / PX                    # cm to the wing edge
    vl = np.ones((H, W), bool)
    for v in veins:
        v = np.asarray(v, float); dense = []
        for a, b in zip(v[:-1], v[1:]):
            for t in np.linspace(0, 1, 30): dense.append(a + (b - a) * t)
        dense = np.array(dense)
        for a, b in zip(dense[:-1], dense[1:]):
            r0, c0 = pix(a); r1, c1 = pix(b); r, c = draw_line(int(r0), int(c0), int(r1), int(c1))
            ok = (r >= 0) & (r < H) & (c >= 0) & (c < W); vl[r[ok], c[ok]] = False
    dv = ndimage.distance_transform_edt(vl) / PX                         # cm to the nearest vein
    yy, xx = np.mgrid[0:H, 0:W]; X = x0 + xx / PX; Y = y0 + yy / PX
    rdist = np.hypot(X - root[0], Y - root[1])
    outer = kit.smoothstep(outer_from - 0.4, outer_from + 0.4, rdist)     # how much this part of the edge is the outer margin
    rng = np.random.default_rng(seed)
    nz = ndimage.gaussian_filter(rng.random((H // 8 + 1, W // 8 + 1)), 2)
    nz = np.kron(nz, np.ones((8, 8)))[:H, :W]; nz = (nz - nz.mean()) / (nz.std() + 1e-9)
    orange = np.array([0.78, 0.20, 0.010]) if not hind else np.array([0.82, 0.25, 0.015])
    col = orange[None, None, :] * (1 + 0.06 * nz[..., None]) * (0.85 + 0.15 * kit.smoothstep(0.0, 1.6, din))[..., None]
    black = np.array([0.010, 0.009, 0.009]); white = np.array([0.80, 0.78, 0.70])
    band = 0.10 + 0.24 * outer
    blk = kit.smoothstep(band + 0.02, band - 0.02, din)
    # spot rows inside the outer band: sample the outline, step inward
    spots = np.zeros((H, W))
    seg = np.cumsum(np.r_[0, np.linalg.norm(np.diff(poly, axis=0), axis=1)])
    cen = poly.mean(0)
    for row, (depth, rad) in enumerate(((0.085, 0.040), (0.215, 0.050))):
        for s in np.arange(0.08 + row * 0.1, seg[-1], 0.21):
            i = np.searchsorted(seg, s) % len(poly); p = poly[i]
            if np.hypot(*(p - root)) < outer_from + 0.1: continue
            nrm = cen - p; nrm /= np.linalg.norm(nrm); c = p + nrm * depth
            r = rad * (0.75 + 0.5 * rng.random())
            r0_, c0_ = int((c[1] - y0) * PX), int((c[0] - x0) * PX); h_ = int(r * PX) + 3
            sl = (slice(max(0, r0_ - h_), max(0, r0_ + h_)), slice(max(0, c0_ - h_), max(0, c0_ + h_)))
            spots[sl] = np.maximum(spots[sl], kit.smoothstep(r, r * 0.6, np.hypot(X[sl] - c[0], Y[sl] - c[1])))
    if apex is not None:   # black wing tip with orange and white subapical spots
        ax, ay, ar = apex
        tip = kit.smoothstep(ar + 0.1, ar - 0.1, np.hypot(X - ax, Y - ay)) * inside
        blk = np.maximum(blk, tip)
        for k, (sx_, sy_, sr, sc) in enumerate(((ax - 0.55, ay + 0.10, 0.11, "o"), (ax - 0.35, ay + 0.35, 0.09, "o"), (ax - 0.75, ay - 0.05, 0.09, "o"),
                                                (ax - 0.15, ay + 0.55, 0.07, "w"), (ax - 0.45, ay + 0.6, 0.06, "w"), (ax + 0.05, ay + 0.1, 0.06, "w"),
                                                (ax - 0.2, ay - 0.1, 0.06, "w"))):
            m = kit.smoothstep(sr, sr * 0.6, np.hypot(X - sx_, Y - sy_))
            if sc == "o": col = col * (1 - m[..., None]) + orange[None, None, :] * 1.1 * m[..., None]; blk = blk * (1 - m)
            else: spots = np.maximum(spots, m)
    vein = kit.smoothstep(0.042 + 0.02 * outer, 0.022 + 0.02 * outer, dv)
    if hind: vein = np.maximum(vein, kit.smoothstep(0.05, 0.03, dv) * 0.0)
    blk = np.maximum(blk, vein)
    col = col * (1 - blk[..., None]) + black[None, None, :] * blk[..., None]
    col = col * (1 - (spots * kit.smoothstep(0.03, 0.01, dv))[..., None]) + white[None, None, :] * (spots * kit.smoothstep(0.03, 0.01, dv))[..., None]
    alpha = np.clip(din * PX / 1.5, 0, 1)
    img = np.dstack([col, alpha]).astype(np.float32)
    return img, (x0, y0, x1, y1)

def _wing_mesh(name, img, bbox, sx, mat_base, pivot, z_off=0.0, droop=0.0):
    H, W = img.shape[:2]
    im = bpy.data.images.new(name + "_tex", W, H, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(img.ravel()); im.pack()
    x0, y0, x1, y1 = bbox
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=28, y_subdivisions=28, size=1, calc_uvs=True); ob = bpy.context.object; ob.name = name
    co = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    X = x0 + (co[:, 0] + 0.5) * (x1 - x0); Y = y0 + (co[:, 1] + 0.5) * (y1 - y0)
    Z = -droop * (X / 5.0) ** 2 + 0.06 * np.sin(Y * 1.3) * (X / 5.0)          # a slight natural curve, in cm
    co = np.stack([sx * X * 0.01, Y * 0.01, Z * 0.01 + z_off], 1)
    ob.data.vertices.foreach_set("co", co.ravel()); ob.data.update()
    for p in ob.data.polygons: p.use_smooth = True
    m = mat_base.copy(); m.name = name + "_mat"
    next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE").image = im
    ob.data.materials.append(m); ob.parent = pivot
    return ob

def _wing_material():
    m, N, L = kit._new_mat("wing")
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); ti = N.new("ShaderNodeTexImage"); ti.interpolation = "Cubic"
    geo = N.new("ShaderNodeNewGeometry")
    under = N.new("ShaderNodeMix"); under.data_type = "RGBA"; under.blend_type = "MULTIPLY"
    L.new(geo.outputs["Backfacing"], under.inputs["Factor"]); L.new(ti.outputs["Color"], under.inputs["A"]); under.inputs["B"].default_value = (1.25, 1.45, 1.6, 1)
    pb = N.new("ShaderNodeBsdfPrincipled"); L.new(under.outputs[2], pb.inputs["Base Color"])
    pb.inputs["Roughness"].default_value = 0.55; pb.inputs["Sheen Weight"].default_value = 0.45; pb.inputs["Sheen Roughness"].default_value = 0.3
    pb.inputs["Specular IOR Level"].default_value = 0.35
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3000.0; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15; bp.inputs["Distance"].default_value = 0.00002
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], pb.inputs["Normal"])
    tr = N.new("ShaderNodeBsdfTranslucent"); L.new(under.outputs[2], tr.inputs["Color"])
    mx = N.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.22; L.new(pb.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    tp = N.new("ShaderNodeBsdfTransparent"); ma = N.new("ShaderNodeMixShader")
    L.new(ti.outputs["Alpha"], ma.inputs["Fac"]); L.new(tp.outputs[0], ma.inputs[1]); L.new(mx.outputs[0], ma.inputs[2])
    L.new(ma.outputs[0], out.inputs["Surface"])
    return m

FORE = dict(outline=[(0, 0.05), (1.2, -0.18), (2.6, -0.32), (3.8, -0.33), (4.55, -0.15), (4.78, 0.25), (4.6, 0.95), (4.15, 1.65),
                     (3.45, 2.15), (2.6, 2.32), (1.7, 2.02), (0.8, 1.25), (0.15, 0.5)],
            veins=[[(0.15, 0.2), (2.2, 0.25), (2.5, 0.9), (0.5, 0.75), (0.15, 0.2)], [(0.1, 0.05), (2.0, -0.14), (3.6, -0.28)],
                   [(2.2, 0.25), (3.3, -0.08), (4.35, -0.22)], [(2.3, 0.32), (3.6, 0.08), (4.65, 0.05)], [(2.4, 0.55), (4.75, 0.48)],
                   [(2.5, 0.8), (3.6, 0.95), (4.5, 1.1)], [(2.5, 0.9), (3.3, 1.3), (4.1, 1.7)], [(2.1, 0.85), (2.9, 1.5), (3.45, 2.15)],
                   [(1.4, 0.8), (2.1, 1.6), (2.65, 2.3)], [(0.15, 0.32), (1.1, 1.3), (1.75, 2.0)]],
            root=(0.0, 0.3), outer_from=2.9, apex=(4.35, 0.15, 0.62))
HIND = dict(outline=[(0, 0.55), (0.9, 0.55), (1.9, 0.85), (2.8, 1.3), (3.35, 2.0), (3.42, 2.7), (3.05, 3.3), (2.4, 3.75), (1.6, 3.88),
                     (0.9, 3.62), (0.35, 3.0), (0.05, 2.0), (0, 1.1)],
            veins=[[(0.3, 1.0), (1.5, 1.35), (1.7, 1.9), (0.6, 1.6), (0.3, 1.0)], [(0.1, 0.6), (1.6, 0.9), (2.8, 1.3)],
                   [(1.5, 1.35), (2.6, 1.45), (3.35, 2.05)], [(1.6, 1.5), (2.6, 2.0), (3.42, 2.6)], [(1.7, 1.8), (2.5, 2.5), (3.1, 3.25)],
                   [(1.6, 1.95), (2.1, 2.8), (2.45, 3.72)], [(1.3, 1.85), (1.6, 2.8), (1.75, 3.85)], [(1.0, 1.75), (1.1, 2.7), (1.15, 3.7)],
                   [(0.6, 1.6), (0.55, 2.5), (0.6, 3.25)], [(0.05, 1.0), (0.2, 2.0), (0.38, 3.0)]],
            root=(0.0, 1.0), outer_from=2.2)

def _petals(name, cx, cy, cz, s, rng, mat, n=14):
    """Ray petals: strap-shaped, two-notched blunt tips, cupped, arching down from the cone's rim."""
    verts, faces, cols = [], [], []; nu, nv = 18, 7
    for k in range(n):
        a = 2 * math.pi * k / n + rng.normal() * 0.07
        rad = np.array([math.cos(a), math.sin(a), 0.0]); side = np.array([-math.sin(a), math.cos(a), 0.0])
        L = (0.040 + 0.008 * rng.random()) * s; W = (0.0085 + 0.002 * rng.random()) * s
        ph0, ph1 = math.radians(15 + 15 * rng.random()), math.radians(45 + 30 * rng.random())
        root = np.array([cx, cy, cz - 0.011 * s]) + rad * 0.0105 * s; base = len(verts)
        pts = [root]; 
        for i in range(1, nu):
            u = i / (nu - 1); ph = ph0 + ph1 * u ** 1.4
            pts.append(pts[-1] + (rad * math.cos(ph) + np.array([0, 0, -math.sin(ph)])) * L / (nu - 1))
        twist = rng.normal() * 0.25
        for i in range(nu):
            u = i / (nu - 1); w = W * (0.45 + 0.55 * kit.smoothstep(0.0, 0.3, u)) * (1 - 0.12 * u)
            ph = ph0 + ph1 * u ** 1.4; nrm = np.array([0, 0, 1.0]) * math.cos(ph) + rad * math.sin(ph)
            sd = side * math.cos(twist * u) + nrm * math.sin(twist * u)
            for j in range(nv):
                v = j / (nv - 1) * 2 - 1
                tipcut = (1 - 0.06 * v * v - 0.035 * (1 - abs(abs(v) * 2 - 1))) if i == nu - 1 else 1.0
                p = root + (pts[i] - root) * tipcut + sd * w * v * 0.5 + nrm * (0.0012 * s * v * v)
                verts.append(p)
                cols.append(kit.mix(np.array([0.36, 0.025, 0.16]), np.array([0.62, 0.17, 0.38]), min(1, u * 1.6)) * (0.95 + 0.1 * abs(v)))
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = base + i * nv + j; faces.append((q, q + 1, q + nv + 1, q + nv))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    kit.set_colour(ob, np.asarray(cols)); me.materials.append(mat)
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.0003 * s; so.offset = 0
    return ob

def _coneflower(name, at, scale=1.0, preview=False, spikes=1600, seed=0):
    """Purple coneflower: a domed bristly orange-brown cone, drooping pink-purple ray petals, a green stem."""
    cx, cy, cz = at; s = scale
    B = kit.Body(); B.add(kit.ellipsoid((cx, cy, cz - 0.004 * s), (0.0135 * s, 0.0135 * s, 0.0105 * s)), "cone")
    B.add(kit.cone((cx, cy, cz - 0.012 * s), (cx, cy, cz - 0.02 * s), 0.009 * s, 0.004 * s), "base", 0.003 * s)
    ob, V, N = kit.mesh(name + "_cone", B, voxel=(0.0006 if preview else 0.0003) * s, smooth=4)
    col = kit.mix(np.array([0.16, 0.04, 0.008]), np.array([0.45, 0.13, 0.015]), kit.vnoise(V, 900 / s, seed))
    col = kit.mix(col, np.array([0.12, 0.25, 0.04]), kit.smoothstep(cz - 0.008 * s, cz - 0.014 * s, V[:, 2]))
    kit.set_colour(ob, col); m = kit.skin(name + "_cone_m", rough=0.6, sss=0.1); ob.data.materials.append(m)
    # disc florets: stiff orange-tipped spikes
    P, Nn, _ = kit.surface_samples(ob, spikes, seed=seed + 1, mask=lambda P, N: (P[:, 2] > cz - 0.01 * s) * 1.0)
    rng = np.random.default_rng(seed + 2)
    d = Nn + rng.normal(size=Nn.shape) * 0.15; d /= np.linalg.norm(d, axis=1)[:, None]
    L = (0.0022 + 0.0012 * rng.random(len(P))) * s
    tipcol = kit.mix(np.array([0.72, 0.24, 0.02]), np.array([0.30, 0.07, 0.012]), rng.random(len(P)))
    kit.strands(name + "_spikes", P, d, L, 0.00028 * s, kit.strand_mat(name + "_spk_m", rough=0.5), tipcol, segs=3, tip=0.2, radius_root=0.00035 * s)
    # ray petals: drooping, slightly twisted, notched tips (feather blades make good petals)
    pm = kit.skin(name + "_petal_m", rough=0.45, sss=0.35, sss_radius=(1, 0.3, 0.8), sss_scale=0.001 * s, sheen=0.25)
    kit.add_bump(pm, "wrinkles", 3000 / s, 0.25, 0.00005 * s)
    _petals(name + "_petals", cx, cy, cz, s, rng, pm)
    stem = kit.Body(); stem.tube([(cx, cy, cz - 0.018 * s), (cx + 0.004 * s, cy + 0.003 * s, cz - 0.15 * s), (cx + 0.01 * s, cy, cz - 0.45 * s)],
                                 [0.0035 * s, 0.0033 * s, 0.004 * s], "stem")
    so, Vs, Ns = kit.mesh(name + "_stem", stem, voxel=(0.0012 if preview else 0.0007) * s, smooth=3)
    kit.set_colour(so, kit.mix(np.array([0.06, 0.16, 0.03]), np.array([0.12, 0.24, 0.05]), kit.vnoise(Vs, 300 / s, seed + 3)))
    sm = kit.skin(name + "_stem_m", rough=0.5, sss=0.2, sss_radius=(0.4, 1, 0.3)); so.data.materials.append(sm)
    return cz + 0.0065 * s   # top of the cone

def build(preview=False):
    E, C, S = kit.ellipsoid, kit.cone, kit.sphere
    top = _coneflower("flower", (0, 0, 0), preview=preview)
    z0 = top + 0.0042    # thorax underside clears the cone
    # ------------------------------------------------------------------ body (faces -y)
    B = kit.Body()
    B.add(E((0, -0.0015, z0 + 0.0018), (0.0021, 0.0036, 0.0021)), "thorax")
    B.add(S((0, -0.0058, z0 + 0.0019), 0.00165), "head", 0.0006)
    ab = [(0, 0.0018, z0 + 0.0016), (0, 0.007, z0 + 0.0012), (0, 0.013, z0 + 0.0004), (0, 0.0185, z0 - 0.0006), (0, 0.0215, z0 - 0.0012)]
    B.tube(ab, [0.0016, 0.0019, 0.0016, 0.0011, 0.0005], "abdomen", 0.0006, 0.0004)
    bo, V, N = kit.mesh("monarch_body", B, voxel=0.00012 if preview else 0.00006, smooth=5)
    W = B.labels(V, 0.0004)
    col = np.full((len(V), 3), 0.012)
    dots = (kit.vnoise(V, 9000, 21, 1) > 0.8) * (W.get("thorax", 0) + W.get("head", 0) > 0.5)
    belly = (kit.vnoise(V, 5000, 22, 1) > 0.72) * (W.get("abdomen", 0) > 0.5) * (N[:, 2] < -0.2)
    col = kit.mix(col, np.array([0.75, 0.73, 0.68]), np.clip(dots + belly, 0, 1))
    col = kit.mix(col, np.array([0.12, 0.06, 0.02]), W.get("abdomen", 0) * kit.smoothstep(0.2, 0.7, N[:, 2]) * 0.4)
    kit.set_colour(bo, col)
    bm = kit.skin("monarch_body_m", rough=0.5, sss=0.0, sheen=0.4); kit.add_bump(bm, "noise", 20000, 0.3, 0.00001)
    bo.data.materials.append(bm)
    # fuzz on thorax and head
    P, Nn, _ = kit.surface_samples(bo, 5000, seed=3, mask=lambda P, Nm: (P[:, 1] < 0.0025) * 1.0)
    d = kit.comb(P, Nn, np.tile([0, 1.0, 0.2], (len(P), 1)), lift=0.55, jitter=0.25, seed=4)
    rng = np.random.default_rng(5)
    fc = kit.mix(np.array([0.008, 0.007, 0.006]), np.array([0.35, 0.33, 0.3]), (rng.random(len(P)) > 0.96) * 1.0)
    kit.strands("fuzz", P, d, 0.0006 + 0.0005 * rng.random(len(P)), 0.000025, kit.hair_mat("fuzz_m", rough=0.45), fc, segs=3, droop=0.1)
    # eyes
    for sx in (-1, 1):
        kit.eye(f"ceye{sx}", (sx * 0.0011, -0.0066, z0 + 0.0021), 0.00085, (sx, -0.5, 0.2),
                iris=((0.04, 0.035, 0.03), (0.02, 0.018, 0.015)), pupil="round", pupil_size=0.0, iris_size=1.2, seed=7 + sx)
    # antennae with clubs, and legs gripping the cone
    A = kit.Body()
    for sx in (-1, 1):
        pts = [(sx * 0.0005, -0.0068, z0 + 0.0033), (sx * 0.0022, -0.0115, z0 + 0.0068), (sx * 0.0042, -0.0170, z0 + 0.0088), (sx * 0.0058, -0.0228, z0 + 0.0098)]
        A.tube(pts, [0.00014, 0.00012, 0.00012, 0.00014], "ant", 0.0, 0.0001)
        A.add(E(pts[-1], (0.00032, 0.00075, 0.00032), (-15, 0, sx * 18)), "club", 0.0002)
        for k, (yy, reach, back) in enumerate(((-0.0012, 0.0046, -0.002), (0.0005, 0.0048, 0.0035))):
            hip = (sx * 0.0012, yy, z0 + 0.0006); kn = (sx * 0.0040, yy + back * 0.3, z0 + 0.0022)
            foot = (sx * reach, yy + back, top - 0.0012 - 0.0006 * k)
            A.tube([hip, kn, foot], [0.00022, 0.00017, 0.00012], "leg", 0.0, 0.0001)
        A.tube([(sx * 0.0011, -0.0032, z0 + 0.0004), (sx * 0.0018, -0.0045, z0 + 0.0002)], [0.0002, 0.00018], "leg", 0.0)   # tucked forelegs
    ao, Va, Na = kit.mesh("antennae_legs", A, voxel=0.00008 if preview else 0.000055, smooth=3)
    Wa = A.labels(Va, 0.0003)
    ca = np.full((len(Va), 3), 0.012); ca = kit.mix(ca, np.array([0.55, 0.53, 0.5]), (kit.vnoise(Va, 6000, 31, 1) > 0.78) * Wa.get("leg", 0) * 0.8)
    ca = kit.mix(ca, np.array([0.30, 0.20, 0.05]), Wa.get("club", 0) * kit.smoothstep(0.0, 1.0, Na[:, 2]) * 0.3)
    kit.set_colour(ao, ca); am = kit.skin("ant_m", rough=0.45); ao.data.materials.append(am)

    # ------------------------------------------------------------------ wings on hinges (pivots at the wing roots)
    wm = _wing_material(); pivots = []
    fimg, fb = _paint(**FORE, seed=1); himg, hb = _paint(HIND["outline"], HIND["veins"], HIND["root"], HIND["outer_from"], hind=True, seed=2)
    for sx in (-1, 1):
        pv = bpy.data.objects.new(f"hinge{sx}", None); bpy.context.scene.collection.objects.link(pv)
        pv.location = (sx * 0.0012, -0.004, z0 + 0.0032); pivots.append((pv, sx))
        _wing_mesh(f"forewing{sx}", fimg, fb, sx, wm, pv, z_off=0.00005, droop=0.15)
        hw = _wing_mesh(f"hindwing{sx}", himg, hb, sx, wm, pv, z_off=-0.00025, droop=0.1)
        hw.location = (0.0, -0.0065, 0.0)
    def animate(frames):
        for pv, sx in pivots:
            for f in range(1, frames + 2):
                ph = 2 * math.pi * 2 * (f - 1) / frames               # two slow beats per loop; frame frames+1 == frame 1
                th = math.radians(10 + 48 * (0.5 - 0.5 * math.cos(ph)))
                pv.rotation_euler = (0, -sx * th, 0); pv.keyframe_insert("rotation_euler", index=1, frame=f)
            kit.linear(pv)
    # static pose for stills/previews: moderately open
    for pv, sx in pivots: pv.rotation_euler = (0, -sx * math.radians(22), 0)

    # ------------------------------------------------------------------ setting: coneflowers in a sunny garden
    rng = np.random.default_rng(9)
    # a patch of coneflowers around it: they sit lower the further out they are, so the orbiting camera, looking down,
    # always has a few soft pink flowers in the blurred background
    for k in range(11):
        ang = 2 * math.pi * k / 11 + rng.normal() * 0.2; r = 0.28 + 0.4 * rng.random()
        _coneflower(f"bg{k}", (r * math.cos(ang), r * math.sin(ang), -r * 0.62 + rng.normal() * 0.04), scale=0.95 + 0.15 * rng.random(),
                    preview=True, spikes=400, seed=20 + k)
    env.sun(elev_deg=42, az_deg=-40, strength=3.6, angle_deg=1.5, color=(1.0, 0.95, 0.86))
    env.foliage_world(strength=0.85)
    return dict(centre=(0, 0.004, z0 + 0.001), H=0.10, lens=100, fstop=5.6, elev=36, fill=0.6, exposure=0.3, start=-20, animate=animate)
