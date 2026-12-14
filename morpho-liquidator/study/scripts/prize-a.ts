// Method A: prize pool of Morpho Blue liquidations on Base in the observation window.
// Read-only: Morpho API + eth_call via public RPC. No keys, no transactions.
import { writeFileSync } from 'node:fs'
import { createPublicClient, http, type Address } from 'viem'
import { base } from 'viem/chains'

import { oracleAbi } from '../../src/abis.ts'
import { loadConfig } from '../../src/config.ts'
import { classifyOracle } from '../../src/economics/oracleFlags.ts'
import { lifFromLltv } from '../../src/scanner/health.ts'

const OUT = 'data'
const T0 = 1794558745
const T1 = 1795036986
const DAYS = (T1 - T0) / 86400
const API = 'https://api.morpho.org/graphql'
const CAP = 1000
const MIN_REPAY = 50
const SWAP_HAIRCUT = 0.008
const GAS = 0.05

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

async function gql(query: string): Promise<any> {
  for (let attempt = 0; attempt < 6; attempt++) {
    try {
      const res = await fetch(API, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ query }),
      })
      const j = await res.json()
      if (j.errors) throw new Error(JSON.stringify(j.errors).slice(0, 500))
      return j.data
    } catch (e) {
      console.error('gql retry', attempt, String(e).slice(0, 200))
      await sleep(1000 * 2 ** attempt)
    }
  }
  throw new Error('gql failed')
}

const ITEM = `txHash blockNumber txIndex logIndex timestamp
  market{ marketId listed lltv oracle{address}
    loanAsset{address symbol decimals price{usd}}
    collateralAsset{address symbol decimals price{usd}} }
  user{address}
  data{ ... on MarketTransactionLiquidationData { liquidator repaidAssets repaidShares seizedAssets badDebtAssets badDebtShares } }`

async function fetchRange(a: number, b: number, out: Map<string, any>, log: string[]): Promise<number> {
  // Skip-based paging is not stable when many rows share a timestamp, so instead
  // bisect the time range until one page holds the whole slice.
  const d = await gql(`{ marketTransactions(first:1000, skip:0, orderBy:Timestamp, orderDirection:Asc,
    where:{chainId_in:[8453], type_in:[Liquidation], timestamp_gte:${a}, timestamp_lte:${b}}) {
    pageInfo{countTotal count} items{ ${ITEM} } } }`)
  const mt = d.marketTransactions
  if (mt.pageInfo.countTotal > 900 || mt.pageInfo.count !== mt.pageInfo.countTotal) {
    if (a === b) {
      log.push(`single-second slice ${a} has countTotal=${mt.pageInfo.countTotal} count=${mt.pageInfo.count}`)
      for (const it of mt.items) out.set(`${it.txHash}:${it.logIndex}`, it)
      return mt.pageInfo.countTotal
    }
    const mid = Math.floor((a + b) / 2)
    const l = await fetchRange(a, mid, out, log)
    const r = await fetchRange(mid + 1, b, out, log)
    return l + r
  }
  for (const it of mt.items) out.set(`${it.txHash}:${it.logIndex}`, it)
  await sleep(150)
  return mt.pageInfo.countTotal
}

async function fetchAll() {
  const out = new Map<string, any>()
  const log: string[] = []
  // whole-window countTotal for verification
  const d = await gql(`{ marketTransactions(first:1, skip:0, where:{chainId_in:[8453], type_in:[Liquidation], timestamp_gte:${T0}, timestamp_lte:${T1}}) { pageInfo{countTotal} } }`)
  const countTotal = d.marketTransactions.pageInfo.countTotal
  let sliceSum = 0
  for (let a = T0; a <= T1; a += 6 * 3600) sliceSum += await fetchRange(a, Math.min(T1, a + 6 * 3600 - 1), out, log)
  console.error(`countTotal=${countTotal} sliceSum=${sliceSum} unique=${out.size}`, log)
  return { items: [...out.values()], countTotal, sliceSum, log }
}

async function main() {
  const cfg = loadConfig('../config')
  const whitelist = new Set(cfg.markets.map((m: any) => m.id.toLowerCase()))
  const { items: raw, countTotal, sliceSum, log: fetchLog } = await fetchAll()
  const seen = new Map<string, any>()
  for (const it of raw) seen.set(`${it.txHash}:${it.logIndex}`, it)
  const items = [...seen.values()]
  const dupes = raw.length - items.length
  console.error(`raw=${raw.length} unique=${items.length} countTotal=${countTotal}`)

  // Distinct markets + oracle classification.
  const markets = new Map<string, any>()
  for (const it of items) markets.set(it.market.marketId.toLowerCase(), it.market)
  const client = createPublicClient({ chain: base, transport: http('https://mainnet.base.org', { retryCount: 5, retryDelay: 1000 }) })
  const slots = ['BASE_FEED_1', 'BASE_FEED_2', 'QUOTE_FEED_1', 'QUOTE_FEED_2'] as const
  const mList = [...markets.entries()]
  const oracleInfo = new Map<string, { flag: string; detail: string; feeds: string[]; readFailed: boolean }>()
  const CHUNK = 40
  for (let i = 0; i < mList.length; i += CHUNK) {
    const chunk = mList.slice(i, i + CHUNK)
    const contracts = chunk.flatMap(([, m]) =>
      slots.map((s) => ({ address: (m.oracle?.address ?? '0x0000000000000000000000000000000000000000') as Address, abi: oracleAbi, functionName: s })),
    )
    let results: any[] | null = null
    for (let attempt = 0; attempt < 5 && !results; attempt++) {
      try {
        results = await client.multicall({ contracts: contracts as any, allowFailure: true })
      } catch (e) {
        console.error('multicall retry', attempt, String(e).slice(0, 200))
        await sleep(1500 * 2 ** attempt)
      }
    }
    chunk.forEach(([id, m], j) => {
      const r = results ? results.slice(j * 4, j * 4 + 4) : null
      const ok = !!r && !!m.oracle?.address && r.every((x: any) => x.status === 'success')
      const feeds = ok ? r!.map((x: any) => x.result as Address) : null
      const c = classifyOracle(feeds, cfg.svrFeeds)
      oracleInfo.set(id, { flag: c.flag, detail: c.detail, feeds: c.feeds, readFailed: !ok })
    })
    await sleep(400)
  }

  const rows = items.map((it) => {
    const m = it.market
    const id = m.marketId.toLowerCase()
    const d = it.data
    const lltv = BigInt(m.lltv)
    const lifW = lifFromLltv(lltv)
    const lif = Number(lifW) / 1e18
    const lp = m.loanAsset?.price?.usd ?? null
    const cp = m.collateralAsset?.price?.usd ?? null
    const repaid = Number(d.repaidAssets) / 10 ** m.loanAsset.decimals
    const seized = Number(d.seizedAssets) / 10 ** m.collateralAsset.decimals
    const repaidUsd = lp == null ? null : repaid * lp
    const seizedUsd = cp == null ? null : seized * cp
    const badDebt = BigInt(d.badDebtAssets ?? '0') > 0n
    let bonusUsd: number | null
    let bonusMethod: string
    if (badDebt) {
      bonusUsd = repaidUsd != null && seizedUsd != null ? seizedUsd - repaidUsd : null
      bonusMethod = 'seized-repaid (bad debt)'
    } else {
      bonusUsd = repaidUsd == null ? null : repaidUsd * (lif - 1)
      bonusMethod = 'repaid*(LIF-1)'
    }
    const o = oracleInfo.get(id)!
    const wl = whitelist.has(id)
    const sizeBucket = repaidUsd == null ? 'unpriced' : repaidUsd < 50 ? '<$50' : repaidUsd <= 1000 ? '$50-$1k' : '>$1k'
    // Capped bonus for the eligible/SVR upper bounds.
    let cappedRepay: number | null = null
    let cappedBonus: number | null = null
    let cappedNet: number | null = null
    if (repaidUsd != null && bonusUsd != null && repaidUsd > 0) {
      cappedRepay = Math.min(repaidUsd, CAP)
      cappedBonus = badDebt ? bonusUsd * (cappedRepay / repaidUsd) : cappedRepay * (lif - 1)
      const cappedSeizedUsd = cappedRepay + cappedBonus
      cappedNet = cappedBonus - SWAP_HAIRCUT * cappedSeizedUsd - GAS
    }
    return {
      txHash: it.txHash,
      blockNumber: it.blockNumber,
      txIndex: it.txIndex,
      logIndex: it.logIndex,
      timestamp: it.timestamp,
      marketId: m.marketId,
      pair: `${m.collateralAsset?.symbol}/${m.loanAsset?.symbol}`,
      lltv: Number(lltv) / 1e18,
      lif,
      oracle: m.oracle?.address ?? null,
      oracleFlag: o.flag,
      oracleReadFailed: o.readFailed,
      listed: !!m.listed,
      whitelisted: wl,
      borrower: it.user?.address,
      liquidator: d.liquidator,
      repaidAssets: d.repaidAssets,
      seizedAssets: d.seizedAssets,
      badDebtAssets: d.badDebtAssets,
      loanPriceUsdNow: lp,
      collateralPriceUsdNow: cp,
      repaidUsd,
      seizedUsd,
      bonusUsd,
      bonusMethod,
      sizeBucket,
      cappedRepayUsd: cappedRepay,
      cappedBonusUsd: cappedBonus,
      cappedNetUsd: cappedNet,
    }
  })

  writeFileSync(`${OUT}/prize-a.json`, JSON.stringify({ window: { from: T0, to: T1, days: DAYS }, countTotal, rawFetched: raw.length, sliceSum, fetchLog, duplicatesDropped: dupes, rows }, null, 1))

  // Aggregation helpers.
  const sum = (xs: (number | null)[]) => xs.reduce<number>((a, x) => a + (x ?? 0), 0)
  const agg = (name: string, rs: typeof rows) => ({
    name,
    liquidations: rs.length,
    repaidUsd: Math.round(sum(rs.map((r) => r.repaidUsd))),
    bonusUsd: Math.round(sum(rs.map((r) => r.bonusUsd))),
  })
  const priced = rows.filter((r) => r.repaidUsd != null && r.bonusUsd != null)
  const buckets: any[] = []
  for (const f of ['svr', 'none', 'unknown']) buckets.push(agg(`oracle: ${f}`, rows.filter((r) => r.oracleFlag === f)))
  buckets.push(agg('whitelisted (config/markets.base.json)', rows.filter((r) => r.whitelisted)))
  buckets.push(agg('API listed, not whitelisted', rows.filter((r) => r.listed && !r.whitelisted)))
  buckets.push(agg('neither listed nor whitelisted', rows.filter((r) => !r.listed && !r.whitelisted)))
  for (const s of ['<$50', '$50-$1k', '>$1k', 'unpriced']) buckets.push(agg(`repaid ${s}`, rows.filter((r) => r.sizeBucket === s)))
  buckets.push(agg('bad-debt liquidations (bonus = seized - repaid)', rows.filter((r) => r.bonusMethod.startsWith('seized'))))
  for (const f of ['svr', 'none', 'unknown']) {
    const inScope = rows.filter((r) => r.oracleFlag === f && (r.listed || r.whitelisted))
    for (const s of ['<$50', '$50-$1k', '>$1k'])
      buckets.push(agg(`listed|whitelisted, oracle ${f}, repaid ${s}`, inScope.filter((r) => r.sizeBucket === s)))
  }

  const eligibleBase = (r: any) => (r.listed || r.whitelisted) && r.repaidUsd != null && r.repaidUsd >= MIN_REPAY && r.cappedBonusUsd != null
  const elig = rows.filter((r) => eligibleBase(r) && r.oracleFlag !== 'svr')
  const eligNone = elig.filter((r) => r.oracleFlag === 'none')
  const eligWl = elig.filter((r) => r.whitelisted)
  const svr = rows.filter((r) => eligibleBase(r) && r.oracleFlag === 'svr')
  const netPos = (rs: any[]) => sum(rs.map((r) => Math.max(0, r.cappedNetUsd)))
  const netRaw = (rs: any[]) => sum(rs.map((r) => r.cappedNetUsd))

  // Top liquidators by bonus.
  const byLiq = new Map<string, { n: number; bonus: number; repaid: number; eligN: number; eligBonus: number }>()
  for (const r of rows) {
    const k = (r.liquidator ?? 'null').toLowerCase()
    const v = byLiq.get(k) ?? { n: 0, bonus: 0, repaid: 0, eligN: 0, eligBonus: 0 }
    v.n++
    v.bonus += r.bonusUsd ?? 0
    v.repaid += r.repaidUsd ?? 0
    byLiq.set(k, v)
  }
  for (const r of elig) {
    const v = byLiq.get((r.liquidator ?? 'null').toLowerCase())!
    v.eligN++
    v.eligBonus += r.cappedBonusUsd ?? 0
  }
  const top = [...byLiq.entries()].sort((a, b) => b[1].bonus - a[1].bonus).slice(0, 10)
  const codes: Record<string, number> = {}
  for (const [addr] of top) {
    for (let attempt = 0; attempt < 5; attempt++) {
      try {
        const code = await client.getCode({ address: addr as Address })
        codes[addr] = code ? (code.length - 2) / 2 : 0
        break
      } catch (e) {
        await sleep(1000 * 2 ** attempt)
      }
    }
    await sleep(200)
  }

  const largest = [...priced].sort((a, b) => (b.bonusUsd ?? 0) - (a.bonusUsd ?? 0)).slice(0, 10)
  const flagCounts: Record<string, number> = {}
  for (const [id, o] of oracleInfo) flagCounts[o.flag] = (flagCounts[o.flag] ?? 0) + 1
  const unpricedRows = rows.filter((r) => r.repaidUsd == null || r.bonusUsd == null)
  const unpricedAssets = new Set(unpricedRows.map((r) => r.pair))
  const readFailedMarkets = [...oracleInfo.entries()].filter(([, o]) => o.readFailed).length
  const negBonus = priced.filter((r) => (r.bonusUsd ?? 0) < 0)
  const marketCounts = {
    distinct: markets.size,
    whitelisted: [...markets.keys()].filter((k) => whitelist.has(k)).length,
    listed: [...markets.values()].filter((m) => m.listed).length,
    flagCounts,
    readFailedMarkets,
  }
  // Sanity: lif values present
  const lifs = new Set(rows.map((r) => r.lif.toFixed(4)))

  const summary = {
    countTotal,
    fetched: rows.length,
    rawFetched: raw.length,
    sliceSum,
    fetchLog,
    dupes,
    days: DAYS,
    totals: { repaid: sum(rows.map((r) => r.repaidUsd)), bonus: sum(rows.map((r) => r.bonusUsd)) },
    marketCounts,
    buckets,
    eligible: {
      n: elig.length,
      cappedBonus: sum(elig.map((r) => r.cappedBonusUsd)),
      uncappedBonus: sum(elig.map((r) => r.bonusUsd)),
      netPositiveOnly: netPos(elig),
      netRaw: netRaw(elig),
      negativeNetRows: elig.filter((r) => r.cappedNetUsd! <= 0).length,
      perDayNet: netPos(elig) / DAYS,
      noneOnly: { n: eligNone.length, cappedBonus: sum(eligNone.map((r) => r.cappedBonusUsd)), net: netPos(eligNone), perDay: netPos(eligNone) / DAYS },
      whitelistedOnly: { n: eligWl.length, cappedBonus: sum(eligWl.map((r) => r.cappedBonusUsd)), net: netPos(eligWl), perDay: netPos(eligWl) / DAYS },
      byFlag: Object.fromEntries(['none', 'unknown'].map((f) => [f, elig.filter((r) => r.oracleFlag === f).length])),
      cappedFraction: elig.filter((r) => r.repaidUsd! > CAP).length,
    },
    svr: {
      n: svr.length,
      cappedBonus: sum(svr.map((r) => r.cappedBonusUsd)),
      uncappedBonus: sum(svr.map((r) => r.bonusUsd)),
      net: netPos(svr),
    },
    top: top.map(([a, v]) => ({ address: a, ...v, codeBytes: codes[a] })),
    largest: largest.map((r) => ({ txHash: r.txHash, pair: r.pair, marketId: r.marketId, repaidUsd: r.repaidUsd, bonusUsd: r.bonusUsd, oracleFlag: r.oracleFlag, liquidator: r.liquidator, listed: r.listed, whitelisted: r.whitelisted, badDebt: r.bonusMethod })),
    unpriced: { rows: unpricedRows.length, pairs: [...unpricedAssets] },
    negBonus: { n: negBonus.length, sum: sum(negBonus.map((r) => r.bonusUsd)) },
    lifs: [...lifs],
    pricesNull: { loan: rows.filter((r) => r.loanPriceUsdNow == null).length, coll: rows.filter((r) => r.collateralPriceUsdNow == null).length },
  }
  writeFileSync(`${OUT}/prize-a-summary.json`, JSON.stringify(summary, null, 1))
  console.log(JSON.stringify(summary, null, 1))
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
