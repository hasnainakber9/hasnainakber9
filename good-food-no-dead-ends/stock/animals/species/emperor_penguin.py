"""Emperor penguin (Aptenodytes forsteri) standing on wind-packed Antarctic snow, real size (about 1.1 m tall).
Black head and back with a blue-grey sheen, white belly warming to pale yellow on the upper chest, yellow-orange
ear patches running down the neck sides, a long down-curved bill with the orange-pink mandible plate, flippers dark
above and white below, grey scaly feet. Low polar sun, physical sky."""
import numpy as np
import kit
import sets_b

META = dict(
    title="Emperor penguin standing on Antarctic snow, 3D render",
    keywords="emperor penguin, penguin, antarctica, antarctic, bird, snow, ice, polar, cold, winter, wildlife, animal, nature, "
             "aptenodytes forsteri, south pole, frozen, white, black, yellow, flightless, seabird, climate change, global warming, "
             "conservation, endangered, environment, ecology, biology, zoology, education, 3d render, cgi, realistic, standing, "
             "sunlight, sky, landscape, cute, majestic, orbit, 360, seamless loop, animation, background",
)

def _seg_dist(P, a, b):
    a = np.asarray(a, float); b = np.asarray(b, float); ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)

def build(preview=False):
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    # body: a heavy pear, belly low and forward (bird faces -y)
    # tall, upright body with a full lower belly; small head; neck merging smoothly (bird faces -y)
    B.add(E((0, 0.015, 0.43), (0.19, 0.19, 0.39), (6, 0, 0)), "body")
    B.add(E((0, -0.045, 0.28), (0.195, 0.19, 0.23)), "body", 0.10)                                  # full lower belly
    B.add(E((0, 0.0, 0.70), (0.145, 0.15, 0.25), (-6, 0, 0)), "body", 0.12)                         # chest/shoulders
    B.add(E((0, 0.0, 0.89), (0.092, 0.10, 0.11)), "neck", 0.08)
    B.add(E((0, -0.012, 1.000), (0.068, 0.088, 0.066), (-10, 0, 0)), "head", 0.06)
    # bill: ~8 cm, slender, slightly down-curved, laterally flattened (chain of narrow ellipsoids)
    up = [(-0.090, 0.996, 0.017), (-0.115, 0.991, 0.0135), (-0.140, 0.984, 0.011), (-0.163, 0.975, 0.0085), (-0.183, 0.965, 0.0062), (-0.198, 0.955, 0.0040), (-0.207, 0.947, 0.0022)]
    for (yy, zz, r) in up:
        B.add(E((0, yy, zz), (r * 0.62, 0.016, r)), "bill", 0.012)
    lo = [(-0.095, 0.975, 0.011), (-0.125, 0.970, 0.0085), (-0.155, 0.962, 0.0065), (-0.180, 0.953, 0.0045), (-0.196, 0.946, 0.0028)]
    for (yy, zz, r) in lo:
        B.add(E((0, yy, zz), (r * 0.7, 0.017, r * 0.8)), "jaw", 0.010)
    B.sub(E((0, -0.150, 0.9715), (0.03, 0.065, 0.0009), (14, 0, 0)), 0.0012)                        # gape line
    for sx in (-1, 1):
        # flippers: flat, held against the sides, tips pointing down and back
        B.add(E((sx * 0.170, 0.04, 0.56), (0.016, 0.060, 0.20), (12, -sx * 3, 0)), "flipper", 0.05)
        # feet: broad, partly under the belly feathers, three toes forward with claws
        ft = np.array([sx * 0.072, -0.085, 0.018])
        B.add(E(ft, (0.045, 0.055, 0.020)), "foot", 0.02)
        for k, ang in enumerate(np.radians([-28, 0, 28])):
            d = np.array([np.sin(ang) + sx * 0.15, -np.cos(ang), 0]); d /= np.linalg.norm(d)
            tip = ft + d * 0.062; tip[2] = 0.011
            B.add(C(ft + d * 0.02, tip, 0.014, 0.008), "foot", 0.01)
            B.add(C(tip, tip + d * 0.02 + np.array([0, 0, -0.006]), 0.0055, 0.0015), "claw", 0.003)
    B.add(E((0, 0.17, 0.06), (0.05, 0.08, 0.026), (-18, 0, 0)), "tail", 0.07)
    ob, V, N = kit.mesh("penguin", B, voxel=0.006 if preview else 0.003, smooth=6)

    W = B.labels(V, 0.012); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    black = np.array([0.016, 0.018, 0.024]); white = np.array([0.80, 0.80, 0.78]); cream = np.array([0.98, 0.84, 0.45])
    gold = np.array([1.0, 0.40, 0.0]); yellow = np.array([1.0, 0.66, 0.08])
    a = np.abs(np.arctan2(x, -y))                         # 0 = straight ahead, pi = straight back
    lim = 1.25 - 0.42 * kit.smoothstep(0.55, 0.86, z)       # white front: broad on the belly, narrowing up the chest
    ztop = 0.80 + 10.0 * x * x                           # black throat comes down in a rounded U
    front = kit.smoothstep(lim + 0.10, lim - 0.10, a) * kit.smoothstep(ztop + 0.02, ztop - 0.02, z) * np.clip(g("body") + g("neck"), 0, 1)
    col = np.tile(black, (len(V), 1)) * (1 + 0.6 * kit.smoothstep(0.85, 0.55, z) * kit.smoothstep(1.6, 2.6, a))[:, None]   # faint blue-grey lower back
    col = kit.mix(col, white, front)
    col = kit.mix(col, cream, front * kit.smoothstep(0.58, 0.80, z) * kit.smoothstep(0.93, 0.84, z))
    # ear patches: broad comma behind the eye, the tail narrowing down the neck side and fading into the upper breast
    for sx in (-1, 1):
        q = (V - np.array([sx * 0.060, 0.028, 0.985])) / np.array([1.0, 0.040, 0.046])
        blob = kit.smoothstep(1.15, 0.75, np.linalg.norm(q[:, 1:], axis=1))
        A, Bp = np.array([0.012, 0.950]), np.array([-0.070, 0.815]); ab = Bp - A            # comma tail, in side view (y, z)
        YZ = V[:, 1:]; t = np.clip(((YZ - A) @ ab) / (ab @ ab), 0, 1); dd = np.linalg.norm(YZ - (A + t[:, None] * ab), axis=1)
        tail = kit.smoothstep(0.036 - 0.024 * t, 0.018 - 0.012 * t, dd) * kit.smoothstep(0.15, 0.45, N[:, 0] * sx)
        ear = np.maximum(blob, tail) * kit.smoothstep(0.02, 0.04, x * sx)
        col = kit.mix(col, kit.mix(gold, yellow, kit.smoothstep(0.97, 0.86, z)), np.clip(ear, 0, 1))
        col = kit.mix(col, kit.mix(yellow, cream, 0.5), tail * kit.smoothstep(0.87, 0.81, z) * (x * sx > 0))
    col = kit.mix(col, black, g("flipper"))               # flippers dark (the white underside faces the body)
    # bill: black with the orange-pink plate along the basal two-thirds of the lower mandible
    bill = np.clip(g("bill") + g("jaw"), 0, 1)
    plate = g("jaw") * kit.smoothstep(-0.098, -0.108, y) * kit.smoothstep(-0.192, -0.178, y) * kit.smoothstep(0.3, 0.7, np.abs(N[:, 0])) * (z < 0.973)
    col = kit.mix(col, np.array([0.025, 0.025, 0.028]), bill)
    col = kit.mix(col, np.array([0.95, 0.45, 0.33]), np.clip(plate * 1.8, 0, 1))
    feet = np.clip(g("foot") + g("claw"), 0, 1) * kit.smoothstep(0.065, 0.04, z)
    col = kit.mix(col, np.array([0.07, 0.07, 0.075]) * (0.7 + 0.6 * (kit.vnoise(V, 900, 4, 1) > 0.5))[:, None], feet)
    col = kit.mix(col, np.array([0.02, 0.02, 0.02]), g("claw"))
    col = col * (0.94 + 0.12 * kit.vnoise(V, 40, 7))[:, None]
    col = kit.mix(col, col * np.array([0.84, 0.82, 0.78]), front * kit.smoothstep(0.35, 0.1, z) * kit.vnoise(V, 9, 8))   # belly soiled low down
    kit.set_colour(ob, col)
    # dark back slightly glossy, white belly matte, bill and claws harder
    kit.set_attr(ob, 0.68 - 0.30 * (1 - front) - 0.15 * bill + 0.05 * feet, "rough")
    m = kit.skin("penguin_plumage", rough=0.55, rough_attr="rough", sss=0.0, sheen=0.25, sheen_rough=0.35, spec=0.5)
    kit.add_bump(m, "scales", 110.0, 0.16, 0.0012, stretch=(1, 1, 0.6))          # short overlapping feathers (~1.5 cm)
    kit.add_bump(m, "feathers", 320.0, 0.15, 0.0005, stretch=(1, 1, 0.5))
    kit.add_bump(m, "noise", 1200.0, 0.08, 0.0002)
    ob.data.materials.append(m)   # no subsurf: the 2.6 mm marching-cubes mesh is already smooth, and subsurf costs GBs
    for sx in (-1, 1):
        kit.eye(f"eye{sx}", (sx * 0.0585, -0.045, 1.008), 0.0085, (sx * 0.85, -0.5, 0.1),
                iris=((0.18, 0.08, 0.04), (0.06, 0.03, 0.02)), pupil="round", pupil_size=0.55, iris_size=0.9, seed=sx + 2)

    # setting: wind-packed snow, low sun, physical sky
    sets_b.snow_field(size=2500.0, res=300 if preview else 420, flat_r=0.45)
    kit.sun(14, -50, strength=3.6, angle_deg=0.8, colour=(1.0, 0.92, 0.82))
    sets_b.sky(14, -50, strength=0.22)
    sets_b.ice_ridges(seed=3)
    return dict(centre=(0, 0, 0.56), H=1.12, lens=85, fstop=4.0, elev=6, focus=(0, -0.06, 1.0), fill=0.78, exposure=-0.4, start=-20)
