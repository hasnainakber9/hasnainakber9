"""A liquid-chrome octopus writhing in a colour studio.

The animal is modelled once, as one smooth SDF in a rest pose: head, mantle, web and eight straight arms lying flat like a
star. Every frame that single skin is carried by the arms' current centre lines (each point rides its arm's frame, web points
blend the two neighbours, head and mantle ride the body), so there is never a joint in the metal. Arm centre lines are planar
log spirals whose tightness is a wave running from root to tip once per loop; thickness shrinks in proportion to the length left,
which is what makes the curls look grown rather than bent. Suckers are separate cups set in two alternating rows.
Droplets bud from the mantle, orbit once and sink back in. The studio is a light map drawn in numpy: only the metal sees it."""
import math
import numpy as np
import bpy
import kit
from mathutils import Matrix

META = dict(
    title="Liquid chrome octopus floating and curling its spiral tentacles with mercury droplets, seamless loop, 3D render",
    keywords="octopus, chrome, liquid metal, surreal, seamless loop, animation, 3d render, tentacles, mercury, iridescent, metallic, "
             "spiral, creature, abstract, hypnotic, futuristic, reflection, silver, suckers, cephalopod, floating, writhing, magenta, "
             "cyan, neon colours, looping, motion background, digital art, cgi, sci-fi, alien, fantasy, amber eyes, droplets, fluid, "
             "glossy, shiny, sea creature, modern art, sculpture, dark background, psychedelic, weird, bizarre, visual",
)
TAU = 2 * math.pi
FILM = 0.45                     # strength of the oil-film colours
UMAX, UR = 3.55, 0.50           # rest arm: tip, and where it starts to move on its own
SLEN = 6.0                      # real length of an arm beyond UR
NS = 420                        # samples along an arm
ss = kit.smoothstep

def _norm(a): return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)

# ---------------------------------------------------------------------- rest shape
def rest_radius(x): return np.interp(x, [0.0, 0.5, 1.3, UMAX], [0.35, 0.33, 0.27, 0.16])
def real_radius(s):             # s = distance along the arm from UR
    return 0.017 + 0.300 * np.clip(1 - s / SLEN, 0, 1) ** 0.92 * (1 - 0.10 * ss(0.0, 0.3, s / SLEN))
def s_of_u(u):
    """Rest coordinate -> real arc length: 1:1 in the web, stretched in the middle, fine again at the tip."""
    g = np.linspace(0, 1, 2001); d = 1.0 + 2.6 * ss(0.12, 0.45, g) * (1 - 0.90 * ss(0.50, 1.0, g))
    c = np.concatenate([[0], np.cumsum((d[1:] + d[:-1]) / 2)]); L = UMAX - UR
    c = c / c[-1] * SLEN
    return np.interp((u - UR) / L, g, c)

EYE = np.array([0.50, -0.50, 0.84]); EYE_R = 0.262
EYE_DIR = np.array([0.60, -0.79, 0.06]) / np.linalg.norm([0.60, -0.79, 0.06])
def make_sdf():
    E, K = kit.ellipsoid, kit.cone
    head = E((0, -0.02, 0.62), (0.66, 0.60, 0.58)); neck = E((0, 0.10, 1.02), (0.60, 0.56, 0.52))
    bulb = E((0, 0.30, 1.92), (0.93, 0.86, 1.06), (-10, 0, 0)); crown = E((0, 0.36, 2.52), (0.62, 0.60, 0.66), (-14, 0, 0))
    lids = [kit.sphere(EYE * [s, 1, 1] - [s * 0.05, -0.05, 0], 0.325) for s in (-1, 1)]
    brow = [K((s * 0.34, -0.44, 1.08), (s * 0.68, -0.40, 0.98), 0.10, 0.07) for s in (-1, 1)]
    ball = [kit.sphere(EYE * [s, 1, 1], EYE_R * 1.05) for s in (-1, 1)]
    slit = [kit.sphere(EYE * [s, 1, 1] + EYE_DIR * [s, 1, 1] * 0.30, 0.255) for s in (-1, 1)]     # wide socket, the lids close it
    
    smin, smax = kit.smin, kit.smax
    def f(P):
        r = np.hypot(P[:, 0], P[:, 1]); a = np.arctan2(P[:, 1], P[:, 0]); q = TAU / 8
        dl = (a % q) - q / 2                                         # arms at (k + 1/2) * 45 degrees
        z = P[:, 2]
        def arm(d):
            x, y = r * np.cos(d), r * np.sin(d); R = rest_radius(x); xe = np.maximum(x - (UMAX - 0.15), 0)
            return np.sqrt(y * y + z * z + xe * xe) - R
        d1 = arm(dl); d2 = arm(np.abs(dl) - q); arms = smin(d1, d2, 0.42)
        edge = 1.98 - 0.52 * np.cos((q / 2 - np.abs(dl)) / (q / 2) * math.pi / 2) ** 2     # the web's rim hangs in arcs between the arms
        web = smax(np.abs(z - 0.05) - 0.030, r - edge, 0.05)
        d = smin(arms, web, 0.30)
        near = (r < 2.0) & (z > -0.5); Q = P[near]; b = head[0](Q)
        b = smin(b, neck[0](Q), 0.25); b = smin(b, bulb[0](Q), 0.42); b = smin(b, crown[0](Q), 0.35)
        for l in lids: b = smin(b, l[0](Q), 0.16)
        for l in brow: b = smin(b, l[0](Q), 0.12)
        e = smin(d[near], b, 0.52)
        for l in slit: e = smax(e, -l[0](Q), 0.035)
        for l in ball: e = smax(e, -l[0](Q), 0.012)
        d[near] = e
        return d
    return f, (np.array([-UMAX - 0.1, -UMAX - 0.1, -0.42]), np.array([UMAX + 0.1, UMAX + 0.1, 3.35]))

def mesh_sdf(f, lo, hi, h):
    """Marching cubes with a coarse pass that skips empty blocks, then vertices pulled exactly onto the surface."""
    from skimage.measure import marching_cubes
    n = np.ceil((hi - lo) / h).astype(int) + 1; vol = np.full(n, 1.0, np.float32); B = 10
    idx = np.stack(np.meshgrid(*[np.arange(0, m, B) for m in n], indexing="ij"), -1).reshape(-1, 3)
    c = lo + (idx + B / 2) * h; d = f(c); sel = idx[np.abs(d) < B * h * 0.95 * 1.6]; far = idx[d <= -B * h * 0.95 * 1.6]
    for b in far: vol[b[0]:b[0] + B, b[1]:b[1] + B, b[2]:b[2] + B] = -1
    o = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing="ij"), -1).reshape(-1, 3)
    for i in range(0, len(sel), 400):
        g = (sel[i:i + 400, None] + o[None]).reshape(-1, 3); g = g[(g < n).all(1)]; vol[g[:, 0], g[:, 1], g[:, 2]] = f(lo + g * h)
    V, F, _, _ = marching_cubes(vol, 0.0, spacing=(h,) * 3, gradient_direction="ascent"); V = V + lo
    V = kit._taubin(V, F, 10)
    def grad(P):
        e = h * 0.5; return np.stack([f(P + d) - f(P - d) for d in np.eye(3) * e], 1) / (2 * e)
    for _ in range(2):
        G = grad(V); V = V - np.clip(f(V), -h, h)[:, None] * G / (np.einsum("ij,ij->i", G, G)[:, None] + 1e-9)
    V = kit._taubin(V, F, 2)
    return V, F, _norm(grad(V))

# ---------------------------------------------------------------------- meshes, materials
def grid_mesh(name, nv, faces, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(nv); n = len(faces); k = faces.shape[1]
    me.loops.add(n * k); me.polygons.add(n); me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32)); me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat); return ob

def put(ob, P):
    ob.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); ob.data.update()

def chrome(name):
    m, N, L = kit._new_mat(name); b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.93, 0.93, 0.95, 1); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.045
    b.inputs["Thin Film IOR"].default_value = 1.45
    ra = N.new("ShaderNodeAttribute"); ra.attribute_name = "rest"; at = N.new("ShaderNodeMapping"); at.name = "swirl"; L.new(ra.outputs["Vector"], at.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.1; nz.inputs["Detail"].default_value = 2.0; nz.inputs["Distortion"].default_value = 1.2; L.new(at.outputs["Vector"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.25; mr.inputs["From Max"].default_value = 0.75; mr.inputs["To Min"].default_value = 240; mr.inputs["To Max"].default_value = 680
    L.new(nz.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs[0], b.inputs["Thin Film Thickness"])
    # the oil film proper: interference colours in bands that follow the film's thickness and slide with the viewing angle
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    f = N.new("ShaderNodeMath"); f.operation = "MULTIPLY_ADD"; L.new(nz.outputs["Fac"], f.inputs[0]); f.inputs[1].default_value = 2.6; L.new(lw.outputs["Facing"], f.inputs[2])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(f.outputs[0], fr.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; cr.color_ramp.interpolation = "B_SPLINE"; hues = [(1.0, 0.78, 0.30), (1.0, 0.42, 0.55), (0.72, 0.36, 1.0), (0.28, 0.55, 1.0), (0.25, 1.0, 0.85), (0.62, 1.0, 0.42), (1.0, 0.78, 0.30)]
    e[0].position = 0; e[0].color = (*hues[0], 1); e[1].position = 1; e[1].color = (*hues[-1], 1)
    for i, h in enumerate(hues[1:-1]): e.new((i + 1) / 6).color = (*h, 1)
    L.new(fr.outputs[0], cr.inputs["Fac"]); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[0].default_value = FILM; mx.inputs[6].default_value = (0.95, 0.95, 0.97, 1)
    L.new(cr.outputs["Color"], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"])
    return m

def studio():
    """Light map for the reflections, equirectangular, drawn here. Camera rays get a calmer painted backdrop instead."""
    W, H = 2048, 1024; u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H); az = -(u - 0.5) * TAU; el = (v - 0.5) * math.pi
    D = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], -1)
    im = np.zeros((H, W, 3))
    # base: deep indigo floor, black horizon band, violet ceiling
    z = D[..., 2]
    base = np.stack([np.interp(z, [-1, -0.45, -0.05, 0.12, 0.6, 1], c) for c in ([0.05, 0.03, 0.002, 0.004, 0.02, 0.05], [0.006, 0.005, 0.0015, 0.003, 0.006, 0.012], [0.09, 0.07, 0.006, 0.010, 0.06, 0.12])], -1); im += base
    def blob(d, w, c, p=2.0):
        a = np.arccos(np.clip(D @ _norm(np.array(d, float)), -1, 1)); return np.exp(-(a / w) ** p)[..., None] * np.array(c, float)
    im += blob((1, -0.35, 0.0), 0.46, (2.3, 0.02, 0.62)) + blob((-1, -0.35, -0.05), 0.46, (0.01, 0.62, 1.9)) + blob((0.2, -0.2, -1), 0.48, (1.9, 0.36, 0.01))
    im += blob((-0.5, 1, 0.25), 0.34, (0.12, 0.02, 0.9)) + blob((0.7, 1, 0.5), 0.26, (1.5, 0.40, 0.03)) + blob((0.15, -1, -0.62), 0.28, (0.55, 0.02, 0.40))
    def box(d, hw, hh, c, roll=0.0, soft=0.09, grad=0.0):
        d = _norm(np.array(d, float)); x = _norm(np.cross([0, 0, 1.0] if abs(d[2]) < 0.95 else [0, 1.0, 0], d)); y = np.cross(d, x)
        x, y = x * math.cos(roll) + y * math.sin(roll), y * math.cos(roll) - x * math.sin(roll)
        f = D @ d; px = (D @ x) / np.maximum(f, 1e-3); py = (D @ y) / np.maximum(f, 1e-3)
        r = 0.25 * min(hw, hh); q = np.hypot(np.maximum(np.abs(px) - hw + r, 0), np.maximum(np.abs(py) - hh + r, 0)) - r
        m = ss(soft, -soft, q) * (f > 0.05) * (1 + grad * py / hh); nonlocal im
        im = im * (1 - np.clip(m, 0, 1)[..., None]) + m[..., None] * np.array(c, float)
    box((-0.62, -0.72, 0.72), 0.50, 0.34, (5.2, 5.3, 5.8), roll=0.25, grad=0.6)           # key softbox, high left
    box((0.85, -0.75, 0.30), 0.085, 0.85, (5.4, 4.4, 4.0), roll=-0.12)                   # tall strip, right
    box((0.985, -0.44, 0.30), 0.045, 0.80, (4.2, 0.5, 2.0), roll=-0.12)                   # its magenta twin
    box((0.10, 0.25, 1.0), 0.95, 0.12, (4.2, 4.6, 5.6), roll=0.2)                         # overhead strip
    box((-1.0, 0.05, 0.10), 0.06, 0.9, (1.0, 4.0, 5.6), roll=0.1)                         # cyan edge light
    box((0.95, 0.42, 0.05), 0.10, 0.9, (5.6, 1.4, 0.15), roll=-0.1)                       # orange edge light behind right
    box((0.0, -0.8, -1.0), 0.75, 0.07, (0.8, 2.6, 4.2), roll=-0.15)                       # low bounce strip
    img = bpy.data.images.new("studio", W, H, float_buffer=True, alpha=False); img.colorspace_settings.name = "Linear Rec.709"
    img.pixels.foreach_set(np.concatenate([im, np.ones((H, W, 1))], -1).astype(np.float32).ravel()); img.pack()
    w, N, L = kit.world("studio"); tc = N.new("ShaderNodeTexCoord"); et = N.new("ShaderNodeTexEnvironment"); et.image = img; et.interpolation = "Cubic"; turn = N.new("ShaderNodeMapping"); turn.name = "turn"; L.new(tc.outputs["Generated"], turn.inputs["Vector"]); L.new(turn.outputs["Vector"], et.inputs["Vector"])
    # what the camera sees: a plum void with a wide magenta glow behind the animal, sinking into blue
    def glow(c, stops):
        vd = N.new("ShaderNodeVectorMath"); vd.operation = "DISTANCE"; L.new(tc.outputs["Generated"], vd.inputs[0]); vd.inputs[1].default_value = tuple(_norm(np.array(c, float)))
        cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; cr.color_ramp.interpolation = "B_SPLINE"; e[0].position = stops[0][0]; e[0].color = (*stops[0][1], 1); e[1].position = stops[-1][0]; e[1].color = (*stops[-1][1], 1)
        for p, c_ in stops[1:-1]: e.new(p).color = (*c_, 1)
        L.new(vd.outputs["Value"], cr.inputs["Fac"]); return cr.outputs["Color"]
    a = glow((0.01, 1, 0.0), [(0.0, (0.62, 0.115, 0.085)), (0.05, (0.50, 0.070, 0.10)), (0.084, (0.34, 0.030, 0.12)), (0.106, (0.100, 0.010, 0.085)), (0.17, (0.040, 0.006, 0.055)), (0.30, (0.012, 0.004, 0.034)), (0.6, (0.003, 0.002, 0.012))])
    b = glow((-0.42, 1, -0.26), [(0.0, (0.0, 0.050, 0.095)), (0.16, (0.0, 0.020, 0.050)), (0.36, (0, 0, 0)), (0.6, (0, 0, 0))])
    ad = N.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; ad.inputs[0].default_value = 1.0; L.new(a, ad.inputs[6]); L.new(b, ad.inputs[7])
    lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(et.outputs["Color"], mx.inputs[6]); L.new(ad.outputs[2], mx.inputs[7])
    L.new(mx.outputs[2], N["Background"].inputs["Color"]); w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 1024

# ---------------------------------------------------------------------- arms in motion
#        end heading, pitch it dives to, curl sense, curl phase, mean tightness, swing, roll
ARMS = {0: (12, 6, 1, 0.10, 3.6, 0.10, 0.5),       # right, just behind the axis      (rest azimuth  22.5)
        1: (34, 44, -1, 0.62, 3.6, 0.12, -0.5),    # back right, rises beside the mantle      (67.5)
        2: (148, 38, -1, 0.05, 3.6, 0.12, 0.5),    # back left                              (112.5)
        3: (170, 0, 1, 0.52, 3.6, 0.10, -0.5),     # left                                   (157.5)
        4: (188, -30, 1, 0.86, 3.7, 0.10, -0.8),   # left front                             (202.5)
        5: (206, -60, 1, 0.33, 4.3, 0.10, 0.8),    # front left, hangs                       (247.5)
        6: (334, -56, 1, 0.74, 4.4, 0.10, 0.8),    # front right, hangs                      (292.5)
        7: (352, -14, -1, 0.42, 4.1, 0.10, 0.8)}   # right front                            (337.5)
S = np.linspace(0, SLEN, NS)

def arm_lines(t):
    """Centre line and frame of the eight arms: arrays (8, NS, 3)."""
    ph = TAU * t; C, T, N, B = [], [], [], []; ds = S[1] - S[0]; x = S / SLEN
    squeeze = math.sin(2 * ph - 0.9)
    for k in range(8):
        yaw1, dive, sense, p0, c0, sw, roll = ARMS[k]; az0 = (k + 0.5) * 45.0; p = TAU * p0
        run = ph - TAU * 0.42 * x + p                                        # the wave leaves the root and reaches the tip 0.42 loop later
        psi = np.radians(az0 + (yaw1 - az0) * (ss(0.12, 0.52, x) if k in (5, 6) else ss(0.02, 0.45, x)) + 7 * np.sin(run) * ss(0.05, 0.7, x) + 26 * sense * (x - 0.5) * (x > 0.5) * (1 if yaw1 % 360 < 180 else -1))
        th = np.radians((dive + 5 * squeeze) * ss(-0.02, 0.36, x) - 10 * ss(0.0, 0.14, x) * (1 - ss(0.14, 0.45, x)))
        th = th + 0.26 * np.sin(run - 0.8) * ss(0.05, 0.45, x) + 0.16 * np.sin(2 * run + 1.0) * ss(0.2, 0.8, x)
        c = c0 + (1.75 if c0 < 4 else 1.35) * np.sin(run) + 0.45 * np.sin(2 * run + 0.7)
        rem = SLEN - S + 0.20; kap = sense * c / rem * ss(0.30, 0.62, x)
        th = th + np.concatenate([[0], np.cumsum((kap[1:] + kap[:-1]) / 2)]) * ds
        d = np.stack([np.cos(th) * np.cos(psi), np.cos(th) * np.sin(psi), np.sin(th)], 1)
        n = np.stack([-np.sin(th) * np.cos(psi), -np.sin(th) * np.sin(psi), np.cos(th)], 1)
        c_ = np.concatenate([[[0, 0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0) * ds]) + np.array([math.cos(math.radians(az0)), math.sin(math.radians(az0)), 0]) * UR
        d = _norm(np.gradient(c_, axis=0)); n = _norm(n - d * np.einsum("ij,ij->i", n, d)[:, None]); b = np.cross(n, d)
        ro = roll * ss(0.26, 0.62, x) * (1 + 0.25 * np.sin(run)); co, si = np.cos(ro)[:, None], np.sin(ro)[:, None]
        C.append(c_); T.append(d); N.append(n * co + b * si); B.append(b * co - n * si)
    return tuple(np.stack(a).astype(np.float32) for a in (C, T, N, B))

def paint_iris(eo):
    """Amber iris: gold collar round a horizontal pupil, fibres and flecks running out to a dark red rim."""
    me = eo.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); co = _norm(co)
    th = np.arccos(np.clip(co[:, 1], -1, 1)) / (math.pi / 2); x, z = co[:, 0], co[:, 2]; an = np.arctan2(z, x)
    pd = (np.abs(x / 0.60) ** 2.4 + np.abs(z / 0.255) ** 2.4) ** (1 / 2.4)                          # rounded bar pupil
    out = np.clip((np.hypot(x, z) - 0.25) / 0.65, 0, 1); ring = np.stack([np.cos(an), np.sin(an), out * 0.10], 1)
    fib = kit.vnoise(ring, 13.0, 3, 3); fl = kit.vnoise(np.stack([x, z, 0 * x], 1), 11.0, 9, 2); fib = ss(0.28, 0.72, fib)
    c = kit.mix((1.0, 0.50, 0.03), (0.92, 0.20, 0.004), ss(1.0, 1.9, pd)); c = kit.mix(c, (0.30, 0.018, 0.002), ss(0.50, 0.92, th))
    c = c * (0.45 + 0.85 * fib)[:, None]; c = kit.mix(c, (1.0, 0.62, 0.10), 0.55 * ss(0.60, 0.75, fl) * ss(0.8, 0.5, th))
    c = kit.mix(c, (1.0, 0.60, 0.08), 0.8 * np.exp(-((pd - 1.13) / 0.07) ** 2)); c = kit.mix((0.002, 0.002, 0.004), c, ss(0.98, 1.05, pd))
    kit.set_colour(eo, np.where((co[:, 1] > 0)[:, None], c, 0.01))

def build(preview=False):
    sc = bpy.context.scene; rng = np.random.default_rng(4)
    f, (lo, hi) = make_sdf(); V, F, RN = mesh_sdf(f, lo, hi, 0.034 if preview else 0.0145)
    met = chrome("chrome"); satin = chrome("satin"); sb = satin.node_tree.nodes["Principled BSDF"].inputs; sb["Roughness"].default_value = 0.20      # brushed suckers: mirror cups this small would only sparkle
    skin = grid_mesh("octopus", len(V), F, met); print("skin verts", len(V), flush=True)
    a = skin.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", V.astype(np.float32).ravel())
    # ------------------------------------------------ binding: which arm(s) carry a point, and how much the body holds it
    r = np.hypot(V[:, 0], V[:, 1]); az = np.degrees(np.arctan2(V[:, 1], V[:, 0])) % 360
    g = az / 45.0 - 0.5; k0 = np.floor(g).astype(int); fr = g - k0; ka, kb = k0 % 8, (k0 + 1) % 8
    wb = ss(0.16, 0.84, fr); wb = np.where(r > 2.55, (fr > 0.5) * 1.0, wb)
    grid_u = np.linspace(0, UMAX + 0.2, 4000); Sg = np.maximum(s_of_u(grid_u), 0)
    def bind(k):
        a_ = np.radians((k + 0.5) * 45.0); x = V[:, 0] * np.cos(a_) + V[:, 1] * np.sin(a_); y = -V[:, 0] * np.sin(a_) + V[:, 1] * np.cos(a_)
        s = np.interp(x, grid_u, Sg); back = np.minimum(x - UR, 0); over = np.maximum(s - SLEN * 0.999, 0)
        rr = rest_radius(x); q = np.where(x > UR, real_radius(s) / rr, 1.0); q0 = real_radius(0.0) / rest_radius(UR); q = 1 + (q - 1) * ss(0.0, 0.5, s) if abs(q0 - 1) > 1e-3 else q
        # the rounded tip: points beyond the end of the rest arm keep their distance, scaled
        s = np.where(x > UMAX - 0.15, SLEN - np.maximum(UMAX - x, 0) * 0.35, s)
        return (k * NS + np.clip(s / SLEN * (NS - 1), 0, NS - 1.001)).astype(np.float32), back.astype(np.float32), (y * q).astype(np.float32), (V[:, 2] * q).astype(np.float32)
    bA, bB = bind(ka), bind(kb)
    hold = np.maximum(ss(0.22, 0.62, V[:, 2] + 0.0) * ss(1.55, 1.15, r), ss(0.62, 0.42, r)).astype(np.float32)
    flut = (ss(0.9, 1.5, r) * ss(2.75, 1.9, r) * np.sin(math.pi * fr) ** 1.5).astype(np.float32); flutp = (r * 3.6 + ka * 1.7 + 2.2 * fr).astype(np.float32)    # the web billows
    iA = np.flatnonzero((hold < 1) & (wb < 1)); iB = np.flatnonzero((hold < 1) & (wb > 0)); wb = wb.astype(np.float32)
    Vf = V.astype(np.float32); RNf = RN.astype(np.float32)
    # ------------------------------------------------ suckers: two alternating rows, spacing proportional to the arm's thickness
    pos = [0.42]
    while pos[-1] < SLEN * 0.965: pos.append(pos[-1] + 0.60 * real_radius(pos[-1]) + 0.004)
    pos = np.array(pos); side = np.where(np.arange(len(pos)) % 2, 1.0, -1.0); ka_ = np.repeat(np.arange(8), len(pos)); sp = np.tile(pos, 8); sd = np.tile(side, 8)
    prof = np.array([(0.62, -0.30), (0.66, 0.05), (0.80, 0.20), (0.97, 0.34), (1.0, 0.44), (0.93, 0.52), (0.82, 0.50), (0.70, 0.40), (0.52, 0.27), (0.36, 0.20), (0.30, 0.10), (0.20, 0.02), (0.0, 0.0)])
    if not preview:   # refine the lathe profile with a smooth curve
        tt = np.linspace(0, 1, len(prof)); from scipy.interpolate import PchipInterpolator; prof = PchipInterpolator(tt, prof)(np.linspace(0, 1, 19))
    nl = 14 if preview else 26; np_ = len(prof); an = np.arange(nl) * TAU / nl; ns = len(sp)
    tx = (prof[:, None, 0] * np.cos(an)).ravel(); ty = (prof[:, None, 0] * np.sin(an)).ravel(); tz = np.repeat(prof[:, 1], nl)
    qi, qj = np.meshgrid(np.arange(np_ - 1), np.arange(nl), indexing="ij"); sf = np.stack([qi * nl + qj, qi * nl + (qj + 1) % nl, (qi + 1) * nl + (qj + 1) % nl, (qi + 1) * nl + qj], -1).reshape(-1, 4)
    cups = grid_mesh("suckers", ns * np_ * nl, (sf[None] + (np.arange(ns) * np_ * nl)[:, None, None]).reshape(-1, 4), satin)
    a = cups.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", (np.repeat(np.stack([sp, ka_ * 3.1, sd], 1), np_ * nl, 0) * 0.8).astype(np.float32).ravel())
    print("suckers", ns, flush=True)
    # ------------------------------------------------ eyes
    eyes = []
    for s in (-1, 1):
        eo = kit.eye(f"eye{s}", (0, 0, 0), EYE_R, (0, 1, 0), iris=((1.0, 0.40, 0.006), (0.75, 0.06, 0.001)), pupil="hslit", pupil_size=0.80, iris_size=0.95, subdiv=5 if preview else 7, seed=7); paint_iris(eo)
        nt = eo.data.materials[0].node_tree; p = nt.nodes["Principled BSDF"]; at = next(n for n in nt.nodes if n.type == "ATTRIBUTE")
        nt.links.new(at.outputs["Color"], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 0.30; eyes.append((eo, s))
    # chrome eyelids: a rim that rides the eyeball and rolls back into the mound; the upper one can close
    lu, lv = (64, 12) if preview else (128, 22); qi, qj = np.meshgrid(np.arange(lv - 1), np.arange(lu), indexing="ij")
    lf = np.stack([qi * lu + qj, qi * lu + (qj + 1) % lu, (qi + 1) * lu + (qj + 1) % lu, (qi + 1) * lu + qj], -1).reshape(-1, 4)
    lids = grid_mesh("lids", 2 * lu * lv, np.concatenate([lf, lf + lu * lv]), met)
    a = lids.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.zeros(2 * lu * lv * 3, np.float32) + 0.7)
    lphi = np.arange(lu) * TAU / lu; lm = np.linspace(0, 1, lv)
    def lid_points(up, dn, wide=1.05):
        """Points in eye space (x side, y out, z up), unit eye radius. up / dn: opening angles above and below the axis."""
        cx, cz = np.cos(lphi), np.sin(lphi); hz = np.where(cz > 0, up, dn); az_ = wide * np.sign(cx) * np.abs(cx) ** 1.0; el_ = hz * np.sign(cz) * np.abs(cz) ** 1.25
        e0 = np.stack([np.sin(az_) * np.cos(el_), np.cos(az_) * np.cos(el_), np.sin(el_)], 1); e1 = np.stack([cx * 0.985, np.full(lu, 0.05), cz * 0.985], 1); out = []
        for m in lm:
            k = ss(0.0, 1.0, max(m - 0.30, 0) / 0.70); d = _norm(e0 * (1 - k) + _norm(e1) * k); th_ = np.interp(m, [0, 0.06, 0.14, 0.24, 0.34, 0.6, 1.0], [0.985, 1.045, 1.095, 1.125, 1.135, 1.16, 1.20])
            d2 = _norm(e0 + (d - e0) + (_norm(e1) - e0) * 0.16 * min(m / 0.3, 1) * (1 - k)); out.append(d2 * th_)
        return np.concatenate(out)

    # ------------------------------------------------ droplets: each buds from a point of the mantle, goes round once and returns
    nd = 14; import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3 if preview else 4, radius=1.0); sv = np.array([v.co[:] for v in bm.verts], np.float32); sfc = np.array([[v.index for v in f_.verts] for f_ in bm.faces]); bm.free()
    drops = grid_mesh("droplets", nd * len(sv), (sfc[None] + (np.arange(nd) * len(sv))[:, None, None]).reshape(-1, 3), met)
    a = drops.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.repeat(rng.random((nd, 3)) * 9, len(sv), 0).astype(np.float32).ravel())
    cand = np.flatnonzero((V[:, 2] > 1.75) & (V[:, 2] < 2.95)); seeds = []
    for i in range(nd):
        w_ = (i + 0.5) / nd * TAU * 5 + 0.3; want = np.array([math.cos(w_) * 0.93, 0.3 + math.sin(w_) * 0.86, 1.80 + 1.05 * ((i * 0.618) % 1)]); seeds.append(cand[np.argmin(((V[cand] - want) ** 2).sum(1))])
    seeds = np.array(seeds); drad = 0.055 + 0.150 * rng.random(nd) ** 1.6; dph = (np.arange(nd) * 0.6180339 + 0.05) % 1.0; dout = 0.62 + 0.58 * rng.random(nd); dtilt = rng.normal(0, 0.16, (nd, 2))
    from scipy.spatial import cKDTree
    tree = cKDTree(V); pull = [np.array(tree.query_ball_point(V[s], 0.55)) for s in seeds]; pullw = [np.exp(-((V[p_] - V[s]) ** 2).sum(1) / (2 * (0.11 + 1.0 * rd) ** 2)) * np.clip(1 - ((V[p_] - V[s]) ** 2).sum(1) / 0.55 ** 2, 0, 1) ** 2 for p_, s, rd in zip(pull, seeds, drad)]

    s0 = np.array([0.3, 0.3, 0.3, 0.3, 0.9, 1.75, 1.75, 0.9])[ka_]                     # none where the web would be pierced

    def body_map(P, t):
        """Head and mantle: breathing, jet stroke and a lagging sway of the bag."""
        ph = TAU * t; z = P[:, 2]; up = ss(0.75, 2.0, z)
        br = 0.5 - 0.5 * math.cos(2 * ph); br = br ** 1.4                       # slow fill, quick squeeze
        sc_ = 1 + up * (0.085 * br - 0.02); Q = P.copy(); cx = np.float32(0.30) * up
        Q[:, 0] = P[:, 0] * sc_; Q[:, 1] = cx + (P[:, 1] - cx) * sc_; Q[:, 2] = z - up * (z - 0.75) * (0.060 * br - 0.02)
        h = np.maximum(z - 0.4, 0); a1 = 0.105 * math.sin(ph - 0.9); a2 = 0.05 * math.sin(2 * ph + 0.4)
        Q[:, 0] += a1 * h * (0.55 + 0.25 * h); Q[:, 1] += a2 * h * 0.8; Q[:, 2] -= 0.12 * abs(a1) * h * np.abs(P[:, 0]); return Q

    # where eight arms, the web and the head meet, blended frames would crease: there the displacement is low-passed over handles
    from scipy import sparse
    zone = np.flatnonzero((r < 2.5) & (V[:, 2] < 1.35)); cid = np.unique(np.floor(V[zone] / 0.075).astype(int), axis=0, return_inverse=True)[1].ravel(); nz_ = len(zone); nh = cid.max() + 1
    cnt = np.bincount(cid).astype(float); Avg = sparse.csr_matrix((1 / cnt[cid], (cid, np.arange(nz_))), shape=(nh, nz_)); hp = Avg @ V[zone]; RK = 0.44      # handles: the mean of every small cell
    nn = cKDTree(V[zone]).sparse_distance_matrix(cKDTree(hp), RK, output_type="coo_matrix").tocsr(); nn.data = (1 - (nn.data / RK) ** 2).clip(0) ** 3; nn = nn @ sparse.diags(cnt)
    Wz = (sparse.diags(1 / np.asarray(nn.sum(1)).ravel()) @ nn).astype(np.float32); Avg = Avg.astype(np.float32)
    mz = (ss(1.95, 1.30, r[zone]) * ss(1.05, 0.72, V[zone, 2])).astype(np.float32)[:, None]; print("handles", nh, "zone", nz_, flush=True)
    swirl = met.node_tree.nodes["swirl"].inputs["Location"]

    def update(t, cam):
        swirl.default_value = (0.22 * math.cos(TAU * t), 0.22 * math.sin(TAU * t), 0.0)
        # the studio sways round the animal, so the lamps slide over the metal; the animal itself turns a little, later
        turn.default_value = (math.radians(5) * math.sin(TAU * t + 1.9), 0, math.radians(20) * math.sin(TAU * t))
        yaw = math.radians(6.5) * math.sin(TAU * t - 1.0) + math.radians(1.5) * math.sin(2 * TAU * t); RZ = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]); RT = RZ.T.astype(np.float32)
        ph = TAU * t; C, T, N, B = arm_lines(t); flat = [a.reshape(-1, 3) for a in (C, T, N, B)]
        def carry(b, i):
            fi, back, y, z = (x[i] for x in b); z = z + flut[i] * (0.060 * np.sin(flutp[i] - 2 * ph) - 0.10 + 0.05 * math.sin(2 * ph)); j = fi.astype(np.int64); q = (fi - j)[:, None]
            c, tt, n, bb = (a[j] * (1 - q) + a[j + 1] * q for a in flat); n = n / np.linalg.norm(n, axis=1)[:, None]; bb = bb / np.linalg.norm(bb, axis=1)[:, None]
            return c + tt * back[:, None] - bb * y[:, None] + n * z[:, None]
        A = np.zeros_like(Vf); w = wb[:, None]; A[iA] += carry(bA, iA) * (1 - w[iA]); A[iB] += carry(bB, iB) * w[iB]
        P = A * (1 - hold[:, None]) + body_map(Vf, t) * hold[:, None]
        dz = P[zone] - Vf[zone]; P[zone] += mz * (Wz @ (Avg @ dz) - dz)
        # the metal is liquid: ripples run over it from the crown to the arm tips
        s_ = np.where(hold > 0.5, 3.0 - Vf[:, 2], 2.4 + r.astype(np.float32)); wob = np.sin(4.2 * s_ - 2 * ph + 1.5 * np.sin(Vf[:, 0] * 2.1 + ph)) * np.sin(Vf[:, 0] * 2.7 + Vf[:, 1] * 2.0 + ph)
        amp = 0.022 * hold * ss(1.3, 1.9, Vf[:, 2]).astype(np.float32)
        P += RNf * (amp * wob)[:, None]
        # droplets
        cen = np.array([0.0, 0.25, 1.55]); out = []
        base = P[seeds].astype(float)
        for i in range(nd):
            tau = (t + dph[i]) % 1.0; e1 = base[i] - cen; n0 = RN[seeds[i]].astype(float); R0 = np.linalg.norm(e1); e1 = e1 / R0
            ax = _norm(np.array([dtilt[i, 0], dtilt[i, 1], 1.0])); e2 = _norm(np.cross(ax, e1)); go = ss(0.07, 0.93, tau) * 0.20 + 0.80 * np.clip((tau - 0.07) / 0.86, 0, 1)
            al = TAU * go; lift = math.sin(math.pi * tau) ** 0.75; rho = R0 + dout[i] * lift + 0.05 * math.sin(3 * TAU * tau) * lift
            c = cen + (e1 * math.cos(al) + e2 * math.sin(al)) * rho; c[2] += (0.22 + 0.10 * math.sin(TAU * tau * 2 + i)) * lift
            c[2] += ss(0.03, 0.30, min(tau, 1 - tau)) * (0.15 * math.log1p(math.exp((1.60 - c[2]) / 0.15)))     # never across the face
            near = min(tau, 1 - tau); sink = ss(0.0, 0.05, near); c = c - n0 * (1 - sink) * drad[i] * 2.4; size = drad[i] * (0.35 + 0.65 * ss(0.0, 0.07, near))
            st = 1 + 0.32 * math.exp(-((near - 0.055) / 0.028) ** 2) + 0.10 * math.sin(TAU * (6 * tau)) * lift
            dirn = _norm(c - base[i]) if near < 0.12 else _norm(-e1 * math.sin(al) + e2 * math.cos(al)); dn = _norm(dirn)
            along = sv @ dn; prp = sv - along[:, None] * dn; out.append(c + size * (dn * (along * st)[:, None] + prp / math.sqrt(st)))
            k = 0.36 * drad[i] * math.exp(-((near - 0.035) / 0.030) ** 2); P[pull[i]] += (n0 * k * pullw[i][:, None]).astype(np.float32)
        bob = np.array([0.0, 0.0, 0.13 * math.sin(ph - 0.4) + 0.05 * math.sin(2 * ph - 1.2)])
        put(skin, P @ RT + bob.astype(np.float32)); put(drops, np.concatenate(out) @ RT + bob)
        # suckers, slightly pulsing in a wave down each arm
        fi = ka_ * NS + sp / SLEN * (NS - 1); j = fi.astype(int); q = (fi - j)[:, None]; c, tt, n, bb = (a[j] * (1 - q) + a[j + 1] * q for a in flat)
        R = real_radius(sp); aa = 0.50; od = -n * math.cos(aa) + bb * (sd * math.sin(aa))[:, None]; od = _norm(od - tt * np.einsum("ij,ij->i", od, tt)[:, None]); yy = np.cross(od, tt)
        rs = R * 0.52 * ss(s0, s0 + 0.8, sp) * (1 + 0.08 * np.sin(2 * ph - sp * 2.2 + ka_))
        c = c + od * (R * 0.88)[:, None]
        G = c[:, None] + tt[:, None] * (tx[None] * rs[:, None])[..., None] + yy[:, None] * (ty[None] * rs[:, None])[..., None] + od[:, None] * (tz[None] * rs[:, None])[..., None]
        put(cups, G.reshape(-1, 3) @ RT + bob)
        # eyes ride the head; pupils drift, then hold
        LP = []; blink = max(math.exp(-(((t - c_ + 0.5) % 1 - 0.5) / 0.024) ** 4) for c_ in (0.62,)); lazy = 0.5 + 0.5 * math.sin(ph + 0.8)
        for eo, s in eyes:
            e = EYE * [s, 1, 1]; p = body_map(np.array([e, e + [0.05, 0, 0], e + [0, 0, 0.05]], np.float32), t) @ RT + bob; upv = _norm(p[2] - p[0])
            gx = 0.16 * math.sin(ph + 0.6) + 0.06 * math.sin(3 * ph); gz = 0.10 * math.sin(ph + 2.4)
            def frame(look): x = _norm(np.cross(look, upv)); return np.stack([x, look, np.cross(x, look)], 1)
            M_ = frame(_norm(np.array([s * 0.46 + gx, -0.84, 0.02 + gz]) @ RZ.T))
            eo.matrix_world = Matrix([[*M_[i], p[0][i]] for i in range(3)] + [[0, 0, 0, 1]])
            up = 0.80 - 0.16 * lazy; up = up * (1 - blink) - 0.40 * blink; LP.append(p[0] + (lid_points(up, 0.68 - 0.08 * blink) * EYE_R) @ frame((EYE_DIR * [s, 1, 1]) @ RZ.T).T)
        put(lids, np.concatenate(LP))

    studio(); turn = sc.world.node_tree.nodes["turn"].inputs["Rotation"]
    c = sc.cycles; c.max_bounces = 5; c.transmission_bounces = 0; c.transparent_max_bounces = 2; c.volume_bounces = 0
    c.denoising_input_passes = 'RGB'; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 2.0; c.adaptive_min_samples = 16
    c.sample_clamp_direct = 5.0; c.sample_clamp_indirect = 4.0          # mirror edges of the lamps would otherwise stay ragged
    return dict(centre=(0, 0, 0.17), H=7.0, lens=70, fstop=16, elev=3, fill=0.95, exposure=0.0, samples=20, own_bounces=True, update=update)
