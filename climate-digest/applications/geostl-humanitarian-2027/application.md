# AI for Good: Humanitarian Challenge (GeoSTL, St. Louis): application draft

**Deadline: 4 January 2027.** No time is given on the public page, so submit by 3 January. Entry form:
https://sosaic.awardsplatform.com/ (register, "Start entry"). Pages read 23 Dec 2026:
[challenge](https://geostl.org/sostl/humanitarian/), [FAQ](https://geostl.org/sostl-faq/).

- **Prize:** computing, AI models and technical help for one winner. No cash. Review 6–24 January, five finalists, pitch day 18 February,
  project work until June 2027.
- **Who:** "researchers, entrepreneurs, startups, small businesses, and other innovators". No country rule is stated, and whether the
  pitch day is online is not stated. Ask before you submit if travel would be a problem: molly@geostl.org.
- **The form's exact questions are only visible after you register**, so the blocks below are written to be moved around and cut.
  No rule against AI-assisted writing is stated on these pages. Read the form's terms when you open it.

Before you submit, settle these three:
1. Decide the working team. The draft says you work alone and have no partner yet, because that is what I know.
2. Share the map page (open it, Share, "Anyone with the link") so judges can see it: https://claude.ai/artifact/Kff3K5tMo9XCkyBCGnqATo
   The code link works once this branch is merged.
3. Read every number once against `projects/flood-first-look/README.md`. You will be asked about them.

---

## Project name
First Look: which flooded communities to reach first

## One sentence
First Look ranks communities by how much of their land is under water, within days of a flood, and tests every list against what people
reported afterwards.

## The problem (about 130 words)
After a flood, aid teams must decide where to go before they know who was hit. In Pakistan's Punjab province in 2025, it took teams from
8 September to 31 October to assess 6,528 villages. The order of the visits had almost nothing to do with the damage. The first fifth of
councils they reached held 17% of the damaged houses, about what a random order would find.

Families in the worst places waited longer for tents, clean water and medical help because nobody had told anyone they were there.
Satellite flood maps exist, but they are almost always checked against other maps. Aid workers have no way to know whether a map would send
them to the right places. That question can be answered now, because the village reports are public.

## Who benefits (about 90 words)
- **People in flooded villages**, who would be assessed sooner if their council is badly hit. The 172 councils in the test have about
  611,000 houses. Villages reported 102,000 of them damaged.
- **Assessment teams** (the UN migration agency IOM, Pakistan's provincial disaster authorities, local NGOs), who get a ranked list instead of a map to interpret.
- **Other flood-hit countries, once the method works there.** Damage reports from many past floods are public, and the radar data is free and global.

## What already works, and what does not (about 200 words)
I wrote the test plan before looking at any flood map. Then I ranked 172 union councils by the share of land that Sentinel-1 radar saw under new
water, and compared the list with reported damage.
- The ranking agrees with the reports at 0.58 on a scale where 0 is chance and 1 is perfect (95% range 0.35 to 0.72).
- The first fifth of the radar list holds 54% of all damaged houses. The best possible list would hold 72%. Population gives 33%, and the standard
  flood-hazard map gives 25%.
- With images up to 6 September, before the first village visit, the radar list already held 38%.

I also looked for where it fails, and found it. In Sudan's record Nile flood of 2020, the same recipe said almost nothing about which of 188 localities
were worst hit (0.16). In Pakistan's flash floods of 2024 it found the right districts but not the right councils (0.10 within districts). Most flood maps are
used without ever being tested like this. That is the gap this project closes. Ordinary machine learning on seven inputs did worse than the simple list, because
172 examples are too few to learn from.

## What AI and computing would add (about 190 words)
One rule cannot serve every flood. The tests show what is missing: more examples, finer detail and better eyes. Each step below has a pass mark.
1. **From councils to villages.** Reports name villages in many spellings and have no coordinates. I matched 88% of the 2025 villages to a council,
   but only 20% of the 2024 ones. A language model that reads Urdu and Pashto place names, with Overture Maps places and buildings, could
   link them. *Pass mark: 80% matched in both years, checked by hand on a sample.*
2. **A flood model that travels.** Fine-tune an open Earth-observation foundation model to tell flood water from irrigated fields and ordinary
   seasonal water, and to see water under crops and between houses. *Pass mark: above 0.4 in Sudan 2020, from 0.16 today, without training on it.*
3. **Flash floods.** Combine hourly rain, slope and streams to flag places that drain before the satellite passes. *Pass mark: agreement within
   districts above 0.3, from 0.10 today.*

If a step doesn't beat the simple list, the simple list stays.

## Support requested (about 90 words)
- **Data and storage:** about 7,700 Sentinel-1 scenes cover Pakistan's four main provinces in the flood seasons of 2022 to 2026.
- **GPU time** to fine-tune and test one foundation model on those scenes. I'd like the Center's engineers to help size this.
- **Language-model credits** to match about 12,800 village names, and to repeat the match when a new round of reports comes out.
- **Technical advice** on two points: training on radar, and running the list automatically within a day of each satellite pass.

## Plan, March to June 2027
| Month | Work | Result |
|---|---|---|
| March | Village matching; first talks with an aid partner | A linked set of villages from two flood seasons |
| April | Foundation model and flash-flood tests | A go or no-go for each, against the pass marks |
| May | Automatic list, and a practice run on a past flood with aid workers | A list ready within a day of each radar pass |
| June | Fixes, plain-language guide, open release | Ready before Pakistan's monsoon starts in July |

## Risks, and what I do about them
- **A place missing from the list could be ignored.** The list says which places radar cannot judge. It sets the order of visits. It never decides who gets aid.
- **The method may not travel.** It failed in two of three floods so far. The list is released only for flood types where it passes its test.
- **Reports are not perfect truth.** A few residents answer for each village. I test against more than one measure.
- **Privacy.** Only council-level totals are published. No household data is used.

## About me (about 90 words)
I'm a monitoring and evaluation professional and researcher in Pakistan, from Gilgit-Baltistan. I work in monitoring and evaluation at The Dawood Foundation.
I studied business analytics (master's programme completed, award pending) and international relations. I have done more than 40 field interviews in
Urdu and Balti, and founded Young Shapers, which has reached more than 600 young people in Gilgit-Baltistan and Chitral. My job is to check whether programmes
do what they claim, and I built this project the same way. I work with AI coding tools and check their output against real data.

## Links
- Map: https://claude.ai/artifact/Kff3K5tMo9XCkyBCGnqATo
- Code, plan and results: https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/flood-first-look
