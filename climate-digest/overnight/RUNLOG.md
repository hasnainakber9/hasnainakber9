# Overnight run, 22–23 Dec 2026

Started 21:35 UTC on 22 Dec (02:35 in Pakistan on 23 Dec). Target: about 12 hours, unattended.
Rules kept: nothing submitted or sent on your behalf (drafts only); no invented results; no contact details in the repo.
Times are UTC and come from the commit record. (An earlier version of this log had times up to two hours too late.)

## Log
- **21:45 City heat and wealth.** `projects/city-heat-wealth/`: nine cities, 1,227 urban cells, 38.3 million people. The poorest fifth live in places 1.47 °C
  cooler at night (−1.70 to −1.20) than the richest fifth. JCCPE abstract (due 15 Jan) and an unsent Gmail draft.
- **21:46 Two abstracts from existing results.** EO4Agri (9 Jan) and EUPeace (10 Feb).
- **21:48 SPAR Spring 2027** (13 Jan): prep notes. SPAR rejects AI-written answers, so the essays are yours.
- **21:54 Frost alert tested, not shipped.** `projects/frost-watch/`: a forecast-only alert misses many frosts and most alarms are false. Opportunity scan: 26 new items.
- **22:22 FieldGuard Lite built and merged** (private `fieldguard` repo, PR 3). A one-file browser version that checks a survey export offline.
  Same numbers as the Python program on five test surveys. Private page: https://claude.ai/artifact/VcyX49bJeJnDqfBhqfwiwW
- **22:31 AOGS abstract refreshed** (15 Jan). Aqua data to 17 Dec; the main claim holds on a second satellite. New: each abstract costs SGD 85, not refundable.
- **22:36 Copernicus Digital Earth** (22 Jan): the form asks nine short questions and is checked for AI-written text. Facts sheet made, no letters.
- **22:39 Flood first look.** `projects/flood-first-look/`: a radar list of councils tested against 5,672 village reports from Punjab 2025. The first fifth
  of the list holds 54% of damaged houses; the councils visited first held 17%. Fails for flash floods. Private page: https://claude.ai/artifact/Kff3K5tMo9XCkyBCGnqATo
- **22:40 GeoSTL Humanitarian Challenge** (4 Jan): full application draft built on the flood test.
- **22:42 WWRP 2027** (World Meteorological Organization, 15 Jan): two abstracts, flood list and frost alert.
- **22:50 ISCRAM 2027 paper** (25 Feb): full work-in-progress paper, 3,690 words, 20 checked references. Kept in the private `municipal-qa` repo because review is anonymous.
- **22:52 IGC expression of interest** (before the January call): answers written. Every IGC team now needs a researcher from the study country, which is you.
- **23:03 AI-written interviews, six more models** (private `fieldguard`, branch `experiments/cross-model`): the frozen rule caught 206 of 209 fabricators, as planned in advance.
  53 answers were cut off by my token limit and are being completed as a declared amendment.
- **23:05 to 23:11 Flood list tested in Sudan, and it failed** (0.16; planned in advance). The map page, README, ISCRAM paper, GeoSTL draft and WWRP abstract
  now say it worked in Punjab and failed in two other floods.
- **23:46 AI-written interviews finished** (private `fieldguard`, PR 4, merged): with the cut-off answers completed, the frozen rule caught 255 of 258. On real surveys it still
  catches 6%. The two-page IC2S2 abstract (due 12 Feb) makes that gap its point.
- **23:20 to now, the big test of the night: `projects/flood-benchmark/`.** The Punjab flood recipe, unchanged, on every flood since 2016 with open damage records in the United States and Brazil
  (about 136 floods and 20,000 areas). Planned in writing first (23:20). After 66 floods the radar list was close to useless (0.06), so the official Copernicus flood map is
  being tested the same way (written down at 23:50, before any of its numbers).
- **23:42 Constellations Fellowship** (3 Jan, $1,000, remote): M&E and GIS roles that fit. AI-written letters are banned, so the folder has facts only.
- **00:52 Flood benchmark finished: 137 floods, 1.5 million damaged homes.** Satellite flood maps say almost nothing about where homes were damaged: 0.05 for my rule, 0.10 for the official Copernicus map.
  Where homes were damaged before is a better guide (0.26). The radar cannot see most places where people live. On the Indus plain the official map works: 0.69 in Punjab 2025, 0.55 in Sindh 2022.
  Paper: `projects/flood-benchmark/paper/paper.pdf`. Private page: https://claude.ai/artifact/XT7GoJVTGYi2bRhtNabbzF
- **00:55 GeoSTL application rewritten** (4 Jan). It now opens with St. Louis itself: 11,360 damaged homes in July 2022, and flood water on the official map in 2 of 76 ZIP codes.
- **01:20 Two abstracts rewritten on the 137 floods.** WWRP abstract 1 (15 Jan) and a new I-GUIDE abstract (15 Jan), which I recommend over the older one. The ISCRAM paper in the private repo now has the official map and its blind spots.
- **01:55 World atlas: where satellite flood maps cannot see.** `projects/radar-blind/`: 36,706 radar masks joined with population, 49,349 districts. The average person lives where 64% of the nearby ground is hidden from radar,
  and 43% on flood-prone land. Pakistan's flood plains are among the best seen (15%), and Gilgit is 87% hidden. Private page: https://claude.ai/artifact/JXuonzm328bTbcR5psatgx
- **01:57 Flood paper extended** with a table by hidden ground and the world map (9 pages). `paper/VENUES.md` says where it can go: NHESS bans AI-written text, PLOS Water allows it if declared.
- **02:20 Flood list tool.** `projects/flood-list/`: two dates and a country in, two lists of districts out, in under a minute and without a key, for 157 countries and territories.
  Tested on the flood that is happening now in Paraguay, with the plan written first: 0.66 for the satellite list, 0.77 for a simple count of people on flood-prone land (0.5 is chance). Private page in Spanish and English: https://claude.ai/artifact/WL7wdJ13cFwxqnLXb2igGo
- **02:30 Three notes in Gmail drafts, not sent:** the UN Centre for Humanitarian Data, the author of the Paraguay daily reports, and the UN office in Paraguay. The two on Paraguay are useful this week: the peak is expected around 27 December.
- **02:36 Asia House Fellowship** (31 Jan, £24,000, remote): full application. The proposal asks which flood data can trigger an insurance payment in Asia, and starts from Laos, which gave up a satellite-based trigger in 2025.
- **02:42 A planned test that came out negative.** Taking away the water of a "normal year" does not make the official flood map better at finding damage (+0.003 on 109 floods). It is in the paper as a check.
- **02:44 FloodHomes dataset** (`projects/flood-benchmark/dataset/`): 20,253 rows, fixed test folds, scoring script, baseline, datasheet and a notebook that runs. This is what the I-GUIDE abstract promises.
- **Looked at and left out:** the NORC data journalism awards (USD 10,000) do not accept work that an AI tool made in substantial part.
- **03:05 FEL grant for Balti** (31 Dec, USD 817): the official forms are filled in, with sources and a costed budget. The older draft in Drive said this would be the first open Balti speech collection. That was wrong
  (Mozilla has 17 hours of read Balti), so the plan is now about what is missing: grandparents telling stories. A note asking the University of Baltistan for advice is in Gmail drafts, not sent.
- **03:05 Story recorder.** `projects/story-recorder/`: a phone page for that project. It asks for consent first, records without a signal, keeps private stories in a separate folder and saves ELAN files. 35 browser checks pass.
  Not yet tried on a real phone. Private preview: https://claude.ai/artifact/1meA7MVMQerxjJWMLef4Nq
- **05:00 A forecast that can fail.** `projects/flood-list/forecast/`: which of the 172 districts of Paraguay without reports will be reported next, fixed and pushed before the peak of 27 December. The weekly run scores it from 8 January.
- **05:05 Language Legacies grant** (15 Jan, USD 1,988): a second Balti project, the same words from grandparents and young adults in four valleys. It needs one letter from the community, asked for through the portal, so ask someone this week.
  Firebird (USD 10,000) was checked and left out: the researcher must live in the community for 9 to 12 months.
- **05:30 Pakistan by tehsil.** `projects/pakistan-tehsils/`: ten monsoons of official flood maps for 576 tehsils, in English and Urdu. 68 of the 78 million people on flood-prone land live where the map can be used. In 199 tehsils of the hills and big cities a blank map means nothing.
  The planned test says that the past is a weak guide to who is hit next (0.31 in Punjab, against 0.64 for the map of the flood itself).
- **New text for your GitHub page:** `profile/github_profile_draft.md`. The old one still says you are a student and its LinkedIn link is broken. I did not change it, because it speaks in your name.
- **05:45 Two PhD letters**, both for paid posts in the Netherlands with no rule against AI help: Erasmus ISS on digital experiments (10 Jan) and Twente ITC on how families rebuild after disasters (23 Jan). Eleven new openings are in the tracker, with the ones where you must write every word yourself marked.
- **05:45 Correction.** You had already finished an Asia House application in November. I found it only now. It is the better one, so send that. It also has your correction that Young Shapers ran from 2019 to 2022. My texts of tonight said "2020 to present". The two Balti grants, the profile and the statement are corrected, and the new FEL files are in the chat.
- **10:45 Next visit.** `projects/second-visit/`: a page that tells flood teams where to go next, after they type in what the last visits found. In 122 past floods it finds 59% of damaged homes with a fifth of the visits, against 47% for "largest places first". In 5,672 villages of Punjab: 67% against 52%. No gain in Sudan. Private page: https://claude.ai/artifact/1excZF3bSGEdu2hTpLPL4N
- **10:47 NHH Bergen PhD** (five paid posts, 15 Jan): research proposal, statement of purpose and research list are ready in `applications/nhh-phd-2027/`. The proposal is built on the Next visit results. Ask phd@nhh.no about the grade rule first.
- **10:49 Draft for the UN migration agency** (DTM Pakistan, not sent): it tells them what their own village data showed and asks for fifteen minutes. In Gmail drafts.
- **10:51 GeoSTL entry is much stronger** (4 Jan, send by the 3rd). Next visit can now be played on the St. Louis flood of 2022: after 16 of 74 ZIP codes it has seen 58% of the damaged homes, against 26% for the largest first. The entry is rewritten around it.
- **10:53 The hard question about Next visit.** With driving time counted, 6.7 points of the gain are left in the 122 floods (3.2 when reports are also late and often wrong), and none in the councils of Punjab. The page, the GeoSTL entry, the NHH proposal and the draft to the UN migration agency now say so.
- **11:10 The world test is done, and it is a clear answer.** `projects/flood-harm-world/`: 7,302 places in 163 countries where a flood did harm. The official satellite map shows a flood in 6 of 100, against 2 of 100 in another year. In 56 most of the ground is hidden from the radar, in 17 there was no image. My guess before was 20 against 8. The page also lists the 80 places of the last two weeks. Private: https://claude.ai/artifact/9PFRkpGrwQqLhFb5FaumVv
- **11:12** The WMO abstract (15 Jan) and the draft to the UN data centre now lead with it.
- **24 and 25 December, competitions.** You asked for ten to fifteen competitions and entries for each. Seventeen are in the tracker with deadline, prize and what is left for you. The nearest: Dubai registration (28 Dec), the software grant, the free film entry and the DH Awards (31 Dec), Chroma (7 Jan). Everything is in the private repository, nothing was sent.
