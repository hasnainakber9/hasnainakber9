#!/usr/bin/env python3
"""Turn the Cycles renders into a stock upload pack: loop clips, 4K stills, metadata and an upload guide.

python3 package_stock.py <renders_dir> <pack_dir>
renders_dir holds mosquito_leaf/, tortoise_outdoor/ (PNG frames, one seamless orbit each) and stills/.
"""
import csv, glob, os, subprocess, sys
from PIL import Image
import numpy as np

from hd_colour import BT709
src, pack = sys.argv[1], sys.argv[2]
os.makedirs(pack, exist_ok=True)

CLIPS = {
    "mosquito_leaf": dict(
        file="mosquito_on_leaf_macro_orbit_loop_1080p_10s.mp4",
        title="Mosquito on a green leaf, macro 3D render, seamless 360 orbit loop",
        keywords="mosquito, insect, macro, leaf, green, malaria, anopheles, disease vector, dengue, zika, bug, closeup, wildlife, "
                 "nature, pest, health, epidemic, tropical, biology, entomology, science, 3d render, cgi, seamless loop, orbit, "
                 "360, background, depth of field, bokeh, wings, legs, summer, garden, outbreak, prevention, public health, "
                 "medicine, virus, parasite, animation, motion, rotating, studio, realistic, detail, small, close up, education",
        category=1),
    "tortoise_outdoor": dict(
        file="tortoise_dry_grassland_orbit_loop_1080p_10s.mp4",
        title="Tortoise on dry grassland in sunlight, 3D render, seamless 360 orbit loop",
        keywords="tortoise, turtle, reptile, shell, wildlife, animal, nature, grassland, savanna, desert, dry grass, sunlight, "
                 "slow, longevity, old age, patience, conservation, endangered, galapagos, sulcata, africa, 3d render, cgi, "
                 "seamless loop, orbit, 360, rotating, animation, motion, realistic, outdoor, ground, soil, pebbles, habitat, "
                 "biology, zoology, education, environment, climate, drought, calm, background, closeup, detail, wild",
        category=1),
}
STILLS = {
    "mosquito_leaf_0001": ("mosquito_on_leaf_macro_4k_a.jpg", "Mosquito resting on a green leaf, macro 3D render, 4K", "mosquito_leaf"),
    "mosquito_leaf_0040": ("mosquito_on_leaf_macro_4k_b.jpg", "Mosquito on a leaf seen from the side, macro 3D render, 4K", "mosquito_leaf"),
    "tortoise_outdoor_0001": ("tortoise_dry_grassland_4k_a.jpg", "Tortoise walking on dry grassland in sunlight, 3D render, 4K", "tortoise_outdoor"),
    "tortoise_outdoor_0085": ("tortoise_dry_grassland_4k_b.jpg", "Tortoise shell growth rings in sunlight on dry ground, 3D render, 4K", "tortoise_outdoor"),
}

rows = []
for name, c in CLIPS.items():
    frames = sorted(glob.glob(os.path.join(src, name, "*.png")))
    if not frames: print("missing frames for", name); continue
    # seam check: the jump from the last frame back to the first should look like any other frame-to-frame step
    a = lambda p: np.asarray(Image.open(p).convert("L").resize((480, 270)), np.float32)
    steps = [np.abs(a(frames[i]) - a(frames[i + 1])).mean() for i in range(0, len(frames) - 1, max(1, len(frames) // 12))]
    seam = np.abs(a(frames[-1]) - a(frames[0])).mean()
    print(f"{name}: {len(frames)} frames, typical step {np.median(steps):.2f}, loop seam {seam:.2f}")
    pattern = frames[0][:-8] + "%04d.png"
    # upload file: the orbit played twice (10 s) - Adobe Stock needs 5-60 s and iStock at least 6 s; still loops seamlessly.
    # master: one orbit (5 s), for editors and game/web use that loop it themselves.
    for out, loops in ((os.path.join(pack, c["file"]), 1), (os.path.join(pack, "masters", c["file"].replace("_10s", "_single_5s")), 0)):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(loops), "-framerate", "25", "-start_number", "1", "-i", pattern,
                        "-c:v", "libx264", "-preset", "slow", "-crf", "14", *BT709, "-movflags", "+faststart", out], check=True)
    rows.append([c["file"], c["title"], c["keywords"], c["category"], ""])

for stem, (fn, title, clip) in STILLS.items():
    p = os.path.join(src, "stills", stem + ".png")   # render_blender.py names frames <preset>_<env>_<frame>.png
    if not os.path.exists(p): print("missing still", p); continue
    Image.open(p).convert("RGB").save(os.path.join(pack, fn), quality=95, subsampling=0)
    rows.append([fn, title, CLIPS[clip]["keywords"].replace("seamless loop, orbit, 360, rotating, animation, motion, ", ""), CLIPS[clip]["category"], ""])

with open(os.path.join(pack, "adobe_stock_metadata.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Filename", "Title", "Keywords", "Category", "Releases"]); w.writerows(rows)
print("packed", len(rows), "files into", pack)
