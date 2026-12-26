"""Clockwork scarab: a jewelled beetle hovering in the dark. Enamelled guilloche wing cases swing open over a running
movement (meshing wheel train, balance with hairspring, slider-crank, valve plungers), stained-glass wings unfold, beat,
fold away, and the cases close again. One event per loop.

All wheels share one tooth clock: a wheel with N teeth turns n/N of a turn per loop (n teeth pass), so meshing pairs keep
their mesh and every wheel lands on a copy of itself (teeth, spokes and screw slots included)."""
import math
import numpy as np
import bpy
import kit
from mathutils import Matrix, Vector

META = dict(stills=('Jewelled clockwork scarab beetle with emerald enamel wing cases and gold filigree on a dark background', 'Clockwork scarab beetle with open enamel wing cases, brass gears inside and stained glass wings'),
    title="Clockwork scarab beetle opening enamel wing cases over turning gears and stained glass wings, seamless loop, 3D render",
    keywords="clockwork, scarab, beetle, steampunk, mechanical insect, gears, seamless loop, animation, 3d render, surreal, "
             "clockwork beetle, jewelled, enamel, guilloche, gold, brass, teal, lapis, ruby, stained glass, wings, wings opening, "
             "insect, automaton, watch movement, balance wheel, hairspring, cogs, cogwheel, machinery, mechanism, engineering, "
             "jewelry, luxury, macro, precision, fantasy, creature, flying, hovering, robot, bokeh, dark background, "
             "ornament, filigree, cgi",
)
TAU = 2 * math.pi
ss = kit.smoothstep
def sst(a, b, x): x = min(1, max(0, (x - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10)
def cub(a, b, x): x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def bump(x, c, w): x = (x - c + 0.5) % 1.0 - 0.5; return math.exp(-(x / w) ** 2)

# ------------------------------------------------------------------------------------------------ geometry helpers
class Geo:
    """Triangle/quad soup for one material, joined into one mesh."""
    def __init__(s): s.V = []; s.F = []; s.n = 0; s.U = []
    def add(s, V, F, M=None, uv=None):
        V = np.asarray(V, float).reshape(-1, 3)
        if M is not None: M = np.asarray(M, float); V = V @ M[:3, :3].T + M[:3, 3]
        s.V.append(V); s.F += [np.asarray(f) + s.n for f in F]; s.n += len(V); s.U.append(np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2)); return s
    def obj(s, name, mat, parent=None, sharp=38, uv=False):
        V = np.concatenate(s.V).astype(np.float32); fs = [f for f in s.F if len(f)]
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
        idx = np.concatenate([np.asarray(f).reshape(-1) for f in fs]).astype(np.int32); tot = np.concatenate([np.full(f.shape[0] if f.ndim == 2 else 1, f.shape[-1]) for f in fs]).astype(np.int32)
        me.loops.add(len(idx)); me.loops.foreach_set("vertex_index", idx); me.polygons.add(len(tot)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32))
        me.update(calc_edges=True)
        if uv:
            U = np.concatenate(s.U).astype(np.float32); l = me.uv_layers.new(name="uv"); l.data.foreach_set("uv", U[idx].ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(tot), bool))
        if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
        me.materials.append(mat); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        if parent: ob.parent = parent
        return ob
def gridF(n, m, wn=False, wm=False, flip=False):
    i = np.arange(n if wn else n - 1)[:, None]; j = np.arange(m if wm else m - 1)[None]
    a = i * m + j; b = ((i + 1) % n) * m + j; c = ((i + 1) % n) * m + (j + 1) % m; d = i * m + (j + 1) % m
    q = np.stack([a, b, c, d], -1).reshape(-1, 4); return q[:, ::-1] if flip else q
def lathe(prof, n=48):
    """Revolve [(r, z), ...] about z (listed bottom -> outside -> top)."""
    p = np.asarray(prof, float); a = np.arange(n) / n * TAU
    V = np.stack([np.cos(a)[:, None] * p[None, :, 0], np.sin(a)[:, None] * p[None, :, 0], np.tile(p[:, 1], (n, 1))], -1); return V.reshape(-1, 3), [gridF(n, len(p), wn=True)]
def sweep(P, r, n=8, closed=False, up=(0, 0, 1), flat=1.0):
    """Tube through points P (m, 3), radius scalar or (m,); flat squashes it along the frame normal."""
    P = np.asarray(P, float); m = len(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    U = np.broadcast_to(np.asarray(up, float), P.shape); S = np.cross(T, U); S /= np.linalg.norm(S, axis=1)[:, None] + 1e-9; N = np.cross(S, T)
    a = np.arange(n) / n * TAU; r = np.broadcast_to(np.asarray(r, float), (m,))
    V = P[:, None] + (S[:, None] * np.cos(a)[None, :, None] + N[:, None] * np.sin(a)[None, :, None] * flat) * r[:, None, None]
    F = [gridF(m, n, wn=closed, wm=True)]
    if not closed: F += [np.arange(n)[None], (np.arange(n)[::-1] + (m - 1) * n)[None]]
    return V.reshape(-1, 3), F
def prism(out, z0, z1, bev=0.006):
    """Extrude a closed counter-clockwise outline (m, 2) with a bevelled top edge."""
    P = np.asarray(out, float); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; N = np.stack([T[:, 1], -T[:, 0]], 1)
    rings = [(P, z0), (P, z1 - bev), (P - N * bev * 0.35, z1 - bev * 0.35), (P - N * bev, z1)]; m = len(P)
    V = np.concatenate([np.concatenate([p, np.full((m, 1), z)], 1) for p, z in rings]); F = []
    i = np.arange(m); j = (i + 1) % m
    for k in range(3): F.append(np.stack([k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i], 1))
    F.append((3 * m + i)[None]); return V, F
def stadium(a, b, ra, rb, n=20):
    a = np.asarray(a, float); b = np.asarray(b, float); d = b - a; t = math.atan2(d[1], d[0])
    A = [a + ra * np.array([math.cos(x), math.sin(x)]) for x in np.linspace(t + math.pi / 2, t + 1.5 * math.pi, n)]
    B = [b + rb * np.array([math.cos(x), math.sin(x)]) for x in np.linspace(t - math.pi / 2, t + math.pi / 2, n)]; return np.array(A + B)
def ball(c, r, n=20, squash=1.0):
    t = np.linspace(-math.pi / 2, math.pi / 2, max(5, n // 2)); V, F = lathe(np.stack([np.maximum(np.cos(t), 1e-3) * r, np.sin(t) * r * squash], 1), n); return V + np.asarray(c), F
def frame(p, z, x=(1, 0, 0)):
    z = np.asarray(z, float); z = z / np.linalg.norm(z); x = np.asarray(x, float); x = x - z * (x @ z); x /= np.linalg.norm(x) + 1e-12; M = np.eye(4); M[:3, 0] = x; M[:3, 1] = np.cross(z, x); M[:3, 2] = z; M[:3, 3] = p; return M

def gear(N, mod, th, spokes, hub, rim=None, pts=12):
    """A spur wheel centred on the origin, z 0..th: toothed rim, tapering spokes, hub. Tooth 0 is centred on +x."""
    rp = mod * N / 2; ra = rp + 0.92 * mod; rf = rp - 1.12 * mod; n = N * pts; a = np.arange(n) / n * TAU; x = (a * N / TAU + 0.5) % 1.0 - 0.5; ax = np.abs(x)
    f = np.clip((0.335 - ax) / 0.185, 0, 1); f = f * f * (3 - 2 * f) * 0.35 + f * 0.65; ro = rf + (ra - rf) * f
    b = min(0.16 * mod * 2, th * 0.25); ri = rim if rim else (rf - 2.4 * mod); G = []
    rings = [(np.full(n, ri), 0), (ro, 0), (ro, th - b), (ro - b * 0.8, th), (np.full(n, rf - 0.8 * mod), th), (np.full(n, rf - 0.95 * mod), th - b * 0.7), (np.full(n, ri + b * 1.2), th - b * 0.7), (np.full(n, ri), th - b * 1.7)]
    V = np.stack([np.stack([np.cos(a) * r, np.sin(a) * r, np.full(n, z)], 1) for r, z in rings], 1).reshape(-1, 3); G.append((V, [gridF(n, len(rings), wn=True, wm=True)]))
    if spokes:
        for k in range(spokes):
            t = k / spokes * TAU; q = np.linspace(0, 1, 9); w = (0.30 - 0.16 * np.sin(q * math.pi) - 0.10 * q) * hub * 1.9; r = hub * 0.5 + (ri + b - hub * 0.5) * q
            o = np.concatenate([np.stack([r, -w], 1), np.stack([r, w], 1)[::-1]]); c, s = math.cos(t), math.sin(t); G.append(prism(o @ np.array([[c, s], [-s, c]]), th * 0.12, th * 0.80, b * 0.8))
        G.append(lathe([(1e-3, 0), (hub, 0), (hub, th * 0.95), (hub * 0.9, th * 1.1), (hub * 0.55, th * 1.1), (hub * 0.5, th), (1e-3, th)], 40))
    else: G.append(lathe([(1e-3, 0), (ri * 1.01, 0), (ri * 1.01, th * 0.75), (hub, th * 0.75), (hub, th), (1e-3, th)], 40))
    return G

# ------------------------------------------------------------------------------------------------ materials
def base(name, col, rough, metal=1.0, coat=0.0, coat_rough=0.03):
    m = kit.plain(name, col, rough=rough, metallic=metal, coat=coat); N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]; b.inputs["Coat Roughness"].default_value = coat_rough; return m, N, L, b
def bump_from(m, N, L, b, h, strength, dist):
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = dist; L.new(h, bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
def math_node(N, L, op, a, b=None, c=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L.new(v, n.inputs[i])
    return n.outputs[0]
def turned(name, col, rough=0.24, strength=0.25):
    """Metal with fine concentric turning marks around its own axis plus a sunray variation of roughness."""
    m, N, L, b = base(name, col, rough); tc = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], s.inputs[0])
    r = math_node(N, L, "SQRT", math_node(N, L, "ADD", math_node(N, L, "MULTIPLY", s.outputs[0], s.outputs[0]), math_node(N, L, "MULTIPLY", s.outputs[1], s.outputs[1])))
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "1D"; nz.inputs["Scale"].default_value = 260; nz.inputs["Detail"].default_value = 3; L.new(r, nz.inputs["W"]); bump_from(m, N, L, b, nz.outputs[0], strength, 0.002)
    a = math_node(N, L, "ARCTAN2", s.outputs[1], s.outputs[0]); n2 = N.new("ShaderNodeTexNoise"); n2.noise_dimensions = "1D"; n2.inputs["Scale"].default_value = 9; L.new(a, n2.inputs["W"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7; mr.inputs["To Min"].default_value = rough * 0.7; mr.inputs["To Max"].default_value = rough * 1.5; L.new(n2.outputs[0], mr.inputs["Value"]); L.new(mr.outputs[0], b.inputs["Roughness"])
    b.inputs["Anisotropic"].default_value = 0.75; tg = N.new("ShaderNodeTangent"); tg.direction_type = "RADIAL"; tg.axis = "Z"; L.new(tg.outputs[0], b.inputs["Tangent"]); return m
def striped(name, col, scale=26.0, rough=0.28):
    """Broad polished waves across a bridge."""
    m, N, L, b = base(name, col, rough); tc = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], s.inputs[0])
    x = math_node(N, L, "ADD", math_node(N, L, "MULTIPLY", s.outputs[0], scale * 0.75), math_node(N, L, "MULTIPLY", s.outputs[1], scale * 0.66)); h = math_node(N, L, "PINGPONG", x, 1.0); h = math_node(N, L, "MULTIPLY", h, h)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 90; mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, 0.72); mp.inputs["Scale"].default_value = (1, 0.04, 1); L.new(tc.outputs["Object"], mp.inputs[0]); L.new(mp.outputs[0], nz.inputs["Vector"])
    bump_from(m, N, L, b, math_node(N, L, "ADD", h, math_node(N, L, "MULTIPLY", nz.outputs[0], 0.5)), 0.35, 0.004); return m
def spotted(name, col, scale=30.0):
    """Main plate: broad circular waves around the plate centre under a fine turning grain."""
    m, N, L, b = base(name, col, 0.25); tc = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], s.inputs[0]); y = math_node(N, L, "ADD", s.outputs[1], 0.45)
    r = math_node(N, L, "SQRT", math_node(N, L, "ADD", math_node(N, L, "MULTIPLY", s.outputs[0], s.outputs[0]), math_node(N, L, "MULTIPLY", y, y))); h = math_node(N, L, "PINGPONG", math_node(N, L, "MULTIPLY", r, scale), 1.0)
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "1D"; nz.inputs["Scale"].default_value = 300; L.new(r, nz.inputs["W"]); bump_from(m, N, L, b, math_node(N, L, "ADD", math_node(N, L, "MULTIPLY", h, h), math_node(N, L, "MULTIPLY", nz.outputs[0], 0.12)), 0.5, 0.010); return m
def ruby(name, col=(0.9, 0.006, 0.03), glow=0.35):
    m, N, L, b = base(name, (0.16, 0.0, 0.006), 0.08, metal=0.0, coat=1.0); b.inputs["IOR"].default_value = 1.76
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.35; cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; el[0].color = (*col, 1); el[1].position = 0.75; el[1].color = (0.03, 0, 0.002, 1); L.new(lw.outputs["Facing"], cr.inputs[0]); L.new(cr.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glow; m.cycles.emission_sampling = "NONE"; return m

# ------------------------------------------------------------------------------------------------ shell shapes
YF, YR = 0.27, -1.24
def prof(u):
    u = np.asarray(u, float); return np.where(u > 0.36, np.sqrt(np.clip(1 - np.clip((u - 0.36) / 0.64, 0, 1) ** 2.5, 0, 1)), 1 - 0.17 * (np.clip(0.36 - u, 0, 1) / 0.36) ** 2)
def elytron(u, v, s=1, lift=0.0):
    """Wing case surface: u front -> tip, v midline -> outer edge."""
    u = np.asarray(u, float); v = np.asarray(v, float); w = prof(u); a = v * math.radians(98)
    W = 0.765 * w; H = 0.50 * w ** 0.8 * (1 - 0.10 * u); y = YF + (YR - YF) * u + 0.05 * (1 - np.cos(a)) * (u < 2)
    n = np.stack([np.sin(a) * s, -0.35 * np.clip(u - 0.3, 0, 1) ** 2 * 2, np.cos(a)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    P = np.stack([s * (0.010 + W * np.sin(a) ** 0.92), y, 0.13 + H * np.cos(a) ** 1.0 if False else 0.13 + H * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.85], -1); return P + n * np.asarray(lift)[..., None] if np.ndim(lift) else P + n * lift
PY0, PY1 = 0.29, 0.80
def pronotum(u, v, lift=0.0):
    """Neck shield: u rear -> front 0..1, v left -> right -1..1."""
    u = np.asarray(u, float); v = np.asarray(v, float); a = v * math.radians(100); w = (1 - 0.40 * u ** 1.7) * (1 - 0.06 * (1 - u) ** 3); W = 0.715 * w; H = 0.42 * (1 - 0.52 * u ** 2) * (0.90 + 0.10 * np.sin(np.clip(u * 2.2, 0, 1) * math.pi / 2))
    y = PY0 + (PY1 - PY0) * u + 0.09 * np.abs(np.sin(a)) ** 2.5 * u - 0.05 * np.abs(np.sin(a)) ** 2 * (1 - u)
    n = np.stack([np.sin(a), 0.35 * u, np.cos(a)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    P = np.stack([W * np.sign(a) * np.abs(np.sin(a)) ** 0.92, y, 0.12 + H * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.85], -1); return P + n * lift

# volutes in a flat (length, width) space, then wrapped on the shell
def spiral(c, r0, turns, start, sgn, n=90):
    t = np.linspace(0, 1, n); r = r0 * (1 - 0.86 * t); a = start + sgn * t * turns * TAU; return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)
EL, EWID = 1.51, 1.12     # physical length and arc width of a wing case
def ely_curves():
    """Filigree on a wing case as polylines in (u, v); also volute centres (u, v, r)."""
    C = []; dots = []
    x = np.linspace(0.05, 1.40, 260); lam = 0.46; A = 0.085; mid = 0.43; stem = np.stack([x, mid + A * np.sin(x / lam * TAU) * (1 - 0.35 * x)], 1); C.append((stem, 0.0105))
    for k in range(6):
        xc = lam * (0.25 + 0.5 * k); up = 1 if k % 2 == 0 else -1; shr = 1 - 0.40 * (xc / 1.5) ** 2
        c = (xc + 0.02, mid - up * 0.095 * shr); r = 0.135 * shr
        C.append((spiral(c, r, 1.75, up * math.pi / 2, up), 0.0085)); dots.append((*c, r))
        c2 = (xc + 0.115, mid + up * 0.215 * shr); r2 = 0.080 * shr; C.append((spiral(c2, r2, 1.4, -up * math.pi * 0.6, -up), 0.0065)); dots.append((*c2, r2))
    return [(np.stack([c[:, 0] / EL, np.clip(c[:, 1] / EWID, 0.04, 0.95)], 1), r) for c, r in C], [(d[0] / EL, d[1] / EWID, d[2]) for d in dots]
def image(name, arr, colour=True):
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, float_buffer=not colour, is_data=not colour); a = np.ones((h, w, 4), np.float32)
    a[..., :3] = arr if arr.ndim == 3 else arr[..., None]; im.pixels.foreach_set(a.ravel()); im.pack() if colour else None; im.update(); return im
def enamel(name, colf, hf, res):
    """Translucent enamel over engine-turned metal: coloured metal with an engraved normal under a flat clear coat."""
    U, V = np.meshgrid((np.arange(res) + 0.5) / res, (np.arange(res) + 0.5) / res); m, N, L, b = base(name, (1, 1, 1), 0.27, coat=1.0, coat_rough=0.07)
    tc = N.new("ShaderNodeUVMap"); tc.uv_map = "uv"; t1 = N.new("ShaderNodeTexImage"); t1.image = image(name + "c", np.clip(colf(U, V), 0, 1)); t1.image.colorspace_settings.name = "Non-Color"; L.new(tc.outputs[0], t1.inputs[0]); L.new(t1.outputs[0], b.inputs["Base Color"])
    t2 = N.new("ShaderNodeTexImage"); t2.image = image(name + "h", hf(U, V), False); t2.interpolation = "Cubic"; L.new(tc.outputs[0], t2.inputs[0]); bump_from(m, N, L, b, t2.outputs[0], 0.75, 0.006); b.inputs["Coat IOR"].default_value = 1.6; return m

# ------------------------------------------------------------------------------------------------ hind wings
class Wing:
    """Stained-glass fan: material point (a, r), a 0 leading edge .. 1 trailing edge, r root .. rim."""
    RIBS = np.array([0, 0.10, 0.215, 0.345, 0.49, 0.65, 0.82, 1.0])
    def __init__(w, s, glass, gold, parent, lo):
        w.s = s; na, nr = (71, 40) if lo else (141, 210); a = np.linspace(0, 1, na); r = np.linspace(0.05, 1, nr); w.A, w.R = [x.ravel() for x in np.meshgrid(a, r, indexing="ij")]
        g = Geo(); g.add(np.zeros((na * nr, 3)), [gridF(na, nr)]); w.pane = g.obj(f"glass{s}", glass, parent, sharp=0)
        # panes: cells between ribs, cut by cross veins at staggered radii
        rng = np.random.default_rng(5); cell = np.clip(np.searchsorted(w.RIBS, w.A, "right") - 1, 0, 6); cuts = [np.array([0.20, 0.36, 0.52, 0.68, 0.84]) + (0.07 if k % 2 else 0) + rng.normal(size=5) * 0.012 for k in range(7)]
        f = (w.A - w.RIBS[cell]) / (w.RIBS[cell + 1] - w.RIBS[cell]); arch = 0.018 * np.sin(np.pi * np.clip(f, 0, 1)) * (-1.0) ** cell
        lvl = (np.stack(cuts)[cell] + arch[:, None] < w.R[:, None]).sum(1)
        ramp = np.array([[1.0, 0.42, 0.04], [1.0, 0.62, 0.10], [0.20, 0.80, 0.45], [0.02, 0.62, 0.78], [0.05, 0.22, 0.95], [0.72, 0.06, 0.62]])
        t = np.clip(lvl + 0.35 * rng.normal(size=(7, 6))[cell, np.clip(lvl, 0, 5)], 0, 5); i = np.minimum(t.astype(int), 4); f = (t - i)[:, None]; c = ramp[i] * (1 - f) + ramp[i + 1] * f
        c = c * rng.uniform(0.65, 1.15, (7, 6))[cell, np.clip(lvl, 0, 5)][:, None]; kit.set_colour(w.pane, np.clip(c, 0, 1) ** 1.7)
        m = 40; paths = [np.stack([np.full(m, x), np.linspace(0.02, 1, m)], 1) for x in w.RIBS]; rad = [np.linspace(0.021, 0.008, m) * (1.35 if x == 0 else 1) for x in w.RIBS]
        for k in range(7):
            for cc in cuts[k]: paths.append(np.stack([np.linspace(w.RIBS[k], w.RIBS[k + 1], m), cc + 0.018 * np.sin(np.linspace(0, math.pi, m)) * (-1) ** k], 1)); rad.append(np.full(m, 0.0065))
            paths.append(np.stack([np.linspace(w.RIBS[k], w.RIBS[k + 1], m), np.full(m, 1.0)], 1)); rad.append(np.full(m, 0.0095))
        w.P = np.stack(paths); w.rad = np.stack(rad); w.m = m; n = len(paths); g = Geo()
        for k in range(n): g.add(np.zeros((m * 6, 3)), [gridF(m, 6, wm=True)])
        w.vein = g.obj(f"veins{s}", gold, parent, sharp=0)
    def pos(w, a, r, o, flap, lag):
        """o: 0 folded .. 1 spread. flap: dihedral (rad) at the root, lag: its value a moment ago (tips trail)."""
        ribi = np.interp(a, w.RIBS, np.arange(8)); f = ribi - np.floor(ribi)
        Rm = np.interp(a, [0, 0.1, 0.35, 0.65, 1.0], [1.62, 1.66, 1.52, 1.18, 0.74]) * (1 - 0.055 * (1 - np.abs(2 * f - 1) ** 2.2))
        th = np.radians((7 - 80 * a) * o + (-88 - 5 * a) * (1 - o)); q = r * Rm
        fo = (1 - o) ** 1.2 * math.radians(174) + 1e-4; Lz = 0.17; c0 = 0.60 * Rm - Lz / 2; tau = np.clip((q - c0) / Lz, 0, 1); past = np.maximum(q - c0 - Lz, 0)   # flat, then an arc of length Lz, then flat again
        rr = np.minimum(q, c0) + Lz / fo * np.sin(fo * tau) + past * math.cos(fo); z = Lz / fo * (1 - np.cos(fo * tau)) + past * math.sin(fo)
        zig = np.abs((ribi % 2) - 1) - 0.5; z = z + zig * (0.075 * (1 - o) + 0.055 * o) * np.minimum(r * 2.2, 1) + 0.10 * o * np.sin(np.clip(r, 0, 1) * math.pi * 0.8) * (1 - a)
        x = rr * np.cos(th); y = rr * np.sin(th); d = (flap + (lag - flap) * np.clip(r * 0.6 + a * 0.6, 0, 1)) * o; bend = d * (0.45 + 0.55 * r)
        X = x * np.cos(bend) - z * np.sin(bend); Z = x * np.sin(bend) + z * np.cos(bend); return np.stack([w.s * (0.50 + X), 0.02 + y - 0.05 * np.abs(np.sin(bend)) * rr * o, 0.14 + 0.16 * min(1, 2.5 * o) + Z], -1)
    def pose(w, o, flap, lag):
        w.pane.data.vertices.foreach_set("co", w.pos(w.A, w.R, o, flap, lag).astype(np.float32).ravel()); w.pane.data.update()
        C = w.pos(w.P[..., 0], w.P[..., 1], o, flap, lag); T = np.gradient(C, axis=1); T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9; S = np.cross(T, np.array([0.01, 0.02, 1.0])); S /= np.linalg.norm(S, axis=-1, keepdims=True) + 1e-9; Nn = np.cross(S, T)
        a = np.arange(6) / 6 * TAU; V = C[:, :, None] + (S[:, :, None] * np.cos(a)[:, None] + Nn[:, :, None] * np.sin(a)[:, None]) * w.rad[..., None, None]
        w.vein.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); w.vein.data.update()

# ------------------------------------------------------------------------------------------------ build
def soften(o, power=1.0):
    """Area light that fades toward its edges, so its reflection is a soft gradient instead of a hard white shape."""
    l = o.data; l.use_nodes = True; N, L = l.node_tree.nodes, l.node_tree.links; e = next(n for n in N if n.type == "EMISSION"); g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Parametric"], s.inputs[0]); f = []
    for k in (0, 1):
        a = N.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[0].default_value = 1; L.new(s.outputs[k], a.inputs[1]); m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; L.new(s.outputs[k], m.inputs[0]); L.new(a.outputs[0], m.inputs[1]); f.append(m.outputs[0])
    m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; L.new(f[0], m.inputs[0]); L.new(f[1], m.inputs[1]); p = N.new("ShaderNodeMath"); p.operation = "POWER"; L.new(m.outputs[0], p.inputs[0]); p.inputs[1].default_value = power
    q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY"; L.new(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = 36.0 ** power; L.new(q.outputs[0], e.inputs["Strength"]); return o

def build(preview=False):
    sc = bpy.context.scene; lo = preview
    body = bpy.data.objects.new("body", None); sc.collection.objects.link(body)
    gold, *_ = base("gold", (0.95, 0.60, 0.22), 0.16); gold_soft = turned("gold_soft", (0.90, 0.56, 0.22), 0.26, 0.15); brass = turned("brass", (0.90, 0.50, 0.13), 0.22, 0.12); rose = turned("rose", (0.90, 0.36, 0.20), 0.22, 0.12); steel = turned("steel", (0.56, 0.60, 0.67), 0.2, 0.12)
    dark, *_ = base("dark", (0.10, 0.11, 0.14), 0.28); polished, *_ = base("polished", (0.60, 0.63, 0.68), 0.12); blued, *_ = base("blued", (0.02, 0.07, 0.42), 0.16)
    bridge = striped("bridge", (0.34, 0.36, 0.42), 44.0, 0.2); plate = spotted("plate", (0.030, 0.060, 0.130), 30.0); rub = ruby("ruby"); gem = ruby("gem", (0.9, 0.006, 0.03), 0.45)
    G = {k: Geo() for k in ("gold", "polished", "dark", "blued", "rub", "bridge", "plate", "gem", "brass", "steel", "rose")}
    mats = dict(gold=gold, polished=polished, dark=dark, blued=blued, rub=rub, bridge=bridge, plate=plate, gem=gem, brass=gold_soft, steel=steel, rose=rose)
    def put(k, VF, M=None): G[k].add(VF[0], VF[1], M)
    def screw(p, r, z=(0, 0, 1), ang=0.0, mat="blued"):
        """Slotted screw: two half discs with a groove between."""
        M = frame(p, z, (math.cos(ang), math.sin(ang), 0)); g = 0.13 * r
        for sg in (1, -1):
            t = np.linspace(math.asin(g / r), math.pi - math.asin(g / r), 16); o = np.stack([np.cos(t) * r, np.sin(t) * r], 1) * [1, 1]; o = o if sg > 0 else -o; put(mat, prism(o, 0, r * 0.55, r * 0.16), M)
        put(mat, lathe([(1e-3, 0), (r * 0.98, 0), (r * 0.98, r * 0.2), (1e-3, r * 0.2)], 24), M)
    def jewel(p, r):
        x, y, z = p; put("rub", lathe([(1e-3, z), (r, z), (r, z + r * 0.35), (r * 0.8, z + r * 0.55), (r * 0.3, z + r * 0.35), (1e-3, z + r * 0.3)], 28), frame((x, y, 0), (0, 0, 1)))
        put("gold", lathe([(r, z), (r * 1.45, z), (r * 1.45, z + r * 0.35), (r * 1.3, z + r * 0.5), (r * 1.02, z + r * 0.42), (r, z)], 28), frame((x, y, 0), (0, 0, 1)))
    # ---------------------------------------------------------------- case: belly, bezel, main plate
    oy, sx, sy = -0.45, 0.645, 0.735
    def outline(k=1.0, n=160, e=2.25): t = np.arange(n) / n * TAU; c, s = np.cos(t), np.sin(t); return np.stack([np.sign(c) * np.abs(c) ** (2 / e) * sx * k, oy + np.sign(s) * np.abs(s) ** (2 / e) * sy * k], 1)
    O = outline(); G["plate"].add(*prism(outline(0.99), 0.0, 0.06, 0.004))
    for k, (kk, z, r, mt) in enumerate(((1.0, 0.075, 0.030, "gold"), (0.93, 0.068, 0.010, "polished"), (1.05, 0.02, 0.022, "gold"))): o = outline(kk); put(mt, sweep(np.concatenate([o, np.full((len(o), 1), z)], 1), r, 10, closed=True))
    t = np.linspace(0, 1, 26); belly = np.stack([outline(1.03 * math.sqrt(max(1e-4, 1 - q ** 2.2)), 160) for q in t]); Vb = np.concatenate([belly, np.broadcast_to((0.02 - 0.36 * t)[:, None, None], (26, 160, 1))], -1); put("dark", (Vb.reshape(-1, 3), [gridF(26, 160, wm=True, flip=True)]))
    for q in (0.25, 0.45, 0.65, 0.82): o = outline(1.035 * math.sqrt(1 - q ** 2.2)); put("gold", sweep(np.concatenate([o, np.full((160, 1), 0.02 - 0.36 * q)], 1), 0.010, 8, closed=True))
    o1, o2 = outline(0.90, 180), outline(0.925, 180)
    for k in range(180):   # graduated ring just inside the bezel
        a0 = o1[k] if k % 5 else o1[k] * [0.975, 1] + [0, (o1[k][1] - oy) * -0.025]; put("gold", sweep([(*a0, 0.063), (*o2[k], 0.063)], 0.0030 if k % 5 else 0.005, 4))
    o = outline(1.0, 220)
    for k in range(220): put("gold", ball((*(np.array([0, oy]) + (o[k] - [0, oy]) * 1.022), 0.092), 0.0085, 8))
    for k in range(18):
        i = int((k + 0.5) / 18 * 160); o = outline(0.955)[i]
        if o[1] < 0.18: (screw((*o, 0.066), 0.021, ang=k * 1.3) if k % 2 else jewel((*o, 0.062), 0.015))
    # ---------------------------------------------------------------- wheel train
    MOD = 0.0142; wheels = []
    def wheel(name, N, pos, z, mat, n, spokes, hub, sense, phase, mod=MOD, th=0.036, rim=None):
        g = Geo(); [g.add(*x) for x in gear(N, mod, th, spokes, hub, rim, pts=8 if lo else 14)]; ob = g.obj(name, mat, body, sharp=30); ob.location = (*pos, z); w = dict(ob=ob, N=N, n=n, s=sense, ph=phase, pos=np.array(pos), z=z, r=mod * N / 2, mod=mod); wheels.append(w); return w
    def mesh_with(A, name, N, beta, mat, spokes, hub, **kw):
        b = math.radians(beta); d = A["r"] + A["mod"] * N / 2; pos = A["pos"] + d * np.array([math.cos(b), math.sin(b)]); pa = ((b - A["ph"]) * A["N"] / TAU) % 1.0; ph = b + math.pi - TAU / N * (0.5 - pa)
        return wheel(name, N, pos, kw.pop("z", A["z"]), mat, A["n"], spokes, hub, -A["s"], ph, mod=A["mod"], **kw)
    a_ = wheel("great", 48, (-0.17, -0.36), 0.085, brass, 24, 6, 0.060, 1, 0.0)
    b_ = mesh_with(a_, "third", 32, -33, rose, 4, 0.046); c_ = mesh_with(a_, "fourth", 16, 66, steel, 0, 0.05); d_ = mesh_with(a_, "drive", 24, -108, steel, 4, 0.040); e_ = mesh_with(b_, "crank", 12, -118, brass, 0, 0.04)
    f_ = mesh_with(a_, "idler", 10, 170, rose, 0, 0.035); l_ = mesh_with(a_, "left", 14, 126, brass, 0, 0.045); mesh_with(l_, "left2", 12, 40, steel, 0, 0.04); mesh_with(c_, "under", 20, 6, rose, 5, 0.036); mesh_with(d_, "rear", 12, -62, rose, 0, 0.04)
    # upper train, finer teeth, driven from the "drive" arbor (1 turn per loop) and "third" arbor (3/4 turn)
    MU = 0.0105
    d2 = wheel("drive2", 40, d_["pos"], 0.155, brass, 40, 5, 0.042, d_["s"], 0.3, mod=MU, th=0.028); g_ = mesh_with(d2, "esc", 20, 38, polished, 0, 0.05, th=0.028); h_ = mesh_with(d2, "side", 16, 118, rose, 0, 0.045, th=0.028)
    b2 = wheel("third2", 24, b_["pos"], 0.155, polished, 18, 4, 0.034, b_["s"], 0.1, mod=MU, th=0.028); i_ = mesh_with(b2, "inter", 36, 72, brass, 6, 0.036, th=0.028)
    a2 = wheel("great2", 32, a_["pos"], 0.155, rose, 16, 6, 0.040, a_["s"], 0.05, mod=MU, th=0.028); mesh_with(a2, "top", 20, 78, brass, 5, 0.034, th=0.028); mesh_with(a2, "flank", 14, 166, polished, 0, 0.042, th=0.028)
    for w in wheels:   # countersunk dots around the rims (12: maps onto itself for every turn fraction used)
        if w["N"] < 30: continue
        rf = w["r"] - 1.12 * w["mod"]; rm = rf - 1.7 * w["mod"]; th = 0.036 if w["mod"] == MOD else 0.028; g = Geo()
        for k in range(12): an = (k + 0.5) / 12 * TAU; g.add(*lathe([(0.0075, th * 0.9), (0.0062, th * 0.98), (0.0055, th * 0.92), (1e-3, th * 0.90)], 14), M=frame((rm * math.cos(an), rm * math.sin(an), 0), (0, 0, 1)))
        g.obj(w["ob"].name + "_dots", dark, w["ob"])
    for w in wheels:   # arbors, jewels and slotted caps (caps turn with the wheel: slot symmetry 1/2 turn)
        ob = w["ob"]; r = 0.017; g = Geo(); top = 0.05 if w["mod"] == MOD else 0.042
        for sg in (1, -1): tt = np.linspace(0.14, math.pi - 0.14, 14); o = np.stack([np.cos(tt), np.sin(tt)], 1) * r * 1.25 * sg; g.add(*prism(o, 0.02, top + 0.012, 0.004))
        cap = g.obj(w["ob"].name + "_cap", blued, ob); cap["k"] = 1
    # ---------------------------------------------------------------- balance, hairspring, cock
    bal = np.array([0.105, -0.075]); bz = 0.262; bw = bpy.data.objects.new("balance", None); sc.collection.objects.link(bw); bw.parent = body; bw.location = (*bal, bz)
    g = Geo(); RB = 0.225
    g.add(*lathe([(RB - 0.022, 0), (RB, 0), (RB + 0.003, 0.012), (RB, 0.026), (RB - 0.006, 0.030), (RB - 0.018, 0.030), (RB - 0.022, 0.024), (RB - 0.022, 0)], 128)); g.add(*lathe([(1e-3, 0), (0.034, 0), (0.034, 0.03), (0.022, 0.036), (1e-3, 0.036)], 32))
    for k in range(3): c, s_ = math.cos(k * TAU / 3), math.sin(k * TAU / 3); q = np.linspace(0, 1, 9); w_ = 0.011 + 0.012 * (2 * q - 1) ** 2; r = 0.02 + q * (RB - 0.03); o = np.concatenate([np.stack([r, -w_], 1), np.stack([r, w_], 1)[::-1]]); g.add(*prism(o @ np.array([[c, s_], [-s_, c]]), 0.004, 0.022, 0.004))
    g.obj("bal_gold", gold, bw); g = Geo(); g2 = Geo()
    for k in range(18):
        an = (k + 0.5) / 18 * TAU; M = frame((math.cos(an) * RB, math.sin(an) * RB, 0.014), (math.cos(an), math.sin(an), 0), (0, 0, 1)); g2.add(*lathe([(0.006, 0), (0.006, 0.012), (0.0125, 0.012), (0.0125, 0.026), (0.010, 0.029), (1e-3, 0.029)], 16), M=M)
    for k in range(3): an = (k + 0.5) / 3 * TAU; g.add(*ball((math.cos(an) * (RB - 0.011), math.sin(an) * (RB - 0.011), 0.032), 0.013, 18, 0.7))
    g.add(*lathe([(0.012, 0.036), (0.024, 0.036), (0.022, 0.05), (0.012, 0.056), (1e-3, 0.056)], 24)); g.obj("bal_ruby", rub, bw); g2.obj("bal_screws", polished, bw)
    NS = 420; hs = Geo(); hs.add(np.zeros((NS * 6, 3)), [gridF(NS, 6, wm=True)]); hair = hs.obj("hairspring", blued, body, sharp=0)
    def hairspring(th):
        q = np.linspace(0, 1, NS); a = q * 6.5 * TAU + 0.6 + th * (1 - q) ** 1.1; r = 0.026 + 0.128 * q + 0.006 * np.sin(a - th) * math.sin(th) * q * (1 - q); P = np.stack([bal[0] + r * np.cos(a), bal[1] + r * np.sin(a), np.full(NS, bz + 0.052)], 1); V, _ = sweep(P, 0.0032, 6, flat=2.2); hair.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); hair.data.update()
    # balance cock: a curved arm over the pivot
    q = np.linspace(0, 1, 26); cen = np.stack([bal[0] + 0.36 * (1 - q) ** 1.0 + 0.05 * np.sin(q * math.pi), bal[1] + 0.27 * (1 - q) ** 1.6], 1); tn = np.gradient(cen, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; nn = np.stack([tn[:, 1], -tn[:, 0]], 1); wd = (0.070 * (1 - q) + 0.036)[:, None]
    ca = np.linspace(0, math.pi, 14)[1:-1]; e0 = nn[-1]; t0 = tn[-1]; tip = np.array([cen[-1] + (e0 * math.cos(x) + t0 * math.sin(x)) * wd[-1] for x in ca]); o = np.concatenate([cen + nn * wd, tip, (cen - nn * wd)[::-1]]); put("bridge", prism(o, bz + 0.072, bz + 0.100, 0.007)); jewel((*bal, bz + 0.100), 0.019); screw((bal[0] + 0.300, bal[1] + 0.175, bz + 0.100), 0.024, ang=0.5); put("bridge", lathe([(1e-3, 0.05), (0.055, 0.05), (0.055, bz + 0.074), (1e-3, bz + 0.074)], 32), frame((bal[0] + 0.33, bal[1] + 0.215, 0), (0, 0, 1)))
    # train bridges: skeleton arms from the rim to the pivots
    def arm(p, q, z, ra=0.032, rb=0.040, scr=True):
        put("bridge", prism(stadium(p, q, ra, rb), z, z + 0.022, 0.006)); jewel((p[0], p[1], z + 0.022), 0.015)
        if scr: screw((q[0], q[1], z + 0.022), 0.022, ang=p[0] * 7); put("bridge", lathe([(1e-3, 0.05), (rb * 0.8, 0.05), (rb * 0.8, z + 0.002), (1e-3, z + 0.002)], 24), frame((q[0], q[1], 0), (0, 0, 1)))
    arm(d2["pos"], (-0.50, -0.70), 0.215); arm(b2["pos"], (0.555, -0.66), 0.215); arm(i_["pos"], (0.585, -0.36), 0.215); arm(a_["pos"], (-0.565, -0.16), 0.215, 0.030, 0.038); arm(g_["pos"], (0.03, -1.08), 0.215, 0.028, 0.036)
    # ---------------------------------------------------------------- slider-crank at the rear and valve plungers along both flanks
    cy = np.array([0.435, -0.965]); cdir = cy - e_["pos"]; cdir /= np.linalg.norm(cdir); crk = 0.034; rodL = 0.15
    crank = Geo(); crank.add(*lathe([(1e-3, 0), (0.052, 0), (0.052, 0.014), (0.048, 0.018), (1e-3, 0.018)], 40)); crank = crank.obj("crank_disc", gold_soft, body); crank.location = (*e_["pos"], 0.128)
    pin = Geo(); pin.add(*lathe([(1e-3, 0.018), (0.012, 0.018), (0.012, 0.046), (1e-3, 0.046)], 20), M=frame((crk, 0, 0), (0, 0, 1))); pin.obj("pin", polished, crank)
    rod = Geo(); rod.add(*prism(stadium((0, 0), (rodL, 0), 0.020, 0.015), 0.150, 0.166, 0.004)); rod = rod.obj("rod", polished, body); pis = Geo(); pis.add(*lathe([(1e-3, 0), (0.030, 0), (0.032, 0.006), (0.032, 0.05), (1e-3, 0.05)], 28), M=frame((0, 0, 0.158), (1, 0, 0), (0, 0, 1))); pis = pis.obj("piston", rose, body)
    plungers = []
    for s in (1, -1):
        for k in range(6):
            y = 0.02 - 0.165 * k; x = s * (0.585 * (1 - abs((y - oy) / sy) ** 2.25) ** (1 / 2.25)) * 0.985
            if s > 0 and (k == 0 or abs(y + 0.36) < 0.09 or abs(y + 0.66) < 0.07): continue
            if s < 0 and (abs(y + 0.30) < 0.06 or abs(y + 0.70) < 0.07): continue
            put("brass", lathe([(0.020, 0.05), (0.034, 0.05), (0.034, 0.13), (0.030, 0.136), (0.020, 0.136), (0.020, 0.05)], 28), frame((x, y, 0), (0, 0, 1))); sp = np.linspace(0, 1, 90)
            put("polished", sweep(np.stack([x + 0.026 * np.cos(sp * 5 * TAU), y + 0.026 * np.sin(sp * 5 * TAU), 0.136 + 0.05 * sp], 1), 0.0042, 6)); g = Geo(); g.add(*lathe([(1e-3, 0), (0.014, 0), (0.014, 0.10), (0.030, 0.102), (0.031, 0.112), (0.024, 0.120), (1e-3, 0.124)], 24)); p = g.obj("plunger", polished, body); p.location = (x, y, 0.10); g = Geo(); g.add(*ball((0, 0, 0.122), 0.015, 16, 0.6)); r = g.obj("plj", rub, p, sharp=0); plungers.append((p, k / 6 + (0.5 if s > 0 else 0)))
    # ---------------------------------------------------------------- wing cases
    curves, dots = ely_curves(); res = 1024 if lo else 3072
    def ecol(U, V):
        v = 1 - np.abs(V); v = V; teal = np.array([0.000, 0.215, 0.245]); lapis = np.array([0.004, 0.030, 0.36]); em = np.array([0.0, 0.36, 0.20]); m = np.zeros(U.shape); mm = np.zeros(U.shape)
        for i, (du, dv, r) in enumerate(dots):
            d = np.hypot((U - du) * EL, (V - dv) * EWID); (m if i % 2 == 0 else mm)[...] = np.maximum(m if i % 2 == 0 else mm, 1 - ss(r * 0.96, r * 1.02, d))
        c = teal * (0.55 + 0.75 * ss(0, 0.9, V))[..., None] + 0 * U[..., None]; c = c * (1 - 0.35 * U[..., None]); c = c * (1 - m[..., None]) + lapis * m[..., None]; return c * (1 - mm[..., None]) + em * mm[..., None]
    def egui(U, V):
        x = U * EL; y = V * EWID; a = np.abs(np.sin(math.pi * 44 * (y + 0.010 * np.sin(TAU * x * 11)))); b = np.abs(np.sin(math.pi * 44 * (y - 0.010 * np.sin(TAU * x * 11)))); return 0.6 * np.minimum(a, b) + 0.4 * np.maximum(a, b)
    ena = enamel("enamel", ecol, egui, res); inner = turned("inner", (0.80, 0.50, 0.20), 0.35, 0.1); wingcase = {}
    for s in (1, -1):
        piv = np.array([s * 0.31, 0.22, 0.34]); root = bpy.data.objects.new(f"case{s}", None); sc.collection.objects.link(root); root.parent = body; loc = lambda P: P - piv
        nu, nv = (120, 70) if lo else (260, 150); u = 1 - (1 - np.linspace(0, 1, nu)) ** 1.35; Ug, Vg = np.meshgrid(u, np.linspace(0, 1, nv), indexing="ij"); uv = np.stack([Ug, Vg], -1)
        g = Geo(); g.add(loc(elytron(Ug, Vg, s)), [gridF(nu, nv, flip=s > 0)], uv=uv); g.obj(f"enamel{s}", ena, root, sharp=0, uv=True); g = Geo(); g.add(loc(elytron(Ug, Vg, s, -0.022)), [gridF(nu, nv, flip=s < 0)]); g.obj(f"inner{s}", inner, root, sharp=0)
        g = Geo(); e = np.linspace(0, 1, 160); eu = 1 - (1 - e) ** 1.35; edge = np.concatenate([elytron(np.zeros(60), np.linspace(1, 0, 60), s)[:-1], elytron(eu, 0 * eu, s), elytron(eu[::-1], 0 * eu + 1, s)[1:]]); g.add(*sweep(loc(edge), 0.0165, 10, closed=True, up=(0.05, 0.1, 1)))
        def on(c, r, flat=0.75, lift=0.002):
            P = elytron(c[:, 0], c[:, 1], s, lift); Q = elytron(c[:, 0], c[:, 1], s, lift + 0.01); up = Q - P; g.add(*sweep(loc(P), r, 8, up=up / np.linalg.norm(up, axis=1)[:, None], flat=flat))
        tap = lambda n, r: r * (0.45 + 0.55 * np.sin(np.linspace(0.12, math.pi - 0.12, n)) ** 0.6)
        for c, r in curves: on(c, tap(len(c), r))
        e = np.linspace(0.012, 0.965, 150); on(np.stack([e, 0.075 + 0 * e], 1), 0.0055); e = np.linspace(0.012, 0.93, 150); on(np.stack([e, 0.93 + 0 * e], 1), 0.0055)
        for vv, e1 in ((0.040, 0.965), (0.965, 0.93)):   # granulation
            for uu in np.arange(0.012, e1, 0.0125): p = elytron(uu, vv, s, 0.004); g.add(*ball(loc(p), 0.0078, 8 if lo else 10))
        g.obj(f"filigree{s}", gold, root, sharp=0); g = Geo()
        for (du, dv, r) in dots: p = elytron(du, dv, s, 0.004); n = elytron(du, dv, s, 0.02) - p; g.add(*ball((0, 0, 0), 0.021 if r > 0.1 else 0.014, 20, 0.75), M=frame(loc(p), n))
        g.obj(f"cabochon{s}", gem, root, sharp=0); wingcase[s] = (root, piv)
    # ---------------------------------------------------------------- neck shield, head, antennae
    nu, nv = (60, 120) if lo else (130, 260); Ug, Vg = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
    def pcol(U, V):
        x = np.abs(V * 2 - 1); d = np.hypot((U - 0.48) * 0.52, x * 1.2); c = np.array([0.003, 0.028, 0.34]) * (0.6 + 0.7 * (1 - x))[..., None]; m = 1 - ss(0.23, 0.235, d); m2 = 1 - ss(0.10, 0.103, np.hypot((U - 0.50) * 0.52, (x - 0.52) * 1.2)); c = c * (1 - m[..., None]) + np.array([0.0, 0.23, 0.25]) * m[..., None]; return c * (1 - m2[..., None]) + np.array([0, 0.36, 0.2]) * m2[..., None]
    def pgui(U, V): x = (V * 2 - 1) * 1.2; y = (U - 0.48) * 0.52; r = np.hypot(x, y); a = np.arctan2(y, x); return np.abs(np.sin(a * 48 + 3.0 * np.sin(r * 42)))
    g = Geo(); g.add(pronotum(Ug, Vg), [gridF(nu, nv, flip=True)], uv=np.stack([Ug, Vg * 0.5 + 0.5], -1)); g.obj("shield", enamel("shield", pcol, pgui, res // 2), body, sharp=0, uv=True)
    def onp(c, r):
        P = pronotum(c[:, 0], c[:, 1], 0.002); U_ = pronotum(c[:, 0], c[:, 1], 0.02) - P; put("gold", sweep(P, r, 8, up=U_ / np.linalg.norm(U_, axis=1)[:, None], flat=0.8))
    e = np.linspace(-1, 1, 160); edge = np.concatenate([pronotum(0 * e, e), pronotum(np.linspace(0, 1, 40), 0 * np.linspace(0, 1, 40) + 1)[1:], pronotum(0 * e + 1, e[::-1])[1:], pronotum(np.linspace(1, 0, 40), 0 * np.linspace(0, 1, 40) - 1)[1:-1]]); put("gold", sweep(edge, 0.020, 10, closed=True))
    tt = np.linspace(0, TAU, 120)
    for rr, w in ((0.23, 0.010), (0.105, 0.012)): onp(np.stack([0.48 + rr * np.sin(tt) / 0.52, rr * np.cos(tt) / 1.2], 1), w)
    for s in (1, -1):
        for c0, r0, tn_, st in (((0.50, 0.52), 0.10, 1.6, math.pi), ((0.42, 0.80), 0.085, 1.4, math.pi)): c = spiral((0, 0), r0, tn_, st, -1); onp(np.stack([c0[0] + c[:, 1] / 0.52, s * (c0[1] + c[:, 0] / 1.2)], 1), 0.0085); p = pronotum(c0[0], s * c0[1], 0.004); n = pronotum(c0[0], s * c0[1], 0.03) - p; put("gem", ball((0, 0, 0), 0.017, 18, 0.75), frame(p, n))
    p = pronotum(0.48, 0.0, 0.0); n = pronotum(0.48, 0, 0.03) - p; put("gem", ball((0, 0, 0), 0.088, 48, 0.62), frame(p, n)); 
    for k in range(20): an = k / 20 * TAU; q = pronotum(0.48 + 0.128 * math.sin(an) / 0.52, 0.128 * math.cos(an) / 1.2, 0.004); put("gold", ball(q, 0.0105, 10))
    # under-collar joining the case and the shield
    put("plate", lathe([(1e-3, -0.35), (0.40, -0.33), (0.60, -0.12), (0.62, 0.10), (0.50, 0.24), (1e-3, 0.26)], 64), frame((0, 0.44, 0), (0, 0, 1)) @ np.diag([1, 0.62, 1, 1]))
    # rear wall of the shield: an engraved gold face with a rail and rubies
    q = np.linspace(0.02, 1, 14); e = np.linspace(-1, 1, 121); R0 = pronotum(0 * e, e, -0.004); c0 = np.array([0, PY0 + 0.03, 0.10]); wall = c0 + (R0 - c0) * q[:, None, None]; wall[..., 1] += 0.02 * (1 - q[:, None] ** 4)
    G["rose"].add(wall.reshape(-1, 3), [gridF(14, 121)]); put("gold", sweep(c0 + (R0 - c0) * 0.86 + [0, -0.012, 0], 0.011, 8)); put("gold", sweep(c0 + (R0 - c0) * 0.55 + [0, -0.004, 0], 0.007, 8))
    for k in range(9): p = (c0 + (pronotum(0.0, -0.80 + 0.2 * k) - c0) * 0.71); put("gem" if k % 2 == 0 else "gold", ball((0, 0, 0), 0.022, 16, 0.7), frame(p + [0, -0.012, 0], (0, -1, 0)))
    head = bpy.data.objects.new("head", None); sc.collection.objects.link(head); head.parent = body; head.location = (0, 0.80, 0.10); H = {k: Geo() for k in ("gold", "enam", "gem", "dark")}
    # head: a toothed shovel, slightly domed
    a = np.linspace(-1.05 * math.pi / 2, 1.05 * math.pi / 2, 121); teeth = 0.035 * np.abs(np.sin(a * 3.5)) ** 0.6; r_ = 0.30 + teeth * (np.abs(a) < 1.35); ol = np.stack([np.sin(a) * r_ * 1.12, np.cos(a) * r_ * 0.92], 1)
    q = np.linspace(0, 1, 18); dome = np.stack([np.concatenate([ol * k, np.full((121, 1), 0.13 * math.sqrt(max(0, 1 - k ** 2.4)))], 1) for k in q]); H["enam"].add(dome.reshape(-1, 3), [gridF(18, 121)], uv=np.stack([np.repeat(q[:, None], 121, 1), np.repeat(np.linspace(0, 1, 121)[None], 18, 0)], -1)); H["dark"].add((dome * [1, 1, -0.7]).reshape(-1, 3), [gridF(18, 121, flip=True)])
    H["gold"].add(*sweep(np.concatenate([ol, np.full((121, 1), 0.0)], 1), 0.014, 10)); k = 0.62; H["gold"].add(*sweep(np.concatenate([ol * k, np.full((121, 1), 0.13 * math.sqrt(1 - k ** 2.4) + 0.002)], 1), 0.007, 8)); H["gold"].add(*sweep([(0, 0.02, 0.135), (0, 0.12, 0.128), (0, 0.20, 0.10), (0, 0.27, 0.05)], [0.022, 0.018, 0.014, 0.006], 10))
    for s in (1, -1): H["gem"].add(*ball((s * 0.225, 0.045, 0.085), 0.060, 32, 0.9)); H["gold"].add(*sweep(np.stack([s * 0.225 + 0.062 * np.cos(tt[:-1]), 0.045 + 0.062 * np.sin(tt[:-1]), np.full(119, 0.075)], 1), 0.011, 8, closed=True))
    H["gold"].obj("h_gold", gold, head); H["gem"].obj("h_gem", gem, head, sharp=0); H["dark"].obj("h_dark", dark, head)
    H["enam"].obj("h_enam", enamel("headen", lambda U, V: np.array([0.0, 0.20, 0.23]) * (1.1 - 0.5 * U)[..., None], lambda U, V: np.abs(np.sin(V * 60 * math.pi / 2 + 2 * np.sin(U * 18))), 512), head, sharp=0, uv=True)
    ants = []
    for s in (1, -1):
        ro = bpy.data.objects.new("ant", None); sc.collection.objects.link(ro); ro.parent = head; ro.location = (s * 0.15, 0.17, 0.06); g = Geo(); P = np.array([(0, 0, 0), (0.07, 0.10, 0.05), (0.16, 0.19, 0.09), (0.25, 0.25, 0.10)]) * [s, 1, 1]; g.add(*sweep(np.array([np.array([np.interp(x, np.linspace(0, 1, 4), P[:, i]) for i in range(3)]) for x in np.linspace(0, 1, 20)]), 0.0095 + 0.004 * np.abs(np.sin(np.linspace(0, 7 * math.pi, 20))), 10)); g.obj("ant_g", gold, ro)
        leaves = []
        for k in range(4): l = bpy.data.objects.new("leaf", None); sc.collection.objects.link(l); l.parent = ro; l.location = P[-1]; g = Geo(); t_ = np.linspace(0, 1, 16); g.add(*sweep(np.stack([s * (0.02 + 0.13 * t_), 0.03 * np.sin(t_ * 2) , 0.0 * t_], 1), 0.018 * np.sin(np.linspace(0.35, math.pi - 0.2, 16)) ** 0.7, 12, flat=0.45)); g.obj("leaf_g", rose, l, sharp=0); leaves.append(l)
        ants.append((ro, leaves, s))
    # ---------------------------------------------------------------- legs: hip ball, femur, tibia with spines, beaded tarsus with claws; each rigid piece along +x
    legen, *_ = base("legen", (0.004, 0.10, 0.13), 0.26, coat=1.0)
    def seg(kind, k):
        g = Geo(); e = Geo(); r = Geo(); d = Geo()
        if kind == "femur": Lh = 0.50; q = np.linspace(0, 1, 30); e.add(*sweep(np.stack([q * Lh, 0 * q, 0 * q], 1), 0.030 + 0.050 * np.sin(q * math.pi) ** 0.8, 20)); [g.add(*sweep(np.stack([np.full(24, x * Lh), np.cos(np.arange(24) / 24 * TAU) * (0.032 + 0.05 * math.sin(x * math.pi) ** 0.8), np.sin(np.arange(24) / 24 * TAU) * (0.032 + 0.05 * math.sin(x * math.pi) ** 0.8)], 1), 0.008, 6, closed=True, up=(1, 0, 0))) for x in (0.08, 0.16, 0.5, 0.84, 0.92)]; r.add(*ball((0, 0, 0), 0.046, 20)); g.add(*ball((Lh, 0, 0), 0.043, 24)); r.add(*ball((Lh, 0, 0.034), 0.019, 14, 0.8))
        elif kind == "tibia":
            Lh = 0.46; q = np.linspace(0, 1, 30); wide = 0.062 if k == 0 else 0.040; d.add(*sweep(np.stack([q * Lh, 0 * q, 0 * q], 1), 0.022 + (wide - 0.022) * q ** 1.4, 16, flat=0.55)); g.add(*sweep(np.stack([q * Lh, 0 * q, 0.55 * (0.022 + (wide - 0.022) * q ** 1.4)], 1), 0.008, 8))
            for i in range(4 if k == 0 else 7):
                x = 0.38 + 0.6 * i / (3 if k == 0 else 6); L_ = 0.075 if k == 0 else 0.045
                for sd in ((1,) if k == 0 else (1, -1)): y0 = sd * wide * 0.7 * x ** 0.5; g.add(*sweep([(x * Lh, y0 * 0.6, 0), (x * Lh + 0.02, y0 + sd * L_ * 0.6, 0), (x * Lh + 0.045, y0 + sd * L_, 0)], [0.016 if k == 0 else 0.009, 0.010 if k == 0 else 0.006, 0.0015], 8))
            g.add(*ball((Lh, 0, 0), 0.030, 20))
        else:
            Lh = 0.36
            for i in range(5): x = i * 0.066; q = np.linspace(0, 1, 12); (g if i % 2 else d).add(*sweep(np.stack([x + q * 0.064, 0 * q, 0 * q], 1), (0.009 + 0.013 * q ** 1.5 * (q < 0.98)) * (1 - 0.06 * i), 12))
            for sd in (1, -1): q = np.linspace(0, 1, 14); g.add(*sweep(np.stack([0.325 + 0.055 * np.sin(q * 1.7), sd * (0.006 + 0.035 * q), -0.045 * q ** 2], 1), 0.010 * (1 - 0.9 * q), 8))
        ro = bpy.data.objects.new(kind, None); sc.collection.objects.link(ro); ro.parent = body
        for gg, mt in ((g, gold), (e, legen), (r, rub), (d, dark)):
            if gg.n: gg.obj(kind, mt, ro, sharp=45)
        return ro, Lh
    legs = []
    for s in (1, -1):
        for k, (y, yaw) in enumerate(((0.52, 48), (-0.02, -6), (-0.52, -48))): legs.append(dict(s=s, k=k, hip=np.array([s * 0.50, y, -0.04]), yaw=yaw, parts=[seg(p, k) for p in ("femur", "tibia", "tarsus")])); 
    for k, g in G.items():
        if g.n: g.obj("case_" + k, mats[k], body, sharp=35)
    # ---------------------------------------------------------------- glass wings
    gm, N, L = kit._new_mat("stained"); gm.cycles.emission_sampling = "NONE"; N.remove(N["Principled BSDF"]); at = N.new("ShaderNodeAttribute"); at.attribute_name = "col"; tl = N.new("ShaderNodeBsdfTranslucent"); tr = N.new("ShaderNodeBsdfTransparent"); gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.10; em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 0.22
    for n in (tl, tr, em): L.new(at.outputs["Color"], n.inputs["Color"])
    tcx = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 11; L.new(tcx.outputs["Object"], nz.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.02; bp.inputs["Strength"].default_value = 0.35; L.new(nz.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], gl.inputs["Normal"])
    m1 = N.new("ShaderNodeMixShader"); m1.inputs[0].default_value = 0.42; L.new(tl.outputs[0], m1.inputs[1]); L.new(tr.outputs[0], m1.inputs[2]); ad = N.new("ShaderNodeAddShader"); L.new(m1.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.5; L.new(bp.outputs[0], fr.inputs["Normal"]); m2 = N.new("ShaderNodeMixShader"); fm = math_node(N, L, "MULTIPLY", fr.outputs[0], 0.20); L.new(fm, m2.inputs[0]); L.new(ad.outputs[0], m2.inputs[1]); L.new(gl.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], N["Material Output"].inputs["Surface"])
    wings = [Wing(s, gm, gold, body, lo) for s in (1, -1)]
    # ---------------------------------------------------------------- dark velvet space with gold bokeh (camera rays only), reflections from a soft studio sky
    ELEV = 54.0; view = Matrix.Rotation(math.radians(90 - ELEV), 4, "X"); back = -(view @ Vector((0, 0, 1)))
    def emis(name, build_):
        m, N, L = kit._new_mat(name); m.cycles.emission_sampling = "NONE"; N.remove(N["Principled BSDF"]); e = N.new("ShaderNodeEmission"); tc = N.new("ShaderNodeTexCoord"); build_(N, L, tc, e, N["Material Output"].inputs["Surface"]); return m
    def velvet(N, L, tc, e, out):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-0.42, -0.60, 0); mp.inputs["Scale"].default_value = (1.0, 1.0, 1); L.new(tc.outputs["UV"], mp.inputs[0]); g = N.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; mp2 = N.new("ShaderNodeVectorMath"); mp2.operation = "SCALE"; mp2.inputs["Scale"].default_value = 1.75; L.new(mp.outputs[0], mp2.inputs[0]); L.new(mp2.outputs[0], g.inputs[0])
        cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; el[0].color = (0.0035, 0.0012, 0.0045, 1); el[1].color = (0.150, 0.022, 0.050, 1); x = el.new(0.45); x.color = (0.030, 0.005, 0.020, 1); L.new(g.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], e.inputs[0]); L.new(e.outputs[0], out)
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 1.5; nz.inputs["Distortion"].default_value = 0.8; m3 = N.new("ShaderNodeMapping"); m3.inputs["Rotation"].default_value = (0, 0, 0.6); m3.inputs["Scale"].default_value = (2.6, 0.55, 1); L.new(tc.outputs["UV"], m3.inputs[0]); L.new(m3.outputs[0], nz.inputs["Vector"]); r2 = N.new("ShaderNodeMapRange"); r2.interpolation_type = "SMOOTHSTEP"; r2.inputs["From Min"].default_value = 0.32; r2.inputs["From Max"].default_value = 0.70; r2.inputs["To Min"].default_value = 0.35; r2.inputs["To Max"].default_value = 1.7; L.new(nz.outputs[0], r2.inputs["Value"]); L.new(r2.outputs[0], e.inputs["Strength"])
    bpy.ops.mesh.primitive_plane_add(size=1); bg = bpy.context.object; bg.matrix_world = Matrix.Translation(back * 7) @ view @ Matrix.Diagonal((13, 7.4, 1, 1)); bg.data.materials.append(emis("velvet", velvet))
    def disc(N, L, tc, e, out):
        g = N.new("ShaderNodeVectorMath"); g.operation = "LENGTH"; L.new(tc.outputs["Object"], g.inputs[0]); cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; el[0].color = (0.55, 0.55, 0.55, 1); el[1].position = 1.0; el[1].color = (0, 0, 0, 1)
        for p, v in ((0.45, 0.60), (0.78, 0.85), (0.86, 0.80)): x = el.new(p); x.color = (v, v, v, 1)
        L.new(g.outputs["Value"], cr.inputs[0]); oi = N.new("ShaderNodeObjectInfo"); L.new(oi.outputs["Color"], e.inputs[0]); L.new(cr.outputs[0], e.inputs[1]); t_ = N.new("ShaderNodeBsdfTransparent"); a_ = N.new("ShaderNodeAddShader"); L.new(t_.outputs[0], a_.inputs[0]); L.new(e.outputs[0], a_.inputs[1]); L.new(a_.outputs[0], out)
    dm = emis("bokeh", disc); g = Geo(); a = np.arange(48) / 48 * TAU; g.add(np.concatenate([np.stack([np.cos(a), np.sin(a), 0 * a], 1)]), [np.arange(48)[None]]); d0 = g.obj("bk", dm, None, sharp=0); dme = d0.data; bpy.data.objects.remove(d0); rng = np.random.default_rng(12); bokeh = []
    for i in range(46):
        x, y = rng.uniform(-4.4, 4.4), rng.normal() * 1.5 - 0.35 * (i % 3); dz = rng.uniform(4.2, 6.4); r = 0.05 + 0.15 * rng.random() ** 2 ; o = bpy.data.objects.new("bk", dme); sc.collection.objects.link(o); wm = rng.random(); v = 0.012 + 0.09 * rng.random() ** 3 * (0.5 + 0.5 * min(1, abs(x) / 2.5)); o.color = (v * 1.0, v * (0.42 + 0.22 * wm), v * (0.08 + 0.14 * wm), 1); o.scale = (r, r, r); bokeh.append((o, x, y, dz, rng.random(), r))
    for o in [bg] + [b[0] for b in bokeh]: o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False
    key = kit.area("key", (-2.6, -2.2, 4.6), (0, -0.1, 0), 1.3, 220.0, (1.0, 0.86, 0.68)); key.data.shape = "RECTANGLE"; key.data.size_y = 3.4; soften(key, 0.8); strip = kit.area("strip", (0.9, 1.6, 4.0), (0, -0.2, 0), 3.8, 120.0, (0.92, 0.96, 1.0)); strip.data.shape = "RECTANGLE"; strip.data.size_y = 1.1; soften(strip, 0.8)
    kit.area("rim", (4.2, 2.2, 1.0), (0, 0, 0), 1.8, 230.0, (0.35, 0.72, 1.0)); kit.area("rimL", (-4.2, 1.8, 0.4), (0, 0, 0), 1.6, 170.0, (1.0, 0.50, 0.22)); under = kit.area("under", (0, 0.6, -3.2), (0, -0.2, 0), 3.6, 200.0, (1.0, 0.86, 0.72)); under.visible_camera = False
    w = kit.gradient_world(top=(0.75, 0.80, 0.95), horizon=(0.012, 0.010, 0.018), bottom=(0.22, 0.08, 0.035), strength=0.45); w.cycles_visibility.camera = False
    sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 10; sc.cycles.transmission_bounces = 3

    # ================================================================ motion
    def cases(t):
        """Wing-case opening: slow release, swing, overshoot; closes with a small rebound."""
        o = cub(0.04, 0.37, t) * (1 - cub(0.635, 0.962, t)); return o + 0.045 * bump(t, 0.375, 0.04) - 0.025 * bump(t, 0.45, 0.035) - 0.015 * bump(t, 0.04, 0.025) + 0.022 * bump(t, 0.972, 0.012)
    def spread(t): return cub(0.17, 0.44, t) * (1 - cub(0.565, 0.815, t))
    def beat(t, d=0.0): t = t - d; en = sst(0.30, 0.46, t) * (1 - sst(0.56, 0.72, t)); return 0.10 * spread(t) + en * (0.36 * math.sin(TAU * 5 * t) + 0.05 * math.sin(TAU * 10 * t + 0.8))
    NT = 10
    def clock(t): return t - 0.55 / (TAU * NT) * math.sin(TAU * NT * t)
    def update(t, cam):
        c = cases(t); o = spread(t); f = beat(t); fly = sst(0.26, 0.46, t) * (1 - sst(0.60, 0.86, t)); lift = -beat(t, 0.02) * 0.09
        yaw = 7.0 * math.sin(TAU * t) + 2.5 * math.sin(TAU * 2 * t + 1); pitch = 7 + 7 * fly + 2.2 * math.sin(TAU * t + 2) + 5 * lift; roll = 5.0 * math.sin(TAU * t + 0.9)
        body.matrix_world = Matrix.Translation((0.03 * math.sin(TAU * t + 0.4), -0.05 * fly + 0.12, 0.035 * math.sin(TAU * t - 0.7) + 0.10 * fly - 0.05 * bump(t, 0.12, 0.06) + lift)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Scale(0.91, 4)
        for s, (root, piv) in wingcase.items():
            flut = 1.6 * f * fly; cc = c + (0.012 * math.sin(TAU * 3 * t + s) * o)
            root.matrix_basis = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-s * (16 * cc + 3 * flut)), 4, "Y") @ Matrix.Rotation(math.radians(s * 118 * cc), 4, "Z") @ Matrix.Rotation(math.radians(-14 * math.sin(min(1, max(0, c)) * math.pi) - 6 * cc), 4, "X") @ Matrix.Rotation(math.radians(-s * 40 * cc), 4, "Y")
        for w in wings: w.pose(min(1.0, o), f, beat(t, 0.022))
        q = clock(t)
        for w in wheels: w["ob"].rotation_euler = (0, 0, w["ph"] + w["s"] * TAU * w["n"] / w["N"] * q)
        th = 1.9 * math.sin(TAU * (NT / 2) * t); bw.rotation_euler = (0, 0, th); hairspring(th)
        ea = e_["s"] * TAU * 2 * q; crank.rotation_euler = (0, 0, ea); p = e_["pos"] + crk * np.array([math.cos(ea), math.sin(ea)]); rel = p - e_["pos"]; al = rel @ cdir; pe = rel - al * cdir; x = al + math.sqrt(rodL ** 2 - pe @ pe); q_ = e_["pos"] + cdir * x
        rod.location = (*p, 0); rod.rotation_euler = (0, 0, math.atan2(q_[1] - p[1], q_[0] - p[0])); pis.location = (*q_, 0); pis.rotation_euler = (0, 0, math.atan2(cdir[1], cdir[0]))
        for pl, ph in plungers: y = math.sin(TAU * (4 * t - ph)); pl.location[2] = 0.090 + 0.028 * (0.5 + 0.5 * y) ** 1.6 * 2
        head.rotation_euler = (math.radians(-6 + 5 * math.sin(TAU * t + 0.3) - 6 * fly + 3 * bump(t, 0.10, 0.05)), 0, math.radians(6 * math.sin(TAU * 2 * t + 0.5)))
        for ro, leaves, s in ants:
            ro.rotation_euler = (math.radians(9 * math.sin(TAU * 3 * t + s * 0.7) + 14 * fly), 0, s * math.radians(-8 + 10 * math.sin(TAU * 2 * t + s) + 18 * fly))
            for k, l in enumerate(leaves): l.rotation_euler = (0, 0, s * math.radians((k - 0.5) * (9 + 15 * fly + 4 * math.sin(TAU * 2 * t + 1)) + 28))
        for g in legs:
            s, k = g["s"], g["k"]; d = 0.03 * k + (0.02 if s > 0 else 0); fl = sst(0.26 + d, 0.48 + d, t) * (1 - sst(0.60 + d, 0.88 + d, t)); w1 = math.sin(TAU * (2 * t - d * 4)); w2 = math.sin(TAU * (2 * t - d * 4 - 0.12)); w3 = math.sin(TAU * (2 * t - d * 4 - 0.24)); jig = -beat(t, 0.03)
            yw = math.radians(g["yaw"] * (1 + 0.10 * fl) + 4 * w1 + (6, -10, -16)[k] * fl); a1 = math.radians(24 - 12 * fl + 5 * w1 + 8 * jig); a2 = a1 + math.radians(-62 + 26 * fl + 9 * w2 + 14 * jig); a3 = a2 + math.radians(-6 - 24 * fl + 10 * w3 + 18 * jig); pos = Vector(g["hip"])
            for (ro, Lh), a in zip(g["parts"], (a1, a2, a3)):
                yy = yw + (0 if ro is g["parts"][0][0] else math.radians((16, -12, -22)[k])); dr = Vector((math.cos(yy) * math.cos(a) * s, math.sin(yy) * math.cos(a), math.sin(a))); zx = Vector((0, 0, 1)); yv = zx.cross(dr).normalized() * (1); zv = dr.cross(yv)
                ro.matrix_basis = Matrix.Translation(pos) @ Matrix((dr, yv, zv)).transposed().to_4x4(); pos = pos + dr * Lh
        for ob, x, y, dz, ph, r in bokeh: ob.matrix_world = Matrix.Translation(back * dz) @ view @ Matrix.Translation((x + 0.10 * math.sin(TAU * (t + ph)), y + 0.12 * math.cos(TAU * (t + ph)), 0)) @ Matrix.Scale(r * (1 + 0.05 * math.sin(TAU * (t + 2 * ph))), 4)
    return dict(centre=(0, 0, 0), H=3.20, lens=85, fstop=5.0, elev=ELEV, fill=1.0, exposure=0.0, samples=12, own_bounces=True, focus=(0, -0.35, 0.28), start=0, update=update)
