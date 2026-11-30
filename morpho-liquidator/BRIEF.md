# Who Wins Morpho Liquidations on Base After the Denim Upgrade

*Research brief by Hasnain, November 2026. Code, data and a one-command reproduction:
[morpho-liquidator/study](https://github.com/hasnainakber9/hasnainakber9/tree/main/morpho-liquidator/study).*

## What was measured

- **Live observation:** a fail-closed liquidation scanner watched Morpho Blue on Base for 7 days (2026-11-13 08:32 UTC to 2026-11-20 08:32 UTC): 48,943 scan cycles, none failed, 99.2% coverage.
- **Liquidation study:** every Morpho liquidation on Base from 13 to 18 November 2026 (5.5 days): 3,849 liquidations and about $60.4M repaid. The window starts about a week after Base's Denim upgrade (5 November), which brought 200 ms blocks and retired Flashblocks.
- **Per liquidation:** liquidator bonus by Morpho's own formula, the market oracle's Chainlink SVR status, whether the transaction was sent to the Atlas auction contract, the winning contract, its fees, and the block distance from the triggering oracle update.

## Five findings

1. **Auctions settle almost all of it.** 98.4% of repaid USD was in transactions sent to the Atlas contract, which runs Chainlink SVR auctions on Base. The liquidator bonus totalled $3.16M by protocol formula.
2. **Four contracts dominate.** Four bot contracts took 95.4% of repaid USD.
3. **Non-auction races are won in the same block.** On markets without an SVR feed, 130 of 132 eligible liquidations settled inside the oracle update's own 200 ms block. Polling bots cannot contest them.
4. **Fees eat most of the bonus.** In those 132 non-auction liquidations, the median winner paid 67% of the bonus in transaction fees (gas plus L1 data fee).
5. **"Unknown" oracles can still be auctioned.** The JitoSOL/USDC market's oracle is not identified as SVR from Chainlink's feed directory, yet 121 of its 124 eligible liquidations went through Atlas. Oracle-level labels understate auction coverage.

Shares in findings 1 and 2 are computed on the 3,824 liquidations in the 46 tracked markets, which hold 99.95% of repaid USD. For a small operator, the prize left outside the auctions was about $16/day on a 26-week average; the study week was the busiest of those 26.

## Why it matters

- **DeFi risk teams and curators** (Morpho vault curators, lending protocols on Base): liquidations are cleared by a few specialised bots, mostly through auctions. That concentration is a dependency worth monitoring per market.
- **Oracle and OEV teams:** on Base Morpho, almost all liquidation volume is routed through SVR auctions via Atlas, and transaction-level routing reaches markets that oracle-level labels miss.
- **Searchers and new entrants:** after Denim, the non-auction remainder is small and won in-block. Entry needs low-latency infrastructure, not polling.

## Method and verification

- **Two independent methods** for the prize: Morpho's bonus formula, and market value of collateral seized minus debt repaid. They agreed within 2% on the eligible set.
- **Protocol math checked on-chain:** anvil fork tests against the live Morpho contract on Base show wei-exact interest-accrual parity on 46 markets. The scanner has 116 unit tests and ran on GitHub Actions.
- **Complete data:** 3,849 liquidations reconciled to the API's reported total of 3,849, with zero duplicates.
- **Reproducible:** `python3 scripts/findings.py` in the study folder recomputes all five findings from the committed data.
- **Fixed gates:** the scanner's go/no-go thresholds were set before the window opened; the outcome was a recorded KILL for small-operator liquidation.

## Limitations

- **Current-price valuation:** USD figures use prices at analysis time, not at each liquidation's block. Ratios are more robust than dollar totals.
- **One busy week:** 5.5 days, the busiest of the previous 26 weeks. Shares may differ in quiet periods.
- **Routing, not recapture:** the study measures which transactions went through Atlas, not how much value the auctions returned to protocols.
- **API pagination flaw:** Morpho's API silently dropped rows when paged with `skip`. The data was fetched in slices and reconciled to the reported total; anyone using that API for analytics should check their own counts.
- **Oracle classification:** feeds behind custom adapters are not seen through, so "unknown" markets need checking by transaction, as finding 5 shows.

## What I can do for you

- **Custom monitoring:** fail-closed watchers for liquidations, health factors, oracle updates, auction routing or bad debt on your markets, with alerts and an audit trail.
- **Research:** on-chain studies of liquidation settlement, auction routing, liquidator concentration, oracle behaviour or market risk, with two-method cross-checks and a written method.
- **Dashboards and data pipelines:** reproducible datasets and dashboards built from chain data and protocol APIs, tested against the contracts.

**Contact:** [open an issue on the repository](https://github.com/hasnainakber9/hasnainakber9/issues/new).
