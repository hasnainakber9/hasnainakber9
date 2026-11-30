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

def build(preview=False):
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    # body tilted up toward the front (bird faces -y), breast full, short tail
    B.add(E((0, 0.022, 0.118), (0.064, 0.098, 0.068), (-38, 0, 0)), "body")
    B.add(E((0, -0.030, 0.150), (0.058, 0.058, 0.068)), "breast", 0.03)
    B.add(E((0, -0.036, 0.205), (0.049, 0.049, 0.050)), "neck", 0.03)
    B.add(E((0, -0.045, 0.248), (0.046, 0.054, 0.046), (-6, 0, 0)), "head", 0.025)
    B.add(E((0, 0.118, 0.058), (0.030, 0.042, 0.012), (-30, 0, 0)), "tail", 0.02)
    # bill: deep, laterally flattened triangle; ridge and lower edge as round cones, filled by a flat ellipsoid
    base_top, base_bot, tip = np.array([0, -0.088, 0.274]), np.array([0, -0.090, 0.198]), np.array([0, -0.146, 0.228])
    B.add(C(base_top, tip, 0.0065, 0.0022), "bill", 0.006)
    B.add(C(base_bot, tip + [0, 0.002, -0.002], 0.006, 0.0022), "bill", 0.006)
    B.add(E((0, -0.110, 0.235), (0.0115, 0.031, 0.029), (6, 0, 0)), "bill", 0.008)
    B.add(E((0, -0.094, 0.236), (0.0150, 0.011, 0.034)), "bill", 0.008)                           # thick base plate
    B.sub(E((0, -0.116, 0.2315), (0.03, 0.036, 0.0007), (-14, 0, 0)), 0.0008)                    # gape line
    for sx in (-1, 1):
        # folded wings along the flanks, tips over the tail
        B.add(E((sx * 0.058, 0.040, 0.135), (0.018, 0.088, 0.046), (-36, sx * 4, sx * 6)), "wing", 0.03)
        # orange legs and webbed feet
        hip, ank = np.array([sx * 0.026, 0.012, 0.075]), np.array([sx * 0.030, -0.004, 0.012])
        B.tube([hip, ank], [0.009, 0.0045], "leg", 0.015)
        for k, ang in enumerate(np.radians([-30, 0, 30])):
            d = np.array([np.sin(ang) + sx * 0.18, -np.cos(ang), 0]); d /= np.linalg.norm(d)
            t2 = ank + d * 0.040; t2[2] = 0.0025
            B.add(C(ank, t2, 0.0035, 0.0018), "foot", 0.003)
            B.add(C(t2, t2 + d * 0.006 + [0, 0, -0.001], 0.0018, 0.0006), "claw", 0.0012)
        B.add(E(ank + np.array([sx * 0.003, -0.022, -0.009]), (0.017, 0.020, 0.0018), (0, 0, sx * 6)), "web", 0.004)
    ob, V, N = kit.mesh("puffin", B, voxel=0.0012 if preview else 0.0009, smooth=6)

    W = B.labels(V, 0.003); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]; ax = np.abs(x)
    black = np.array([0.015, 0.015, 0.018]); white = np.array([0.82, 0.82, 0.80]); face = np.array([0.80, 0.80, 0.79])
    cheek = np.array([0.42, 0.43, 0.45]); orange = np.array([0.92, 0.36, 0.04])
    col = np.tile(black, (len(V), 1))
    # white underparts: the front of breast and belly, below the collar
    a = np.abs(np.arctan2(x, -(y + 0.01)))
    under = kit.smoothstep(1.55, 1.05, a) * kit.smoothstep(0.190, 0.176, z) * (g("breast") + g("body") + g("neck"))
    col = kit.mix(col, white, np.clip(under * (1 - g("wing") * 1.5), 0, 1))
    # face disc: a rounded triangle from the bill base back past the eye; black crown stripe runs to the bill
    hd = g("head") + g("neck") * kit.smoothstep(0.205, 0.215, z)
    ey = (y + 0.066) / 0.044; ez = (z - 0.236) / 0.033
    disc = kit.smoothstep(1.08, 0.92, np.hypot(ey * (1 + 0.3 * (ez > 0)), ez)) * hd
    disc *= np.maximum(kit.smoothstep(0.006, 0.016, ax), kit.smoothstep(0.252, 0.240, z))     # crown stripe stays black on top
    cg = kit.mix(np.array([0.70, 0.70, 0.71]), cheek, kit.smoothstep(0.25, 0.212, z) * kit.smoothstep(-0.075, -0.02, y) * 0.8)
    col = kit.mix(col, cg, np.clip(disc, 0, 1))
    # eye ring and the grey horny plates above and below the eye
    eyec = np.array([0.039, -0.062, 0.2565])
    for sx in (-1, 1):
        e = eyec * [sx, 1, 1]; r = np.linalg.norm(V - e, axis=1)
        col = kit.mix(col, np.array([0.75, 0.12, 0.08]), kit.smoothstep(0.0085, 0.0072, r) * (x * sx > 0))
        up = _seg(V, e + [0, -0.002, 0.008], e + [0, 0.004, 0.015])[0]; dn = _seg(V, e + [0, -0.004, -0.008], e + [0, 0.010, -0.010])[0]
        col = kit.mix(col, np.array([0.30, 0.31, 0.33]), np.maximum(kit.smoothstep(0.0028, 0.0018, up), kit.smoothstep(0.0024, 0.0014, dn)) * (x * sx > 0))
    # bill: blue-grey base plate, yellow line, red-orange tip with grooves, yellow gape rosette
    bill = g("bill"); u = np.clip((-0.090 - y) / 0.056, 0, 1)        # 0 at the base, 1 at the tip
    bc = kit.mix(np.array([0.30, 0.36, 0.42]), np.array([0.85, 0.65, 0.12]), kit.smoothstep(0.27, 0.30, u))
    bc = kit.mix(bc, np.array([0.85, 0.20, 0.05]), kit.smoothstep(0.34, 0.38, u))
    groove = (np.abs(np.sin(u * math.pi * 5.0 - 0.6)) < 0.18) * (u > 0.42) * (u < 0.88)
    bc = kit.mix(bc, np.array([0.95, 0.55, 0.12]), groove * 0.7)
    bc = kit.mix(bc, np.array([0.95, 0.70, 0.15]), kit.smoothstep(0.3, 0.6, np.abs(z - 0.235) / 0.034) * kit.smoothstep(0.6, 0.38, u) * (u > 0.38))   # yellow-edged
    col = kit.mix(col, bc, bill)
    for sx in (-1, 1):
        ros = np.linalg.norm(V - np.array([sx * 0.017, -0.088, 0.233]), axis=1)
        col = kit.mix(col, np.array([0.95, 0.72, 0.12]), kit.smoothstep(0.006, 0.004, ros))
    feet = np.clip(g("leg") + g("foot") + g("web"), 0, 1) * kit.smoothstep(0.085, 0.07, z)
    col = kit.mix(col, orange * (0.85 + 0.3 * kit.vnoise(V, 500, 3))[:, None], feet)
    col = kit.mix(col, np.array([0.06, 0.05, 0.05]), g("claw"))
    col = col * (0.92 + 0.16 * kit.vnoise(V, 200, 7))[:, None]
    kit.set_colour(ob, col)
    hard = np.clip(bill + feet, 0, 1)
    kit.set_attr(ob, 0.55 - 0.25 * bill - 0.1 * feet, "rough")
    m = kit.skin("puffin_plumage", rough=0.55, rough_attr="rough", sss=0.0, sheen=0.35, sheen_rough=0.35, spec=0.45)
    kit.add_bump(m, "feathers", 650.0, 0.3, 0.0005, stretch=(1, 1, 0.55)); kit.add_bump(m, "noise", 3000.0, 0.08, 0.0001)
    ob.data.materials.append(m)
    # contour-feather tips over the plumage (not on bill, eye ring or feet)
    soft = np.clip(1 - hard - g("claw"), 0, 1)
    sets_b.plumage_fuzz(ob, col, 12000 if preview else 35000, 0.0045, 0.00012, flow=(0, 1, -0.7), lift=0.12, seed=7,
                        mask=lambda P, Nn: (P[:, 1] > -0.085) * (P[:, 2] > 0.075))
    for sx in (-1, 1):
        kit.eye(f"eye{sx}", (sx * 0.0392, -0.0625, 0.2565), 0.0058, (sx * 0.9, -0.35, 0.05),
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
    tm = kit.plain("thrift_cushion", (0.06, 0.12, 0.04), rough=0.8); pm = kit.plain("thrift_flower", (0.85, 0.35, 0.55), rough=0.6, sss=0.2)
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
        for h in heads:
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.011, subdivisions=3, location=h); o = bpy.context.object; o.data.materials.append(pm)
            [setattr(p, "use_smooth", True) for p in o.data.polygons]
            kit.add_bump(pm, "pores", 900, 0.6, 0.002) if h is heads[0] else None
    # a lichen-spotted rock beside the bird
    RB = kit.Body(); RB.add(kit.ellipsoid((0.42, 0.34, 0.0), (0.16, 0.11, 0.075), (0, 8, 25)), "rock")
    RB.add(kit.ellipsoid((0.52, 0.42, -0.01), (0.10, 0.08, 0.055), (0, -6, 10)), "rock", 0.04)
    ro, RV, RN = kit.mesh("rock", RB, voxel=0.006, smooth=2)
    co = RV + RN * ((kit.vnoise(RV, 14, 31, 4) - 0.5) * 0.05 + np.abs(kit.vnoise(RV, 40, 32, 2) - 0.5) * 0.02)[:, None]
    ro.data.vertices.foreach_set("co", co.ravel()); ro.data.update(); ro.data.materials.append(sets_b.rock_material("rock", (0.10, 0.095, 0.085)))
    sets_b.sea_plane(-45.0)
    kit.sun(38, -40, strength=3.6, angle_deg=1.5, colour=(1.0, 0.96, 0.9))
    sets_b.sky(38, -40, strength=0.3)
    return dict(centre=(0, -0.01, 0.15), H=0.30, lens=105, fstop=4.0, elev=4, fill=0.55, exposure=-0.15, start=-30)
