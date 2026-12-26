# Stock pack: 10 animals and birds (3D renders)

Ten original animals and birds, each modelled in our own code and path-traced in Blender Cycles at real-world size,
in a natural setting. Nothing is uploaded yet. Uploading is your call.

| # | Subject | Setting |
|---|---|---|
| 1 | Red-eyed tree frog | Tropical leaf, rainforest bokeh |
| 2 | Seven-spot ladybird | Green leaf, macro |
| 3 | Garden snail | Damp forest floor, moss |
| 4 | European hedgehog | Autumn leaves, low warm light |
| 5 | Monarch butterfly (wings open and close) | Purple coneflower, garden bokeh |
| 6 | Moon jellyfish (bell pulses) | Deep blue ocean, marine snow |
| 7 | Flamingo on one leg | Glassy lagoon with reflection, pastel sky |
| 8 | Emperor penguin | Antarctic snow field, distant ice ridges |
| 9 | Atlantic puffin | Grassy sea-cliff top with thrift flowers |
| 10 | Common kingfisher | Mossy branch over a river |

## Files

- `<animal>_4k_a.jpg`, `<animal>_4k_b.jpg`: two angles per animal, 3840×2160. The flamingo and the jellyfish have only `_a`.
- `extras/`: the second flamingo and jellyfish stills, which look almost the same as the first. **Don't upload these to stock sites.**
  Adobe [counts sending identical or almost identical files as spam](https://helpx.adobe.com/stock/contributor/get-started/manage-your-account/account-submission-guidelines.html), and accounts can be blocked for it.
- `<animal>_orbit_loop_1080p_10s.mp4`: a seamless 360° camera orbit, played twice (10 s, 25 fps).
- `masters/<animal>_orbit_loop_1080p_single_5s.mp4`: one orbit (5 s), for web/game loops and digital-download packs.
- `adobe_stock_metadata.csv`: title, keywords (up to 49) and category (Animals) for every file.
- `00_contact_sheet.jpg`: an overview of all stills, for you only. Don't upload it.

## Rights and declarations

- **Generative AI label: tick it on Adobe Stock.** *(Corrected 25 Dec 2026; this guide used to say the opposite.)* No AI image or
  video generator was used, and no downloaded models or textures: every picture is a Blender render. But an AI assistant (Claude)
  wrote the modelling code. Adobe's community experts, asked about exactly this workflow, all said to
  [label it as generative AI](https://community.adobe.com/questions-38/labeling-question-3d-renders-made-in-blender-with-ai-written-scripts-1658424).
  That is forum advice, not an official ruling; Adobe's contributor support can give one.
- **Pond5 and Shutterstock: don't upload yet.** [Pond5](https://www.pond5.com/help/en/articles/10086182-does-pond5-allow-ai-generated-content-for-licensing)
  and [Shutterstock](https://submit.shutterstock.com/help/en/articles/10594622-content-policy-updates-ai-generated-content) don't accept
  AI-generated content. Whether AI-written code counts isn't spelled out, so get a yes in writing from their support first.
  Ask iStock the same question.
- **Releases:** none needed. There are no people, property or logos.
- **Type:** list them as 3D render / illustration, not as photographs or wildlife footage.

## Upload (Adobe Stock first)

1. contributor.stock.adobe.com, then Upload. Add the JPGs (and the MP4s once they're in).
2. Choose **Upload CSV** and pick `adobe_stock_metadata.csv`. Titles and keywords fill in automatically.
3. Check that each file is marked as an illustration and the generative AI box is ticked, then submit.

Pond5, Shutterstock and iStock: see the note above before uploading there.
The `masters/` loops plus the stills also make a "nature loops" digital pack for Fab, itch.io, Gumroad or Etsy.
Fill in any AI-disclosure question those shops ask the same way.

## Honest quality note

The insects, frog, hedgehog, butterfly and jellyfish are the strongest. The three birds (penguin, puffin, kingfisher)
and the flamingo have smoother plumage than real birds and read as clean 3D renders. They suit education, kids'
content and illustration buyers better than buyers looking for photo-real images.

## Make more

```
python render_animal.py <species> <out_dir> --frames 125 --samples 16          # loop frames (1080p)
python render_animal.py <species> <out_dir> --res 3840x2160 --samples 32 --only 1,40 --tag _4k
python package_animals.py <renders_dir> <pack_dir> <species ...>
```

Run these with a Python that has the `bpy` module (Blender 5.x), from `good-food-no-dead-ends/stock/animals/`.
