// Read-only: for each liquidation episode, find the first block at which the
// position was liquidatable, via historical eth_call (no signing, no sending).
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import type { Hex, Address } from 'viem'
import { loadConfig } from '../../src/config.ts'
import { createResilientRpc } from '../../src/rpc/client.ts'
import { StateReader } from '../../src/scanner/stateReader.ts'
import { MarketRegistry } from '../../src/scanner/marketRegistry.ts'
import { createLogger } from '../../src/logger.ts'
import { BASE } from '../../src/constants.ts'

const DIR = 'data'
const config = loadConfig('../config')
const logger = createLogger({ level: 'error' })
const rpc = createResilientRpc({ urls: config.rpcUrls, ...config.rpc, maxRequestsPerSecond: 6 }, { logger })
const reader = new StateReader(rpc.client, { morpho: BASE.morpho, multicallBatchCalls: 400, pinLagBlocks: 2, maxBlockAgeSec: 1e12 })
const registry = new MarketRegistry(reader, config.markets, config.svrFeeds, logger)
await registry.load()
const flags = Object.fromEntries(registry.all().map((m) => [m.id.toLowerCase(), { flag: m.oracle.flag, label: m.label, lltv: m.params.lltv.toString(), detail: m.oracle.detail }]))
writeFileSync(`${DIR}/market_flags.json`, JSON.stringify(flags, null, 1))

type Ep = { market: string; borrower: string; block: number; firstRepaidUsd: number; [k: string]: unknown }
const eps: Ep[] = JSON.parse(readFileSync(`${DIR}/episodes.json`, 'utf8'))
const limit = Number(process.env.N ?? eps.length)
const outPath = `${DIR}/race.json`
const done: Record<string, unknown> = existsSync(outPath) ? JSON.parse(readFileSync(outPath, 'utf8')) : {}

async function unhealthyAt(ep: Ep, block: number): Promise<boolean | null> {
  const m = registry.get(ep.market as Hex)
  if (!m) return null
  const snap = await reader.read(new Map([[m.id, m.params]]), [{ marketId: m.id, borrower: ep.borrower as Address }], BigInt(block))
  const p = snap.positions[0]
  if (!p) return null
  return p.health.hasDebt && !p.health.healthy
}

import { oracleAbi } from '../../src/abis.ts'
async function priceAt(ep: Ep, block: number): Promise<string | null> {
  const m = registry.get(ep.market as Hex)
  if (!m) return null
  try {
    const v = await rpc.client.readContract({ address: m.params.oracle, abi: oracleAbi, functionName: 'price', blockNumber: BigInt(block) })
    return String(v)
  } catch { return null }
}
async function trigger(ep: Ep, firstBad: number) {
  const [a, b] = await Promise.all([priceAt(ep, firstBad - 1), priceAt(ep, firstBad)])
  return a === null || b === null ? 'unknown' : a === b ? 'no_price_change(accrual_or_position_change)' : (BigInt(b) < BigInt(a) ? 'price_down' : 'price_up')
}
async function firstUnhealthy(ep: Ep) {
  const r = await firstUnhealthy0(ep)
  const fb = r.status === 'same_block' ? ep.block : (r as { firstUnhealthyBlock?: number }).firstUnhealthyBlock
  return fb ? { ...r, trigger: await trigger(ep, fb) } : r
}
async function firstUnhealthy0(ep: Ep) {
  const L = ep.block
  const u1 = await unhealthyAt(ep, L - 1)
  if (u1 === null) return { status: 'unreadable' }
  if (!u1) return { status: 'same_block', blocksBefore: 0 }
  // exponential back-off to find a healthy block, then binary search
  let good = -1, bad = L - 1, step = 2
  while (step <= 1 << 16) {
    const b = L - step
    const u = await unhealthyAt(ep, b)
    if (u === null) return { status: 'unreadable_at', block: b }
    if (!u) { good = b; break }
    bad = b; step *= 2
  }
  if (good < 0) return { status: 'unhealthy_beyond', blocksBefore: L - bad }
  while (bad - good > 1) {
    const mid = Math.floor((good + bad) / 2)
    const u = await unhealthyAt(ep, mid)
    if (u === null) return { status: 'unreadable_at', block: mid }
    if (u) bad = mid; else good = mid
  }
  return { status: 'found', firstUnhealthyBlock: bad, blocksBefore: L - bad }
}

// stratified order: interleave so a partial run is still a fair sample
const order = eps.map((e, i) => ({ e, k: (i * 2654435761) % 4294967296 })).sort((a, b) => a.k - b.k).map((x) => x.e).sort((a, b) => Number((flags[a.market]?.flag ?? 'svr') === 'svr') - Number((flags[b.market]?.flag ?? 'svr') === 'svr')).slice(0, limit)
let n = 0
const CONC = 3
async function worker(queue: Ep[]) {
  for (;;) {
    const ep = queue.shift()
    if (!ep) return
    const key = `${ep.market}:${ep.borrower}:${ep.block}`
    if (done[key]) continue
    try {
      done[key] = { ...(await firstUnhealthy(ep)), flag: flags[ep.market]?.flag ?? 'unlisted' }
    } catch (e) {
      done[key] = { status: 'error', error: String(e).slice(0, 200) }
    }
    if (++n % 25 === 0) { writeFileSync(outPath, JSON.stringify(done)); console.log(n, JSON.stringify(rpc.stats())) }
  }
}
const q = [...order]
await Promise.all(Array.from({ length: CONC }, () => worker(q)))
writeFileSync(outPath, JSON.stringify(done))
console.log('done', Object.keys(done).length)
