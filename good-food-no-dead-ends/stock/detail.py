"""Surface detail for photoreal renders of our own models (imported by render_blender.py).

The models were built in code for meme panels seen from a distance. Close up, what makes a real subject read as real
is fine detail: hairs and scales on an insect, dirt in the seams and dust on the top of a tortoise shell, worn edges,
pitted keratin, wet eyes. Everything here is procedural (no third-party textures), so the renders stay fully ours.
"""
import math, random
import bpy
import numpy as np

def nodes(m):
    nt = m.node_tree; return nt, nt.nodes, nt.links

def bsdf_of(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)

def mean_colour(m):
    """Average base colour, from its texture if it has one (vertex colours count as 'unknown')."""
    b = bsdf_of(m); s = b.inputs["Base Color"]
    if not s.is_linked: return tuple(s.default_value[:3])
    src = s.links[0].from_node
    while src.type not in ("TEX_IMAGE", "VERTEX_COLOR", "ATTRIBUTE") and src.inputs and any(i.is_linked for i in src.inputs):
        src = next(i for i in src.inputs if i.is_linked).links[0].from_node
    if src.type == "TEX_IMAGE" and src.image:
        px = np.empty(len(src.image.pixels), np.float32); src.image.pixels.foreach_get(px)
        return tuple(px.reshape(-1, 4)[:, :3].mean(0))
    return None

def base_socket(m):
    """The socket currently feeding Base Color (or None) and its default."""
    b = bsdf_of(m); s = b.inputs["Base Color"]
    return (s.links[0].from_socket if s.is_linked else None), tuple(s.default_value)

def weather(m, size, dirt=(0.18, 0.15, 0.12), dirt_amt=0.55, dust=(0.62, 0.58, 0.52), dust_amt=0.18, edge=0.12, ao_dist=0.04):
    """Cavity dirt (ambient occlusion), dust on upward faces, lighter worn edges, mixed over the base colour."""
    nt, N, L = nodes(m); b = bsdf_of(m)
    src, dflt = base_socket(m)
    base = src
    if base is None:
        rgb = N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = dflt; base = rgb.outputs[0]
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.samples = 12; ao.inputs["Distance"].default_value = size * ao_dist
    # dirt where AO is low, broken up by noise so it is not a clean gradient
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 18 / size; n1.inputs["Detail"].default_value = 8
    tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], n1.inputs["Vector"])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(ao.outputs["AO"], inv.inputs[1])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; L.new(inv.outputs[0], mul.inputs[0]); L.new(n1.outputs["Fac"], mul.inputs[1])
    pw = N.new("ShaderNodeMath"); pw.operation = "MULTIPLY"; pw.inputs[1].default_value = dirt_amt * 2.2; pw.use_clamp = True; L.new(mul.outputs[0], pw.inputs[0])
    mix1 = N.new("ShaderNodeMix"); mix1.data_type = "RGBA"; mix1.blend_type = "MULTIPLY"
    L.new(pw.outputs[0], mix1.inputs["Factor"]); L.new(base, mix1.inputs["A"]); mix1.inputs["B"].default_value = (*dirt, 1)
    # dust on faces that look up (world Z), patchy
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
    up = N.new("ShaderNodeMapRange"); up.inputs["From Min"].default_value = 0.55; up.inputs["From Max"].default_value = 1.0; L.new(sep.outputs["Z"], up.inputs["Value"])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 40 / size; n2.inputs["Detail"].default_value = 10; L.new(tc.outputs["Object"], n2.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.75; L.new(n2.outputs["Fac"], mr.inputs["Value"])
    dm = N.new("ShaderNodeMath"); dm.operation = "MULTIPLY"; L.new(up.outputs["Result"], dm.inputs[0]); L.new(mr.outputs["Result"], dm.inputs[1])
    dm2 = N.new("ShaderNodeMath"); dm2.operation = "MULTIPLY"; dm2.inputs[1].default_value = dust_amt; L.new(dm.outputs[0], dm2.inputs[0])
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"; L.new(dm2.outputs[0], mix2.inputs["Factor"]); L.new(mix1.outputs[2], mix2.inputs["A"]); mix2.inputs["B"].default_value = (*dust, 1)
    # worn edges: convex places (pointiness) a little lighter
    pt = N.new("ShaderNodeMapRange"); pt.inputs["From Min"].default_value = 0.52; pt.inputs["From Max"].default_value = 0.62; L.new(geo.outputs["Pointiness"], pt.inputs["Value"])
    em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = edge; L.new(pt.outputs["Result"], em.inputs[0])
    mix3 = N.new("ShaderNodeMix"); mix3.data_type = "RGBA"; mix3.blend_type = "SCREEN"; L.new(em.outputs[0], mix3.inputs["Factor"]); L.new(mix2.outputs[2], mix3.inputs["A"]); mix3.inputs["B"].default_value = (0.55, 0.52, 0.47, 1)
    L.new(mix3.outputs[2], b.inputs["Base Color"])
    # dust is matte
    if not b.inputs["Roughness"].is_linked:
        r0 = b.inputs["Roughness"].default_value; rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = r0; rr.inputs["To Max"].default_value = 0.95
        L.new(dm2.outputs[0], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])

def bump(m, size, kind="voronoi", scale=60.0, strength=0.35, dist=0.004, extra=None):
    """Replace/extend the normal input with a procedural relief: 'voronoi' scales, 'pits' (pitted keratin), 'scratch'."""
    nt, N, L = nodes(m); b = bsdf_of(m)
    tc = N.new("ShaderNodeTexCoord")
    if kind == "voronoi":
        t = N.new("ShaderNodeTexVoronoi"); t.feature = "DISTANCE_TO_EDGE"; t.inputs["Scale"].default_value = scale / size; t.inputs["Randomness"].default_value = 0.85
        L.new(tc.outputs["Object"], t.inputs["Vector"]); h = t.outputs["Distance"]
        cl = N.new("ShaderNodeMapRange"); cl.inputs["From Max"].default_value = 0.18; L.new(h, cl.inputs["Value"]); h = cl.outputs["Result"]
    elif kind == "pits":
        t = N.new("ShaderNodeTexVoronoi"); t.inputs["Scale"].default_value = scale / size; L.new(tc.outputs["Object"], t.inputs["Vector"])
        cl = N.new("ShaderNodeMapRange"); cl.inputs["From Max"].default_value = 0.35; L.new(t.outputs["Distance"], cl.inputs["Value"]); h = cl.outputs["Result"]
    else:  # scratch: very stretched noise, thresholded
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 40.0); L.new(tc.outputs["Object"], mp.inputs["Vector"])
        t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale / size; t.inputs["Detail"].default_value = 3; L.new(mp.outputs[0], t.inputs["Vector"])
        cl = N.new("ShaderNodeMapRange"); cl.inputs["From Min"].default_value = 0.48; cl.inputs["From Max"].default_value = 0.52; cl.inputs["To Min"].default_value = 1.0; cl.inputs["To Max"].default_value = 0.0
        L.new(t.outputs["Fac"], cl.inputs["Value"]); h = cl.outputs["Result"]
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = size * dist
    L.new(h, bp.inputs["Height"])
    if b.inputs["Normal"].is_linked: L.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return bp

def hair_material(name, colour, melanin=None, rough=0.35):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    if melanin is not None:
        h.parametrization = "MELANIN"; h.inputs["Melanin"].default_value = melanin[0]; h.inputs["Melanin Redness"].default_value = melanin[1]
    else:
        h.parametrization = "COLOR"; h.inputs["Color"].default_value = (*colour, 1)
    h.inputs["Roughness"].default_value = rough
    nt.links.new(h.outputs[0], out.inputs["Surface"]); return m

def add_hair(obj, mat, count, length, radius, normal=0.6, rand=0.4, tangent=0.0, seed=1, clump=0.0):
    """Static particle hair on a mesh. length and radius are in the object's local units."""
    obj.data.materials.append(mat); slot = len(obj.data.materials)
    mod = obj.modifiers.new("hair", "PARTICLE_SYSTEM"); ps = mod.particle_system; st = ps.settings
    st.type = "HAIR"; st.count = count; st.hair_length = length; st.use_advanced_hair = True
    st.emit_from = "FACE"; st.use_emit_random = True; st.use_even_distribution = True
    st.normal_factor = normal; st.factor_random = rand; st.tangent_factor = tangent; st.tangent_phase = 0.0
    st.material = slot; st.display_step = 3; st.render_step = 3; st.hair_step = 4
    st.root_radius = 1.0; st.tip_radius = 0.15; st.radius_scale = radius; st.use_close_tip = True
    st.child_type = "NONE"; ps.seed = seed
    if clump: st.child_type = "INTERPOLATED"; st.rendered_child_count = 2; st.child_nbr = 2; st.clump_factor = clump
    return ps

def objects_with(mat_name):
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and any(s.material and s.material.name == mat_name for s in o.material_slots)]

# ------------------------------------------------------------------ the mosquito
def mosquito(model_size, real_height=0.006):
    """model_size: the model's height in its own (glTF) units, so detail scales with it. Hair radius is in world
    units (Blender does not scale it with the object), so it is set from the subject's real height."""
    S = model_size; RH = real_height
    def mat(n): return bpy.data.materials.get(n)
    legs, abdomen, thorax, head, eyes, facets = "Material_12", "Material_1", "Material_0", "Material_2", "Material_3", "Material_4"
    # scales on the legs and abdomen: tiny overlapping plates (voronoi relief) with a faint thin-film sheen
    for n, sc in [(legs, 900), (abdomen, 520), (thorax, 600), (head, 700)]:
        m = mat(n)
        if not m: continue
        bump(m, S, "voronoi", scale=sc, strength=0.45, dist=0.0015)
        b = bsdf_of(m); b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.25
        try: b.inputs["Thin Film Thickness"].default_value = 380.0; b.inputs["Thin Film IOR"].default_value = 1.45
        except KeyError: pass
    # compound eyes: a hexagonal-ish facet relief over the eye spheres, glassy
    if mat(eyes):
        bump(mat(eyes), S, "voronoi", scale=2400, strength=0.6, dist=0.0006)
        e = bsdf_of(mat(eyes)); e.inputs["Coat Weight"].default_value = 1.0; e.inputs["Coat Roughness"].default_value = 0.04; e.inputs["Roughness"].default_value = 0.3
    # setae: dark bristles on the legs, golden-brown hairs on the thorax, pale setae on the abdomen, fine hairs on the head
    dark = hair_material("setae_dark", (0.02, 0.012, 0.008), melanin=(0.92, 0.6), rough=0.3)
    gold = hair_material("setae_gold", (0.35, 0.24, 0.12), melanin=(0.45, 0.75), rough=0.32)
    pale = hair_material("setae_pale", (0.55, 0.45, 0.32), melanin=(0.3, 0.55), rough=0.34)
    for i, o in enumerate(objects_with(legs)):
        add_hair(o, dark, 2600, S * 0.016, RH * 0.00035, normal=0.35, rand=0.35, seed=10 + i)
    for i, o in enumerate(objects_with(thorax)):
        add_hair(o, gold, 5000, S * 0.028, RH * 0.0003, normal=0.8, rand=0.45, seed=30 + i)
    for i, o in enumerate(objects_with(abdomen)):
        add_hair(o, pale, 4200, S * 0.022, RH * 0.00028, normal=0.55, rand=0.5, seed=50 + i)
    for i, o in enumerate(objects_with(head)):
        add_hair(o, dark, 900, S * 0.012, RH * 0.00022, normal=0.7, rand=0.3, seed=70 + i)

# ------------------------------------------------------------------ the tortoise
def tortoise(model_size, real_height=0.3):
    S = model_size
    tex = [m for m in bpy.data.materials if m.node_tree and bsdf_of(m) and bsdf_of(m).inputs["Base Color"].is_linked]
    shell = skin = None; best = -1
    for m in tex:   # the shell is the most saturated yellow-brown texture; the skin the greyest
        c = mean_colour(m)
        if c is None: continue
        sat = c[0] - c[2]
        if sat > best: best, shell = sat, m
    rest = [m for m in tex if m is not shell]
    for m in rest:
        weather(m, S, dirt=(0.22, 0.2, 0.17), dirt_amt=0.6, dust=(0.6, 0.57, 0.5), dust_amt=0.22, edge=0.08, ao_dist=0.03)
        bump(m, S, "voronoi", scale=110, strength=0.55, dist=0.004)          # scaly skin
        b = bsdf_of(m); b.inputs["Subsurface Weight"].default_value = 0.06
    if shell:
        weather(shell, S, dirt=(0.2, 0.15, 0.09), dirt_amt=0.75, dust=(0.66, 0.6, 0.5), dust_amt=0.3, edge=0.16, ao_dist=0.05)
        bump(shell, S, "pits", scale=160, strength=0.25, dist=0.002)        # pitted keratin
        bump(shell, S, "scratch", scale=12, strength=0.3, dist=0.001)       # fine scratches
        b = bsdf_of(shell); b.inputs["Coat Weight"].default_value = 0.15; b.inputs["Coat Roughness"].default_value = 0.4
    for m in bpy.data.materials:   # eyes: wet; claws: keratin
        b = bsdf_of(m) if m.node_tree else None
        if not b: continue
        if b.inputs["Roughness"].default_value < 0.1 and m not in tex + [shell]:
            b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.02
    return shell, rest

DETAILERS = {"mosquito": mosquito, "tortoise": tortoise}
