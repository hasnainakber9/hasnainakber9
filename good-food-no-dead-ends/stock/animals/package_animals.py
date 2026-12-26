"""Package the rendered animal set for stock sites: 10 s loop clips (orbit played twice), 5 s single-orbit masters,
4K JPG stills and one Adobe Stock metadata CSV (Filename, Title, Keywords, Category, Releases).

<python-with-bpy> package_animals.py <renders_dir> <pack_dir> species1 species2 ...
renders_dir holds <species>/<species>_NNNN.png (125-frame orbit) and stills/<species>_4k_0001.png, _0040.png.
"""
import csv, glob, importlib, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hd_colour import BT709
src, pack, names = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(os.path.join(pack, "masters"), exist_ok=True)
ANIMALS = 1   # Adobe Stock category: Animals
rows = []
for s in names:
    meta = importlib.import_module("species." + s).META
    kw = ", ".join([k.strip() for k in meta["keywords"].split(",") if k.strip()][:49])   # Adobe Stock takes at most 49 keywords
    kw_still = ", ".join(k for k in kw.split(", ") if k not in ("orbit", "360", "seamless loop", "animation", "rotating", "motion"))
    title = meta["title"]; slug = s.replace("_", "-")
    frames = sorted(glob.glob(os.path.join(src, s, f"{s}_*.png")))
    if len(frames) >= 125:
        a = lambda p: np.asarray(Image.open(p).convert("L").resize((480, 270)), np.float32)
        steps = [np.abs(a(frames[i]) - a(frames[i + 1])).mean() for i in range(len(frames) - 6, len(frames) - 1)]
        print(f"{s}: {len(frames)} frames, steps near end {np.mean(steps):.2f}, loop seam {np.abs(a(frames[-1]) - a(frames[0])).mean():.2f}")
        pat = os.path.join(src, s, f"{s}_%04d.png")
        for out, loops in ((os.path.join(pack, f"{slug}_orbit_loop_1080p_10s.mp4"), 1), (os.path.join(pack, "masters", f"{slug}_orbit_loop_1080p_single_5s.mp4"), 0)):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(loops), "-framerate", "25", "-start_number", "1", "-i", pat,
                            "-c:v", "libx264", "-preset", "slow", "-crf", "16", *BT709, "-movflags", "+faststart", out], check=True)
        rows.append([f"{slug}_orbit_loop_1080p_10s.mp4", title + ", seamless 360 orbit loop", kw, ANIMALS, ""])
    else:
        print(f"{s}: only {len(frames)} loop frames, clip skipped")
    for f, sfx in ((1, "a"), (40, "b")):
        p = os.path.join(src, "stills", f"{s}_4k_{f:04d}.png")
        if not os.path.exists(p): print("missing", p); continue
        extra = sfx == "b" and s in ("flamingo", "jellyfish"); out = os.path.join(pack, "extras") if extra else pack; os.makedirs(out, exist_ok=True)   # those two look the same from both angles; stock sites count that as spam
        fn = f"{slug}_4k_{sfx}.jpg"; Image.open(p).convert("RGB").save(os.path.join(out, fn), quality=95, subsampling=0)
        if extra: continue
        rows.append([fn, title + (", 4K" if sfx == "a" else ", another angle, 4K"), kw_still, ANIMALS, ""])
with open(os.path.join(pack, "adobe_stock_metadata.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["Filename", "Title", "Keywords", "Category", "Releases"]); w.writerows(rows)
print("packed", len(rows), "files into", pack)
