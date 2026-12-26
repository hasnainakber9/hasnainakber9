"""Render one surreal looping scene.

  python render_wild.py <scene> <out_dir> [--frames 125 --res 1920x1080 --samples 12 --only 1,60 --tag _4k]   final frames (resumable)
  python render_wild.py <scene> <out_dir> --sheet [--preview]    contact sheet: 9 phases of the loop, 640x360 each
  python render_wild.py <scene> <out_dir> --seam  [--preview]    loop check: the picture at t=1 must equal t=0
  python render_wild.py <scene> <out_dir> --time                 one full-quality 1080p frame at t=0.3, prints seconds

PACK=hot in the environment takes scenes from hot/ instead of scenes/.
A scene module (scenes/<name>.py) has META (title, keywords) and build(preview) -> dict(centre, H, lens, fstop, elev, fill,
exposure, samples, look, focus, start, update). update(t, cam) poses everything for loop phase t; it must be periodic: update(1) == update(0).
Frame f shows t = (f - 1) / frames, so the last frame runs into the first. Only seeded randomness, never state carried between calls.

Two previews may render at once (2 threads each); full-quality renders take the whole machine. The locks are taken here.
"""
import argparse, fcntl, importlib, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "animals"), os.path.join(HERE, "..")]
ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("out")
ap.add_argument("--frames", type=int, default=None); ap.add_argument("--res", default=None); ap.add_argument("--samples", type=int, default=None)
ap.add_argument("--only", default=None); ap.add_argument("--tag", default=""); ap.add_argument("--exposure", type=float, default=None)
ap.add_argument("--phases", default=None, help="comma list of phases for --sheet"); ap.add_argument("--preview", action="store_true")
ap.add_argument("--sheet", action="store_true"); ap.add_argument("--seam", action="store_true"); ap.add_argument("--time", action="store_true")
ap.add_argument("--shared", action="store_true", help="long background render: hold one slot and 3 threads, so one preview can run beside it")
ap.add_argument("--crop", default=None, help="x0,y0,x1,y1 as fractions from the bottom left: render only that part")
ap.add_argument("--set", default="", help="Cycles settings to try out, e.g. denoising_prefilter=ACCURATE,sample_clamp_direct=6")
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
small = (a.sheet or a.seam)

def lock():
    fs = [open(f"/tmp/wild_render_{i}.lock", "w") for i in (0, 1)]
    if not small and not a.shared:
        for f in fs: fcntl.flock(f, fcntl.LOCK_EX)
        return fs
    while True:
        for f in fs:
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return [f]
            except BlockingIOError: pass
        time.sleep(0.5)
held = lock()

import numpy as np, bpy, kit
from PIL import Image
W, H = (int(x) for x in (a.res or ("640x360" if small else "1920x1080")).split("x"))
bpy.ops.wm.read_factory_settings(use_empty=True)
mod = importlib.import_module(os.environ.get("PACK", "scenes") + "." + a.scene); a.frames = a.frames or mod.META.get("frames", 125)
t0 = time.time(); shot = mod.build(preview=a.preview); print(f"built in {time.time() - t0:.1f}s", flush=True)
sc = bpy.context.scene
cam = kit.camera(shot["centre"], shot["H"], lens=shot.get("lens", 85), fstop=shot.get("fstop", 8), elev=shot.get("elev", 18), fill=shot.get("fill", 0.6), res=(W, H), dist=shot.get("dist"))
if shot.get("start"):
    from mathutils import Matrix, Vector
    c = Vector(shot["centre"]); bpy.context.view_layer.update()
    cam.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(shot["start"]), 4, "Z") @ Matrix.Translation(-c) @ cam.matrix_world
if shot.get("focus") is not None:
    fo = bpy.data.objects.new("focus", None); sc.collection.objects.link(fo); fo.location = shot["focus"]; cam.data.dof.focus_object = fo
keep = {k: getattr(sc.cycles, k) for k in ("max_bounces", "transmission_bounces", "transparent_max_bounces", "volume_bounces")} if shot.get("own_bounces") else {}
kit.render_settings((W, H), a.samples or (8 if small else shot.get("samples", 12)), a.exposure if a.exposure is not None else shot.get("exposure", 0.0), look=shot.get("look", "AgX - Medium High Contrast"))
for k, v in keep.items(): setattr(sc.cycles, k, v)
if shot.get("view"): sc.view_settings.look = "None"; sc.view_settings.view_transform = shot["view"]   # e.g. "Khronos PBR Neutral" keeps saturated reds red
sc.cycles.denoising_prefilter = "ACCURATE"   # 6-8 s more per 1080p frame than FAST, which leaves speckle on blurred or brushed shiny surfaces
for k, v in {**shot.get("cycles", {}), **dict(kv.split("=") for kv in a.set.split(",") if kv)}.items():   # a scene can ask for more care: cycles=dict(...)
    old = getattr(sc.cycles, k); setattr(sc.cycles, k, v if isinstance(old, str) else type(old)(float(v)))
if small or a.shared: sc.render.threads_mode = "FIXED"; sc.render.threads = 2 if small else 3

if a.crop:
    r = sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = map(float, a.crop.split(","))

def shoot(t, path):
    t1 = time.time(); shot["update"](t, cam); bpy.context.view_layer.update()
    tmp = path[:-4] + ".part.png"; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, path); return time.time() - t1

if a.sheet:
    ph = [float(x) for x in a.phases.split(",")] if a.phases else [i / 9 for i in range(9)]
    ims = []
    for i, t in enumerate(ph):
        p = os.path.join(a.out, f"{a.scene}_sheet_{i}.png"); s = shoot(t, p); ims.append(Image.open(p).convert("RGB")); print(f"phase {t:.3f} {s:.1f}s", flush=True)
    W, H = ims[0].size; cols = min(3, len(ims)); rows = math.ceil(len(ims) / cols); sh = Image.new("RGB", (W * cols, H * rows))
    for i, im in enumerate(ims): sh.paste(im, (i % cols * W, i // cols * H))
    sh.save(os.path.join(a.out, f"{a.scene}_sheet.jpg"), quality=90); print("sheet:", os.path.join(a.out, f"{a.scene}_sheet.jpg"))
elif a.seam:
    im = {}
    for t in (0.0, 1 / 125, 124 / 125, 1 - 1e-5, 1e-5):   # not 1.0: update() wraps its phase, so 1.0 would only compare frame 1 with itself
        p = os.path.join(a.out, f"{a.scene}_seam.png"); shoot(t, p); im[t] = np.asarray(Image.open(p).convert("L"), np.float32)
    d = lambda x, y: float(np.abs(im[x] - im[y]).mean())
    tile = lambda x, y: float(np.abs(im[x] - im[y])[:H // 40 * 40, :W // 40 * 40].reshape(H // 40, 40, W // 40, 40).mean((1, 3)).max())
    print(f"just before the join vs frame 1: {d(1 - 1e-5, 0.0):.3f}, worst 40 px tile {tile(1 - 1e-5, 0.0):.2f} (the same tiny step away from the join, i.e. render noise: {d(1e-5, 0.0):.3f}, {tile(1e-5, 0.0):.2f}) | first step {d(0.0, 1/125):.3f} | last step {d(124/125, 0.0):.3f} (should be alike)")
elif a.time:
    print(f"1080p frame: {shoot(0.3, os.path.join(a.out, f'{a.scene}_time.png')):.1f}s (second frame, scene cached: ", end=""); print(f"{shoot(0.31, os.path.join(a.out, f'{a.scene}_time2.png')):.1f}s)")
else:
    for f in ([int(x) for x in a.only.split(",")] if a.only else range(1, a.frames + 1)):
        out = os.path.join(a.out, f"{a.scene}{a.tag}_{f:04d}.png")
        if os.path.exists(out): continue
        print(f"{a.scene} frame {f} {shoot((f - 1) / a.frames, out):.1f}s", flush=True)
