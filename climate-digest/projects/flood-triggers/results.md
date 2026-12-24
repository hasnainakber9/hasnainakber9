# Which number should trigger a flood payout in Pakistan? Results

24 December 2026. Rules: `PLAN.md`. The plan, the triggers and the test code were committed (49e37a9) before the loss table was opened.
One edit after that: matching the table's field and province names, adding the former tribal areas to Khyber Pakhtunkhwa and keeping official figures only, as the plan says.

## Main result: houses damaged, four provinces, 61 province-years
| Trigger | Damage covered, share of the best possible (90% range) | Right payouts | Verdict by the pre-set rule |
|---|---|---|---|
| **Satellite water** | **94%** (75 to 99) | 75% | **useful** |
| Mix of the three | 93% (72 to 98) | 81% | useful |
| River runoff | 65% (42 to 91) | 60% | unclear |
| Heavy rain | 56% (43 to 88) | 40% | unclear |
| Paying in random years | 26% | | |

- Water covers 38 points more than rain (90% range 1 to 48) and 29 more than runoff (1 to 44). The range only just clears zero.
- Second measure, people affected (27 province-years, no figures after 2022): all four pass by the rule, with water at 98%. The sample is too small and too full of giant floods to separate them.
- Setting the line without the year being tested: water paid 14 times, 3 needless (Khyber Pakhtunkhwa 2024 and 2025, Punjab 2023) and 3 bad years missed (Punjab 2014, Khyber Pakhtunkhwa 2012 and 2015). Rain: 8 needless, 8 missed. Runoff: 5 and 5.

## Checks made after seeing the result
| Damage covered | Water | Rain | Runoff | Random |
|---|---|---|---|---|
| Without 2010 and 2022 | 81% | 61% | 60% | 29% |
| Without 2010, 2011, 2022, 2025 | 60% | 41% | 67% | 27% |
| Without weak loss figures | 96% | 74% | 78% | 27% |
| Gilgit-Baltistan and Azad Kashmir | 49% | 63% | 69% | 32% |

- **When it knows:** water seen up to 28 August covers 65%, to 14 September 73%, to 30 September 94%, the same as to 31 October.
- **Other satellites:** Terra stopped on 1 December 2026. Aqua covers 95% on the same years and agrees with Terra on 18 of 24 payout years. VIIRS covers 90%, but it sees 3 to 10 times more water with this rule, and agrees on only 9 of 16. It needs its own rule before anyone uses it.

## Limits
- 13 to 18 years per province. The giant floods of 2010 and 2022 carry much of the result.
- Provinces are big. A real policy works by district, where every trigger will do worse.
- "Unusual water" is defined with all years, including later ones. A live policy has only the past.
- Loss figures: 2009 columns could not be fully verified. For Balochistan 2012 the source prints the same number for partly and fully damaged houses. 2015 covers only Chitral for Khyber Pakhtunkhwa. Sources and notes: `data/losses/`.
- People are counted where they lived in 2020, for every year.
