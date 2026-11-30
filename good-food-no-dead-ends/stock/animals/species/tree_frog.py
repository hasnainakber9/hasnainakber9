"""Red-eyed tree frog (Agalychnis callidryas) sitting on a leaf, real size (about 5.5 cm long), macro lens.
Green back with fine pale specks, blue flanks with cream bars, orange toes with sticky pads, red eyes with
vertical slit pupils, wet translucent skin."""
import numpy as np
import bpy
import kit
import env   # stock/env.py: leaf, foliage bokeh world, sun

META = dict(
    title="Red-eyed tree frog on a green leaf, macro 3D render",
    keywords="red-eyed tree frog, frog, amphibian, rainforest, tropical, jungle, leaf, green, red eyes, macro, wildlife, animal, "
             "nature, costa rica, central america, agalychnis, exotic, colourful, wet, close up, biodiversity, conservation, "
             "ecology, biology, zoology, education, 3d render, cgi, realistic, depth of field, bokeh, background, cute, toad, "
             "herpetology, endangered, environment, rain, tree, sitting, orbit, 360, seamless loop, animation",
)

def build(preview=False):
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    # torso and head (frog faces -y)
    B.add(E((0, 0.005, 0.0102), (0.0118, 0.0165, 0.0098), (-14, 0, 0)), "body")
    B.add(E((0, 0.0135, 0.0135), (0.0088, 0.0075, 0.0060)), "body", 0.006)                       # hip hump
    B.add(E((0, -0.012, 0.0115), (0.0108, 0.0100, 0.0072), (5, 0, 0)), "head", 0.006)
    B.add(E((0, -0.0205, 0.0095), (0.0072, 0.0055, 0.0045), (15, 0, 0)), "head", 0.005)        # snout
    for sx in (-1, 1):
        B.add(S((sx * 0.0084, -0.0122, 0.0160), 0.0044), "lid", 0.0018)                        # eye bulges
        sh, el, wr = (sx * 0.0085, -0.006, 0.0065), (sx * 0.0135, -0.012, 0.0030), (sx * 0.0105, -0.019, 0.0016)
        B.tube([sh, el, wr], [0.0025, 0.0018, 0.0014], "arm", 0.003, 0.0012)
        for k, ang in enumerate(np.radians([-35, -10, 15, 40])):
            d = np.array([sx * np.sin(ang + sx * 0.3), -np.cos(ang + sx * 0.3), -0.05]); L = 0.0040 + 0.0012 * (k in (1, 2))
            tip = np.array(wr) + d * L; tip[2] = 0.0011
            B.add(C(wr, tip, 0.0009, 0.0007), "toe", 0.0007); B.add(S(tip, 0.00095), "pad", 0.0005)
        hip, knee, heel = (sx * 0.0085, 0.017, 0.0065), (sx * 0.0158, 0.002, 0.0055), (sx * 0.0150, 0.0155, 0.0030)
        B.tube([hip, knee], [0.0048, 0.0034], "thigh", 0.004)
        B.tube([knee, heel], [0.0034, 0.0024], "leg", 0.0013)
        ank = (sx * 0.0172, 0.008, 0.0015)
        B.tube([heel, ank], [0.0022, 0.0017], "leg", 0.001)
        for k, ang in enumerate(np.radians([-50, -25, 0, 25, 50])):
            d = np.array([sx * np.sin(ang + sx * 0.5), -np.cos(ang + sx * 0.5), 0]); L = 0.0040 + 0.0022 * np.sin((k + 0.5) / 5 * np.pi)
            tip = np.array(ank) + d * L; tip[2] = 0.0010
            B.add(C(ank, tip, 0.0009, 0.0007), "toe", 0.0007); B.add(S(tip, 0.0009), "pad", 0.0005)
    B.sub(E((0, -0.0175, 0.0086), (0.0083, 0.0082, 0.00045), (12, 0, 0)), 0.0005)                # mouth line
    ob, V, N = kit.mesh("frog", B, voxel=0.0004 if preview else 0.00022, smooth=6)

    W = B.labels(V, 0.0012); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    green = np.array([0.075, 0.25, 0.035]); lime = np.array([0.20, 0.40, 0.03]); blue = np.array([0.035, 0.09, 0.42])
    cream = np.array([0.80, 0.72, 0.42]); belly = np.array([0.78, 0.74, 0.60]); orange = np.array([0.80, 0.32, 0.05])
    n1 = kit.vnoise(V, 900, 1)
    col = kit.mix(green, lime, kit.smoothstep(0.3, 0.9, n1) * 0.35)
    # flanks: blue with cream vertical bars, below the green line on the torso sides
    side = kit.smoothstep(0.45, 0.8, np.abs(N[:, 0])) * kit.smoothstep(0.0125, 0.0098, z) * kit.smoothstep(-0.012, -0.006, y) * (g("body") + g("thigh") * 0.6)
    bars = kit.smoothstep(0.55, 0.75, np.sin(y * 2 * np.pi / 0.0062 + 0.8 * kit.vnoise(V, 300, 2) * 6) * 0.5 + 0.5)
    flank = kit.mix(blue, cream, bars * kit.smoothstep(0.0115, 0.008, z) * g("body"))
    col = kit.mix(col, flank, side)
    # inner thighs and the hidden side of legs blue; belly cream; toes and pads orange
    under = kit.smoothstep(0.0, -0.5, N[:, 2])
    col = kit.mix(col, blue, (g("thigh") + g("leg")) * under * 0.8)
    col = kit.mix(col, belly, under * (g("body") + g("head")) * kit.smoothstep(0.006, 0.003, z))
    col = kit.mix(col, orange, np.clip(g("toe") + g("pad"), 0, 1) * kit.smoothstep(0.004, 0.0025, z))
    # fine pale specks on the back, eyelids slightly veined
    specks = (kit.vnoise(V, 4200, 5, 1) > 0.95) * (N[:, 2] > 0.2)
    col = kit.mix(col, np.array([0.75, 0.85, 0.65]), specks * 0.35)
    col = kit.mix(col, np.array([0.10, 0.25, 0.05]), g("lid") * 0.5)
    kit.set_colour(ob, col)
    m = kit.skin("frog_skin", rough=0.38, sss=0.45, sss_radius=(0.5, 1.0, 0.35), sss_scale=0.002, coat=0.4, coat_rough=0.18, spec=0.5)
    kit.add_bump(m, "pores", 2400, 0.3, 0.00015); kit.add_bump(m, "pores", 7000, 0.35, 0.00005); kit.add_bump(m, "noise", 900, 0.15, 0.00012, detail=6)
    ob.data.materials.append(m)   # no subsurf: fine voxels are smooth enough and subsurf on big meshes exhausts memory
    for sx in (-1, 1):   # eyeballs sit in the bulges, looking out and slightly forward
        kit.eye(f"eye{sx}", (sx * 0.0091, -0.0127, 0.0167), 0.0042, (sx * 0.9, -0.35, 0.4),
                iris=((0.85, 0.03, 0.01), (0.55, 0.01, 0.005)), pupil="vslit", pupil_size=0.42, iris_size=1.15, seed=3 + sx)
        eo = bpy.data.objects[f"eye{sx}"]; ev = np.array([v.co[:] for v in eo.data.vertices])
        ca = eo.data.color_attributes["col"]; ec = np.array([c.color[:3] for c in ca.data])
        net = kit.smoothstep(0.035, 0.0, np.abs(kit.vnoise(ev, 1400, 11 + sx, 2) - 0.5))      # the dark reticulated net in the iris
        ec = kit.mix(ec, ec * 0.18, net * 0.85 * (ev[:, 1] > 0)); kit.set_colour(eo, ec)

    # setting: a broad tropical leaf, green rainforest bokeh, soft high sun
    Hh = 0.03
    env.sun(elev_deg=50, az_deg=-30, strength=3.0, angle_deg=3.0, color=(1.0, 0.97, 0.9))
    env.foliage_world(strength=0.9); env.leaf(Hh, size=10)
    return dict(centre=(0, -0.002, 0.009), H=0.026, lens=100, fstop=22, elev=24, focus=(0, -0.013, 0.0155), fill=0.42, exposure=0.2, start=-25)
