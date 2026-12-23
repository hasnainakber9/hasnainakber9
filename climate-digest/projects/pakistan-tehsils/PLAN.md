# Pakistan by tehsil, before the 2027 monsoon: plan

Written 23 December 2026, 05:15 UTC, before any of the yearly water maps were computed.

**The question a provincial office has in May:** in which tehsils will the satellite map tell us where the water is, and where do we need people on the ground or on the phone from the first day?

**What is made for each tehsil** (UN boundaries, December 2026):

1. people, and people on land that a river floods about once in 100 years (Joint Research Centre)
2. share of the ground near people that is hidden from the flood radar (from `../radar-blind`)
3. in how many monsoons, 2017 to 2026, the official Copernicus map showed flood water, and on how much of the ground (July to September, every image, a cell counts as wet if any image shows flood)

**The advice is a fixed rule, not a score:**

- *Use the map:* less than 30% hidden where people live near the river
- *Use the map with care:* 30 to 60%
- *Send people:* 60% or more. A blank map says nothing there.

**The test.** Would a list made before the season have found the places that were damaged? History is cut off before each flood, so nothing from the flood itself is used.

- Punjab 2025: councils with their count of damaged houses, history 2017 to 2024
- Sindh 2022: districts with their count of damaged houses, history 2017 to 2021 (only about 24 areas, so weak)

Measure: rank agreement (Spearman) between the list and damaged homes per person, with a 95% interval by resampling. Lists: share of ground flooded in an average past monsoon, number of past monsoons with water on more than 2% of the ground, people on flood-prone land per person.
**0.4 or more: worth using in May. Below 0.2: not worth using.** The result goes on the page, whatever it is.

**What would mislead.** Punjab 2025 was the largest flood in decades, and places can be hit that were dry for years. Water on rice fields can look like flood. The radar did not take the same number of pictures every year, so years with fewer than 5 images are marked.
