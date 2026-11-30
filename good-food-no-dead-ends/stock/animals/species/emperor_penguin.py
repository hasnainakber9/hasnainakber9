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
    B.add(E((0, 0.01, 0.40), (0.21, 0.205, 0.36), (6, 0, 0)), "body")
    B.add(E((0, -0.035, 0.28), (0.20, 0.19, 0.24)), "body", 0.10)                                   # belly sag
    B.add(E((0, 0.0, 0.68), (0.16, 0.16, 0.24), (-6, 0, 0)), "body", 0.12)                     # chest/shoulders
    B.add(E((0, 0.0, 0.88), (0.11, 0.115, 0.115)), "neck", 0.08)
    B.add(E((0, -0.015, 0.985), (0.086, 0.105, 0.084), (-8, 0, 0)), "head", 0.06)
    # bill: long, slender, slightly down-curved; laterally flattened by two thin ellipsoids
    B.add(E((0, -0.135, 0.968), (0.020, 0.075, 0.020), (14, 0, 0)), "bill", 0.025)
    B.add(E((0, -0.185, 0.951), (0.010, 0.040, 0.011), (20, 0, 0)), "bill", 0.012)
    B.add(E((0, -0.112, 0.955), (0.022, 0.050, 0.013), (8, 0, 0)), "jaw", 0.012)                   # lower mandible
    B.sub(E((0, -0.135, 0.959), (0.04, 0.08, 0.0012), (12, 0, 0)), 0.002)                            # gape line
    for sx in (-1, 1):
        # flippers: flat, hanging slightly out from the sides, tips pointing down and back
        B.add(E((sx * 0.172, 0.04, 0.55), (0.017, 0.062, 0.20), (12, -sx * 3, 0)), "flipper", 0.05)
        # feet: broad, mostly under the belly feathers, three toes forward with claws
        ft = np.array([sx * 0.075, -0.07, 0.020])
        B.add(E(ft, (0.048, 0.06, 0.022)), "foot", 0.02)
        for k, ang in enumerate(np.radians([-28, 0, 28])):
            d = np.array([np.sin(ang) + sx * 0.15, -np.cos(ang), 0]); d /= np.linalg.norm(d)
            tip = ft + d * 0.065; tip[2] = 0.012
            B.add(C(ft + d * 0.02, tip, 0.016, 0.009), "foot", 0.012)
            B.add(C(tip, tip + d * 0.018 + np.array([0, 0, -0.006]), 0.006, 0.002), "claw", 0.003)
    B.add(E((0, 0.17, 0.06), (0.05, 0.08, 0.026), (-18, 0, 0)), "tail", 0.07)
    ob, V, N = kit.mesh("penguin", B, voxel=0.006 if preview else 0.0026, smooth=6)

    W = B.labels(V, 0.012); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    black = np.array([0.018, 0.020, 0.026]); back = np.array([0.045, 0.052, 0.065])
    white = np.array([0.80, 0.80, 0.78]); cream = np.array([0.98, 0.85, 0.45]); gold = np.array([1.0, 0.56, 0.07])
    # front angle around the vertical (0 = straight ahead, pi = straight back)
    a = np.abs(np.arctan2(x, -y))
    # the white front: broad on the belly, narrowing up to the chest, ending under the throat
    lim = 1.25 - 0.40 * kit.smoothstep(0.55, 0.86, z)
    ztop = 0.79 + 1.3 * np.abs(x)                       # the black throat comes down to a rounded point at the centre
    front = kit.smoothstep(lim + 0.10, lim - 0.10, a) * kit.smoothstep(ztop + 0.02, ztop - 0.02, z)
    torso = g("body") + g("neck")
    col = kit.mix(back, black, kit.smoothstep(0.65, 0.95, z))
    col = kit.mix(col, white, front * torso)
    # pale yellow wash on the upper chest
    col = kit.mix(col, cream, front * torso * kit.smoothstep(0.58, 0.80, z) * kit.smoothstep(0.92, 0.84, z) * 1.0)
    # black throat bib comes down to a point on the chest
    # ear patches: bright behind the eye, a narrowing band down the neck side into the chest
    for sx in (-1, 1):
        d1 = _seg_dist(V, (sx * 0.078, 0.03, 0.985), (sx * 0.092, -0.005, 0.925))
        d2 = _seg_dist(V, (sx * 0.095, -0.005, 0.93), (sx * 0.105, -0.085, 0.80))
        ear = np.maximum(kit.smoothstep(0.055, 0.02, d1), kit.smoothstep(0.04, 0.008, d2) * 0.85)
        ear *= (x * sx > 0.03)
        col = kit.mix(col, kit.mix(gold, np.array([1.0, 0.78, 0.25]), kit.smoothstep(0.96, 0.84, z)), ear)
        col = kit.mix(col, kit.mix(gold, cream, 0.5), kit.smoothstep(0.03, 0.012, d2) * kit.smoothstep(0.86, 0.80, z) * (x * sx > 0))
    # flippers: dark above (outer face), white underneath, with a white trailing edge
    outer = kit.smoothstep(-0.2, 0.3, N[:, 0] * np.sign(x))
    fl = kit.mix(back, white, kit.smoothstep(0.38, 0.36, z) * 0.6)                # dark flipper, paler at the tip
    col = kit.mix(col, fl, g("flipper"))
    # bill and feet
    bill = np.clip(g("bill") + g("jaw"), 0, 1)
    plate = g("jaw") * (y < -0.118) * kit.smoothstep(0.952, 0.948, z) * kit.smoothstep(-0.20, -0.16, y) * kit.smoothstep(0.4, 0.8, np.abs(N[:, 0]))
    col = kit.mix(col, np.array([0.03, 0.03, 0.032]), bill)
    col = kit.mix(col, np.array([0.95, 0.42, 0.32]), np.clip(plate * 1.6, 0, 1))
    feet = np.clip(g("foot") + g("claw"), 0, 1) * kit.smoothstep(0.07, 0.04, z)
    col = kit.mix(col, np.array([0.06, 0.06, 0.065]) * (0.8 + 0.4 * kit.vnoise(V, 300, 4))[:, None], feet)
    col = col * (0.92 + 0.16 * kit.vnoise(V, 40, 7))[:, None]
    col = kit.mix(col, col * np.array([0.82, 0.80, 0.76]), front * kit.smoothstep(0.35, 0.1, z) * kit.vnoise(V, 9, 8))   # belly soiled low down                     # gentle plumage variation
    kit.set_colour(ob, col)
    # roughness: plumage soft, bill and claws harder
    kit.set_attr(ob, 0.55 - 0.3 * bill - 0.15 * feet, "rough")
    m = kit.skin("penguin_plumage", rough=0.55, rough_attr="rough", sss=0.08, sss_radius=(1, 0.8, 0.7), sss_scale=0.01,
                 sheen=0.35, sheen_rough=0.35, spec=0.45)
    kit.add_bump(m, "feathers", 170.0, 0.35, 0.0016, stretch=(1, 1, 0.55))
    kit.add_bump(m, "feathers", 55.0, 0.18, 0.0025, stretch=(1, 1, 0.5)); kit.add_bump(m, "noise", 900.0, 0.08, 0.0003)
    ob.data.materials.append(m)   # no subsurf: the 2.6 mm marching-cubes mesh is already smooth, and subsurf costs GBs
    for sx in (-1, 1):
        kit.eye(f"eye{sx}", (sx * 0.060, -0.052, 1.003), 0.0085, (sx * 0.85, -0.5, 0.1),
                iris=((0.18, 0.08, 0.04), (0.06, 0.03, 0.02)), pupil="round", pupil_size=0.55, iris_size=0.9, seed=sx + 2)

    # setting: wind-packed snow, low sun, physical sky
    sets_b.snow_field(size=2500.0, res=300 if preview else 420, flat_r=0.45)
    kit.sun(14, -50, strength=3.6, angle_deg=0.8, colour=(1.0, 0.92, 0.82))
    sets_b.sky(14, -50, strength=0.22)
    return dict(centre=(0, 0, 0.56), H=1.12, lens=85, fstop=4.0, elev=6, fill=0.62, exposure=-0.4, start=-20)
