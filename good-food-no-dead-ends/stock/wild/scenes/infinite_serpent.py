"""An ouroboros in a closed trefoil knot: the head holds still with its jaws round its own body while the whole body
streams out of the neck, through the knot and back into the mouth, for ever.

The body is a tube on a closed curve covered with individually modelled keeled scales. A scale lives at a fixed "row"
coordinate; per loop every row moves forward by FLOW rows = a whole number of pattern repeats, so t = 1 is t = 0 with the
scales permuted. The row coordinate is conformal (rows are as long as the body is thick), so scales keep their shape where
the body narrows. Radius = rest thickness x travelling muscle swell, limited so that strands press but never cross."""
import math
import numpy as np
import bpy
import kit

META = dict(
    title="Endless iridescent serpent tied in a trefoil knot swallowing its own tail, seamless loop, 3D render",
    keywords="ouroboros, serpent, snake, infinity, endless, trefoil knot, seamless loop, surreal, animation, 3d render, "
             "iridescent, scales, eternal, cycle, eternity, hypnotic, mythical, fantasy, creature, reptile, green, violet, "
             "gold, metallic, dark background, loop, looping, impossible, knot, snake skin, viper, fangs, symbol, mystic, "
             "alchemy, rebirth, infinite, motion background, cgi, digital art, dramatic light, reflection, glossy, slither, "
             "coiled, tail, abstract animal, visual, exotic",
)

TAU = 2 * math.pi
M = 2048                 # samples along the closed curve
PATTERN = 16             # rows per saddle (even: rows alternate by half a scale)
FLOW = PATTERN * 3       # rows travelled per loop: under 0.4 rows a frame, or the scales would strobe backwards
NTH = 18                 # dorsal scales round the body
BELLY = math.radians(38) # half angle of the belly plates

def _norm(a): return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def _wrap(x, p=1.0): return (x + p / 2) % p - p / 2
def _bump(x, w): return np.exp(-(x / w) ** 2)

class Knot:
    """Rest curve, arc parameter u in 0..1, thickness, and the row coordinate."""
    def __init__(self):
        t = np.linspace(0, TAU, 20001); C = self.raw(t)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); self.L = s[-1]
        self.u = np.arange(M) / M; self.tt = np.interp(self.u * self.L, s, t)
        self.head = float(np.interp(math.pi + 0.10, t, s) / self.L)        # where the skull sits (just past the crown of the top lobe)
        d = _wrap(self.u - self.head) * self.L                             # arc distance from the skull, + = down the neck
        r = np.full(M, 0.56)
        r = np.where(d > 0, 0.40 + 0.16 * kit.smoothstep(0.6, 4.2, d), r)  # neck
        r = np.where(d <= 0, 0.41 + 0.15 * kit.smoothstep(0.4, 9.0, -d), r) # tail going into the mouth
        k = np.exp(-0.5 * (np.arange(-60, 61) / 20.0) ** 2); k /= k.sum()
        self.r = np.convolve(np.concatenate([r[-60:], r, r[:60]]), k, "valid"); self.d = d
        # row coordinate: dw proportional to ds / r
        dens = 1 / self.r; W = np.concatenate([[0], np.cumsum((dens + np.roll(dens, -1)) / 2)]); per = TAU / NTH
        rows = W[-1] * self.L / M / (per * 0.66); self.rows = int(round(rows / PATTERN)) * PATTERN
        self.w = W / W[-1] * self.rows                                      # monotone, at samples 0..M
    @staticmethod
    def raw(t):
        k = 3 / 2.8; b = np.exp(-(_wrap(t - math.pi, TAU) / 0.62) ** 2)      # the top lobe is flattened, so the skull lies on a gentle arc
        return np.stack([1.42 * k * (0.8 * np.sin(t) + 2 * np.sin(2 * t)) * (1 + 0.30 * b), -0.86 * np.sin(3 * t), k * (2 * np.cos(2 * t) - 0.8 * np.cos(t)) - 0.16 * b], 1)

    def pose(self, t):
        """Curve, frame and radius at loop phase t."""
        u, tt = self.u, self.tt; ph = TAU * t
        C = self.raw(tt)
        out = _norm(C * [1, 0, 1])
        hold = 1 - 0.75 * _bump(self.d, 1.6)            # the skull stays calm, the coils work
        # writhing: two waves of different length travelling opposite ways, plus a slow breath of the entire knot
        a = 0.19 * np.sin(TAU * 4 * u - ph) + 0.06 * np.sin(TAU * 7 * u + 2 * ph + 1.0)
        b = 0.24 * np.sin(TAU * 3 * u - ph + 2.0) + 0.05 * np.sin(TAU * 8 * u - 2 * ph)
        C = C + out * (a * hold)[:, None]; C[:, 1] += b * hold
        C = C * (1 + 0.018 * math.sin(ph - 0.7))
        T = _norm(np.roll(C, -1, 0) - np.roll(C, 1, 0))
        # back of the snake: outward and toward the camera, rolling slightly as the muscle waves pass
        near = _bump(self.d, 2.2)
        ref = out * (0.55 + 0.45 * near)[:, None] + np.array([0, -1.0, 0]) * (0.95 - 0.30 * near)[:, None]
        N = _norm(ref - T * np.einsum("ij,ij->i", ref, T)[:, None]); B = np.cross(T, N)
        roll = (0.22 * np.sin(TAU * 2 * u - ph) + 0.10 * np.sin(TAU * 5 * u + ph)) * hold
        c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]; N, B = N * c + B * s, B * c - N * s
        # swells: five muscle waves that move one spacing per loop, sharp in front, long behind
        x = (5 * u - t) % 1.0
        sw = np.where(x < 0.68, kit.smoothstep(0, 0.68, x), 1 - kit.smoothstep(0.68, 1.0, x))
        far = kit.smoothstep(0.5, 2.2, np.abs(self.d))
        r = self.r * (1 + far * (0.46 * sw - 0.18))
        # pressed where it crosses itself: never thicker than the gap allows
        i = np.arange(0, M, 4); D = np.linalg.norm(C[i][:, None] - C[i][None], axis=2)
        du = np.abs(_wrap(u[i][:, None] - u[i][None])) * self.L; D[du < 2.6] = 9
        gap = np.interp(np.arange(M), np.append(i, M), np.append(D.min(1), D.min(1)[0])) * 0.485
        k = 0.05; r = -k * np.logaddexp(-r / k, -gap / k)
        self.C, self.T, self.N, self.B, self.rr = (np.concatenate([a, a[:1]]).astype(np.float32) for a in (C, T, N, B, r))

    def at(self, f):
        """Interpolated C, T, N, B, r at sample positions f (0..M)."""
        i = np.clip(f.astype(np.int64), 0, M - 1); q = (f - i).astype(np.float32)[:, None]
        return [a[i] * (1 - q) + a[i + 1] * q if a.ndim == 2 else a[i] * (1 - q[:, 0]) + a[i + 1] * q[:, 0] for a in (self.C, self.T, self.N, self.B, self.rr)]

# ---------------------------------------------------------------------- scale shape
def scale_template(na, nb):
    """Keeled scale: a = 0 root .. 1 tip, b = -1..1 across. Returns a, b-width factor, height (unit = scale half width), faces, raw b."""
    a, b = np.meshgrid(np.linspace(0, 1, na), np.linspace(-1, 1, nb), indexing="ij")
    a = 1 - (1 - a) ** 1.25
    w = np.clip(1 - np.clip((a - 0.42) / 0.60, 0, 1) ** 2.3, 0.02, 1) ** 0.62 * (0.72 + 0.28 * kit.smoothstep(0, 0.35, a))
    dome = (1 - np.abs(b) ** 2.4) * 0.20
    keel = 0.17 * np.exp(-(b / 0.17) ** 2) * kit.smoothstep(0.05, 0.4, a) * (1 - 0.35 * a)
    lift = 0.02 + 0.46 * a - 0.10 * a * a
    droop = -0.16 * np.abs(b) ** 3
    h = lift + (dome + keel) * (1 - 0.35 * a) + droop
    i, j = np.meshgrid(np.arange(na - 1), np.arange(nb - 1), indexing="ij"); q = (i * nb + j).ravel()
    return a.ravel(), (w * b).ravel(), h.ravel(), np.stack([q, q + nb, q + nb + 1, q + 1], 1), b.ravel()

def grid_mesh(name, nv, faces, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(nv); n = len(faces); k = faces.shape[1]
    me.loops.add(n * k); me.polygons.add(n); me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32)); me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat); return ob

def put(ob, P):
    ob.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); ob.data.update()

def vec_attr(ob, V, name):
    a = ob.data.attributes.new(name, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", V.astype(np.float32).ravel())

# ---------------------------------------------------------------------- materials
def scale_mat(name):
    """Beetle-shell metal: colour runs emerald -> teal -> violet -> gold with the viewing angle, shifted per scale.
    Attributes: tone (0 = black saddle, 1 = full colour), gold (0..1), shift, uvw (a, b, random)."""
    m, N, L = kit._new_mat(name); p = N["Principled BSDF"]
    def attr(n):
        x = N.new("ShaderNodeAttribute"); x.attribute_name = n; return x
    def math_(op, a, b=None, c=None, clamp=False):
        x = N.new("ShaderNodeMath"); x.operation = op; x.use_clamp = clamp
        for k, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[k].default_value = v
            else: L.new(v, x.inputs[k])
        return x.outputs[0]
    def mixc(f, a, b, mode="MIX"):
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): x.inputs[k].default_value = v
            elif isinstance(v, tuple): x.inputs[k].default_value = (*v, 1)
            else: L.new(v, x.inputs[k])
        return x.outputs[2]
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    geo = N.new("ShaderNodeNewGeometry"); gp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], gp.inputs[0])
    f = math_("ADD", lw.outputs["Facing"], attr("shift").outputs["Fac"])
    f = math_("ADD", f, math_("ADD", math_("MULTIPLY", gp.outputs["X"], 0.078), math_("MULTIPLY_ADD", gp.outputs["Z"], -0.03, 0.045)))   # hue zones the body slides through
    def ramp(stops):
        r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; r.color_ramp.interpolation = "EASE"
        while len(e) > 1: e.remove(e[-1])
        e[0].position = stops[0][0]; e[0].color = (*stops[0][1], 1)
        for pos, c in stops[1:]: e.new(pos).color = (*c, 1)
        L.new(f, r.inputs["Fac"]); return r.outputs["Color"]
    bright = ramp([(0.0, (0.020, 0.27, 0.06)), (0.10, (0.004, 0.27, 0.13)), (0.20, (0.004, 0.20, 0.33)), (0.34, (0.03, 0.10, 0.62)), (0.46, (0.28, 0.03, 0.66)), (0.62, (0.80, 0.07, 0.42)), (0.80, (1.0, 0.52, 0.10))])
    dark = ramp([(0.05, (0.010, 0.012, 0.020)), (0.40, (0.020, 0.020, 0.060)), (0.70, (0.10, 0.03, 0.20)), (0.95, (0.45, 0.12, 0.30))])
    gold = ramp([(0.05, (1.0, 0.56, 0.12)), (0.55, (1.0, 0.36, 0.09)), (0.95, (1.0, 0.66, 0.30))])
    c = mixc(attr("tone").outputs["Fac"], dark, bright); c = mixc(attr("gold").outputs["Fac"], c, gold)
    uv = attr("uvw"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs["Vector"], sp.inputs[0])
    shade = N.new("ShaderNodeMapRange"); shade.interpolation_type = "SMOOTHSTEP"; L.new(sp.outputs["X"], shade.inputs["Value"])
    shade.inputs["From Min"].default_value = 0.25; shade.inputs["From Max"].default_value = 0.72; shade.inputs["To Min"].default_value = 0.12; shade.inputs["To Max"].default_value = 1.0
    cs = N.new("ShaderNodeCombineColor"); [L.new(shade.outputs[0], cs.inputs[k]) for k in range(3)]
    c = mixc(1.0, c, cs.outputs[0], "MULTIPLY"); L.new(c, p.inputs["Base Color"])
    p.inputs["Metallic"].default_value = 0.94; p.inputs["Roughness"].default_value = 0.27
    p.inputs["Coat Weight"].default_value = 0.7; p.inputs["Coat Roughness"].default_value = 0.045
    # fine growth ridges along the scale plus tiny pits
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.6, 13.0, 37.0); L.new(uv.outputs["Vector"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 3.0; L.new(mp.outputs[0], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.012
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], p.inputs["Normal"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.12; mr.inputs["To Max"].default_value = 0.28
    L.new(nz.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs[0], p.inputs["Roughness"])
    return m

def pattern(row, th, rnd):
    """Tone, gold and iridescence shift of a scale at row (modulo PATTERN) and angle th (0 = spine)."""
    x = _wrap(row / PATTERN); y = np.abs(th) / math.pi
    # saddles: broad on the spine, waisted, pointed down the flank; smaller diamonds alternate on the flank
    dsad = np.abs(x) / 0.30 + (y / 0.44) ** 1.4
    dfl = np.abs(_wrap(x - 0.5)) / 0.20 + np.abs(y - 0.47) / 0.20
    d = np.minimum(dsad, dfl + 0.10)
    tone = kit.smoothstep(0.82, 0.86, d); gold = kit.smoothstep(0.76, 0.80, d) * (1 - kit.smoothstep(1.14, 1.18, d))
    core = kit.smoothstep(0.34, 0.30, dsad); tone = np.maximum(tone, core)
    return tone, gold, 0.10 * (rnd - 0.5) + 0.16 * (y - 0.35)

# ---------------------------------------------------------------------- the skull
R_IN = 0.37
def head_body():
    E, K = kit.ellipsoid, kit.cone
    H = kit.Body()
    H.add(E((-0.42, 0, 0.13), (0.62, 0.50, 0.44)), "skull")
    H.add(K((-1.45, 0, 0.0), (-0.55, 0, 0.02), 0.315, 0.47), "skull", 0.25)
    for s in (-1, 1):
        H.add(E((-0.52, s * 0.42, -0.05), (0.52, 0.27, 0.33), (0, 6, s * 14)), "skull", 0.16)     # venom glands
        H.add(K((0.18, s * 0.45, 0.425), (-0.36, s * 0.42, 0.37), 0.080, 0.08), "brow", 0.12)
        H.add(K((0.18, s * 0.45, 0.425), (0.86, s * 0.21, 0.36), 0.085, 0.07), "brow", 0.14)          # ridge to the snout
        H.add(K((-0.2, s * 0.44, 0.10), (0.86, s * 0.33, 0.14), 0.13, 0.085), "lip", 0.10)        # upper lip
    H.add(E((0.40, 0, 0.36), (0.66, 0.42, 0.19), (0, 4, 0)), "skull", 0.16)                         # muzzle
    H.add(E((0.88, 0, 0.40), (0.24, 0.33, 0.20)), "skull", 0.16)
    for s in (-1, 1):   # lower jaw: two rami meeting at the chin
        H.add(K((-0.62, s * 0.40, -0.16), (0.28, s * 0.39, -0.33), 0.17, 0.12), "jaw", 0.10)
        H.add(K((0.28, s * 0.39, -0.33), (0.76, s * 0.18, -0.46), 0.12, 0.10), "jaw", 0.08)
    H.add(E((0.30, 0, -0.46), (0.62, 0.33, 0.12), (0, 7, 0)), "jaw", 0.12)
    # gape: a wedge opening forward, and the throat
    ang = 0.26
    def wedge(P):
        x = P[:, 0] + 0.42; z = np.abs(P[:, 2] + 0.08 + 0.10 * (P[:, 0] + 0.42)); return z * math.cos(ang) - np.maximum(x, 0) * math.sin(ang) + np.maximum(-x, 0) * 0.9
    H.sub((wedge, (np.array([-1, -1, -1.]), np.array([1, 1, 1.]))), 0.05)
    H.sub(K((-0.55, 0, 0), (1.6, 0, 0), R_IN + 0.02, R_IN + 0.05), 0.05)
    for s in (-1, 1):
        H.sub(kit.sphere((0.15, s * 0.545, 0.285), 0.150), 0.03)                                        # orbit
        H.sub(E((1.03, s * 0.19, 0.47), (0.055, 0.030, 0.035), (0, 0, s * 35)), 0.02)                # nostril
        H.sub(E((0.55, s * 0.41, 0.27), (0.07, 0.05, 0.05)), 0.03)                                    # heat pit
    return H

def jaw(P, side, up, down):
    """Open or close the jaws: rotation about the hinge at x = -0.5, only in front of it; the two sides walk in turn."""
    w = kit.smoothstep(-0.55, 0.25, P[:, 0]); y = P[:, 1]
    top = kit.smoothstep(-0.10, 0.06, P[:, 2] + 0.08 + 0.10 * (P[:, 0] + 0.42))
    ang = w * (top * (up + side * y * 1.3) - (1 - top) * (down - side * y * 1.3))
    c, s = np.cos(ang), np.sin(ang); x, z = P[:, 0] + 0.5, P[:, 2]
    Q = P.copy(); Q[:, 0] = x * c - z * s - 0.5; Q[:, 2] = x * s + z * c; return Q

def paint_iris(eo):
    """Viper iris: gold round a vertical slit, copper fibres, near-black rim."""
    me = eo.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = _norm(co.reshape(-1, 3)); ss = kit.smoothstep
    th = np.arccos(np.clip(co[:, 1], -1, 1)) / (math.pi / 2); x, z = co[:, 0], co[:, 2]; an = np.arctan2(z, x)
    pd = np.abs(x) / (0.17 * np.sqrt(np.clip(1 - (z / 0.80) ** 2, 1e-4, 1))); pd = np.where(np.abs(z) > 0.795, 9, pd)
    ring = np.stack([np.cos(an), np.sin(an), np.hypot(x, z) * 0.14], 1); fib = ss(0.28, 0.72, kit.vnoise(ring, 14.0, 3, 3)); fl = kit.vnoise(np.stack([x, z, 0 * x], 1), 10.0, 9, 2)
    c = kit.mix((1.0, 0.62, 0.05), (0.95, 0.20, 0.004), ss(0.15, 0.62, th)); c = kit.mix(c, (0.10, 0.006, 0.002), ss(0.58, 0.86, th))
    c = c * (0.45 + 0.85 * fib)[:, None]; c = kit.mix(c, (1.0, 0.75, 0.16), 0.6 * ss(0.58, 0.74, fl) * ss(0.7, 0.4, th))
    c = kit.mix((0.002, 0.002, 0.003), c, ss(0.96, 1.10, pd)); kit.set_colour(eo, np.where((co[:, 1] > 0)[:, None], c, 0.01))

def studio_map():
    """What the scales mirror: a dark room with long softboxes. Drawn here; the camera never sees it."""
    W, H = 1024, 512; u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H); az = -(u - 0.5) * TAU; el = (v - 0.5) * math.pi; ss = kit.smoothstep
    D = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], -1); z = D[..., 2]
    im = np.stack([np.interp(z, [-1, -0.2, 0.1, 1], c) for c in ([0.015, 0.002, 0.002, 0.012], [0.010, 0.003, 0.004, 0.016], [0.060, 0.010, 0.010, 0.040])], -1)
    def box(d, hw, hh, c, roll=0.0, soft=0.10):
        nonlocal im
        d = _norm(np.array(d, float)); x = _norm(np.cross([0, 0, 1.0] if abs(d[2]) < 0.95 else [0, 1.0, 0], d)); y = np.cross(d, x)
        x, y = x * math.cos(roll) + y * math.sin(roll), y * math.cos(roll) - x * math.sin(roll)
        f = D @ d; px, py = (D @ x) / np.maximum(f, 1e-3), (D @ y) / np.maximum(f, 1e-3); q = np.maximum(np.abs(px) - hw, np.abs(py) - hh)
        im = im + (ss(soft, -soft, q) * (f > 0.05))[..., None] * np.array(c, float)
    box((-0.65, -0.75, 0.75), 0.45, 0.16, (7.0, 6.6, 6.0), roll=0.35)           # key bank, high left
    box((0.55, -0.85, 0.42), 0.07, 0.75, (5.0, 5.4, 6.4), roll=-0.25)           # tall strip, right of the camera
    box((0.0, -0.25, 1.0), 0.95, 0.10, (5.0, 5.2, 6.2), roll=0.1)               # overhead tube
    box((-1.0, -0.15, 0.0), 0.10, 0.8, (0.3, 4.6, 6.4))                         # cyan wall
    box((1.0, -0.10, 0.1), 0.12, 0.8, (6.4, 0.5, 3.0))                          # magenta wall
    box((0.1, -0.9, -0.75), 0.8, 0.10, (1.8, 0.9, 5.0), roll=0.1)               # violet kicker from below
    img = bpy.data.images.new("studio", W, H, float_buffer=True, alpha=False); img.colorspace_settings.name = "Linear Rec.709"
    img.pixels.foreach_set(np.concatenate([im, np.ones((H, W, 1))], -1).astype(np.float32).ravel()); img.pack(); return img

def build(preview=False):
    sc = bpy.context.scene; K = Knot(); rng = np.random.default_rng(5)
    mat = scale_mat("scale_m")
    # ================================================================= dorsal scales
    na, nb = (6, 7) if preview else (8, 7)
    ta, tb, th_, tf, traw = scale_template(na, nb); nt = len(ta)
    nrow = K.rows; J = np.repeat(np.arange(nrow), NTH); I = np.tile(np.arange(NTH), nrow)
    span = TAU - 2 * BELLY; pitch = span / NTH
    th0 = -span / 2 + pitch * (I + 0.5 + 0.5 * ((J % 2) - 0.5))
    tile = rng.random((PATTERN, NTH, 3)); rnd = tile[J % PATTERN, I]                                    # variation repeats with the pattern
    flank = np.abs(th0) / (span / 2); grow = 1.0 + 0.22 * flank ** 2
    rows_len = 3.05 * grow; hw = pitch * 0.60 * grow
    row = (J[:, None] + 0.0 + (ta[None] - 0.25) * rows_len[:, None] + 0.16 * (rnd[:, :1] - 0.5)).ravel()
    theta = (th0[:, None] + tb[None] * hw[:, None]).ravel()
    keelf = (1 - 0.6 * flank)[:, None]
    hgt = ((th_[None] * (0.88 + 0.24 * rnd[:, 1:2]) + 0.10 * keelf * np.exp(-(traw[None] / 0.17) ** 2) * ta[None]) * hw[:, None]).ravel()   # in units of the radius
    # belly plates: one wide smooth scute per two rows
    sa, sb = (6, 15) if preview else (8, 25)
    qa, qb = np.meshgrid(np.linspace(0, 1, sa), np.linspace(-1, 1, sb), indexing="ij"); jb = np.arange(0, nrow, 2)
    edge = 1 - 0.35 * np.abs(qb) ** 6
    br = (jb[:, None] + (qa * edge)[None].reshape(1, -1) * 2.9 - 0.5).ravel()
    bt = np.broadcast_to(math.pi + qb.ravel() * (BELLY + 0.07), (len(jb), sa * sb)).ravel()
    bh = np.broadcast_to((0.010 + 0.060 * qa + 0.02 * qa * (1 - qa)).ravel(), (len(jb), sa * sb)).ravel()
    ii, jj = np.meshgrid(np.arange(sa - 1), np.arange(sb - 1), indexing="ij"); bq = (ii * sb + jj).ravel(); bf = np.stack([bq, bq + sb, bq + sb + 1, bq + 1], 1)
    ns, nbv = len(J), len(jb)
    faces = np.concatenate([(tf[None] + (np.arange(ns) * nt)[:, None, None]).reshape(-1, 4),
                            (bf[None] + (np.arange(nbv) * sa * sb)[:, None, None]).reshape(-1, 4) + ns * nt])
    ROW = np.concatenate([row, br]); TH = np.concatenate([theta, bt]); HG = np.concatenate([hgt, bh]).astype(np.float32)
    CT, ST = np.cos(TH).astype(np.float32), np.sin(TH).astype(np.float32)
    scales = grid_mesh("scales", len(ROW), faces, mat)
    tone, gold, shift = pattern(J, th0, rnd[:, 2])
    full = lambda v, b: np.concatenate([np.repeat(v, nt), np.broadcast_to(b, (nbv * sa * sb,))])
    kit.set_attr(scales, full(tone, 0.55), "tone"); kit.set_attr(scales, full(gold, 0.62), "gold"); kit.set_attr(scales, full(shift, 0.12), "shift")
    U = np.stack([np.tile(ta, ns), np.tile(traw, ns), np.repeat(rnd[:, 0] * 9, nt)], 1)
    Ub = np.stack([np.tile(0.3 + 0.7 * qa.ravel(), nbv), np.tile(qb.ravel() * 6, nbv), np.zeros(nbv * sa * sb)], 1)
    vec_attr(scales, np.concatenate([U, Ub]), "uvw")
    # dark skin under the scales
    un, vn = M // 2, 40; hide_m = kit.plain("hide", (0.012, 0.010, 0.018), rough=0.45)
    ui, vi = np.meshgrid(np.arange(un), np.arange(vn), indexing="ij"); vj = (vi + 1) % vn; uj = (ui + 1) % un
    hide = grid_mesh("hide", un * vn, np.stack([ui * vn + vi, uj * vn + vi, uj * vn + vj, ui * vn + vj], -1).reshape(-1, 4), hide_m)
    hf = np.repeat(np.arange(un) * 2.0, vn); hth = np.tile(np.arange(vn) * TAU / vn, un)
    print("scales", ns, "rows", nrow, "verts", len(ROW), "L", round(K.L, 1), flush=True)

    # ================================================================= head: skull mesh + plates + eyes + fangs + tongue
    hb = head_body(); HS = 1.18                                                                      # head scale
    ho, HV, HN = kit.mesh("head", hb, voxel=0.022 if preview else 0.012, smooth=6)
    skin_m = kit.skin("head_skin", rough=0.38, sss=0.0, coat=0.5, coat_rough=0.15); kit.add_bump(skin_m, "noise", 40, 0.25, 0.01)
    # inside of the mouth: wet dark crimson
    rad = np.hypot(HV[:, 1], HV[:, 2]); rel = HV[:, 2] + 0.08 + 0.10 * (HV[:, 0] + 0.42)
    facing_in = np.where(rel > 0, HN[:, 2] < -0.25, HN[:, 2] > 0.25) | (np.einsum("ij,ij->i", HN[:, 1:], HV[:, 1:]) < 0)
    inside = (facing_in & (HV[:, 0] > -0.5) & (rad < np.where(rel < 0, 0.80, 0.62)) & (rel < 0.40) & (rel > -0.62)).astype(float)
    f = np.empty(len(ho.data.polygons) * 3, np.int64); ho.data.polygons.foreach_get("vertices", f); f = f.reshape(-1, 3)
    from scipy import sparse
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(HV),) * 2).tocsr(); A = A + A.T
    dg = np.asarray(A.sum(1)).ravel()
    for _ in range(4): inside = A @ inside / dg
    kit.set_colour(ho, kit.mix((0.010, 0.012, 0.018), (0.30, 0.010, 0.030), kit.smoothstep(0.35, 0.65, inside)))
    ho.data.materials.append(skin_m)
    # plates: Poisson-disc points on the outside, finer toward the snout, tips pointing back
    ha = np.cross(HV[f[:, 1]] - HV[f[:, 0]], HV[f[:, 2]] - HV[f[:, 0]]); ar = np.linalg.norm(ha, axis=1)
    pick = rng.choice(len(f), 60000, p=ar / ar.sum()); bc = rng.dirichlet((1, 1, 1), 60000)
    P = np.einsum("ij,ijk->ik", bc, HV[f[pick]]); Nn = _norm(np.einsum("ij,ijk->ik", bc, HN[f[pick]])); In = np.einsum("ij,ij->i", bc, inside[f[pick]])
    eyeC = np.array([0.15, 0.50, 0.285]); de = np.linalg.norm(P * [1, 0, 1] + [0, 1, 0] * np.abs(P[:, 1:2]) - eyeC, axis=1)
    pit = np.linalg.norm(np.stack([P[:, 0] - 0.55, np.abs(P[:, 1]) - 0.41, P[:, 2] - 0.27], 1), axis=1); nos = np.linalg.norm(np.stack([P[:, 0] - 1.03, np.abs(P[:, 1]) - 0.19, P[:, 2] - 0.47], 1), axis=1)
    ok = (In < 0.25) & (de > 0.150) & (pit > 0.065) & (nos > 0.05) & (P[:, 0] > -1.42); P, Nn, de = P[ok], Nn[ok], de[ok]
    size = 0.036 + 0.044 * kit.smoothstep(0.6, -0.9, P[:, 0]) - 0.012 * kit.smoothstep(0.30, 0.16, de)
    from scipy.spatial import cKDTree
    tree = cKDTree(P); alive = np.ones(len(P), bool); keep = []
    nb_ = tree.query_ball_point(P, size * 1.02)
    for i in range(len(P)):
        if alive[i]: keep.append(i); alive[nb_[i]] = False
    keep = np.array(keep); P, Nn, size, de = P[keep], Nn[keep], size[keep], de[keep]; n2 = len(P)
    fl = np.stack([np.full(n2, -1.0), 0.35 * np.sign(P[:, 1]) * kit.smoothstep(-0.4, 0.4, P[:, 0]) * 0, -0.10 * np.ones(n2)], 1)
    X = _norm(fl - Nn * np.einsum("ij,ij->i", fl, Nn)[:, None]); Y = np.cross(Nn, X)
    pa, pb, ph_, pf, praw = scale_template(na, nb)
    PV = P[:, None] + X[:, None] * ((pa[None] - 0.45) * (size * 2.15)[:, None])[..., None] + Y[:, None] * (pb[None] * (size * 0.86)[:, None])[..., None] + Nn[:, None] * ((ph_[None] * 0.60 - 0.08) * (size * 0.86)[:, None])[..., None]
    PV = PV.reshape(-1, 3); r2 = rng.random((n2, 3))
    plates = grid_mesh("plates", len(PV), (pf[None] + (np.arange(n2) * nt)[:, None, None]).reshape(-1, 4), mat)
    # mask: a black band through the eye edged with gold, dark spear on the crown
    ay = np.abs(P[:, 1]); line = 0.30 - 0.32 * (0.13 - P[:, 0]) * (P[:, 0] < 0.13) - 0.05 * (P[:, 0] - 0.13) * (P[:, 0] > 0.13)
    band = np.abs(P[:, 2] - line) / 0.12 + 0.2 * kit.smoothstep(0.2, 0.0, ay) * 9
    spear = ay / (0.05 + 0.20 * kit.smoothstep(0.7, -0.5, P[:, 0])) + 9 * (P[:, 2] < 0.2)
    dm = np.minimum(band, spear); tn = kit.smoothstep(0.86, 0.92, dm); gd = kit.smoothstep(0.80, 0.85, dm) * (1 - kit.smoothstep(1.25, 1.32, dm))
    gd = np.maximum(gd, 0.55 * (P[:, 2] < -0.30))
    kit.set_attr(plates, np.repeat(tn, nt), "tone"); kit.set_attr(plates, np.repeat(gd, nt), "gold"); kit.set_attr(plates, np.repeat(0.12 * (r2[:, 0] - 0.5), nt), "shift")
    vec_attr(plates, np.stack([np.tile(0.25 + 0.75 * pa, n2), np.tile(praw, n2), np.repeat(r2[:, 1] * 9, nt)], 1), "uvw")
    print("head verts", len(HV), "plates", n2, flush=True)
    # fangs and small teeth
    F = kit.Body()
    for s in (-1, 1):
        pts = [np.array([0.74 + 0.05 * q - 0.24 * q * q, s * (0.345 + 0.10 * math.sin(math.pi / 2 * min(1, 1.8 * q))), 0.17 - 0.55 * q]) for q in np.linspace(0, 1, 9)]
        F.tube(pts, [0.062 * (1 - q) ** 0.8 + 0.004 for q in np.linspace(0, 1, 9)], "fang", 0.0, 0.004)
        for q in np.linspace(0, 1, 5):
            c = np.array([0.05 + 0.5 * q, s * (0.415 - 0.02 * q), 0.0 + 0.09 * q + 0.04]); F.tube([c, c + [-0.03, 0, -0.07], c + [-0.06, 0, -0.12]], [0.022, 0.014, 0.003], "fang")
            c = np.array([0.0 + 0.62 * q, s * (0.40 - 0.12 * q ** 3), -0.23 - 0.13 * q]); F.tube([c, c + [-0.03, 0, 0.07], c + [-0.06, 0, 0.11]], [0.020, 0.013, 0.003], "fang")
    fo, FV, FN = kit.mesh("fangs", F, voxel=0.012 if preview else 0.006, smooth=4)
    ivory = kit.plain("ivory", (0.86, 0.74, 0.52), rough=0.18, coat=0.8, sss=0.25); ivory.node_tree.nodes["Principled BSDF"].inputs["Subsurface Scale"].default_value = 0.03; fo.data.materials.append(ivory)
    # eyes
    eyes = []
    for s in (-1, 1):
        eo = kit.eye(f"eye{s}", (0, 0, 0), 0.142 * HS, (0, 1, 0), iris=((1.0, 0.50, 0.03), (0.75, 0.06, 0.005)), pupil="vslit", pupil_size=0.95, iris_size=0.86, subdiv=5 if preview else 7, seed=3); paint_iris(eo)
        b = eo.data.materials[0].node_tree; pb_ = b.nodes["Principled BSDF"]; at = next(n for n in b.nodes if n.type == "ATTRIBUTE")
        b.links.new(at.outputs["Color"], pb_.inputs["Emission Color"]); pb_.inputs["Emission Strength"].default_value = 0.45
        eyes.append((eo, s))
    # forked tongue, slips out under the swallowed tail
    tu, tv = 40, 10; tm = kit.plain("tongue", (0.55, 0.010, 0.05), rough=0.22, coat=0.7)
    qi, qj = np.meshgrid(np.arange(tu - 1), np.arange(tv), indexing="ij"); one = np.stack([qi * tv + qj, (qi + 1) * tv + qj, (qi + 1) * tv + (qj + 1) % tv, qi * tv + (qj + 1) % tv], -1).reshape(-1, 4)
    tongue = grid_mesh("tongue", 2 * tu * tv, np.concatenate([one, one + tu * tv]), tm)

    def place(P, frame):
        """Head space (x forward out of the mouth, y side, z back) -> world, bending with the curve."""
        s = K.head - P[:, 0] * HS / K.L
        C, T, N, B, r = K.at((s % 1.0) * M)
        c0, T0, N0, B0 = frame
        # half rigid, half bent along the curve: the skull keeps its shape but follows the body it holds
        rigid = c0 - T0 * (P[:, :1] * HS); w = 0.88
        C = C * w + rigid * (1 - w); N = _norm(N * w + N0 * (1 - w)); B = _norm(B * w + B0 * (1 - w))
        return C + (B * P[:, 1:2] + N * P[:, 2:3]) * HS

    def update(t, cam):
        K.pose(t); ph = TAU * t
        w = (ROW + FLOW * t) % K.rows; f = np.interp(w, K.w, np.arange(M + 1))
        C, T, N, B, r = K.at(f); q = (r * (1 + HG))[:, None]
        put(scales, C + (N * CT[:, None] + B * ST[:, None]) * q)
        C, T, N, B, r = K.at(hf); put(hide, C + (N * np.cos(hth)[:, None] + B * np.sin(hth)[:, None]).astype(np.float32) * (r * 0.985)[:, None])
        # the skull: calm sway, jaws walking along the tail (left, right), slow gaze, tongue
        i = int(round(K.head * M)) % M; fr = (K.C[i], K.T[i], K.N[i], K.B[i])
        side = 0.085 * math.sin(2 * ph); up = 0.000 + 0.060 * math.sin(2 * ph - 0.5) ** 2; dn = -0.07 + 0.06 * math.sin(2 * ph + 0.6) ** 2
        J_ = lambda P: jaw(P, side, up, dn)
        put(ho, place(J_(HV), fr)); put(plates, place(J_(PV), fr)); put(fo, place(J_(FV), fr))
        from mathutils import Matrix, Vector
        for eo, s in eyes:
            c = np.array([[0.15, s * 0.452, 0.285]]); c = J_(c); p = place(np.concatenate([c, c + [[0.05, 0, 0]], c + [[0, 0.05 * s, 0]]]), fr)
            fw = _norm(p[1] - p[0]); ot = _norm(p[2] - p[0]); upv = _norm(np.cross(fw, ot)) * s
            g = 0.55 + 0.28 * math.sin(ph) + 0.10 * math.sin(2 * ph + 1.0); v = 0.10 * math.sin(ph + 2.0)
            look = _norm(ot + fw * g + upv * (0.12 + v)); x = _norm(np.cross(look, upv)); z = np.cross(x, look)
            eo.matrix_world = Matrix(((x[0], look[0], z[0], p[0][0]), (x[1], look[1], z[1], p[0][1]), (x[2], look[2], z[2], p[0][2]), (0, 0, 0, 1)))
        # tongue: out for a third of the loop, twice, flicking
        ext = kit.smoothstep(-0.35, 0.85, np.float64(math.sin(2 * ph + 0.9))); a = np.linspace(0, 1, tu); out = []
        for s in (-1, 1):
            x = 0.40 + a * (0.25 + 0.75 * ext); fork = kit.smoothstep(0.60, 1.0, a)
            z = -0.43 - 0.10 * a - ext * (0.62 * a ** 1.7 + 0.13 * a ** 2 * math.sin(6 * ph + 0.4)) + s * 0.10 * fork ** 1.2 * ext
            y = s * (0.012 + 0.13 * fork ** 1.3 * ext) + 0.05 * ext * np.sin(3 * a + 2 * ph) * a
            c = np.stack([x, y, z], 1); d = _norm(np.gradient(c, axis=0)); sd = _norm(np.cross([0, 0, 1.0], d)); nn = np.cross(d, sd)
            rr = 0.036 * (1 - 0.75 * a) + 0.004; q = np.arange(tv) * TAU / tv
            out.append((c[:, None] + sd[:, None] * (np.cos(q)[None] * rr[:, None])[..., None] * 1.3 + nn[:, None] * (np.sin(q)[None] * rr[:, None])[..., None] * 0.7).reshape(-1, 3))
        put(tongue, place(np.concatenate(out), fr))
        # a slow sway of the eye point: parallax makes the knot read as solid
        if "home" not in store: bpy.context.view_layer.update(); store["home"] = cam.matrix_world.copy()
        right = store["home"].col[0].to_3d(); cam.matrix_world = Matrix.Rotation(math.radians(13.0 * math.sin(ph)), 4, "Z") @ Matrix.Rotation(math.radians(-2.2 * math.cos(ph)), 4, right) @ store["home"]
        d = -Vector(cam.matrix_world.col[2][:3]); halo.default_value = (d.x, d.y, d.z + 0.10)     # the halo stays behind the knot
    store = {}

    # ================================================================= stage
    fm, Nf, Lf = kit._new_mat("floor"); fb = Nf["Principled BSDF"]; fb.inputs["Base Color"].default_value = (0.004, 0.005, 0.009, 1); fb.inputs["Roughness"].default_value = 0.13
    fb.inputs["IOR"].default_value = 2.1
    nz = Nf.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 5; tc = Nf.new("ShaderNodeTexCoord"); Lf.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = Nf.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.7; mr.inputs["To Min"].default_value = 0.07; mr.inputs["To Max"].default_value = 0.24; Lf.new(nz.outputs["Fac"], mr.inputs["Value"]); Lf.new(mr.outputs[0], fb.inputs["Roughness"])
    zf = -2.98; fl = grid_mesh("floor", 4, np.array([[0, 1, 2, 3]]), fm); put(fl, np.array([[-90, -40, zf], [90, -40, zf], [90, 120, zf], [-90, 120, zf]], float))
    # the floor dissolves into the dark instead of ending at a horizon
    lp = Nf.new("ShaderNodeNewGeometry"); sx = Nf.new("ShaderNodeSeparateXYZ"); Lf.new(lp.outputs["Position"], sx.inputs[0]); fd = Nf.new("ShaderNodeMapRange"); fd.interpolation_type = "SMOOTHSTEP"
    fd.inputs["From Min"].default_value = 1.0; fd.inputs["From Max"].default_value = 17.0; Lf.new(sx.outputs["Y"], fd.inputs["Value"])
    tr = Nf.new("ShaderNodeBsdfTransparent"); mxs = Nf.new("ShaderNodeMixShader"); Lf.new(fd.outputs[0], mxs.inputs[0]); Lf.new(fb.outputs[0], mxs.inputs[1]); Lf.new(tr.outputs[0], mxs.inputs[2]); Lf.new(mxs.outputs[0], Nf["Material Output"].inputs["Surface"])
    # backdrop: a halo of teal into violet behind the knot, falling to near black
    w, N, L = kit.world("stage"); tc = N.new("ShaderNodeTexCoord"); vd = N.new("ShaderNodeVectorMath"); vd.operation = "DISTANCE"; L.new(tc.outputs["Generated"], vd.inputs[0]); halo = vd.inputs[1]
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; cr.color_ramp.interpolation = "B_SPLINE"
    e[0].position = 0.0; e[0].color = (0.050, 0.135, 0.190, 1); e[1].position = 1.0; e[1].color = (0.001, 0.0015, 0.004, 1)
    e.new(0.10).color = (0.030, 0.075, 0.140, 1); e.new(0.20).color = (0.022, 0.022, 0.075, 1); e.new(0.36).color = (0.008, 0.005, 0.026, 1)
    L.new(vd.outputs["Value"], cr.inputs["Fac"]); et = N.new("ShaderNodeTexEnvironment"); et.image = studio_map(); L.new(tc.outputs["Generated"], et.inputs["Vector"])
    lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(et.outputs["Color"], mx.inputs[6]); L.new(cr.outputs["Color"], mx.inputs[7]); w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
    L.new(mx.outputs[2], N["Background"].inputs["Color"]); N["Background"].inputs["Strength"].default_value = 1.0
    ls = [kit.area("key", (-7, -10, 10), (0, 0, 0.3), 5.0, 850, (1.0, 0.93, 0.82)),
          kit.area("rim_mag", (10, 7, 4), (0, 0, 0.2), 5, 2600, (1.0, 0.16, 0.55)),
          kit.area("rim_cyan", (-10, 7, 1.5), (0, 0, 0), 5, 2300, (0.08, 0.75, 1.0)),
          kit.area("top", (0, 5, 11), (0, 0, 1), 4, 700, (1.0, 0.66, 0.30)),
          kit.area("under", (1, -5, -2.9), (0, 0, -1), 4, 420, (0.35, 0.25, 1.0))]
    for l in ls: l.visible_camera = False
    ls[-1].visible_glossy = False
    beast = bpy.data.collections.new("beast")       # rims and key belong to the animal: no lamp reflections in the floor
    for o in sc.collection.objects:
        if o.type == "MESH" and o.name != "floor": beast.objects.link(o)
    for l in ls: l.light_linking.receiver_collection = beast
    c = sc.cycles; c.max_bounces = 3; c.transmission_bounces = 0; c.transparent_max_bounces = 4; c.volume_bounces = 0
    return dict(centre=(0, 0, 0.05), H=7.9, lens=70, fstop=16, elev=9, fill=0.95, exposure=0.12, samples=8, own_bounces=True, update=update)
