"""Garden snail (Cornu aspersum) crawling on damp forest floor with moss and fallen leaves, real size (shell about
3 cm). The shell is a true logarithmic spiral (Raup's coiling model: each whorl grows by a constant factor) with
amber-brown spiral bands broken by pale flecks and fine growth lines; the body is wet, translucent, tuberculate skin
with two long eye-tentacles and two short lower tentacles."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import kit
import sets_a

META = dict(
    title="Garden snail crawling on mossy forest floor, macro 3D render",
    keywords="snail, garden snail, cornu aspersum, helix aspersa, mollusc, mollusk, gastropod, shell, spiral, slime, slow, "
             "moss, forest floor, autumn, leaves, damp, wet, rain, nature, wildlife, animal, garden, macro, close up, "
             "tentacles, crawling, slowness, patience, biology, zoology, education, ecology, biodiversity, fibonacci, "
             "logarithmic spiral, 3d render, cgi, realistic, depth of field, bokeh, background, orbit, 360, seamless loop, animation",
)

def shell(size=0.031, turns=4.4, W=2.05, D=1.0, T=0.82, r=0.93, n_t=760, n_p=56):
    """Return vertices (n_t*n_p, 3), quads, per-vertex colour, uv: a coiled tube with apex at the origin, axis +z."""
    k = math.log(W) / (2 * math.pi)
    th = np.linspace(-turns * 2 * math.pi, 0, n_t); s = np.exp(k * th)
    ph = np.linspace(0, 2 * math.pi, n_p, endpoint=False)
    t = (th - th[0]) / (th[-1] - th[0])
    lip = kit.smoothstep(0.99, 1.0, t)
    rr = r * (1 + 0.07 * lip)
    er = np.stack([np.cos(th), np.sin(th), np.zeros_like(th)], 1); ez = np.array([0, 0, 1.0])
    C = s[:, None] * (D * er - T * ez)
    cp, sp = np.cos(ph), np.sin(ph)
    P = C[:, None, :] + (s * rr)[:, None, None] * (cp[None, :, None] * er[:, None, :] + 1.12 * sp[None, :, None] * ez)
    P = P.reshape(-1, 3)
    # colour: amber ground, 5 dark spiral bands broken into flames/flecks, fine growth-line shading, worn pale apex, white lip
    TT = np.repeat(t, n_p); PH = np.tile(ph, n_t); TH = np.repeat(th, n_p)
    tan = np.array([0.40, 0.22, 0.07]); dark = np.array([0.055, 0.026, 0.008]); pale = np.array([0.62, 0.50, 0.27])
    # five spiral bands (constant position around the tube), the middle ones broad and partly fused
    band = np.zeros_like(PH)
    for c, w in ((-1.15, 0.22), (-0.62, 0.28), (-0.02, 0.36), (0.62, 0.28), (1.18, 0.22)):
        band = np.maximum(band, kit.smoothstep(1.0, 0.55, np.abs(np.angle(np.exp(1j * (PH - c)))) / w))
    # pale streaks along the growth lines interrupt the bands (irregular, a few per centimetre of growth)
    q = TH * 11.0 + 2.2 * np.sin(PH * 3.0 + TH * 0.8) + 1.2 * np.sin(PH * 7.0)
    streak = kit.vnoise(np.stack([q, np.cos(PH) * 0.6, np.sin(PH) * 0.6], 1), 1.0, 21, 2)
    gaps = kit.smoothstep(0.63, 0.70, streak)
    col = kit.mix(tan, dark, band * (1 - gaps) * 0.95)
    col = kit.mix(col, pale, gaps * (0.35 + 0.5 * band))
    col = col * (0.82 + 0.18 * kit.vnoise(np.stack([TH * 40, np.cos(PH), np.sin(PH)], 1), 1.0, 22, 2))[:, None]   # growth lines
    col = kit.mix(col, pale * 0.85, kit.smoothstep(0.12, 0.0, TT) * 0.8)                                      # worn apex
    col = kit.mix(col, np.array([0.70, 0.64, 0.54]), kit.smoothstep(0.993, 0.999, TT))                        # white lip
    quads = []
    for i in range(n_t - 1):
        for j in range(n_p):
            a = i * n_p + j; b = i * n_p + (j + 1) % n_p
            quads.append((a, b, b + n_p, a + n_p))
    P = P * size / (np.ptp(P, axis=0).max())
    uv = np.stack([TT, PH / (2 * math.pi)], 1)
    return P, quads, col, uv

def build(preview=False):
    H = 0.03
    # ------------------------------------------------------------------ body (faces -y), flat foot on the ground
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    B.add(E((0, 0.004, 0.0030), (0.0060, 0.0250, 0.0042)), "foot")
    B.add(E((0, 0.026, 0.0020), (0.0034, 0.0120, 0.0024)), "foot", 0.004)                  # tapering tail
    B.add(E((0, -0.019, 0.0058), (0.0047, 0.0115, 0.0055), (-14, 0, 0)), "neck", 0.004)
    B.add(E((0, -0.0295, 0.0072), (0.0040, 0.0042, 0.0038)), "head", 0.003)
    B.add(E((0, 0.003, 0.0085), (0.0060, 0.0080, 0.0045)), "mantle", 0.003)
    B.cut(kit.box((0, 0, 0.05), (0.05, 0.1, 0.0500)), 0.0008)                              # sole flat on the ground
    for sx in (-1, 1):
        a0 = np.array((sx * 0.0020, -0.0300, 0.0095)); am = np.array((sx * 0.0042, -0.0370, 0.0165)); a1 = np.array((sx * 0.0066, -0.0420, 0.0235))
        B.add(C(a0, am, 0.0017, 0.0010), "tent", 0.0015); B.add(C(am, a1, 0.0010, 0.00068), "tent", 0.0004)
        B.add(S(a1 + (a1 - am) / np.linalg.norm(a1 - am) * 0.0004, 0.00098), "eyetip", 0.0005)
        b0 = np.array((sx * 0.0023, -0.0325, 0.0055)); b1 = np.array((sx * 0.0040, -0.0375, 0.0034))
        B.add(C(b0, b1, 0.0012, 0.0007), "tent2", 0.0012); B.add(S(b1, 0.00072), "tent2", 0.0003)
    ob, V, N = kit.mesh("snail_body", B, voxel=0.00025 if preview else 0.00012, smooth=6)
    W = B.labels(V, 0.0006); g = lambda k: W.get(k, 0)
    z = V[:, 2]
    base = np.array([0.23, 0.18, 0.13]); topc = np.array([0.12, 0.095, 0.072]); fringe = np.array([0.42, 0.36, 0.28])
    tub = kit.vnoise(V, 1600, 2, 2)
    col = kit.mix(base, topc, kit.smoothstep(0.003, 0.008, z) * 0.8)
    col = col * (0.6 + 0.8 * kit.smoothstep(0.3, 0.7, tub))[:, None]
    col = kit.mix(col, fringe, kit.smoothstep(0.0016, 0.0006, z) * 0.8)                   # pale foot fringe
    col = kit.mix(col, np.array([0.30, 0.26, 0.20]), g("mantle") * 0.6)
    col = kit.mix(col, np.array([0.08, 0.075, 0.07]), (g("tent") + g("tent2")) * 0.7)
    col = kit.mix(col, np.array([0.012, 0.011, 0.01]), g("eyetip"))
    kit.set_colour(ob, col)
    m = kit.skin("snail_skin", rough=0.3, sss=0.55, sss_radius=(1.0, 0.7, 0.5), sss_scale=0.0025, coat=0.8, coat_rough=0.06, spec=0.55)
    kit.add_bump(m, "scales", 900, 0.6, 0.00012); kit.add_bump(m, "wrinkles", 300, 0.25, 0.00008); sets_a.coat_follow(m)
    ob.data.materials.append(m); kit.subsurf(ob, 1)

    # ------------------------------------------------------------------ shell on the back, spire up and to the right-rear
    P, quads, col, uv = shell()
    A = Vector((0.42, 0.50, 0.76)).normalized()                              # local +z (towards the apex)
    X = (Vector((0.15, -0.35, -1.0)) - A * A.dot(Vector((0.15, -0.35, -1.0)))).normalized()   # local +x (towards the aperture)
    Y = A.cross(X); R = np.array(Matrix((X, Y, A)).transposed())
    Pw = P @ R.T
    ap = Pw[-56:].mean(0)                                                    # aperture centre
    Pw = Pw - ap + np.array((0.0, 0.0020, 0.0080))
    Pw[:, 2] += max(0.0, 0.0012 - Pw[:, 2].min())
    me = bpy.data.meshes.new("shell"); me.from_pydata(Pw.tolist(), [], quads); me.update()
    for p in me.polygons: p.use_smooth = True
    uvl = me.uv_layers.new(name="UVMap"); li = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", li)
    uvv = uv[li].copy()
    # fix the seam in v (wrap) per face: loops of a face that cross v=1->0
    lp = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get("loop_start", lp)
    fuv = uvv.reshape(-1, 4, 2); wrap = (fuv[:, :, 1].max(1) - fuv[:, :, 1].min(1)) > 0.5
    fv = fuv[:, :, 1]; fv[wrap] = np.where(fv[wrap] < 0.5, fv[wrap] + 1, fv[wrap]); fuv[:, :, 1] = fv
    uvl.data.foreach_set("uv", fuv.reshape(-1).astype(np.float32))
    sh = bpy.data.objects.new("shell", me); bpy.context.scene.collection.objects.link(sh)
    kit.set_colour(sh, col)
    ms = kit.skin("shell_mat", rough=0.26, sss=0.04, sss_radius=(1.0, 0.6, 0.3), sss_scale=0.0008, coat=0.0, spec=0.5)
    kit.add_bump(ms, "noise", 1.0, 0.3, 0.00006, stretch=(1400, 5, 1), coord="UV", detail=2)
    kit.add_bump(ms, "noise", 1.0, 0.15, 0.00005, stretch=(60, 3, 1), coord="UV", detail=4)
    me.materials.append(ms)
    so = sh.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.0005; so.offset = -1; kit.subsurf(sh, 1)

    # slime sheen on the ground just behind the tail
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.052, 0.00035)); tr = bpy.context.object; tr.scale = (0.0075, 0.03, 1)
    tr.data.materials.append(kit.plain("slime", (0.5, 0.5, 0.5), rough=0.03, transmission=1.0, ior=1.34, coat=1.0))

    # ------------------------------------------------------------------ damp forest floor
    avoid = (0, 0.004, 0.012, 0.055)
    gr, h, mk = sets_a.mossy_ground(H, extent=24, cushion=0.72, clear=avoid)
    sets_a.moss_fuzz(H, 40000 if preview else 100000, 4.0, h, mk, length=0.07)
    sets_a.leaves(H, 45 if preview else 80, 1.6, 11, size=(0.8, 1.7), hfn=h, avoid=avoid, seed=6, palette=sets_a.DAMP, curl=0.45, wet=0.15)
    sets_a.twigs(H, 5, 2.0, 8, h, avoid=avoid)
    sets_a.woodland_world(strength=0.8)
    kit.sun(42, -40, strength=2.6, angle_deg=6.0, colour=(1.0, 0.95, 0.86))
    return dict(centre=(0, -0.006, 0.010), H=0.040, lens=100, fstop=14, elev=22, focus=(0, -0.030, 0.0095), fill=0.48, exposure=0.25, start=-35)
