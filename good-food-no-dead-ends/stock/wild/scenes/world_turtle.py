"""A colossal old sea turtle swimming through a sea of clouds at golden hour with an island on its back: snow peaks, forest,
a lake with a village, waterfalls pouring over the rim of the shell.

Turtle space: +Y is forward, +X its right, +Z up, the rim of the shell at z = 0, shell about 10 units long (one tree is about
0.13 units). Everything on the shell is rigid geometry parented to one empty; flippers, neck, waterfalls and birds are
rewritten every frame. One wingbeat per loop; clouds slide back by exactly one repeat of their pattern; water textures tile
and scroll by whole tiles. All haze is done in the shaders from the distance to the camera, there are no volumes.
"""
import math
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector, Euler
import kit

META = dict(
    title="Giant sea turtle carrying an island with mountains, forest and village through clouds at sunset, seamless loop, 3D render",
    keywords="turtle, giant turtle, world turtle, fantasy, clouds, island, flying, seamless loop, animation, 3d render, surreal, "
             "sea turtle, mountains, waterfall, sunset, golden hour, sky, dream, magical, mythology, creature, village, forest, "
             "lake, floating island, fairy tale, adventure, epic, colossal, landscape, nature, snow peaks, birds, swimming, "
             "sea of clouds, legend, story, imagination, fantasy world, cloudscape, cgi, looping, scenic, warm light, majestic, travel",
)
TAU = 2 * math.pi
AX, BY = 4.1, 5.2
HEAD = math.radians(119.0)                 # turtle heading in the world: to screen left, a little toward the camera
FWD = np.array([-math.sin(HEAD), math.cos(HEAD), 0.0])
SUN_EL, SUN_AZ = 19.0, -78.0               # the light comes low from the left, onto the face
GLOW = np.array([-0.50, 0.86, 0.035])       # where the sky burns brightest
CLOUD_Z = -3.7; LP = 17.0                  # cloud floor, and the length of one repeat along the flight path

def nrm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def ss(a, b, x): return kit.smoothstep(a, b, np.asarray(x, float))
def fbm(P, s, seed=0, o=5): return kit.vnoise(P, s, seed, o)
def ridged(P, s, seed, o=5):
    out = 0; amp = 1.0; tot = 0; w = 1.0
    for k in range(o):
        n = 1 - np.abs(2 * kit.vnoise(P + 7.7 * k, s * 2 ** k, seed + k, 1) - 1); n = n * n * w; w = np.clip(n * 1.6, 0, 1); out = out + n * amp; tot += amp; amp *= 0.5
    return out / tot
def rows(verts, faces, name, mat=None, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(verts).tolist(), [], np.asarray(faces).tolist()); me.update()
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth)); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    if parent: ob.parent = parent
    return ob
def gridf(n, m, wrap=False):
    a = np.arange(n - 1)[:, None] * m + np.arange(m if wrap else m - 1)[None]; b = np.arange(n - 1)[:, None] * m + (np.arange(m if wrap else m - 1)[None] + 1) % m
    return np.stack([a, b, b + m, a + m], -1).reshape(-1, 4)

# ---------------------------------------------------------------------------------------------- shell
def taper(y): return 1 - 0.24 * ss(0.5, -BY, y) ** 1.2 - 0.10 * ss(2.5, BY, y)
def plan(rho, ph):
    y = rho * BY * np.sin(ph); return AX * taper(y) * rho * np.cos(ph), y
def unplan(x, y):
    c, s = x / (AX * taper(y)), y / BY; return np.hypot(c, s), np.arctan2(s, c)
def ztop(rho):
    u = (1 - rho) / 0.24; return np.where(u < 1, 0.92 * np.clip(u, 0, 1) ** 1.1, 0.92 + 0.40 * (1 - np.clip(rho / 0.78, 0, 1) ** 2))
def rho_edge(ph): return 0.825 + 0.035 * np.sin(3 * ph + 1) + 0.025 * np.sin(7 * ph) + 0.018 * np.sin(17 * ph + 2)

FALLS = [(math.radians(a), r0, w) for a, r0, w in ((171, 0.62, 0.42), (203, 0.74, 0.24), (141, 0.72, 0.28), (232, 0.76, 0.20), (109, 0.76, 0.22), (262, 0.78, 0.18))]
LAKE = np.array([-2.05, 0.65]); ZL = 1.24; VIL = np.array([-2.25, -0.95])
def fall_xy(ph, rho): x, y = plan(np.asarray(rho, float), np.full_like(np.asarray(rho, float), ph)); return np.stack([x, y], -1)

def terrain(x, y):
    """Height of the island over turtle-space (x, y); far below the shell outside its edge."""
    rho, ph = unplan(x, y); P = np.stack([x, y, np.zeros_like(x)], 1); re = rho_edge(ph); ins = re - rho
    base = ztop(rho); warp = (fbm(P, 0.8, 3, 4) - 0.5); q = P + np.stack([warp, (fbm(P + 50, 0.8, 4, 4) - 0.5), 0 * warp], 1) * 0.9
    h = base - 0.12 + 0.34 * ss(0.0, 0.055, ins) + 0.45 * fbm(q, 1.3, 5, 5) * ss(0.0, 0.25, ins) - 0.05
    rg = ridged(q, 0.62, 11, 6)
    for px, py, H, s in ((0.60, -0.85, 3.15, 1.30), (0.85, 1.35, 2.35, 1.15), (0.25, -2.85, 1.75, 1.05), (1.75, 0.2, 1.9, 1.2), (0.2, 3.0, 1.05, 0.9), (1.5, -2.4, 1.4, 1.0), (-1.0, -2.6, 0.55, 0.8), (-0.9, 2.3, 0.50, 0.7)):
        d = np.hypot(x - px, y - py) / s; e = np.exp(-d ** 1.55); h = h + H * e * (0.50 + 0.85 * rg * (0.4 + 0.6 * ss(1.6, 0.3, d)))
    mt = ss(1.9, 2.7, h); h = h + mt * (0.42 * (ridged(q, 2.3, 71, 5) - 0.45) + 0.10 * (ridged(q, 7.0, 81, 4) - 0.45))
    h = h + 0.05 * (fbm(P, 7.0, 21, 4) - 0.5) * ss(0.0, 0.1, ins)
    # village meadow, lake basin, stream beds
    dv = np.hypot((x - VIL[0]) / 0.75, (y - VIL[1]) / 0.95); k = ss(1.25, 0.55, dv); h = h * (1 - k) + (ZL + 0.10 + 0.16 * ss(-1.8, -3.0, -x * 0 + (x - VIL[0]) - 2.4) + 0.10 * (x - VIL[0])) * k
    a = np.arctan2(y - LAKE[1], x - LAKE[0]); dl = np.hypot((x - LAKE[0]) / 0.72, (y - LAKE[1]) / 1.0) * (1 + 0.10 * np.sin(3 * a + 1) + 0.06 * np.sin(5 * a))
    k = ss(1.55, 0.95, dl); h = h * (1 - k) + np.minimum(h, ZL + 0.02 - 0.22 * ss(1.02, 0.6, dl) + 0.05 * ss(0.98, 1.2, dl)) * k
    for i, (fp, r0, w) in enumerate(FALLS):
        dphi = np.angle(np.exp(1j * (ph - fp))); lat = np.abs(dphi) * np.hypot(x, y); on = ss(r0 - 0.06, r0 + 0.02, rho); bed = stream_z(rho, i) - 0.05
        k = ss(w * 1.25, w * 0.45, lat) * on; h = h * (1 - k) + np.minimum(h, bed) * k
    h = np.where(ins < 0, base - 0.10 - 1.2 * np.clip(-ins, 0, 1), h); return h, rho, ph, ins
def stream_z(rho, i):
    r0 = FALLS[i][1]; z0 = ZL if i == 0 else ztop(np.array(0.80)) + 0.30; e = ztop(np.minimum(rho, 1.0)) + 0.05
    k = ss(0.80, 0.86, rho); return (z0 + (0.0 if i == 0 else 0.35 * np.clip(0.80 - rho, 0, 1))) * (1 - k) + np.minimum(e, z0) * k

# ---------------------------------------------------------------------------------------------- materials with aerial perspective
def haze(m, dist=150.0, start=22.0, low=0.0, mx=0.94):
    """Fade a finished material into the air: more with distance, and more near the cloud floor (low)."""
    N, L = m.node_tree.nodes, m.node_tree.links; out = N["Material Output"]; src = out.inputs["Surface"].links[0].from_socket
    cd = N.new("ShaderNodeCameraData"); a = N.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[1].default_value = start; L.new(cd.outputs["View Distance"], a.inputs[0])
    b = N.new("ShaderNodeMath"); b.operation = "DIVIDE"; b.inputs[1].default_value = -dist; L.new(a.outputs[0], b.inputs[0]); mn = N.new("ShaderNodeMath"); mn.operation = "MINIMUM"; mn.inputs[1].default_value = 0; L.new(b.outputs[0], mn.inputs[0])
    e = N.new("ShaderNodeMath"); e.operation = "EXPONENT"; L.new(mn.outputs[0], e.inputs[0]); f = N.new("ShaderNodeMath"); f.operation = "SUBTRACT"; f.inputs[0].default_value = 1; L.new(e.outputs[0], f.inputs[1]); fac = f.outputs[0]
    geo = N.new("ShaderNodeNewGeometry")
    if low:
        sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0]); r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (CLOUD_Z + 0.1, CLOUD_Z + 2.2, low, 0.0)): r.inputs[k].default_value = v
        L.new(sp.outputs["Z"], r.inputs["Value"]); ad = N.new("ShaderNodeMath"); ad.operation = "MAXIMUM"; L.new(r.outputs[0], ad.inputs[0]); L.new(fac, ad.inputs[1]); fac = ad.outputs[0]
    cl = N.new("ShaderNodeMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = mx; L.new(fac, cl.inputs[0])
    col = sky_colour(N, L, geo.outputs["Incoming"], -1.0, True); em = N.new("ShaderNodeEmission"); L.new(col, em.inputs["Color"])
    lp = N.new("ShaderNodeLightPath"); g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY"; L.new(cl.outputs[0], g.inputs[0]); L.new(lp.outputs["Is Camera Ray"], g.inputs[1])
    ms = N.new("ShaderNodeMixShader"); L.new(g.outputs[0], ms.inputs[0]); L.new(src, ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"]); return m

def sun_dir():
    e, a = math.radians(SUN_EL), math.radians(SUN_AZ); return Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))
def sky_colour(N, L, vec, sign, horizon_only=False):
    """Golden-hour sky as a function of direction: elevation ramp plus a wide glow round the sun."""
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = sign; L.new(vec, sc.inputs[0]); n = N.new("ShaderNodeVectorMath"); n.operation = "NORMALIZE"; L.new(sc.outputs[0], n.inputs[0])
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(n.outputs[0], sp.inputs[0]); cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    st = [(0.0, (0.34, 0.20, 0.30)), (0.47, (0.62, 0.32, 0.34)), (0.505, (0.90, 0.45, 0.28)), (0.530, (0.70, 0.42, 0.46)), (0.555, (0.30, 0.33, 0.62)), (0.64, (0.10, 0.19, 0.50)), (1.0, (0.045, 0.10, 0.34))]
    el[0].position, el[0].color = st[0][0], (*st[0][1], 1); el[1].position, el[1].color = st[-1][0], (*st[-1][1], 1)
    for p, c in st[1:-1]: el.new(p).color = (*c, 1)
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; L.new(sp.outputs["Z"], mr.inputs["Value"]); L.new(mr.outputs[0], cr.inputs[0])
    d = N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; L.new(n.outputs[0], d.inputs[0]); d.inputs[1].default_value = nrm(GLOW).tolist()
    g = N.new("ShaderNodeMapRange"); g.inputs["From Min"].default_value = 0.10; L.new(d.outputs["Value"], g.inputs["Value"]); p = N.new("ShaderNodeMath"); p.operation = "POWER"; p.inputs[1].default_value = 8.0; L.new(g.outputs[0], p.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "ADD"; mx.clamp_factor = True; L.new(p.outputs[0], mx.inputs[0]); L.new(cr.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (1.7, 0.78, 0.16, 1); return mx.outputs[2]

def attr(N, name): a = N.new("ShaderNodeAttribute"); a.attribute_name = name; return a
def skin_mat(name, scale, seam=(0.62, 0.55, 0.38)):
    """Leathery reptile skin: polygonal scutes with pale seams on the undeformed 'rest' coordinates, tinted by the vertex colour."""
    m, N, L = kit._new_mat(name); b = N["Principled BSDF"]; at = attr(N, "rest"); col = attr(N, "col"); big = attr(N, "plate")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 3; L.new(at.outputs["Vector"], nz.inputs["Vector"])
    w = N.new("ShaderNodeVectorMath"); w.operation = "MULTIPLY_ADD"; L.new(nz.outputs["Color"], w.inputs[0]); w.inputs[1].default_value = (0.10,) * 3; L.new(at.outputs["Vector"], w.inputs[2])
    v = N.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = scale; v.inputs["Randomness"].default_value = 0.75; L.new(w.outputs[0], v.inputs["Vector"])
    c = N.new("ShaderNodeTexVoronoi"); c.inputs["Scale"].default_value = scale; c.inputs["Randomness"].default_value = 0.75; L.new(w.outputs[0], c.inputs["Vector"])
    r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs["From Min"].default_value = 0.015; r.inputs["From Max"].default_value = 0.085; L.new(v.outputs["Distance"], r.inputs["Value"])
    hs = N.new("ShaderNodeHueSaturation"); sp = N.new("ShaderNodeSeparateColor"); L.new(c.outputs["Color"], sp.inputs[0]); vr = N.new("ShaderNodeMapRange"); vr.inputs["To Min"].default_value = 0.55; vr.inputs["To Max"].default_value = 1.45; L.new(sp.outputs[0], vr.inputs["Value"]); L.new(vr.outputs[0], hs.inputs["Value"]); L.new(col.outputs["Color"], hs.inputs["Color"])
    sm = N.new("ShaderNodeMix"); sm.data_type = "RGBA"; sm.blend_type = "MIX"; sm.inputs[0].default_value = 0.22; L.new(col.outputs["Color"], sm.inputs[6]); sm.inputs[7].default_value = (*seam, 1)
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(r.outputs[0], mx.inputs[0]); L.new(sm.outputs[2], mx.inputs[6]); L.new(hs.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"])
    b1 = N.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.9; b1.inputs["Distance"].default_value = 0.05; L.new(r.outputs[0], b1.inputs["Height"])
    fn = N.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 26; fn.inputs["Detail"].default_value = 5; L.new(at.outputs["Vector"], fn.inputs["Vector"]); b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.5; b2.inputs["Distance"].default_value = 0.02; L.new(fn.outputs[0], b2.inputs["Height"]); L.new(b1.outputs[0], b2.inputs["Normal"]); L.new(b2.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.42; b.inputs["Coat Weight"].default_value = 0.12; b.inputs["Coat Roughness"].default_value = 0.3; return haze(m, low=0.25)
def vcol_mat(name, rough=0.85, bump=None, spec=0.3, low=0.3):
    m = kit.skin(name, rough=rough, sss=0, spec=spec)
    if bump: kit.add_bump(m, "noise", bump[0], bump[1], bump[2])
    return haze(m, low=low)

# ---------------------------------------------------------------------------------------------- the wingbeat
def beat(t):
    """Phase warp: the downstroke is quicker than the recovery."""
    return TAU * t + 0.42 * np.sin(TAU * t)
def body_pose(t):
    p = TAU * t
    return (0.12 * math.sin(p + 0.6), 0.16 * math.sin(p + 2.4), 0.42 * math.sin(p - 0.75) + 0.05 * math.sin(2 * p + 0.4)), (math.radians(3.0) * math.sin(p + 0.55), math.radians(1.6) * math.sin(p + 2.0) - math.radians(4.0), math.radians(1.2) * math.sin(p + 1.0))
def body_matrix(t):
    l, r = body_pose(t); return Matrix.Translation(Vector(l)) @ Matrix.Rotation(HEAD, 4, "Z") @ Euler(r, "XYZ").to_matrix().to_4x4()

class Flipper:
    """A blade with an aerofoil section; the span is re-integrated each frame from a bend that travels to the tip."""
    def __init__(s, side, root, L, chord, thick, front, mat, parent, n=150, m=56, seed=0):
        s.side, s.root, s.L, s.front = side, np.array(root, float), L, front; s.n, s.m = n, m
        u = np.linspace(0, 1, n); s.u = u
        if front: s.yc = 0.95 * np.sin(np.pi * np.clip(u * 0.95, 0, 1)) * 0.9 - 2.3 * u ** 2.4; ch = np.interp(u, [0, .12, .3, .45, .6, .8, .92, 1], [1.35, 1.40, 1.70, 1.78, 1.55, 1.12, 0.74, 0.10]); th = np.interp(u, [0, .15, .4, .7, 1], [0.60, 0.50, 0.36, 0.20, 0.05])
        else: s.yc = -1.25 * u ** 1.3; ch = np.interp(u, [0, .2, .5, .8, .93, 1], [0.95, 1.05, 1.25, 1.10, 0.70, 0.10]); th = np.interp(u, [0, .3, .7, 1], [0.42, 0.32, 0.16, 0.04])
        from scipy.ndimage import gaussian_filter1d
        ch = gaussian_filter1d(ch, n * 0.03, mode="nearest") * chord; th = gaussian_filter1d(th, n * 0.03, mode="nearest") * thick; k0 = 0.80 if front else 0.72; ch = ch * np.sqrt(np.clip(1 - (np.clip(u - k0, 0, 1) / (1.004 - k0)) ** 2.2, 0, 1))      # rounded tip
        a = np.arange(m) / m * TAU; c = np.cos(a); z = np.sin(a)
        s.oy = c[None] * ch[:, None] * 0.5; prof = np.abs(z) ** 0.85 * np.sign(z) * (0.62 + 0.38 * c) ; s.oz = prof[None] * th[:, None] * 0.5
        s.oy = s.oy + (np.sin(u[:, None] * 60) * 0.018 + np.sin(u[:, None] * 23 + 1) * 0.03) * (c[None] < -0.6) * ss(0.25, 0.5, u)[:, None]      # worn trailing edge
        rest = np.stack([np.broadcast_to(u[:, None] * L, s.oy.shape), s.oy + s.yc[:, None], s.oz * 2.0 + side * 3], -1); lead = ss(0.15, 0.95, np.broadcast_to(c[None], s.oy.shape))
        s.oz = s.oz + 0.018 * (fbm(rest.reshape(-1, 3), 3.0, seed, 4).reshape(s.oy.shape) - 0.5) * 2 * np.sign(s.oz)
        s.cx = np.gradient(s.yc, u) / L
        f = gridf(n, m, True); f = f if side > 0 else f[:, ::-1]; s.ob = rows(np.zeros((n * m, 3)), f, "flipper", mat, parent)
        R = rest.reshape(-1, 3); le = lead.reshape(-1); top = ss(-0.3, 0.5, np.broadcast_to(z[None], s.oy.shape)).reshape(-1)
        n1 = fbm(R, 1.1, seed + 3, 4); col = kit.mix([0.52, 0.45, 0.30], [0.085, 0.105, 0.075], top); col = kit.mix(col, [0.16, 0.13, 0.07], le * 0.6); col = col * (0.65 + 0.8 * n1)[:, None]
        moss = ss(0.52, 0.66, fbm(R, 1.7, seed + 5, 5)) * top * ss(0.75, 0.1, np.repeat(u, m)); col = kit.mix(col, [0.10, 0.17, 0.03], moss * 0.85)
        kit.set_colour(s.ob, col); s.ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", R.astype(np.float32).ravel())
        s.pick = np.random.default_rng(seed)
    def pose(s, t):
        u = s.u; du = np.gradient(u)
        if s.front:
            ph = beat(t - 0.115 * u ** 1.25); th = np.radians(-9 + 37 * np.cos(ph) * (0.80 + 0.35 * u)); vel = -np.sin(ph); tw = np.radians(-27 * vel * (0.25 + 0.9 * u) + 4); sw = np.radians(-9 - 13 * np.sin(beat(t - 0.05 * u) + 0.5))
        else:
            ph = TAU * (t - 0.22 - 0.12 * u); th = np.radians(-14 + 13 * np.cos(ph) * (0.5 + 0.9 * u)); tw = np.radians(-12 * np.sin(ph) * u); sw = np.radians(-28 + 7 * np.sin(ph) + 0 * u)
        # span tangent: flap about the body axis, sweep about the vertical, plus the blade's own planform curve
        dx = np.cos(th) * np.cos(sw); dz = np.sin(th); dy = np.sin(sw) * np.cos(th) + s.cx
        P = np.stack([dx, dy, dz], 1) * s.L * du[:, None]; P = np.cumsum(P, 0) - P[0]
        up = np.stack([-np.sin(th), 0 * th, np.cos(th)], 1); ch = np.stack([0 * th, np.ones_like(th), 0 * th], 1) + np.stack([-np.sin(sw), 0 * th, 0 * th], 1) * 0.8; ch = nrm(ch)
        c, sn = np.cos(tw)[:, None], np.sin(tw)[:, None]; C = ch * c + up * sn; U = up * c - ch * sn
        V = P[:, None] + C[:, None] * s.oy[..., None] + U[:, None] * s.oz[..., None]; V[..., 0] *= s.side; V = V + s.root
        s.V = V.reshape(-1, 3); s.ob.data.vertices.foreach_set("co", s.V.astype(np.float32).ravel()); s.ob.data.update(); return s.V

def streak_image(name, w, h, seed, thick):
    """Tileable (in v) falling-water texture: long streaks broken into clumps; alpha in every channel."""
    rng = np.random.default_rng(seed); k = np.fft.fftfreq(h)[:, None] * h; q = np.fft.fftfreq(w)[None] * w; out = 0
    for kv, ku, a in ((3.0, 26, 1.0), (7.0, 60, 0.8), (18, 120, 0.45), (2.0, 5, 0.9)):
        f = np.fft.fft2(rng.normal(size=(h, w))) * np.exp(-(k / kv) ** 2 - (q / ku) ** 2); g = np.real(np.fft.ifft2(f)); out = out + a * g / g.std()
    out = out / 1.6; a = 1 / (1 + np.exp(-(out + thick) * 2.4)); im = bpy.data.images.new(name, w, h, float_buffer=True); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.repeat(a[..., None], 4, 2).astype(np.float32).ravel()); im.update(); return im

def build(preview=False):
    sc = bpy.context.scene; rng = np.random.default_rng(12); q = 0.55 if preview else 1.0
    body = bpy.data.objects.new("body", None); sc.collection.objects.link(body)
    # ------------------------------------------------------------------ shell
    nph = int(1300 * q); nr1 = int(110 * q); nr2 = int(90 * q); ph = np.arange(nph) / nph * TAU
    r1 = 1 - (np.linspace(0, 1, nr1) ** 1.0) * 0.30; r2 = 1 - np.linspace(0, 1, nr2) ** 1.4
    rho = np.concatenate([r1[::-1], r2[1:]]); top = np.concatenate([np.ones(nr1), np.zeros(nr2 - 1)]); zz = np.where(top > 0, ztop(rho), -1.20 * (1 - rho ** 5) ** 0.8 - 0.16 * ss(1.0, 0.985, rho))
    RH, PH = np.meshgrid(rho, ph, indexing="ij"); Z = np.repeat(zz[:, None], nph, 1); T_ = np.repeat(top[:, None], nph, 1)
    nm = 26; sm = (PH / TAU * nm) % 1; edge = np.minimum(sm, 1 - sm); mr = 0.925                                    # marginal scutes: one row of 26
    flare = 1 + 0.030 * ss(0.9, 1.0, RH) * (np.sin(np.pi * sm) ** 0.7 - 0.4)
    nc = 13; sc2 = (PH / TAU * nc + 0.25) % 1; e2 = np.minimum(sc2, 1 - sc2)
    arc = np.hypot(AX * np.sin(PH), BY * np.cos(PH)); d_m = edge * arc * TAU / nm; d_r = np.abs(RH - mr) * 4.5; d_c = e2 * arc * TAU / nc
    dline = np.where(RH > mr, np.minimum(d_m, d_r), np.minimum(d_c, d_r)); groove = ss(0.075, 0.0, dline) * T_
    X, Y = plan(RH, PH); X, Y = X * flare, Y * flare; P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    lump = (fbm(P, 1.6, 31, 5) - 0.5).reshape(RH.shape); ringd = np.where(RH > mr, np.sin(d_m * 60) * 0.5, np.sin(np.minimum(d_c, d_r) * 48) * 0.5) * ss(0.02, 0.1, dline)      # growth rings
    puff = np.minimum(dline, 0.35) / 0.35
    Z = Z + T_ * (0.10 * puff ** 0.6 - 0.10 * groove + 0.012 * ringd) + 0.10 * lump; P[:, 2] = Z.ravel()
    shell = rows(P, gridf(len(rho), nph, True)[:, ::-1], "shell", None, body)
    fnn = np.array([p.normal.z for p in shell.data.polygons[5:6]]); 
    if fnn[0] < 0: shell.data.flip_normals()
    amber, dark = np.array([0.42, 0.17, 0.035]), np.array([0.050, 0.026, 0.014])
    u_ = np.where(RH > mr, sm - 0.5, sc2 - 0.5); v_ = np.where(RH > mr, (RH - mr) / 0.075, (mr - RH) / 0.2); ang = np.arctan2(u_, v_ + 0.25)
    st = fbm(np.stack([ang.ravel() * 7, (np.floor(PH / TAU * nm) * 3.1).ravel(), v_.ravel() * 0.7], 1), 2.2, 8, 4); streak = ss(0.42, 0.62, st)
    c = kit.mix(dark, amber, streak * 0.85) * (0.7 + 0.7 * fbm(P, 4, 9, 4))[:, None]; c = c * (1 - 0.75 * groove.ravel())[:, None]
    pale = np.array([0.50, 0.38, 0.20]); c = np.where((T_.ravel() > 0)[:, None], c, pale * (0.55 + 0.7 * fbm(P, 1.5, 10, 5))[:, None])
    drip = fbm(np.stack([(PH * 9).ravel(), RH.ravel() * 2.2, 0 * RH.ravel()], 1), 1.6, 13, 5); moss = np.clip(ss(0.50, 0.60, drip + 0.95 * (0.90 - RH.ravel()) + 0.14 * groove.ravel()), 0, 1) * (T_.ravel() > 0)
    mcol = kit.mix([0.030, 0.055, 0.012], [0.11, 0.135, 0.030], fbm(P, 6, 14, 4)); c = kit.mix(c, mcol, moss); kit.set_colour(shell, c); kit.set_attr(shell, 0.38 + 0.5 * moss, "rgh")
    m = kit.skin("shell_m", rough=0.4, sss=0, coat=0.10, coat_rough=0.25, rough_attr="rgh"); kit.add_bump(m, "noise", 14, 0.5, 0.03, detail=6); shell.data.materials.append(haze(m, low=0.35))

    # ------------------------------------------------------------------ island terrain
    nx, ny = int(820 * q), int(1000 * q); gx, gy = np.linspace(-3.75, 3.75, nx), np.linspace(-4.75, 4.75, ny); GX, GY = np.meshgrid(gx, gy, indexing="ij"); h, rh, ph_, ins = terrain(GX.ravel(), GY.ravel())
    HG = h.reshape(nx, ny); dzx, dzy = np.gradient(HG, gx, gy); slope = np.hypot(dzx, dzy).ravel(); nz = 1 / np.sqrt(1 + slope ** 2); V = np.stack([GX.ravel(), GY.ravel(), h], 1)
    f = gridf(nx, ny); keep = (ins[f] > -0.05).any(1); f = f[keep]; land = rows(V, f, "land", None, body)
    if land.data.polygons[len(land.data.polygons) // 2].normal.z < 0: land.data.flip_normals()
    n5 = fbm(V, 5.0, 40, 5); n1 = fbm(V, 1.2, 41, 5); strata = ss(0.25, 0.75, fbm(np.stack([V[:, 0] * 0.35, V[:, 1] * 0.35, V[:, 2] * 6], 1), 1.9, 42, 5))
    rock = kit.mix([0.13, 0.095, 0.085], [0.34, 0.26, 0.21], strata) * (0.6 + 0.8 * n5)[:, None]; grass = kit.mix([0.060, 0.105, 0.018], [0.20, 0.21, 0.045], n1 * 0.8 + n5 * 0.4)
    c = kit.mix(rock, grass, ss(0.40, 0.62, nz + 0.25 * (n5 - 0.5)) * ss(2.85, 2.2, h + 0.6 * (n1 - 0.5)))
    snow = ss(0.42, 0.56, nz + 0.30 * (n5 - 0.5) + 0.13 * (h - 3.0)) * ss(2.25, 2.75, h + 0.9 * (n1 - 0.5)); c = kit.mix(c, [0.86, 0.88, 0.94], snow)
    shore = ss(ZL + 0.055, ZL + 0.01, h) * (np.hypot((V[:, 0] - LAKE[0]) / 0.72, V[:, 1] - LAKE[1]) < 1.5); c = kit.mix(c, [0.42, 0.33, 0.20], shore * 0.8)
    kit.set_colour(land, c); land.data.materials.append(vcol_mat("land_m", 0.9, (30, 0.6, 0.02), 0.2))
    from scipy.interpolate import RegularGridInterpolator
    hi_ = RegularGridInterpolator((gx, gy), HG, bounds_error=False, fill_value=-9); si_ = RegularGridInterpolator((gx, gy), slope.reshape(nx, ny), bounds_error=False, fill_value=9)

    # ------------------------------------------------------------------ lake
    a = np.linspace(0, TAU, 97)[:-1]; lv = np.concatenate([[[LAKE[0], LAKE[1], ZL]], np.stack([LAKE[0] + np.cos(a) * 1.0, LAKE[1] + np.sin(a) * 1.35, np.full(96, ZL)], 1)])
    lake = rows(lv, [(0, 1 + i, 1 + (i + 1) % 96) for i in range(96)], "lake", None, body); lm, N, L = kit._new_mat("lake_m"); b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.02, 0.10, 0.12, 1); b.inputs["Roughness"].default_value = 0.06; b.inputs["Specular IOR Level"].default_value = 0.8
    kit.add_bump(lm, "noise", 30, 0.12, 0.01); lake.data.materials.append(haze(lm))

    # ------------------------------------------------------------------ forest: every tree is real geometry, all in one mesh
    def conifer(r_):
        vs, fs, cs = [], [], []; z0 = 0.12
        for k in range(4):
            rad, zb, zt = 0.27 * (1 - k * 0.21), z0 + k * 0.205, z0 + k * 0.205 + 0.36; o = len(vs); n_ = 7
            for j in range(n_): a = j / n_ * TAU + k * 0.5 + r_.normal() * 0.12; rr = rad * r_.uniform(0.75, 1.2); vs.append((rr * math.cos(a), rr * math.sin(a), zb + r_.uniform(-0.03, 0.02))); cs.append(0.55 + 0.1 * k)
            vs.append((0, 0, zt)); cs.append(1.25)
            fs += [(o + j, o + (j + 1) % n_, o + n_) for j in range(n_)]
        return np.array(vs), np.array(fs), np.array(cs)
    def broad(r_):
        """A crown of leaf tufts: small ragged triangles standing off three lobes round a dark core."""
        n_ = 48 if preview else 84; lob = [(np.array([r_.normal() * 0.13, r_.normal() * 0.13, 0.36 + 0.13 * k]), r_.uniform(0.20, 0.27)) for k in range(3)]; vs, fs, cs = [], [], []
        for k in range(n_):
            c_, rr = lob[k % 3]; d_ = nrm(r_.normal(size=3)); d_[2] = abs(d_[2]) * 0.9 - 0.25; d_ = nrm(d_); p = c_ + d_ * rr * r_.uniform(0.72, 1.08); t1 = nrm(np.cross(d_ + r_.normal(size=3) * 0.7, r_.normal(size=3))); t2 = nrm(np.cross(d_ + r_.normal(size=3) * 0.5, t1)); s_ = r_.uniform(0.085, 0.145); o = len(vs)
            vs += [p + t1 * s_, p - t1 * s_ * 0.6 + t2 * s_ * 0.9, p - t1 * s_ * 0.5 - t2 * s_ * 0.9 - d_ * s_ * 0.5]; fs.append((o, o + 1, o + 2)); q_ = (0.30 + 1.0 * float(ss(-0.25, 1.0, d_[2]))) * r_.uniform(0.65, 1.35); cs += [q_, q_ * 0.85, q_ * 0.7]
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); v = np.array([x.co[:] for x in bm.verts]); f_ = np.array([[x.index for x in p.verts] for p in bm.faces]); bm.free()
        for c_, rr in lob: o = len(vs); vs += list(c_ + v * rr * 0.80); fs += [tuple(o + x for x in q_) for q_ in f_]; cs += [0.28] * len(v)
        return np.array(vs), np.array(fs), np.array(cs)
    r_ = np.random.default_rng(3); protos = [conifer(r_) for _ in range(5)] + [broad(r_) for _ in range(5)]
    nt = int((9000 if preview else 36000)); x, y = r_.uniform(-3.5, 3.5, nt * 4), r_.uniform(-4.5, 4.5, nt * 4); hh = hi_((x, y)); sl = si_((x, y)); rr, pp = unplan(x, y); ins2 = rho_edge(pp) - rr
    dens = fbm(np.stack([x, y, 0 * x], 1), 1.3, 60, 4); ok = (ins2 > 0.008) & (sl < np.where(ins2 < 0.12, 12.0, 4.2)) & (hh < 2.55 + 0.7 * (dens - 0.5)) & (r_.random(nt * 4) < ss(0.22, 0.44, dens) + 0.15 + 0.5 * (ins2 < 0.09))
    ok &= x < 1.6; ok &= np.hypot((x - VIL[0]) / 0.60, (y - VIL[1]) / 0.78) > 1.0; ok &= (np.hypot((x - LAKE[0]) / 0.74, y - LAKE[1]) > 1.10) & (np.hypot((x - VIL[0] + 0.45) / 0.55, (y - VIL[1]) / 0.70) > 1.0) & ~((x < LAKE[0]) & (np.abs(y - LAKE[1]) < 0.75) & (hh > ZL - 0.12))
    for fp, r0, w in FALLS: ok &= ~((np.abs(np.angle(np.exp(1j * (pp - fp)))) * np.hypot(x, y) < w * 0.75) & (rr > r0 - 0.08))
    x, y, hh = x[ok][:nt], y[ok][:nt], hh[ok][:nt]; nt = len(x); print(f"{nt} trees", flush=True)
    kind = np.where(r_.random(nt) < ss(1.3, 2.1, hh) * 0.75 + 0.22, r_.integers(0, 5, nt), r_.integers(5, 10, nt)); size = 0.128 * r_.uniform(0.55, 1.40, nt) * (1 - 0.30 * ss(1.9, 2.7, hh)); yaw = r_.uniform(0, TAU, nt); warm = r_.random(nt)
    VS, FS, CS = [], [], []; off = 0
    for k, (v, f_, s_) in enumerate(protos):
        i = np.where(kind == k)[0]; c_, s2 = np.cos(yaw[i]), np.sin(yaw[i]); sx = size[i] * r_.uniform(0.85, 1.15, len(i))
        p = np.stack([(v[None, :, 0] * c_[:, None] - v[None, :, 1] * s2[:, None]) * sx[:, None], (v[None, :, 0] * s2[:, None] + v[None, :, 1] * c_[:, None]) * sx[:, None], v[None, :, 2] * size[i][:, None] * (1.25 if k < 5 else 1.0) - 0.01], -1) + np.stack([x[i], y[i], hh[i]], 1)[:, None]
        VS.append(p.reshape(-1, 3)); FS.append((f_[None] + (np.arange(len(i)) * len(v))[:, None, None] + off).reshape(-1, 3)); off += len(i) * len(v)
        base = kit.mix([0.022, 0.060, 0.022], [0.055, 0.10, 0.030], warm[i]) if k < 5 else np.where((warm[i] > 0.90)[:, None], kit.mix([0.46, 0.20, 0.035], [0.50, 0.33, 0.06], r_.random(len(i))), kit.mix([0.085, 0.165, 0.030], [0.25, 0.29, 0.055], warm[i]))
        CS.append((base[:, None] * s_[None, :, None]).reshape(-1, 3))
    wood = rows(np.concatenate(VS), np.concatenate(FS), "forest", None, body, smooth=False); kit.set_colour(wood, np.concatenate(CS)); wood.data.materials.append(vcol_mat("forest_m", 0.9, None, 0.15))

    # ------------------------------------------------------------------ village: gabled houses with lit windows, and a chapel
    hv, hf, hc, hm_ = [], [], [], []
    def quad(p, col, mi): o = len(hv); hv.extend(p); hf.append(tuple(range(o, o + len(p)))); hc.extend([col] * len(p)); hm_.append(mi)
    def house(px, py, pz, yaw, w, l, hgt, roof, wall, rc, chim=True, spire=0):
        R = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]); o = np.array([px, py, pz]); T = lambda *p: tuple(R @ np.array(p) + o); a_, b_ = w / 2, l / 2; ov = 0.012
        for (x0, y0), (x1, y1) in (((-a_, -b_), (a_, -b_)), ((a_, -b_), (a_, b_)), ((a_, b_), (-a_, b_)), ((-a_, b_), (-a_, -b_))): quad([T(x0, y0, -0.05), T(x1, y1, -0.05), T(x1, y1, hgt), T(x0, y0, hgt)], wall, 0)
        for s in (-1, 1): quad([T(-a_, s * b_, hgt), T(a_, s * b_, hgt), T(0, s * b_, hgt + roof)], wall, 0); quad([T(s * (a_ + ov), -b_ - ov, hgt - ov), T(s * (a_ + ov), b_ + ov, hgt - ov), T(0, b_ + ov, hgt + roof + 0.004), T(0, -b_ - ov, hgt + roof + 0.004)], rc, 0)
        ww, wh = 0.017, 0.024; e = 0.0015
        for s in (-1, 1):
            for yy in np.arange(-b_ + 0.026, b_ - 0.016, 0.042): 
                if rng.random() < 0.8: z = hgt * 0.45; quad([T(s * (a_ + e), yy - ww / 2, z), T(s * (a_ + e), yy + ww / 2, z), T(s * (a_ + e), yy + ww / 2, z + wh), T(s * (a_ + e), yy - ww / 2, z + wh)], (1, 0.55, 0.15), 1)
            for xx in (-a_ * 0.45, a_ * 0.45): z = hgt * 0.45; quad([T(xx - ww / 2, s * (b_ + e), z), T(xx + ww / 2, s * (b_ + e), z), T(xx + ww / 2, s * (b_ + e), z + wh), T(xx - ww / 2, s * (b_ + e), z + wh)], (1, 0.55, 0.15), 1)
            quad([T(-ww / 2, s * (b_ + e), hgt * 1.05), T(ww / 2, s * (b_ + e), hgt * 1.05), T(ww / 2, s * (b_ + e), hgt * 1.05 + wh * 0.8), T(-ww / 2, s * (b_ + e), hgt * 1.05 + wh * 0.8)], (1, 0.55, 0.15), 1)
        if spire:
            q_ = w * 0.36
            for (x0, y0), (x1, y1) in (((-q_, -q_), (q_, -q_)), ((q_, -q_), (q_, q_)), ((q_, q_), (-q_, q_)), ((-q_, q_), (-q_, -q_))): quad([T(x0, y0 - b_, 0), T(x1, y1 - b_, 0), T(x1, y1 - b_, spire), T(x0, y0 - b_, spire)], wall, 0); quad([T(x0 * 1.15, y0 * 1.15 - b_, spire), T(x1 * 1.15, y1 * 1.15 - b_, spire), T(0, -b_, spire * 1.75)], rc, 0)
    placed = []; vr = np.random.default_rng(4); roofs = [(0.36, 0.10, 0.05), (0.30, 0.12, 0.07), (0.16, 0.10, 0.10), (0.42, 0.17, 0.07)]; walls = [(0.62, 0.52, 0.40), (0.70, 0.62, 0.52), (0.48, 0.36, 0.25)]
    for _ in range(4000):
        px, py = VIL + vr.uniform(-1, 1, 2) * [0.62, 0.92]; w, l = vr.uniform(0.060, 0.085), vr.uniform(0.085, 0.13)
        if np.hypot((px - VIL[0]) / 0.62, (py - VIL[1]) / 0.9) > 1 or any(math.hypot(px - a_[0], py - a_[1]) < 0.165 for a_ in placed): continue
        z = float(hi_((px, py)))
        if z < ZL + 0.03 or float(si_((px, py))) > 0.8 or float(unplan(np.array(px), np.array(py))[0]) > 0.82: continue
        placed.append((px, py)); first = len(placed) == 1; house(px, py, z, vr.choice([0.3, 0.3 + math.pi / 2]) + vr.normal() * 0.25, w * 1.45, l * 1.45, vr.uniform(0.075, 0.115), vr.uniform(0.060, 0.080), walls[vr.integers(3)], roofs[vr.integers(4)], spire=0.32 if first else 0)
        if len(placed) >= 46: break
    print(f"{len(placed)} houses", flush=True)
    vil = rows(hv, [f_ for f_ in hf if 0] or [(0, 1, 2)], "tmp"); bpy.data.objects.remove(vil); vme = bpy.data.meshes.new("village"); vme.from_pydata([tuple(map(float, p)) for p in hv], [], hf); vme.update(); vil = bpy.data.objects.new("village", vme); sc.collection.objects.link(vil); vil.parent = body
    kit.set_colour(vil, np.array(hc)); wm, N, L = kit._new_mat("window"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.50, 0.14, 1); em.inputs[1].default_value = 30; L.new(em.outputs[0], N["Material Output"].inputs["Surface"])
    vme.materials.append(vcol_mat("house_m", 0.8)); vme.materials.append(wm); vme.polygons.foreach_set("material_index", np.array(hm_, np.int32))
    for px, py in ((-0.15, -0.35), (-0.1, 0.35)):
        l_ = bpy.data.lights.new("lamp", "POINT"); l_.energy = 1.6; l_.color = (1.0, 0.55, 0.2); l_.shadow_soft_size = 0.08; o = bpy.data.objects.new("lamp", l_); sc.collection.objects.link(o); o.parent = body; o.location = (VIL[0] + px, VIL[1] + py, ZL + 0.42)

    # ------------------------------------------------------------------ hanging moss and roots under the island edge and the rim
    nv = 2500 if preview else 7000; a = r_.uniform(0, TAU, nv); lvl = r_.random(nv) < 0.45; rr = np.where(lvl, 0.995, rho_edge(a) - 0.004); xx, yy = plan(rr, a); clump = ss(0.45, 0.65, kit.vnoise(np.stack([a * 6, 0 * a, 0 * a], 1), 1.5, 5, 3)); k = r_.random(nv) < clump * 0.9 + 0.08
    rt = np.stack([xx, yy, np.where(lvl, 0.0, ztop(rr) + 0.10)], 1)[k]; a, lvl = a[k], lvl[k]; n_ = len(rt); out = np.stack([np.cos(a), np.sin(a), 0 * a], 1); cl = kit.mix([0.035, 0.075, 0.012], [0.14, 0.20, 0.03], r_.random(n_))
    vm = vcol_mat("vine_m", 0.8); vines = kit.strands("vines", rt, nrm(out * 0.5 + np.array([0, 0, -0.55]) + r_.normal(size=(n_, 3)) * 0.15), np.where(lvl, 0.55, 0.32) * r_.uniform(0.3, 1.3, n_), 0.008, vm, cl, segs=5, droop=0.55, tip=0.3, parent=body)

    # ------------------------------------------------------------------ head and neck
    E = kit.ellipsoid; B = kit.Body(); hz = -0.15
    B.tube([(0, 3.6, -0.55), (0, 4.9, -0.45), (0, 5.9, -0.22), (0, 6.8, 0.0)], [0.95, 0.86, 0.72, 0.68], "neck", 0, 0.3)
    B.add(E((0, 7.35, 0.13), (0.82, 1.12, 0.70), (-6, 0, 0)), "head", 0.35); B.add(E((0, 8.10, -0.03), (0.52, 0.72, 0.46), (-14, 0, 0)), "head", 0.35)
    B.add(E((0, 8.62, -0.20), (0.24, 0.30, 0.34), (-28, 0, 0)), "beak", 0.22); B.add(E((0, 7.55, -0.42), (0.60, 0.95, 0.26), (-4, 0, 0)), "jaw", 0.14)
    for s in (-1, 1):
        B.add(E((s * 0.52, 7.70, 0.40), (0.26, 0.46, 0.17), (-10, s * 24, s * -10)), "brow", 0.14); B.add(E((s * 0.60, 7.05, -0.12), (0.30, 0.62, 0.36)), "cheek", 0.25)
        B.sub(kit.sphere((s * 0.685, 7.84, 0.205), 0.200), 0.05)
        B.sub(E((s * 0.10, 8.80, 0.02), (0.035, 0.06, 0.035)), 0.02)
        B.sub(kit.cone((s * 0.36, 8.62, -0.42), (s * 0.72, 7.35, -0.30), 0.028, 0.022), 0.05)                       # the line of the mouth
    B.sub(kit.cone((-0.36, 8.62, -0.42), (0.36, 8.62, -0.42), 0.026, 0.026), 0.04)
    hm = skin_mat("skin_head", 3.4); hd, HV, HN = kit.mesh("head", B, 0.055 if preview else 0.030, 6, parent=body)
    lab = B.labels(HV, 0.08); beak = lab["beak"] * ss(8.35, 8.6, HV[:, 1]); nk = ss(6.9, 5.8, HV[:, 1]); up = ss(-0.45, 0.35, HN[:, 2])
    wr = np.sin(HV[:, 1] * 17 + 2.5 * fbm(HV, 1.6, 4, 3) * 3) * nk; HV = HV + HN * (0.022 * wr + 0.03 * (fbm(HV, 3.5, 6, 4) - 0.5))[:, None]
    c = kit.mix([0.55, 0.47, 0.31], [0.095, 0.115, 0.080], up); c = kit.mix(c, [0.20, 0.17, 0.11], nk * 0.55); c = c * (0.6 + 0.85 * fbm(HV, 1.3, 7, 5))[:, None]; c = c * (1 - 0.25 * nk * (0.5 - 0.5 * wr))[:, None]; c = kit.mix(c, [0.23, 0.17, 0.09], beak * 0.9)
    ms = ss(0.50, 0.64, fbm(HV, 1.5, 17, 5)) * ss(0.35, 0.85, HN[:, 2]) * ss(8.2, 7.2, HV[:, 1]); c = kit.mix(c, [0.10, 0.17, 0.03], ms * 0.9); kit.set_colour(hd, c)
    hd.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (HV * [1, 0.85, 1]).astype(np.float32).ravel()); hd.data.materials.append(hm)
    PIV = np.array([0, 4.6, -0.45])
    def head_def(P, t, vec=False):
        """Neck bend: yaw, nod and roll grow along the neck; the far end answers late."""
        w = ss(4.3, 7.0, P[:, 1]); lag = t - 0.05 * w; y = np.radians(8.0) * np.sin(TAU * lag + 0.3) + math.radians(-7); n_ = np.radians(5.0) * np.sin(TAU * lag - 1.9) + math.radians(3); y, n_, r = y * w, n_ * w, np.radians(4) * np.sin(TAU * lag + 1.2) * w
        q_ = P - PIV; x1, z1 = q_[:, 0] * np.cos(r) + q_[:, 2] * np.sin(r), -q_[:, 0] * np.sin(r) + q_[:, 2] * np.cos(r); y2, z2 = q_[:, 1] * np.cos(n_) - z1 * np.sin(n_), q_[:, 1] * np.sin(n_) + z1 * np.cos(n_)
        return np.stack([x1 * np.cos(y) - y2 * np.sin(y), x1 * np.sin(y) + y2 * np.cos(y), z2], 1) + PIV
    eyes = []
    for s in (-1, 1):
        o = kit.eye("eye", (0, 0, 0), 0.185, (0, 1, 0), iris=((0.50, 0.30, 0.07), (0.14, 0.065, 0.02)), pupil="round", pupil_size=0.42, sclera=(0.05, 0.03, 0.02), iris_size=0.62, seed=2); eyes.append((o, np.array([s * 0.665, 7.84, 0.205]), nrm(np.array([s * 0.90, 0.40, 0.02]))))
    lids = []
    for s in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=0.212); me = bpy.data.meshes.new("lid"); 
        for v in [v for v in bm.verts if v.co.z < -0.01]: bm.verts.remove(v)
        bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); o = bpy.data.objects.new("lid", me); sc.collection.objects.link(o); co = np.array([v.co[:] for v in me.vertices]); kit.set_colour(o, np.array([0.17, 0.16, 0.10]) * (0.6 + 0.8 * fbm(co, 14, 3, 3))[:, None])
        me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (co * 3).astype(np.float32).ravel()); me.materials.append(hm); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = 0.03; lids.append(o)

    # ------------------------------------------------------------------ flippers, tail, barnacles
    fm = skin_mat("skin_flip", 3.0); nn_, mm_ = (100, 40) if preview else (260, 96)
    fl = [Flipper(s, (s * 2.75, 2.85, -0.62), 6.3, 1.12, 1.15, True, fm, body, nn_, mm_, 5 + s) for s in (-1, 1)] + [Flipper(s, (s * 2.0, -3.9, -0.65), 2.7, 1.0, 1.1, False, fm, body, nn_ // 2, mm_, 15 + s) for s in (-1, 1)]
    TB = kit.Body(); TB.tube([(0, -4.4, -0.55), (0, -5.4, -0.55), (0, -6.0, -0.70)], [0.42, 0.20, 0.03], "t", 0, 0.1); tl, TV, TN = kit.mesh("tail", TB, 0.05, 4, parent=body); kit.set_colour(tl, np.tile([0.12, 0.12, 0.08], (len(TV), 1))); tl.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", TV.astype(np.float32).ravel()); tl.data.materials.append(fm)
    nb = 9; pa = np.arange(nb) / nb * TAU; prof = [(1.0, 0.0), (0.82, 0.45), (0.52, 0.85), (0.36, 0.80), (0.28, 0.45)]
    bv = np.array([(r * math.cos(a_) * (1 + 0.12 * (j % 2)), r * math.sin(a_) * (1 + 0.12 * (j % 2)), z) for r, z in prof for j, a_ in enumerate(pa)]); bf = gridf(len(prof), nb, True); btone = np.repeat([0.9, 1.0, 1.15, 0.5, 0.12], nb)
    def frames_from(nv_): t1 = nrm(np.cross(nv_, np.where(np.abs(nv_[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]))); return t1, np.cross(nv_, t1)
    # colonies on the shell margin (rigid) and on head and flippers (carried by the skin)
    def colony(P_, N_, k, seed, size): 
        g = np.random.default_rng(seed); cs = g.choice(len(P_), k // 14 + 1); d2 = np.min(np.linalg.norm(P_[:, None] - P_[cs][None], axis=2), 1) if len(P_) < 60000 else np.zeros(len(P_)); i = np.argsort(d2 + g.random(len(P_)) * 0.45)[:k * 3]; i = g.permutation(i)
        keep_, out_ = [], []
        for j in i:
            if all(np.linalg.norm(P_[j] - P_[o]) > size * 1.7 for o in keep_[-60:]): keep_.append(j)
            if len(keep_) >= k: break
        return np.array(keep_), size * g.uniform(0.5, 1.35, len(keep_))
    def barn_mesh(P_, N_, sz): t1, t2 = frames_from(N_); return (P_[:, None] + sz[:, None, None] * (t1[:, None] * bv[None, :, :1] + t2[:, None] * bv[None, :, 1:2] + N_[:, None] * bv[None, :, 2:3])).reshape(-1, 3)
    bmat = vcol_mat("barnacle_m", 0.75, (30, 0.4, 0.01)); smp = np.random.default_rng(6)
    SP = P; msk = np.where((T_.ravel() > 0) & (RH.ravel() > 0.955))[0]; msk = smp.choice(msk, 5000); shN = np.empty(len(shell.data.vertices) * 3); shell.data.vertices.foreach_get("normal", shN); shN = shN.reshape(-1, 3)
    k_, sz = colony(SP[msk], None, 110, 1, 0.040); bsh = rows(barn_mesh(SP[msk][k_], shN[msk][k_], sz), np.concatenate([bf + i * len(bv) for i in range(len(k_))]), "barn_shell", bmat, body); kit.set_colour(bsh, np.tile((np.array([0.30, 0.25, 0.19])[None] * btone[:, None]), (len(k_), 1)))
    carried = []
    for ob_, getter, sel, num, seed in [(fl[0].ob, lambda: fl[0].V, None, 90, 2), (fl[1].ob, lambda: fl[1].V, None, 60, 3), (hd, None, None, 70, 4)]:
        if getter: V0 = getter if False else fl[0 if seed == 2 else 1].pose(0.0); mm = mm_; uu = np.repeat(np.linspace(0, 1, nn_), mm); cc = np.cos(np.tile(np.arange(mm) / mm * TAU, nn_)); ii = np.where((uu > 0.08) & (uu < 0.62) & (cc > 0.55))[0]
        else: V0 = HV; ii = np.where((HN[:, 2] > 0.2) & (HV[:, 1] > 5.3) & (HV[:, 1] < 7.4))[0]
        ii = smp.choice(ii, min(3000, len(ii)), replace=False); k_, sz = colony(V0[ii], None, num, seed, 0.042); o = rows(np.zeros((len(k_) * len(bv), 3)), np.concatenate([bf + i * len(bv) for i in range(len(k_))]), "barn", bmat, body); kit.set_colour(o, np.tile((np.array([0.30, 0.26, 0.20])[None] * btone[:, None]), (len(k_), 1))); carried.append((o, ob_, ii[k_], sz))

    # ------------------------------------------------------------------ waterfalls: ribbons whose lower parts remember where the shell was
    falls = []; ims = [streak_image("fall0", 256, 512, 1, 0.35), streak_image("fall1", 256, 512, 2, -0.25)]
    def fall_mat(im, speed):
        m, N, L = kit._new_mat("fall"); b = N["Principled BSDF"]; uv = N.new("ShaderNodeUVMap"); uv.uv_map = "uv"; mp = N.new("ShaderNodeMapping"); L.new(uv.outputs[0], mp.inputs[0]); tx = N.new("ShaderNodeTexImage"); tx.image = im; tx.extension = "REPEAT"; L.new(mp.outputs[0], tx.inputs[0])
        den = attr(N, "dens"); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY_ADD"; mu.inputs[1].default_value = 1.0; L.new(tx.outputs[0], mu.inputs[0]); L.new(den.outputs["Fac"], mu.inputs[2]); cl = N.new("ShaderNodeMapRange"); cl.interpolation_type = "SMOOTHSTEP"; cl.inputs["From Min"].default_value = 0.30; cl.inputs["From Max"].default_value = 1.05; L.new(mu.outputs[0], cl.inputs["Value"])
        d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (0.90, 0.94, 0.97, 1); tr = N.new("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (0.95, 0.95, 0.95, 1); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.5; L.new(d.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
        tp = N.new("ShaderNodeBsdfTransparent"); m2 = N.new("ShaderNodeMixShader"); L.new(cl.outputs[0], m2.inputs[0]); L.new(tp.outputs[0], m2.inputs[1]); L.new(mx.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], N["Material Output"].inputs["Surface"]); haze(m, low=0.0, mx=0.9)
        # haze would paint the holes too: rebuild as transparent outside the water
        ms = N["Material Output"].inputs["Surface"].links[0].from_node; hz_em = ms.inputs[2].links[0].from_socket; m3 = N.new("ShaderNodeMixShader"); L.new(ms.inputs[0].links[0].from_socket, m3.inputs[0]); L.new(mx.outputs[0], m3.inputs[1]); L.new(hz_em, m3.inputs[2]); L.new(m3.outputs[0], m2.inputs[2]); L.new(m2.outputs[0], N["Material Output"].inputs["Surface"])
        m.use_transparent_shadow = False; return m, mp, speed
    fmats = [fall_mat(ims[0], 5), fall_mat(ims[1], 8)]; NA, NC = 130, 13; TILE = 2.6
    for i, (fp, r0, w) in enumerate(FALLS):
        for lay in (0, 1):
            r_in = np.linspace(r0 - 0.05, 1.012, 46); xy = fall_xy(fp, r_in); z = stream_z(r_in, i) + 0.012 + 0.03 * lay; z = np.where(r_in > 0.86, ztop(np.minimum(r_in, 1)) + 0.10 + 0.03 * lay, z); z = np.minimum.accumulate(z); path = np.concatenate([xy, z[:, None]], 1)
            d0 = nrm(path[-1:] - path[-6:-5])[0]; d0[2] = min(d0[2], -0.15); tt = np.linspace(0, 1, NA - 46 + 1)[1:]; sf = tt * 1.55; v0 = 0.95 + 0.25 * lay; fall_ = path[-1] + np.stack([d0[0] * v0 * sf * 0.8, d0[1] * v0 * sf * 0.8, d0[2] * v0 * sf - 1.85 * sf ** 2], 1); path = np.concatenate([path, fall_])
            seg_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); side = nrm(np.array([-math.sin(fp) * AX, math.cos(fp) * BY, 0])); fr = np.clip((np.arange(NA) - 45) / (NA - 46), 0, 1)
            wd = w * (0.75 + 0.25 * np.sin(seg_ * 3 + i)) * (1 + 0.9 * fr) * (1.0 + 0.15 * lay); cv_ = np.linspace(-1, 1, NC); PT = path[:, None] + side[None, None] * (cv_[None] * wd[:, None] * 0.5)[..., None]
            od = np.array([math.cos(fp), math.sin(fp), 0]); PT += od * (((1 - cv_[None] ** 2) * 0.07 + 0.03 * np.sin(cv_[None] * 9 + i + lay * 2)) * (0.3 + fr[:, None]))[..., None]
            me = rows(PT.reshape(-1, 3), gridf(NA, NC), "fall", fmats[lay][0]); uvl = me.data.uv_layers.new(name="uv"); li = np.empty(len(me.data.loops), np.int32); me.data.loops.foreach_get("vertex_index", li); UV = np.stack([np.tile(cv_ * 0.5 + 0.5, NA) * min(1.0, w * 2.0) + i * 0.37, np.repeat(-seg_ / TILE, NC)], 1); uvl.data.foreach_set("uv", UV[li].astype(np.float32).ravel())
            dens = 0.42 * (1 - fr[:, None]) - 0.55 * np.abs(cv_[None]) ** 4 - 0.75 * ss(0.62, 1.0, fr)[:, None] - 0.15 * lay; kit.set_attr(me, dens.ravel(), "dens"); lagt = np.repeat(np.where(fr > 0, fr * 1.55 / 5.0, 0), NC); falls.append((me, PT.reshape(-1, 3), lagt))

    # ------------------------------------------------------------------ clouds: a few modelled cumulus heaps, instanced
    from scipy.spatial import cKDTree
    def cloud(seed, flat):
        g = np.random.default_rng(seed); B = kit.Body(); big = []
        for k in range(6): a_ = g.uniform(0, TAU); d_ = 0.62 * math.sqrt(g.random()) if k else 0.0; big.append((np.array([d_ * math.cos(a_) * 1.35, d_ * math.sin(a_), 0.02 + 0.10 * g.random()]), (0.62 - 0.42 * d_) * g.uniform(0.85, 1.15) * (1 - 0.25 * flat)))
        for c_, r in big: B.add(kit.sphere(c_, r), "c", 0.10)
        for _ in range(46):
            c_, r = big[g.integers(0, 6)]; v = nrm(g.normal(size=3)); v[2] = abs(v[2]) * (0.9 - 0.4 * flat); v = nrm(v); r2 = r * g.uniform(0.16, 0.46); B.add(kit.sphere(c_ + v * (r - r2 * 0.25), r2), "c", 0.05)
        B.cut(kit.box((0, 0, 1.25), (4, 4, 1.45)), 0.12); ob, V, Nv = kit.mesh("cloudp", B, 0.060 if preview else 0.034, 3)
        cav_ = np.zeros(len(V))
        for s_, amp, sd in ((3.4, 0.080, 1), (7.5, 0.030, 2), (18.0, 0.010, 3)):                                     # billows, coarse to fine, strong in some places and calm in others
            pts = np.random.default_rng(seed * 10 + sd).uniform(-2, 2, (int((4 * s_ * 0.55) ** 3), 3)); d_, _ = cKDTree(pts).query(V); d_ = d_ / (0.55 / (s_ * 0.55)); cav_ = cav_ + (1 - np.clip(d_, 0, 1.2)) * {1: 0.55, 2: 0.32, 3: 0.18}[sd]; am = 0.35 + 1.3 * ss(0.35, 0.65, fbm(V + seed, 1.7, sd, 2))
            V = V + Nv * (amp * am * (1 - np.clip(d_, 0, 1.3) ** 2))[:, None]; ob.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); ob.data.update(); N_ = np.empty(len(V) * 3); ob.data.vertices.foreach_get("normal", N_); Nv = N_.reshape(-1, 3)
        kit.set_attr(ob, np.clip(cav_, 0, 1.0), "cav"); return ob
    cm, N, L = kit._new_mat("cloud_m"); NT_ = N["Material Output"]
    def mth(op, *a):
        n = N.new("ShaderNodeMath"); n.operation = op
        for k, v in enumerate(a):
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L.new(v, n.inputs[k])
        return n.outputs[0]
    # Light inside a cloud goes round corners. A plain diffuse surface looks like plaster, so most of the light here is a wrapped
    # sun term on softened normals (gold, peach, mauve, blue), and only part is traced, which keeps the turtle's shadow.
    tc = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = 6.0; x.inputs["Detail"].default_value = 3; x.inputs["Roughness"].default_value = 0.6; L.new(tc.outputs["Object"], x.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.10; L.new(x.outputs[0], bp.inputs["Height"])
    dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L.new(bp.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = tuple(sun_dir()); sp = N.new("ShaderNodeSeparateXYZ"); L.new(bp.outputs[0], sp.inputs[0]); ge = N.new("ShaderNodeNewGeometry"); pz = N.new("ShaderNodeSeparateXYZ"); L.new(ge.outputs["Position"], pz.inputs[0]); cav = attr(N, "cav")
    hgt = N.new("ShaderNodeMapRange"); hgt.interpolation_type = "SMOOTHSTEP"
    for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (CLOUD_Z - 0.9, CLOUD_Z + 1.3, -0.30, 0.12)): hgt.inputs[k].default_value = v
    L.new(pz.outputs["Z"], hgt.inputs["Value"])
    lit = mth("ADD", mth("ADD", mth("MULTIPLY", dt.outputs["Value"], 0.52), mth("MULTIPLY", sp.outputs["Z"], 0.13)), mth("ADD", mth("MULTIPLY", cav.outputs["Fac"], 0.34), hgt.outputs[0])); lit = mth("ADD", lit, 0.26)
    cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; cr.color_ramp.interpolation = "B_SPLINE"
    st = [(0.0, (0.085, 0.10, 0.24)), (0.25, (0.20, 0.18, 0.34)), (0.43, (0.50, 0.30, 0.38)), (0.60, (1.05, 0.50, 0.38)), (0.80, (1.55, 0.80, 0.46)), (1.0, (2.2, 1.32, 0.86))]
    st = [(p, tuple(v / 2.2 for v in c)) for p, c in st]                         # a colour ramp clips above 1 (gold would turn teal): scale down, emit 2.2x
    el[0].position, el[0].color = 0.0, (*st[0][1], 1); el[1].position, el[1].color = 1.0, (*st[-1][1], 1)
    for p, c in st[1:-1]: el.new(p).color = (*c, 1)
    L.new(lit, cr.inputs[0]); em = N.new("ShaderNodeEmission"); L.new(cr.outputs[0], em.inputs[0]); em.inputs[1].default_value = 0.62 * 2.2
    d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1.0, 0.70, 0.78, 1); L.new(bp.outputs[0], d.inputs["Normal"]); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.27; L.new(em.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], NT_.inputs["Surface"]); haze(cm, dist=60, start=20)
    # vapour has no outline: each heap melts into what is behind it where it turns away from the camera, raggedly
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5; wn = N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 5.0; wn.inputs["Detail"].default_value = 6; L.new(tc.outputs["Object"], wn.inputs["Vector"])
    op = N.new("ShaderNodeMapRange"); op.interpolation_type = "SMOOTHSTEP"; op.inputs["From Min"].default_value = 0.16; op.inputs["From Max"].default_value = 0.88; L.new(mth("ADD", mth("SUBTRACT", 1.0, lw.outputs["Facing"]), mth("MULTIPLY", mth("SUBTRACT", wn.outputs[0], 0.5), 0.9)), op.inputs["Value"])
    lp = N.new("ShaderNodeLightPath"); al = mth("MAXIMUM", op.outputs[0], mth("SUBTRACT", 1.0, lp.outputs["Is Camera Ray"])); src = NT_.inputs["Surface"].links[0].from_socket; tp = N.new("ShaderNodeBsdfTransparent"); mt_ = N.new("ShaderNodeMixShader"); L.new(al, mt_.inputs[0]); L.new(tp.outputs[0], mt_.inputs[1]); L.new(src, mt_.inputs[2]); L.new(mt_.outputs[0], NT_.inputs["Surface"])
    # a mist blob: one sphere whose opacity fades to nothing at its own outline, torn by noise
    mist, N, L = kit._new_mat("mist"); lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5; tc = N.new("ShaderNodeTexCoord"); oi = N.new("ShaderNodeObjectInfo"); va = N.new("ShaderNodeVectorMath"); va.operation = "ADD"; L.new(tc.outputs["Object"], va.inputs[0]); sc3 = mth("MULTIPLY", oi.outputs["Random"], 40.0); L.new(sc3, va.inputs[1])
    nz_ = N.new("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 1.6; nz_.inputs["Detail"].default_value = 5; L.new(va.outputs[0], nz_.inputs["Vector"]); ge = N.new("ShaderNodeNewGeometry")
    core = mth("SUBTRACT", 1.0, lw.outputs["Facing"]); nn2 = N.new("ShaderNodeMapRange"); nn2.inputs["From Min"].default_value = 0.34; nn2.inputs["From Max"].default_value = 0.66; sp_ = N.new("ShaderNodeSeparateColor"); L.new(oi.outputs["Color"], sp_.inputs[0]); vb = N.new("ShaderNodeVectorMath"); vb.operation = "ADD"; L.new(tc.outputs["Object"], vb.inputs[0]); L.new(mth("MULTIPLY", sp_.outputs[0], 40.0), vb.inputs[1]); nzb = N.new("ShaderNodeTexNoise"); nzb.inputs["Scale"].default_value = 1.6; nzb.inputs["Detail"].default_value = 5; L.new(vb.outputs[0], nzb.inputs["Vector"]); two = mth("ADD", mth("MULTIPLY", nz_.outputs[0], mth("SUBTRACT", 1.0, sp_.outputs[1])), mth("MULTIPLY", nzb.outputs[0], sp_.outputs[1])); L.new(two, nn2.inputs["Value"]); al = mth("MULTIPLY", mth("MULTIPLY", mth("POWER", core, 1.6), nn2.outputs[0]), mth("MULTIPLY", oi.outputs["Alpha"], mth("SUBTRACT", 1.0, ge.outputs["Backfacing"])))
    em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.70, 0.58, 1); em.inputs[1].default_value = 0.80; tp = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(al, mx.inputs[0]); L.new(tp.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], N["Material Output"].inputs["Surface"]); mist.use_transparent_shadow = False
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.45], context="VERTS"); bme_ = bpy.data.meshes.new("blob"); bm.to_mesh(bme_); bm.free(); bme_.polygons.foreach_set("use_smooth", np.ones(len(bme_.polygons), bool)); bme_.materials.append(mist)
    def blob(a, s=(1, 1, 1)): o = bpy.data.objects.new("mist", bme_); sc.collection.objects.link(o); o.color = (0, 0, 1, a); o.scale = s; o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False; return o
    prot = [cloud(k, 0.55 if k < 3 else 0.0) for k in range(6)]
    for p in prot: p.data.materials.append(cm); p.hide_render = True; p.location = (0, 0, -500)
    fwd = Vector(FWD); lat = Vector((-FWD[1], FWD[0], 0)); g = np.random.default_rng(21); moving = []
    def puff(x, y, z, s, sz, k, rot):
        o = bpy.data.objects.new("cloud", prot[k].data); sc.collection.objects.link(o); o.location = (x, y, z); o.scale = (s, s, sz); o.rotation_euler = (0, 0, rot); return o
    # the moving sea: one strip of pattern of length LP along the flight path, repeated
    ncl = 0
    camy = -25.0
    pat = []; reps = {}                                                     # (kind, place in the pattern, repeat) -> object
    for lv in np.arange(-46, 46, 1.0):
        for k in range(4):
            a_ = g.uniform(0, LP); l_ = lv + g.uniform(-0.7, 0.7); s = g.choice([1.5, 2.2, 3.2, 4.6], p=[0.34, 0.34, 0.22, 0.10]) * g.uniform(0.8, 1.2)
            swell = 0.75 * math.sin(TAU * a_ / LP + l_ * 0.35) + 0.55 * math.sin(2 * TAU * a_ / LP - l_ * 0.62 + 1)      # long hills and valleys, periodic along the path
            pat.append((a_, l_, CLOUD_Z - 0.62 * s + 0.75 * swell + g.uniform(-0.2, 0.2), s, s * g.uniform(0.75, 1.1), int(g.integers(0, 6)), g.uniform(0, TAU)))
    for a_, l_, z, s, sz, k, rot in pat:
        for rep in range(-4, 5):
            p = fwd * (a_ + rep * LP) + lat * l_; ok = False
            for sh in (0, -0.5, -1.0):                                     # keep it only if it is ever in the picture
                w_ = p + fwd * (LP * sh); dy = w_.y - camy
                if dy > 6 and abs(w_.x) < dy * 0.42 + s * 1.6 + 1 and w_.y < 42: ok = True
            if ok: o = puff(p.x, p.y, z, s, sz, k, rot); moving.append((o, p.copy(), z)); ncl += 1; reps[("c", a_, l_, rep)] = (o, s, p.copy(), z)
    for _ in range(330):                                                    # the far sea and the towers on the horizon hardly move: they stand still
        y = 36 + 210 * g.random() ** 1.5; x = g.uniform(-1, 1) * (y + 31) * 0.46; s = g.uniform(4, 7) * (1 + y / 90); tall = g.random() < 0.10 and y > 90; puff(x, y, CLOUD_Z - s * 0.62, s * (0.9 if tall else 1.0), s * (1.7 if tall else 0.62), int(g.integers(3, 6)) if tall else int(g.integers(0, 6)), g.uniform(0, TAU)); ncl += 1
    print(f"{ncl} clouds ({len(moving)} moving)", flush=True)
    fl_ = rows([(-400, -60, CLOUD_Z - 1.3), (400, -60, CLOUD_Z - 1.3), (400, 600, CLOUD_Z - 1.3), (-400, 600, CLOUD_Z - 1.3)], [(0, 1, 2, 3)], "floor"); fmm = kit.plain("floor_m", (0.86, 0.44, 0.46), 1.0); fl_.data.materials.append(haze(fmm, dist=85, start=26))
    # small clouds caught on the island: they breathe slowly along the slopes
    wisps = []
    for px, py, pz, s in ((-0.55, -1.9, 2.35, 0.85), (-0.35, 0.6, 2.45, 0.70), (-0.1, 2.3, 2.15, 0.75), (0.4, -3.3, 2.15, 0.90), (-0.2, -0.7, 2.95, 0.55), (0.9, 1.6, 3.1, 0.7), (0.9, -1.9, 3.1, 0.7)): o = blob(0.42); o.parent = body; o.rotation_euler = (0, 0, -HEAD); wisps.append((o, np.array([px, py, pz]), s, g.uniform(0, TAU)))
    spray = []
    for i in (0, 2, 6, 8, 10):                                                                   # not the one that lands on the flipper
        for k in range(7): spray.append((blob(0.0), i, k / 7, g.uniform(-0.5, 0.5, 2), FALLS[i // 2][2]))
    veils = []                                                                                    # thin veils drifting on the sea with the clouds, same repeat
    for k in range(44):
        a_, l_, s = g.uniform(0, LP), g.uniform(-16, 26), g.uniform(2.0, 4.6); z = CLOUD_Z + g.uniform(-0.3, 0.7)
        for rep in range(-3, 4):
            p = fwd * (a_ + rep * LP) + lat * l_
            if any(((p + fwd * LP * sh).y > camy + 8 and abs((p + fwd * LP * sh).x) < ((p + fwd * LP * sh).y - camy) * 0.42 + s * 1.5) for sh in (0, -0.5, -1.0)) and p.y < 34: o = blob(0.55, (s * 1.7, s, s * 0.34)); o.rotation_euler = (0, 0, 0.3); moving.append((o, p.copy(), z)); veils.append(o); reps[("v", a_, l_, rep)] = (o, s, p.copy(), z)

    def random_of(o):                                                                             # Object Info > Random, as Blender derives it from the name
        M32 = 0xffffffff; h = 0
        for ch in o.name.encode(): h = (h * 37 + ch) & M32
        rot = lambda x, k: ((x << k) | (x >> (32 - k))) & M32; a = b = c = (0xdeadbeef + 8 + 13) & M32; a = (a + h) & M32
        for k in ((14, 11, 25), (16, 4, 14), (24,)):
            c = ((c ^ b) - rot(b, k[0])) & M32
            if len(k) == 3: a = ((a ^ c) - rot(c, k[1])) & M32; b = ((b ^ a) - rot(a, k[2])) & M32
        return c / M32
    hand = []
    for (kind, a_, l_, r), (o, s, p, z) in list(reps.items()):
        prev = reps.get((kind, a_, l_, r - 1))
        if kind == "v" or not prev: hand.append((o, z, s, kind, "swap" if prev else "out", random_of(prev[0]) if prev else 0.0))
        if (kind, a_, l_, r + 1) not in reps:
            n = bpy.data.objects.new("arrive", o.data); sc.collection.objects.link(n); n.scale = o.scale; n.rotation_euler = o.rotation_euler
            for k in ("visible_shadow", "visible_diffuse", "visible_glossy"): setattr(n, k, getattr(o, k))
            moving.append((n, p + fwd * LP, z)); hand.append((n, z, s, kind, "in", random_of(o)))
    # ------------------------------------------------------------------ birds
    nbd = 22; bg = np.random.default_rng(5); bird = [(0.35 + bg.normal() * 0.5, -0.9 + bg.normal() * 1.1, 4.4 + bg.uniform(-0.6, 1.5), bg.uniform(1.6, 3.3), int(bg.choice([1, 1, 2])), bg.random(), int(bg.integers(7, 11)), bg.uniform(0.75, 1.15)) for _ in range(nbd)]
    bvx = np.array([(0, 0.45, 0), (0.06, 0.05, 0), (0, -0.40, 0), (-0.06, 0.05, 0), (0.05, 0.22, 0), (0.05, -0.10, 0), (0.50, 0.20, 1), (0.48, -0.06, 1), (1.05, -0.12, 2), (-0.05, 0.22, 0), (-0.05, -0.10, 0), (-0.50, 0.20, 1), (-0.48, -0.06, 1), (-1.05, -0.12, 2), (0.12, -0.55, 0), (-0.12, -0.55, 0)], float); bfc = [(0, 3, 2, 1), (4, 5, 7, 6), (6, 7, 8), (10, 9, 11, 12), (12, 11, 13), (2, 15, 14)]
    birds = bpy.data.meshes.new("birds"); birds.from_pydata(np.zeros((nbd * 16, 3)).tolist(), [], [tuple(i * 16 + j for j in f_) for i in range(nbd) for f_ in bfc]); bo = bpy.data.objects.new("birds", birds); sc.collection.objects.link(bo); birds.materials.append(haze(kit.plain("bird_m", (0.10, 0.075, 0.07), 0.8), dist=120))
    def pose_birds(t, M):
        out_ = []
        for cx, cy, cz, R, n_, p0, nf, sz in bird:
            a_ = TAU * (n_ * t + p0); glide = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(a_ + p0 * 9)); fa = math.sin(TAU * (nf * 2 * t + p0)) * glide; c = np.array([cx + R * math.cos(a_), cy + R * 1.15 * math.sin(a_), cz + 0.22 * math.sin(a_ + p0 * 20)]); f_ = nrm(np.array([-math.sin(a_), 1.15 * math.cos(a_), 0])); r = np.cross(f_, [0, 0, 1.0]); bank = 0.45; u_ = np.array([0, 0, 1.0]); r2 = r * math.cos(bank) + u_ * math.sin(bank); u2 = u_ * math.cos(bank) - r * math.sin(bank)
            lift = np.where(bvx[:, 2] == 1, 0.50 * math.sin(0.62 * fa + 0.22), np.where(bvx[:, 2] == 2, 0.50 * math.sin(0.62 * fa + 0.22) + 0.56 * math.sin(0.95 * math.sin(TAU * (nf * 2 * t + p0 - 0.09)) * glide), 0)); xs = np.where(bvx[:, 2] > 0, bvx[:, 0] * math.cos(0.5 * fa), bvx[:, 0]); out_.append(c + (xs[:, None] * r2 + bvx[:, 1:2] * f_ + lift[:, None] * u2) * 0.135 * sz)
        V = np.concatenate(out_); Mn = np.array(M); V = V @ Mn[:3, :3].T + Mn[:3, 3]; birds.vertices.foreach_set("co", V.astype(np.float32).ravel()); birds.update()

    # ------------------------------------------------------------------ light and air
    w, Nw, Lw = kit.world(); tc = Nw.new("ShaderNodeTexCoord"); col = sky_colour(Nw, Lw, tc.outputs["Generated"], 1.0); Lw.new(col, Nw["Background"].inputs["Color"]); Nw["Background"].inputs["Strength"].default_value = 0.70
    sl_ = kit.sun(SUN_EL, SUN_AZ, 7.5, 1.5, (1.0, 0.62, 0.30))
    kit.sun(50, -35, 0.40, 40, (0.80, 0.62, 1.0))

    own = bpy.data.collections.new("turtle")
    for o in sc.collection.objects:
        if o.parent == body: own.objects.link(o)
    fi = kit.sun(24, -8, 1.15, 60, (1.0, 0.80, 0.72)); fi.light_linking.receiver_collection = own      # soft bounce from the bright clouds in front
    for m_ in bpy.data.materials: m_.cycles.emission_sampling = "NONE"          # haze and cloud glow are picture, not light sources
    def update(t, cam):
        t = t % 1.0; c = sc.cycles; sc.render.use_motion_blur = False; c.max_bounces = 1; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 1; c.transparent_max_bounces = 40; c.min_transparent_bounces = 12; c.adaptive_threshold = 0.12; c.adaptive_min_samples = 2
        M = body_matrix(t); body.matrix_world = M
        for f_ in fl: f_.pose(t)
        hd.data.vertices.foreach_set("co", head_def(HV, t).astype(np.float32).ravel()); hd.data.update(); Mn = np.array(M)
        bl = max(0.0, 1 - abs(((t - 0.62 + 0.5) % 1) - 0.5) / 0.035); bl = bl * bl * (3 - 2 * bl)
        for (o, c0, look), ld in zip(eyes, lids):
            p = head_def(np.array([c0, c0 + look * 0.01, c0 + np.array([0, 0, 0.01])]), t); f_ = nrm(p[1] - p[0]); u_ = p[2] - p[0]; x = nrm(np.cross(f_, u_)); z = np.cross(x, f_); R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2], R[:3, 3] = x, f_, z, p[0]; o.matrix_world = M @ Matrix(R.tolist())
            ld.matrix_world = M @ Matrix(R.tolist()) @ Matrix.Rotation(math.radians(24 - 70 * bl), 4, "X")
        for o, src, idx, sz in carried:
            nv_ = np.empty(len(src.data.vertices) * 3, np.float32); src.data.vertices.foreach_get("normal", nv_); co = np.empty_like(nv_); src.data.vertices.foreach_get("co", co); o.data.vertices.foreach_set("co", barn_mesh(co.reshape(-1, 3)[idx], nv_.reshape(-1, 3)[idx].astype(float), sz).astype(np.float32).ravel()); o.data.update()
        # falling water left the rim lagt ago, so it follows the path the rim had then
        tl_ = np.linspace(0, 1.55 / 5.0, 24); Ms = np.array([np.array(body_matrix(t - x)) for x in tl_]); bases = []
        for me, PT, lagt in falls:
            k = lagt / tl_[1]; i0 = np.clip(k.astype(int), 0, 22); fr = (k - i0)[:, None]; A = np.einsum("nij,nj->ni", Ms[i0][:, :3, :3], PT) + Ms[i0][:, :3, 3]; B_ = np.einsum("nij,nj->ni", Ms[i0 + 1][:, :3, :3], PT) + Ms[i0 + 1][:, :3, 3]; W_ = A * (1 - fr) + B_ * fr
            W_ = W_ - FWD[None] * (np.clip(lagt / 0.31, 0, 1) ** 2 * 0.9)[:, None]                 # the air drags it behind
            me.data.vertices.foreach_set("co", W_.astype(np.float32).ravel()); me.data.update(); bases.append(W_.reshape(-1, 13, 3)[:, 6])
        for _, mp, sp_ in fmats: mp.inputs["Location"].default_value = (0, t * sp_, 0)
        FV = np.concatenate([fl[k].V[::23] for k in (0, 1)]) @ Mn[:3, :3].T + Mn[:3, 3]
        def clear(o): return float(ss(0.75, 1.5, np.sqrt((((FV - np.array(o.location)) / np.array(o.scale)) ** 2).sum(1).min())))      # mist parts where a flipper cuts through
        for o, i, p0, jit, w_ in spray:                                                            # spray leaves the falling water, swells and is left behind
            a_ = (t * 1 + p0) % 1.0; k = bases[i]; q_ = k[int(len(k) * (0.62 + 0.30 * a_))]; s = (0.35 + 1.1 * a_) * (0.30 + w_ * 1.5); o.location = (q_[0] + jit[0] * (0.3 + a_) - FWD[0] * a_ * 1.4, q_[1] + jit[1] * (0.3 + a_) - FWD[1] * a_ * 1.4, q_[2] + 0.1); o.scale = (s, s, s * 0.85); o.color = (0, 0, 1, 0.85 * math.sin(math.pi * a_) ** 1.2 * clear(o))
        for o, p, z in moving: o.location = (p.x - FWD[0] * LP * t, p.y - FWD[1] * LP * t, z)
        # Repeat r ends the loop where repeat r - 1 began it, so over the last 36 frames each turns into the one it replaces: a veil takes
        # over its texture, and what has no neighbour (culled at the edge of the view) sinks or fades out, or rises or fades in.
        w = float(ss(1 - 36 / 125, 1, t))
        for o in veils: o.color = (0, 0, 1, 0.55 * clear(o))
        for o, z, s, kind, how, rnd in hand:
            if how == "in": o.hide_render = w <= 0
            if kind == "c": o.location.z = z - (2.6 * s + 1.5) * (w if how == "out" else 1 - w)
            else: o.color = (rnd, {"swap": w, "out": 0, "in": 1}[how], 1, 0.55 * clear(o) * {"swap": 1, "out": 1 - w, "in": w}[how])
        for o, p, s, a_ in wisps: o.location = (p[0], p[1] - 0.30 * math.sin(TAU * t + a_), p[2] + 0.05 * math.sin(TAU * t + a_ + 1)); k = 1 + 0.10 * math.sin(TAU * t + a_ * 2); o.scale = (s * 1.4 * k, s * 0.8, s * 0.55 * k)
        pose_birds(t, M)
    return dict(centre=(-0.30, 0, 0.30), H=11.7, lens=40, fstop=16, elev=8.5, fill=0.86, exposure=0.0, samples=4, look="AgX - High Contrast", focus=(-1.5, -3.0, 1.2), start=0, update=update)
