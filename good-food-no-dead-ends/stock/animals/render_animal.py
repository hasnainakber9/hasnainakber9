"""Render one procedural animal: python render_animal.py <species> <out_dir> [--frames 125] [--res 1920x1080]
[--samples 16] [--only 1,40] [--exposure 0] [--preview]

The species module (species/<name>.py) builds the animal and its setting at real size and returns the shot:
dict(centre, H, lens, fstop, elev, fill, exposure, start, degrees, animate). The camera orbits the animal once
over the frames (linear, so frame N runs into frame 1 without a seam). Frames are skipped if already on disk.
"""
import argparse, importlib, os, sys, time
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import kit

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("species"); ap.add_argument("out")
ap.add_argument("--frames", type=int, default=125); ap.add_argument("--res", default="1920x1080")
ap.add_argument("--samples", type=int, default=16); ap.add_argument("--only", default=None)
ap.add_argument("--exposure", type=float, default=None); ap.add_argument("--preview", action="store_true")
ap.add_argument("--tag", default="")
a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)
W, H = (int(x) for x in a.res.split("x"))

bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time()
sp = importlib.import_module("species." + a.species)
shot = sp.build(preview=a.preview)
print(f"built in {time.time() - t0:.1f}s", flush=True)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, a.frames
cam = kit.camera(shot["centre"], shot["H"], lens=shot.get("lens", 85), fstop=shot.get("fstop", 4), elev=shot.get("elev", 18),
                 fill=shot.get("fill", 0.5), res=(W, H), dist=shot.get("dist"))
kit.orbit(cam, shot["centre"], a.frames, start_angle=shot.get("start", 0.0), degrees=shot.get("degrees", 360.0))
if shot.get("focus") is not None:   # keep the focus on a chosen point (the eyes) all the way round the orbit
    fo = bpy.data.objects.new("focus", None); sc.collection.objects.link(fo); fo.location = shot["focus"]
    cam.data.dof.focus_object = fo
if shot.get("animate"): shot["animate"](a.frames)
kit.render_settings((W, H), a.samples, a.exposure if a.exposure is not None else shot.get("exposure", 0.0))
frames = [int(x) for x in a.only.split(",")] if a.only else list(range(1, a.frames + 1))
for f in frames:
    out = os.path.join(a.out, f"{a.species}{a.tag}_{f:04d}.png")
    if os.path.exists(out): continue
    t1 = time.time(); sc.frame_set(f); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    print(f"frame {f} {time.time() - t1:.1f}s", flush=True)
