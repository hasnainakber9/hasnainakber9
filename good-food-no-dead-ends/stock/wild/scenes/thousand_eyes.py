"""A round, very fluffy creature covered in glossy eyes. The eyes look about in waves, blink out of step, then all snap to
the camera and hold; the body breathes, crouches, pops up, shakes itself like a wet dog and settles.

Everything hangs on one deformation D(P, t): body skin, eye sockets, stalks and fur go through it, and the fur tips go
through it a moment late, which gives the coat its follow-through. The body signals (squash, lean, twist) are damped
springs driven by the choreography, solved to a periodic state at build time, so t = 1 equals t = 0 exactly.
"""
import math
import numpy as np
import bpy
from mathutils import Matrix
import kit

META = dict(
    title="Fluffy magenta creature covered in blinking glossy eyes looking around and staring at the camera, seamless loop, 3D render",
    keywords="monster, eyes, fluffy, creature, surreal, seamless loop, animation, 3d render, fur, eyeball, weird, funny, "
             "blinking, staring, looking, watching, furry, character, bizarre, strange, crazy, cute monster, creepy, iris, pupil, "
             "eyelid, magenta, pink, teal background, colorful, pop, vivid, surrealism, fantasy, imaginary, alien, hairy, "
             "halloween, surveillance, attention, curious, hypnotic, studio, looping, motion, cgi, humor, vision",
)

BASE = np.array([0.0, 0.0, 1.07])
CAMDIR = np.array([0.0, -1.0, 0.12]); CAMDIR /= np.linalg.norm(CAMDIR)

def nrm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def ss(a, b, x): return kit.smoothstep(a, b, x)

# ---------------------------------------------------------------------------------------------- body shape: direction -> surface
def surf(d):
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    w = 1.03 + 0.07 * (-z) - 0.05 * z * z
    q = np.stack([x * w * 1.04, y * w, z * 0.98], 1)
    lo = -0.97; k = 0.14                                     # round underside, carried on two short legs
    q[:, 2] = lo + k * np.log1p(np.exp((q[:, 2] - lo) / k))
    return BASE + q
def surf_n(d):
    e = 1e-3; a = nrm(np.cross(d, np.where(np.abs(d[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]))); b = np.cross(d, a)
    n = np.cross(surf(nrm(d + a * e)) - surf(nrm(d - a * e)), surf(nrm(d + b * e)) - surf(nrm(d - b * e)))
    n = nrm(n); return n * np.sign((n * d).sum(1))[:, None]

# ---------------------------------------------------------------------------------------------- choreography
T_SNAP, T_REL = 0.575, 0.80
LOOKS = [(0.885, (-0.95, 0.35)), (1.065, (0.95, 0.10)), (1.225, (-0.55, -0.75)), (1.385, (0.65, 0.80))]     # phase, (right, up)
NT = 1500
def _spring(target, f, z):
    """Periodic response of a damped spring (f Hz, damping z) to a periodic target table over the 5 s loop."""
    k = np.fft.rfftfreq(NT, 1 / NT); w = 2 * np.pi * k / 5.0; w0 = 2 * np.pi * f
    return np.fft.irfft(np.fft.rfft(target) * w0 * w0 / (w0 * w0 - w * w + 2j * z * w0 * w), NT)
def _bump(t, a, b, ra, rb):   # periodic trapezoid with soft edges: 1 between a and b
    out = 0
    for s in (-1, 0, 1): out = out + ss(a - ra, a, t + s) * (1 - ss(b, b + rb, t + s))
    return out
def tables():
    t = np.arange(NT) / NT; gx = np.zeros(NT); gz = np.zeros(NT)
    ev = [(p, g) for p, g in LOOKS] + [(T_SNAP + 1, (0, 0))]
    for i, (p, g) in enumerate(ev):
        q = ev[i + 1][0] if i + 1 < len(ev) else ev[0][0] + 1
        m = _bump(t, p + 0.02, q, 0.02, 0.02); gx += m * g[0]; gz += m * g[1]
    crouch = _bump(t, 0.52, 0.555, 0.05, 0.05); pop = _bump(t, 0.600, T_REL - 0.03, 0.045, 0.06); shake = _bump(t, 0.80, 0.855, 0.03, 0.05)
    T = {}
    breath = 0.022 * np.sin(2 * np.pi * (3 * t + 0.1))
    T["sq"] = breath + _spring(-0.135 * crouch + 0.055 * pop - 0.06 * shake + 0.045 * gz * (1 - pop), 1.6, 0.26)
    T["lx"] = _spring(0.132 * gx, 1.05, 0.34); T["ly"] = _spring(-0.10 * pop + 0.05 * crouch, 1.6, 0.3)
    osc = np.sin(2 * np.pi * 19 * t)                      # 19 whole cycles per loop = 3.8 Hz
    T["tw"] = _spring(0.20 * gx, 1.4, 0.3) + 0.10 * shake * osc
    T["tr"] = 0.010 * _bump(t, 0.60, 0.74, 0.03, 0.04) * np.sin(2 * np.pi * 45 * t)   # held-breath tremble during the stare
    T["pop"] = pop
    T["dil"] = _spring(1.0 - 0.34 * _bump(t, 0.58, 0.63, 0.008, 0.10) + 0.30 * _bump(t, 0.71, 0.80, 0.07, 0.06), 3.0, 0.5)
    return T
TAB = tables(); GRID = np.arange(NT + 1) / NT; TAB = {k: np.append(v, v[0]) for k, v in TAB.items()}
def sig(name, t): return np.interp(np.mod(t, 1.0), GRID, TAB[name])

def D(P, t):
    """Deform rest points P at phase t (scalar or per point). Upper parts run late, so bends travel up the body."""
    z = P[:, 2]; h = np.clip(z / 1.9, 0, 1.4); tl = t - 0.012 * h
    s = 1 + sig("sq", tl); w = 1 / np.sqrt(np.clip(s, 0.5, 2))
    bel = 1 + (w - 1) * (0.55 + 0.9 * np.clip(1 - np.abs(z - 0.75) / 1.1, 0, 1))
    x = P[:, 0] * bel; y = P[:, 1] * bel; z2 = z * s
    a = sig("tw", tl) * (0.25 + 0.75 * h); c, sn = np.cos(a), np.sin(a); x, y = x * c - y * sn, x * sn + y * c
    lx, ly = sig("lx", tl), sig("ly", tl); hh = h * h * 1.0
    x = x + lx * (0.35 * h + hh) + sig("tr", t) * (0.3 + h); y = y + ly * hh * 1.6; z2 = z2 - 0.35 * lx * P[:, 0] * h
    ph = 2 * np.pi * (3 * t) - 5.0 * z                     # a slow wobble that rolls up the coat
    k = 1 + 0.010 * np.sin(ph + 2.0 * P[:, 0]); return np.stack([x * k, y * k, z2], 1)

# ---------------------------------------------------------------------------------------------- eyes
def pack_eyes():
    rng = np.random.default_rng(41)
    hero = [((-0.20, -1, 0.10), 0.355), ((0.56, -0.86, 0.36), 0.25), ((0.40, -1, -0.34), 0.215), ((-0.80, -0.62, 0.42), 0.215),
            ((0.12, -0.74, 0.74), 0.20), ((-0.62, -0.80, -0.38), 0.185), ((0.98, -0.35, -0.10), 0.20), ((-0.42, -0.40, 0.92), 0.15),
            ((-0.99, -0.25, -0.12), 0.165), ((0.72, -0.15, 0.80), 0.16)]
    D0 = []; R0 = []
    for d, r in hero: D0.append(nrm(np.array(d, float))); R0.append(r)
    for r, n in ((0.125, 700), (0.095, 1500), (0.072, 2600), (0.054, 3500)):
        cnt = 0
        for _ in range(n):
            d = nrm(rng.normal(size=3)); rr = r * rng.uniform(0.9, 1.12)
            if d[1] > 0.30 or d[2] < -0.72 + rr: continue
            ang = np.arccos(np.clip(np.array(D0) @ d, -1, 1)); gap = 0.050 + 0.38 * rr + 0.08 * np.array(R0)
            if (ang < np.array(R0) + rr + gap).any(): continue
            D0.append(d); R0.append(rr); cnt += 1
            if cnt >= {0.125: 14, 0.095: 20, 0.072: 26, 0.054: 34}[r]: break
    return np.array(D0), np.array(R0)

SHAPES = ["round", "vslit", "round", "hbar", "star", "round", "flower", "heart", "vslit", "hbar", "drop", "round"]
PAL = [  # inner, outer, rim
    ((0.95, 0.62, 0.05), (0.02, 0.38, 0.12), (0.0, 0.05, 0.03)), ((0.85, 0.95, 0.15), (0.05, 0.42, 0.05), (0.0, 0.06, 0.01)),
    ((0.55, 0.95, 1.0), (0.01, 0.22, 0.75), (0.0, 0.02, 0.14)), ((1.0, 0.80, 0.10), (0.85, 0.22, 0.01), (0.10, 0.02, 0.0)),
    ((0.75, 1.0, 0.85), (0.0, 0.48, 0.42), (0.0, 0.07, 0.07)), ((0.95, 0.55, 0.10), (0.30, 0.09, 0.02), (0.04, 0.01, 0.0)),
    ((1.0, 0.55, 0.75), (0.40, 0.04, 0.60), (0.06, 0.0, 0.10)), ((1.0, 0.9, 0.35), (0.80, 0.03, 0.03), (0.10, 0.0, 0.0)),
    ((0.95, 0.95, 0.60), (0.02, 0.50, 0.62), (0.0, 0.05, 0.10)), ((0.98, 0.85, 0.45), (0.75, 0.42, 0.02), (0.10, 0.04, 0.0)),
    ((0.80, 0.90, 1.0), (0.22, 0.30, 0.55), (0.01, 0.02, 0.08)), ((0.70, 1.0, 0.30), (0.0, 0.30, 0.42), (0.0, 0.03, 0.08))]

def gauge(shape, x, z):
    """Homogeneous 'distance' whose unit contour is the pupil outline."""
    r = np.hypot(x, z) + 1e-9; th = np.arctan2(z, x); ax, az = np.abs(x), np.abs(z)
    if shape == "vslit": return ((ax / 0.36) ** 1.45 + (az / 1.75) ** 1.45) ** (1 / 1.45)
    if shape == "hbar": return ((ax / 1.55) ** 4 + (az / 0.62) ** 4) ** 0.25
    if shape == "star": return ((ax / 1.75) ** 0.75 + (az / 1.75) ** 0.75) ** (1 / 0.75)
    if shape == "flower": return r / (0.95 + 0.28 * np.cos(5 * (th - math.pi / 2)))
    if shape in ("heart", "drop"):
        s = np.linspace(0, 2 * np.pi, 1200)
        if shape == "heart": hx, hz = 16 * np.sin(s) ** 3 / 13.5, (13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s)) / 13.5 + 0.12
        else: hx, hz = 1.05 * np.sin(s) * np.sin(s / 2) ** 1.5, 1.35 * np.cos(s) + 0.25
        a = np.arctan2(hz, hx); o = np.argsort(a); return r / np.interp(th, a[o], np.hypot(hx, hz)[o], period=2 * np.pi)
    return r

def iris_image(i, n):
    """RGB = iris (fibres, collarette, crypts, limbal ring), alpha = pupil gauge / 2.5; square covers +-1.2 iris radii."""
    rng = np.random.default_rng(100 + i); g = (np.arange(n) + 0.5) / n * 2.4 - 1.2; x, z = np.meshgrid(g, g); r = np.hypot(x, z); th = np.arctan2(z, x) / (2 * np.pi) % 1
    def ring(freq, warp, seed):
        a = np.random.default_rng(seed).random(freq); return np.interp((th + warp) % 1 * freq, np.arange(freq + 1), np.append(a, a[0]))
    w = 0.012 * np.sin(r * 9 + 6.28 * ring(9, 0, i)) + 0.006 * ring(23, 0, i + 7)
    f = 0.45 * ring(70, w, i + 1) + 0.35 * ring(150, w * 1.4, i + 2) + 0.2 * ring(330, w * 0.7, i + 3)
    f = np.clip((f - 0.5) * 2.0 + 0.5, 0, 1)
    ci, co, cr = (np.array(c) for c in PAL[i])
    col_r = 0.50 + 0.07 * (ring(28, w, i + 4) - 0.5)
    k = ss(col_r - 0.14, col_r + 0.16, r + (f - 0.5) * 0.22)
    c = ci * (1 - k[..., None]) + co * k[..., None]
    c = c * (0.45 + 1.0 * f)[..., None]
    c = c + (ci * 0.55)[None, None] * (np.exp(-((r - col_r) / 0.035) ** 2) * (0.4 + f))[..., None]     # collarette
    for _ in range(26):                                                                           # crypts
        a = rng.uniform(0, 6.28); q = rng.uniform(0.55, 0.85); dx, dz = x - q * np.cos(a), z - q * np.sin(a)
        u = dx * np.cos(a) + dz * np.sin(a); v = -dx * np.sin(a) + dz * np.cos(a); c *= (1 - 0.5 * np.exp(-(u / 0.06) ** 2 - (v / 0.018) ** 2))[..., None]
    c = c * (1 - ss(0.80, 0.98, r))[..., None] + cr * ss(0.80, 0.98, r)[..., None]
    out = np.concatenate([np.clip(c, 0, 1.2), (gauge(SHAPES[i], x, z) / 2.5)[..., None]], 2).astype(np.float32)
    im = bpy.data.images.new(f"iris_{i}", n, n, alpha=True, float_buffer=True); im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(out.ravel()); im.update(); return im

def eye_mat(i, img, ri):
    """Eyeball on one surface: the view ray is refracted at the cornea and meets a flat iris disc inside, so the iris has depth."""
    m, N, L = kit._new_mat(f"eye_{i}"); b = N["Principled BSDF"]
    def nd(t, **k):
        n = N.new(t)
        for a, v in k.items(): setattr(n, a, v)
        return n
    def math_(op, a, b_=None, c=None):
        n = nd("ShaderNodeMath", operation=op)
        for j, v in enumerate((a, b_, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[j].default_value = v
            else: L.new(v, n.inputs[j])
        return n.outputs[0]
    def rng_(v, a, c, lo=0.0, hi=1.0):
        n = nd("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); L.new(v, n.inputs["Value"])
        for k, q in zip(("From Min", "From Max", "To Min", "To Max"), (a, c, lo, hi)): n.inputs[k].default_value = q
        return n.outputs["Result"]
    def mixc(f, a, c):
        n = nd("ShaderNodeMix", data_type="RGBA")
        L.new(f, n.inputs[0])
        for s, v in ((n.inputs[6], a), (n.inputs[7], c)):
            if isinstance(v, tuple): s.default_value = (*v, 1)
            else: L.new(v, s)
        return n.outputs[2]
    tc = nd("ShaderNodeTexCoord"); P = tc.outputs["Object"]
    eyep = nd("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="lens")          # the camera in the eye's own space
    dv = nd("ShaderNodeVectorMath", operation="SUBTRACT"); L.new(P, dv.inputs[0]); L.new(eyep.outputs["Vector"], dv.inputs[1])
    inc = nd("ShaderNodeVectorMath", operation="NORMALIZE"); L.new(dv.outputs[0], inc.inputs[0])
    nn = nd("ShaderNodeVectorMath", operation="NORMALIZE"); L.new(P, nn.inputs[0])
    rf = nd("ShaderNodeVectorMath", operation="REFRACT"); L.new(inc.outputs[0], rf.inputs[0]); L.new(nn.outputs[0], rf.inputs[1]); rf.inputs["Scale"].default_value = 1 / 1.36
    sp = nd("ShaderNodeSeparateXYZ"); L.new(P, sp.inputs[0]); sd = nd("ShaderNodeSeparateXYZ"); L.new(rf.outputs[0], sd.inputs[0])
    d = math.sqrt(1 - ri * ri) - 0.03
    k = math_("DIVIDE", math_("SUBTRACT", d, sp.outputs["Y"]), math_("MINIMUM", sd.outputs["Y"], -0.15))
    k = math_("MULTIPLY", math_("MAXIMUM", k, 0.0), 0.65)
    u = math_("MULTIPLY_ADD", sd.outputs["X"], k, sp.outputs["X"]); v = math_("MULTIPLY_ADD", sd.outputs["Z"], k, sp.outputs["Z"])
    uv = nd("ShaderNodeCombineXYZ"); sc_ = 1 / (ri * 2.4)
    L.new(math_("MULTIPLY_ADD", u, sc_, 0.5), uv.inputs[0]); L.new(math_("MULTIPLY_ADD", v, sc_, 0.5), uv.inputs[1])
    tx = nd("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND"); tx.image = img; L.new(uv.outputs[0], tx.inputs[0])
    at = nd("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="dil")
    pg = math_("DIVIDE", tx.outputs["Alpha"], at.outputs["Fac"])            # gauge / size
    base_size = 0.40 / 2.5
    pup = rng_(pg, base_size * 0.93, base_size * 1.03)
    iris = mixc(pup, (0.002, 0.002, 0.003), tx.outputs["Color"])
    # sclera: ivory, pinker toward the socket, with fine red vessels
    rr = math_("SQRT", math_("ADD", math_("POWER", sp.outputs["X"], 2.0), math_("POWER", sp.outputs["Z"], 2.0)))
    front = math_("GREATER_THAN", sp.outputs["Y"], 0.0)
    nz = nd("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 3; L.new(P, nz.inputs["Vector"])
    mxv = nd("ShaderNodeVectorMath", operation="MULTIPLY_ADD"); L.new(nz.outputs["Color"], mxv.inputs[0]); mxv.inputs[1].default_value = (0.7,) * 3; L.new(P, mxv.inputs[2])
    vo = nd("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = 3.2; L.new(mxv.outputs[0], vo.inputs["Vector"])
    ves = math_("MULTIPLY", rng_(vo.outputs["Distance"], 0.030, 0.0), rng_(rr, ri * 1.0, 1.0, 0.05, 0.75))
    y = sp.outputs["Y"]
    scl = mixc(rng_(y, 0.55, -0.1), (0.86, 0.83, 0.80), (0.80, 0.42, 0.42)); scl = mixc(ves, scl, (0.62, 0.05, 0.05))
    im = math_("MULTIPLY", rng_(rr, ri * 1.0, ri * 0.95), front)
    col = mixc(im, scl, iris); L.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35; b.inputs["Specular IOR Level"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.015; b.inputs["Coat IOR"].default_value = 1.45
    L.new(mixc(im, (0, 0, 0), iris), b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.22
    return m

# lid cross-section: fraction of the way from margin to base, radius when open, radius when shut (in eyeball radii)
LID = np.array([[-0.10, 1.030, 1.030], [-0.04, 1.036, 1.036], [-0.012, 1.050, 1.050], [0.0, 1.085, 1.080], [0.012, 1.125, 1.115], [0.04, 1.165, 1.145],
                [0.085, 1.185, 1.160], [0.14, 1.180, 1.165], [0.19, 1.150, 1.167], [0.225, 1.110, 1.168], [0.25, 1.105, 1.168], [0.28, 1.150, 1.169],
                [0.33, 1.195, 1.168], [0.41, 1.205, 1.165], [0.50, 1.180, 1.150], [0.62, 1.130, 1.120], [0.78, 1.06, 1.06], [1.0, 0.98, 0.98]])
NPSI = 45

def build(preview=False):
    sc = bpy.context.scene; rng = np.random.default_rng(5)
    dirs, R = pack_eyes(); C0 = surf(dirs); n0 = surf_n(dirs)
    # three stalked eyes on the crown
    SB = np.array([[-0.17, -0.10, 1.0], [0.17, -0.02, 1.0], [0.42, -0.12, 0.9]]); SB = nrm(SB)
    st_base = surf(SB) - 0.08 * SB; st_len = np.array([0.36, 0.52, 0.27]) * 0.92; st_r = np.array([0.105, 0.125, 0.085]); st_dir = nrm(np.array([[-0.42, -0.10, 1.0], [0.08, -0.12, 1.0], [0.75, -0.12, 0.9]]))
    ns = 3; nb = len(R); C = np.concatenate([C0, st_base + st_dir * (st_len + 0.08)[:, None]]); R = np.concatenate([R, st_r]); n = len(R)
    nax = np.concatenate([n0, np.tile(CAMDIR, (3, 1))])
    C[:nb] -= n0 * (R[:nb] * 0.10)[:, None]                                     # sit a little into the body
    axis = nrm(nax * 0.80 + CAMDIR * 0.32); axis[nb:] = nrm(CAMDIR + st_dir * [[0.35, 0, 0]])
    print(f"{n} eyes", flush=True)

    # ------------------------------------------------------------------ eyeballs
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5 if not preview else 4, radius=1.0); em = bpy.data.meshes.new("eyeball")
    for v in bm.verts:
        q = float(ss(0.70, 1.0, np.array([v.co.y]))[0]); v.co *= 1 + 0.022 * q
    bm.to_mesh(em); bm.free(); em.polygons.foreach_set("use_smooth", np.ones(len(em.polygons), bool))
    RI = [0.70, 0.66, 0.74, 0.68, 0.72, 0.62, 0.70, 0.72, 0.66, 0.70, 0.64, 0.76]
    mats = [eye_mat(i, iris_image(i, 512), RI[i]) for i in range(12)]; em.materials.append(mats[0])
    order = np.concatenate([[2, 0, 7, 9, 6, 4, 3, 1, 8, 11], rng.integers(0, 12, n)])[:n]; order[nb:] = [3, 4, 8]
    order[0] = 0; order[1] = 2
    balls = []
    for i in range(n):
        o = bpy.data.objects.new(f"eye{i}", em); sc.collection.objects.link(o); o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = mats[order[i]]; o["dil"] = 1.0; o["lens"] = (0.0, 30.0, 0.0); balls.append(o)

    # ------------------------------------------------------------------ gaze and blink timing per eye
    right = np.cross(CAMDIR * [1, 1, 0], [0, 0, 1.0]); right = -nrm(right) if right[0] < 0 else nrm(right); up = np.array([0, 0, 1.0])
    prj = np.stack([(C - BASE) @ right, (C - BASE) @ up], 1)
    rogue = rng.random(n) < 0.12; G = []; Tm = []
    for p, g in LOOKS:
        g = np.array(g); j = rng.normal(size=(n, 2)) * 0.16; tgt = g + j; tgt[rogue] = rng.normal(size=(rogue.sum(), 2)) * 0.7
        G.append(tgt); Tm.append(p + 0.035 * (prj @ nrm(g)) + rng.normal(size=n) * 0.005)      # the glance sweeps across the body
    hero = np.arange(n)[:3]; prng = np.random.default_rng(77)
    blinks = [[] for _ in range(n)]
    for i in range(n):
        for k in range(2 if R[i] > 0.09 else 2):
            b = prng.uniform(0.90, 1.44)
            if all(abs(b - q) > 0.12 for q in blinks[i]): blinks[i].append(b)
    ripple = T_SNAP - 0.030 + 0.022 * np.clip(-prj[:, 1], -1, 1)                              # the shared blink rolls down the body, all open on the snap
    lazy = prng.uniform(0.0, 0.16, n); lazy[:3] = [0.0, 0.05, 0.10]; tilt = prng.normal(size=n) * 0.28; tilt[nb:] *= 0.4
    dsize = prng.uniform(0.82, 1.25, n)

    def gaze(t):
        """(n, 2) gaze offsets (right, up), and w = how much each eye is locked onto the camera."""
        tt = t % 1.0; g = None; seq = [(Tm[i], G[i]) for i in range(4)] + [(np.full(n, T_SNAP + 1.0), None)]
        out = np.zeros((n, 2)); w = np.zeros(n)
        for s in (0.0, 1.0):
            x = tt + s
            for i, (tm, gg) in enumerate(seq):
                nx = seq[i + 1][0] if i < 4 else Tm[0] + 1.0
                q = np.clip((x - tm) / 0.030, 0, 1); q = q * q * (3 - 2 * q); q1 = np.clip((x - nx) / 0.030, 0, 1); q1 = q1 * q1 * (3 - 2 * q1)
                ov = 1 + 0.10 * np.exp(-np.clip(x - tm - 0.03, 0, 9) / 0.02) * (x > tm + 0.03)
                a = (q * (x >= tm)) - (q1 * (x >= nx))
                if gg is None: w += a
                else: out += (a * ov)[:, None] * gg
        return out, np.clip(w, 0, 1)
    def shut(t):
        s = np.zeros(n); tt = t % 1.0
        def pulse(x, c, d):  # close fast, open slower
            return ss(0, c, x) * (1 - ss(c + 0.004, d, x))
        for k in (-1, 0, 1):
            x = tt + k
            for i in range(n):
                for b in blinks[i]: s[i] = max(s[i], pulse(np.array([x - b]), 0.022, 0.062)[0])
            s = np.maximum(s, pulse(x - (ripple - 0.024), 0.024, 0.052))
            if True: s = np.maximum(s, 0.55 * pulse(x - 0.815 - 0.01 * prj[:, 0], 0.03, 0.13))      # squeeze during the shake
        return s

    # ------------------------------------------------------------------ lids: one mesh, rewritten every frame
    psi = np.radians(np.linspace(-89, 89, NPSI)); cps, sps = np.cos(psi), np.sin(psi); nr = len(LID); lv = n * 2 * nr * NPSI
    faces = []
    a = np.arange(nr - 1)[:, None] * NPSI + np.arange(NPSI - 1)[None, :]; q = np.stack([a, a + 1, a + NPSI + 1, a + NPSI], -1).reshape(-1, 4)
    for i in range(n):
        for s in (0, 1):
            f = q + (i * 2 + s) * nr * NPSI; faces.append(f[:, ::-1] if s == 0 else f)
    lm = bpy.data.meshes.new("lids"); F = np.concatenate(faces); lm.from_pydata(np.zeros((lv, 3)).tolist(), [], F.tolist()); lids = bpy.data.objects.new("lids", lm); sc.collection.objects.link(lids)
    lm.polygons.foreach_set("use_smooth", np.ones(len(lm.polygons), bool))
    psc = np.radians(np.where(np.arange(n) < nb, 74, 70)); wid = np.clip(1 - (psi[None] / psc[:, None]) ** 2, 0, 1) ** 0.55      # (n, NPSI) canthus shape
    amid = np.radians(-9.0)
    def lid_points(t, sh, gz, M, Cn, Rr, wide):
        """Positions (n, 2, nr, NPSI, 3) for shutness sh and vertical gaze gz (the lids follow the eye)."""
        out = np.empty((n, 2, nr, NPSI, 3)); marg = None
        ou = np.radians(52 - 38 * lazy * 1.6 + 20 * wide) + 0.20 * gz; ol = np.radians(-(46 - 12 * lazy + 10 * wide)) + 0.12 * gz
        for s, (op, sg) in enumerate(((ou, 1), (ol, -1))):
            amc = amid - np.radians(50) * wid * sh[:, None]                                          # the upper lid travels most, so a shut eye is a low downward curve
            am = amc + (op[:, None] - amc) * wid * (1 - sh[:, None])     # margin angle (n, NPSI)
            am = am + sg * 0.004
            base = np.radians(np.where(np.arange(n) < nb, 118, 176)) * sg
            fr = LID[:, 0][None, :, None]; al = am[:, None, :] + (base[:, None, None] - am[:, None, :]) * np.where(fr < 0, fr * 0.6, fr)
            o = (wid * (1 - sh[:, None]))[:, None, :]
            rho = LID[:, 2][None, :, None] + (LID[:, 1] - LID[:, 2])[None, :, None] * o * (1.0 if s == 0 else 0.7)
            if s == 1: rho = np.where(rho > 1.06, 1.06 + (rho - 1.06) * 0.45, rho)              # a thin lower lid: two equal pads would read as lips when shut
            rho = rho * Rr[:, None, None]; c = cps[None, None]
            loc = np.stack([np.broadcast_to(sps[None, None], al.shape), c * np.cos(al), c * np.sin(al)], -1) * rho[..., None]
            out[:, s] = np.einsum("nij,nrpj->nrpi", M, loc) + Cn[:, None, None]
            if s == 0: marg = (am, rho[:, 4])
        return out, marg
    # colour and rest coordinates
    lc = np.empty((n, 2, nr, NPSI, 3)); wet = np.array([0.88, 0.22, 0.34]); flesh = np.array([0.50, 0.035, 0.30]); deep = np.array([0.26, 0.012, 0.20])
    k = np.arange(nr); edge = ss(4.9, 2.2, k)[None, None, :, None, None]; basew = ss(0.30, 0.85, LID[:, 0])[None, None, :, None, None]; cr_ = np.exp(-((LID[:, 0] - 0.24) / 0.03) ** 2)[None, None, :, None, None]
    tone = (np.random.default_rng(9).normal(size=(n, 1, 1, 1, 1)) * 0.10 + 1); warm = np.random.default_rng(19).random((n, 1, 1, 1, 1))
    fl = flesh * (1 - warm * 0.7) + np.array([0.42, 0.045, 0.52]) * warm * 0.7
    lc[:] = fl * tone; lc = lc * (1 - edge) + wet * edge; lc = lc * (1 - 0.45 * cr_) ; lc = lc * (1 - basew) + deep * basew
    I3 = np.tile(np.eye(3), (n, 1, 1)); rest, _ = lid_points(0, np.zeros(n), np.zeros(n), I3, C * 1.0, R, 0.0)
    sp_ = kit.vnoise(rest.reshape(-1, 3) / np.repeat(R, 2 * nr * NPSI)[:, None], 6, 3); lc = lc.reshape(-1, 3) * (0.72 + 0.56 * sp_)[:, None]
    kit.set_colour(lids, lc)
    ra = lm.attributes.new("rest", "FLOAT_VECTOR", "POINT"); ra.data.foreach_set("vector", ((rest - C[:, None, None, None]) / R[:, None, None, None, None] ** 0.6 + C[:, None, None, None] * 3).astype(np.float32).ravel())
    def flesh_mat(name, coat):
        m = kit.skin(name, rough=0.42, sss=0.0, sss_scale=0.03, sss_radius=(1.0, 0.30, 0.25), coat=coat, coat_rough=0.16)
        N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]; at = N.new("ShaderNodeAttribute"); at.attribute_name = "rest"; last = None
        for sc_, st, di, kind in ((9.0, 0.35, 0.02, "ShaderNodeTexNoise"), (42.0, 0.35, 0.006, "ShaderNodeTexVoronoi")):
            x = N.new(kind); x.inputs["Scale"].default_value = sc_; L.new(at.outputs["Vector"], x.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = st; bp.inputs["Distance"].default_value = di
            L.new(x.outputs[0], bp.inputs["Height"])
            if last: L.new(last.outputs[0], bp.inputs["Normal"])
            last = bp
        L.new(last.outputs[0], b.inputs["Normal"]); return m
    fm = flesh_mat("flesh", 0.55); lm.materials.append(fm)

    # ------------------------------------------------------------------ lashes on the larger eyes: tapered tubes in one mesh
    lash = []
    for i in range(n):
        if R[i] > 0.085 and (i % 3 != 2):
            m_ = 19 if R[i] > 0.15 else 13
            for s in np.linspace(-0.80, 0.80, m_): lash.append((i, s * psc[i] + prng.normal() * 0.015, prng.uniform(0.85, 1.15) * (0.8 + 0.35 * abs(s))))
    li = np.array([x[0] for x in lash]); lpsi = np.array([x[1] for x in lash]); ll = np.array([x[2] for x in lash]); KS, KR = 7, 5
    aa = np.arange(KS - 1)[:, None] * KR + np.arange(KR)[None]; b2 = np.arange(KS - 1)[:, None] * KR + (np.arange(KR) + 1)[None] % KR
    qf = np.stack([aa, b2, b2 + KR, aa + KR], -1).reshape(-1, 4); lsm = bpy.data.meshes.new("lashes")
    lsm.from_pydata(np.zeros((len(li) * KS * KR, 3)).tolist(), [], np.concatenate([qf + j * KS * KR for j in range(len(li))]).tolist()); lsm.polygons.foreach_set("use_smooth", np.ones(len(lsm.polygons), bool))
    lso = bpy.data.objects.new("lashes", lsm); sc.collection.objects.link(lso); lsm.materials.append(kit.plain("lash", (0.025, 0.004, 0.03), rough=0.35))
    us = np.linspace(0, 1, KS); ringa = np.arange(KR) / KR * 2 * np.pi
    def pose_lashes(marg, M, Cn, Rr, sh):
        am, rm = marg; j = (lpsi - psi[0]) / (psi[1] - psi[0]); j0 = np.clip(j.astype(int), 0, NPSI - 2); f = j - j0
        al = am[li, j0] * (1 - f) + am[li, j0 + 1] * f; rr = Rr[li]; L_ = 0.42 * ll * rr ** 0.75 * 0.75
        nrml = np.stack([np.sin(lpsi), np.cos(lpsi) * np.cos(al), np.cos(lpsi) * np.sin(al)], 1); tan = np.stack([np.zeros_like(al), -np.sin(al), np.cos(al)], 1); side = np.cross(nrml, tan)
        b0 = nrml * ((1.10 + 0.05 * sh[li]) * rr)[:, None]; u = us[None, :, None]
        fan = nrml * (0.75 + 0.35 * sh[li])[:, None] + np.stack([0.55 * np.sin(lpsi), 0 * al, 0 * al], 1)
        pts = b0[:, None] + L_[:, None, None] * (fan[:, None] * (u - 0.25 * u ** 2) + tan[:, None] * (0.05 * u + 0.75 * u ** 2) * (1 - 1.55 * sh[li])[:, None, None])
        w = (0.020 * rr ** 0.6 * 0.95)[:, None, None, None] * ((1 - us ** 1.6) * 0.95 + 0.05)[None, :, None, None]
        p = pts[:, :, None] + w * (np.cos(ringa)[None, None, :, None] * side[:, None, None] + np.sin(ringa)[None, None, :, None] * tan[:, None, None])
        p = np.einsum("nij,nkrj->nkri", M[li], p) + Cn[li][:, None, None]; lsm.vertices.foreach_set("co", p.astype(np.float32).ravel()); lsm.update()

    # ------------------------------------------------------------------ velvet: short fur growing on the lids themselves, re-rooted every frame
    nz = 9000 if preview else 30000; zr = np.random.default_rng(31); wt_ = R ** 1.7 * (axis @ CAMDIR > -0.25); zi = zr.choice(n, nz, p=wt_ / wt_.sum()); zs = (zr.random(nz) < 0.40).astype(int)
    zrow = 5.0 + 11.0 * zr.random(nz) ** 0.85; zcol = (NPSI - 1) * (0.5 + np.arcsin(zr.uniform(-0.97, 0.97, nz)) / np.radians(178)); z0, zc0 = zrow.astype(int), np.clip(zcol.astype(int), 0, NPSI - 2); zf, zg = (zrow - z0)[:, None], (zcol - zc0)[:, None]
    zj = zr.normal(size=(nz, 2)) * [0.20, 0.35]; zl = 0.105 * zr.uniform(0.6, 1.25, nz) * (0.45 + 0.55 * ss(5, 8, zrow)); zcv = bpy.data.hair_curves.new("velvet"); zcv.add_curves([4] * nz); zu = np.linspace(0, 1, 4)
    def pose_fuzz(G, Cn, Rr):
        a, b, c, d = G[zi, zs, z0, zc0], G[zi, zs, z0 + 1, zc0], G[zi, zs, z0, zc0 + 1], G[zi, zs, z0 + 1, zc0 + 1]
        p = (a * (1 - zg) + c * zg) * (1 - zf) + (b * (1 - zg) + d * zg) * zf; ou = nrm(p - Cn[zi]); al = nrm((b - a) * (1 - zg) + (d - c) * zg); sd = nrm(np.cross(ou, al))
        dr = nrm(ou * 0.50 + al * (0.72 + zj[:, :1]) + sd * zj[:, 1:]); L_ = (zl * Rr[zi] ** 0.62)[:, None, None]
        q = p[:, None] + L_ * (dr[:, None] * zu[None, :, None] - ou[:, None] * 0.22 * zu[None, :, None] ** 2); zcv.position_data.foreach_set("vector", q.astype(np.float32).ravel()); zcv.update_tag()

    # ------------------------------------------------------------------ body skin
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0); bme = bpy.data.meshes.new("body"); bm.to_mesh(bme); bm.free()
    bd = np.empty(len(bme.vertices) * 3); bme.vertices.foreach_get("co", bd); bd = nrm(bd.reshape(-1, 3)); BP = surf(bd) - surf_n(bd) * 0.012
    bme.polygons.foreach_set("use_smooth", np.ones(len(bme.polygons), bool)); bo = bpy.data.objects.new("body", bme); sc.collection.objects.link(bo); bme.materials.append(kit.plain("under", (0.22, 0.006, 0.10), rough=0.8))

    # ------------------------------------------------------------------ stalks
    KT, KA = 26, 20; tv = np.linspace(0, 1, KT); ta = np.arange(KA) / KA * 2 * np.pi
    aa = np.arange(KT - 1)[:, None] * KA + np.arange(KA)[None]; b2 = np.arange(KT - 1)[:, None] * KA + (np.arange(KA) + 1)[None] % KA; qf = np.stack([aa, b2, b2 + KA, aa + KA], -1).reshape(-1, 4)
    sm = bpy.data.meshes.new("stalks"); sm.from_pydata(np.zeros((3 * KT * KA, 3)).tolist(), [], np.concatenate([qf + j * KT * KA for j in range(3)]).tolist()); sm.polygons.foreach_set("use_smooth", np.ones(len(sm.polygons), bool))
    so = bpy.data.objects.new("stalks", sm); sc.collection.objects.link(so); sm.materials.append(fm)
    sc_c = np.repeat((np.array([0.36, 0.035, 0.26])[None] * (1 - tv[:, None]) + flesh[None] * tv[:, None])[None], 3, 0); kit.set_colour(so, np.repeat(sc_c.reshape(-1, 3), KA, 0))
    ra = sm.attributes.new("rest", "FLOAT_VECTOR", "POINT"); rr_ = np.stack(np.broadcast_arrays(np.arange(3)[:, None, None] * 5.0, np.cos(ta)[None, None] * 0.6, np.sin(ta)[None, None] * 0.6 + tv[None, :, None] * 3), -1); ra.data.foreach_set("vector", rr_.astype(np.float32).ravel())
    def pose_stalks(t, Cn):
        P = np.empty((3, KT, KA, 3)); b0 = D(st_base, t); d0 = nrm(D(st_base + st_dir * 0.1, t) - b0)
        for i in range(3):
            tip = Cn[nb + i]; L_ = np.linalg.norm(tip - b0[i]); c1 = b0[i] + d0[i] * L_ * 0.55; c2 = tip - nrm(np.array([0, 0, 1.0]) + st_dir[i] * 0.3) * L_ * 0.35; u = tv[:, None]
            cl = (1 - u) ** 3 * b0[i] + 3 * (1 - u) ** 2 * u * c1 + 3 * (1 - u) * u * u * c2 + u ** 3 * tip; T_ = nrm(np.gradient(cl, axis=0)); s_ = nrm(np.cross(T_, [0, 1.0, 0])); o_ = np.cross(s_, T_)
            rad = R[nb + i] * (0.40 + 0.22 * (1 - tv) ** 2 + 0.25 * ss(0.75, 1.0, tv)) * (1 + 0.05 * np.sin(tv * L_ * 110))
            P[i] = cl[:, None] + rad[:, None, None] * (np.cos(ta)[None, :, None] * s_[:, None] + np.sin(ta)[None, :, None] * o_[:, None])
        sm.vertices.foreach_set("co", P.astype(np.float32).ravel()); sm.update()

    # ------------------------------------------------------------------ fur
    nf = 60000 if preview else 145000; seg = 5 if preview else 7; frng = np.random.default_rng(8)
    d = nrm(frng.normal(size=(int(nf * 2.0), 3))); P = surf(d); Nn = surf_n(d)
    keep = (Nn @ CAMDIR > -0.30) | (frng.random(len(d)) < 0.18); d, P, Nn = d[keep], P[keep], Nn[keep]
    CE = C[:nb]; RE = R[:nb]
    def field(P, Nn):
        """distance to the nearest lid edge, and the push away from nearby eyes"""
        dist = np.full(len(P), 9.0); push = np.zeros_like(P)
        for c, r in zip(CE, RE):
            v = P - c; l = np.linalg.norm(v, axis=1); e = l - r * 1.02; dist = np.minimum(dist, e); push += v / l[:, None] * np.exp(-np.clip(e, 0, 9) / (0.05 + 0.25 * r))[:, None]
        return dist, push
    dist, push = field(P, Nn); keep = dist > 0.0; d, P, Nn, dist, push = (x[keep][:nf] for x in (d, P, Nn, dist, push)); m = len(P); print(f"{m} hairs", flush=True)
    sw = np.stack([kit.vnoise(P, 1.7, s) - 0.5 for s in (1, 2, 3)], 1)
    flow = np.array([0, -0.05, -0.55]) + sw * 2.4 + push * 2.2; flow -= Nn * (flow * Nn).sum(1)[:, None]
    fd = nrm(flow * 0.62 + Nn * 0.80 + frng.normal(size=P.shape) * 0.10)
    ln = 0.285 * (0.16 + 0.84 * ss(0.0, 0.20, dist)) * (0.75 + 0.5 * kit.vnoise(P, 3.0, 9)) * frng.uniform(0.72, 1.12, m)
    fly = frng.random(m) < 0.03; ln[fly] *= 1.35
    low = ss(0.75, 0.22, P[:, 2]); ln *= 1 - 0.30 * low; ln *= 1 + 0.9 * low * (kit.vnoise(P, 5.0, 33) - 0.5)
    u = np.linspace(0, 1, seg)
    from scipy.spatial import cKDTree
    def curve(P, fd, ln, Nn):
        q = P[:, None] + fd[:, None] * (ln[:, None] * u)[..., None]; q[..., 2] -= 0.30 * ln[:, None] * u ** 2; return q
    Q = curve(P, fd, ln, Nn)
    for ncl, amt, pw in ((m // 420, 0.42, 1.3), (m // 38, 0.72, 1.1)):          # two generations of clumps: locks, then wisps
        gi = frng.choice(m, ncl, replace=False); _, w_ = cKDTree(P[gi]).query(P); g = gi[w_]
        same = np.exp(-(np.linalg.norm(P - P[g], axis=1) / (0.5 * np.sqrt(12.0 / ncl))) ** 4)
        scale = ln / ln[g]; tgt = P[g][:, None] + (Q[g] - P[g][:, None]) * np.clip(scale, 0.5, 1.4)[:, None, None]
        Q += (tgt - Q) * ((amt * same * (1 - 0.7 * fly))[:, None] * u ** pw)[..., None]
    ph = frng.uniform(0, 6.28, (m, 2)); s1 = nrm(np.cross(Nn, fd)); 
    Q += (np.sin(u[None] * 7 + ph[:, :1])[..., None] * s1[:, None] + np.cos(u[None] * 6 + ph[:, 1:])[..., None] * Nn[:, None]) * (0.035 * ln[:, None] * u)[..., None]
    for c, r in zip(CE, RE):                                                    # no hair crosses a lid
        v = Q - c; l = np.linalg.norm(v, axis=2); lim = r * (1.03 + (0.16 + 0.06 * np.sin(ph[:, :1] * 3)) * u ** 0.6); bad = l < lim
        if bad.any(): Q[bad] = c + v[bad] / l[bad][:, None] * np.broadcast_to(lim, l.shape)[bad][:, None]
    Q[..., 2] = np.maximum(Q[..., 2], 0.006 + 0.02 * frng.random(m)[:, None] * u)
    Q = Q.astype(np.float32); QF = Q.reshape(-1, 3).astype(np.float64); LAG = np.tile(0.020 * u ** 1.3, m) * np.repeat(ln / 0.23, seg)
    cv = bpy.data.hair_curves.new("fur"); cv.add_curves([seg] * m); rad = np.tile((0.0030 if preview else 0.0025) * (1 - 0.80 * u ** 1.6), m) * np.repeat(frng.uniform(0.75, 1.2, m), seg)
    (cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", rad.astype(np.float32))
    zz = np.clip(P[:, 2] / 1.95, 0, 1)[:, None]; v1 = kit.vnoise(P, 2.2, 21)[:, None]
    magenta = np.array([1.0, 0.03, 0.42]); violet = np.array([0.40, 0.03, 1.0]); hot = np.array([1.0, 0.20, 0.30])
    kv = np.clip(ss(0.55, 0.0, zz) * 0.9 + (v1 - 0.5) * 0.9, 0, 1); kh = np.clip(ss(0.62, 1.0, zz) + (v1 - 0.55) * 0.8, 0, 1)
    colr = magenta * (1 - kv) + violet * kv; colr = colr * (1 - 0.7 * kh) + hot * 0.7 * kh; colr = colr * frng.uniform(0.45, 1.20, (m, 1))
    tipc = np.clip(colr * 1.05 + np.array([1.0, 0.30, 0.62]) * 0.38 * frng.uniform(0.3, 1.5, (m, 1)), 0, 0.96); colr = colr * 0.42
    for nm, c_ in (("col", colr), ("tip", tipc)): cv.attributes.new(nm, "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.concatenate([np.clip(c_, 0, 0.97), np.ones((m, 1))], 1).astype(np.float32).ravel())
    # a cheap, clean hair shader: diffuse body, light through the tips, a silky streak along the strand (the albedo stays crisp for the denoiser)
    hm, N, L = kit._new_mat("fur_m"); a1 = N.new("ShaderNodeAttribute"); a1.attribute_name = "col"; a2 = N.new("ShaderNodeAttribute"); a2.attribute_name = "tip"; hi = N.new("ShaderNodeHairInfo")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.interpolation_type = "SMOOTHSTEP"; L.new(hi.outputs["Intercept"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(mr.outputs[0], mx.inputs[0]); L.new(a1.outputs["Color"], mx.inputs[6]); L.new(a2.outputs["Color"], mx.inputs[7])
    df = N.new("ShaderNodeBsdfDiffuse"); tl = N.new("ShaderNodeBsdfTranslucent"); hr = N.new("ShaderNodeBsdfHair"); hr.component = "Reflection"; hr.inputs["RoughnessU"].default_value = 0.28; hr.inputs["RoughnessV"].default_value = 0.6; hr.inputs["Color"].default_value = (1.0, 0.72, 0.88, 1)
    L.new(mx.outputs[2], df.inputs[0]); L.new(mx.outputs[2], tl.inputs[0]); m1 = N.new("ShaderNodeMixShader"); m1.inputs[0].default_value = 0.30; L.new(df.outputs[0], m1.inputs[1]); L.new(tl.outputs[0], m1.inputs[2])
    m2 = N.new("ShaderNodeMixShader"); m2.inputs[0].default_value = 0.17; L.new(m1.outputs[0], m2.inputs[1]); L.new(hr.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], N["Material Output"].inputs["Surface"])
    cv.materials.append(hm); fo = bpy.data.objects.new("fur", cv); sc.collection.objects.link(fo)

    (zcv.attributes.get("radius") or zcv.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", (np.tile((0.0026 if preview else 0.0021) * (1 - 0.8 * zu ** 1.5), nz) * np.repeat(R[zi] ** 0.25 * 1.25, 4)).astype(np.float32))
    zh = np.clip(C[zi, 2] / 2.0, 0, 1)[:, None]; zb = np.array([0.95, 0.03, 0.44]) * (0.45 + 0.55 * zh) + np.array([0.40, 0.03, 0.95]) * 0.55 * (1 - zh); zb = zb * zr.uniform(0.5, 1.15, (nz, 1))
    for nm, c_ in (("col", zb * 0.60), ("tip", zb + np.array([1.0, 0.34, 0.60]) * 0.30)): zcv.attributes.new(nm, "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.concatenate([np.clip(c_, 0, 0.96), np.ones((nz, 1))], 1).astype(np.float32).ravel())
    zcv.materials.append(hm); sc.collection.objects.link(bpy.data.objects.new("velvet", zcv))

    # ------------------------------------------------------------------ two small bare feet
    feet = []
    for sx in (-1, 1):
        B = kit.Body(); B.add(kit.ellipsoid((0, 0.02, 0.085), (0.15, 0.22, 0.095)), "f")
        for j, x in enumerate((-0.105, 0.0, 0.105)): B.add(kit.ellipsoid((x, -0.185 - 0.03 * (j == 1), 0.062), (0.062, 0.085, 0.062)), "f", 0.035)
        B.add(kit.cone((0, 0.07, 0.10), (0, 0.10, 0.42), 0.105, 0.135), "f", 0.07)
        B.cut(kit.box((0, 0, 0.5), (1, 1, 0.497)), 0.01)
        ob, V, Nv = kit.mesh("foot", B, 0.016 if preview else 0.009, 8); k = ss(-0.12, -0.24, V[:, 1])[:, None]; kit.set_colour(ob, (np.array([0.62, 0.05, 0.36]) * (1 - k) + np.array([0.95, 0.22, 0.30]) * k) * (0.7 + 0.6 * kit.vnoise(V, 14, 2))[:, None])
        ra = ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); ra.data.foreach_set("vector", (V * 4).astype(np.float32).ravel()); ob.data.materials.append(fm); kit.subsurf(ob, 1)
        ob["side"] = sx; feet.append(ob)

    # ------------------------------------------------------------------ studio: one swept sheet of teal, the opposite of the coat
    s = np.linspace(0, 1, 90); prof = []
    for v in s:
        if v < 0.45: prof.append((-9 + v / 0.45 * 13.0, 0.0))
        elif v < 0.75: a = (v - 0.45) / 0.30 * math.pi / 2; prof.append((4 + 3.5 * math.sin(a), 3.5 - 3.5 * math.cos(a)))
        else: prof.append((7.5, 3.5 + (v - 0.75) / 0.25 * 12))
    vs = [(x, y, z) for x in (-22, 22) for y, z in prof]; k = len(prof); bk = bpy.data.meshes.new("cyc"); bk.from_pydata(vs, [], [(i, i + k, i + k + 1, i + 1) for i in range(k - 1)]); bk.polygons.foreach_set("use_smooth", np.ones(len(bk.polygons), bool)); bk.update()
    cyc = bpy.data.objects.new("cyc", bk); sc.collection.objects.link(cyc); pm, Np, Lp = kit._new_mat("paper"); df = Np.new("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = (0.012, 0.47, 0.50, 1); Lp.new(df.outputs[0], Np["Material Output"].inputs["Surface"]); bk.materials.append(pm)
    if np.sum([p.normal.z for p in list(bk.polygons)[:5]]) < 0: bk.flip_normals()

    w, Nw, _ = kit.world(); Nw["Background"].inputs["Color"].default_value = (0.75, 0.86, 1.0, 1); cyc.visible_glossy = False      # corneas mirror the softboxes, not a floor horizon
    lp = Nw.new("ShaderNodeLightPath"); st_ = Nw.new("ShaderNodeMapRange"); st_.inputs["To Min"].default_value = 0.30; st_.inputs["To Max"].default_value = 0.05; w.node_tree.links.new(lp.outputs["Is Glossy Ray"], st_.inputs["Value"]); w.node_tree.links.new(st_.outputs[0], Nw["Background"].inputs["Strength"])
    T0 = (0, 0, 1.0); own = bpy.data.collections.new("creature")
    for o in sc.collection.objects:
        if o.type in ("MESH", "CURVES") and o != cyc: own.objects.link(o)
    kit.area("key", (-3.6, -4.6, 5.2), T0, 2.5, 680, (1.0, 0.95, 0.88)); kit.area("fill", (5.5, -4.0, 2.2), T0, 3.5, 90, (1.0, 0.85, 0.9))
    kit.area("rimL", (-3.8, 3.4, 3.4), T0, 1.8, 800, (1.0, 0.72, 0.45)).light_linking.receiver_collection = own; kit.area("rimR", (3.8, 3.0, 3.0), T0, 1.8, 1100, (1.0, 0.55, 0.85)).light_linking.receiver_collection = own
    kit.area("wall", (0, 1.0, 9.0), (0, 7.5, 2.0), 5, 1150, (1.0, 0.98, 0.92)).visible_glossy = False

    e1 = 0.02; Mrest_up = np.array([0, 0, 1.0])
    def frames(t):
        """Socket frames at phase t: centre, 3x3 (right, forward, up) per eye."""
        Cn = D(C, t); lagc = D(C[nb:], t - 0.035); Cn[nb:] += 0.8 * (lagc - Cn[nb:]) * np.array([1, 1, 0.6])      # stalked eyes trail and whip
        f = nrm(D(C + axis * e1, t) - D(C, t)); x = nrm(np.cross(f, Mrest_up)); z = np.cross(x, f)
        c, s = np.cos(tilt)[:, None], np.sin(tilt)[:, None]; x, z = x * c + z * s, z * c - x * s
        return Cn, np.stack([x, f, z], 2)
    def update(t, cam):
        t = t % 1.0; c = sc.cycles; vs_ = sc.view_settings
        sc.cycles_curves.shape = "RIBBONS"; c.max_bounces = 3; c.transmission_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.adaptive_threshold = 0.09; c.adaptive_min_samples = 3
        vs_.look = "None"; vs_.view_transform = "Khronos PBR Neutral"
        P = D(QF, t - LAG); P[:, 2] = np.maximum(P[:, 2], 0.004); cv.position_data.foreach_set("vector", P.astype(np.float32).ravel()); cv.update_tag()
        bme.vertices.foreach_set("co", D(BP, t).astype(np.float32).ravel()); bme.update()
        Cn, M = frames(t); g, wt = gaze(t); sh = shut(t); wide = float(sig("pop", t)); Rr = R * (1 + 0.05 * wide)
        # aim: blend the socket axis, the glance and the true direction to the lens, then keep within reach of the socket
        f = M[:, :, 1]; wander = nrm(f + 0.95 * (g[:, :1] * right + g[:, 1:] * up) * np.array([1, 0.6, 1])); lens = np.array(cam.location); tocam = nrm(lens - Cn)
        aim = nrm(wander * (1 - wt)[:, None] + tocam * wt[:, None]); ca = (aim * f).sum(1); lim = math.radians(44); a = np.arccos(np.clip(ca, -1, 1)); a2 = np.where(a > lim * 0.7, lim * 0.7 + (lim * 0.3) * np.tanh((a - lim * 0.7) / (lim * 0.3)), a)
        perp = nrm(aim - f * ca[:, None]); aim = f * np.cos(a2)[:, None] + perp * np.sin(a2)[:, None]
        gz = np.arctan2((aim * M[:, :, 2]).sum(1), (aim * f).sum(1))
        x = nrm(np.cross(aim, M[:, :, 2])); z = np.cross(x, aim); dil = float(sig("dil", t))
        for i, o in enumerate(balls):
            r = Rr[i]; o.matrix_world = Matrix(((x[i, 0] * r, aim[i, 0] * r, z[i, 0] * r, Cn[i, 0]), (x[i, 1] * r, aim[i, 1] * r, z[i, 1] * r, Cn[i, 1]), (x[i, 2] * r, aim[i, 2] * r, z[i, 2] * r, Cn[i, 2]), (0, 0, 0, 1)))
            o["dil"] = float(dil * dsize[i]); v = lens - Cn[i]; o["lens"] = (float(v @ x[i] / r), float(v @ aim[i] / r), float(v @ z[i] / r)); o.update_tag()
        pts, marg = lid_points(t, sh, gz, M, Cn, Rr, wide); lm.vertices.foreach_set("co", pts.astype(np.float32).ravel()); lm.update()
        pose_lashes(marg, M, Cn, Rr, sh); pose_fuzz(pts, Cn, Rr); pose_stalks(t, Cn)
        for ob in feet:
            s_ = ob["side"]; tap = float(_bump(np.array([t]), 0.17 if s_ > 0 else 0.33, 0.20 if s_ > 0 else 0.36, 0.025, 0.02)[0] + 0.0)
            ob.location = (s_ * 0.37, -0.56, 0.0); ob.rotation_euler = (-0.42 * tap, 0, s_ * 0.22)
    update.probe = lambda t: (gaze(t), shut(t)); update.centres = lambda t: frames(t)[0]; update.skin = lambda t: D(BP, t)
    return dict(centre=(0.03, 0, 1.35), H=3.05, lens=85, fstop=9, elev=5.5, fill=0.84, exposure=-0.6, samples=7, look="AgX - Medium High Contrast",
                focus=(0, -0.95, 1.1), start=0, update=update)
