"""Thousands of silver-blue fish swim as one gigantic shark: the school's tail beats, its body bends, its jaw opens.

Every fish runs in a lane on the shark's skin (body, fins, jaw) from the tail end toward the head and advances a whole number of
slots per loop. Lanes thin out as the body narrows: a fish grows out of the inside at the start of its lane and dives back in at the end.
Slot i holds the fish with label (i - floor(k t)) mod k, so the school at t = 1 is the school at t = 0.
u = distance from the snout along the body (0 .. 10.3), world x = 5 - u, the shark looks toward +x."""
import math
import numpy as np
import bpy
import kit

META = dict(
    title="Giant shark formed by thousands of small silver fish swimming together in the deep blue sea, seamless loop, 3D render",
    keywords="shark, school of fish, fish, shoal, ocean, underwater, giant shark, surreal, seamless loop, animation, 3d render, "
             "swimming, sea, deep sea, blue, sunbeams, light rays, predator, teamwork, unity, collective, swarm, bait ball, "
             "sardines, silver fish, jaws, open mouth, marine life, marine, wildlife, animal, illusion, optical illusion, "
             "concept, strength in numbers, cooperation, courage, danger, small fish, golden fish, fantasy, dream, "
             "hypnotic, looping, cgi, motion background, nature, water, school",
)
TAU = 2 * math.pi
sm = kit.smoothstep

# ====================================================================== the shark in its rest pose
_U = np.array([0.0, .12, .35, .8, 1.5, 2.4, 3.4, 4.5, 6.0, 7.3, 8.2, 8.7, 9.2])
_TOP = np.array([.03, .10, .20, .37, .60, .80, .93, .88, .58, .31, .19, .18, .10])
_BOT = np.array([.03, .10, .17, .31, .57, .76, .84, .77, .46, .22, .15, .14, .08])
_WID = np.array([.03, .14, .27, .45, .63, .78, .84, .77, .49, .25, .16, .11, .04])
from scipy.interpolate import PchipInterpolator as _P
_ft, _fb, _fw = _P(_U, _TOP), _P(_U, _BOT), _P(_U, _WID)
UM, UJ, THM = 1.95, 0.80, -0.50        # mouth corner, jaw tip, angle of the mouth line on the section
def top(u): return _ft(np.clip(u, 0, 9.2))
def bot(u): return _fb(np.clip(u, 0, 9.2))
def wid(u): return _fw(np.clip(u, 0, 9.2))
def zmouth(u): return bot(u) * math.sin(THM)
def jawshape(u):
    q = np.clip((u - UJ) / (UM - UJ), 0, 1); return np.sqrt(np.clip(1 - (1 - q) ** 2.6, 0, 1)) * 0.97

def skin_pt(u, th, side, inset=0.0):
    """Body surface: th from -pi/2 (belly) to pi/2 (back); below the mouth line and ahead of the corner it is the lower jaw."""
    jaw = (th < THM)
    k = 1 - inset
    y = wid(u) * np.cos(th) * k * np.where(jaw & (u < UM), jawshape(u), 1.0)
    z = np.where(th > 0, top(u), bot(u)) * np.sin(th) * k
    return np.stack([u, y * side, z], 1)

# ------------------------------------------------------------------ motion of the whole animal
def beat(t):   # tail beat with a slight snap: the phase itself is modulated
    return TAU * 2 * t
def swim(P, t, jaw_w):
    """Rest (u, y, z) -> world. jaw_w: -1 (upper head) .. 0 .. 1 (lower jaw)."""
    u, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()
    J = jaw_angle(t)
    a = np.where(jaw_w > 0, J * jaw_w, 0.24 * J * jaw_w)      # the snout lifts while the jaw drops
    hu, hz = UM + 0.12, -0.20; du, dz = u - hu, z - hz; c, s = np.cos(a), np.sin(a)
    u = hu + du * c - dz * s; z = hz + dz * c + du * s
    ph = beat(t)
    A = lambda q: 0.10 + 0.05 * np.clip(2.6 - q, 0, 3) + 1.35 * np.clip((q - 2.6) / 7.6, 0, 1.2) ** 1.7
    f = lambda q: A(q) * np.sin(ph - (q - 1.0) * 0.62 + 0.18 * np.sin(ph - q * 0.5)) - 0.12 * np.sin(ph)
    Y = f(u); m = (f(u + 0.02) - f(u - 0.02)) / 0.04; n = 1 / np.sqrt(1 + m * m)
    zz = z + 0.10 * np.sin(TAU * t + 0.6 - u * 0.25) + 0.05 * np.sin(2 * ph - u * 0.5) * np.clip((u - 5) / 5, 0, 1)
    roll = 0.05 * np.sin(ph + 0.8 - u * 0.2); y, zz = y * np.cos(roll) - zz * np.sin(roll), zz * np.cos(roll) + y * np.sin(roll)
    return np.stack([5 - (u - y * m * n), Y + y * n, zz], 1)
def jaw_angle(t):
    # opens slowly over the first half, holds, closes faster
    q = t % 1.0
    return math.radians(5 + 31 * float(sm(0.12, 0.52, q) * (1 - sm(0.66, 0.92, q))))
def jaw_weight(u, th):
    w = sm(UM + 0.55, UM - 0.35, u); return np.where(th < THM, w, -sm(UM + 1.2, UM - 0.6, u))

# ====================================================================== fins: chord lines from trailing edge to leading edge
def fin_defs():
    L = []
    def F(name, le, te, base, tip, n, thick, both=False, jw=0, curve=0.0): L.append(dict(name=name, le=le, te=te, base=base, tip=tip, n=n, thick=thick, both=both, curve=curve))
    l = lambda a, b, w, p=1.0: a + (b - a) * w ** p
    F("dorsal", lambda w: l(3.30, 4.95, w, 1.0), lambda w: 5.00 - 0.34 * np.sin(math.pi * np.clip(w, 0, 1) * .8) + 0.45 * w, (0, .78), (0, 2.45), 30, .09)
    F("dorsal2", lambda w: l(7.0, 7.42, w), lambda w: 7.42 + .12 * w, (0, .38), (0, .74), 5, .03)
    F("anal", lambda w: l(7.05, 7.5, w), lambda w: 7.45 + .15 * w, (0, -.28), (0, -.66), 5, .03)
    F("pect", lambda w: l(2.75, 4.65, w, 1.15), lambda w: 4.10 - .05 * np.sin(math.pi * w) + .95 * w ** 1.6, (.58, -.46), (2.75, -1.55), 34, .07, both=True, curve=-.18)
    F("pelv", lambda w: l(5.75, 6.4, w), lambda w: 6.35 + .22 * w, (.38, -.48), (.80, -.86), 8, .04, both=True)
    F("tailU", lambda w: l(8.30, 10.10, w, 1.12), lambda w: 9.32 + .20 * w + .92 * w ** 2, (0, .02), (0, 2.15), 38, .06)
    F("tailL", lambda w: l(8.30, 9.72, w, 1.1), lambda w: 9.32 + .10 * w + .62 * w ** 2, (0, -.02), (0, -1.55), 28, .06)
    return L

# ====================================================================== one little fish (nose toward +x, about 1 long), bent by a swimming wave
def fish_mesh(name, phase, mat):
    ns, na = 17, 14
    s = np.linspace(0, 1, ns) ** 1.05
    hh = np.interp(s, [0, .05, .14, .3, .45, .65, .85, 1], [.008, .045, .085, .122, .125, .088, .042, .026])
    hw = np.interp(s, [0, .05, .14, .3, .45, .65, .85, 1], [.008, .034, .055, .068, .064, .040, .017, .008])
    zc = np.interp(s, [0, .3, 1], [-.008, -.006, .004])
    V, C, Mt, Fc = [], [], [], []
    back, flank, belly = np.array([.045, .10, .17]), np.array([.80, .87, .94]), np.array([1., 1., 1.])
    for i in range(ns):
        for j in range(na):
            a = TAU * j / na; sa = math.sin(a)
            V.append((0.5 - s[i] * 0.84, hw[i] * math.cos(a), zc[i] + hh[i] * sa))
            c = kit.mix(kit.mix(belly, flank, np.array([float(sm(-.7, -.2, sa))]))[0], back, np.array([float(sm(.10, .45, sa + .05 * math.sin(s[i] * 40)))]))[0]
            if .20 < s[i] < .26: c = c * .55                         # gill cover edge
            if abs(sa - .1) < .12 and s[i] > .25: c = c * .75          # lateral line
            C.append(c); Mt.append(.75)
    for i in range(ns - 1):
        for j in range(na):
            a, b = i * na + j, i * na + (j + 1) % na; Fc.append((a, a + na, b + na, b))
    Fc.append(tuple(range(na))[::-1][::-1]); Fc.append(tuple((ns - 1) * na + j for j in range(na))[::-1])
    def sheet(outline, col, rows):   # outline(u, v) -> point, a thin fin
        nu, nv = rows; b = len(V)
        for i in range(nu):
            for j in range(nv): V.append(outline(i / (nu - 1), j / (nv - 1))); C.append(np.array(col) * (.75 + .35 * (j % 2))); Mt.append(.35)
        for i in range(nu - 1):
            for j in range(nv - 1): q = b + i * nv + j; Fc.append((q, q + 1, q + nv + 1, q + nv))
    fincol = (.42, .55, .66)
    for sg in (-1, 1):  # forked tail
        sheet(lambda u, v, sg=sg: (-.325 - .20 * u - .015 * (1 - v) * 0 + (.075 * (1 - v)) * u * 1.0, 0, .004 + sg * (.022 * v + u * (.03 + .125 * v))), fincol, (6, 5))
    sheet(lambda u, v: (.06 - .20 * u - .05 * v, 0, .108 + v * .062 * (1 - u) ** .7 - .02 * u), fincol, (6, 4))       # dorsal
    sheet(lambda u, v: (-.12 - .13 * u - .03 * v, 0, -.088 - v * .045 * (1 - u) ** .7 + .03 * u), fincol, (5, 4))   # anal
    for sg in (-1, 1): sheet(lambda u, v, sg=sg: (.24 - .12 * u - .02 * v, sg * (.056 + .045 * u), -.045 - .05 * u - .035 * v * (1 - .3 * u)), fincol, (4, 4))
    for sg in (-1, 1):  # eye: a silver ring and a black bead
        for r, off, col, mt in ((.026, .0, (.85, .88, .85), .5), (.019, .012, (.004, .004, .006), .0)):
            b = len(V); nr, nq = 5, 10
            for i in range(nr):
                for j in range(nq):
                    p = (i / (nr - 1)) * math.pi * .5; q = TAU * j / nq
                    V.append((.365 + r * math.sin(p) * math.cos(q), sg * (.043 + off + r * .5 * math.cos(p)), .018 + r * math.sin(p) * math.sin(q))); C.append(np.array(col)); Mt.append(mt)
            for i in range(nr - 1):
                for j in range(nq): Fc.append((b + i * nq + j, b + i * nq + (j + 1) % nq, b + (i + 1) * nq + (j + 1) % nq, b + (i + 1) * nq + j))
    V = np.array(V, float)
    # the swimming wave: amplitude grows toward the tail; slices rotate with the slope
    d = .5 - V[:, 0]; amp = .010 + .085 * np.clip(d, 0, 1.2) ** 2; w = lambda q: (.010 + .085 * np.clip(q, 0, 1.2) ** 2) * np.sin(phase - q * 5.2)
    m = (w(d + .01) - w(d - .01)) / .02
    V[:, 0] += V[:, 1] * m; V[:, 1] += w(d)
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], Fc); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); kit.set_colour(ob, np.array(C)); kit.set_attr(ob, np.array(Mt), "met"); me.materials.append(mat); return ob

# ====================================================================== instancing: a point cloud with rotation / scale / tint / pose per point
class Cloud:
    def __init__(self, name, n, children):
        col = bpy.data.collections.new(name + "_src")
        for o in children: col.objects.link(o)
        self.n = n; me = self.me = bpy.data.meshes.new(name); me.vertices.add(n)
        self.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.ob)
        for a, ty in (("rot", "QUATERNION"), ("size", "FLOAT"), ("tint", "FLOAT_COLOR"), ("pose", "INT")): me.attributes.new(a, ty, "POINT")
        g = bpy.data.node_groups.new(name, "GeometryNodeTree")
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N, L = g.nodes, g.links; gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput"); ip = N.new("GeometryNodeInstanceOnPoints")
        ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = col; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
        mp = N.new("GeometryNodeMeshToPoints")
        L.new(gi.outputs[0], mp.inputs["Mesh"]); L.new(mp.outputs[0], ip.inputs["Points"])
        def at(a, ty):
            q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = ty; q.inputs["Name"].default_value = a; return next(o for o in q.outputs if o.enabled and o.name == "Attribute")
        L.new(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True
        L.new(at("pose", "INT"), ip.inputs["Instance Index"]); L.new(at("rot", "QUATERNION"), ip.inputs["Rotation"]); L.new(at("size", "FLOAT"), ip.inputs["Scale"])
        L.new(ip.outputs[0], go.inputs[0]); self.ob.modifiers.new("inst", "NODES").node_group = g
    def pose(self, P, Q, S, T, I):
        me = self.me; A = me.attributes
        me.vertices.foreach_set("co", P.astype(np.float32).ravel()); A["rot"].data.foreach_set("value", Q.astype(np.float32).ravel())
        A["size"].data.foreach_set("value", S.astype(np.float32)); A["pose"].data.foreach_set("value", I.astype(np.int32))
        A["tint"].data.foreach_set("color", np.concatenate([T, np.ones((len(T), 1))], 1).astype(np.float32).ravel()); me.update_tag(); me.update()

def quat(X, Y, Z):
    """Columns X, Y, Z (n,3) of rotation matrices -> quaternions wxyz."""
    m = np.stack([X, Y, Z], 2); t = np.stack([1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2],
                                              1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2]], 1)
    k = t.argmax(1); a, b, c = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]
    d, e, f = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    al = [np.stack([t[:, 0], a, b, c], 1), np.stack([a, t[:, 1], d, e], 1), np.stack([b, d, t[:, 2], f], 1), np.stack([c, e, f, t[:, 3]], 1)]
    q = np.choose(k[:, None], al); return q / np.linalg.norm(q, axis=1)[:, None]
def unit(v): return v / (np.linalg.norm(v, axis=1)[:, None] + 1e-12)

# ====================================================================== the school: lanes and slots
FL = 0.27          # fish length
def build_school(preview):
    rng = np.random.default_rng(7); lanes = []
    ug = np.linspace(.03, 9.1, 500); per = wid(ug) + .5 * (top(ug) + bot(ug)); per = (per / per.max())
    # body: three shells of lanes
    for shell, (nl, inset) in enumerate(((78, 0.0), (66, .085), (46, .20))):
        for side in (-1, 1):
            for i in range(nl // 2):
                th = -math.pi / 2 + math.pi * (i + .5 + .5 * (shell == 1)) / (nl // 2)
                if th > math.pi / 2: continue
                q = (i * .61803 + .31 * side + .2 * shell) % 1.0 * .93
                ok = ug[per ** .8 > q]; u0, u1 = ok.min(), ok.max()
                if th < THM: u0 = max(u0 * .3, UJ + .03 + .25 * abs(rng.normal()) * .5)
                lanes.append(dict(kind=0, a=th, b=side, c=inset, u0=u0, u1=min(u1, 9.0), shell=shell))
    # palate and floor of the mouth (red fish)
    for kind in (1, 2):
        for y in np.linspace(-.92, .92, 13):
            u0 = UJ + (UM - UJ) * (1 - (1 - abs(y) ** 2.2) ** .5) * .8 if kind == 2 else .30 + .55 * abs(y) ** 2
            lanes.append(dict(kind=kind, a=y, b=1, c=0.0, u0=u0 + .05, u1=UM + .25, shell=0))
    fins = fin_defs()
    for fi, F in enumerate(fins):
        for side in ((-1, 1) if F["both"] else (1,)):
            for layer in (-1, 0, 1):
                for w in (np.arange(F["n"]) + .5 + .33 * layer) / F["n"]:
                    lanes.append(dict(kind=3 + fi, a=w, b=side, c=layer, u0=float(F["le"](w)), u1=float(F["te"](w)), shell=abs(layer)))
    # five gill slits: dark fish climbing along each slit
    # stragglers: sparse lanes standing off the skin
    for i in range(54):
        th = rng.uniform(-1.4, 1.5); far = rng.random()
        c0 = rng.uniform(.3, 9.0); ln = rng.uniform(1.2, 3.0)
        lanes.append(dict(kind=-1, a=th, b=rng.choice([-1, 1]), c=.22 + .75 * far ** 1.6, u0=max(-.2, c0 - ln), u1=min(c0 + ln, 10.4), shell=0))
    arr = {k: [] for k in ("lane", "slot", "kind", "a", "b", "c", "u0", "u1", "k", "d", "shell", "n")}
    for li, L in enumerate(lanes):
        d = {0: .185, 1: .17, 2: .17, -1: .8}.get(L["kind"], .15) * (1 + .12 * L["shell"])
        speed = 5.6 if L["kind"] != -1 else 6.5
        k = int(round(speed / d)) + int(rng.integers(-2, 3)); n = int(math.ceil((L["u1"] - L["u0"]) / d)) + 2
        for i in range(n):
            for key, v in (("lane", li), ("slot", i), ("k", k), ("d", d), ("n", n)): arr[key].append(v)
            for key in ("kind", "a", "b", "c", "u0", "u1", "shell"): arr[key].append(L[key])
    S = {k: np.array(v) for k, v in arr.items()}; S["fins"] = fins
    return S

class Hash:   # random numbers from (lane, label), so a fish keeps its looks while it moves from slot to slot
    def __init__(self): self.tab = np.random.default_rng(5).random(1 << 16)
    def __call__(self, lane, label, salt): return self.tab[(lane * 7919 + label * 104729 + salt * 15485863) & 0xFFFF]

def shade(P0, th_z, u, gill=True):
    """Countershading of the shark at a rest position: th_z = height on the section (-1 belly .. 1 back) -> tint."""
    n = kit.vnoise(P0 * np.array([.8, .3, 1.0]), 1.6, 3, 2) - .5
    k = sm(-.30, .22, th_z + .55 * n + .10 * np.sin(u * 2.1))
    c = kit.mix((1.0, 1.0, .98), (.13, .27, .46), k); return kit.mix(c, (.05, .11, .21), sm(.45, .95, th_z))

def build(preview=False):
    sc = bpy.context.scene; H = Hash()
    # ------------------------------------------------------------------ materials with a cheap depth haze (camera distance -> water colour)
    def haze(m, near, far, col, mx=.85):
        nt = m.node_tree; N, L = nt.nodes, nt.links; out = N["Material Output"]; src = out.inputs["Surface"].links[0].from_socket
        cd = N.new("ShaderNodeCameraData"); mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = near; mr.inputs["From Max"].default_value = far; mr.inputs["To Max"].default_value = mx
        L.new(cd.outputs["View Distance"], mr.inputs["Value"]); em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1)
        mix = N.new("ShaderNodeMixShader"); L.new(mr.outputs[0], mix.inputs[0]); L.new(src, mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs["Surface"])
    HAZE = (.008, .12, .26)
    m, N, L = kit._new_mat("fish_m"); b = N["Principled BSDF"]
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "col"; ti = N.new("ShaderNodeAttribute"); ti.attribute_name = "tint"; ti.attribute_type = "INSTANCER"
    mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1.0
    L.new(at.outputs["Color"], mu.inputs["A"]); L.new(ti.outputs["Color"], mu.inputs["B"]); L.new(mu.outputs[2], b.inputs["Base Color"])
    me_ = N.new("ShaderNodeAttribute"); me_.attribute_name = "met"; L.new(me_.outputs["Fac"], b.inputs["Metallic"])
    b.inputs["Roughness"].default_value = .24; b.inputs["Coat Weight"].default_value = .6; b.inputs["Coat Roughness"].default_value = .08
    kit.add_bump(m, "scales", 24.0, .16, .005, stretch=(1, .6, 1.4)); haze(m, 15, 32, HAZE)
    NP = 30; fishes = [fish_mesh(f"fish_{i:02d}", TAU * i / NP, m) for i in range(NP)]
    # the bead at the centre of each eye whirl: glossy black, flattened along its y
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1); bead = bpy.context.object; bead.name = "fish_zz"
    bead.data.transform(__import__("mathutils").Matrix.Diagonal((1, .55, 1, 1)))
    for p in bead.data.polygons: p.use_smooth = True
    bead.data.materials.append(kit.plain("bead_m", (.001, .0015, .003), rough=.10, ior=1.30))
    for c in list(bead.users_collection): c.objects.unlink(bead)
    fishes.append(bead)
    S = build_school(preview); n = len(S["lane"]); fins = S["fins"]
    # extra individually placed fish: teeth, eye whirls, gill slits, the golden one
    teeth = []
    for up in (1, 0):
        for side in (-1, 1):
            for q in (np.arange(11) + .5) / 11:
                u = (UJ + .05) + (UM - .25 - UJ) * q; teeth.append((up, side, u, .17 * (1 - .45 * q)))
    teeth = np.array(teeth); nt_ = len(teeth)
    EYE = (1.38, .34); rings = [(0.0, 1, .082, (.0, .0, .0)), (.100, 11, .13, (.008, .012, .02)), (.145, 14, .14, (.03, .05, .08))]
    eyes = np.array([(side, r, i / k, sz, *c) for side in (-1, 1) for r, k, sz, c in rings for i in range(k)]); ne = len(eyes)
    GU = np.array([2.45, 2.70, 2.95, 3.19, 3.42]); ng_ = 7
    gills = np.array([(side, g, i) for side in (-1, 1) for g in range(5) for i in range(ng_)]); ng = len(gills)
    total = n + nt_ + ne + ng + 1; cloud = Cloud("school", total, fishes); print("fish:", total, flush=True)

    kind, a, bb, cc = S["kind"], S["a"].astype(float), S["b"].astype(float), S["c"].astype(float)
    def rest(u, off_t, off_n):
        """Rest position of every lane fish at body coordinate u; off_t = sideways wander, off_n = lift off the skin."""
        P = np.zeros((n, 3)); jw = np.zeros(n)
        m0 = kind == 0; th = np.clip(a[m0] + off_t[m0] / np.maximum(wid(u[m0]), .25), -1.57, 1.57); th = np.where(a[m0] < THM, np.minimum(th, THM - .02), np.maximum(th, THM + .02))
        P[m0] = skin_pt(u[m0], th, bb[m0], cc[m0] - off_n[m0]); jw[m0] = jaw_weight(u[m0], a[m0])
        ms = kind == -1; p = skin_pt(np.clip(u[ms], .1, 9.2), a[ms], bb[ms]); r = np.stack([np.zeros(ms.sum()), p[:, 1], p[:, 2]], 1); r = unit(r + 1e-6)
        p[:, 0] = u[ms]; P[ms] = p + r * (cc[ms] + off_n[ms])[:, None]; P[ms, 2] += off_t[ms]
        for kd in (1, 2):
            q = kind == kd; y = a[q] * wid(u[q]) * math.cos(THM) * np.where(kd == 2, jawshape(u[q]), 1.0) * .96
            arch = .14 * (1 - a[q] ** 2) * sm(UJ - .2, UM, u[q]); P[q] = np.stack([u[q], y, -zmouth(u[q]) * -1 + (arch if kd == 1 else -arch)], 1)
            jw[q] = sm(UM + .55, UM - .35, u[q]) if kd == 2 else -sm(UM + 1.2, UM - .6, u[q])
        for fi, F in enumerate(fins):
            q = kind == 3 + fi; w = np.clip(a[q] + off_t[q] * .5, 0, 1); bs, tp = np.array(F["base"]), np.array(F["tip"])
            y = (bs[0] + (tp[0] - bs[0]) * w) * bb[q]; z = bs[1] + (tp[1] - bs[1]) * w + F["curve"] * np.sin(math.pi * w)
            nn = np.array([-(tp[1] - bs[1]), tp[0] - bs[0]]); nn = nn / np.linalg.norm(nn); th_ = cc[q] * F["thick"] * (1 - .7 * w) + off_n[q] * .5
            P[q] = np.stack([u[q], y + nn[0] * th_ * bb[q], z + nn[1] * th_], 1)
        return P, jw
    fin_mask = kind >= 3
    pect = np.array([3 + i for i, F in enumerate(fins) if F["name"] == "pect"]); mp_ = np.isin(kind, pect)
    def flap(P, t):
        """Pectoral fins row slowly, tips lagging."""
        w = np.where(mp_, a, 0); P = P.copy(); P[:, 2] += w ** 1.6 * (.22 * np.sin(beat(t) - .9 * w + .4)); P[:, 0] += w ** 2 * .10 * np.cos(beat(t) - 1.2 * w); return P
    # ------------------------------------------------------------------ a dark core so the school is never see-through
    core_us = np.concatenate([np.linspace(.12, UM, 26), np.linspace(UM + .02, 9.0, 60)]); nr = 40; ths = np.linspace(-math.pi / 2, math.pi * 1.5, nr, endpoint=False)
    def core_pts(jaw):
        P, W = [], []
        for u in (core_us if not jaw else np.linspace(UJ + .22, UM + .5, 24)):
            uu = np.full(nr, u); side = np.where(np.cos(ths) >= 0, 1.0, -1.0); th = np.where(side > 0, ths, math.pi - ths); inset = .22
            p = skin_pt(uu, th, side, inset); low = th < THM; zm = -zmouth(u) * -1; yy = np.sin((ths + math.pi / 2)) * 0
            if not jaw and u < UM: p[low, 2] = zm + .05; p[low, 1] = side[low] * wid(u) * .78 * np.cos(THM) * np.cos(th[low]) / math.cos(THM)
            if jaw: p[~low, 2] = zm - .06; p[~low, 1] = side[~low] * wid(u) * jawshape(np.array([u]))[0] * .78 * np.cos(th[~low]) * math.cos(THM)
            P.append(p); W.append(np.full(nr, float(sm(UM + .55, UM - .35, u)) if jaw else -float(sm(UM + 1.2, UM - .6, u))))
        return np.concatenate(P), np.concatenate(W)
    cm = kit.plain("core_m", (.010, .035, .075), rough=.8); haze(cm, 15, 32, HAZE); cores = []
    for jaw in (False, True):
        P, W = core_pts(jaw); nu = len(P) // nr
        Fc = [(i * nr + j, i * nr + (j + 1) % nr, (i + 1) * nr + (j + 1) % nr, (i + 1) * nr + j) for i in range(nu - 1) for j in range(nr)] + [tuple(range(nr)), tuple((nu - 1) * nr + j for j in range(nr))]
        me = bpy.data.meshes.new("core"); me.from_pydata(P.tolist(), [], Fc); ob = bpy.data.objects.new("core", me); sc.collection.objects.link(ob); me.materials.append(cm); cores.append((me, P, W))
        for p in me.polygons: p.use_smooth = True

    # ------------------------------------------------------------------ plankton: a pattern that repeats every 9 units and drifts back by one repeat
    rg = np.random.default_rng(21); base = rg.uniform([0, -8, -7], [9, 13, 7], (190, 3)); base = base[(np.abs(base[:, 1]) > 2.2) | (np.abs(base[:, 2]) > 2.6)]
    par = np.concatenate([base + np.array([9 * i, 0, 0]) for i in range(-3, 2)]); psz = np.tile(.007 + .020 * rg.random(len(base)) ** 3, 5); pph = np.tile(rg.random(len(base)) * TAU, 5)
    pm = kit.plain("plankton_m", (.6, .8, .85), rough=.6); pb = pm.node_tree.nodes["Principled BSDF"]; pb.inputs["Emission Color"].default_value = (.35, .75, .9, 1); pb.inputs["Emission Strength"].default_value = .45
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); ico = bpy.context.object; ico.data.materials.append(pm)
    for c in ico.users_collection: c.objects.unlink(ico)
    dust = Cloud("plankton", len(par), [ico])

    # ------------------------------------------------------------------ water: what the camera sees is a designed picture, what lights the scene is a soft gradient
    w, N, L = kit.world("sea"); w.cycles.sampling_method = "NONE"
    tc = N.new("ShaderNodeTexCoord"); lp = N.new("ShaderNodeLightPath"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Window"], sep.inputs[0])
    def M(op, x, y=None, z=None):
        q = N.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    def ramp(fac, stops):
        r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1); e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p, c in stops[1:-1]: e.new(p).color = (*c, 1)
        r.color_ramp.interpolation = "EASE"; L.new(fac, r.inputs["Fac"]); return r.outputs["Color"]
    X, Y = sep.outputs["X"], sep.outputs["Y"]; dx = M("MULTIPLY", M("SUBTRACT", X, .60), 1.78); dy = M("SUBTRACT", 1.42, Y)
    dist = M("SQRT", M("ADD", M("MULTIPLY", dx, dx), M("MULTIPLY", dy, dy)))
    basec = ramp(dist, [(.0, (.40, .92, .95)), (.28, (.10, .55, .72)), (.50, (.018, .22, .42)), (.74, (.005, .070, .19)), (1.0, (.002, .018, .07))])
    # ramps clamp at 1: scale distance to 0..1 over the picture
    N_r = basec.node; L.remove(N_r.inputs["Fac"].links[0]); L.new(M("DIVIDE", dist, 1.72), N_r.inputs["Fac"])
    ang = M("ARCTAN2", dx, dy); loopx, loopy = N.new("ShaderNodeValue"), N.new("ShaderNodeValue")
    def rays(freq, rad, seed):
        nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "3D"; nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 1.5; cb = N.new("ShaderNodeCombineXYZ")
        L.new(M("ADD", M("MULTIPLY", ang, freq), seed), cb.inputs[0]); L.new(M("MULTIPLY", loopx.outputs[0], rad), cb.inputs[1]); L.new(M("MULTIPLY", loopy.outputs[0], rad), cb.inputs[2]); L.new(cb.outputs[0], nz.inputs["Vector"])
        r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs["From Min"].default_value = .44; r.inputs["From Max"].default_value = .72; L.new(nz.outputs["Fac"], r.inputs["Value"]); return r.outputs[0]
    ry = M("ADD", M("MULTIPLY", rays(9, .45, 3.1), .7), M("MULTIPLY", rays(26, .5, 11.7), .45))
    fall = N.new("ShaderNodeMapRange"); fall.interpolation_type = "SMOOTHSTEP"; fall.inputs["From Min"].default_value = 1.55; fall.inputs["From Max"].default_value = .35; L.new(dist, fall.inputs["Value"])
    ry = M("MULTIPLY", ry, fall.outputs[0]); rc = N.new("ShaderNodeMix"); rc.data_type = "RGBA"; rc.blend_type = "ADD"; L.new(M("MULTIPLY", ry, .55), rc.inputs["Factor"]); L.new(basec, rc.inputs["A"]); rc.inputs["B"].default_value = (.20, .72, .82, 1)
    gen = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], gen.inputs[0])
    env = ramp(M("ADD", M("MULTIPLY", gen.outputs["Z"], .5), .5), [(0, (.004, .03, .07)), (.42, (.010, .10, .21)), (.62, (.03, .26, .44)), (.80, (.35, 1.0, 1.25)), (.93, (3.4, 4.8, 4.9))])
    sel = N.new("ShaderNodeMix"); sel.data_type = "RGBA"; L.new(lp.outputs["Is Camera Ray"], sel.inputs["Factor"]); L.new(env, sel.inputs["A"]); L.new(rc.outputs[2], sel.inputs["B"])
    L.new(sel.outputs[2], N["Background"].inputs["Color"])
    # ------------------------------------------------------------------ lights: sun through the surface, a broad cool key from the camera side, a rim behind
    kit.sun(62, 30, strength=4.2, angle_deg=5.0, colour=(.86, .98, 1.0))
    kit.area("key", (8.5, -10, 5.5), (1, 0, 0), 4.0, 2300, (.88, .97, 1.0)); kit.area("belly", (3, -8, -7), (0, 0, 0), 5.0, 1100, (.40, .75, 1.0))
    kit.area("rim", (-2, 9, 7), (0, 0, 0), 6.0, 1500, (.45, .92, 1.0))

    lane = S["lane"]; slot, kk, dd, u0, u1 = S["slot"], S["k"], S["d"], S["u0"], S["u1"]
    def lanes_at(t):
        kt = kk * t; fl = np.floor(kt + 1e-9); lab = ((slot - fl) % kk).astype(np.int64); h = lambda s: H(lane, lab, s)
        wob = TAU * (t * (1 + (h(9) * 3).astype(int)) + h(1))
        prog = slot - .5 + (kt - fl) + .38 * (h(2) - .5) * 2                   # in slots from the trailing end
        u = u1 - prog * dd + .03 * np.sin(wob)
        off_t = (h(3) - .5) * .085 + .018 * np.sin(wob * 1.0 + 1.0); off_n = (h(4) - .5) * .07 + .016 * np.sin(wob + 2.2)
        st = kind == -1; off_t = np.where(st, (h(3) - .5) * .5 + .08 * np.sin(wob), off_t); off_n = np.where(st, (h(4) - .3) * .5 + .06 * np.sin(wob + 2), off_n)
        # a pulse of loosened fish runs from tail to head once per loop
        fw_ = np.where(fin_mask, .10, .22); ends = np.clip((u - u0) / fw_, 0, 1) ** .7 * np.clip((u1 - u) / fw_, 0, 1) ** .7; dive = (1 - ends) * .10; off_n = off_n - np.where(st, 0, dive)
        ua = u - .05; f = lambda q: (lambda Pj: swim(flap(Pj[0], t), t, Pj[1]))(rest(np.where(st, q, np.maximum(q, .02)), off_t, off_n))
        P0, _ = rest(np.where(st, u, np.maximum(u, .02)), off_t, off_n); p, ahead = f(u), f(ua)
        X = unit(ahead - p)
        # sideways axis = skin normal, eased toward upright swimming
        nrm = np.stack([np.zeros(n), P0[:, 1] / np.maximum(wid(u), .1) ** 2, P0[:, 2] / np.maximum(np.where(P0[:, 2] > 0, top(u), bot(u)), .1) ** 2], 1); nrm = unit(nrm + 1e-9)
        sd = np.where(P0[:, 1] >= 0, 1.0, -1.0); nrm[:, 1] += .65 * sd
        nrm[fin_mask] = np.array([0, 1.0, 0]) * sd[fin_mask][:, None]; nrm[mp_] = np.stack([np.zeros(mp_.sum()), .55 * bb[mp_], np.full(mp_.sum(), .85)], 1)
        nrm = nrm * sd[:, None]                                                  # +y side of the fish: always turned to world +y
        nrm[np.isin(kind, (1, 2))] = (0, 1, .4)
        Y = unit(nrm - X * np.einsum("ij,ij->i", nrm, X)[:, None]); Z = np.cross(X, Y); fl_ = Z[:, 2] < 0; Y[fl_] *= -1; Z[fl_] *= -1
        # glint wave: the fish roll their flanks in a band that travels from tail to head
        r = .42 * np.sin(TAU * (3 * t + u / 3.1) + 1.2 * np.sin(P0[:, 2] * 2)) + (h(5) - .5) * .5; c, s = np.cos(r)[:, None], np.sin(r)[:, None]
        Y, Z = Y * c + Z * s, Z * c - Y * s
        yaw = (h(6) - .5) * .16 + .05 * np.sin(wob); c, s = np.cos(yaw)[:, None], np.sin(yaw)[:, None]; X, Y = X * c + Y * s, Y * c - X * s
        size = FL * (.82 + .42 * h(7)) * ends; size = np.where(fin_mask, size * .78, size); size = size * (1 - .25 * sm(1.6, .2, u) * (kind == 0))
        # colour from the place on the shark
        hz = np.where(P0[:, 2] > 0, P0[:, 2] / top(u), P0[:, 2] / bot(u)); hz = np.where(fin_mask, .75, hz); hz = np.where(mp_, np.where(cc < 0, .8, .35), hz); hz = np.where(st, np.clip(hz, -.3, .5), hz)
        T = shade(np.stack([u, np.abs(P0[:, 1]), P0[:, 2]], 1), hz, u) * (.74 + .5 * h(8))[:, None]
        tipd = np.where(fin_mask, sm(.72, 1.0, a), 0); T = kit.mix(T, (.05, .09, .15), tipd * .8)
        T = T * np.array([1, .40, .22])[S["shell"]][:, None]
        red = np.isin(kind, (1, 2)) & (u > UJ + .12); T[red] = np.array([1.5, .13, .08]) * (.55 + .6 * h(8)[red])[:, None] * (1 - .75 * sm(UM - .8, UM + .1, u[red]))[:, None]
        # gaps and shadow at the eye and along the gill slits
        body = (kind == 0) & (u < 4); du = u - EYE[0]; dz = P0[:, 2] - top(np.array([EYE[0]]))[0] * math.sin(EYE[1]); de = np.sqrt(du ** 2 + dz ** 2) ; size = np.where(body & (P0[:, 2] > -.1), size * sm(.12, .21, de), size)
        for gu in GU:
            g = np.exp(-((u - gill_u(gu, P0[:, 2])) / .060) ** 2) * sm(-.75, -.55, P0[:, 2]) * sm(.42, .25, P0[:, 2]) * (np.abs(P0[:, 1]) > .2) * (kind == 0); T = T * (1 - .55 * g)[:, None]
        caus = .5 + .5 * np.sin(3.1 * p[:, 0] + 2.1 * np.sin(1.7 * p[:, 1] + TAU * t) + TAU * t) * np.sin(2.7 * p[:, 1] + 1.9 * np.sin(1.3 * p[:, 0] - TAU * t)); T = T * (1 + 1.1 * caus ** 3 * sm(.1, .8, hz))[:, None]
        I = np.floor((t * (9 + (h(10) * 4).astype(int)) + h(1)) * NP + 1e-6) % NP
        return p, X, Y, Z, size, T, I
    def gill_u(gu, z): return gu + .55 * (z + .12) ** 2 - .06 * z
    def frame(pf, u_dir, face, t, jw):
        """Helper for hand-placed fish: pf(eps) -> rest points; face = rest sideways direction."""
        p, q, r = swim(pf, t, jw), swim(pf + u_dir * .03, t, jw), swim(pf + face * .03, t, jw)
        X = unit(q - p); f = r - p; Y = unit(f - X * np.einsum("ij,ij->i", f, X)[:, None]); return p, X, Y, np.cross(X, Y)
    HT = np.random.default_rng(9).random((total, 6))

    def update(t, cam):
        out = [lanes_at(t)]
        # teeth: pale fish hanging nose-out from the mouth line
        up, side, u, sz = teeth.T; th = np.where(up > 0, THM + .03, THM - .03); p = skin_pt(u, th, side, .05); jw = np.where(up > 0, -sm(UM + 1.2, UM - .6, u), sm(UM + .55, UM - .35, u))
        sg = np.where(up > 0, -1.0, 1.0); p[:, 2] += sg * sz * .38; h = HT[:nt_]; d = np.stack([.18 * np.sin(TAU * (2 * t + h[:, 0])) * .6 + .1, side * .1, sg], 1); face = np.stack([np.zeros(nt_), side, sg * 0], 1)
        q = frame(p, d, face, t, jw); out.append((*q, sz * (1.15 + .2 * h[:, 1]), np.tile([1.7, 1.7, 1.6], (nt_, 1)), np.floor((t * 6 + h[:, 0]) * NP) % NP))
        # eyes: whirlpools of black fish inside a ring of bright ones
        side, r, f, sz = eyes[:, :4].T; an = TAU * (f + 1.0 * t * np.where(r > .2, 1, 1)); e0 = skin_pt(np.full(ne, EYE[0]), np.full(ne, EYE[1]), side); T1 = np.tile([-1., 0, 0], (ne, 1)); nz = np.stack([-.32 * np.ones(ne), side * math.cos(EYE[1]) * 1.0, np.full(ne, math.sin(EYE[1]) * 1.1)], 1); nz = unit(nz)
        T1 = unit(T1 - nz * np.einsum("ij,ij->i", T1, nz)[:, None]); T2 = np.cross(nz, T1); T2 *= np.where(T2[:, 2] < 0, -1, 1)[:, None]
        p = e0 + nz * (.05 + .05 * (1 - r / .17))[:, None] + (T1 * np.cos(an)[:, None] + T2 * np.sin(an)[:, None]) * r[:, None]; d = -T1 * np.sin(an)[:, None] + T2 * np.cos(an)[:, None]
        q = frame(p, d, nz * .8 + T2 * .2, t, -sm(UM + 1.2, UM - .6, p[:, 0])); out.append((*q, sz.copy(), eyes[:, 4:7] * 1.0, np.where(r == 0, NP, np.floor((t * 7 + HT[-ne:, 0]) * NP) % NP)))
        # gill slits: thin dark fish climbing each slit, one full circuit per loop
        side, g, i = gills.T; pr = ((i + t * ng_) % ng_) / ng_; z = -.58 + .95 * pr; gu = GU[g.astype(int)]; uu = gill_u(gu, z)
        ths_ = np.where(z > 0, np.arcsin(np.clip(z / top(uu), -1, 1)), np.arcsin(np.clip(z / bot(uu), -1, 1))); p = skin_pt(uu, ths_, side, -.045 / np.maximum(wid(uu), .1)); z2 = z + .02; d = np.stack([gill_u(gu, z2) - uu, np.zeros(ng), np.full(ng, .02)], 1); d = unit(d)
        q = frame(p, d, np.stack([np.zeros(ng), side, np.full(ng, .2)], 1), t, -sm(UM + 1.2, UM - .6, uu)); out.append((*q, .235 * sm(0, .12, pr) * sm(1, .88, pr), np.tile([.012, .02, .035], (ng, 1)), np.floor((t * 6 + HT[:ng, 2]) * NP) % NP))
        # one golden fish swims for its life in front of the jaws
        a1 = TAU * t; gp = lambda q: np.array([[5.62 + .20 * math.sin(TAU * q + .5), -.35 + .22 * math.sin(2 * TAU * q), -.52 + .20 * math.sin(2 * TAU * q + 1.1) + .06 * math.sin(5 * TAU * q)]])
        p = gp(t); v = (gp(t + .01) - gp(t - .01)) / .02; X = unit(np.array([[4.0, 0, 0]]) + v * .55); Y = unit(np.array([[0, 1., .12]]) - X * (X @ np.array([0, 1., .12]))[:, None]); out.append((p, X, Y, np.cross(X, Y), np.array([.40]), np.array([[1.9, .62, .07]]), np.array([int(t * 12 * NP + 1e-6) % NP])))
        P, X, Y, Z, s_, T, I = (np.concatenate(z) for z in zip(*out)); cloud.pose(P, quat(X, Y, Z), np.maximum(s_, 1e-4), T, I)
        for me, R, W in cores: me.vertices.foreach_set("co", swim(R, t, W).astype(np.float32).ravel()); me.update()
        q = par.copy(); q[:, 0] -= 9 * (t % 1.0); q[:, 2] += .12 * np.sin(TAU * t + pph); q[:, 1] += .08 * np.cos(TAU * t + pph); np_ = len(q)
        dust.pose(q, np.tile([1., 0, 0, 0], (np_, 1)), psz, np.ones((np_, 3)), np.zeros(np_))
        loopx.outputs[0].default_value = math.cos(TAU * t); loopy.outputs[0].default_value = math.sin(TAU * t)
    return dict(centre=(.38, 0, .20), H=5.2, dist=14.5, lens=40, fstop=16, elev=-7, start=30, focus=(2.0, -.6, 0), exposure=0.0, samples=12, look="AgX - Medium High Contrast", update=update)
