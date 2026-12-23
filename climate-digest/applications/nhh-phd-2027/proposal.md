# Where to look next: assessment decisions after floods when the first information is incomplete

Syed Hasnain Akber

## 1. Motivation

After a flood, somebody has to decide which places a few teams visit first. The decision is made with little information and under time pressure, and aid, compensation and insurance payments follow from it. In Punjab, Pakistan, field teams of the International Organization for Migration needed almost eight weeks in 2025 to assess 6,528 villages. The order of these visits decided how long a family with a destroyed house waited to be seen.

Two sources of information arrive before any visit: maps from satellites, and the population of each place. Both have a problem that is easy to overlook. A satellite map shows no flood in two different cases, when the ground is dry and when the sensor cannot see the ground. In built-up areas, forests and mountains the second case is common. In an open project this year I measured it for 49,349 districts in 218 countries and territories. The average person lives where 64% of the nearby ground is hidden from the radar used by the Copernicus flood service. The information is therefore missing, and it is missing in the places where many people live.

A second source comes later, from the visits themselves. Each visit reveals the damage in one place and, because damage is similar among neighbours, something about other places. A good plan uses each visit twice: to help the people there, and to choose the next place better.

This is a problem of sequential decisions under uncertainty, in which the decision maker chooses what will be learned. Management science has strong tools for it, but the humanitarian literature has mostly used them with a fixed picture of the uncertainty. This proposal brings the two together and tests the result on real floods.

## 2. What is known and what is missing

**Assessment routing.** A line of work in operations research plans the visits of assessment teams. Huang, Smilowitz and Balcik (2013) approximate the routing of assessments in continuous space. Balcik (2017) selects sites so that different community groups are covered, and Balcik and Yanıkoğlu (2020) add uncertain travel times in a robust model. Hakimifar et al. (2021) test simple planning rules in simulation, and Pamukçu, Çelik and Balcik (2025) balance the number of sites against the accuracy at each site. These models treat travel with care. The value of visiting a site is an input, and it does not change when the first reports come in. The closest exception is Adsanver, Çoban and Balcik (2024). They plan drone flights in several stages and predict the damage in areas not yet scanned from the areas already seen, in a scenario for an earthquake in Istanbul. Çelik, Ergün and Keskinocak (2015) solve a related problem, the clearing of roads when the amount of debris becomes known only during the work.

**Learning while deciding.** Another line asks which measurement to take next. The knowledge gradient of Frazier, Powell and Dayanik (2008) values a measurement by the better decision that it allows. Golovin and Krause (2011) show when a greedy adaptive policy is close to the best one. In stochastic and robust programming, Goel and Grossmann (2006) and Vayanos, Georghiou and Han (2025) study problems in which the decision determines what is revealed and when. Few of these ideas have been tested with disaster data.

**Updating damage estimates.** Earthquake engineering has gone furthest here. Bodenmann, Reuland and Stojadinović (2023) combine a risk model with incoming building inspections in a Gaussian process and reduce the number of inspections needed for a reliable regional estimate. Xu et al. (2026) go one step further and let the uncertainty of a similar model steer a drone, on synthetic and simulated damage. Floods are harder in one respect, because they have no equivalent of the ground-shaking model that gives earthquake engineers a good first estimate.

**Missing information.** Statistics distinguishes data that are missing at random from data that are missing for a reason (Rubin, 1976). Satellite blindness belongs to the second kind. Its cause, however, is known and mapped, which is unusual and useful. Assessment data have a similar problem later on: only visited places have a known outcome, and places are visited because someone expected damage. Lakkaraju et al. (2017) call this the selective labels problem.

**The gap.** The idea of assessing in stages is therefore not new. Its value has been shown in simulated earthquakes and synthetic cases, with one scenario or a few. Three things are missing. No study that I found tests such policies on the recorded damage of many real events, so nobody knows when they pay and when they fail. None uses a first map that is blind in known places. And the policies are built for drones, which scan everything they fly over, while a survey team can visit a few places a day and brings back counts.

## 3. Research questions

1. How much is it worth to plan assessment visits in steps, and when is a single plan made at the start good enough?
2. How should a planner treat a place about which the map says nothing, compared with a place that the map shows as dry?
3. How do travel costs, late reports and errors in reports change the answer to the first question?
4. Can the same framework support an insurer that decides where to send loss adjusters after a storm or flood?

## 4. Preliminary evidence

I have tested the first question in a simple form, with a plan written before the results. The data are official counts of damaged homes in 122 floods in the United States and Brazil. A team visits 20% of the areas, travel is ignored, and the score is the share of all damaged homes in the visited areas.

| Policy | Share of damaged homes found |
|---|---|
| Largest places first | 47% |
| One list from a model trained on other storms, all signals | 53% |
| The same model, updated once after the first 5% of areas | 57% |
| The same model, updated in ten rounds | 62% |
| Population and location only, updated in ten rounds | 59% |
| Perfect knowledge | 84% |

The updated policies carry the difference between observed and expected damage over to nearby places with a Gaussian process. The typical reach is about 30 km. When the locations are shuffled within each flood, the gain disappears.

With the settings from the United States and Brazil, the simple version was then applied to floods it had not seen. For 5,672 villages in Punjab in 2025 it found 67% of damaged houses, against 52% for the largest villages first. For localities in Sudan in 2020 it gave no gain, because the areas are very large.

These figures ignore travel. In a second test every plan received the same number of working hours, with driving in straight lines. The learning policy then found 53.5% of the damaged homes and a short tour of the largest places 46.8% (difference 6.7 points, 3.4 to 10.2). With late and inaccurate reports the difference was 3.2 points (0.3 to 5.9), and in the councils of Punjab it was gone. The policy in this test looks only one step ahead, which leaves much room for better planning.

Three observations shape the proposal. First, updating is worth more than the initial map in these floods: satellite signals added 0.5 points once reports came in (95% interval −1.7 to 2.7). Second, visiting a few places mainly to learn paid off slightly (1.7 points, 0.6 to 2.9). Third, the size of the gain varies a great deal between countries, and I do not yet know why.

## 5. Research plan

**Paper 1: The value of planning in steps.** I will formulate the choice of sites as a sequential decision problem with correlated outcomes and a budget of visits. The state is the current estimate of damage in every place, and an action is a set of places for the next round. The first aim is to characterise the value of a round: how it depends on the spatial reach of damage, the noise within a place, the share of the budget already spent and the quality of the prior. The second aim is empirical. The 122 floods, and the four floods in Pakistan and Sudan, allow a direct test of whether these quantities, estimated early in a flood, predict where updating pays. This should give planners a simple rule for when to stop and plan again.

**Paper 2: Decisions with a blind sensor.** Here the prior itself is partly missing. I will model the satellite observation with a known visibility map, so that "dry" and "hidden" enter the estimate differently, and compare three treatments: hidden read as dry (common practice), hidden filled in from other signals, and a robust treatment that protects against a large flood in the hidden area. The robust version can be written as a two-stage problem with decision-dependent information discovery in the sense of Vayanos et al. (2025). The Indus plain, where little ground is hidden, and the cities and mountains, where most of it is, form a natural contrast. I have already read the official flood maps and their visibility masks for all these events.

**Paper 3: Routes, delays and errors.** The third paper adds what the first two leave out. Teams travel on a road network that may be damaged, reports arrive days later, and counts contain errors. The problem becomes an orienteering problem with several teams, in which the profits are uncertain, correlated and revealed along the way. Exact solutions will only be possible for small cases. I plan to develop a rolling-horizon heuristic with a stochastic programme of limited size in each step, and to measure its distance from the exact solution on small instances and from simple rules on real ones. Open road data and the real dates of the village visits in Punjab make a realistic case study possible.

**Extension: loss adjusters.** After a cloudburst, an insurer faces the same problem with better data. It knows its customers, claims arrive as a stream, and adjusters are scarce. Otneim et al. (2026) show that rain forecasts help to predict surges in water-damage claims in Bergen and Oslo and turn the forecast into a cost-loss decision. A natural next step is the decision that follows: which claims or districts to inspect first, given what the first inspections show. If data can be shared through the department's work with the insurance sector, this would become part of Paper 1 or a separate study.

## 6. Data and methods

The empirical basis exists and is open. It consists of 137 floods with 20,253 area records from the Federal Emergency Management Agency of the United States and the Brazilian disaster atlas, joined with satellite, rainfall, terrain and population data, and of village assessments from Pakistan and district counts from Sudan. Code, plans and results are public.

The methods are Gaussian process models for the spatial estimate, Bayesian sequential decision theory for the value of a visit, stochastic and robust programming for the plans, and heuristics for the routes. Every comparison will follow the practice I used so far. The plan is written and dated before the results, storms and not single areas are resampled for the intervals, and settings are chosen on other storms.

There are limits that I want to state early. Damage records count people who applied for help or were assessed, so they are not a perfect truth. In the United States access to this help is uneven. A policy that is trained to find recorded damage can overlook people who are poorly recorded. For this reason I will report who is found, and not only how many homes, and I will include the coverage of remote and small places as a second objective, in line with Balcik (2017).

## 7. Fit and timeline

The topic lies between two strengths of the department: optimisation under uncertainty in the shipping, logistics and operations management group, and the statistical modelling of climate risk in the asset management and risk analysis group, which takes part in the research centre Climate Futures. The planned contribution to practice is a set of simple rules and an open tool. A first version, which runs offline and proposes the next places from reported damage, already exists.

| Period | Work |
|---|---|
| Year 1 (from August 2027) | Course work in optimisation, probability and statistical inference, microeconomics and scientific methods. Formal model for Paper 1 |
| Year 2 | Remaining electives in operations research and statistics. Paper 1 submitted. Visibility model for Paper 2 |
| Year 3 | Paper 2 submitted. Research stay with a group in humanitarian operations. Routing model and case study for Paper 3 |
| Year 4 | Paper 3 and the insurance extension. Thesis |

My background is in business analytics, panel econometrics, and monitoring and evaluation of field programmes. Integer and stochastic programming at research level are new to me, and the course programme of the first year is one reason why I am applying to this specialisation.

## References

Adsanver, B., Çoban, E., & Balcik, B. (2024). A predictive multistage postdisaster damage assessment framework for drone routing. *International Transactions in Operational Research*, 32(2), 626–668. https://doi.org/10.1111/itor.13429

Balcik, B. (2017). Site selection and vehicle routing for post-disaster rapid needs assessment. *Transportation Research Part E*, 101, 30–58. https://doi.org/10.1016/j.tre.2017.01.002

Balcik, B., & Yanıkoğlu, İ. (2020). A robust optimization approach for humanitarian needs assessment planning under travel time uncertainty. *European Journal of Operational Research*, 282(1), 40–57. https://doi.org/10.1016/j.ejor.2019.09.008

Bodenmann, L., Reuland, Y., & Stojadinović, B. (2023). Dynamic post-earthquake updating of regional damage estimates using Gaussian Processes. *Reliability Engineering & System Safety*, 234, 109201. https://doi.org/10.1016/j.ress.2023.109201

Çelik, M., Ergün, Ö., & Keskinocak, P. (2015). The post-disaster debris clearance problem under incomplete information. *Operations Research*, 63(1), 65–85. https://doi.org/10.1287/opre.2014.1342

Frazier, P. I., Powell, W. B., & Dayanik, S. (2008). A knowledge-gradient policy for sequential information collection. *SIAM Journal on Control and Optimization*, 47(5), 2410–2439. https://doi.org/10.1137/070693424

Goel, V., & Grossmann, I. E. (2006). A class of stochastic programs with decision dependent uncertainty. *Mathematical Programming*, 108(2–3), 355–394. https://doi.org/10.1007/s10107-006-0715-7

Golovin, D., & Krause, A. (2011). Adaptive submodularity: Theory and applications in active learning and stochastic optimization. *Journal of Artificial Intelligence Research*. https://doi.org/10.48550/arXiv.1003.3967

Hakimifar, M., Balcik, B., Fikar, C., Hemmelmayr, V., & Wakolbinger, T. (2021). Evaluation of field visit planning heuristics during rapid needs assessment in an uncertain post-disaster environment. *Annals of Operations Research*, 319(1), 517–558. https://doi.org/10.1007/s10479-021-04274-y

Huang, M., Smilowitz, K. R., & Balcik, B. (2013). A continuous approximation approach for assessment routing in disaster relief. *Transportation Research Part B*, 50, 20–41. https://doi.org/10.1016/j.trb.2013.01.005

Lakkaraju, H., Kleinberg, J., Leskovec, J., Ludwig, J., & Mullainathan, S. (2017). The selective labels problem: Evaluating algorithmic predictions in the presence of unobservables. *Proceedings of KDD 2017*, 275–284. https://doi.org/10.1145/3097983.3098066

Otneim, H., Dunn-Sigouin, E., Hølleland, S. N., Gorji, M., & Berentsen, G. D. (2026). Short-term management of water-damage claim risk using ensemble precipitation forecasts. *EGUsphere* (preprint). https://doi.org/10.5194/egusphere-2026-1169

Pamukçu, D., Çelik, M., & Balcik, B. (2025). Integrating logistics planning and population sampling decisions for humanitarian needs assessment. *Socio-Economic Planning Sciences*, 99, 102204. https://doi.org/10.1016/j.seps.2025.102204

Rubin, D. B. (1976). Inference and missing data. *Biometrika*, 63(3), 581–592. https://doi.org/10.1093/biomet/63.3.581

Vayanos, P., Georghiou, A., & Han, Y. (2025). Robust optimization with decision-dependent information discovery. *Management Science*, 72(2), 1509–1528. https://doi.org/10.1287/mnsc.2021.00160

Xu, B., Reisi Gahrooei, M., Ilbeigi, M., & Yan, H. (2026). Adaptive sampling for automated post-disaster rapid damage assessment via level-set cost-aware Bayesian optimization. *Society for Industrial and Applied Mathematics*, 772–782. https://doi.org/10.1137/1.9781611979329.50
