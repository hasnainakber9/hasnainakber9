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

def add_hair(obj, mat, count, length=None, radius=None, normal=0.6, rand=0.4, tangent=0.0, seed=1, clump=0.0, world_len=None):
    """Record a hair spec on a mesh; grow_hair() builds the strands once the scene has its final, real-world scale."""
    specs = list(obj.get("hair_specs", [])) if "hair_specs" in obj else []
    specs.append(dict(mat=mat.name, count=count, radius=radius, normal=normal, rand=rand, seed=seed, world_len=world_len))
    import json; obj["hair_specs"] = json.dumps(specs)

def grow_hair(parent):
    """Build each recorded hair spec as a Curves object (Cycles renders curves natively): roots sampled on the emitter's
    surface by area, a direction between the surface normal and random, a slight droop, a taper to the tip. All in
    world units (metres); the strands are parented to the turntable so they turn with the subject."""
    import json
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); made = 0
    for o in list(sc.objects):
        if o.type != "MESH" or "hair_specs" not in o: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
        nv = len(me.vertices); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(oe.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
        nt = len(me.loop_triangles); tri = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
        oe.to_mesh_clear()
        a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]; cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1) + 1e-30; nrm = cr / area[:, None]
        for sp in json.loads(o["hair_specs"]):
            rng = np.random.default_rng(sp["seed"]); n = sp["count"]
            t = rng.choice(nt, n, p=area / area.sum()); u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
            root = a[t] + (b[t] - a[t]) * u[:, None] + (c[t] - a[t]) * v[:, None]
            d = nrm[t] * sp["normal"] + rng.normal(size=(n, 3)) * sp["rand"]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12
            L = sp["world_len"] * (0.6 + 0.8 * rng.random(n))[:, None]; droop = np.array([0, 0, -1.0]) * 0.18
            mid = root + d * L * 0.5 + droop * L * 0.25; tip = root + d * L + droop * L
            pts = np.stack([root, mid, tip], 1).reshape(-1, 3)
            cv = bpy.data.hair_curves.new(f"hair_{o.name}"); cv.add_curves([3] * n)
            cv.position_data.foreach_set("vector", pts.astype(np.float32).ravel())
            ra = cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT")
            r0 = sp["radius"]; ra.data.foreach_set("value", np.tile(np.array([r0, r0 * 0.6, r0 * 0.15], np.float32), n))
            cv.materials.append(bpy.data.materials[sp["mat"]])
            ob = bpy.data.objects.new(f"hair_{o.name}", cv); sc.collection.objects.link(ob)
            ob.parent = parent; ob.matrix_parent_inverse = parent.matrix_world.inverted()
            made += n
    return made

def objects_with(mat_name):
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and any(s.material and s.material.name == mat_name for s in o.material_slots)]


def scute_rings(m, spacing_px=16.0, fade_px=260.0, strength=1.6, dist=0.006, size=1.0):
    """Growth rings on a tortoise shell: real scutes grow rings parallel to their edges. The seams are the dark lines of
    the shell's own colour texture, so a distance transform from them gives, at every texel, the distance to the edge of
    its scute; rings are a cosine of that distance, strongest near the edges and fading toward each scute's centre."""
    from scipy import ndimage
    b = bsdf_of(m)
    src = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name != "Non-Color")
    img = src.image; w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    lum = px[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    seam = lum < np.percentile(lum, 9)                                  # the dark seam lines
    d = ndimage.distance_transform_edt(~seam).astype(np.float32)
    ring = 0.5 + 0.5 * np.cos(2 * np.pi * d / spacing_px) * np.exp(-d / fade_px)
    ring = ndimage.gaussian_filter(ring, 0.8)
    hgt = bpy.data.images.new("scute_rings", w, h, alpha=False, float_buffer=True)
    out = np.dstack([ring, ring, ring, np.ones_like(ring)]).astype(np.float32); hgt.pixels.foreach_set(out.ravel()); hgt.colorspace_settings.name = "Non-Color"
    nt, N, L = nodes(m)
    t2 = N.new("ShaderNodeTexImage"); t2.image = hgt; t2.interpolation = "Cubic"
    if src.inputs["Vector"].is_linked: L.new(src.inputs["Vector"].links[0].from_socket, t2.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = size * dist
    L.new(t2.outputs["Color"], bp.inputs["Height"])
    if b.inputs["Normal"].is_linked: L.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    # the rings also show in colour: slightly darker troughs
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.7
    cur = b.inputs["Base Color"].links[0].from_socket; L.new(cur, mx.inputs["A"])
    ramp = N.new("ShaderNodeMapRange"); ramp.inputs["To Min"].default_value = 0.55; L.new(t2.outputs["Color"], ramp.inputs["Value"])
    L.new(ramp.outputs["Result"], mx.inputs["B"]); L.new(mx.outputs[2], b.inputs["Base Color"])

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
        add_hair(o, dark, 4200, S * 0.016, RH * 0.0004, normal=0.35, rand=0.35, seed=10 + i, world_len=RH * 0.012)
    for i, o in enumerate(objects_with(thorax)):
        add_hair(o, gold, 9000, S * 0.028, RH * 0.00035, normal=0.8, rand=0.45, seed=30 + i, world_len=RH * 0.035)
    for i, o in enumerate(objects_with(abdomen)):
        add_hair(o, pale, 8000, S * 0.022, RH * 0.0003, normal=0.55, rand=0.5, seed=50 + i, world_len=RH * 0.028)
    for i, o in enumerate(objects_with(head)):
        add_hair(o, dark, 900, S * 0.012, RH * 0.00022, normal=0.7, rand=0.3, seed=70 + i, world_len=RH * 0.01)

# ------------------------------------------------------------------ the tortoise
def _vcol(o):
    """Per-vertex colours of a mesh (its first colour attribute), as an (n, 3) array, or None."""
    me = o.data; at = me.color_attributes[0] if len(me.color_attributes) else None
    if at is None: return None
    a = np.empty(len(at.data) * 4, np.float32); at.data.foreach_get("color", a); a = a.reshape(-1, 4)[:, :3]
    if at.domain == "CORNER":   # average the corners onto their vertices
        vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
        acc = np.zeros((len(me.vertices), 3), np.float32); cnt = np.zeros(len(me.vertices), np.float32)
        np.add.at(acc, vi, a); np.add.at(cnt, vi, 1); a = acc / np.maximum(cnt, 1)[:, None]
    return a

def vertex_rings(o, spacing, fade, seam_pct=10):
    """Growth rings on a shell coloured per vertex: the darkest vertices are the seams between scutes; each vertex's
    distance to the nearest seam (3D, close to geodesic at this scale) gives rings parallel to its scute's edge.
    Stored as a point attribute 'rings' (0..1) for the material."""
    from scipy.spatial import cKDTree
    me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    c = _vcol(o); lum = c @ np.array([0.3, 0.59, 0.11], np.float32)
    seam = lum < np.percentile(lum, seam_pct)
    dist, _ = cKDTree(co[seam]).query(co)
    ring = 0.5 + 0.5 * np.cos(2 * np.pi * dist / spacing) * np.exp(-dist / fade)
    at = me.attributes.get("rings") or me.attributes.new("rings", "FLOAT", "POINT"); at.data.foreach_set("value", ring.astype(np.float32))
    return ring

def ring_shading(m, size, strength=1.2, dist=0.004, colour=0.6):
    nt, N, L = nodes(m); b = bsdf_of(m)
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "rings"
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = size * dist
    L.new(at.outputs["Fac"], bp.inputs["Height"])
    if b.inputs["Normal"].is_linked: L.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = colour
    cur = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].is_linked else None
    if cur: L.new(cur, mx.inputs["A"])
    else: mx.inputs["A"].default_value = b.inputs["Base Color"].default_value
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.6; L.new(at.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], mx.inputs["B"]); L.new(mx.outputs[2], b.inputs["Base Color"])

def tortoise(model_size, real_height=0.3):
    """Shell, plastron and skin are coloured per vertex: classify each big mesh by its average colour (the shell is the
    most yellow), give the shell growth rings, pitted keratin, scratches and wear, and the skin raised scales."""
    S = model_size
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons) > 5000]
    cols = {o: _vcol(o) for o in meshes}; cols = {o: c.mean(0) for o, c in cols.items() if c is not None}
    # the skin is the greyest big mesh; the carapace is the one that reaches highest; anything else yellow is the plastron
    skin_obj = min(cols, key=lambda o: cols[o][0] - cols[o][2]) if cols else None
    top = lambda o: max((o.matrix_world @ __import__("mathutils").Vector(c)).z for c in o.bound_box)
    shells = sorted([o for o in cols if o is not skin_obj], key=top, reverse=True)
    skin_objs = [skin_obj] if skin_obj else []
    print("tortoise: carapace/plastron", [o.name for o in shells], "skin", [o.name for o in skin_objs], flush=True)
    for o in skin_objs:
        for sl in o.material_slots:
            m = sl.material
            weather(m, S, dirt=(0.22, 0.2, 0.17), dirt_amt=0.6, dust=(0.6, 0.57, 0.5), dust_amt=0.18, edge=0.08, ao_dist=0.03)
            bump(m, S, "voronoi", scale=70, strength=0.9, dist=0.006)
            bsdf_of(m).inputs["Subsurface Weight"].default_value = 0.06
    for shell_obj in shells:
        vertex_rings(shell_obj, spacing=S * 0.012, fade=S * 0.09)
        m = shell_obj.material_slots[0].material
        ring_shading(m, S)
        weather(m, S, dirt=(0.25, 0.18, 0.1), dirt_amt=0.45, dust=(0.62, 0.56, 0.46), dust_amt=0.1, edge=0.1, ao_dist=0.05)
        bump(m, S, "pits", scale=300, strength=0.08, dist=0.001)
        bump(m, S, "scratch", scale=12, strength=0.3, dist=0.001)
        b = bsdf_of(m); b.inputs["Coat Weight"].default_value = 0.15; b.inputs["Coat Roughness"].default_value = 0.4
    for m in bpy.data.materials:   # eyes: wet
        b = bsdf_of(m) if m.node_tree else None
        if b and b.inputs["Roughness"].default_value < 0.1:
            b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.02

DETAILERS = {"mosquito": mosquito, "tortoise": tortoise}
