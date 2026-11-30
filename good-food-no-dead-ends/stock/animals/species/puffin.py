"""Atlantic puffin (Fratercula arctica) in breeding plumage on a grassy sea-cliff top, real size (about 28 cm tall).
Black crown, back, wings and collar; pale grey-white face disc with darker grey cheeks; white breast and belly; the
deep triangular bill with its blue-grey base plate, yellow ridge line and red-orange grooved tip; yellow gape rosette;
dark eye in a red ring with the small grey horny plates above and below; orange legs and webbed feet.
Setting: short turf with grass tufts and sea-pink (thrift) cushions, a lichen-spotted rock, the sea far below."""
import math
import numpy as np
import bpy
import kit
import sets_b

META = dict(
    title="Atlantic puffin standing on a grassy sea cliff, 3D render",
    keywords="puffin, atlantic puffin, fratercula arctica, seabird, bird, cliff, sea, ocean, coast, grass, iceland, scotland, "
             "norway, faroe islands, wildlife, animal, nature, colourful beak, bill, orange, black and white, cute, summer, "
             "breeding, colony, thrift, sea pink, conservation, endangered, ecology, biology, ornithology, birdwatching, education, "
             "3d render, cgi, realistic, depth of field, bokeh, orbit, 360, seamless loop, animation, background",
)

def _seg(P, a, b):
    a = np.asarray(a, float); b = np.asarray(b, float); ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t

def bill_prism(top, bot, tip, w0, w1, r):
    """A laterally flattened triangular bill: the triangle top/bot/tip in the (y, z) plane, extruded in x with a
    half-width tapering from w0 at the base to w1 at the tip, edges rounded by r. Returns a Body primitive."""
    A, Bv, Cv = (np.asarray(v, float) for v in (top, bot, tip))
    def tri(p):   # Inigo Quilez' 2D triangle distance
        e0, e1, e2 = Bv - A, Cv - Bv, A - Cv; v0, v1, v2 = p - A, p - Bv, p - Cv
        def pq(v, e): t = np.clip((v @ e) / (e @ e), 0, 1); return v - t[:, None] * e
        q0, q1, q2 = pq(v0, e0), pq(v1, e1), pq(v2, e2)
        sgn = np.sign(e0[0] * e2[1] - e0[1] * e2[0])
        d = np.minimum(np.minimum(np.stack([np.einsum("ij,ij->i", q0, q0), sgn * (v0[:, 0] * e0[1] - v0[:, 1] * e0[0])], 1),
                                  np.stack([np.einsum("ij,ij->i", q1, q1), sgn * (v1[:, 0] * e1[1] - v1[:, 1] * e1[0])], 1)),
                       np.stack([np.einsum("ij,ij->i", q2, q2), sgn * (v2[:, 0] * e2[1] - v2[:, 1] * e2[0])], 1))
        return -np.sqrt(d[:, 0]) * np.sign(d[:, 1])
    L = abs(Cv[0] - A[0])
    def f(P):
        d2 = tri(P[:, 1:]) + r
        w = w0 + (w1 - w0) * np.clip((A[0] - P[:, 1]) / L, 0, 1)
        dx = np.abs(P[:, 0]) - w + r
        return np.minimum(np.maximum(d2, dx), 0) + np.hypot(np.maximum(d2, 0), np.maximum(dx, 0)) - r
    lo = np.array([-w0, min(A[0], Bv[0], Cv[0]), min(A[1], Bv[1], Cv[1])]); hi = np.array([w0, max(A[0], Bv[0], Cv[0]), max(A[1], Bv[1], Cv[1])])
    return f, (lo, hi)

BILL_TOP, BILL_BOT, BILL_TIP = (-0.070, 0.268), (-0.072, 0.213), (-0.124, 0.236)

def build(preview=False):
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    # compact upright body with a flat back; head under a quarter of the height (bird faces -y)
    B.add(E((0, 0.020, 0.118), (0.060, 0.092, 0.062), (-32, 0, 0)), "body")
    B.add(E((0, 0.036, 0.152), (0.054, 0.085, 0.032), (-36, 0, 0)), "body", 0.03)                 # flat back line
    B.add(E((0, -0.024, 0.150), (0.054, 0.050, 0.060)), "breast", 0.03)
    B.add(E((0, -0.030, 0.205), (0.040, 0.041, 0.040)), "neck", 0.025)
    B.add(E((0, -0.034, 0.243), (0.036, 0.043, 0.035), (-6, 0, 0)), "head", 0.02)
    B.add(E((0, 0.112, 0.060), (0.028, 0.040, 0.011), (-30, 0, 0)), "tail", 0.02)
    # the huge bill: a flattened triangle as tall as the front of the head
    B.add(bill_prism(BILL_TOP, BILL_BOT, BILL_TIP, 0.0105, 0.0028, 0.0016), "bill", 0.006)
    B.sub(E((0, -0.100, 0.2345), (0.03, 0.032, 0.0006), (-10, 0, 0)), 0.0006)                    # gape line
    for sx in (-1, 1):
        B.add(E((sx * 0.054, 0.036, 0.135), (0.016, 0.085, 0.042), (-34, sx * 4, sx * 6)), "wing", 0.03)
        hip, ank = np.array([sx * 0.025, 0.012, 0.075]), np.array([sx * 0.029, -0.004, 0.012])
        B.tube([hip, ank], [0.0085, 0.0045], "leg", 0.015)
        for k, ang in enumerate(np.radians([-30, 0, 30])):
            d = np.array([np.sin(ang) + sx * 0.18, -np.cos(ang), 0]); d /= np.linalg.norm(d)
            t2 = ank + d * 0.040; t2[2] = 0.0025
            B.add(C(ank, t2, 0.0035, 0.0018), "foot", 0.003)
            B.add(C(t2, t2 + d * 0.006 + [0, 0, -0.001], 0.0018, 0.0006), "claw", 0.0012)
        B.add(E(ank + np.array([sx * 0.003, -0.022, -0.009]), (0.017, 0.020, 0.0018), (0, 0, sx * 6)), "web", 0.004)
    ob, V, N = kit.mesh("puffin", B, voxel=0.0011 if preview else 0.0008, smooth=5)

    W = B.labels(V, 0.003); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]; ax = np.abs(x)
    black = np.array([0.015, 0.015, 0.018]); white = np.array([0.82, 0.82, 0.80]); face = np.array([0.80, 0.80, 0.79])
    cheek = np.array([0.42, 0.43, 0.45]); orange = np.array([0.92, 0.36, 0.04])
    col = np.tile(black, (len(V), 1))
    # white underparts below a black collar band across the throat
    a = np.abs(np.arctan2(x, -(y + 0.01)))
    under = kit.smoothstep(1.75, 0.95, a) * kit.smoothstep(0.188, 0.176, z) * (g("breast") + g("body") + g("neck"))
    col = kit.mix(col, white, np.clip(under * (1 - g("wing") * 1.5), 0, 1))
    # face disc: light grey-white, soft-edged, from the bill base back past the eye; black crown stripe to the bill
    hd = g("head") + g("neck") * kit.smoothstep(0.200, 0.212, z)
    ey = (y + 0.050) / 0.040; ez = (z - 0.234) / 0.030
    disc = kit.smoothstep(1.35, 0.8, np.hypot(ey * (1 + 0.35 * (ez > 0)), ez)) * hd
    disc *= np.maximum(kit.smoothstep(0.006, 0.016, ax), kit.smoothstep(0.258, 0.246, z))
    cg = kit.mix(np.array([0.60, 0.61, 0.62]), cheek, kit.smoothstep(0.248, 0.208, z) * kit.smoothstep(-0.06, -0.01, y) * 0.75)
    col = kit.mix(col, cg, np.clip(disc, 0, 1))
    # red eye ring; the grey horn above the eye and the bar below it
    eyec = np.array([0.0278, -0.052, 0.2515])
    for sx in (-1, 1):
        e = eyec * [sx, 1, 1]; r = np.linalg.norm(V - e, axis=1)
        col = kit.mix(col, np.array([0.78, 0.10, 0.06]), kit.smoothstep(0.0076, 0.0064, r) * (x * sx > 0))
        up = _seg(V, e + [0, -0.001, 0.0062], e + [0, 0.0025, 0.0135])[0]; dn = _seg(V, e + [0, -0.003, -0.0064], e + [0, 0.009, -0.0072])[0]
        col = kit.mix(col, np.array([0.28, 0.29, 0.31]), np.maximum(kit.smoothstep(0.0026 - 0.0, 0.0016, up), kit.smoothstep(0.0020, 0.0012, dn)) * (x * sx > 0))
    # bill: blue-grey base plate, a raised yellow ridge line, red-orange outer half with 2-3 pale grooves
    bill = g("bill"); u = np.clip((BILL_TOP[0] - y) / (BILL_TOP[0] - BILL_TIP[0]), 0, 1)
    ridge = 0.30 + 0.06 * ((z - 0.240) / 0.028) ** 2                 # the yellow line curves with the bill's outline
    bc = kit.mix(np.array([0.30, 0.36, 0.43]), np.array([0.95, 0.72, 0.12]), kit.smoothstep(ridge - 0.04, ridge - 0.02, u))
    bc = kit.mix(bc, np.array([0.86, 0.22, 0.05]), kit.smoothstep(ridge + 0.03, ridge + 0.06, u))
    for gu in (0.52, 0.66, 0.80):
        gr = np.exp(-((u - gu - 0.04 * ((z - 0.240) / 0.028) ** 2) / 0.018) ** 2) * kit.smoothstep(0.95, 0.75, np.abs(z - 0.240) / 0.026)
        bc = kit.mix(bc, np.array([0.95, 0.62, 0.22]), gr * 0.75)
    col = kit.mix(col, bc, bill)
    for sx in (-1, 1):                                               # yellow rosette at the gape
        ros = np.linalg.norm(V - np.array([sx * 0.0125, -0.074, 0.2355]), axis=1)
        col = kit.mix(col, np.array([0.98, 0.75, 0.12]), kit.smoothstep(0.0052, 0.0036, ros))
    feet = np.clip(g("leg") + g("foot") + g("web"), 0, 1) * kit.smoothstep(0.085, 0.07, z)
    col = kit.mix(col, orange * (0.85 + 0.3 * kit.vnoise(V, 500, 3))[:, None], feet)
    col = kit.mix(col, np.array([0.06, 0.05, 0.05]), g("claw"))
    col = col * (0.92 + 0.16 * kit.vnoise(V, 200, 7))[:, None]
    kit.set_colour(ob, col)
    hard = np.clip(bill + feet, 0, 1)
    kit.set_attr(ob, 0.55 - 0.28 * bill - 0.1 * feet, "rough")
    m = kit.skin("puffin_plumage", rough=0.55, rough_attr="rough", sss=0.0, sheen=0.35, sheen_rough=0.35, spec=0.45)
    kit.add_bump(m, "feathers", 650.0, 0.3, 0.0005, stretch=(1, 1, 0.55)); kit.add_bump(m, "noise", 3000.0, 0.08, 0.0001)
    ob.data.materials.append(m)
    # contour-feather tips over the plumage (not on bill, eye ring or feet)
    soft = np.clip(1 - hard - g("claw"), 0, 1)
    sets_b.plumage_fuzz(ob, col, 12000 if preview else 35000, 0.0045, 0.00012, flow=(0, 1, -0.7), lift=0.12, seed=7,
                        mask=lambda P, Nn: (P[:, 1] > -0.068) * (P[:, 2] > 0.075))
    for sx in (-1, 1):
        kit.eye(f"eye{sx}", (sx * 0.0278, -0.052, 0.2515), 0.0050, (sx * 0.9, -0.35, 0.05),
                iris=((0.10, 0.06, 0.04), (0.03, 0.02, 0.02)), pupil="round", pupil_size=0.6, iris_size=0.9, seed=sx + 5)

    # setting: turf with grass and thrift on a cliff top, a rock, sea far below, soft high-latitude sun
    turf = kit.plain("turf", (0.08, 0.16, 0.035), rough=0.9)
    nN, nL, nb = sets_b._nodes(turf); tc = nN.new("ShaderNodeTexCoord"); nz = nN.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 10
    nL.new(tc.outputs["Object"], nz.inputs["Vector"]); cr = nN.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (0.015, 0.04, 0.008, 1); cr.color_ramp.elements[1].color = (0.08, 0.13, 0.025, 1)
    nL.new(nz.outputs["Fac"], cr.inputs["Fac"]); nL.new(cr.outputs["Color"], nb.inputs["Base Color"])
    bp = nN.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.01; nz2 = nN.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 120
    nL.new(tc.outputs["Object"], nz2.inputs["Vector"]); nL.new(nz2.outputs["Fac"], bp.inputs["Height"]); nL.new(bp.outputs["Normal"], nb.inputs["Normal"])
    def hz(x_, y_):
        r = np.hypot(x_, y_); P = np.stack([x_, y_, np.zeros_like(x_)], 1)
        z_ = (kit.vnoise(P, 0.6, 21, 4) - 0.5) * 0.25 * kit.smoothstep(0.3, 2.0, r)
        return z_ - kit.smoothstep(6.0, 9.0, r) * 40.0                 # the cliff edge drops away
    kit.ground_mesh("cliff_top", 20.0, 200 if preview else 320, hz, turf)
    zfn = lambda bx, by: hz(np.asarray(bx, float), np.asarray(by, float))
    rng = np.random.default_rng(4)
    sets_b.tufts(0.28, 600 if preview else 1800, 0.06, 6.0, 0.06, [(0.05, 0.13, 0.02), (0.09, 0.18, 0.03), (0.14, 0.22, 0.05), (0.22, 0.22, 0.09)],
                 seed=8, per=16, zfn=zfn, radius=0.0012, name="grass")
    nl = 15000 if preview else 50000; rr_ = 2.6 * np.sqrt(rng.random(nl)); aa = rng.random(nl) * 2 * math.pi
    lx, ly = rr_ * np.cos(aa), rr_ * np.sin(aa); lr = np.stack([lx, ly, zfn(lx, ly)], 1)
    ld = np.stack([rng.normal(size=nl) * 0.4, rng.normal(size=nl) * 0.4, np.ones(nl)], 1); ld /= np.linalg.norm(ld, axis=1)[:, None]
    lc = np.array([[0.05, 0.12, 0.02], [0.08, 0.16, 0.03], [0.12, 0.17, 0.05]])[rng.integers(0, 3, nl)] * (0.7 + 0.6 * rng.random((nl, 1)))
    kit.strands("lawn", lr, ld, 0.012 + 0.02 * rng.random(nl), 0.0009, kit.strand_mat("lawn_mat", rough=0.55, sss=0.1), lc, segs=3, droop=0.3)
    # thrift cushions: domes of fine leaves with pink flower heads on wiry stalks
    stalks = []; heads = []; cushions = []
    for i in range(12):
        r = 0.35 + rng.random() * 2.5; a2 = rng.random() * 2 * math.pi; cx, cy = r * math.cos(a2), r * math.sin(a2)
        cz = float(zfn(np.array([cx]), np.array([cy]))[0])
        cushions.append((cx, cy, cz))
        for k in range(int(4 + rng.integers(0, 6))):
            sx_, sy_ = cx + rng.normal() * 0.04, cy + rng.normal() * 0.04; h = 0.07 + 0.08 * rng.random()
            top = (sx_ + rng.normal() * 0.01, sy_ + rng.normal() * 0.01, cz + h)
            stalks.append(((sx_, sy_, cz), top)); heads.append(top)
    for i, (cx, cy, cz) in enumerate(cushions):
        n = 500; rr = 0.05 + 0.03 * rng.random(); ang = rng.random(n) * 2 * math.pi; rad = rr * np.sqrt(rng.random(n))
        roots = np.stack([cx + rad * np.cos(ang), cy + rad * np.sin(ang), np.full(n, cz)], 1)
        d = np.stack([np.cos(ang) * rad / rr * 0.5, np.sin(ang) * rad / rr * 0.5, np.full(n, 1.6)], 1); d /= np.linalg.norm(d, axis=1)[:, None]
        kit.strands(f"thrift_leaves{i}", roots, d, 0.03 + 0.02 * rng.random(n), 0.0008, kit.strand_mat(f"thrift_leaf{i}", rough=0.6),
                    np.tile([0.07, 0.15, 0.035], (n, 1)) * (0.7 + 0.6 * rng.random((n, 1))), segs=3, droop=0.15)
    if stalks:
        sm = kit.strand_mat("thrift_stalk", rough=0.6)
        roots = np.array([s[0] for s in stalks]); tops = np.array([s[1] for s in stalks]); d = tops - roots; L = np.linalg.norm(d, axis=1)
        kit.strands("thrift_stalks", roots, d / L[:, None], L, 0.0012, sm, np.tile([0.15, 0.20, 0.08], (len(roots), 1)), segs=3)
        import bmesh
        bm = bmesh.new(); fc = []
        for h in heads:
            for k in range(34):
                v = rng.normal(size=3); v[2] = abs(v[2]) * 0.8 + 0.2; v /= np.linalg.norm(v)
                c = np.asarray(h) + v * 0.0085 * np.array([1, 1, 0.8])
                geom = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0026 + 0.0008 * rng.random())
                for vv in geom["verts"]: vv.co = vv.co + __import__("mathutils").Vector(c)
                tint = np.array([0.88, 0.36, 0.58]) * (0.75 + 0.45 * rng.random()); fc += [tint] * len(geom["verts"])
        me = bpy.data.meshes.new("thrift_heads"); bm.to_mesh(me); bm.free()
        for p_ in me.polygons: p_.use_smooth = True
        fo = bpy.data.objects.new("thrift_heads", me); bpy.context.scene.collection.objects.link(fo)
        kit.set_colour(fo, np.asarray(fc)); me.materials.append(kit.skin("thrift_florets", rough=0.55, sss=0.25, sss_scale=0.002))
    # a lichen-spotted rock beside the bird
    RB = kit.Body(); RB.add(kit.ellipsoid((0.42, 0.34, 0.0), (0.16, 0.11, 0.075), (0, 8, 25)), "rock")
    RB.add(kit.ellipsoid((0.52, 0.42, -0.01), (0.10, 0.08, 0.055), (0, -6, 10)), "rock", 0.04)
    ro, RV, RN = kit.mesh("rock", RB, voxel=0.006, smooth=2)
    co = RV + RN * ((kit.vnoise(RV, 14, 31, 4) - 0.5) * 0.05 + np.abs(kit.vnoise(RV, 40, 32, 2) - 0.5) * 0.02)[:, None]
    ro.data.vertices.foreach_set("co", co.ravel()); ro.data.update(); ro.data.materials.append(sets_b.rock_material("rock", (0.10, 0.095, 0.085)))
    sets_b.sea_plane(-45.0)
    kit.sun(38, -40, strength=3.6, angle_deg=1.5, colour=(1.0, 0.96, 0.9))
    sets_b.sky(38, -40, strength=0.3)
    return dict(centre=(0, -0.01, 0.15), H=0.30, lens=105, fstop=5.6, elev=4, focus=(0, -0.058, 0.25), fill=0.62, exposure=-0.15, start=-30)
