"""European hedgehog (Erinaceus europaeus), real size (about 22 cm long), walking on an autumn forest floor in low
warm sun. About 7,000 spines as curves, each banded cream / dark brown / cream along its length and fanning back
from the crown; coarse brown fur on the face, flanks, belly and legs; a pointed snout with a wet black nose, small
glossy black eyes, small rounded ears and long whiskers."""
import math
import numpy as np
import bpy
import kit
import sets_a

META = dict(
    title="European hedgehog on autumn leaves in warm evening light, 3D render",
    keywords="hedgehog, european hedgehog, erinaceus europaeus, spines, prickly, quills, mammal, animal, wildlife, nature, "
             "autumn, fall, leaves, forest floor, woodland, garden, cute, small, nocturnal, hibernation, insectivore, snout, "
             "golden hour, warm light, october, november, british wildlife, conservation, biodiversity, ecology, biology, "
             "zoology, education, pet, 3d render, cgi, realistic, depth of field, bokeh, background, orbit, 360, seamless loop, animation",
)

def spine_mat():
    """Keratin spines banded along their length (Curves Info intercept: 0 at the root, 1 at the tip)."""
    m, N, L = kit._new_mat("spines"); b = N["Principled BSDF"]
    hi = N.new("ShaderNodeHairInfo"); cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.50, 0.44, 0.34, 1); e[1].position = 1.0; e[1].color = (0.70, 0.62, 0.48, 1)
    for pos, c in ((0.14, (0.46, 0.39, 0.29)), (0.24, (0.075, 0.048, 0.028)), (0.80, (0.050, 0.033, 0.020)), (0.88, (0.60, 0.53, 0.40))):
        n = e.new(pos); n.color = (*c, 1)
    L.new(hi.outputs["Intercept"], cr.inputs["Fac"])
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "col"
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    L.new(cr.outputs["Color"], mx.inputs["A"]); L.new(at.outputs["Color"], mx.inputs["B"]); L.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.38; b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.2
    b.inputs["Subsurface Weight"].default_value = 0.1; b.inputs["Subsurface Scale"].default_value = 0.001
    return m

def spiny(P):
    """Where the spiny mantle grows: everything above the side line, back from a peak on the forehead."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    yf = -0.068 + 0.30 * np.abs(x) + np.maximum(0, 0.058 - z) * 0.7
    return kit.smoothstep(0.022, 0.028, z) * kit.smoothstep(yf - 0.002, yf + 0.004, y)

def build(preview=False):
    B = kit.Body(); E = kit.ellipsoid; C = kit.cone; S = kit.sphere
    B.add(E((0, 0.018, 0.048), (0.056, 0.086, 0.044)), "body")
    B.add(E((0, 0.012, 0.034), (0.046, 0.074, 0.028)), "belly", 0.012)
    B.add(E((0, -0.056, 0.042), (0.029, 0.031, 0.027)), "head", 0.015)
    B.add(C((0, -0.074, 0.039), (0, -0.106, 0.031), 0.018, 0.0068), "snout", 0.010)
    B.add(E((0, -0.1095, 0.0310), (0.0062, 0.0048, 0.0052)), "nose", 0.002)
    for sx in (-1, 1):
        B.add(E((sx * 0.024, -0.054, 0.060), (0.0085, 0.0035, 0.0090), (0, 0, sx * 20)), "ear", 0.004)
        for (y0, sp) in ((-0.040, -1), (0.066, 1)):    # front and hind legs, short, slightly splayed
            top = (sx * 0.026, y0, 0.026); ft = (sx * 0.032, y0 - 0.010 * (sp < 0) + 0.004 * (sp > 0), 0.0055)
            B.add(C(top, ft, 0.0105, 0.0068), "leg", 0.006)
            B.add(E((ft[0], ft[1] - 0.006, 0.0032), (0.0075, 0.010, 0.0032)), "foot", 0.004)
            for k in range(5):
                a = math.radians(-40 + k * 20); tip = (ft[0] + sx * 0.002 + math.sin(a) * 0.009, ft[1] - 0.010 - math.cos(a) * 0.006, 0.0018)
                B.add(C((ft[0] + math.sin(a) * 0.004, ft[1] - 0.010, 0.0025), tip, 0.0018, 0.0012), "foot", 0.0015)
    ob, V, N = kit.mesh("hedgehog", B, voxel=0.0012 if preview else 0.0006, smooth=6)
    W = B.labels(V, 0.003); g = lambda k: W.get(k, 0)
    skinc = kit.mix((0.08, 0.055, 0.04), (0.15, 0.10, 0.075), kit.vnoise(V, 300, 3))
    col = kit.mix(skinc, (0.010, 0.008, 0.008), g("nose"))
    col = kit.mix(col, (0.16, 0.10, 0.08), g("foot") * 0.8)
    col = kit.mix(col, (0.10, 0.07, 0.05), g("ear") * 0.6)
    kit.set_colour(ob, col)
    m = kit.skin("hedgehog_skin", rough=0.5, sss=0.25, sss_radius=(1.0, 0.45, 0.3), sss_scale=0.003, spec=0.45)
    # the nose is wet: a glossy coat only where the nose is (attribute 'wet')
    kit.set_attr(ob, np.clip(g("nose") * 1.5, 0, 1), "wet")
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]; wa = nt.nodes.new("ShaderNodeAttribute"); wa.attribute_name = "wet"
    nt.links.new(wa.outputs["Fac"], bsdf.inputs["Coat Weight"]); bsdf.inputs["Coat Roughness"].default_value = 0.05
    kit.add_bump(m, "noise", 1500, 0.3, 0.0002, detail=6)
    ob.data.materials.append(m); kit.subsurf(ob, 1)

    for sx in (-1, 1):
        kit.eye(f"eye{sx}", (sx * 0.0190, -0.0790, 0.0475), 0.0040, (sx * 0.62, -0.72, 0.22),
                iris=((0.03, 0.02, 0.014), (0.012, 0.009, 0.007)), pupil="round", pupil_size=0.5, iris_size=1.2, seed=8 + sx)

    rng = np.random.default_rng(1)
    # ---------------------------------------------------------------- spines
    ns = 2500 if preview else 7000
    P, Nn, _ = kit.surface_samples(ob, ns, seed=2, mask=lambda P, N: spiny(P))
    crown = np.array((0, -0.060, 0.085))
    flow = (P - crown) + np.array((0, 0.05, 0.0)); flow /= np.linalg.norm(flow, axis=1)[:, None]
    d = kit.comb(P, Nn, flow, lift=0.32, jitter=0.10, seed=3)
    ln = 0.021 * (0.8 + 0.4 * rng.random(len(P))) * (0.55 + 0.45 * kit.smoothstep(-0.07, -0.035, P[:, 1]))
    tint = (0.85 + 0.3 * rng.random(len(P)))[:, None] * np.ones((1, 3))
    curl = lambda u: -Nn * 0.06
    kit.strands("spines", P - Nn * 0.001, d, ln, 0.00016, spine_mat(), tint, segs=5, tip=0.12, radius_root=0.00055, curl=curl)

    # ---------------------------------------------------------------- fur on face, flanks, belly, legs
    nf = 12000 if preview else 28000
    P2, N2, _ = kit.surface_samples(ob, nf, seed=4, mask=lambda P, N: (1 - spiny(P)) * (P[:, 2] > 0.006) * (P[:, 1] > -0.104))
    snout = np.clip(1 - np.linalg.norm(P2 - np.array((0, -0.104, 0.032)), axis=1) / 0.045, 0, 1)
    flow2 = np.c_[np.zeros(len(P2)), np.ones(len(P2)), -0.5 * np.ones(len(P2))]; flow2 /= np.linalg.norm(flow2, axis=1)[:, None]
    d2 = kit.comb(P2, N2, flow2, lift=0.30, jitter=0.25, seed=5)
    l2 = (0.011 - 0.0075 * snout) * (0.6 + 0.8 * rng.random(len(P2)))
    face = np.clip(1 - np.linalg.norm(P2 - np.array((0, -0.080, 0.044)), axis=1) / 0.03, 0, 1)
    fc = kit.mix((0.07, 0.045, 0.028), (0.17, 0.115, 0.07), rng.random(len(P2)) ** 2)
    fc = kit.mix(fc, (0.035, 0.024, 0.017), snout * 0.7)
    fc = kit.mix(fc, (0.14, 0.105, 0.075), face * (1 - snout) * 0.5)
    kit.strands("fur", P2 - N2 * 0.0004, d2, l2, 0.00007, kit.hair_mat("fur", rough=0.4), fc, segs=4, droop=0.25, tip=0.2, radius_root=0.00011)
    # whiskers
    nw = 40; ang = rng.random(nw) * 2 * math.pi
    wr = np.c_[np.sign(np.cos(ang)) * (0.006 + 0.002 * rng.random(nw)), -0.097 + 0.01 * rng.random(nw), 0.033 + 0.006 * rng.random(nw)]
    wd = np.c_[np.sign(wr[:, 0]) * 0.8, -0.5 * np.ones(nw), (rng.random(nw) - 0.6) * 0.5]; wd /= np.linalg.norm(wd, axis=1)[:, None]
    kit.strands("whiskers", wr, wd, 0.018 + 0.012 * rng.random(nw), 0.00002, kit.hair_mat("whisker", rough=0.25), np.full((nw, 3), 0.04),
                segs=4, droop=0.25, tip=0.3, radius_root=0.00007)

    # ---------------------------------------------------------------- autumn forest floor, low warm sun
    H = 0.11
    gr, h = sets_a.ground(H, extent=30, relief=0.3)
    sets_a.leaves(H, 380 if preview else 560, 0.0, 6.5, size=(0.4, 0.85), hfn=h, avoid=(0, 0.01, 0.045, 0.085), seed=7, curl=0.22, palette=[tuple(0.6 * np.array(c)) for c in sets_a.AUTUMN])
    sets_a.twigs(H, 5, 1.2, 6, h, avoid=(0, 0.01, 0.06, 0.1), seed=12)
    sets_a.woodland_world(strength=0.9, warm=True)
    kit.sun(16, -65, strength=3.6, angle_deg=2.0, colour=(1.0, 0.80, 0.58))
    return dict(centre=(0, -0.012, 0.045), H=0.11, lens=85, fstop=7, elev=16, focus=(0, -0.074, 0.046), fill=0.46, exposure=0.3, start=-30)
