// Method B (market value): value every Base liquidation in the window at current
// USD prices, classify each market's oracle from its feed slots read over RPC,
// spot-check the largest rows on-chain, and bucket the prize.
import { readFileSync, writeFileSync } from 'node:fs'
import { createPublicClient, http, parseAbi, decodeEventLog, toEventSelector, getAddress, type Address, type Hex } from 'viem'
import { base } from 'viem/chains'
import { classifyOracle } from '../../src/economics/oracleFlags.ts'
import { lifFromLltv } from '../../src/scanner/health.ts'

const DIR = 'data'
const REPO = '..'
const FROM = 1794558745
const TO = 1795036986
const DAYS = (TO - FROM) / 86400
const CAP = 1000
const MIN_REPAY = 50
const SWAP = 0.008
const GAS = 0.05
const MORPHO = '0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb'
const liqAbi = parseAbi([
  'event Liquidate(bytes32 indexed id, address indexed caller, address indexed borrower, uint256 repaidAssets, uint256 repaidShares, uint256 seizedAssets, uint256 badDebtAssets, uint256 badDebtShares)',
])
const LIQ_TOPIC = toEventSelector(liqAbi[0])
const oracleAbi = parseAbi([
  'function BASE_FEED_1() view returns (address)',
  'function BASE_FEED_2() view returns (address)',
  'function QUOTE_FEED_1() view returns (address)',
  'function QUOTE_FEED_2() view returns (address)',
])
const client = createPublicClient({
  chain: base,
  transport: http('https://mainnet.base.org', { retryCount: 6, retryDelay: 1000 }),
  batch: { multicall: false },
})
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

const raw = JSON.parse(readFileSync(`${DIR}/b-raw.json`, 'utf8'))
const recovered = JSON.parse(readFileSync(`${DIR}/b-recovered.json`, 'utf8')).filter((r: any) => !r.inApi)
const svrFeeds = JSON.parse(readFileSync(`${REPO}/config/svr-feeds.base.json`, 'utf8')).feeds
const whitelist = new Set<string>(
  JSON.parse(readFileSync(`${REPO}/config/markets.base.json`, 'utf8')).markets.map((m: any) => m.id.toLowerCase()),
)

// ---- rows ---------------------------------------------------------------
const marketById = new Map<string, any>()
for (const r of raw.items) marketById.set(r.market.marketId.toLowerCase(), r.market)

type Row = {
  txHash: string; blockNumber: number; logIndex: number; timestamp: number; source: 'api' | 'rpc-recovered'
  marketId: string; pair: string; listed: boolean; whitelisted: boolean; lltv: string; oracle: string
  borrower: string; liquidator: string
  repaidAssets: string; seizedAssets: string; badDebtAssets: string
  loanSymbol: string; collSymbol: string; loanPriceUsd: number | null; collPriceUsd: number | null
  repaidUsd: number | null; seizedUsd: number | null; bonusUsd: number | null; badDebtUsd: number | null
  lifBonusUsd: number | null; seizedOverRepaid: number | null; lif: number
  oracleFlag?: string; priced: boolean
}
const rows: Row[] = []
function mk(src: Row['source'], base0: any, m: any, d: any): Row {
  const ld = m.loanAsset.decimals, cd = m.collateralAsset.decimals
  const lp = m.loanAsset.price?.usd ?? null, cp = m.collateralAsset.price?.usd ?? null
  const rep = Number(BigInt(String(d.repaidAssets))) / 10 ** ld
  const sez = Number(BigInt(String(d.seizedAssets))) / 10 ** cd
  const bd = Number(BigInt(String(d.badDebtAssets ?? 0))) / 10 ** ld
  const priced = lp != null && cp != null && Number.isFinite(lp) && Number.isFinite(cp)
  const lif = Number(lifFromLltv(BigInt(String(m.lltv)))) / 1e18
  const repaidUsd = lp != null ? rep * lp : null
  const seizedUsd = cp != null ? sez * cp : null
  return {
    ...base0, source: src,
    marketId: m.marketId.toLowerCase(), pair: `${m.collateralAsset.symbol}/${m.loanAsset.symbol} ${(Number(m.lltv) / 1e16).toFixed(1)}%`,
    listed: !!m.listed, whitelisted: whitelist.has(m.marketId.toLowerCase()), lltv: String(m.lltv), oracle: m.oracle?.address ?? '',
    repaidAssets: String(d.repaidAssets), seizedAssets: String(d.seizedAssets), badDebtAssets: String(d.badDebtAssets ?? 0),
    loanSymbol: m.loanAsset.symbol, collSymbol: m.collateralAsset.symbol, loanPriceUsd: lp, collPriceUsd: cp,
    repaidUsd, seizedUsd, bonusUsd: priced ? seizedUsd! - repaidUsd! : null, badDebtUsd: lp != null ? bd * lp : null,
    lifBonusUsd: repaidUsd != null ? repaidUsd * (lif - 1) : null,
    seizedOverRepaid: priced && repaidUsd! > 0 ? seizedUsd! / repaidUsd! : null, lif, priced,
  }
}
for (const r of raw.items) {
  rows.push(mk('api', {
    txHash: r.txHash, blockNumber: Number(r.blockNumber), logIndex: Number(r.logIndex), timestamp: Number(r.timestamp),
    borrower: r.user.address, liquidator: r.data.liquidator,
  }, r.market, r.data))
}
for (const r of recovered) {
  const m = marketById.get(r.marketId.toLowerCase())
  if (!m) throw new Error(`no market info for recovered ${r.marketId}`)
  rows.push(mk('rpc-recovered', {
    txHash: r.txHash, blockNumber: r.blockNumber, logIndex: r.logIndex, timestamp: r.timestamp,
    borrower: r.borrower, liquidator: r.caller,
  }, m, r))
}
console.log('rows', rows.length, 'api', raw.items.length, 'recovered', recovered.length, 'countTotal', raw.countTotal)

// ---- oracle classification ---------------------------------------------
const markets = [...new Map(rows.map((r) => [r.marketId, r])).values()]
const oracles = [...new Set(markets.map((m) => m.oracle.toLowerCase()).filter(Boolean))]
const slots = ['BASE_FEED_1', 'BASE_FEED_2', 'QUOTE_FEED_1', 'QUOTE_FEED_2'] as const
const oracleClass = new Map<string, ReturnType<typeof classifyOracle>>()
const CHUNK = 40
for (let i = 0; i < oracles.length; i += CHUNK) {
  const part = oracles.slice(i, i + CHUNK)
  const contracts = part.flatMap((o) => slots.map((s) => ({ address: getAddress(o), abi: oracleAbi, functionName: s })))
  let res: any[] | null = null
  for (let a = 0; a < 6 && !res; a++) {
    try { res = await client.multicall({ contracts: contracts as any, allowFailure: true }) }
    catch (e) { console.error('multicall retry', a, String(e).slice(0, 120)); await sleep(1000 * 2 ** a) }
  }
  if (!res) throw new Error('multicall failed')
  part.forEach((o, j) => {
    const r = res!.slice(j * 4, j * 4 + 4)
    const feeds = r.every((x) => x.status === 'success') ? r.map((x) => x.result as Address) : null
    oracleClass.set(o, classifyOracle(feeds, svrFeeds))
  })
  await sleep(300)
}
for (const r of rows) r.oracleFlag = r.oracle ? oracleClass.get(r.oracle.toLowerCase())!.flag : 'unknown'
const marketFlags = markets.map((m) => ({
  marketId: m.marketId, pair: m.pair, listed: m.listed, whitelisted: m.whitelisted, oracle: m.oracle,
  oracleFlag: oracleClass.get(m.oracle.toLowerCase())?.flag ?? 'unknown',
  detail: oracleClass.get(m.oracle.toLowerCase())?.detail ?? 'no oracle',
  feeds: oracleClass.get(m.oracle.toLowerCase())?.feeds ?? [],
}))
console.log('markets', markets.length, 'oracles', oracles.length,
  'flags', JSON.stringify(Object.fromEntries(['svr', 'none', 'unknown'].map((f) => [f, marketFlags.filter((m) => m.oracleFlag === f).length]))))

// ---- spot check the 5 largest (by repaidUsd) on-chain ------------------
const priced = rows.filter((r) => r.priced)
const largest = [...priced].sort((a, b) => b.repaidUsd! - a.repaidUsd!)
const spot: any[] = []
for (const r of largest.slice(0, 5)) {
  const rc = await client.getTransactionReceipt({ hash: r.txHash as Hex })
  const log = rc.logs.find((l) => Number(l.logIndex) === r.logIndex)
  let res: any = { txHash: r.txHash, logIndex: r.logIndex, source: r.source, status: rc.status, blockMatch: Number(rc.blockNumber) === r.blockNumber }
  if (!log || log.address.toLowerCase() !== MORPHO || log.topics[0] !== LIQ_TOPIC) {
    // fall back to any Liquidate log in the tx for this market+borrower
    const alt = rc.logs.filter((l) => l.address.toLowerCase() === MORPHO && l.topics[0] === LIQ_TOPIC)
    res = { ...res, mismatch: 'no Liquidate log at the API logIndex', liquidateLogsInTx: alt.length }
  } else {
    const ev = decodeEventLog({ abi: liqAbi, data: log.data, topics: log.topics }) as any
    res = {
      ...res,
      marketMatch: ev.args.id.toLowerCase() === r.marketId,
      borrowerMatch: ev.args.borrower.toLowerCase() === r.borrower.toLowerCase(),
      callerMatch: ev.args.caller.toLowerCase() === r.liquidator.toLowerCase(),
      repaidAssetsOnChain: ev.args.repaidAssets.toString(), repaidAssetsApi: r.repaidAssets,
      seizedAssetsOnChain: ev.args.seizedAssets.toString(), seizedAssetsApi: r.seizedAssets,
      repaidMatch: ev.args.repaidAssets.toString() === r.repaidAssets,
      seizedMatch: ev.args.seizedAssets.toString() === r.seizedAssets,
      txTo: rc.to, txFrom: rc.from,
    }
  }
  spot.push(res)
  await sleep(250)
}
console.log('spot', JSON.stringify(spot, null, 1))

// ---- liquidator contract check ------------------------------------------
const byLiq = new Map<string, { n: number; bonus: number; repaid: number; elig: number }>()
for (const r of rows) {
  const k = r.liquidator.toLowerCase()
  const e = byLiq.get(k) ?? { n: 0, bonus: 0, repaid: 0, elig: 0 }
  e.n++; if (r.priced) { e.bonus += r.bonusUsd!; e.repaid += r.repaidUsd! }
  byLiq.set(k, e)
}
const topLiq = [...byLiq.entries()].sort((a, b) => b[1].bonus - a[1].bonus).slice(0, 10)
const liqCode = new Map<string, boolean>()
for (const [a] of topLiq) {
  const code = await client.getCode({ address: getAddress(a) })
  liqCode.set(a, !!code && code !== '0x')
  await sleep(150)
}

// ---- buckets & bounds -----------------------------------------------------
const sum = (xs: Row[], f: (r: Row) => number) => xs.reduce((s, r) => s + f(r), 0)
const bucket = (name: string, xs: Row[]) => ({
  name, liquidations: xs.length,
  repaidUsd: +sum(xs.filter((r) => r.priced), (r) => r.repaidUsd!).toFixed(2),
  bonusUsd: +sum(xs.filter((r) => r.priced), (r) => r.bonusUsd!).toFixed(2),
})
const capFactor = (r: Row) => (r.repaidUsd! > CAP ? CAP / r.repaidUsd! : 1)
const unpriced = rows.filter((r) => !r.priced)
const listedOrWl = (r: Row) => r.listed || r.whitelisted
const eligible = priced.filter((r) => r.oracleFlag !== 'svr' && listedOrWl(r) && r.repaidUsd! >= MIN_REPAY)
const eligibleNone = eligible.filter((r) => r.oracleFlag === 'none')
const svrElig = priced.filter((r) => r.oracleFlag === 'svr' && listedOrWl(r) && r.repaidUsd! >= MIN_REPAY)
const netOf = (r: Row) => capFactor(r) * r.bonusUsd! - SWAP * capFactor(r) * r.seizedUsd! - GAS
const eligCapped = sum(eligible, (r) => capFactor(r) * r.bonusUsd!)
const eligNetRaw = sum(eligible, netOf)
const eligNetPos = sum(eligible, (r) => Math.max(0, netOf(r)))
const eligNoneNetPos = sum(eligibleNone, (r) => Math.max(0, netOf(r)))
const eligPositiveCount = eligible.filter((r) => netOf(r) > 0).length

const buckets = [
  bucket('ALL priced', priced),
  { name: 'unpriced (no USD price on an asset; excluded from totals)', liquidations: unpriced.length, repaidUsd: 0, bonusUsd: 0 },
  bucket('oracle svr', priced.filter((r) => r.oracleFlag === 'svr')),
  bucket('oracle none', priced.filter((r) => r.oracleFlag === 'none')),
  bucket('oracle unknown', priced.filter((r) => r.oracleFlag === 'unknown')),
  bucket('whitelisted (config/markets.base.json)', priced.filter((r) => r.whitelisted)),
  bucket('listed, not whitelisted', priced.filter((r) => r.listed && !r.whitelisted)),
  bucket('unlisted and not whitelisted', priced.filter((r) => !listedOrWl(r))),
  bucket('repay < $50', priced.filter((r) => r.repaidUsd! < 50)),
  bucket('repay $50-1k', priced.filter((r) => r.repaidUsd! >= 50 && r.repaidUsd! <= 1000)),
  bucket('repay > $1k', priced.filter((r) => r.repaidUsd! > 1000)),
  bucket('ELIGIBLE (non-svr, listed|whitelisted, repay >= $50), uncapped', eligible),
  bucket('ELIGIBLE oracle none only, uncapped', eligibleNone),
  bucket('ELIGIBLE oracle unknown only, uncapped', eligible.filter((r) => r.oracleFlag === 'unknown')),
  bucket('ELIGIBLE and whitelisted, uncapped', eligible.filter((r) => r.whitelisted)),
  bucket('SVR (listed|whitelisted, repay >= $50), uncapped', svrElig),
  bucket('negative bonus at current prices (priced)', priced.filter((r) => r.bonusUsd! < 0)),
  bucket('with bad debt realized (priced)', priced.filter((r) => BigInt(r.badDebtAssets) > 0n)),
  bucket('rpc-recovered rows hidden by the API', rows.filter((r) => r.source === 'rpc-recovered')),
]
// cross-cut eligible by oracle x size, capped
const capBucket = (name: string, xs: Row[]) => ({
  name, liquidations: xs.length,
  repaidUsd: +sum(xs, (r) => Math.min(CAP, r.repaidUsd!)).toFixed(2),
  bonusUsd: +sum(xs, (r) => capFactor(r) * r.bonusUsd!).toFixed(2),
})
buckets.push(
  capBucket('ELIGIBLE capped at $1k repaid', eligible),
  capBucket('ELIGIBLE capped, repay $50-1k part', eligible.filter((r) => r.repaidUsd! <= 1000)),
  capBucket('ELIGIBLE capped, repay > $1k part', eligible.filter((r) => r.repaidUsd! > 1000)),
  capBucket('ELIGIBLE capped, oracle none', eligibleNone),
  capBucket('ELIGIBLE capped, whitelisted', eligible.filter((r) => r.whitelisted)),
  capBucket('SVR capped at $1k repaid', svrElig),
)

// per-market eligible concentration
const perMarket = new Map<string, { pair: string; flag: string; n: number; capped: number; uncapped: number }>()
for (const r of eligible) {
  const e = perMarket.get(r.marketId) ?? { pair: r.pair, flag: r.oracleFlag!, n: 0, capped: 0, uncapped: 0 }
  e.n++; e.capped += capFactor(r) * r.bonusUsd!; e.uncapped += r.bonusUsd!
  perMarket.set(r.marketId, e)
}
const topEligMarkets = [...perMarket.entries()].sort((a, b) => b[1].capped - a[1].capped).slice(0, 10)

// price-drift diagnostic: seized/repaid ratio vs LIF
const ratios = priced.filter((r) => r.seizedOverRepaid != null && BigInt(r.badDebtAssets) === 0n && r.repaidUsd! > 50)
const drift = ratios.map((r) => r.seizedOverRepaid! / r.lif - 1).sort((a, b) => a - b)
const q = (p: number) => drift[Math.floor(p * (drift.length - 1))]

const summary = {
  window: { from: FROM, to: TO, days: DAYS },
  countTotal: raw.countTotal, apiReturned: raw.items.length, recoveredFromRpc: recovered.length, rows: rows.length,
  unpriced: unpriced.length, distinctMarkets: markets.length,
  totals: { repaidUsd: sum(priced, (r) => r.repaidUsd!), bonusUsd: sum(priced, (r) => r.bonusUsd!), lifBonusUsd: sum(priced, (r) => r.lifBonusUsd!) },
  eligible: {
    n: eligible.length, nNone: eligibleNone.length, cappedBonus: eligCapped, netRaw: eligNetRaw, netPositiveOnly: eligNetPos,
    netPositiveOnlyNoneOracle: eligNoneNetPos, positiveCount: eligPositiveCount, perDayNet: eligNetPos / DAYS,
    perDayNetNoneOracle: eligNoneNetPos / DAYS,
  },
  svr: { n: svrElig.length, cappedBonus: sum(svrElig, (r) => capFactor(r) * r.bonusUsd!), uncapped: sum(svrElig, (r) => r.bonusUsd!) },
  driftQuantiles: { n: drift.length, p05: q(0.05), p25: q(0.25), p50: q(0.5), p75: q(0.75), p95: q(0.95) },
  buckets, topEligMarkets,
  topLiquidators: topLiq.map(([a, e]) => ({ address: a, liquidations: e.n, bonusUsd: e.bonus, repaidUsd: e.repaid, isContract: liqCode.get(a) })),
  largestTen: largest.slice(0, 10).map((r) => ({ txHash: r.txHash, market: r.pair, marketId: r.marketId, repaidUsd: r.repaidUsd, bonusUsd: r.bonusUsd, liquidator: r.liquidator, oracleFlag: r.oracleFlag, source: r.source })),
  spotChecks: spot,
}
writeFileSync(`${DIR}/prize-b.json`, JSON.stringify({
  method: 'B (market value at current API USD prices)', generatedAt: new Date().toISOString(),
  assumptions: { CAP, MIN_REPAY, SWAP, GAS, eligibility: 'priced && oracleFlag != svr && (listed || whitelisted) && repaidUsd >= 50' },
  summary, markets: marketFlags, rows,
}, null, 1))
console.log(JSON.stringify({ ...summary, buckets: summary.buckets }, null, 1))
