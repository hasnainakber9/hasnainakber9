"""Write paper/paper.docx. Every number comes from out/ and data/. python3 paper/build_paper.py (from the project folder, after figures.py)"""
import json
import re

import docx
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

S = pd.concat([pd.read_csv("out/summary.csv"), pd.read_csv("out/official.csv"), pd.read_csv("out/model.csv").rename(columns={"test": "where"})])
ev, off, chk, tr, im = pd.read_csv("out/events.csv"), pd.read_csv("out/official_events.csv"), pd.read_csv("out/checks.csv", index_col=0), pd.read_csv("out/trust.csv"), json.load(open("page/early.json"))
early = {f["id"]: f for f in json.load(open("page/data.json"))["floods"] if f.get("early")}
sd = pd.read_csv("out/sindh.csv", index_col=0)
sdd = pd.read_csv("out/sindh_districts.csv")
bands = pd.read_csv("out/hidden_bands.csv", index_col=0)
pe = pd.read_csv("out/punjab_official.csv", index_col=0)
R = lambda m, w="all": S[(S["where"] == w) & (S.measure == m)].iloc[0]  # noqa: E731
n2 = lambda v: f"{v:.2f}".replace("-", "−")  # noqa: E731
pc = lambda v: f"{100 * v:.0f}%"  # noqa: E731
M = lambda m, w="all": n2(R(m, w)["mean"])  # noqa: E731
CI = lambda m, w="all": f"{n2(R(m, w)['mean'])} ({n2(R(m, w).low)} to {n2(R(m, w).high)})"  # noqa: E731
PC = lambda m, w="all": f"{pc(R(m, w)['mean'])} ({pc(R(m, w).low)} to {pc(R(m, w).high)})"  # noqa: E731
pts = lambda v: f"{100 * v:.0f}".replace("-", "−")  # noqa: E731
N, seen, us, br = len(ev), int(ev.seen.sum()), ev[ev.country == "USA"], ev[ev.country == "BRA"]
ar = pd.read_csv("data/areas.csv")
KEPT, KEPT_HOMES = (lambda x: (len(x), x.homes.sum()))(__import__("analyse").load()[1])
homes, areas, rows, small = ar.homes.sum(), ar.area.nunique(), len(ar), len(ar) - KEPT
storms = ev.storm.nunique()
NUM = {4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
good = int(ev.good.fillna(False).sum())
T = tr[tr["where"] == "all"].set_index("condition")
UN = "storms not seen"
gm = "rho gain over best (damaged before)"
nopen = int(off["rho official map, open areas"].notna().sum())
offn = int(off["rho official map"].notna().sum())
corr = off[["blind", "rho official map"]].dropna().corr("spearman").iloc[0, 1]
clear = chk.loc["official map: only floods where the mask leaves out less than half"]
wet = chk.loc["official map: only floods with more than 5% of land under new water"]

NY = pd.read_csv("out/normal.csv").query("group == 'all'").set_index("measure").to_dict()
TIES = pd.read_csv("out/ties.csv", index_col="list").to_dict()
W, WC = json.load(open("../radar-blind/out/world.json")), pd.read_csv("../radar-blind/out/countries.csv", index_col="country")
FZ = lambda c: pc(WC.hidden_in_flood_zone[c])  # noqa: E731
TITLE = f"Satellite Flood Maps Rarely Show Where Homes Were Damaged: A Test on {N} Floods"
ABSTRACT = f"After a flood, satellite maps are often the first picture that relief teams receive, and the maps are used to decide where to go. Whether they point to the worst-hit places has mostly been tested one flood at a time. We compare flood maps from Sentinel-1 radar with official counts of damaged homes in {N} floods since 2016, {len(us)} in the United States and {len(br)} in Brazil, with {homes / 1e6:.1f} million damaged homes in {areas:,} ZIP code areas and municipalities. The questions, the radar rule and the reading of the results were fixed in writing before any map was computed. In the {seen} floods with enough images, the rank agreement between flooded land and damaged homes per 1,000 people is {CI('rho radar')} for a simple radar rule and {CI('rho official map')} for the official Copernicus Global Flood Monitoring map. Rain ({M('rho rain')}) and homes damaged in earlier disasters ({M('rho damaged before')}) are better guides. One reason is that the radar cannot see most places where people live: the Copernicus exclusion mask covers {pc(R('blind')['mean'])} of the ground there, and {pc(W['hidden_where_people_live'])} worldwide. In open farmland the map can work well. On the Indus plain in Pakistan it reaches {n2(early['PK2025']['rho']['official'])} in 2025 and {n2(sd.loc['official map'].agreement)} in 2022. A model trained on all signals does slightly better on storms it has not seen ({M('rho model', UN)}) and does not carry over between countries. Flood maps for relief should be shown with their exclusion mask, and countries should keep and publish damage records for small areas."

P = lambda t: ("p", t)  # noqa: E731
H = lambda t: ("h1", t)  # noqa: E731
H2 = lambda t: ("h2", t)  # noqa: E731
BODY = [
    H("1. Introduction"),
    P("Satellite maps are now part of almost every large flood response, and they have changed what is known about how many people live with floods (Tellman et al., 2021). Rapid mapping services have worked for two decades (Voigt et al., 2016), and since 2021 the Copernicus Emergency Management Service has mapped floods in every new Sentinel-1 image, usually within hours (Salamon et al., 2021; Wagner et al., 2026). The maps are free and look complete. It is tempting to read them as a list of the worst-hit places."),
    P("Flood maps are normally checked against other maps: higher-resolution images, aerial photographs or hydraulic models. These checks ask whether the map shows water where there was water. A relief team asks something else. It wants to know where homes were lost. Water on fields may harm nobody, and water among houses may never appear on the map. Damage also depends on depth, duration and the building (Merz et al., 2010), and insurance records show that the same depth of water can cause very different losses (Wing et al., 2020). Studies that compare satellite floods with damage exist, but they usually look at one country, one event or national totals (Thomas et al., 2023; Mester et al., 2023; Yang et al., 2022). A recent comparison for Europe found large disagreement between simulated, observed and reported floods, with satellites missing small and short floods, above all in towns (Scarpellini et al., 2026). Damage records at the level of addresses can even be used in the other direction, to rebuild the extent of past floods (Garcia et al., 2025)."),
    P("In earlier work we tested a simple radar rule in the 2025 floods in Punjab, Pakistan, against 5,672 village reports. It worked well there. The same rule failed in Sudan. Two floods cannot show when such a map deserves trust. This paper runs the rule, unchanged, on every flood since October 2016 with open damage counts for small areas in the United States and Brazil. We ask four questions:"),
    ("ol", ["How often does a radar flood map find the places with the most damage?", "Does it beat what is known without a satellite: where people live, the flood-hazard map, the rain, and where homes were damaged before?", "Can we tell in advance whether to trust it?", "Does one model, trained on many floods, do better on floods and countries it has not seen?"]),
    H("2. Data and methods"),
    H2("2.1 Damaged homes"),
    P(f"**United States.** We use the public records of the Individuals and Households Program of the Federal Emergency Management Agency (FEMA). Each record is a household that applied for help after a declared disaster. We count homes where the inspection found flood damage, by ZIP code. We take every major disaster with individual assistance that began between October 2016 and September 2026 in the 50 states, Washington DC or Puerto Rico. The areas are all ZIP code areas whose people live mostly in a county that was declared for individual assistance, including those without a damaged home."),
    P("**Brazil.** We use the national disaster atlas, which collects the reports that municipalities send to the civil defence (Atlas Digital de Desastres no Brasil, in the copy on Zenodo). We count homes damaged and homes destroyed. We take floods, flash floods, urban flooding and heavy rain. Reports from one state less than four days apart form one chain, and from each chain we keep the 21 days with the most damaged homes. The areas are the municipalities that reported in those days. Those that did not report are left out, because no report does not mean no damage."),
    P(f"A flood is kept if it has at least 300 damaged homes, at least 30 areas, at least 20 areas with damage, and a length of 80 days or less. This gives {N} floods from {storms} storms, with {areas:,} different areas and {rows:,} records of one area in one flood. Areas with fewer than 100 people are then left out ({small} records with {100 * (1 - KEPT_HOMES / homes):.2f}% of the damaged homes). The outcome is the number of damaged homes per 1,000 people, with population from WorldPop (Tatem, 2017)."),
    P(f"**Pakistan and Sudan.** We add four floods with other sources, to see how the maps do in the places where relief teams use them most. Three come from our earlier work: 172 union councils in Punjab in 2025 and 113 in Khyber Pakhtunkhwa and Balochistan in 2024, with village assessments by the International Organization for Migration, and 188 localities in Sudan in 2020, with counts from the UN humanitarian office. The fourth is new: 23 districts of Sindh in 2022, with {int(sdd.homes.sum()):,} damaged houses in the final report of the provincial disaster authority. As a check we use the later government survey as printed in a newspaper. These floods are shown apart and are not part of the averages."),
    H2("2.2 Flood maps"),
    P("**Simple radar rule.** Sentinel-1 (Torres et al., 2012) images are compared with the median of the same flight path in the 76 days that end 10 days before the flood. A pixel counts as flooded if, in any image from the first day of the flood to 12 days after its last day, the signal falls by 3 dB or more to below −20 dB (VH) or −15 dB (VV). Permanent and seasonal water and slopes above 5 degrees are left out. This rule was fixed for the Punjab study and was not changed. It follows common practice for change detection with Sentinel-1 (Twele et al., 2016; DeVries et al., 2020). The predictor is the flooded share of the land in each area."),
    P("**Official map.** Global Flood Monitoring (GFM) combines three flood algorithms on every Sentinel-1 image (Salamon et al., 2021; Krullikowski et al., 2023). We use its archive from 2016 on, with the same image dates. A pixel counts as flooded if any image shows flood. The predictor is the flooded share of the observed pixels."),
    P("**What the radar cannot see.** GFM comes with an exclusion mask. It marks ground where a flood cannot be detected, mainly towns and dense plants, and also steep slopes and surfaces that always look like water (Zhao et al., 2021). For each area we take the share of ground that the mask leaves out. For each flood we average this share over people, so that it describes the place where the average person lives."),
    P("A flood counts as seen if radar images cover at least half of the ground in at least 70% of its areas and in at least 30 areas. Floods that are not seen are reported and are not part of the averages."),
    H2("2.3 Lists for comparison"),
    P("We compare the maps with four lists that need no flood map: the share of land in the zone that floods once in 100 years on average (Dottori et al., 2016), the most rain in any three days during the flood (IMERG), homes damaged in earlier disasters per 1,000 people, and population. In the United States, earlier damage is the number of homes with inspected damage in all earlier disasters. In Brazil it is the number of damaged homes in all earlier floods since 1991."),
    H2("2.4 Measures"),
    P("**Where is damage most severe?** Spearman's rank correlation between each list and damaged homes per 1,000 people. We call this agreement. **Where are most damaged homes?** The share of all damaged homes in the first fifth of areas on each list, with flooded share and rain multiplied by population. Each flood has the same weight. Intervals are 95% intervals from resampling storms, because one storm can cause declarations in several states."),
    P("The plan set the reading in advance. A map is a good guide in general if its average agreement is 0.5 or more, with a lower bound above 0.3, and it beats every other list. It is a poor guide if the average is below 0.3."),
    H2("2.5 A model for all floods"),
    P("We train gradient-boosted trees with default settings. The inputs are all signals above, slope, height above the river, trees, buildings and population density. Inputs and outcome are turned into ranks within each flood, so that the model learns which places come first. It is tested in three ways: on storms left out of training, on the other country, and on three of the four floods in Pakistan and Sudan (Sindh was added later)."),
    H2("2.6 Order of work"),
    P("The plan was committed to a public repository before any radar value was computed for these floods. One test was added later. After 66 floods the simple rule was close to useless, and a fair objection was that our rule was the problem. The test with the official map was then written down before any of its values had been compared with damage. The test in Sindh was also written down before its flood maps were computed. The checks in Section 3.6, the results for open areas, the averages by people for the exclusion mask and the world map in Section 3.5 are exploratory."),
    H("3. Results"),
    H2("3.1 Flood maps and damage are almost unrelated"),
    P(f"{seen} of the {N} floods were seen. The other {N - seen} had too few images before or during the flood. Most of them came after Sentinel-1B failed in December 2021. From then on, southern Brazil had almost no coverage for three years. They include the largest flood in our Brazilian records, in Rio Grande do Sul in 2024."),
    P(f"The agreement between the simple radar rule and damage is {CI('rho radar')}. In {good} of {seen} floods the rule meets our standard for a good guide. The official map does slightly better, at {CI('rho official map')} in {offn} floods, and is still far below 0.3 (Figure 1). Both countries give the same picture: for the official map, {M('rho official map', 'USA')} in the United States and {M('rho official map', 'BRA')} in Brazil. By the reading fixed in advance, both maps are poor guides in general."),
    ("fig", "paper/fig1.png", 15.5, "Agreement of each list with damaged homes per 1,000 people. Each grey dot is one flood. Black: average and 95% interval. Blue diamonds: four floods in Pakistan (2022, 2024, 2025) and Sudan (2020)."),
    H2("3.2 Better guides need no satellite image"),
    P(f"Rain reaches {CI('rho rain')}. The best single list is the simplest: homes damaged in earlier disasters, at {CI('rho damaged before')}. The flood-hazard map is as weak as the radar maps ({CI('rho hazard map')})."),
    P(f"The order is the same when we ask where most damaged homes are (Figure 2). The first fifth of areas by population holds {PC('found population')} of the damaged homes. The radar rule multiplied by population finds {pc(R('found radar')['mean'])}, which is {abs(100 * R('gain radar')['mean']):.0f} points less ({pts(-R('gain radar').high)} to {pts(-R('gain radar').low)}). The official map finds {pc(R('found official map')['mean'])}. Many flooded places do not appear on it at all, and they then share the bottom of the list. If those places are ordered by population instead, it finds {pc(TIES['mean']['by_people'])}. That is still {100 * TIES['mean']['less_than_people']:.0f} points less than population alone ({pts(TIES['low']['less_than_people'])} to {pts(TIES['high']['less_than_people'])}). Earlier damage finds {PC('found damaged before')}. The best possible list would find {pc(R('found best possible')['mean'])}."),
    ("fig", "paper/fig4.png", 14, "Share of damaged homes in the first fifth of areas on each list. Average over floods with 95% intervals."),
    H2("3.3 The radar cannot see most of the places where people live"),
    P(f"In these floods the exclusion mask covers {PC('blind')} of the ground in the area where the average person lives. In the average flood, {pc(R('homes in blind areas')['mean'])} of the damaged homes are in areas where the mask covers more than half of the ground. The more the mask covers, the weaker the official map (rank correlation {n2(corr)} across floods, Figure 3)."),
    P(f"This is only part of the explanation. In {nopen} floods, all in the United States, at least 20 areas have less than half of their ground covered by the mask. In those open areas the agreement of the official map is {CI('rho official map, open areas')}. That is better, and still weak. The picture changes only where the whole flood is in open country. In {NUM[int(clear.floods)]} floods the mask covers less than half of the ground where the average person lives, and there the official map reaches {n2(clear['mean'])} ({n2(clear.low)} to {n2(clear.high)})."),
    P(f"Table 1 shows the pattern in four steps. The map says nearly nothing where more than half of the ground is hidden, which is the case in {int(bands.us_brazil_size.iloc[2:].sum())} of {int(bands.us_brazil_size.sum())} floods in the United States and Brazil. It becomes useful where less than a quarter is hidden. The number of such floods is small, and three of them are in one place, the Lower Rio Grande Valley in Texas."),
    ("table", "Agreement of the official map with damaged homes, by how much of the ground is hidden from radar where the average person lives. Not planned in advance.", [["Ground hidden", "Floods, United States and Brazil", "Average agreement", "With Pakistan and Sudan", "Average agreement"]] + [[k[0].upper() + k[1:], str(int(r.us_brazil_size)), n2(r.us_brazil_mean), str(int(r.with_pakistan_sudan_size)), n2(r.with_pakistan_sudan_mean)] for k, r in bands.iterrows()]),
    ("fig", "paper/fig2.png", 12.5, "What the radar cannot see and how well the official map points to damage. Grey: floods in the United States and Brazil. Blue: four floods in Pakistan and Sudan."),
    H2("3.4 Where the map works"),
    P(f"We tested eight conditions that are known on the day a map is made. After correction for eight tests, one matters: maps do better where the areas are larger (+{T.loc['median size of the areas (log)'].effect_per_sd:.2f} for one standard deviation, corrected p = {T.loc['median size of the areas (log)'].p_holm:.2f}). Longer floods point the same way (+{T.loc['length of the flood'].effect_per_sd:.2f}, corrected p = {T.loc['length of the flood'].p_holm:.2f}). Days to the first image, tree cover, built-up share, flat land and tropical storms show no clear effect. In floods where more than 5% of the land was under new water, the official map reaches {n2(wet['mean'])} ({n2(wet.low)} to {n2(wet.high)}). A two-step rule fitted on the United States (more than 6.5% of land under new water, and flat land) did not predict where the map worked in other countries, and too few floods meet it to say more."),
    P(f"The Pakistani and Sudanese floods are different (Figures 1, 3 and 4). In Punjab in 2025 the official map reaches {n2(early['PK2025']['rho']['official'])}, better than our own rule ({n2(early['PK2025']['rho']['radar'])}). The first fifth of union councils on it holds {pc(im['pk_found'])} of the damaged houses. The mask covers {pc(im['pk_blind'])} of the ground where the average person lives, and {pc(im['pk_wet'])} of the land was under water. The map was also early. With images up to 6 September, two days before the first village was visited, it already agreed with the share of damaged houses at {n2(pe.loc['PK2025_until_0906'].agreement)}. In Sindh in 2022 the map reaches {n2(sd.loc['official map'].agreement)}, with a wide interval because there are only {len(sdd)} districts ({n2(sd.loc['official map'].low)} to {n2(sd.loc['official map'].high)}), and {n2(sd.loc['official map'].agreement_survey)} against the later survey. Elsewhere it is weaker: {n2(early['PK2024']['rho']['official'])} in the 2024 monsoon floods in Khyber Pakhtunkhwa and Balochistan, where it found the right districts and not the right councils, and {n2(early['SD2020']['rho']['official'])} in Sudan in 2020."),
    ("fig", "paper/fig3.png", 16, "Four floods. Top: share of land under water on the official map. Bottom: damaged homes per 1,000 people. Colours run from zero to the 95th percentile of each flood."),
    H2("3.5 How much of the world is hidden"),
    P(f"To see how common this problem is, we joined the exclusion masks of 36,706 Sentinel-1 images from 2021 into one world map and laid it over population (Figure 5). It covers {pc(W['people_covered'] / W['people'])} of the world's people. The average person lives where {pc(W['hidden_where_people_live'])} of the ground is hidden from radar. For people on land that a river floods about once in 100 years it is {pc(W['hidden_in_flood_zone'])}, because many flood plains are open fields. The differences between countries are large. On flood-prone land the hidden share is {FZ('PAK')} in Pakistan, {FZ('IND')} in India, {FZ('BGD')} in Bangladesh, {FZ('USA')} in the United States, {FZ('NGA')} in Nigeria and {FZ('BRA')} in Brazil. The mask is stable: in 25 places, images from summer 2026 gave the same answer for 99.7% of the ground. By this measure the Indus plain, where the maps worked, is one of the easiest places in the world for a radar flood map."),
    ("fig", "../radar-blind/out/world.png", 16, "Share of ground hidden from the Copernicus flood service around people's homes. Pale grey: few people or no image."),
    H2("3.6 One model and further checks"),
    P(f"On storms it has not seen, the model reaches {CI('rho model', UN)}. This is {n2(R(gm, UN)['mean'])} ({n2(R(gm, UN).low)} to {n2(R(gm, UN).high)}) more than earlier damage alone. It does not find more of the damaged homes than that list. It also stays at home: trained on Brazil and tested on the United States it reaches {M('rho model', 'trained on BRA, tested on USA')}, and trained on the United States and tested on Brazil {M('rho model', 'trained on USA, tested on BRA')}, about the same as earlier damage there. In Pakistan and Sudan it is worse than the radar maps."),
    P(f"The main result does not depend on how things are measured. The agreement of the simple rule stays between {n2(chk.loc[[i for i in chk.index if i.startswith('radar') and '5%' not in i]]['mean'].min())} and {n2(chk.loc[[i for i in chk.index if i.startswith('radar') and '5%' not in i]]['mean'].max())} if we use the share of homes from the census, leave out areas without damage, leave out small areas, or keep only the countryside. The plain average of two ranks, earlier damage and rain, reaches {n2(chk.loc['simple mix: average rank of earlier damage and rain']['mean'])}, close to the model."),
    P(f"Rice fields and wetlands can look like a flood. We therefore also took away the water that the official map shows in the same days of the one or two years before. This test was planned after the main results and written down before it was run. It makes no difference: on {int(NY['floods']['gain'])} floods the agreement changes by {n2(NY['mean']['gain']) if abs(NY['mean']['gain']) >= 0.005 else 'less than 0.01'} ({n2(NY['low']['gain'])} to {n2(NY['high']['gain'])}). In one of the Pakistani floods it makes the list much worse, because places with some water every year are also places with more damage."),
    H("4. Discussion"),
    P("**A blank map is not good news.** The areas with most damaged homes are often towns, and towns are where the radar is blind. The service says so in its own mask, but the mask is a separate layer that few users open. On the usual map, a town that flooded and a town that stayed dry look the same."),
    P(f"**Even where the radar can see, water and damage are different things.** Our results for open areas suggest three further reasons, which we cannot separate. A satellite passes every 6 to 12 days, and {pc((ev.days <= 3).mean())} of these floods lasted three days or less. Large flooded areas are often fields and wetlands without homes. And part of the damage comes from rain, sewers and small streams that never form open water. The large counts in Michigan and Illinois, for example, followed short storms over cities."),
    P("**The Indus plain shows the conditions under which a map earns its place.** The land is open and flat, the rivers spread over a tenth of it or more, and villages stand among the flooded fields. Damage and visible water then have the same pattern. Much of the humanitarian work with flood maps takes place in such landscapes, so our American and Brazilian results should not be read as a verdict on all of it. They do show that success in one place says little about another."),
    P("**Records beat images.** The most useful list in this study is a table of where homes were damaged before. It costs nothing to compute. It exists because two countries publish damage by small area after every disaster. We know of few others that do. For relief planning, collecting and opening such records may bring more than another flood map."),
    P("**For practice** we suggest three things. Show the exclusion mask on every flood map that goes to relief teams. Do not rank towns by the water seen from space. Start from population, rain and earlier damage, and use the map where the mask leaves out little of the ground where people live."),
    H2("Limits"),
    P("FEMA counts homes of people who applied and were inspected, and access to this help is uneven (Drakes et al., 2021). Brazilian counts are declared by municipalities. In both, damage from rain, sewers and landslides is mixed with flood damage, which lowers the agreement that any flood map could reach. We cannot say how high a perfect map would score. The earlier-damage list may partly reflect who applies for help, and not only who is flooded. The areas are large, and a map can be useful inside one of them. We tested free radar maps with one pair of satellites. Commercial radar with daily passes, optical images and maps drawn by experts may do better. The four floods in Pakistan and Sudan use different sources and definitions of damage, and their areas differ in size from union councils to districts."),
    H("5. Conclusion"),
    P(f"In {seen} floods in the United States and Brazil, free satellite flood maps said almost nothing about which places had the most damaged homes. The clearest cause that we found is that the radar is blind where most people live. In open farmland the same maps can be excellent. A flood map for relief should therefore always answer two questions: where was water seen, and where could it not have been seen?"),
    ("h1x", "Data and code"),
    P("The plan, code, results and an interactive page with every flood are at https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/flood-benchmark. The world map and a table for 49,349 districts are next to it, in the folder radar-blind. Damage records: OpenFEMA (Individuals and Households Program, version 2) and Atlas Digital de Desastres no Brasil (https://doi.org/10.5281/zenodo.23857290). Flood maps: Copernicus Sentinel-1 on Google Earth Engine and the GFM archive at EODC. This product uses the FEMA OpenFEMA API, but is not endorsed by FEMA."),
    ("h1x", "Use of AI"),
    P("An AI assistant (Claude, Anthropic) wrote the analysis code, ran it and drafted the text under the direction of the author, who is responsible for the content."),
]
REFS = {r["doi"]: r for r in json.loads(open("paper/refs_crossref.json").read().replace("Mctlormick", "McCormick"))}
REFS["10.1016/j.rse.2025.115108"] = dict(doi="10.1016/j.rse.2025.115108", authors=[["Wagner", "Wolfgang"], ["Bauer-Marschallinger", "Bernhard"], ["Roth", "Florian"], ["Raiger-Stachl", "Tobias"], ["Reimer", "Christoph"], ["McCormick", "Niall"], ["Matgen", "Patrick"], ["Chini", "Marco"], ["Li", "Yu"], ["Martinis", "Sandro"], ["Wieland", "Marc"], ["Kraft", "Franziska"], ["Festa", "Davide"], ["Hassaan", "Muhammed"], ["Tupas", "Mark Edwin"], ["Zhao", "Jie"], ["Seewald", "Michaela"], ["Riffler", "Michael"], ["Molini", "Luca"], ["Kidd", "Richard"], ["Briese", "Christian"], ["Salamon", "Peter"]], year=2026, title="The fully-automatic Sentinel-1 Global Flood Monitoring service: Scientific challenges and future directions", journal="Remote Sensing of Environment", vol="333", issue=None, page="115108")


def apa(r):
    names = [f"{f}, " + " ".join(p[0] + "." for p in re.split(r"[\s-]+", g or "") if p) for f, g in r["authors"]]
    if len(names) > 20:
        names = names[:19] + ["… " + names[-1]]
        who = ", ".join(names)
    else:
        who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + ", & " + names[-1]
    vol = f", *{r['vol']}*" + (f"({r['issue']})" if r["issue"] else "") if r["vol"] else ""
    return f"{who} ({r['year']}). {r['title'].replace('&quot;', '“', 1).replace('&quot;', '”')}. *{r['journal']}*{vol}" + (f", {r['page'].replace('-', '–')}" if r["page"] else "") + f". https://doi.org/{r['doi']}"


text = " ".join(b[1] if isinstance(b[1], str) else " ".join(b[1]) for b in BODY)
cited = [r for r in REFS.values() if re.search(rf"{re.escape(r['authors'][0][0])}(?: et al\.)?,? \(?{r['year']}", text)]
unused = [r["doi"] for r in REFS.values() if r not in cited]
for a, y in re.findall(r"([A-Z][A-Za-z-]+)(?: et al\.)?, (20\d\d)", text):
    assert any(r["authors"][0][0] == a and str(r["year"]) == y for r in cited), f"no reference for {a} {y}"

d = docx.Document()
s = d.sections[0]
s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(21), Cm(29.7), Cm(2.4), Cm(2.4), Cm(2.2), Cm(2.2)
st = d.styles["Normal"]
st.font.name, st.font.size = "Times New Roman", Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after, st.paragraph_format.line_spacing = Pt(6), 1.12


def runs(p, t):
    for part in re.split(r"(\*\*.+?\*\*|\*.+?\*)", t):
        if part.startswith("**"):
            p.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and len(part) > 1:
            p.add_run(part[1:-1]).italic = True
        elif part:
            p.add_run(part)
    return p


def head(t, lvl):
    p = d.add_heading(t, lvl)
    for r in p.runs:
        r.font.name, r.font.size, r.font.color.rgb = "Times New Roman", Pt(14 if lvl == 1 else 12), RGBColor(0, 0, 0)
        r._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        r._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(12 if lvl == 1 else 8), Pt(4)


p = d.add_paragraph()
r = p.add_run(TITLE)
r.bold, r.font.size = True, Pt(18)
p.paragraph_format.space_after = Pt(6)
d.add_paragraph("Syed Hasnain Akber, Karachi School of Business and Leadership, Karachi, Pakistan")
head("Abstract", 1)
runs(d.add_paragraph(), ABSTRACT)
fig = 0
for b in BODY:
    if b[0] == "p":
        runs(d.add_paragraph(), b[1])
    elif b[0] in ("h1", "h1x"):
        head(b[1], 1)
    elif b[0] == "h2":
        head(b[1], 2)
    elif b[0] == "ol":
        for i, t in enumerate(b[1], 1):
            q = d.add_paragraph(f"{i}. {t}")
            q.paragraph_format.left_indent, q.paragraph_format.first_line_indent, q.paragraph_format.space_after = Cm(1), Cm(-0.5), Pt(2)
    elif b[0] == "table":
        c = d.add_paragraph()
        c.add_run("Table 1. ").bold = True
        c.add_run(b[1])
        c.paragraph_format.keep_with_next, c.paragraph_format.space_after = True, Pt(3)
        t = d.add_table(len(b[2]), len(b[2][0]))
        t.style = "Table Grid"
        for i, r in enumerate(b[2]):
            for j, v in enumerate(r):
                q = t.cell(i, j).paragraphs[0]
                q.paragraph_format.space_after = Pt(1)
                x = q.add_run(v)
                x.bold = i == 0
                if j:
                    q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for q in [c, *(p for row in t.rows for cell in row.cells for p in cell.paragraphs)]:
            for x in q.runs:
                x.font.size = Pt(9.5)
        d.add_paragraph().paragraph_format.space_after = Pt(4)
    elif b[0] == "fig":
        fig += 1
        q = d.add_paragraph()
        q.alignment, q.paragraph_format.keep_with_next, q.paragraph_format.space_after = WD_ALIGN_PARAGRAPH.CENTER, True, Pt(2)
        pic = q.add_run().add_picture(b[1], width=Cm(b[2]))
        pic._inline.docPr.set("descr", b[3])
        c = d.add_paragraph()
        c.add_run(f"Figure {fig}. ").bold = True
        c.add_run(b[3])
        for r in c.runs:
            r.font.size = Pt(9.5)
head("References", 1)
for r in sorted(cited, key=lambda r: r["authors"][0][0]):
    q = runs(d.add_paragraph(), apa(r))
    q.paragraph_format.left_indent, q.paragraph_format.first_line_indent, q.paragraph_format.space_after = Cm(0.9), Cm(-0.9), Pt(3)
    for x in q.runs:
        x.font.size = Pt(10)
foot = s.footer.paragraphs[0]
foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
for k, t in (("begin", None), (None, "PAGE"), ("end", None)):
    r = foot.add_run()
    e = OxmlElement("w:fldChar" if k else "w:instrText")
    if k:
        e.set(qn("w:fldCharType"), k)
    else:
        e.text = t
    r._element.append(e)
d.core_properties.title, d.core_properties.author = TITLE, "Syed Hasnain Akber"
d.save("paper/paper.docx")
bad = [w for w in ("—", ";", "leverage", "robust", "delve", "landscape ") if w in ABSTRACT + text]
print("words", len(text.split()), "abstract", len(ABSTRACT.split()), "references", len(cited), "not cited", unused, "style flags", bad)
