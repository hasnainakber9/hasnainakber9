# Spatial AI Challenge 2027: checklist

Source: https://i-guide.io/spatial-ai-challenge-2027/ (read 7 Dec 2026)

## Dates
| Date | What |
|---|---|
| 15 Jan 2027, 11:59 pm US Central | Abstract due (form) |
| 16 Feb 2027 | Kickoff meetings and compute allocations |
| 1 Mar 2027 | Custom software requests due |
| 31 Mar 2027 | Runnability check: notebook dry run on the Platform |
| 15 Apr 2027 | First version due |
| 30 Apr 2027 | Feedback on first versions |
| 31 May 2027 | Final version due |
| 30 Jun 2027 | Winners announced |

**Update, 11 Dec 2026:** the FAQ (https://i-guide.io/spatial-ai-challenge-2027/spatial-ai-challenge-2027-faq/) gives the abstract deadline as 15 Jan 2027, 11:59 pm US Central (10:59 on 16 Jan in Pakistan), and notification on 1 Feb 2027. The "1 Jan" acceptance date came from the page's events widget and looks wrong, so there is no need to submit before 1 January. Open worldwide, independent entrants allowed, no fee, no team-size limit; prizes are certificates and publicity. Fit 4.

## What is judged
| Criterion | Weight |
|---|---|
| Jupyter notebook: quality and clarity | 25% |
| Jupyter notebook: runnability on the I-GUIDE Platform | 15% |
| AI-ready data | 15% |
| FAIR data and responsible, open science practice | 15% |
| Problem formulation | 10% |
| Methodological storytelling with innovation and creativity | 10% |
| Impact and applicability | 10% |

## Constraints
- GPUs come through NSF ACCESS and are only for participants at U.S. institutions. This entry is CPU only.
- The notebook must run top to bottom on the Platform, live in a public GitHub repository and be registered as a
  Notebook knowledge element. The dataset must be registered as a Dataset knowledge element with a README, a licence
  and, for new data, a DOI.
- The full Submission Guide is shared only with accepted teams.

## To do before 15 Jan
- [ ] Author reads and edits `abstract.md`, then submits the form (name, email, position, team name).
- [ ] Create an I-GUIDE Platform account (https://platform.i-guide.io) to confirm the default CPU and storage limits.

## To build if accepted
- [ ] Freeze the atlas tables as Parquet with a data dictionary and per-layer provenance; check each source licence
      allows redistribution of derived district totals (LandScan and DHS terms need a careful read).
- [ ] Deposit on Zenodo for a DOI; register the Dataset knowledge element.
- [ ] Join DHS regions to units; build the model table.
- [ ] Baselines (national figure, neighbour mean), gradient boosting, country-blocked cross-validation, conformal intervals.
- [ ] Notebook: story, maps, failure cases, runtime under the Platform limits; dry run by 31 Mar.
