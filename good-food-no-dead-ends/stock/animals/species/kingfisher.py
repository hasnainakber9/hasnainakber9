"""Common kingfisher (Alcedo atthis), male, perched on a thin mossy branch over a river, real size (about 16 cm long).
Iridescent cobalt-turquoise back stripe, blue-green crown and wings finely spotted with pale blue, orange cheek patch and
underparts, white throat and neck patch, blue-green moustache stripe, long black dagger bill, tiny red feet.
Folded flight feathers and the short tail are separate feather blades. River bokeh behind."""
import math
import numpy as np
import bpy
import kit
import sets_b

META = dict(
    title="Common kingfisher perched on a mossy branch over a river, 3D render",
    keywords="kingfisher, common kingfisher, alcedo atthis, bird, perched, branch, river, stream, wildlife, animal, nature, "
             "blue, turquoise, orange, colourful, iridescent, feathers, bill, beak, small bird, europe, uk, britain, pond, "
             "lake, water, fishing, birdwatching, ornithology, biology, ecology, conservation, education, moss, spring, summer, "
             "3d render, cgi, realistic, depth of field, bokeh, close up, orbit, 360, seamless loop, animation, background",
)

ZB = 0.0105   # top of the branch under the feet

def build(preview=False):
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    o = np.array([0, 0, ZB - 0.011])          # the bird sits low: belly just above the branch, legs very short
    p = lambda *v: np.array(v, float) + o
    # posture: body tilted ~45 degrees, big head, short neck (bird faces -y)
    B.add(E(p(0, 0.008, 0.041), (0.0215, 0.029, 0.0235), (-48, 0, 0)), "body")
    B.add(E(p(0, -0.008, 0.046), (0.0205, 0.021, 0.025)), "breast", 0.010)
    B.add(E(p(0, -0.007, 0.066), (0.0170, 0.017, 0.016)), "neck", 0.010)
    B.add(E(p(0, -0.013, 0.081), (0.0200, 0.0240, 0.0200), (-8, 0, 0)), "head", 0.010)
    # dagger bill: upper and lower mandibles, slightly compressed
    B.add(C(p(0, -0.032, 0.0838), p(0, -0.081, 0.0772), 0.0058, 0.0007), "bill", 0.004)
    B.add(C(p(0, -0.031, 0.0772), p(0, -0.079, 0.0762), 0.0050, 0.0007), "bill", 0.003)
    B.sub(E(p(0, -0.059, 0.0800), (0.02, 0.022, 0.00035), (-6, 0, 0)), 0.0003)
    for sx in (-1, 1):
        B.add(E(p(sx * 0.0175, 0.016, 0.040), (0.0075, 0.030, 0.016), (-50, sx * 3, 0)), "wing", 0.007)
        # tiny red feet gripping the branch: three toes forward over the top, one back
        ank = p(sx * 0.0085, -0.002, 0.0128)
        B.tube([p(sx * 0.010, 0.002, 0.022), ank], [0.0030, 0.0019], "leg", 0.004)
        for k, ang in enumerate(np.radians([-25, 0, 25, 180])):
            d = np.array([np.sin(ang) * 0.6 + sx * 0.1, -np.cos(ang), 0])
            d /= np.linalg.norm(d); t2 = ank + d * (0.008 if k < 3 else 0.006); t2[2] = ZB + 0.0012 - 0.004 * abs(d[1]) * 0.5
            B.add(C(ank, t2, 0.0013, 0.0009), "foot", 0.0012)
    ob, V, N = kit.mesh("kingfisher", B, voxel=0.0005 if preview else 0.00028, smooth=6)

    W = B.labels(V, 0.0012); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2] - (ZB - 0.011); ax = np.abs(x)
    orange = np.array([0.78, 0.30, 0.05]); white = np.array([0.85, 0.84, 0.80])
    teal = np.array([0.0, 0.20, 0.30]); green = np.array([0.0, 0.19, 0.26]); cobalt = np.array([0.0, 0.52, 0.95])
    spot = np.array([0.25, 0.75, 0.90])
    # upperparts blue-green; underparts orange (front, below the cheek line)
    a = np.abs(np.arctan2(x, -y))
    col = np.tile(green, (len(V), 1)) * (0.97 + 0.06 * kit.vnoise(V, 300, 3))[:, None]
    under = kit.smoothstep(1.55, 1.25, a) * kit.smoothstep(0.072, 0.064, z) * np.clip(g("body") + g("breast") + g("neck"), 0, 1)
    col = kit.mix(col, kit.mix(orange, np.array([0.55, 0.17, 0.03]), kit.smoothstep(0.045, 0.02, z) * 0.6) * (0.92 + 0.16 * kit.vnoise(V, 600, 5))[:, None], under)
    # electric cobalt/turquoise back stripe down the middle of the back
    back = kit.smoothstep(0.0095, 0.0045, ax) * kit.smoothstep(-0.004, 0.004, y) * (1 - under)
    col = kit.mix(col, cobalt, back)
    # crown and wing coverts finely spotted / barred with pale blue
    crown = g("head") * kit.smoothstep(0.080, 0.088, z) * (1 - kit.smoothstep(-0.03, -0.034, y))
    cw = kit.mix(teal, spot, kit.smoothstep(0.80, 0.86, kit.vnoise(V, 3600, 9, 1)) * 0.75)
    col = kit.mix(col, cw, crown)
    cov = g("wing") * kit.smoothstep(0.034, 0.048, z) * kit.smoothstep(0.83, 0.88, kit.vnoise(V, 3400, 11, 1))
    col = kit.mix(col, spot * 0.8, cov * 0.8)
    # face: orange cheek patch from bill base under/behind the eye, white throat and white neck patch, moustache stripe
    hz = g("head") + g("neck")
    cheek = hz * kit.smoothstep(0.084, 0.080, z) * kit.smoothstep(0.069, 0.074, z) * kit.smoothstep(-0.034, -0.026, y) * kit.smoothstep(0.004, 0.012, y * -1 + 0.0) * 0 \
        + hz * kit.smoothstep(0.0855, 0.0815, z) * kit.smoothstep(0.0700, 0.0730, z) * kit.smoothstep(0.003, -0.002, y) * kit.smoothstep(0.008, 0.014, ax)
    col = kit.mix(col, orange * 1.05, np.clip(cheek, 0, 1))
    neckw = hz * np.exp(-(((y - 0.004) / 0.006) ** 2 + ((z - 0.069) / 0.006) ** 2)) * kit.smoothstep(0.010, 0.016, ax)
    col = kit.mix(col, white, np.clip(neckw * 1.4, 0, 1))
    throat = hz * kit.smoothstep(0.012, 0.006, ax) * kit.smoothstep(0.076, 0.071, z) * kit.smoothstep(0.060, 0.066, z) * (y < -0.008)
    col = kit.mix(col, white, np.clip(throat * 1.3, 0, 1))
    mous = hz * np.exp(-(((z - 0.0675 - (y + 0.03) * 0.25) / 0.0026) ** 2)) * kit.smoothstep(0.002, -0.004, y) * kit.smoothstep(0.009, 0.014, ax)
    col = kit.mix(col, teal, np.clip(mous, 0, 1))
    col = kit.mix(col, np.array([0.012, 0.012, 0.014]), g("bill"))
    col = kit.mix(col, np.array([0.80, 0.16, 0.08]), np.clip(g("leg") + g("foot"), 0, 1))
    kit.set_colour(ob, col)
    blue = np.clip(1 - under - np.clip(cheek, 0, 1) - g("bill") - g("leg") - g("foot"), 0, 1) * (1 - np.clip(neckw * 1.4 + throat * 1.3, 0, 1))
    kit.set_attr(ob, back * 240.0, "film")                      # iridescence on the electric-blue back stripe only
    kit.set_attr(ob, 0.5 - 0.25 * g("bill") - 0.08 * blue - 0.1 * back, "rough")
    m = kit.skin("kingfisher_plumage", rough=0.5, rough_attr="rough", sss=0.0, sheen=0.3, sheen_rough=0.3, spec=0.5)
    nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    try:   # iridescence on the blue feathers: thin-film thickness from the 'film' attribute
        fa = nt.nodes.new("ShaderNodeAttribute"); fa.attribute_name = "film"; nt.links.new(fa.outputs["Fac"], bs.inputs["Thin Film Thickness"])
        bs.inputs["Thin Film IOR"].default_value = 1.55
    except KeyError: pass
    kit.add_bump(m, "feathers", 1500.0, 0.10, 0.00015, stretch=(1, 1, 0.55)); kit.add_bump(m, "noise", 5000.0, 0.08, 0.00006)
    ob.data.materials.append(m)
    kit.eye("eye-1", p(-0.0164, -0.024, 0.0840), 0.0034, (-0.9, -0.35, 0.1), iris=((0.12, 0.06, 0.03), (0.04, 0.02, 0.01)), pupil_size=0.6, seed=2)
    kit.eye("eye1", p(0.0164, -0.024, 0.0840), 0.0034, (0.9, -0.35, 0.1), iris=((0.12, 0.06, 0.03), (0.04, 0.02, 0.01)), pupil_size=0.6, seed=3)

    # folded flight feathers (primaries/secondaries) and the short tail, as feather blades
    fm = kit.skin("kingfisher_flight", rough=0.45, sss=0.0, sheen=0.25, sheen_rough=0.3, spec=0.5)
    kit.add_bump(fm, "wrinkles", 2500.0, 0.25, 0.0001)
    items = []
    down = np.array([0, 0.62, -0.78])
    for sx in (-1, 1):
        for k in range(6):
            root = p(sx * (0.0215 - 0.0012 * k), 0.016 + 0.004 * k, 0.042 - 0.004 * k)
            d = down + np.array([sx * 0.04 * (1 - k / 5) - sx * 0.05, 0.05 * k / 5, 0])
            items.append(dict(root=root, dir=d, side=np.array([sx * 0.2, 0.75, 0.6]), length=0.040 - 0.002 * k, width=0.0078, curve=0.06,
                              asym=0.3, colour=lambda u, v: tuple(kit.mix(np.array([0.02, 0.20, 0.26]), np.array([0.01, 0.05, 0.07]), min(1, max(0, (u - 0.6) / 0.4))))))
    for k in range(5):
        t = (k - 2) / 2
        items.append(dict(root=p(t * 0.0022, 0.030 + 0.001 * abs(t), 0.014 + 0.001 * k), dir=np.array([t * 0.06, 0.55, -0.83]), side=np.array([1, 0, 0]), length=0.021, width=0.0095,
                          curve=0.04, colour=(0.0, 0.18, 0.40)))
    kit.feather_mesh("flight_feathers", items, fm)

    # setting: a thin mossy branch over a river
    pts = [(-0.30, 0.02, -0.012), (-0.12, 0.004, -0.003), (0.0, 0.0, 0.0), (0.12, -0.006, 0.004), (0.28, -0.03, 0.018)]
    br = sets_b.branch(pts, [0.012, 0.011, 0.0105, 0.0095, 0.008], voxel=0.0009 if preview else 0.0005)
    twig = sets_b.branch([(0.10, -0.004, 0.003), (0.16, 0.04, 0.05), (0.19, 0.07, 0.09)], [0.005, 0.0035, 0.002], voxel=0.0006, name="twig")
    sets_b.moss(br, 4000 if preview else 22000, 0.0028, seed=5, exclude=lambda P: (np.abs(P[:, 0]) > 0.025) * kit.smoothstep(0.42, 0.55, kit.vnoise(P, 30, 17, 2)))
    sets_b.river_world(strength=0.9)
    kit.sun(35, -35, strength=4.5, angle_deg=1.5, colour=(1.0, 0.95, 0.86))
    return dict(centre=(0, -0.014, ZB + 0.040), H=0.105, lens=105, fstop=7.1, elev=6, focus=tuple(p(0, -0.026, 0.084)), fill=0.55, exposure=0.35, start=-35)
