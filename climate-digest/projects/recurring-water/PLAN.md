# Plan, written on 27 December 2026 before the results were computed

Before writing this I had seen: the layer's colour key, and class counts for one box near Gujranwala on five single days.

**Question.** In December 2025 NASA added a class "recurring flood" to its daily flood maps. It marks water that has come back in about a third of the
years 2003 to 2024, month by month. Does it recognise Pakistan's rice fields, which farmers fill with water every July?

**Data.** NASA's daily maps for June to October 2026 (first monsoon with the new class): MODIS and VIIRS, 2-day window, cells of about 250 m.
Our own count from `../paddy-water`: in how many of the 16 years 2010 to 2025 was the cell wet in the same month (MOD09A1, water index above 0). Cropland only (MCD12Q1).

**Tests.**
1. *Usual water* = cropland wet in the same month in at least a third of the 16 years, by our count. How much of it does NASA mark at all in 2026, on any day of the month? How much of the marked part is "recurring", how much is "flood"?
2. *Rare water* = wet in the same month in at most a fifth of the years. Of what NASA marks there, how much is "flood"? (It should be nearly all.)
3. Per district: the share of NASA's marked cropland that is labelled "recurring".

A cell-month counts as "flood" if any day says flood, otherwise as "recurring" if any day says recurring.

**What would change our minds.** If at least 80% of marked usual water is "recurring", the class works for rice, and nobody needs our mask. If less than half, a mask is still needed.
