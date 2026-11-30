# Study: who wins Morpho liquidations on Base after Denim

The code and data behind [BRIEF.md](../BRIEF.md). Window: 2026-11-13 08:32 UTC to
2026-11-18 (5.5 days), Base, Morpho Blue. All reads are public: the Morpho GraphQL API
and the public Base RPC. No keys.

## Reproduce the headline findings

From `morpho-liquidator/study`:

```bash
gunzip -k data/*.gz
```

```bash
python3 scripts/findings.py
```

Expected output:

```text
liquidations in tracked markets: 3824; all markets (prize rows): 3849
1. repaid USD routed through Atlas: 98.4%
2. top four liquidator contracts:   95.4%
3. eligible non-SVR races settled in the oracle update block: 130 of 132
4. median winner fee / bonus on those 132 races: 67%
5. eligible "unknown"-oracle liquidations routed through Atlas: 121 of 124
```

## Data (`data/`)

| File | Contents |
|---|---|
| `liquidations_window.json.gz` | Morpho API liquidation records for the 46 tracked markets (3,824 rows) |
| `liquidation_tx_to.json.gz` | Each liquidation transaction's `to` address (Atlas or not), from Base RPC |
| `prize-a.json.gz`, `prize-a-summary.json` | Method A: bonus by Morpho's formula, oracle flag per market, all 3,849 rows |
| `prize-b.json.gz` | Method B: seized value minus repaid value at current prices |
| `race_rows.json.gz` | Block distance between each liquidation and its triggering oracle update |
| `receipts.json.gz` | Winning transactions' gas and L1 data fees |
| `rev_none_26w.json.gz` | 26 weeks of liquidations on the eligible non-SVR markets |
| `market_flags.json`, `rev_elig_tx.json` | Oracle classification per market; eligible transactions |

## Scripts (`scripts/`)

These are the scripts as they were run for the study, with paths changed to this folder.
Run them from `morpho-liquidator/study` (TypeScript with the repo's `tsx`, Python 3).
The fetch scripts call the live API and RPC, so rerunning them today returns different
data; the analysis scripts work on the committed files.

| Step | Scripts |
|---|---|
| Fetch | `fetch_liqs.py`, `liquidators.ts`, `b-fetch.mts`, `b-hidden.mts`, `b-recover.mts`, `receipts.py` |
| Method A (protocol formula) | `prize-a.ts` |
| Method B (market value) | `b-analyze.mts` |
| Atlas routing | `atlas_share.ts`, `atlas_params.mts`, `rev6.py` |
| Same-block races | `race.mts`, `join.py`, `analyze.py`, `blockpeek.py` |
| Fees, 26-week history | `rev1.py` to `rev5.py` |
| SVR fallback cutoff | `cutoff.mts`, `probe_cutoff.ts` |
| Summary of all five findings | `findings.py` |

## Notes

- **Prices.** USD values use API prices at analysis time, not at each liquidation, so
  ratios are more reliable than dollar totals. Fees are valued at ETH = $1,759.
- **API paging.** The Morpho API's `skip` paging silently returned 3,824 of 3,849 rows.
  Method A fetched by time slice and Method B recovered the 25 missing rows from chain
  receipts; both reached the API's reported total.
- **API deprecation.** Morpho's GraphQL API reported on 2026-11-30 that it is deprecated
  and will be removed on 2027-01-25 in favour of a REST API, so the fetch scripts will
  need changes after that date.
