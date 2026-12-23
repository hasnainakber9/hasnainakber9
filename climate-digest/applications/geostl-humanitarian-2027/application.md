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
2. Share four pages (open each, Share, "Anyone with the link") so judges can see them: [137 floods](https://claude.ai/artifact/XT7GoJVTGYi2bRhtNabbzF), [world atlas](https://claude.ai/artifact/JXuonzm328bTbcR5psatgx), [Paraguay](https://claude.ai/artifact/WL7wdJ13cFwxqnLXb2igGo), [Next visit](https://claude.ai/artifact/1excZF3bSGEdu2hTpLPL4N#st-louis)
3. Read every number once against `projects/flood-benchmark/README.md`. You will be asked about them. For St. Louis, pick "Missouri, Jul 2022" on the page.

Rewritten on 23 December after the test on 137 floods. The latest change is the second tool, Next visit, tried on the St. Louis flood itself. Open it with "St. Louis, July 2022" and play a few rounds before you submit.

---

## Project name
First Look: can this flood map be trusted, and where should help go first?

## One sentence
First Look tells relief teams where a satellite flood map can be trusted, and when it cannot, it uses the first reports from the ground to say where to go next.

## The problem (about 150 words)
On 26 July 2022, the heaviest rain on record flooded St. Louis. FEMA inspectors later found flood damage in 11,360 homes in the city and nearby counties. The official Copernicus satellite map, the one relief agencies
use around the world, showed flood water in 2 of 76 ZIP codes. It showed none in the ten ZIP codes with the most damaged homes.

This is normal. I tested satellite flood maps against damage records from 137 floods and 1.5 million damaged homes. On average the maps say almost nothing about where the damage is (0.10 on a scale where 0 is chance
and 1 is perfect). Radar cannot see water between buildings and trees. A team that trusts a blank map goes to the wrong place, and the families in the blank areas wait.

The maps do work in some places. The trouble is that nobody tells the team which kind of place it is in. First Look does.

## Who benefits (about 90 words)
- **Families in flooded homes that no map shows**, who would be reached sooner. In the floods I tested, 77% of damaged homes were in areas where the satellite cannot see most of the ground.
- **Relief teams and local governments** in the United States and abroad, who get a clear "trust" or "do not trust" with each map, and a list to use instead.
- **Flood-hit rural areas in Pakistan and similar countries**, where the free map works well and is hardly used to plan visits. In Punjab in 2025 it would have shown the worst-hit councils before
  the first village was visited.

## What already works, and what does not (about 320 words)
**A first version runs today.** You give it a country and two dates. In about a minute it reads every official flood map for those days and writes two lists: districts where the satellite can see, in order of flood water, and
districts where a blank map means nothing, in order of people living on flood-prone land. It covers 157 countries and territories, needs no key, and uses the UN's own district codes. Behind it is a world map of the ground that flood radar cannot see:
the average person lives where 64% of it is hidden.

**I tried it on a flood that is happening now.** In Paraguay in December 2026 I wrote the test down first, then compared the lists with the places named in the country's best daily report. Of the first 25 districts with water on the map,
18 had reported effects. Of the first 25 on the second list's measure, 20 had. In the whole country it is 31 in 100.

**The larger test shows the limits.** In 117 floods in the United States and Brazil the official map alone agrees with damaged homes at only 0.10. On the Indus plain in Pakistan it reaches 0.69 in Punjab in 2025. A first model on all signals, tested on storms it had never seen, reaches 0.31.

**So when the map is blind, First Look learns from the ground.** A team visits a few places and types in what it found. Damage is similar among neighbors, so each report says something about the places around it, and the tool lists where to go next.
I replayed the 2022 St. Louis flood this way. After 16 of 74 ZIP codes, a team that goes to the largest ZIP codes first has seen 26% of the damaged homes. With First Look it has seen 58%. The best possible 16 hold 72%.
Over 122 floods, a fifth of the visits finds 59% instead of 47%. In 5,672 villages in Pakistan it is 67% instead of 52%. In Sudan it did not help, because the areas there are very large.

These numbers leave out driving. When I count it, and compare with the best plain plan, 6.7 points of the gain are left on average, and 3.2 when reports are also late and often wrong. In one of the floods in Pakistan nothing is left. So the idea works, and it still needs better planning. That is where your support matters.

## What AI and computing would add (about 230 words)
The benchmark is ready: 13,713 areas with damage counts, and a fair test on storms and countries left out of training. Each step has a pass mark.
1. **Fill the second list.** Fine-tune an open Earth-observation foundation model on the 137 floods, with terrain, streams, buildings, hourly rain and radar together, to predict damage where radar is blind.
   *Pass mark: 0.45 on storms it has not seen, from 0.31 today. A better first list also makes every later visit count for more.*
2. **Travel to a new country.** Train on some countries and test on others. *Pass mark: better than earlier damage or population in a country it has not seen. Today it is not.*
3. **More of the world.** Damage reports from Pakistan and many other countries sit in tables and PDFs with place names in several spellings and scripts. A language model can read them and link them to a map.
   *Pass mark: 80% of 12,800 Pakistani village names matched in both flood years, checked by hand on a sample. Today it is 88% and 20%.*

4. **Roads, delays and errors.** Plan routes for several teams on the real road network, with reports that arrive late and contain mistakes. *Pass mark: 8 points better than the best plain plan with late and wrong reports, from 3 today.*

If a step does not beat the simple list, the simple list stays.

## Support requested (about 90 words)
- **GPU time** to fine-tune and test one foundation model on radar and terrain for 137 floods, about 20,000 areas. I'd like the Center's engineers to help size this.
- **Storage** for the radar scenes before and during each flood.
- **Language-model credits** to read damage reports and match place names.
- **Technical advice** on training across floods, and on running the tool by itself whenever a new Copernicus map appears.
- **A local partner** in St. Louis who worked in the July 2022 response, to tell us what a useful list looks like.

## Plan, March to June 2027
| Month | Work | Result |
|---|---|---|
| March | The tool runs by itself for every flood alert. Interviews with people who worked in the 2022 St. Louis flood | Two lists for each new flood, within a day |
| April | Foundation model on 137 floods | A go or no-go against the 0.45 pass mark |
| May | Test in countries left out of training. Village matching in Pakistan | An honest map of where the list works |
| June | Practice run on the 2022 St. Louis flood with relief workers, using Next visit. Guide and open release | Ready before Pakistan's monsoon starts in July |

## Risks, and what I do about them
- **A place missing from the list could be ignored.** The list always shows which places it cannot judge. It sets the order of visits. It never decides who gets aid.
- **Records of past damage can repeat old unfairness.** People with less help applying to FEMA are counted less. I will test the list on low-income areas and report the gap.
- **The model may not improve.** The two lists do not depend on it. They already run.
- **Privacy.** Only totals per area are used and published.

## About me (about 90 words)
I'm a monitoring and evaluation professional and researcher in Pakistan, from Gilgit-Baltistan. I work in monitoring and evaluation at The Dawood Foundation.
I studied business analytics and international relations. I have done more than 40 field interviews in
Urdu and Balti, and founded Young Shapers, which has reached more than 600 young people in Gilgit-Baltistan and Chitral. My job is to check whether programmes
do what they claim, and I built this project the same way. I work with AI coding tools and check their output against real data.

## Links
- Play the 2022 St. Louis flood in Next visit: https://claude.ai/artifact/1excZF3bSGEdu2hTpLPL4N#st-louis
- All 137 floods, with St. Louis under "Missouri, Jul 2022": https://claude.ai/artifact/XT7GoJVTGYi2bRhtNabbzF
- The tool: https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/flood-list
- The flood in Paraguay, two lists in Spanish and English: https://claude.ai/artifact/WL7wdJ13cFwxqnLXb2igGo
- World map of what flood radar cannot see: https://claude.ai/artifact/JXuonzm328bTbcR5psatgx
- How Next visit was tested: https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/second-visit
- Code, plan, results and paper: https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/flood-benchmark
- The first test, in Punjab: https://claude.ai/artifact/Kff3K5tMo9XCkyBCGnqATo
