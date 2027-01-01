# Three letters, ready to send

Nobody has sent these. Read them, change what you like, add your name and contact details, and send them yourself.

## 1. UN OCHA, Centre for Humanitarian Data (Mauritania drought plan)

Send through the [contact page](https://centre.humdata.org/contact-us/).

**Subject: Mauritania drought trigger: the observed-rain limits on CHIRPS version 3**

Hello,

The Mauritania framework is valid for 2026 and 2027. Its second window compares CHIRPS rain with five limits in millimetres.
CHIRPS version 2 ends with the data for December 2026, so the 2027 season will need version 3 or another source.

I replayed the five limits on both versions. On version 2 I get the same years as your table: 2002, 2011, 2014, 2017 and 2019.
On version 3 the same limits also fire in 2007 and 2021. That is seven years in 25 instead of five. In 2026 version 3 falls
below a limit on 20 July, one month before version 2.

With limits of the same rank on version 3, the plan would fire in six of the 25 years (the same five and 2021). The limits
would be about 5.2, 13.2, 23.4, 34.4 and 39.7 mm. To get exactly five years, the limit for 31 July would have to be lower.

The code, the yearly totals and the tests are public:
https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/trigger-switch

Have you already planned a reset? If it helps, I can run the same check for your other frameworks that use CHIRPS.

[your name and contact details]

## 2. World Bank and Government of Malawi (scalable social cash transfer)

Send to the contact person of the programme, or through the [World Bank contact page](https://www.worldbank.org/ext/en/contacts).

**Subject: Malawi scalable cash transfer: the full season index on CHIRPS version 3**

Hello,

The handbook of November 2024 uses CHIRPS-final data for the full season drought index. It does not name the version. The
averages in Annex C fit version 2 for 1992 to 2021 (2.5% off on average; the best fit of version 3 is 7.5% off). Version 2
ends with the data for December 2026. That is in the middle of the present season, which runs to 10 April 2027.

I replayed the index for the eight districts and 45 seasons. With the limits and averages of the handbook, version 2 pays 54
times and version 3 pays 66 times. The largest change is in Nsanje: ten times instead of five. If the averages are also taken
from version 3, it pays 79 times. So new averages alone do not solve it. The limits need a new look too.

In the drought of 2023/24, Blantyre, Thyolo, Chiradzulu and Nsanje stay one to five points above their limit on version 2. On
version 3 they are well below it.

My district averages are close to yours, not equal, so single seasons near a limit can differ. The code, the yearly values and
the tests are public:
https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/trigger-switch

How will the index be computed from January to April 2027? If it helps, I can send the new limits that keep the present number
of payouts in each district.

[your name and contact details]

## 3. Tearfund and Global Parametrics (payouts for Pakistan, Nepal, Malawi and Ethiopia)

Added on 1 January 2027. Tearfund holds an insurance that pays when a satellite index crosses a line. In the last two years it
paid about $950,000 in all ([Artemis](https://www.artemis.bm/news/tearfund-and-global-parametrics-expand-drought-insurance-to-mozambique-and-zimbabwe/)).
Cover for **too much rain** is planned in Pakistan, Nepal, Malawi and Ethiopia, paid in part by the InsuResilience Solutions Fund
([ISF, 19 May 2026](https://insuresilience-solutions-fund.org/2026/05/19/scaling-up-humanitarian-anticipatory-financing/)).
Send it to Tearfund's Pakistan office or its disaster risk financing team, with a copy to the ISF team.
This is the first organisation we found that could really pay for this work.

**Subject: Excess rainfall cover in Pakistan: rain alone misses much of the flood damage**

Hello,

I read that you plan to add excess rainfall cover in Pakistan. I have tested triggers for that country and would like to share
the result before the product is fixed.

I compared three indices with the official number of damaged houses, by province, from 2008 to 2025. An index of heavy rain
covers 56% of the damage that a perfect trigger would cover. River runoff covers 65%. Water seen by satellite covers 94%. One
likely reason: part of the water comes from rain that fell upstream. My test is by province, not for your
districts, and two large floods (2010 and 2022) weigh heavily in it.

A second point, for all your countries: if an index uses CHIRPS rain, version 2 ends with the data for December 2026. A limit set
on version 2 does not keep its meaning on version 3. I checked 5,329 districts in 71 countries. Do your indices use CHIRPS?

The code and the tests are public:
https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/flood-triggers
https://github.com/hasnainakber9/hasnainakber9/tree/main/climate-digest/projects/trigger-switch

I live in Karachi and work in monitoring and evaluation. I could run the same test for your pilot districts, with your own
payout rules. May I send you a one-page example for one district?

[your name and contact details]
