"""Reproduce the brief's headline findings from the committed data.

Run from morpho-liquidator/study after `gunzip -k data/*.gz`:
    python3 scripts/findings.py
"""
import collections
import json
import statistics

L = json.load(open('data/liquidations_window.json'))      # 3,824 liquidations, 46 tracked markets
TO = json.load(open('data/liquidation_tx_to.json'))        # tx hash -> {to, from, tip, type}
A = json.load(open('data/prize-a.json'))['rows']           # 3,849 rows with oracle flag and bonus
RR = json.load(open('data/race_rows.json'))                # block distance to the oracle update
RC = json.load(open('data/receipts.json'))                 # winner receipts (gas, L1 fee)

ATLAS = '0x583dcfef0d240dc80753f0f0b26513fee27d9b77'
ETH_USD = 1759  # ETH price used to value fees, as in the study


def via_atlas_tx(tx_hash):
    return TO.get(tx_hash.lower(), {}).get('to') == ATLAS


def repaid_usd(r):
    loan = r['market']['loanAsset']
    return int(r['data']['repaidAssets']) / 10 ** loan['decimals'] * (loan['price'] or {}).get('usd', 0)


total = sum(repaid_usd(r) for r in L)
via_atlas = sum(repaid_usd(r) for r in L if via_atlas_tx(r['txHash']))
by_liq = collections.Counter()
for r in L:
    by_liq[r['data']['liquidator'].lower()] += repaid_usd(r)
top4 = sum(v for _, v in by_liq.most_common(4))
print(f'liquidations in tracked markets: {len(L)}; all markets (prize rows): {len(A)}')
print(f'1. repaid USD routed through Atlas: {via_atlas / total:.1%}')
print(f'2. top four liquidator contracts:   {top4 / total:.1%}')

elig = [r for r in A if r['oracleFlag'] == 'none' and (r['listed'] or r['whitelisted']) and r['repaidUsd'] >= 50]
race = {x['tx']: x for x in RR}
same = sum(1 for r in elig if race.get(r['txHash'], {}).get('status') == 'same_block')
print(f'3. eligible non-SVR races settled in the oracle update block: {same} of {len(elig)}')

per_tx = collections.Counter(r['txHash'] for r in A)
ratios = []
for r in elig:
    rc = RC.get(r['txHash'])
    if rc and r['bonusUsd'] > 0:
        fee = (rc['gasUsed'] * rc['egp'] + rc['l1fee']) / 1e18 * ETH_USD / per_tx[r['txHash']]
        ratios.append(fee / r['bonusUsd'])
print(f'4. median winner fee / bonus on those {len(ratios)} races: {statistics.median(ratios):.0%}')

jito = [r for r in A if r['oracleFlag'] == 'unknown' and (r['listed'] or r['whitelisted']) and r['repaidUsd'] >= 50]
jito_atlas = sum(1 for r in jito if via_atlas_tx(r['txHash']))
print(f'5. eligible "unknown"-oracle liquidations routed through Atlas: {jito_atlas} of {len(jito)}')
