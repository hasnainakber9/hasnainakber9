"""Package the surreal loops for stock sites: 10 s loop clips (loop played twice), 5 s single-loop masters,
4K JPG stills and one Adobe Stock metadata CSV (Filename, Title, Keywords, Category, Releases).

<python-with-bpy> package_wild.py <renders_dir> <pack_dir> scene1 scene2 ...
renders_dir holds <scene>/<scene>_NNNN.png (125-frame loop) and stills/<scene>_4k_0001.png, _0060.png.
"""
import csv, glob, importlib, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "animals"))
src, pack, names = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(os.path.join(pack, "masters"), exist_ok=True)
ANIMALS = 1   # Adobe Stock category: Animals (a scene can name another in META["category"])
rows = []
for s in names:
    meta = importlib.import_module(os.environ.get("PACK", "scenes") + "." + s).META
    kw = ", ".join([k.strip() for k in meta["keywords"].split(",") if k.strip()][:49])   # Adobe Stock takes at most 49 keywords
    kw_still = ", ".join(k for k in kw.split(", ") if k not in ("orbit", "360", "seamless loop", "animation", "rotating", "motion"))
    cat = meta.get("category", ANIMALS); title = meta["title"].replace(", seamless loop", ""); slug = s.replace("_", "-")
    frames = sorted(glob.glob(os.path.join(src, s, f"{s}_*.png")))
    if len(frames) >= 125:
        a = lambda p: np.asarray(Image.open(p).convert("L").resize((480, 270)), np.float32)
        steps = [np.abs(a(frames[i]) - a(frames[i + 1])).mean() for i in range(len(frames) - 6, len(frames) - 1)]
        print(f"{s}: {len(frames)} frames, steps near end {np.mean(steps):.2f}, loop seam {np.abs(a(frames[-1]) - a(frames[0])).mean():.2f}")
        pat = os.path.join(src, s, f"{s}_%04d.png")
        for out, loops in ((os.path.join(pack, f"{slug}_loop_1080p_10s.mp4"), 1), (os.path.join(pack, "masters", f"{slug}_loop_1080p_single_5s.mp4"), 0)):
            if os.path.exists(out) and os.path.getmtime(out) > max(map(os.path.getmtime, frames)): continue   # already encoded from these frames
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(loops), "-framerate", "25", "-start_number", "1", "-i", pat,
                            "-map_metadata", "-1", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
        rows.append([f"{slug}_loop_1080p_10s.mp4", title + ", seamless loop", kw, cat, ""])
    else:
        print(f"{s}: only {len(frames)} loop frames, clip skipped")
    for f, sfx in ((1, "a"), (60, "b")):
        p = os.path.join(src, "stills", f"{s}_4k_{f:04d}.png")
        if not os.path.exists(p): print("missing", p); continue
        fn = f"{slug}_4k_{sfx}.jpg"; Image.open(p).convert("RGB").save(os.path.join(pack, fn), quality=95, subsampling=0)
        rows.append([fn, title + (", 4K" if sfx == "a" else ", another moment, 4K"), kw_still, cat, ""])
with open(os.path.join(pack, "adobe_stock_metadata.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["Filename", "Title", "Keywords", "Category", "Releases"]); w.writerows(rows)
print("packed", len(rows), "files into", pack)
