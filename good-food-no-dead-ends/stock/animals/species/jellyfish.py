"""Moon jellyfish (Aurelia aurita, bell about 25 cm across) drifting in deep blue water, pulsing gently (two beats
per loop, so the loop is seamless). Clear milky bell with branching radial canals, four lilac horseshoe gonads seen
through it, four frilly oral arms and a fringe of fine marginal tentacles. Light from the surface above; marine snow
drifting in front of and behind it, blurred by the lens."""
import math
import numpy as np
import bpy
import kit
from sets_c import spline

META = dict(
    title="Moon jellyfish drifting in deep blue ocean water, 3D render",
    keywords="jellyfish, moon jellyfish, aurelia aurita, ocean, sea, underwater, marine life, deep sea, blue, water, "
             "translucent, glowing, tentacles, plankton, marine biology, aquarium, wildlife, animal, nature, calm, "
             "relaxing, meditation, floating, drifting, pulse, swimming, dark background, abstract, ethereal, cnidaria, "
             "invertebrate, biology, zoology, education, environment, climate, ocean conservation, 3d render, cgi, "
             "realistic, orbit, 360, seamless loop, animation",
)

R = 0.125   # bell radius (m)

def _glass(name, tint=(0.9, 0.95, 1.0), milk=0.0, rough=0.12):
    """Jelly: clear refracting body with a milky veil; 'milk' attribute (0..1) per vertex thickens it to white."""
    m, N, L = kit._new_mat(name); b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = rough; b.inputs["IOR"].default_value = 1.34
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Specular IOR Level"].default_value = 0.6
    b2 = N.new("ShaderNodeBsdfPrincipled"); b2.inputs["Base Color"].default_value = (0.85, 0.88, 0.95, 1); b2.inputs["Roughness"].default_value = 0.5
    b2.inputs["Subsurface Weight"].default_value = 1.0; b2.inputs["Subsurface Scale"].default_value = 0.01; b2.inputs["Transmission Weight"].default_value = 0.3
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "milk"
    mr = N.new("ShaderNodeMath"); mr.operation = "ADD"; mr.inputs[1].default_value = milk; L.new(at.outputs["Fac"], mr.inputs[0])
    cl = N.new("ShaderNodeClamp"); L.new(mr.outputs[0], cl.inputs["Value"])
    mx = N.new("ShaderNodeMixShader"); L.new(cl.outputs[0], mx.inputs["Fac"]); L.new(b.outputs[0], mx.inputs[1]); L.new(b2.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m

def build(preview=False):
    sc = bpy.context.scene
    jelly = bpy.data.objects.new("jelly", None); sc.collection.objects.link(jelly)
    E = kit.ellipsoid
    # ------------------------------------------------------------------ bell: a thick lens of jelly, thin at the margin, 8 shallow lappets
    B = kit.Body()
    B.add(E((0, 0, 0), (R, R, 0.060)), "bell")
    B.sub(E((0, 0, -0.017), (R * 0.96, R * 0.96, 0.046)), 0.006)
    B.cut(kit.box((0, 0, 0.06), (R * 1.3, R * 1.3, 0.066)), 0.004)            # keep z > -0.006
    for k in range(8):   # notches between lappets
        a = 2 * math.pi * (k + 0.5) / 8
        B.sub(kit.sphere((math.cos(a) * R * 1.02, math.sin(a) * R * 1.02, -0.002), 0.010), 0.006)
    bo, V, N = kit.mesh("bell", B, voxel=0.003 if preview else 0.0014, smooth=6, parent=jelly)
    # radial canals: 16 main canals, branching toward the rim, plus the ring canal at the margin -> milky lines
    r = np.hypot(V[:, 0], V[:, 1]); ang = np.arctan2(V[:, 1], V[:, 0])
    can = np.zeros(len(V))
    for k in range(16):
        a0 = 2 * math.pi * k / 16
        da = np.angle(np.exp(1j * (ang - a0)))
        can = np.maximum(can, kit.smoothstep(0.0011, 0.0004, np.abs(da) * r) * kit.smoothstep(0.03, 0.045, r) * (0.55 if k % 2 else 0.8))
        for sgn in (-1, 1):   # side branches near the rim
            for rb in (0.07, 0.09, 0.105):
                db = np.angle(np.exp(1j * (ang - a0 - sgn * (r - rb) * 2.2)))
                can = np.maximum(can, 0.5 * kit.smoothstep(0.0008, 0.0003, np.abs(db) * r) * (r > rb) * kit.smoothstep(R * 0.99, R * 0.9, r))
    ring = 0.35 * kit.smoothstep(0.0016, 0.0006, np.abs(r - R * 0.965))
    milk = np.clip(can * 0.7 + ring + 0.04 * kit.vnoise(V, 60, 1), 0, 1)
    kit.set_attr(bo, milk, "milk"); bo.data.materials.append(_glass("bell_m", milk=0.04)); kit.subsurf(bo, 1)
    # ------------------------------------------------------------------ gonads: four lilac horseshoes around the centre
    G = kit.Body()
    for k in range(4):
        a0 = 2 * math.pi * k / 4 + math.pi / 4; c = np.array([math.cos(a0) * 0.034, math.sin(a0) * 0.034])
        arc = [(c[0] + math.cos(t) * 0.021, c[1] + math.sin(t) * 0.021, 0.017 + 0.003 * math.sin(t - a0) ** 2)
               for t in np.linspace(a0 - math.pi * 0.85, a0 + math.pi * 0.85, 12)]
        G.tube(arc, [0.0045] + [0.0062] * 10 + [0.0045], "gonad", 0.0, 0.003)
    go, Vg, Ng = kit.mesh("gonads", G, voxel=0.0016 if preview else 0.0008, smooth=4, parent=jelly)
    gm, Nn_, Ln_ = kit._new_mat("gonad_m"); gb = Nn_["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (0.72, 0.30, 0.70, 1); gb.inputs["Subsurface Weight"].default_value = 0.0
    gb.inputs["Emission Color"].default_value = (0.75, 0.40, 0.80, 1); gb.inputs["Emission Strength"].default_value = 0.12
    gb.inputs["Subsurface Scale"].default_value = 0.002; gb.inputs["Subsurface Radius"].default_value = (1.0, 0.5, 0.9)
    gb.inputs["Roughness"].default_value = 0.4; gb.inputs["Transmission Weight"].default_value = 0.2
    tc = Nn_.new("ShaderNodeTexCoord"); nz = Nn_.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 600.0
    Ln_.new(tc.outputs["Object"], nz.inputs["Vector"]); bp = Nn_.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.0005
    Ln_.new(nz.outputs["Fac"], bp.inputs["Height"]); Ln_.new(bp.outputs["Normal"], gb.inputs["Normal"])
    go.data.materials.append(gm)
    # ------------------------------------------------------------------ oral arms: four frilly ribbons hanging from the centre
    rng = np.random.default_rng(3); verts, faces, mk = [], [], []
    for k in range(4):
        a0 = 2 * math.pi * k / 4 + rng.normal() * 0.15
        dirh = np.array([math.cos(a0), math.sin(a0), 0.0])
        ctrl = [np.array([0, 0, -0.012]) + dirh * 0.006, dirh * 0.028 + np.array([0, 0, -0.04]), dirh * 0.042 + np.array([0, 0, -0.075]),
                dirh * 0.05 + np.array([0.008 * rng.normal(), 0.008 * rng.normal(), -0.11]), dirh * 0.055 + np.array([0, 0, -0.135])]
        cl = spline(ctrl, 60); nu, nv = len(cl), 9; base = len(verts)
        for i in range(nu):
            u = i / (nu - 1); t = cl[min(i + 1, nu - 1)] - cl[max(i - 1, 0)]; t /= np.linalg.norm(t)
            side = np.cross(t, dirh); side /= np.linalg.norm(side) + 1e-9; nrm = np.cross(side, t)
            w = 0.024 * (0.5 + math.sin(math.pi * min(1, u * 1.1)) * 0.8) * (1 - 0.45 * u)
            for j in range(nv):
                v = j / (nv - 1) * 2 - 1
                ruff = math.sin(u * 110 + v * 4) * 0.005 * abs(v) ** 1.5 + math.sin(u * 31 + 1.3) * 0.0025 * abs(v)
                p = cl[i] + side * w * v + nrm * (ruff + 0.006 * (1 - v * v) * (1 - u))
                verts.append(p); mk.append(0.25 + 0.55 * abs(v) ** 3)
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = base + i * nv + j; faces.append((q, q + 1, q + nv + 1, q + nv))
    me = bpy.data.meshes.new("oral_arms"); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ao = bpy.data.objects.new("oral_arms", me); sc.collection.objects.link(ao); ao.parent = jelly
    kit.set_attr(ao, np.array(mk), "milk"); me.materials.append(_glass("arm_m", tint=(0.92, 0.9, 1.0), milk=0.0, rough=0.2))
    so = ao.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.0025; so.offset = 0; kit.subsurf(ao, 1)
    # ------------------------------------------------------------------ marginal tentacles: a fringe of fine threads
    n = 520 if not preview else 260
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.normal(size=n) * 0.004
    roots = np.stack([np.cos(a) * R * 0.975, np.sin(a) * R * 0.975, np.full(n, -0.003)], 1)
    out = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1)
    d = out * 0.35 + np.array([0, 0, -1.0]) + rng.normal(size=(n, 3)) * 0.08; d /= np.linalg.norm(d, axis=1)[:, None]
    L = 0.05 + 0.06 * rng.random(n)
    wav = lambda u: np.stack([np.sin(u * 9 + a * 3), np.cos(u * 7 + a * 5), np.zeros(n)], 1) * 0.12 - out * 0.25
    tm = kit.strand_mat("tent_m", rough=0.3); tb = next(x for x in tm.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    tb.inputs["Transmission Weight"].default_value = 0.6; tb.inputs["Subsurface Weight"].default_value = 0.4
    tob = kit.strands("tentacles", roots, d, L, 0.00028, tm, np.tile([0.85, 0.85, 0.92], (n, 1)), segs=6, curl=wav, tip=0.3, parent=jelly)

    # ------------------------------------------------------------------ the pulse: two contractions per loop
    def animate(frames):
        for f in range(1, frames + 2):
            ph = 2 * math.pi * 2 * (f - 1) / frames
            p = (0.5 - 0.5 * math.cos(ph)) ** 1.5
            jelly.scale = (1 - 0.08 * p, 1 - 0.08 * p, 1 + 0.10 * p); jelly.keyframe_insert("scale", frame=f)
            jelly.location = (0, 0, 0.012 * math.sin(ph - 0.6)); jelly.keyframe_insert("location", frame=f)
        kit.linear(jelly)

    # ------------------------------------------------------------------ the deep: blue gradient, light from the surface, marine snow
    kit.gradient_world(top=(0.10, 0.42, 0.62), horizon=(0.006, 0.045, 0.10), bottom=(0.0, 0.006, 0.02), strength=1.0)
    lights = [kit.sun(78, -20, strength=2.0, angle_deg=8.0, colour=(0.75, 0.92, 1.0)),
              kit.area("rim", (0.15, 0.45, 0.4), (0, 0, -0.03), 0.4, 12.0, (0.7, 0.9, 1.0))]
    for lo in lights: lo.visible_transmission = False   # the dome would otherwise lens the light sources into white blobs
    for lo in lights: lo.visible_glossy = False           # under water light arrives diffused: no mirror-sharp discs on the dome
    import bmesh
    bm = bmesh.new(); prng = np.random.default_rng(11)
    for i in range(1400):
        p = prng.uniform(-1, 1, 3) * np.array([1.2, 1.2, 0.8]); p[2] -= 0.05
        if np.linalg.norm(p[:2]) < 0.16 and -0.22 < p[2] < 0.06: continue
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0006 + 0.0012 * prng.random() ** 2)
        for v in g["verts"]: v.co += __import__("mathutils").Vector(p)
    sm = bpy.data.meshes.new("snow"); bm.to_mesh(sm); bm.free()
    so2 = bpy.data.objects.new("marine_snow", sm); sc.collection.objects.link(so2)
    snm, Ns, Ls = kit._new_mat("snow_m"); sb = Ns["Principled BSDF"]; sb.inputs["Base Color"].default_value = (0.8, 0.85, 0.85, 1)
    sb.inputs["Emission Color"].default_value = (0.6, 0.8, 0.9, 1); sb.inputs["Emission Strength"].default_value = 0.6; sm.materials.append(snm)
    c = sc.cycles; c.transmission_bounces = 12; c.max_bounces = 12; c.transparent_max_bounces = 8
    return dict(centre=(0, 0, -0.035), H=0.26, lens=85, fstop=2.8, elev=22, fill=0.62, exposure=0.3, start=0, animate=animate)
