"""Package the surreal loops for stock sites: 10 s loop clips (loop played twice), 5 s single-loop masters,
4K JPG stills and one Adobe Stock metadata CSV (Filename, Title, Keywords, Category, Releases).

<python-with-bpy> package_wild.py <renders_dir> <pack_dir> scene1 scene2 ...
renders_dir holds <scene>/<scene>_NNNN.png (125-frame loop, or META["frames"]) and stills/<scene>_4k_0001.png, _0060.png.
"""
import csv, glob, importlib, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "animals"))
from hd_colour import BT709
src, pack, names = sys.argv[1], sys.argv[2], sys.argv[3:]
TWO_STILLS = {"clockwork_scarab", "infinite_eye", "gold_waves"}   # only here is still b clearly another picture; stock sites count near-identical files as spam, so the rest go to extras/
os.makedirs(os.path.join(pack, "masters"), exist_ok=True)
ANIMALS = 1   # Adobe Stock category: Animals (a scene can name another in META["category"])
VIDEO_ONLY = {"orbit", "360", "seamless loop", "animation", "rotating", "motion", "looping", "loop", "endless loop", "motion background", "vj loop", "vj", "slow motion", "zoom", "endless zoom", "infinite zoom", "visual loop", "motion graphics", "animated"}   # wrong on a still
rows = []
for s in names:
    mod = os.environ.get("PACK", "scenes"); meta = importlib.import_module("hot.nebula").VARIANTS[s]["META"] if s.startswith("nebula_") else importlib.import_module(mod + "." + s).META
    kw = ", ".join([k.strip() for k in meta["keywords"].split(",") if k.strip()][:49])   # Adobe Stock takes at most 49 keywords
    kw_still = ", ".join(k for k in kw.split(", ") if k not in VIDEO_ONLY)
    cat = meta.get("category", ANIMALS); title = meta["title"].replace(", seamless loop", ""); slug = s.replace("_", "-")
    frames = sorted(glob.glob(os.path.join(src, s, f"{s}_*.png")))
    want = meta.get("frames", 250 if s.startswith("nebula_") else 125)   # 125 = a 5 s loop, delivered played twice; 250 = already 10 s
    if len(frames) >= want:
        a = lambda p: np.asarray(Image.open(p).convert("L").resize((480, 270)), np.float32)
        steps = [np.abs(a(frames[i]) - a(frames[i + 1])).mean() for i in range(len(frames) - 6, len(frames) - 1)]
        print(f"{s}: {len(frames)} frames, steps near end {np.mean(steps):.2f}, loop seam {np.abs(a(frames[-1]) - a(frames[0])).mean():.2f}")
        pat = os.path.join(src, s, f"{s}_%04d.png"); res = "4k" if Image.open(frames[0]).width >= 3840 else "1080p"; name = f"{slug}_loop_{res}_10s.mp4"
        # 60M over 10 s with a 1 s buffer stays under 83 MB: GitHub refuses files over 100 MB
        for out, loops in ([(os.path.join(pack, name), 0)] if want == 250 else [(os.path.join(pack, name), 1), (os.path.join(pack, "masters", f"{slug}_loop_{res}_single_5s.mp4"), 0)]):
            if os.path.exists(out) and os.path.getmtime(out) > max(map(os.path.getmtime, frames)): continue   # already encoded from these frames
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(loops), "-framerate", "25", "-start_number", "1", "-i", pat,
                            "-map_metadata", "-1", "-c:v", "libx264", "-preset", "slow", "-crf", "17" if res == "4k" else "16", "-maxrate", "60M", "-bufsize", "60M", *BT709, "-movflags", "+faststart", out[:-4] + ".part.mp4"], check=True)
            os.replace(out[:-4] + ".part.mp4", out)                   # a stopped encode never looks finished
        rows.append([name, title + ", seamless loop", kw, cat, ""])
    else:
        print(f"{s}: only {len(frames)} loop frames, clip skipped")
    if s.startswith("nebula_"): continue                              # delivered as 4K video only
    for f, sfx in ((1, "a"), (60, "b")):
        p = os.path.join(src, "stills", f"{s}_4k_{f:04d}.png")
        if not os.path.exists(p): print("missing", p); continue
        extra = sfx == "b" and s not in TWO_STILLS; out = os.path.join(pack, "extras") if extra else pack; os.makedirs(out, exist_ok=True)
        fn = f"{slug}_4k_{sfx}.jpg"; Image.open(p).convert("RGB").save(os.path.join(out, fn), quality=95, subsampling=0)
        if extra: continue
        rows.append([fn, (meta["stills"][sfx == "b"] + ", 3D render, 4K") if "stills" in meta else title + ", 4K", kw_still, cat, ""])
with open(os.path.join(pack, "adobe_stock_metadata.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["Filename", "Title", "Keywords", "Category", "Releases"]); w.writerows(rows)
print("packed", len(rows), "files into", pack)
