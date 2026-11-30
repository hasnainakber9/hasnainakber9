"""American flamingo (Phoenicopterus ruber) standing on one leg in a shallow lagoon, real size (about 1.4 m tall).
S-curved neck, small head with a yellow eye, thick bill bent down at the middle (pale base, black tip), salmon-pink
plumage with coral-red wing coverts and black flight feathers along the folded wing, long thin pink legs, the other
leg folded up under the belly. Warm low sun, glassy water with reflections."""
import math
import numpy as np
import bpy
import kit
from sets_c import spline, lagoon, sky
import env

META = dict(
    title="Pink flamingo standing on one leg in a shallow lagoon at golden hour, 3D render",
    keywords="flamingo, pink flamingo, bird, wading bird, lagoon, water, reflection, wildlife, animal, nature, tropical, "
             "caribbean, florida, africa, wetland, one leg, standing, pink, feathers, plumage, beak, elegant, exotic, "
             "golden hour, sunset, warm light, calm, shallow water, lake, birdwatching, ornithology, zoology, biology, "
             "education, summer, travel, conservation, 3d render, cgi, realistic, orbit, 360, seamless loop, animation",
)

def _project(B, P, it=4, h=1e-4):
    """Pull points onto the zero surface of a Body (Newton steps along the numeric gradient)."""
    P = np.array(P, float)
    for _ in range(it):
        d = B.eval(P)
        g = np.stack([(B.eval(P + np.eye(3)[i] * h) - d) / h for i in range(3)], 1)
        g /= np.linalg.norm(g, axis=1)[:, None] + 1e-12
        P = P - g * d[:, None]
    return P, g

def build(preview=False):
    E, C, S = kit.ellipsoid, kit.cone, kit.sphere
    # ------------------------------------------------------------------ plumage: body, neck, head (faces -y)
    B = kit.Body()
    B.add(E((0, 0.02, 0.885), (0.112, 0.225, 0.122), (-4, 0, 0)), "body")
    B.add(E((0, -0.125, 0.925), (0.088, 0.095, 0.10)), "chest", 0.06)
    B.add(C((0, 0.17, 0.89), (0, 0.31, 0.865), 0.075, 0.022), "tail", 0.05)
    B.add(E((0, 0.03, 0.80), (0.085, 0.15, 0.05)), "belly", 0.05)
    for sx in (-1, 1):   # folded wings: a raised mass along each upper side, running back over the tail
        B.add(E((sx * 0.068, 0.075, 0.918), (0.058, 0.215, 0.078), (-7, sx * 10, 0)), "wing", 0.025)
    neck = spline([(0, -0.165, 0.95), (0, -0.235, 1.03), (0, -0.250, 1.12), (0, -0.205, 1.20), (0, -0.150, 1.26),
                   (0, -0.135, 1.33), (0, -0.158, 1.39), (0, -0.192, 1.418)], 28)
    rad = np.interp(np.linspace(0, 1, len(neck)), [0, 0.15, 0.5, 1], [0.058, 0.040, 0.026, 0.024])
    B.tube(neck, rad, "neck", 0.05, 0.004)
    B.add(E((0, -0.207, 1.416), (0.029, 0.041, 0.031), (-8, 0, 0)), "head", 0.014)
    B.add(E((0, -0.232, 1.404), (0.021, 0.022, 0.024)), "face", 0.01)
    body, V, N = kit.mesh("flamingo", B, voxel=0.005 if preview else 0.0028, smooth=6)
    W = B.labels(V, 0.02); g = lambda k: W.get(k, 0)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    pink = np.array([0.80, 0.15, 0.16]); salmon = np.array([0.86, 0.20, 0.15]); pale = np.array([0.90, 0.40, 0.38])
    col = kit.mix(pale, pink, kit.smoothstep(-0.6, 0.6, -N[:, 2]) * 0.4 + 0.6)                    # belly a touch paler
    col = kit.mix(col, salmon, g("neck") + g("chest") * 0.6)
    col = kit.mix(col, np.array([0.88, 0.28, 0.26]), g("head") + g("face"))
    col = kit.mix(col, np.array([0.92, 0.86, 0.72]), g("face") * kit.smoothstep(-0.225, -0.24, y))   # bare skin at the bill base
    # wing coverts: coral-red patches of overlapping feathers (elongated Voronoi cells, pale edges, darker bases)
    from scipy.spatial import cKDTree
    wing = g("wing"); rng0 = np.random.default_rng(7)
    idx = np.where(wing > 0.4)[0]; seeds = V[rng0.choice(idx, min(len(idx), 900), replace=False)]
    sc_ = np.array([1.0, 0.5, 1.0]); tr = cKDTree(seeds * sc_); dd, ii = tr.query(V * sc_, k=2)
    edge = kit.smoothstep(0.0, 0.004, dd[:, 1] - dd[:, 0]); tint = rng0.random(len(seeds))[ii[:, 0]]
    tipward = kit.smoothstep(-0.02, 0.02, (V[:, 1] - seeds[ii[:, 0], 1]))
    coral = np.array([0.62, 0.02, 0.022]); coral2 = np.array([0.82, 0.07, 0.06])
    wc = kit.mix(coral, coral2, tint * 0.6 + tipward * 0.4) * (0.7 + 0.3 * edge)[:, None]
    cov = wing * kit.smoothstep(0.955, 0.93, z) * kit.smoothstep(-0.16, -0.10, y)
    col = kit.mix(col, wc, cov * 0.92)
    blk = wing * kit.smoothstep(0.885, 0.865, z) * kit.smoothstep(0.02, 0.09, y)              # black flight-feather edge
    col = kit.mix(col, np.array([0.015, 0.013, 0.014]) * (0.7 + 0.6 * edge)[:, None], blk)
    # contour feathers everywhere else: small overlapping cells, a little lighter at their free edge
    seeds2 = V[rng0.choice(len(V), 6000, replace=False)]; tr2 = cKDTree(seeds2 * sc_); d2, i2 = tr2.query(V * sc_, k=2)
    e2 = kit.smoothstep(0.0, 0.003, d2[:, 1] - d2[:, 0]); tip2 = kit.smoothstep(-0.008, 0.012, V[:, 1] - seeds2[i2[:, 0], 1])
    col = col * (0.93 + 0.07 * e2 + 0.06 * tip2)[:, None] * (1 - 0.2 * (g("neck") + g("head")) * (1 - e2))[:, None]
    col = col * (0.9 + 0.2 * kit.vnoise(V, 25, 3))[:, None]
    kit.set_colour(body, col)
    pm = kit.skin("plumage", rough=0.62, sss=0.12, sss_radius=(1.0, 0.5, 0.4), sss_scale=0.01, sheen=0.55, sheen_rough=0.35, spec=0.35)
    kit.add_bump(pm, "feathers", 45.0, 0.35, 0.004, stretch=(1, 0.55, 1))
    kit.add_bump(pm, "wrinkles", 900.0, 0.15, 0.0005)
    body.data.materials.append(pm)
    kit.subsurf(body, 1)

    # ------------------------------------------------------------------ bill: thick, bent down at the middle, black tip
    Bb = kit.Body()
    bill = spline([(0, -0.226, 1.408), (0, -0.262, 1.401), (0, -0.290, 1.392), (0, -0.307, 1.372), (0, -0.316, 1.345), (0, -0.318, 1.322)], 16)
    br = np.interp(np.linspace(0, 1, len(bill)), [0, 0.45, 0.7, 1], [0.020, 0.0175, 0.012, 0.0045])
    Bb.tube(bill, br, "bill", 0.0, 0.003)
    Bb.sub(E((0, -0.31, 1.373), (0.03, 0.05, 0.0012), (28, 0, 0)), 0.0008)                       # gape line
    bo, Vb, Nb = kit.mesh("bill", Bb, voxel=0.0016 if preview else 0.0009, smooth=4)
    s = np.clip(np.cumsum(np.r_[0, np.linalg.norm(np.diff(bill, axis=0), axis=1)]) / 1, 0, None)
    # distance along the bill from the base, via nearest spline sample
    near = np.argmin(((Vb[:, None, :] - bill[None]) ** 2).sum(2), 1); along = s[near] / s[-1]
    bc = kit.mix(np.array([0.86, 0.72, 0.68]), np.array([0.92, 0.55, 0.55]), kit.smoothstep(0.1, 0.45, along))
    bc = kit.mix(bc, np.array([0.012, 0.011, 0.012]), kit.smoothstep(0.5, 0.56, along))
    kit.set_colour(bo, bc)
    bm = kit.skin("bill", rough=0.38, sss=0.05, coat=0.25, coat_rough=0.25)
    kit.add_bump(bm, "noise", 600.0, 0.1, 0.0002); bo.data.materials.append(bm); kit.subsurf(bo, 1)
    for sx in (-1, 1):
        kit.eye(f"eye{sx}", (sx * 0.0225, -0.212, 1.424), 0.0062, (sx * 1.0, -0.3, 0.12),
                iris=((0.95, 0.72, 0.08), (0.8, 0.45, 0.04)), pupil="round", pupil_size=0.42, iris_size=0.95, seed=11 + sx)

    # ------------------------------------------------------------------ legs: one standing, one folded up
    Bl = kit.Body()
    sx0 = -0.022
    top, joint, foot = (sx0, 0.015, 0.80), (sx0, 0.022, 0.465), (sx0, 0.01, 0.028)
    Bl.tube([top, joint], [0.016, 0.0105], "leg", 0.0); Bl.add(S(joint, 0.0155), "knee", 0.012)
    Bl.tube([joint, foot], [0.0105, 0.0092], "leg", 0.008)
    for ang in (-28, 0, 28):   # three forward toes, webbed
        a = math.radians(ang); tip = (foot[0] + math.sin(a) * 0.085, foot[1] - math.cos(a) * 0.085, 0.012)
        Bl.add(C(foot, tip, 0.008, 0.004), "toe", 0.01)
    Bl.add(E((foot[0], foot[1] - 0.045, 0.014), (0.045, 0.04, 0.004)), "web", 0.012)
    hip, j2, f2 = (0.035, 0.03, 0.80), (0.045, 0.135, 0.625), (0.040, -0.035, 0.745)
    Bl.tube([hip, j2], [0.016, 0.0105], "leg", 0.0); Bl.add(S(j2, 0.0155), "knee", 0.012)
    Bl.tube([j2, f2], [0.0105, 0.0092], "leg", 0.008)
    Bl.add(E((0.04, -0.06, 0.755), (0.03, 0.035, 0.012), (-30, 0, 0)), "toe", 0.015)
    lo, Vl, Nl = kit.mesh("legs", Bl, voxel=0.003 if preview else 0.0016, smooth=4)
    Wl = Bl.labels(Vl, 0.01)
    lc = kit.mix(np.array([0.74, 0.15, 0.21]), np.array([0.55, 0.10, 0.14]), Wl.get("knee", 0) * 0.6)
    lc = kit.mix(lc, np.array([0.55, 0.20, 0.22]), Wl.get("web", 0) + Wl.get("toe", 0) * 0.5)
    lc = lc * (0.9 + 0.2 * kit.vnoise(Vl, 300, 5))[:, None]
    kit.set_colour(lo, lc)
    lm = kit.skin("legs", rough=0.45, sss=0.2, sss_radius=(1.0, 0.35, 0.3), sss_scale=0.004, coat=0.15)
    kit.add_bump(lm, "scales", 900.0, 0.35, 0.0004, stretch=(1, 1, 0.35)); lo.data.materials.append(lm); kit.subsurf(lo, 1)

    # ------------------------------------------------------------------ folded wings and tail: layered feathers
    coral = np.array([0.78, 0.07, 0.07]); black = np.array([0.012, 0.011, 0.012])
    fm = kit.feather_mat("feathers", sheen=0.5, rough=0.58)
    items = []
    rng = np.random.default_rng(4)
    def lay(sx, ys, th_deg, length, width, colour, down=0.28, bend=0.03, jit=0.003, lift=0.006):
        th = math.radians(th_deg)
        for yy in ys:
            ss = math.sqrt(max(0.05, 1 - ((yy - 0.02) / 0.225) ** 2))
            p = np.array([sx * 0.112 * ss * math.sin(th), yy, 0.885 + 0.122 * ss * math.cos(th)])
            pr, gr = _project(B, p[None]); p, n = pr[0], gr[0]
            d = np.array([0, 1.0, -down]); d = d - n * (d @ n); d /= np.linalg.norm(d)
            items.append(dict(root=p + n * lift + rng.normal(size=3) * jit, dir=d, side=np.cross(n, d), length=length * (0.9 + 0.2 * rng.random()),
                              width=width, curve=bend, asym=0.15 * sx, colour=colour))
    for sx in (-1, 1):
        lay(sx, np.linspace(0.14, 0.20, 5), 96, 0.18, 0.035, lambda u, v: black * (1 + 0.8 * u), down=0.22, lift=0.001, jit=0.001)   # primaries
        lay(sx, np.linspace(0.02, 0.20, 9), 62, 0.15, 0.03, lambda u, v: kit.mix(np.array([0.84, 0.18, 0.18]), np.array([0.92, 0.38, 0.36]), u * 0.7 + 0.2 * abs(v)),
            down=0.35, lift=0.003, bend=0.05)                                                                                  # scapular plumes
    for k in range(9):   # short tail
        a = math.radians(-32 + k * 8)
        p0 = np.array([math.sin(a) * 0.02, 0.29, 0.872]); d = np.array([math.sin(a) * 0.5, 1.0, -0.22]); d /= np.linalg.norm(d)
        items.append(dict(root=p0, dir=d, side=np.cross(np.array([0, 0, 1.0]), d), length=0.10, width=0.035, curve=0.06, colour=np.array([0.84, 0.22, 0.22])))
    kit.feather_mesh("wing_feathers", items, fm)

    # ------------------------------------------------------------------ setting: lagoon at golden hour
    lagoon(level=0.05)
    _, (se, sa) = env.sun(elev_deg=13, az_deg=-58, strength=4.2, angle_deg=1.0, color=(1.0, 0.84, 0.66))
    sky(se, sa, strength=0.3, dust=0.4)
    return dict(centre=(0, -0.02, 0.42), H=1.45, lens=85, fstop=4.0, elev=6, focus=(0, -0.21, 1.42), fill=0.5, exposure=-0.3, start=-35)
