"""A fox gallops in slow motion over a wet mirror at dusk. It is built from thousands of small glossy cubes, and a wave runs through it
from tail to nose: cubes heat up, break off, tumble once round the body in a glowing vortex that trails behind, and click back into place.

The fox is a signed distance field in a rest pose, voxelised (finer on the face and the legs), and every cube rides on a bone. Under the
outer shell sits a second shell of smaller cubes that never leaves and glows where the skin is gone, so the animal always reads.
Rest pose in metres: x forward, z up, standing on z = 0, body centre near x = 0. Two strides and one wave per loop."""
import math
import numpy as np
import bpy
import kit

META = dict(stills=('Fox made of glossy cubes running over dark water while its body breaks into glowing embers, full moon', 'Running fox made of glossy cubes with embers trailing from its tail, full moon and sunset sea'),
    title="Fox made of glossy cubes running in slow motion while its body breaks into glowing embers and rebuilds, seamless loop, 3D render",
    keywords="fox, voxel, cubes, running fox, red fox, disintegration, embers, particles, surreal, seamless loop, animation, "
             "3d render, glowing, dissolve, transformation, abstract animal, digital, data, blocks, geometric, orange, "
             "sunset, dusk, reflection, slow motion, gallop, speed, agility, energy, fire, sparks, wildlife, animal, "
             "technology, concept, creative, motion background, looping, hypnotic, cgi, fantasy, rebirth, change, pixel art, modern, wild",
)
TAU = 2 * math.pi
sm = kit.smoothstep
E, C = kit.ellipsoid, kit.cone

# ====================================================================== skeleton: joints in the rest pose (x, y, z)
SH, HP = (.190, .043, .375), (-.180, .040, .385)                  # shoulder and hip joints (left side, y > 0)
FL = [(SH), (.140, .046, .270), (.160, .046, .135), (.160, .046, .030), (.197, .046, .014)]        # shoulder elbow wrist ankle toe
HL = [(HP), (-.115, .046, .262), (-.210, .046, .150), (-.190, .046, .028), (-.151, .046, .014)]    # hip knee hock ankle toe
HEAD = (.310, 0, .470)
TAIL = [(-.242, 0, .400), (-.315, 0, .394), (-.400, 0, .383), (-.490, 0, .376), (-.580, 0, .376), (-.670, 0, .384), (-.775, 0, .402)]

HK = 1.15          # the head is drawn a little large: it carries the character
HX, HZ = HEAD[0] + .020, HEAD[2] + .010
def headspace(P): return (P - [HX - .03, 0, HZ]) / HK + [HX - .03, 0, HZ]
def scaled(prim):
    f, (lo, hi) = prim; c = np.array([HX - .03, 0, HZ]); return (lambda P: f((P - c) / HK + c) * HK), ((lo - c) * HK + c, (hi - c) * HK + c)

def bodies():
    """Separate SDF parts, each with its cube size. They are voxelised on one lattice per part and painted afterwards."""
    B = {}
    b = kit.Body(); b.add(E((.118, 0, .366), (.138, .077, .106)), "b"); b.add(E((-.02, 0, .402), (.160, .054, .056)), "b", .05); b.add(E((-.165, 0, .388), (.103, .066, .086)), "b", .05)
    b.add(E((.172, 0, .335), (.074, .062, .092), (0, -16, 0)), "b", .04)                                       # deep chest ruff
    for s in (-1, 1): b.add(E((-.160, s * .042, .335), (.072, .037, .090), (0, -18, 0)), "b", .03); b.add(E((.168, s * .046, .330), (.052, .034, .082), (0, 14, 0)), "b", .03)
    B["body"] = (b, .0130)
    b = kit.Body(); b.add(C((.186, 0, .388), (.297, 0, .464), .080, .054), "n"); b.add(E((.232, 0, .388), (.056, .062, .080), (0, 35, 0)), "n", .03); B["neck"] = (b, .0130)
    b = kit.Body(); hx, hz = HEAD[0] + .020, HEAD[2] + .010
    b.add(E((hx, 0, hz), (.058, .053, .047)), "h"); b.add(C((hx + .030, 0, hz - .012), (hx + .113, 0, hz - .029), .036, .0145), "h", .022)
    for s in (-1, 1): b.add(E((hx + .004, s * .040, hz - .018), (.034, .026, .028)), "h", .02)            # cheek ruffs
    b.add(E((hx + .116, 0, hz - .022), (.0098, .0098, .0090)), "h")
    b.ops = [(o, scaled(p), l, k * HK) for o, p, l, k in b.ops]
    B["head"] = (b, .0078)
    for s, nm in ((1, "earL"), (-1, "earR")):
        b = kit.Body(); a, tip = np.array([hx - .018, s * .034, hz + .022]), np.array([hx - .040, s * .062, hz + .100])
        for q in np.linspace(0, 1, 11): p = a + (tip - a) * q; b.add(E(p, (.0120 * (1 - q * .4), .0430 * (1 - q) ** .85 + .002, .014), (0, 0, s * 50)), "e", .006)
        b.ops = [(o, scaled(p), l, k * HK) for o, p, l, k in b.ops]
        B[nm] = (b, .0068)
    for s, nm in ((1, "L"), (-1, "R")):
        m = lambda p: (p[0], p[1] * s, p[2])
        f = [m(p) for p in FL]; b = kit.Body(); b.tube(f, [.036, .0235, .0165, .0150, .0140], "f", 0, .008); b.add(E((f[4][0] - .010, f[4][1], .014), (.027, .017, .014)), "f", .008); B["fore" + nm] = (b, .0092)
        h = [m(p) for p in HL]; b = kit.Body(); b.tube(h, [.052, .034, .0165, .0150, .0140], "f", 0, .012); b.add(E((h[4][0] - .010, h[4][1], .014), (.028, .017, .014)), "f", .008); B["hind" + nm] = (b, .0092)
    b = kit.Body(); b.tube(TAIL, [.021, .029, .048, .074, .083, .062, .008], "t", 0, .025); B["tail"] = (b, .0132)
    return B

RUST, DEEP, CREAM, BLACK = np.array([.66, .088, .004]), np.array([.31, .042, .006]), np.array([.92, .80, .62]), np.array([.012, .010, .012])
def paint(part, P, N):
    """Fox colours by place on the rest pose."""
    if part in ("head", "earL", "earR"): P = headspace(P)
    x, y, z = P.T; n = len(P); c = np.tile(RUST, (n, 1)); nz = kit.vnoise(P, 38, 4, 2) - .5
    if part in ("body", "neck"):
        back = sm(.415, .475, z + .02 * nz) if part == "body" else 0 * z; c = kit.mix(c, DEEP, back * .8)
        belly = sm(.318, .292, z + .03 * nz) if part == "body" else 0 * z
        chest = sm(.180, .220, x - .55 * (z - .33) + .03 * nz) * sm(.075, .045, np.abs(y)) * sm(.43, .40, z); c = kit.mix(c, CREAM, np.maximum(belly, chest))
        if part == "neck": c = kit.mix(c, CREAM, sm(.02, .045, (x - .225) * .60 - (z - .378) * .80 + .02 * nz))
    elif part == "head":
        hx, hz = HEAD[0] + .020, HEAD[2] + .010
        white = sm(-.010, -.018, (z - hz) + .10 * np.clip(x - hx - .03, 0, 1) - .20 * np.clip(np.abs(y) - .035, 0, 1)); c = kit.mix(c, CREAM, white)
        c = kit.mix(c, DEEP, .6 * sm(.03, .045, z - hz)); de = np.sqrt((x - hx - .040) ** 2 + (z - hz - .010) ** 2 + (np.abs(y) - .034) ** 2); c = kit.mix(c, BLACK, sm(.0205, .0170, de)); c[(x > hx + .108) & (z > hz - .034)] = BLACK                                                    # nose
        stripe = (np.abs(np.abs(y) - (.020 - .10 * (x - hx - .05))) < .006) & (x > hx + .045) & (x < hx + .088) & (z > hz - .026) & (z < hz - .004); c[stripe] = c[stripe] * .25   # tear marks
    elif part.startswith("ear"):
        f = N[:, 0] * .67 + N[:, 1] * np.sign(y) * .74; c[f > .35] = CREAM * .9; c = kit.mix(c, BLACK, sm(-.1, -.4, f) * sm(HEAD[2] + .045, HEAD[2] + .070, z)); c = kit.mix(c, BLACK, sm(HEAD[2] + .092, HEAD[2] + .104, z))
    elif part.startswith(("fore", "hind")):
        k = sm(.215, .165, z + .04 * nz) if part.startswith("fore") else sm(.175, .125, z + .5 * np.clip(-.19 - x, 0, 1) + .04 * nz); c = kit.mix(c, BLACK, k)
        if part.startswith("fore"): c = kit.mix(c, CREAM, .0 * z)
    elif part == "tail":
        c = kit.mix(c, DEEP, .7 * sm(.395, .43, z)); c = kit.mix(c, BLACK * 2, .55 * sm(-.50, -.56, x + .03 * nz) * sm(-.63, -.59, x)); c = kit.mix(c, np.array([1., .95, .86]), sm(-.590, -.610, x + .06 * nz))
    return c

def voxels(body, h):
    """Cubes of the outer shell and of the shell beneath it (smaller cubes, set inside)."""
    lo, hi = body.bounds(); lo = np.floor((lo - h) / h) * h; n = np.ceil((hi + h - lo) / h).astype(int) + 1
    lo[1] = -np.ceil(-lo[1] / h) * h + h * .5 * 0
    G = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3) * h + lo
    d = np.concatenate([body.eval(q) for q in np.array_split(G, max(1, len(G) // 200000))])
    grad = np.stack([body.eval(G + np.eye(3)[i] * h * .5) - body.eval(G - np.eye(3)[i] * h * .5) for i in range(3)], 1); grad /= np.linalg.norm(grad, axis=1)[:, None] + 1e-9
    from scipy.ndimage import binary_erosion, generate_binary_structure as gs
    ins = (d < -.18 * h).reshape(n); e1 = binary_erosion(ins, gs(3, 1)); e2 = binary_erosion(e1, gs(3, 1)); out = (ins & ~e1).ravel(); inn = (e1 & ~e2).ravel()   # watertight: every exposed cell is skin
    return G[out], grad[out], G[inn], grad[inn]

# ====================================================================== the gallop: periodic splines through key angles
from scipy.interpolate import CubicSpline
def key(*pairs):
    p = np.array([q[0] for q in pairs] + [pairs[0][0] + 1.0]); v = np.array([q[1:] for q in pairs] + [pairs[0][1:]], float)
    s = CubicSpline(p, v, bc_type="periodic"); return lambda ph: s((ph - p[0]) % 1.0 + p[0])
# angles of each segment from straight down, positive forward: shoulder->elbow, elbow->wrist, wrist->ankle, foot
FORE = key((0.00, 6, 66, 62, 80), (.14, 2, 44, 36, 78), (.28, -26, 8, 4, 88), (.42, -44, -30, -44, 40), (.55, -40, -44, -100, -60), (.70, -22, 26, -78, -60), (.86, 2, 78, 14, 20))
HIND = key((0.00, -18, -66, -70, -40), (.14, -4, -84, -78, -60), (.30, 38, -56, -22, -10), (.47, 66, -6, 30, 70), (.62, 54, -12, 20, 90), (.76, 24, -42, 0, 86), (.89, -6, -58, -40, 40))
REST_F = np.array([-25.5, 8.4, 0, 66.6]); REST_H = np.array([27.8, -40.3, 9.3, 70])

def rotY(a):   # a > 0 swings a hanging limb forward (+x)
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
def rotZ(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

RUN = 2.2        # metres of water that pass under the fox per loop
START = 24      # camera azimuth: a three-quarter view from the front
class Rig:
    """World matrix of every bone at stride phase ph. Bones: pelvis, loin, chest, neck, head, 2 ears, 2 x 4 fore, 2 x 4 hind, 6 tail."""
    names = ["pelvis", "loin", "chest", "neck", "head", "earL", "earR"] + [f"f{s}{i}" for s in "LR" for i in range(4)] + [f"h{s}{i}" for s in "LR" for i in range(4)] + [f"t{i}" for i in range(6)]
    def __init__(self): self.ix = {n: i for i, n in enumerate(self.names)}; self.lift = self._heights()
    def pose(self, ph, t=0.0, lift=True):
        c = lambda o, k=1: math.cos(TAU * (k * ph - o)); R, O, J = {}, {}, {}         # rotation, world position of the bone's joint, rest joint
        pitch = math.radians(2 + 9 * c(.86)); flex = math.radians(5 + 15 * c(.52))     # nose-up at push-off; the back arches when gathered
        Rl = rotY(pitch) @ np.eye(3); base = np.array([.012 * c(.8), 0, .375 + (self.lift(ph) - .007 if lift else 0)])
        O["loin"], J["loin"], R["loin"] = base, np.array([0, 0, .385]), Rl
        def child(b, par, joint, rot): joint = np.array(joint, float); J[b] = joint; O[b] = O[par] + R[par] @ (joint - J[par]); R[b] = rot
        yaw = math.radians(3) * math.sin(TAU * ph)
        child("chest", "loin", (.062, 0, .392), rotZ(yaw) @ rotY(pitch - flex)); child("pelvis", "loin", (-.072, 0, .394), rotZ(-yaw) @ rotY(pitch + flex * 1.25))
        hold = pitch * .25; child("neck", "chest", (.200, 0, .395), rotY(hold - math.radians(10 + 9 * c(.10)))); child("head", "neck", (.295, 0, .463), rotZ(.05 * math.sin(TAU * (t - .1))) @ rotY(math.radians(-3 + 5 * c(.22))))
        for s, sg in (("L", 1), ("R", -1)):
            child("ear" + s, "head", (HEAD[0] - .002, sg * .034, HEAD[2] + .036), rotY(math.radians(9 + 11 * c(.35))) @ np.eye(3))
            for pre, par, joints, K, rest, off in (("f", "chest", FL, FORE, REST_F, .10 if s == "L" else 0.), ("h", "pelvis", HL, HIND, REST_H, .0 if s == "L" else .07)):
                ang = np.radians(K(ph - off) - rest); prev = par
                for i in range(4): j = joints[i]; child(f"{pre}{s}{i}", prev, (j[0], j[1] * sg, j[2]), rotY(ang[i])); prev = f"{pre}{s}{i}"
        prev = "pelvis"
        for i in range(6):   # the brush follows with a delay that grows toward the tip
            a = math.radians(-4 - 5 * i * .6) + math.radians(10 + 2.5 * i) * c(.62 + .085 * i); side = math.radians(4 + 4.0 * i) * math.sin(TAU * (ph - .09 * i))
            child(f"t{i}", prev, TAIL[i], rotZ(side) @ rotY(a)); prev = f"t{i}"
        M = np.stack([R[n] for n in self.names]); T = np.stack([O[n] - R[n] @ J[n] for n in self.names]); return M, T
    def _heights(self):
        """Body height: a smooth curve that keeps the lowest paw at the floor in stance and clear of it in the air."""
        ps = np.arange(64) / 64; low = []
        toes = [("fL3", FL[4], 1), ("fR3", FL[4], -1), ("hL3", HL[4], 1), ("hR3", HL[4], -1), ("fL2", FL[3], 1), ("fR2", FL[3], -1), ("hL2", HL[3], 1), ("hR2", HL[3], -1)]
        for p in ps:
            M, T = self.pose(p, lift=False); low.append(min((M[self.ix[b]] @ np.array([q[0], q[1] * s, q[2]]) + T[self.ix[b]])[2] for b, q, s in toes) - .006)
        need = -np.array(low); F = np.fft.rfft(need + .035 * np.clip(np.cos(TAU * (ps - .02)), 0, 1)); F[4:] = 0; sm_ = np.fft.irfft(F, 64); sm_ += max(0, (need - sm_).max())
        cs = CubicSpline(np.arange(65) / 64, np.append(sm_, sm_[0]), bc_type="periodic"); return lambda ph: float(cs(ph % 1.0))

def bind(part, P, rig):
    """Two bones and a blend weight per cube."""
    ix, x, z = rig.ix, P[:, 0], P[:, 2]; n = len(P)
    f = lambda a, b, w: (np.full(n, ix[a]), np.full(n, ix[b]), w)
    if part == "body":
        w = sm(-.02, .14, x); a, b, _ = f("loin", "chest", w); m = x < -.0; b[m] = ix["pelvis"]; w = np.where(m, sm(.0, -.15, x), w); return a, b, w
    if part == "neck": return f("chest", "neck", sm(-.02, .05, (x - .210) * .7 + (z - .40) * .7))
    if part == "head": return f("head", "head", 0 * x)
    if part.startswith("ear"): return f(part, part, 0 * x)
    if part == "tail":
        jx = np.array([p[0] for p in TAIL]); u = np.interp(-x, -jx, np.arange(7)) - .5; i = np.clip(np.floor(u), 0, 4).astype(int); return ix["t0"] + i, ix["t0"] + i + 1, np.clip(u - i, 0, 1)
    pre = ("f" if part[0] == "f" else "h") + part[-1]; J = np.array(FL if part[0] == "f" else HL); q = P.copy(); q[:, 1] = np.abs(q[:, 1]); best = None
    ds = []
    for i in range(4):
        a, b = J[i], J[i + 1]; u = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); ds.append(np.linalg.norm(q - a - u[:, None] * (b - a), axis=1))
    ds = np.array(ds); o = np.argsort(ds, 0); w = .5 * sm(.012, 0, ds[o[1], np.arange(n)] - ds[o[0], np.arange(n)]); base = ix[pre + "0"]; return base + o[0], base + o[1], w

# ====================================================================== instancing (one point per cube)
class Cloud:
    def __init__(self, name, n, child):
        self.n = n; me = self.me = bpy.data.meshes.new(name); me.vertices.add(n); self.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.ob)
        for a, ty in (("rot", "QUATERNION"), ("size", "FLOAT"), ("tint", "FLOAT_COLOR"), ("heat", "FLOAT")): me.attributes.new(a, ty, "POINT")
        g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N, L = g.nodes, g.links; gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput"); ip = N.new("GeometryNodeInstanceOnPoints"); oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = child
        mp = N.new("GeometryNodeMeshToPoints"); L.new(gi.outputs[0], mp.inputs["Mesh"]); L.new(mp.outputs[0], ip.inputs["Points"])
        def at(a, ty):
            q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = ty; q.inputs["Name"].default_value = a; return next(o for o in q.outputs if o.enabled and o.name == "Attribute")
        L.new(oi.outputs["Geometry"], ip.inputs["Instance"]); L.new(at("rot", "QUATERNION"), ip.inputs["Rotation"]); L.new(at("size", "FLOAT"), ip.inputs["Scale"]); L.new(ip.outputs[0], go.inputs[0])
        self.ob.modifiers.new("inst", "NODES").node_group = g
    def tint(self, T): self.me.attributes["tint"].data.foreach_set("color", np.concatenate([T, np.ones((len(T), 1))], 1).astype(np.float32).ravel())
    def pose(self, P, Q, S, H):
        me = self.me; A = me.attributes; me.vertices.foreach_set("co", P.astype(np.float32).ravel()); A["rot"].data.foreach_set("value", Q.astype(np.float32).ravel())
        A["size"].data.foreach_set("value", S.astype(np.float32)); A["heat"].data.foreach_set("value", H.astype(np.float32)); me.update_tag(); me.update()

def qmat(m):
    from scipy.spatial.transform import Rotation as Ro
    return Ro.from_matrix(m).as_quat()[:, [3, 0, 1, 2]]
def qmul(a, b):
    w, x, y, z = a.T; W, X, Y, Z = b.T
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], 1)

def bevel_cube(name, bevel, mat, seg=3):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=seg, profile=.5, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = p.area < .3          # flat faces, round edges: mirror-like facets with a highlight running along the bevel
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); return ob

def cube_mat(name, sss, coat, rough, gain):
    m, N, L = kit._new_mat(name); b = N["Principled BSDF"]; at = lambda n: (lambda q: (setattr(q, "attribute_name", n), setattr(q, "attribute_type", "INSTANCER"), q)[2])(N.new("ShaderNodeAttribute"))
    ti, he = at("tint"), at("heat"); dk = N.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.inputs["B"].default_value = (.05, .004, .0, 1); L.new(he.outputs["Fac"], dk.inputs["Factor"]); L.new(ti.outputs["Color"], dk.inputs["A"]); L.new(dk.outputs[2], b.inputs["Base Color"])   # a burning cube is dark, all its light is its own
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .03
    b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Scale"].default_value = .004; b.inputs["Subsurface Radius"].default_value = (1.0, .45, .2)
    r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.25, .003, .0, 1); e[1].position = 1; e[1].color = (1.0, .24, .004, 1); e.new(.40).color = (.80, .030, .0, 1); e.new(.75).color = (1.0, .10, .0, 1)
    L.new(he.outputs["Fac"], r.inputs["Fac"]); L.new(r.outputs["Color"], b.inputs["Emission Color"]); p = N.new("ShaderNodeMath"); p.operation = "POWER"; p.inputs[1].default_value = 1.6; L.new(he.outputs["Fac"], p.inputs[0])
    g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = gain; L.new(p.outputs[0], g.inputs[0]); L.new(g.outputs[0], b.inputs["Emission Strength"])
    m.cycles.emission_sampling = "NONE"; return m

def build(preview=False):
    sc = bpy.context.scene; rng = np.random.default_rng(12); rig = Rig()
    parts = {k: v for k, v in bodies().items()}; out, inn = [], []
    prank = {"body": .62, "neck": .55, "head": .34, "earL": .25, "earR": .25, "tail": .72}
    for nm, (b, h) in parts.items():
        P, N, Pi, Ni = voxels(b, h)
        for tgt, q, nn, sz in ((out, P, N, h * .955), (inn, Pi, Ni, h * .86)):
            if len(q): tgt.append((q, nn, np.full(len(q), sz), paint(nm, q, nn), *bind(nm, q, rig), np.full(len(q), prank.get(nm, .48)), np.full(len(q), nm == "head")))
    cat = lambda L: [np.concatenate(z) for z in zip(*L)]
    O, I = cat(out), cat(inn)
    no, ni = len(O[0]), len(I[0]); print("cubes:", no, "+", ni, flush=True)
    SMIN, SMAX = -.785, .470; axis = lambda P: (P[:, 0] - SMIN) / (SMAX - SMIN)
    m_out, m_in = cube_mat("candy", 0.0, .6, .24, 1.9), cube_mat("ember", 0.0, .3, .4, 1.25)
    co = Cloud("shell", no, bevel_cube("cube", .11, m_out)); ci = Cloud("under", ni, bevel_cube("cube_in", .10, m_in, 2))
    co.tint(O[3] * (.86 + .28 * rng.random(no))[:, None]); ci.tint(I[3] * .55)
    # ---------- the wave: detach time from the place along the body, coherent noise so that patches break away together
    nz = kit.vnoise(O[0], 16, 8, 2) - .5; so = axis(O[0]) + .16 * nz + .025 * rng.normal(size=no); goes = rng.random(no) < O[7]
    dur = .48 + .10 * rng.random(no) + .06 * nz; big = .34 + .62 * rng.random(no) ** 1.3; r1, r2, r3 = rng.random((3, no)); ax = rng.normal(size=(no, 3)); ax /= np.linalg.norm(ax, axis=1)[:, None]; turns = rng.integers(1, 3, no)
    tl = rng.normal(size=(no, 3)) * .016; TILT = np.concatenate([np.ones((no, 1)), tl], 1); TILT /= np.linalg.norm(TILT, axis=1)[:, None]      # every cube sits a little askew, so each one catches the light differently
    n_in = kit.vnoise(I[0], 16, 8, 2) - .5; si = axis(I[0]) + .16 * n_in
    SPAN = .92     # part of the loop the front needs from tail tip to nose
    def axis_pts(P):
        A = P.copy(); A[:, 1] = 0; A[:, 2] = np.interp(-P[:, 0], [-.36, -.24, .2, .27, .80], [.49, .40, .385, .400, .385]); return A
    OA = list(O); OA[0] = axis_pts(O[0]); low = sm(.30, .22, O[0][:, 2]) * (O[0][:, 0] > -.29)      # leg cubes swirl round their own leg
    leg = O[0].copy(); leg[:, 1] = np.sign(leg[:, 1]) * .046; OA[0] = OA[0] * (1 - low[:, None]) + leg * low[:, None]
    back = 1 - .42 * sm(-.30, -.62, O[0][:, 0])       # the brush already trails: keep its cubes in the picture
    rn = kit.vnoise(O[0], 11, 21, 2); rn = np.clip((rn - .25) / .5, 0, 1)
    def skin(S, M, T):
        P, a, b, w = S[0], S[4], S[5], S[6][:, None]; pa = np.einsum("nij,nj->ni", M[a], P) + T[a]; pb = np.einsum("nij,nj->ni", M[b], P) + T[b]
        return pa * (1 - w) + pb * w, np.where(S[6] > .5, b, a)
    # ---------- sparks: tiny cubes shed by the front, carried back and up, gone before their life ends
    ns = 900; sp = rng.random((ns, 6)); src = rng.integers(0, no, ns); spark = Cloud("sparks", ns, bevel_cube("spark", .1, cube_mat("spark_m", 0, 0, .5, 4.0), 1)); spark.tint(np.tile(RUST, (ns, 1)))
    # ---------- eyes: glossy amber beads with a black pupil
    eyes = []
    hx, hz = HEAD[0] + .020, HEAD[2] + .010
    for s in (-1, 1):
        e = kit.eye(f"eye{s}", (0, 0, 0), .0122, (.62, s * .78, .06), iris=((.95, .42, .03), (.5, .16, .01)), pupil="vslit", pupil_size=.62, iris_size=.92); e.rotation_mode = "QUATERNION"; eyes.append((e, np.array([HX - .03, 0, HZ]) + HK * np.array([.030 + .040, s * .0355, .008]), e.rotation_euler.to_matrix().copy()))
    # ---------- the floor: a shallow sheet of dark water whose ripples run backwards one wavelength-set per loop
    fm, N, L = kit._new_mat("water"); b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (.010, .008, .022, 1); b.inputs["Roughness"].default_value = .13; b.inputs["IOR"].default_value = 1.6
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); sp3 = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp3.inputs[0]); flow = N.new("ShaderNodeValue")
    def ma(op, x, y):
        q = N.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    an_ = ma("MULTIPLY", ma("ADD", sp3.outputs["X"], flow.outputs[0]), TAU / RUN); cy_ = N.new("ShaderNodeCombineXYZ"); L.new(ma("MULTIPLY", ma("COSINE", an_, 0), RUN / TAU), cy_.inputs[0]); L.new(ma("MULTIPLY", ma("SINE", an_, 0), RUN / TAU), cy_.inputs[1]); L.new(sp3.outputs["Y"], cy_.inputs[2]); L.new(cy_.outputs[0], mp.inputs["Vector"]); nzt = N.new("ShaderNodeTexNoise"); nzt.noise_dimensions = "4D"; nzt.inputs["Scale"].default_value = 5.0; nzt.inputs["Detail"].default_value = 2.0
    mp.inputs["Scale"].default_value = (.95, .95, 1.7); L.new(mp.outputs[0], nzt.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .5; bp.inputs["Distance"].default_value = .012; L.new(nzt.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    cdn = N.new("ShaderNodeCameraData"); far = N.new("ShaderNodeMapRange"); far.inputs["From Min"].default_value = 2.5; far.inputs["From Max"].default_value = 14; far.inputs["To Min"].default_value = .45; far.inputs["To Max"].default_value = .02
    L.new(cdn.outputs["View Distance"], far.inputs["Value"]); L.new(far.outputs[0], bp.inputs["Strength"])     # ripples flatten with distance, or the horizon turns to grain
    X0, X1, Y0, Y1 = -1.7, 1.5, -1.5, 1.7; gx, gy = np.linspace(X0, X1, 330), np.linspace(Y0, Y1, 330); GX, GY = (q.ravel() for q in np.meshgrid(gx, gy)); nx, ny = len(gx), len(gy)
    idx = np.arange(nx * ny).reshape(ny, nx); Fq = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); wm = bpy.data.meshes.new("near"); wm.from_pydata(np.stack([GX, GY, 0 * GX], 1).tolist(), [], Fq.tolist())
    wm.polygons.foreach_set("use_smooth", np.ones(len(Fq), bool)); wm.materials.append(fm); sc.collection.objects.link(bpy.data.objects.new("near", wm)); B_ = 60
    ov = [(-B_, -B_, 0), (B_, -B_, 0), (B_, B_, 0), (-B_, B_, 0), (X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)]; om = bpy.data.meshes.new("far"); om.from_pydata(ov, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); om.materials.append(fm); sc.collection.objects.link(bpy.data.objects.new("far", om))
    wfade = sm(X0, X0 + .3, GX) * sm(X1, X1 - .3, GX) * sm(Y0, Y0 + .3, GY) * sm(Y1, Y1 - .3, GY)
    # footfalls: when and where each paw meets the water (two strides per loop)
    steps = []; ps = np.arange(200) / 200
    for b_, q_, s_ in (("fL3", FL[4], 1), ("fR3", FL[4], -1), ("hL3", HL[4], 1), ("hR3", HL[4], -1)):
        tr = []
        for p_ in ps: M, T = rig.pose(p_); tr.append(M[rig.ix[b_]] @ np.array([q_[0], q_[1] * s_, q_[2]]) + T[rig.ix[b_]])
        tr = np.array(tr); zt = tr[:, 2]; thr = zt.min() + .012; hit = np.flatnonzero((zt <= thr) & (np.roll(zt, 1) > thr)); i_ = int(hit[0]) if len(hit) else int(zt.argmin()); print("step", b_, round(ps[i_], 2), tr[i_].round(3), "min z", round(float(zt.min()), 3), flush=True)
        for k_ in (0, 1): steps.append(((ps[i_] + k_) / 2, *tr[i_][:2]))
    steps = np.array(steps); nd = 48; rd = np.random.default_rng(31).random((len(steps) * nd, 6)); sd = np.repeat(steps, nd, 0)
    dm, N, L = kit._new_mat("drop_m"); b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (.42, .60, .70, 1); b.inputs["Roughness"].default_value = .08; b.inputs["Coat Weight"].default_value = 1
    drops = Cloud("drops", len(sd), bevel_cube("drop", .14, dm, 2)); drops.tint(np.ones((len(sd), 3)))
    # ---------- dusk
    w, N, L = kit.world("dusk"); tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    def Mt(op, x, y=None):
        q = N.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    r = N.new("ShaderNodeValToRGB"); el = r.color_ramp.elements; r.color_ramp.interpolation = "EASE"
    stops = [(0, (.62, .150, .045)), (.014, (.34, .085, .060)), (.036, (.085, .060, .085)), (.075, (.014, .052, .088)), (.17, (.004, .024, .055)), (1.0, (.003, .008, .026))]
    el[0].position, el[0].color = 0, (*stops[0][1], 1); el[1].position, el[1].color = 1, (*stops[-1][1], 1)
    for p, c in stops[1:-1]: el.new(p).color = (*c, 1)
    zz = Mt("ABSOLUTE", sep.outputs["Z"]); gz = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], gz.inputs[0]); L.new(sep.outputs["Y"], gz.inputs[1]); L.new(zz, gz.inputs[2])
    def noise(scale, detail, stretch):
        mm = N.new("ShaderNodeMapping"); mm.inputs["Scale"].default_value = stretch; L.new(gz.outputs[0], mm.inputs["Vector"]); q = N.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = detail; q.inputs["Roughness"].default_value = .55; L.new(mm.outputs[0], q.inputs["Vector"]); return q.outputs["Fac"]
    def rng_(x, a, b_, c=0.0, d=1.0):
        q = N.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (a, b_, c, d)): q.inputs[k].default_value = v
        L.new(x, q.inputs["Value"]); return q.outputs[0]
    def blend(f, a, b_, mode="MIX"):
        q = N.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = mode
        for k, v in (("Factor", f), ("A", a), ("B", b_)):
            if isinstance(v, tuple): q.inputs[k].default_value = (*v, 1)
            elif isinstance(v, (int, float)): q.inputs[k].default_value = v
            else: L.new(v, q.inputs[k])
        return q.outputs[2]
    L.new(zz, r.inputs["Fac"]); sky = r.outputs["Color"]
    # a big low moon behind the runner's head, dimmed by the haze on the horizon
    az = math.radians(START - 5.8); MOON = np.array([-math.sin(az), math.cos(az), .038]); MOON /= np.linalg.norm(MOON); vd = N.new("ShaderNodeVectorMath"); vd.operation = "DOT_PRODUCT"; vd.inputs[1].default_value = MOON; L.new(gz.outputs[0], vd.inputs[0])
    an = Mt("ARCCOSINE", vd.outputs["Value"]); halo = Mt("POWER", 2.718, Mt("MULTIPLY", an, -11.0)); sky = blend(Mt("MULTIPLY", halo, .34), sky, (.55, .50, .46), "ADD")
    # its face, drawn in the disc's own plane: maria, small craters, a softer limb
    rt = np.array([math.cos(az), math.sin(az), 0]); upv = np.cross(rt, MOON) * np.sign(np.cross(rt, MOON)[2]); disc = N.new("ShaderNodeCombineXYZ")
    for i_, v_ in enumerate((rt, upv)): q = N.new("ShaderNodeVectorMath"); q.operation = "DOT_PRODUCT"; q.inputs[1].default_value = v_ / .060; L.new(gz.outputs[0], q.inputs[0]); L.new(q.outputs["Value"], disc.inputs[i_])
    def mnoise(scale, detail, w_): q = N.new("ShaderNodeTexNoise"); q.noise_dimensions = "4D"; q.inputs["W"].default_value = w_; q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = detail; q.inputs["Roughness"].default_value = .6; L.new(disc.outputs[0], q.inputs["Vector"]); return q.outputs["Fac"]
    moon = blend(rng_(mnoise(1.15, 3, 5.1), .42, .60), (.80, .68, .52), (.27, .25, .25)); moon = blend(.35, moon, blend(rng_(mnoise(6, 4, 1.2), .32, .68), (.40, .38, .37), (1, .95, .88)), "MULTIPLY")
    moon = blend(rng_(an, .030, .061, 0, .45), moon, (.26, .21, .20)); moon = blend(rng_(zz, .045, .0, 0, .75), moon, (.55, .20, .085))
    sky = blend(rng_(an, .0607, .0597), sky, moon)
    # thin cloud bars lit from below
    bars = Mt("MULTIPLY", rng_(noise(7, 3, (1, 1, 13)), .50, .70), rng_(zz, .125, .02)); sky = blend(Mt("MULTIPLY", bars, .62), sky, blend(rng_(zz, .006, .075), (.44, .105, .060), (.030, .050, .085)))
    # the detailed picture is only computed for rays that can show it; diffuse light uses the plain gradient
    L.new(r.outputs["Color"], N["Background"].inputs["Color"]); b2 = N.new("ShaderNodeBackground"); L.new(sky, b2.inputs["Color"]); lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Diffuse Ray"], mx.inputs[0]); L.new(b2.outputs[0], mx.inputs[1]); L.new(N["Background"].outputs[0], mx.inputs[2]); L.new(mx.outputs[0], next(q for q in N if q.type == "OUTPUT_WORLD").inputs["Surface"]); w.cycles.sampling_method = "NONE"
    # ---------- lights: warm rim from the sun side, cool-violet key from the camera side, a strip on top for the coats to reflect
    kit.area("rim", (.6, 3.0, 1.6), (0, 0, .4), 1.6, 170, (1.0, .50, .24)); kit.area("key", (1.5, -2.6, 1.9), (.1, 0, .35), 1.0, 70, (1.0, .88, .80))
    kit.area("cool", (-2.4, -1.7, 1.3), (-.1, 0, .35), 1.2, 42, (.42, .45, 1.0)); kit.area("top", (0, -.2, 2.6), (0, 0, .4), 1.0, 40, (.85, .70, 1.0))
    # two long soft boxes that exist mainly to run down the bevels as highlights
    for nm, loc, e_, col in (("strip1", (.9, -2.3, 1.15), 34, (1, .93, .88)), ("strip2", (-1.35, -3.0, .60), 17, (1, .80, .72))):
        o = kit.area(nm, loc, (0, 0, .38), 1.0, e_, col); o.data.shape = "RECTANGLE"; o.data.size = 2.6 if nm == "strip1" else 1.5; o.data.size_y = .16 if nm == "strip1" else .45; o.visible_diffuse = False
    for o in bpy.data.objects:
        if o.type == "LIGHT": o.visible_camera = False; o.visible_glossy = o.name not in ("rim", "key", "cool")
    front = bpy.data.lights.new("front", "POINT"); front.shadow_soft_size = .10; front.color = (1.0, .46, .10); fo = bpy.data.objects.new("front", front); sc.collection.objects.link(fo)

    # ---------- a little lens bloom so that the embers glow
    g = bpy.data.node_groups.new("bloom", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); N, L = g.nodes, g.links
    rl, gl, go = N.new("CompositorNodeRLayers"), N.new("CompositorNodeGlare"), N.new("NodeGroupOutput")
    for k, v in (("Type", "Bloom"), ("Quality", "Medium"), ("Threshold", 1.15), ("Strength", 1.0), ("Size", .5), ("Saturation", 1.0)):
        if k in gl.inputs: gl.inputs[k].default_value = v
    L.new(rl.outputs["Image"], gl.inputs["Image"]); L.new(gl.outputs["Image"], go.inputs[0]); sc.compositing_node_group = g; sc.render.use_compositing = True; sc.render.compositor_device = "CPU"
    cy = sc.cycles; cy.max_bounces = 3; cy.transmission_bounces = 2; cy.transparent_max_bounces = 4; cy.volume_bounces = 0

    def update(t, cam):
        M, T = rig.pose((2 * t) % 1.0, t); Q = qmat(M)
        # --- outer cubes
        P, bo = skin(O, M, T); ph = (t - so * SPAN) % 1.0; tau = np.where(goes, np.clip(ph / dur, 0, 1), 0.0); away = sm(0, .30, tau) * sm(1.0, .62, tau); arc = np.sin(math.pi * tau) ** 1.3
        # one turn round the body's long axis, eased, with the radius swelling, while the cube falls behind and catches up again
        cx = np.array([0, 0, .40]) + np.array([0, 0, 1.0]) * 0; mid = skin(OA, M, T)[0]; rel = P - mid; e = .45 * tau + .55 * tau * tau * (3 - 2 * tau)
        th = TAU * e; c, s = np.cos(th), np.sin(th); rad = 1 + arc * .35; push = arc * (.045 + .115 * rn + .05 * r2 ** 2) * (1 - .45 * low)
        y, z = rel[:, 1], rel[:, 2]; nr = np.hypot(y, z) + 1e-6; y, z = y * rad + y / nr * push, z * rad + z / nr * push
        p = np.stack([rel[:, 0] - arc * back * (.20 + .22 * rn + .16 * r3 ** 2), y * c - z * s, y * s + z * c + arc * .05], 1) + mid
        p = np.where((tau > 0)[:, None] & (tau < 1)[:, None], p, P); p[:, 2] = np.where(p[:, 2] < .012, .012 + .3 * (.012 - p[:, 2]), p[:, 2])
        p[:, 2] = np.where(p[:, 2] > .70, .70 + .13 * np.tanh((p[:, 2] - .70) / .13), p[:, 2])      # keep the vortex inside the picture
        ha = TAU * turns * e / 2; tum = np.concatenate([np.cos(ha)[:, None], ax * np.sin(ha)[:, None]], 1); q = qmul(qmul(tum, Q[bo]), TILT)
        pre = np.exp(-((ph - 1.0) / .035) ** 2) + np.exp(-(ph / .02) ** 2)                                     # the skin heats up just before it breaks
        heat = np.where(goes, np.maximum(sm(0, .10, tau) * sm(1.0, .66, tau) * (.42 + .58 * r2), .50 * pre * (tau < .1)), .30 * pre)
        co.pose(p, q, O[2] * (1 - arc * (1 - big)), heat)
        # --- the shell beneath: glows while the skin above it is away
        Pi, bi = skin(I, M, T); f = (t - si * SPAN) % 1.0; hi = sm(-.02, .05, f) * sm(.42, .16, f); hi = np.maximum(hi, np.exp(-((f - 1) / .03) ** 2)) * (.55 + .9 * (kit_n + .5) * .6)
        ci.pose(Pi, Q[bi], I[2], np.clip(hi, 0, 1))
        # --- sparks
        life = .30 + .25 * sp[:, 0]; f = (t - so[src] * SPAN - .02 * sp[:, 1]) % 1.0; a = np.clip(f / life, 0, 1); Ps = P[src] + O[1][src] * .02
        d = np.stack([-a * (.35 + .55 * sp[:, 2]), (sp[:, 3] - .5) * .5 * a + .04 * np.sin(TAU * (a * 1.3 + sp[:, 4])), a * (.05 + .38 * sp[:, 5]) + .03 * np.sin(TAU * (a * 1.7 + sp[:, 3]))], 1)
        g = Ps + d; g[:, 2] = np.maximum(g[:, 2], .01); ss = (.0022 + .0040 * sp[:, 1] ** 2) * sm(0, .08, a) * (1 - a) ** .7; qs = np.stack([np.cos(a * 6), np.sin(a * 6) * .6, np.sin(a * 6) * .8, 0 * a], 1)
        spark.pose(g, qs, np.maximum(ss, 1e-5), np.clip(1.0 - .75 * a, 0, 1))
        # --- rings on the water where the paws land; they drift back with the current
        hgt = np.zeros(len(GX))
        for tc_, x_, y_ in steps:
            age = (t - tc_) % 1.0; amp = .0075 * sm(0, .02, age) * (1 - age) ** 1.5 * sm(1, .75, age); r_ = np.hypot(GX - (x_ - RUN * age), GY - y_); fr = .03 + 1.05 * age ** .85; wd = .035 + .11 * age
            hgt += amp * np.cos((r_ - fr) * TAU / (.055 + .03 * age)) * np.exp(-((r_ - fr) / wd) ** 2) * sm(0, .03, r_ + .02)
        wm.vertices.foreach_set("co", np.stack([GX, GY, hgt * wfade], 1).astype(np.float32).ravel()); wm.update()
        age = (t - sd[:, 0]) % 1.0 - .012 * rd[:, 5]; lf = .10 + .13 * rd[:, 0]; a = np.clip(age / lf, 0, 1); az_ = TAU * rd[:, 1]; out_ = (.02 + .13 * rd[:, 2]) * a
        dp = np.stack([sd[:, 1] - RUN * age * .55 + .012 * np.cos(az_) + out_ * np.cos(az_), sd[:, 2] + .012 * np.sin(az_) + out_ * np.sin(az_), 4 * a * (1 - a) * (.02 + .15 * rd[:, 3] ** 1.6 * (lf / .23) ** 2)], 1)
        da = TAU * a * (.3 + rd[:, 4]); drops.pose(dp, np.stack([np.cos(da), np.sin(da) * .6, np.sin(da) * .8, 0 * da], 1), np.maximum((.0030 + .0075 * rd[:, 5] ** 2) * sm(0, .08, a) * sm(1, .85, a), 1e-5), 0 * a)
        # --- eyes and the light carried by the front
        from mathutils import Matrix, Vector
        h = rig.ix["head"]; Mh = Matrix(M[h].tolist())
        for ob, off, r0 in eyes: ob.location = Vector((M[h] @ off + T[h]).tolist()); ob.rotation_quaternion = (Mh @ r0).to_quaternion()
        fx = SMIN + (SMAX - SMIN) * ((t / SPAN - .10) if t < 1 else -.10); env = float(sm(.0, .12, t % 1.0) * sm(1.0, .90, t % 1.0)); fo.location = (fx - .05, -.24, .52); front.energy = 1.3 * env
        ang = TAU * t; nzt.inputs["W"].default_value = .8 * math.sin(ang); flow.outputs[0].default_value = RUN * (t % 1.0)
    kit_n = n_in
    return dict(own_bounces=True, centre=(-.175, 0, .312), H=.89, lens=70, fstop=11, elev=2.2, fill=.80, exposure=0.0, samples=9, start=START, focus=(.1, -.05, .4), look="AgX - Medium High Contrast", update=update)
