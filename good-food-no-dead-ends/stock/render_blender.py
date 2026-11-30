"""Path-traced (Cycles) turntable and stills of one exported subject, shot like a studio product or macro photograph.

python render_blender.py <subject.glb> <out_dir> --preset mosquito|tortoise|skeletons|whale
    [--frames 200] [--res 1920x1080] [--samples 96] [--only 1,50] [--alpha]

Each preset puts the subject at its real-world size and picks the lens, aperture, backdrop and lights a photographer
would: a macro lens at f/4 for a 6 mm mosquito, a 70 mm portrait setup for a tortoise, a dark museum hall for the
skeletons. The subject turns once (0-360 degrees) over the frame range on a linear curve, so the last frame runs into
the first without a seam. --alpha renders a transparent background with the floor as a shadow catcher.
"""
import argparse, math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("glb"); ap.add_argument("out"); ap.add_argument("--preset", required=True)
ap.add_argument("--frames", type=int, default=200); ap.add_argument("--res", default="1920x1080")
ap.add_argument("--samples", type=int, default=96); ap.add_argument("--only", default=None); ap.add_argument("--alpha", action="store_true")
ap.add_argument("--start-angle", type=float, default=0.0); ap.add_argument("--no-detail", action="store_true")
ap.add_argument("--env", default="studio", choices=["studio", "outdoor", "leaf"]); ap.add_argument("--exposure", type=float, default=0.0)
a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)

# real height of the subject (m), lens (mm), aperture, camera elevation (deg), framing (fraction of frame height),
# backdrop colour, light set; grounded subjects stand on the floor, others float
PRESETS = {
    "mosquito":  dict(height=0.0060, lens=100, fstop=11, elev=12, fill=0.62, backdrop=(0.55, 0.56, 0.55), key=1.0, grounded=True,  dark=False),
    "tortoise":  dict(height=0.30,   lens=70,  fstop=4.0, elev=14, fill=0.55, backdrop=(0.62, 0.60, 0.57), key=1.0, grounded=True,  dark=False),
    "skeletons": dict(height=4.2,    lens=50,  fstop=5.6, elev=10, fill=0.62, backdrop=(0.045, 0.045, 0.05), key=1.0, grounded=True, dark=True),
    "whale":     dict(height=6.0,    lens=50,  fstop=8.0, elev=6,  fill=0.70, backdrop=(0.012, 0.02, 0.035), key=0.9, grounded=False, dark=True),
}
P = PRESETS[a.preset]
W, H = (int(x) for x in a.res.split("x"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=a.glb)
objs = [o for o in sc.objects if o.type in ("MESH", "CURVE")]


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detail
bpy.context.view_layer.update()
_mn = min((o.matrix_world @ __import__("mathutils").Vector(c)).z for o in objs for c in o.bound_box)
_mx = max((o.matrix_world @ __import__("mathutils").Vector(c)).z for o in objs for c in o.bound_box)
if a.preset in detail.DETAILERS and not a.no_detail:
    detail.DETAILERS[a.preset](_mx - _mn, PRESETS[a.preset]["height"])

# ------------------------------------------------------------------ real size, centred, standing on z = 0
def bbox():
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        oe = o.evaluated_get(dg)
        for c in oe.bound_box:
            w = oe.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx
bpy.context.view_layer.update()
mn, mx = bbox()
root = bpy.data.objects.new("turntable", None); sc.collection.objects.link(root)
pivot = bpy.data.objects.new("pivot", None); sc.collection.objects.link(pivot); pivot.parent = root
s = P["height"] / max(1e-9, mx.z - mn.z)
centre = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
for o in sc.objects:
    if o.parent is None and o not in (root, pivot):
        o.parent = pivot
pivot.location = -centre * s; pivot.scale = (s, s, s)
lift = 0 if P["grounded"] else P["height"] * 0.25
root.location = (0, 0, lift)
bpy.context.view_layer.update()
print('hair strands', detail.grow_hair(root), flush=True)
size = Vector(((mx.x - mn.x) * s, (mx.y - mn.y) * s, P["height"]))
R = 0.5 * size.length
cz = lift + P["height"] / 2

# ------------------------------------------------------------------ materials: physically plausible skin, chitin, bone
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf: continue
    metal = bsdf.inputs["Metallic"].default_value
    alpha_tex = bsdf.inputs["Alpha"].is_linked
    if metal < 0.3 and not alpha_tex:
        # light scatters a little under organic surfaces: thin skin, shell, bone
        bsdf.inputs["Subsurface Weight"].default_value = 0.05 if a.preset == "skeletons" else 0.08
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.25)
        bsdf.inputs["Subsurface Scale"].default_value = P["height"] * 0.015
    bsdf.inputs["Sheen Weight"].default_value = min(bsdf.inputs["Sheen Weight"].default_value, 0.15)   # the realtime look's sheen reads as milky under path tracing
    # micro surface detail: a fine noise bump on top of any existing normal map
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 900.0 if a.preset != "whale" else 220.0
    noise.inputs["Detail"].default_value = 6.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12; bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # slight roughness variation, as on any real surface
    if not bsdf.inputs["Roughness"].is_linked:
        r0 = bsdf.inputs["Roughness"].default_value
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = max(0.02, r0 * 0.8); mr.inputs["To Max"].default_value = min(1.0, r0 * 1.2)
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 40.0; nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        nt.links.new(n2.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    if a.preset == "whale" and not alpha_tex:
        bsdf.inputs["Coat Weight"].default_value = 0.6; bsdf.inputs["Coat Roughness"].default_value = 0.08   # wet skin

# ------------------------------------------------------------------ studio: a curved seamless backdrop (cyclorama)
bd = sc.objects.get
F = max(R * 14, 0.05)
bpy.ops.mesh.primitive_plane_add(size=1); floor = bpy.context.object; floor.name = "cyc"
me = floor.data
import bmesh
bm = bmesh.new(); prof = []
for i in range(40):   # an L-profile with a large radius cove: floor towards the camera, curving up into the back wall
    t = i / 39
    if t < 0.5: y, z = -F + t * 2 * F * 0.9, 0.0
    else:
        u = (t - 0.5) * 2; ang = u * math.pi / 2; rc = F * 0.6
        y, z = -F + F * 0.9 + math.sin(ang) * rc, rc - math.cos(ang) * rc
    prof.append((y, z))
prof.append((prof[-1][0], F * 1.6))
vs = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-F * 2, F * 2)]
for i in range(len(prof) - 1): bm.faces.new((vs[0][i], vs[1][i], vs[1][i + 1], vs[0][i + 1]))
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
floor.location = (0, F * 0.35, 0)
bm_mat = bpy.data.materials.new("backdrop"); bm_mat.use_nodes = True
b2 = bm_mat.node_tree.nodes["Principled BSDF"]; b2.inputs["Base Color"].default_value = (*P["backdrop"], 1); b2.inputs["Roughness"].default_value = 0.9 if not P["dark"] else 0.55
floor.data.materials.append(bm_mat)
if a.alpha: floor.is_shadow_catcher = True; sc.render.film_transparent = True
if not P["grounded"]: floor.location.z = -P["height"] * 0.6

# ------------------------------------------------------------------ lights: softbox key, fill, rim, kicker
def area(name, loc, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size = size; l.size_y = size * 0.7; l.energy = power; l.color = color
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = Vector((0, 0, cz)) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); return o
D = R * 5.0; pw = (D ** 2) * 22 * P["key"]
if P["dark"]:   # museum hall / night sea: hard-ish top key, cool rims, little fill
    area("key", (-D * 0.5, -D * 0.6, D * 1.1), R * 1.6, pw * 1.4, (1.0, 0.95, 0.88))
    area("rimL", (-D * 0.9, D * 0.9, D * 0.5), R * 1.2, pw * 0.9, (0.75, 0.85, 1.0))
    area("rimR", (D * 0.9, D * 0.8, D * 0.4), R * 1.2, pw * 0.7, (0.75, 0.85, 1.0))
    area("fill", (D, -D * 0.8, D * 0.2), R * 3, pw * 0.08)
else:           # product / macro studio: big soft key, white bounce fill, warm rim
    area("key", (-D * 0.75, -D * 0.75, D * 0.85), R * 3.2, pw, (1.0, 0.97, 0.92))
    area("fill", (D * 0.9, -D * 0.6, D * 0.35), R * 4.0, pw * 0.28)
    area("rim", (D * 0.3, D * 0.95, D * 0.7), R * 1.8, pw * 0.75, (1.0, 0.9, 0.78))
    area("top", (0, 0, D * 1.2), R * 3.0, pw * 0.25)
w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.52, 1) if not P["dark"] else (0.01, 0.012, 0.02, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25 if not P["dark"] else 0.4

# ------------------------------------------------------------------ camera: real lens, real aperture, focus on the subject
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = P["lens"]; cam_d.sensor_width = 36
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
vfov = 2 * math.atan(36 * H / W / 2 / P["lens"])
dist = (P["height"] / P["fill"]) / 2 / math.tan(vfov / 2) + R * 0.3
el = math.radians(P["elev"])
cam.location = (0, -dist * math.cos(el), cz + dist * math.sin(el))
cam.rotation_euler = (Vector((0, 0, cz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = P["fstop"]; cam_d.dof.focus_distance = (Vector((0, 0, cz)) - cam.location).length * 0.99
cam_d.clip_start = dist * 0.02; cam_d.clip_end = dist * 50

# ------------------------------------------------------------------ the turn: 0 -> 360 degrees, linear, seamless
sc.frame_start, sc.frame_end = 1, a.frames
root.rotation_euler = (0, 0, math.radians(a.start_angle)); root.keyframe_insert("rotation_euler", index=2, frame=1)
root.rotation_euler = (0, 0, math.radians(a.start_angle) + 2 * math.pi); root.keyframe_insert("rotation_euler", index=2, frame=a.frames + 1)
for fc in root.animation_data.action.fcurves if hasattr(root.animation_data.action, "fcurves") else []:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"
try:   # Blender 4.4+ layered actions
    for layer in root.animation_data.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points: k.interpolation = "LINEAR"
except AttributeError:
    pass

# ------------------------------------------------------------------ natural settings: replace the studio, orbit the camera
if a.env != "studio":
    import env
    for nm in ("cyc", "key", "fill", "rim", "top", "rimL", "rimR"):
        ob = sc.objects.get(nm)
        if ob: bpy.data.objects.remove(ob, do_unlink=True)
    root.animation_data_clear(); root.rotation_euler = (0, 0, math.radians(a.start_angle))
    Hh = P["height"]
    if a.env == "outdoor":
        _, (se, sa) = env.sun(elev_deg=30, az_deg=-55, strength=4.2, color=(1.0, 0.93, 0.82))
        env.sky_world(se, sa, strength=0.14); env.ground(Hh); env.pebbles(Hh); env.grass(Hh)
    else:
        env.sun(elev_deg=48, az_deg=-35, strength=3.2, angle_deg=2.5, color=(1.0, 0.97, 0.9))
        env.foliage_world(strength=0.9); env.leaf(Hh)
    # natural settings are framed wider and from higher, so the ground or the leaf reads under the subject
    el2 = math.radians(24 if a.env == "outdoor" else 30); fill2 = 0.40 if a.env == "outdoor" else 0.42
    d2 = (P["height"] / fill2) / 2 / math.tan(vfov / 2) + R * 0.3
    cam.location = (0, -d2 * math.cos(el2), cz + d2 * math.sin(el2))
    cam.rotation_euler = (Vector((0, 0, cz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.dof.focus_distance = (Vector((0, 0, cz)) - cam.location).length * 0.99; cam_d.clip_end = d2 * 200
    env.orbit_camera(cam, Vector((0, 0, cz)), a.frames)

# ------------------------------------------------------------------ render settings
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100; r.fps = 25
c = sc.cycles; c.device = "CPU"; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.015
c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 10; c.transmission_bounces = 10; c.transparent_max_bounces = 16
c.caustics_reflective = False; sc.cycles_curves.shape = "THICK"; sc.cycles_curves.subdivisions = 2; c.caustics_refractive = False; c.blur_glossy = 0.5
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = a.exposure
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA" if a.alpha else "RGB"; r.image_settings.color_depth = "8"
r.use_persistent_data = True; r.threads_mode = "AUTO"

frames = [int(x) for x in a.only.split(",")] if a.only else list(range(1, a.frames + 1))
import time
for f in frames:
    out = os.path.join(a.out, f"{a.preset}_{a.env}_{f:04d}.png")
    if os.path.exists(out): continue
    t0 = time.time(); sc.frame_set(f); r.filepath = out; bpy.ops.render.render(write_still=True)
    print(f"frame {f} {time.time() - t0:.1f}s", flush=True)
