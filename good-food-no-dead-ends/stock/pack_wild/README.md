# Stock pack: 8 surreal creature loops (3D renders)

Eight original scenes, each modelled in our own code and path-traced in Blender Cycles. Nothing is uploaded yet. Uploading is your call.

| # | Scene | What happens |
|---|---|---|
| 1 | Chrome octopus | Liquid-metal octopus curls its spiral arms among mercury droplets |
| 2 | Voxel fox | A fox made of cubes runs while its body breaks into embers and rebuilds |
| 3 | Infinite eye | Endless zoom: every dragon pupil opens onto another eye |
| 4 | Infinite serpent | An iridescent snake tied in a knot, forever swallowing its own tail |
| 5 | Clockwork scarab | Enamel wing cases open over turning gears and stained-glass wings |
| 6 | Fish shark | Thousands of small silver fish swim together as one giant shark |
| 7 | Thousand eyes | A fluffy creature covered in eyes blinks in a wave, then stares at you |
| 8 | World turtle | A colossal turtle carries a mountain, forest and village over sunset clouds |

## Files

- `<scene>_loop_1080p_10s.mp4`: the seamless loop played twice (10 s, 25 fps, 1920×1080). This is the one to upload.
- `masters/<scene>_loop_1080p_single_5s.mp4`: one pass (5 s), for web, game and VJ loops and digital-download packs.
- `<scene>_4k_a.jpg`: one still from each scene, 3840×2160. The scarab and the dragon eye also have a `_4k_b.jpg`, because their two stills are clearly different pictures.
- `extras/`: second stills that look almost the same as the first. **Don't upload these to stock sites.** They are fine in a digital-download pack.
  Adobe [counts sending identical or almost identical files as spam](https://helpx.adobe.com/stock/contributor/get-started/manage-your-account/account-submission-guidelines.html), and accounts can be blocked for it.
- `adobe_stock_metadata.csv`: title, keywords and category for every file.

## Rights and declarations

- **Generative AI label: tick it on Adobe Stock.** No AI image or
  video generator was used, and no downloaded models or textures: every picture is a Blender render. But an AI assistant (Claude)
  wrote the modelling code. Adobe's community experts, asked about exactly this workflow, all said to
  [label it as generative AI](https://community.adobe.com/questions-38/labeling-question-3d-renders-made-in-blender-with-ai-written-scripts-1658424).
  That is forum advice, not an official ruling; Adobe's contributor support can give one.
- **Pond5 and Shutterstock: don't upload yet.** [Pond5](https://www.pond5.com/help/en/articles/10086182-does-pond5-allow-ai-generated-content-for-licensing)
  and [Shutterstock](https://submit.shutterstock.com/help/en/articles/10594622-content-policy-updates-ai-generated-content) don't accept
  AI-generated content. Whether AI-written code counts isn't spelled out, so get a yes in writing from their support first.
  Ask iStock the same question.
- **Releases:** none needed. There are no people, property or logos.
- **Type:** list them as 3D render / illustration.

## Upload (Adobe Stock first)

1. contributor.stock.adobe.com, then Upload. Add the 10 s MP4s and the JPGs.
2. Choose **Upload CSV** and pick `adobe_stock_metadata.csv`. Titles and keywords fill in automatically.
3. Check that each file is marked as an illustration and the generative AI box is ticked, then submit.

The `masters/` loops plus the stills also make a "surreal loops" digital pack for itch.io, Gumroad, Etsy or VJ-loop shops.
Fill in any AI-disclosure question those shops ask the same way.

## Make more

```
./render_all.sh <python-with-bpy> <renders_dir> <scene ...>          # loops, then 4K stills; resumable
python render_wild.py <scene> <tmp_dir> --seam --preview             # does the loop join cleanly?
python package_wild.py <renders_dir> <pack_dir> <all finished scenes>
```

Run these with a Python that has the `bpy` module (Blender 5.x), from `good-food-no-dead-ends/stock/wild/`.
