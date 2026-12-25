# EO4Agri 2027 (ESA-ESRIN, Frascati, 26–29 Apr 2027): second abstract

**Status:** 📤 ready for you to review and submit. **Deadline 15 Jan 2027** (official page, checked 25 Dec 2026; no time zone
given). No fee, no travel support. The home page states no word limit: check it in the form. I found no rule on AI text on
the page. Check the form for that too.
Every number comes from `projects/chirps-switch/README.md`.

This one fits the topics "drought", "early warning" and "index insurance" better than the first abstract, and it is timely:
version 2 of the rainfall record ends this month. Send this one first if the form takes only one.

**Title:** Reset before you switch: moving drought triggers from CHIRPS version 2 to version 3 in Pakistan

**Abstract:**

Many drought warning systems and index insurance contracts use CHIRPS satellite rainfall. Version 2 ends with the data for
December 2026, so its users must move to version 3. We tested what this change means for the 126 districts of Pakistan, with
both CHIRPS versions, the ERA5-Land reanalysis and rain gauges, for 1981 to 2025.

We found two problems. First, before July 1998 version 3 shows storms over Pakistan that did not happen. In 35 of 210 months,
at least 5,000 km² had heavy rain that neither version 2 nor ERA5-Land shows. Since then it is 3 of 330 months. In the ten
worst months the gauges recorded 27 mm on average. Version 2 gives 25 mm and version 3 gives 47 mm. The timing fits the gap in
satellite coverage over the Indian Ocean before 1998. Second, thresholds do not carry over. We set a trigger at the driest
fifth of seasons in version 2 (1999 to 2025) and fed it with version 3 rain. It fired 7.0 times instead of 5 in the monsoon
season and 8.7 times instead of 5 in winter.

From 1999 on, version 3 is a fair basis for monsoon triggers. It lies closer to ERA5-Land than version 2 does in 85 of 126
districts. Two limits apply. We chose the clean period after we had found the false storms, and ERA5-Land is a model, not the
truth.

We recommend three steps: start the reference period in 1999, compute every threshold again on version 3, and never mix the
two versions in one series. A short open script repeats the test for any country. The satellite
gap was centred on 70°E and was wider than Pakistan, so users in other parts of South and Central Asia should run it too.

## Before submitting
- Run `starter/2026-12-25_chirps_switch.py` once yourself and read the README, so that you can answer questions.
- "We" means you and the tools you used. If the form asks about AI help, say that the code and the text were made with it.
