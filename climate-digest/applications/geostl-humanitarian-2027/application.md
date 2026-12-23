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
2. Share the page (open it, Share, "Anyone with the link") so judges can see it: https://claude.ai/artifact/XT7GoJVTGYi2bRhtNabbzF
3. Read every number once against `projects/flood-benchmark/README.md`. You will be asked about them. For St. Louis, pick "Missouri, Jul 2022" on the page.

Rewritten on 23 December after the test on 137 floods. The earlier version asked for help with one method. This one is about knowing when any flood map can be trusted.

---

## Project name
First Look: can this flood map be trusted, and where should help go first?

## One sentence
First Look tells relief teams whether a satellite flood map can see the places they serve, and gives them a tested list of where homes are most likely damaged when it cannot.

## The problem (about 150 words)
On 26 July 2022, the heaviest rain on record flooded St. Louis. FEMA inspectors later found flood damage in 11,360 homes in the city and nearby counties. The official Copernicus satellite map, the one relief agencies
use around the world, showed flood water in 2 of 76 ZIP codes. It showed none in the ten ZIP codes with the most damaged homes.

This is normal. I tested satellite flood maps against damage records from 137 floods and 1.5 million damaged homes. On average the maps say almost nothing about where the damage is (0.10 on a scale where 0 is chance
and 1 is perfect). Radar cannot see water between buildings and trees. A team that trusts a blank map goes to the wrong place, and the families in the blank areas wait.

The maps do work in some places. The trouble is that nobody tells the team which kind of place it is in.

## Who benefits (about 90 words)
- **Families in flooded homes that no map shows**, who would be reached sooner. In the floods I tested, 77% of damaged homes were in areas where the satellite cannot see most of the ground.
- **Relief teams and local governments** in the United States and abroad, who get a clear "trust" or "do not trust" with each map, and a list to use instead.
- **Flood-hit rural areas in Pakistan and similar countries**, where the free map works well and is hardly used to plan visits. In Punjab in 2025 it would have shown the worst-hit councils before
  the first village was visited.

## What already works, and what does not (about 210 words)
Every test was planned in writing before I saw the results. The page shows all floods.
- **The official flood map fails in most places.** Average agreement with damaged homes is 0.10 in 117 floods in the United States and Brazil.
- **I know the clearest reason.** Copernicus publishes a mask of ground its radar cannot see. It covers 75% of the ground where the average person in these floods lives. In the few floods in open country, agreement rises to 0.39.
- **It works on the Indus plain in Pakistan.** Agreement is 0.69 in Punjab in 2025 (172 councils, 5,672 village reports) and 0.55 in Sindh in 2022 (23 districts, so still uncertain). In Punjab it was already 0.67 with images from before the
  first visit.
- **A simple record beats every satellite.** Where homes were damaged in earlier disasters gives 0.26.
- **A first model is slightly better.** Trained on all signals and tested on storms it had never seen, it reaches 0.31 on average, and 0.52 for St. Louis in 2022. It does not yet carry over to a new country.

So the honest state is this. We can already say when a map should not be trusted. We cannot yet say well enough where to go instead. That second part is where your support matters.

## What AI and computing would add (about 190 words)
The benchmark is ready: 20,826 areas with damage counts, and a fair test on storms and countries left out of training. Each step has a pass mark.
1. **See the blind places.** Fine-tune an open Earth-observation foundation model on the 137 floods, with terrain, streams, buildings, hourly rain and radar together, to predict damage where radar is blind.
   *Pass mark: 0.45 on storms it has not seen, from 0.31 today.*
2. **Travel to a new country.** Train on some countries and test on others. *Pass mark: better than earlier damage or population in a country it has not seen. Today it is not.*
3. **More of the world.** Damage reports from Pakistan and many other countries sit in tables and PDFs with place names in several spellings and scripts. A language model can read them and link them to a map.
   *Pass mark: 80% of 12,800 Pakistani village names matched in both flood years, checked by hand on a sample. Today it is 88% and 20%.*

If a step does not beat the simple list, the simple list stays.

## Support requested (about 90 words)
- **GPU time** to fine-tune and test one foundation model on radar and terrain for 137 floods, about 20,000 areas. I'd like the Center's engineers to help size this.
- **Storage** for the radar scenes before and during each flood.
- **Language-model credits** to read damage reports and match place names.
- **Technical advice** on training across floods, and on running the trust check automatically when a new Copernicus map appears.
- **A local partner** in St. Louis who worked in the July 2022 response, to tell us what a useful list looks like.

## Plan, March to June 2027
| Month | Work | Result |
|---|---|---|
| March | Trust check for every new Copernicus flood map. Interviews with people who worked in the 2022 St. Louis flood | A simple page that says "trust", "partly" or "do not trust" |
| April | Foundation model on 137 floods | A go or no-go against the 0.45 pass mark |
| May | Test in countries left out of training. Village matching in Pakistan | An honest map of where the list works |
| June | Practice run on a past flood with relief workers. Guide and open release | Ready before Pakistan's monsoon starts in July |

## Risks, and what I do about them
- **A place missing from the list could be ignored.** The list always shows which places it cannot judge. It sets the order of visits. It never decides who gets aid.
- **Records of past damage can repeat old unfairness.** People with less help applying to FEMA are counted less. I will test the list on low-income areas and report the gap.
- **The model may not improve.** The trust check does not depend on it. It reads a mask that Copernicus already publishes with every map.
- **Privacy.** Only totals per area are used and published.

## About me (about 90 words)
I'm a monitoring and evaluation professional and researcher in Pakistan, from Gilgit-Baltistan. I work in monitoring and evaluation at The Dawood Foundation.
I studied business analytics (master's programme completed, award pending) and international relations. I have done more than 40 field interviews in
Urdu and Balti, and founded Young Shapers, which has reached more than 600 young people in Gilgit-Baltistan and Chitral. My job is to check whether programmes
do what they claim, and I built this project the same way. I work with AI coding tools and check their output against real data.

## Links
- All 137 floods, with St. Louis under "Missouri, Jul 2022": https://claude.ai/artifact/XT7GoJVTGYi2bRhtNabbzF
- Code, plan, results and paper: https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/flood-benchmark
- The first test, in Punjab: https://claude.ai/artifact/Kff3K5tMo9XCkyBCGnqATo
