# Stock pack: hot sellers (seasonal greetings and all-year backgrounds)

Eleven original loops aimed at what stock buyers search for: holiday greetings with room for text, and backgrounds that work all year.
Nine are modelled in our own code and path-traced in Blender Cycles; the two nebulas are drawn by our own small renderer.
Nothing is uploaded yet. Uploading is your call.

| # | Clip | What happens | When buyers need it | Ready |
|---|---|---|---|---|
| 1 | Eid arch | Gold lanterns sway around an emerald arch, crescent and mosque behind | Ramadan about 8 Feb, Eid about 9-10 Mar 2027 | yes |
| 2 | Golden goat | Gold goat statue among red lanterns and clouds | Lunar New Year, 6 Feb 2027 | yes |
| 3 | Lunar fans | Red fans and plum blossom, empty centre for text | Lunar New Year, 6 Feb 2027 | yes |
| 4 | Ramadan night | Lanterns and a mosque in the dunes under a giant crescent | Ramadan, about 8 Feb 2027 | yes |
| 5 | Valentine hearts | Glossy hearts float up on soft pink | 14 Feb | yes |
| 6 | Easter eggs | White bunny and painted eggs in a spring meadow | 28 Mar 2027 | yes |
| 7 | Blossom podium | Empty pink product stage, petals falling | Mother's Day, and all year | yes |
| 8 | AI chip | Light pulses run through a circuit board | all year | yes |
| 9 | Gold waves | Black and gold silk flows | all year | yes |
| 10 | Violet nebula | Endless flight through violet and blue gas, 4K | all year | yes |
| 11 | Ember nebula | Endless flight through gold, orange and blue gas, 4K | all year | yes |

The subjects are informed bets. No stock site publishes real sales rankings, so none of these is a proven seller.
Ramadan and Eid dates depend on the moon sighting.

## Files

- `<clip>_loop_1080p_10s.mp4`: 10 seconds, 25 fps, 1920x1080, loops with no visible jump. This is the one to upload. The nebulas are `_loop_4k_10s.mp4`.
- `masters/<clip>_loop_1080p_single_5s.mp4`: one pass (5 s), for digital-download packs. Gold waves and the nebulas have none, because one pass already lasts 10 s.
- `<clip>_4k_a.jpg`: one 3840x2160 still from each Blender scene. Gold waves also has a `_4k_b.jpg`, because its two stills are clearly different pictures.
- `extras/`: second stills that look almost the same as the first. **Don't upload these to stock sites.** They are fine in a digital-download pack.
  Adobe [counts sending identical or almost identical files as spam](https://helpx.adobe.com/stock/contributor/get-started/manage-your-account/account-submission-guidelines.html), and accounts can be blocked for it.
- `adobe_stock_metadata.csv`: title, keywords and category for every file.

## Before uploading

- **Order:** seasonal clips first, and soon. Adobe says to send seasonal work
  [2-3 months ahead](https://stock.adobe.com/pages/artisthub/get-started/create-stock-content-that-sells-stock-contributor-guide-pt-1),
  so the February clips are already late for 2027. They can sell again next year, except the goat, which is for 2027.
- **Generative AI label: tick it on Adobe Stock.** No AI image or video generator was used, but an AI assistant (Claude) wrote the code.
  Adobe's community experts, asked about this workflow, said to
  [label it as generative AI](https://community.adobe.com/questions-38/labeling-question-3d-renders-made-in-blender-with-ai-written-scripts-1658424).
  That is forum advice, not an official ruling.
- **Pond5 and Shutterstock: don't upload yet.** [Pond5](https://www.pond5.com/help/en/articles/10086182-does-pond5-allow-ai-generated-content-for-licensing)
  and [Shutterstock](https://submit.shutterstock.com/help/en/articles/10594622-content-policy-updates-ai-generated-content) don't accept
  AI-generated content. Get a yes in writing from their support first.
- **Releases:** none needed. There are no people, property or logos.
- Watch each clip once before you send it.

## Upload (Adobe Stock first)

1. contributor.stock.adobe.com, then Upload. Add the 10 s MP4s and the JPGs.
2. Choose **Upload CSV** and pick `adobe_stock_metadata.csv`. Titles and keywords fill in automatically.
3. Check that the generative AI box is ticked on each file, then submit.

## Make more

Run these from `good-food-no-dead-ends/stock/wild/` with a Python that has the `bpy` module (Blender 5.x).

```
PACK=hot python render_wild.py <scene> <tmp_dir> --seam --preview    # does the loop join cleanly?
PACK=hot python render_wild.py <scene> <renders_dir>/<scene>         # final frames; skips finished ones
PACK=hot python package_wild.py <renders_dir> ../pack_hot <all finished scenes>
```
