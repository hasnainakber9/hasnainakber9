# Stock pack: Mosquito on a leaf + Tortoise on dry grassland

Path-traced 3D renders (Blender Cycles) of our own procedurally built models, packaged for stock sites.
Nothing here is uploaded anywhere yet. Uploading is your call.

## What's in the pack

| File | What it is | Use |
|---|---|---|
| `mosquito_on_leaf_macro_orbit_loop_1080p_10s.mp4` | 1920×1080, 25 fps, 10 s, H.264. Camera circles a mosquito standing on a leaf, macro depth of field. The orbit plays twice and loops seamlessly. | Upload to video stock sites |
| `tortoise_dry_grassland_orbit_loop_1080p_10s.mp4` | Same spec. Camera circles a tortoise on dry ground with grass tufts and pebbles, low sun. | Upload to video stock sites |
| `masters/*_single_5s.mp4` | One orbit (125 frames, 5 s) of each, for anyone who wants to loop it themselves (web backgrounds, game menus, Fab/itch.io packs) | Keep as master / sell as loop element |
| `mosquito_on_leaf_macro_4k_a.jpg`, `_b.jpg` | 3840×2160 stills, 64 samples | Upload to photo/illustration stock |
| `tortoise_dry_grassland_4k_a.jpg`, `_b.jpg` | 3840×2160 stills | Upload to photo/illustration stock |
| `adobe_stock_metadata.csv` | Title + keywords + category for every file, in Adobe Stock's CSV format | Upload in the Adobe Stock contributor portal |

## Rights and declarations (same answers on every site)

- **Made with generative AI? No.** Every model, material and environment was built in our own code
  (three.js geometry exported to glTF, then Blender procedural materials, hair curves, sky and sun).
  No downloaded models, textures, HDRIs or AI image/video generators were used. Leave every "created with generative AI"
  box **unchecked**.
- **Releases:** none needed. No people, no recognisable property, no logos or trademarks.
- **Type:** mark as **3D render / CGI / illustration**, not as a photograph. Don't present them as real wildlife
  footage. Reviewers reject that, and it would mislead buyers.
- **Editorial vs commercial:** commercial is fine.

## Adobe Stock (start here: biggest buyer base for this kind of clip)

1. contributor.stock.adobe.com, then Upload. Drag in the 2 MP4s and 4 JPGs (MP4 within 5–60 s and up to 3.9 GB is accepted).
2. On the upload page choose **Upload CSV** and pick `adobe_stock_metadata.csv`. Titles and keywords fill in automatically.
3. For each file, check that it's marked as an illustration (the 3D renders), and leave the generative AI box unticked.
4. Submit. Review usually takes from a few days to a couple of weeks.

## Other places

- **Pond5:** you set your own price. Upload the same MP4s. It also accepts a higher-quality master. If you want,
  I can export ProRes 422 HQ versions from the original frames (large files, so not committed here).
- **Shutterstock / iStock (Getty) / Storyblocks:** the 10 s clips also clear iStock's 6 s minimum. Reuse the CSV titles and keywords.
- **Fab / itch.io / Gumroad / Etsy (digital download):** sell the `masters/` single loops plus the 4K stills as a small
  "nature loop" pack. These sites don't review, so the price and description are up to us.

## Rendering it again / making more

Scripts are in `good-food-no-dead-ends/stock/`:

```
node export_subject.js <scene> <subject> <out.glb>            # model -> glTF (needs the scenes served on :8765)
python render_blender.py <glb> <out_dir> --preset mosquito --env leaf --frames 125 --samples 16
python render_blender.py <glb> <out_dir> --preset tortoise --env outdoor --frames 125 --samples 16
python3 package_stock.py <renders_dir> <pack_dir>              # clips, stills, CSV
```

Presets exist for `skeletons` and `whale` too (not rendered yet). About 25–45 s per 1080p frame on this machine's CPU.

## Honest quality note

These are high-end CG: real light transport, real hair strands, depth of field, growth rings on each shell plate.
They still read as 3D renders rather than photographs. List them as 3D renders and they fit the stock market well
(science explainers, health campaigns, education). They won't pass as wildlife footage.
