"""Seven-spot ladybird (Coccinella septempunctata), real size (about 7 mm long), on a green leaf, macro lens.
Glossy red domed wing cases with seven black spots and a central seam, black pronotum with white front corners,
black head with two pale spots, short clubbed antennae, six thin jointed legs."""
import numpy as np
import kit
import env

META = dict(
    title="Seven-spot ladybird on a green leaf, macro 3D render",
    keywords="ladybird, ladybug, lady beetle, coccinella, seven spot, beetle, insect, bug, macro, red, black spots, leaf, green, "
             "garden, spring, summer, nature, wildlife, animal, close up, cute, lucky, beneficial insect, pest control, aphids, "
             "biology, entomology, education, biodiversity, ecology, gardening, glossy, shiny, small, tiny, detail, "
             "3d render, cgi, realistic, depth of field, bokeh, background, orbit, 360, seamless loop, animation",
)

def build(preview=False):
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    # underside body (black), elytra dome (red), pronotum and head (black); faces -y
    B.add(E((0, 0.0003, 0.00105), (0.0023, 0.0030, 0.00075)), "under")
    B.add(E((0, 0.0006, 0.00125), (0.00285, 0.00335, 0.00235)), "elytra", 0.0001)
    B.cut(kit.box((0, 0, 0.004), (0.01, 0.01, 0.0037)), 0.0001)          # flat underside of the dome
    B.add(E((0, 0.0003, 0.00095), (0.0024, 0.0030, 0.0006)), "under", 0.0002)
    B.add(E((0, -0.00262, 0.00118), (0.00200, 0.00105, 0.00072), (14, 0, 0)), "pronotum", 0.00022)
    B.add(E((0, -0.00345, 0.00082), (0.00098, 0.00062, 0.00052), (20, 0, 0)), "head", 0.00012)
    for sx in (-1, 1):
        # eyes are dark bulges on the head sides
        B.add(S((sx * 0.00074, -0.00362, 0.00092), 0.00026), "eyeb", 0.00006)
        # antennae: short, clubbed, from in front of the eyes
        a0 = np.array((sx * 0.00055, -0.0041, 0.0011)); a1 = a0 + np.array((sx * 0.0004, -0.0006, 0.0002))
        B.add(C(a0, a1, 0.00006, 0.00005), "leg", 0.00003); B.add(E(a1 + np.array((sx * 0.0001, -0.00012, 0.0)), (0.00011, 0.00016, 0.0001)), "leg", 0.00003)
        # legs: coxa under the body -> femur out -> tibia down -> tarsus forward on the leaf
        for k, yy in enumerate((-0.0019, -0.0002, 0.0014)):
            cx = np.array((sx * 0.0010, yy, 0.0006)); kn = np.array((sx * 0.0024, yy + (k - 1) * 0.0004, 0.0009))
            ft = np.array((sx * 0.0030, yy + (k - 1) * 0.0010 - 0.0002, 0.00012)); ts = ft + np.array((sx * 0.0002, -0.0005 if k < 2 else 0.0004, 0.0))
            B.add(C(cx, kn, 0.00019, 0.00015), "leg", 0.00008)
            B.add(C(kn, ft, 0.00014, 0.0001), "leg", 0.00005)
            B.add(C(ft, ts, 0.0001, 0.00008), "leg", 0.00004)
    # the seam between the wing cases, and a slight groove where they meet the pronotum
    B.sub(kit.box((0, 0.0012, 0.0045), (0.000035, 0.0027, 0.0033)), 0.00004)
    ob, V, N = kit.mesh("ladybird", B, voxel=0.00006 if preview else 0.000032, smooth=6)

    W = B.labels(V, 0.00008); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    red = np.array([0.58, 0.028, 0.014]); red2 = np.array([0.70, 0.07, 0.018]); black = np.array([0.012, 0.011, 0.010]); white = np.array([0.70, 0.68, 0.62])
    col = kit.mix(red, red2, kit.smoothstep(0.3, 0.9, kit.vnoise(V, 3000, 1)) * 0.5)
    # seven spots: one on the scutellum straddling the seam, three per wing case
    spots = [((0.0, -0.0019), 0.00062)]
    for sx in (-1, 1):
        spots += [((sx * 0.00150, -0.00125), 0.00052), ((sx * 0.00185, 0.00060), 0.00078), ((sx * 0.00095, 0.00230), 0.00055)]
    sp = np.zeros(len(V))
    for (cx, cy), r in spots:
        d = np.hypot(x - cx, (y - cy) * 0.95) + (kit.vnoise(V, 9000, 7) - 0.5) * 0.00012
        sp = np.maximum(sp, kit.smoothstep(r, r * 0.9, d))
    el = np.clip(g("elytra"), 0, 1) * kit.smoothstep(0.0, 0.25, N[:, 2] + 0.15)
    col = kit.mix(black, kit.mix(col, black, sp), el)
    # pronotum: white front corners
    wp = np.zeros(len(V))
    for sx in (-1, 1):
        wp = np.maximum(wp, kit.smoothstep(0.00048, 0.0004, np.hypot((x - sx * 0.00150) * 0.9, (y + 0.00305) * 1.3)))
    col = kit.mix(col, white, wp * g("pronotum"))
    # head: two small pale spots between the eyes
    hp = np.zeros(len(V))
    for sx in (-1, 1):
        hp = np.maximum(hp, kit.smoothstep(0.00018, 0.00012, np.hypot(x - sx * 0.00042, y + 0.0039)))
    col = kit.mix(col, white * 0.9, hp * g("head") * (N[:, 2] > 0))
    col = kit.mix(col, np.array([0.03, 0.025, 0.02]), g("eyeb"))
    kit.set_colour(ob, col)
    m = kit.skin("ladybird_shell", rough=0.22, sss=0.04, sss_scale=0.0002, coat=1.0, coat_rough=0.025, spec=0.6)
    kit.add_bump(m, "pores", 26000, 0.12, 0.000004); kit.add_bump(m, "noise", 4000, 0.08, 0.000006)
    ob.data.materials.append(m); kit.subsurf(ob, 1)

    # tiny bristles on the legs (fine hairs on tibiae)
    Hh = 0.0045
    env.sun(elev_deg=52, az_deg=-30, strength=3.2, angle_deg=3.0, color=(1.0, 0.97, 0.9))
    env.foliage_world(strength=0.9); env.leaf(Hh, size=13)
    return dict(centre=(0, -0.0003, 0.0013), H=0.0040, lens=100, fstop=64, elev=28, focus=(0, -0.0028, 0.0013), fill=0.34, exposure=0.2, start=-30)
