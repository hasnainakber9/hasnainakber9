"""Natural settings for photoreal renders (used by render_blender.py with --env outdoor|leaf).

outdoor: physically based sun and sky, dry ground with pebbles and grass, for a tortoise-sized subject.
leaf:    a waxy, translucent green leaf with veins and dew drops, out-of-focus foliage behind, for a macro insect.
All procedural; no third-party assets. Sizes come from the subject's real height H (metres).
"""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector

def _mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes.get("Principled BSDF")

def sun(elev_deg=32, az_deg=-40, strength=4.5, angle_deg=0.6, color=(1.0, 0.96, 0.9)):
    l = bpy.data.lights.new("sun", "SUN"); l.energy = strength; l.angle = math.radians(angle_deg); l.color = color
    o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o)
    e, a = math.radians(elev_deg), math.radians(az_deg)
    d = Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))   # direction toward the sun
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); return o, (e, a)

def sky_world(elev, az, strength=0.25):
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    N, L = w.node_tree.nodes, w.node_tree.links
    sk = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try: sk.sky_type = t; break
        except TypeError: continue
    for k, v in (("sun_disc", False), ("sun_elevation", elev), ("sun_rotation", az + math.pi), ("altitude", 200.0), ("air_density", 1.0), ("dust_density", 1.6)):
        try: setattr(sk, k, v)
        except (AttributeError, TypeError): pass
    bg = N["Background"]; bg.inputs["Strength"].default_value = strength; L.new(sk.outputs["Color"], bg.inputs["Color"])

def foliage_world(strength=1.0):
    """Out-of-focus greenery: big soft blobs of greens and yellow-greens around the scene; the lens blurs it to bokeh."""
    w = bpy.data.worlds.new("foliage"); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    N, L = w.node_tree.nodes, w.node_tree.links
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5.0; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.55
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].position = 0.35; el[0].color = (0.010, 0.030, 0.006, 1); el[1].position = 0.7; el[1].color = (0.20, 0.32, 0.06, 1)
    e2 = el.new(0.55); e2.color = (0.05, 0.12, 0.02, 1); e3 = el.new(0.8); e3.color = (0.75, 0.82, 0.35, 1); e4 = el.new(0.9); e4.color = (2.2, 2.1, 1.2, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"])
    bg = N["Background"]; bg.inputs["Strength"].default_value = strength; L.new(cr.outputs["Color"], bg.inputs["Color"])

def ground(H, extent=60):
    """Dry ground: earthy colours, pebbly relief, matte."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=H * extent); g = bpy.context.object; g.name = "ground"
    rng = np.random.default_rng(2); co = np.empty(len(g.data.vertices) * 3, np.float32); g.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    from scipy import ndimage
    n = 261; f = ndimage.gaussian_filter(rng.normal(size=(n, n)), 3) * 0.06 + ndimage.gaussian_filter(rng.normal(size=(n, n)), 14) * 0.4
    co[:, 2] = f.ravel()[: len(co)] * H * 0.35
    r2 = np.hypot(co[:, 0], co[:, 1]); co[:, 2] *= np.clip(r2 / (H * 1.2), 0, 1)          # flat where the subject stands
    g.data.vertices.foreach_set("co", co.ravel()); g.data.update()
    for p in g.data.polygons: p.use_smooth = True
    m, N, L, b = _mat("soil")
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3.5 / H; n1.inputs["Detail"].default_value = 10; L.new(tc.outputs["Object"], n1.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].color = (0.07, 0.045, 0.025, 1); el[1].color = (0.30, 0.21, 0.12, 1); e = el.new(0.55); e.color = (0.16, 0.105, 0.06, 1)
    L.new(n1.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 14 / H; L.new(tc.outputs["Object"], vo.inputs["Vector"])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 40 / H; n2.inputs["Detail"].default_value = 12; L.new(tc.outputs["Object"], n2.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(vo.outputs["Distance"], ad.inputs[0]); L.new(n2.outputs["Fac"], ad.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = H * 0.01; L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.95
    g.data.materials.append(m); return g

def pebbles(H, n=260, inner=0.55, outer=9.0, seed=4):
    rng = np.random.default_rng(seed)
    m, N, L, b = _mat("rock")
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6 / H; L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.03, 0.026, 1); cr.color_ramp.elements[1].color = (0.15, 0.13, 0.11, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = H * 0.004; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    bm = bmesh.new()
    for i in range(n):
        r = H * (inner + (outer - inner) * rng.random() ** 2); a = rng.random() * 2 * math.pi
        s = H * (0.015 + 0.06 * rng.random() ** 3)
        geom = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        vs = geom["verts"]; sx, sy, sz = s * (0.7 + 0.6 * rng.random()), s * (0.7 + 0.6 * rng.random()), s * (0.35 + 0.3 * rng.random())
        rot = rng.random() * 2 * math.pi
        for v in vs:
            j = 1 + 0.18 * (rng.random() - 0.5)
            x, y, z = v.co.x * sx * j, v.co.y * sy * j, v.co.z * sz * j
            v.co = Vector((r * math.cos(a) + x * math.cos(rot) - y * math.sin(rot), r * math.sin(a) + x * math.sin(rot) + y * math.cos(rot), z * 0.8))
    me = bpy.data.meshes.new("pebbles"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new("pebbles", me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); return o

def grass(H, n=6000, inner=0.7, outer=10.0, seed=9):
    """Dry grass blades as curves: tufts scattered on the ground, each blade tapering and bending."""
    rng = np.random.default_rng(seed)
    hm = bpy.data.materials.new("dry_grass")
    try: hm.use_nodes = True
    except Exception: pass
    nt = hm.node_tree; [nt.nodes.remove(x) for x in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); hb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    hb.inputs["Base Color"].default_value = (0.30, 0.24, 0.11, 1); hb.inputs["Roughness"].default_value = 0.6
    hb.inputs["Subsurface Weight"].default_value = 0.0
    nt.links.new(hb.outputs[0], out.inputs["Surface"])
    tufts = n // 25; pts = []; radii = []
    for t in range(tufts):
        r = H * (inner + (outer - inner) * rng.random() ** 1.6); a = rng.random() * 2 * math.pi; cx, cy = r * math.cos(a), r * math.sin(a)
        for k in range(25):
            bx, by = cx + rng.normal() * H * 0.03, cy + rng.normal() * H * 0.03
            L = H * (0.12 + 0.35 * rng.random()); lean = rng.normal(size=2) * 0.45; ba = rng.random() * 2 * math.pi
            seg = 5
            for i in range(seg):
                u = i / (seg - 1); bend = lean * u * u
                pts.append((bx + (bend[0] + 0.05 * math.cos(ba) * u) * L, by + (bend[1] + 0.05 * math.sin(ba) * u) * L, L * u * (1 - 0.25 * u * u)))
                radii.append(H * 0.004 * (1 - 0.85 * u))
    nb = len(pts) // 5
    cv = bpy.data.hair_curves.new("grass"); cv.add_curves([5] * nb)
    cv.position_data.foreach_set("vector", np.array(pts, np.float32).ravel())
    ra = cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.array(radii, np.float32))
    cv.materials.append(hm); o = bpy.data.objects.new("grass", cv); bpy.context.scene.collection.objects.link(o); return o

def _vein_tex(n=2048, seed=3):
    """A leaf's vein pattern (midrib along x, curved secondary veins) and its relief, as images."""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:n, 0:n] / n; yy = y - 0.5
    mid = np.exp(-(yy / 0.006) ** 2)
    sec = np.zeros_like(x)
    for k in np.linspace(0.04, 0.96, 16):
        cx = k + 0.25 * np.abs(yy) ** 1.2                        # secondary veins curve toward the tip
        sec = np.maximum(sec, np.exp(-((x - cx) / 0.0035) ** 2) * (np.abs(yy) > 0.006))
    ter = np.zeros_like(x)
    from scipy import ndimage
    noise = ndimage.gaussian_filter(rng.random((n, n)), 6); ter = np.clip((np.abs(noise - noise.mean()) < 0.002) * 1.0, 0, 1) * 0.35
    v = np.clip(np.maximum(mid, np.maximum(sec * 0.8, ter)), 0, 1)
    return v.astype(np.float32)

def leaf(H, size=9.0):
    """A broad leaf under the insect: gently curved surface, waxy, translucent, veined; a few dew drops."""
    S = H * size
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=80, size=S); g = bpy.context.object; g.name = "leaf"
    for v in g.data.vertices:
        x, y = v.co.x / S, v.co.y / S
        v.co.z = -((y * 2) ** 2) * S * 0.08 - ((x + 0.2) ** 2) * S * 0.05 + 0.0
    for p in g.data.polygons: p.use_smooth = True
    vt = _vein_tex(); img = bpy.data.images.new("veins", vt.shape[1], vt.shape[0], alpha=False, float_buffer=True)
    img.pixels.foreach_set(np.dstack([vt, vt, vt, np.ones_like(vt)]).ravel()); img.colorspace_settings.name = "Non-Color"
    m, N, L, b = _mat("leaf")
    ti = N.new("ShaderNodeTexImage"); ti.image = img; ti.interpolation = "Cubic"
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, 0.35)
    L.new(tc.outputs["UV"], mp.inputs["Vector"]); L.new(mp.outputs[0], ti.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 8.0; L.new(tc.outputs["UV"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.11, 0.015, 1); cr.color_ramp.elements[1].color = (0.11, 0.25, 0.04, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"])
    vm = N.new("ShaderNodeMix"); vm.data_type = "RGBA"; vm.inputs["B"].default_value = (0.55, 0.68, 0.22, 1)
    L.new(ti.outputs["Color"], vm.inputs["Factor"]); L.new(cr.outputs["Color"], vm.inputs["A"]); L.new(vm.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = H * 0.03; bp.invert = True
    L.new(ti.outputs["Color"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.38; b.inputs["Coat Weight"].default_value = 0.35; b.inputs["Coat Roughness"].default_value = 0.2
    b.inputs["Subsurface Weight"].default_value = 0.25; b.inputs["Subsurface Scale"].default_value = H * 0.02
    try: b.inputs["Transmission Weight"].default_value = 0.08
    except KeyError: pass
    g.data.materials.append(m)
    # dew: a few flattened water drops
    w, Nw, Lw, bw = _mat("water")
    bw.inputs["Base Color"].default_value = (1, 1, 1, 1); bw.inputs["Roughness"].default_value = 0.02; bw.inputs["IOR"].default_value = 1.333
    bw.inputs["Transmission Weight"].default_value = 1.0
    rng = np.random.default_rng(12)
    for i in range(0):   # dew drops: off (they read as dark spots at this exposure)
        r = H * (0.05 + 0.12 * rng.random()); x, y = (rng.random() - 0.5) * S * 0.5, (rng.random() - 0.65) * S * 0.45
        if abs(x) < H * 0.9 and abs(y) < H * 0.9: x += H * 1.4
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24, location=(x, y, 0)); d = bpy.context.object
        z = -((y / S * 2) ** 2) * S * 0.08 - ((x / S + 0.2) ** 2) * S * 0.05
        d.scale = (1, 1, 0.6); d.location.z = z + r * 0.52
        for p in d.data.polygons: p.use_smooth = True
        d.data.materials.append(w)
    return g

def orbit_camera(cam, centre, frames, start_angle=0.0):
    """Turn the camera (not the subject) once round the centre: the natural set stays put, the light stays the sun's."""
    sc = bpy.context.scene
    piv = bpy.data.objects.new("orbit", None); sc.collection.objects.link(piv); piv.location = centre
    cam.parent = piv; cam.matrix_parent_inverse = piv.matrix_world.inverted()
    piv.rotation_euler = (0, 0, math.radians(start_angle)); piv.keyframe_insert("rotation_euler", index=2, frame=1)
    piv.rotation_euler = (0, 0, math.radians(start_angle) + 2 * math.pi); piv.keyframe_insert("rotation_euler", index=2, frame=frames + 1)
    act = piv.animation_data.action
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    except AttributeError:
        for fc in act.fcurves:
            for k in fc.keyframe_points: k.interpolation = "LINEAR"
    return piv
