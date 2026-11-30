// Recover the Liquidate events behind the rows the API counts but hides, by
// scanning block receipts at the located timestamps.
import { readFileSync, writeFileSync } from 'node:fs'
import { createPublicClient, http, parseAbi, decodeEventLog, toEventSelector, type Hex } from 'viem'
import { base } from 'viem/chains'

const DIR = 'data'
const MORPHO = '0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb'
const abi = parseAbi([
  'event Liquidate(bytes32 indexed id, address indexed caller, address indexed borrower, uint256 repaidAssets, uint256 repaidShares, uint256 seizedAssets, uint256 badDebtAssets, uint256 badDebtShares)',
])
const TOPIC = toEventSelector(abi[0])
const client = createPublicClient({ chain: base, transport: http('https://mainnet.base.org', { retryCount: 6, retryDelay: 800 }) })
const hidden: { timestamp: number; hidden: number }[] = JSON.parse(readFileSync(`${DIR}/b-hidden.json`, 'utf8'))
const raw = JSON.parse(readFileSync(`${DIR}/b-raw.json`, 'utf8'))
const known = new Set(raw.items.map((r: any) => `${r.txHash.toLowerCase()}:${r.logIndex}`))

const tsOf = async (n: bigint) => Number((await client.getBlock({ blockNumber: n })).timestamp)
async function firstBlockAtOrAfter(t: number): Promise<bigint> {
  let lo = 56_000_000n, hi = await client.getBlockNumber()
  while (lo < hi) {
    const mid = (lo + hi) / 2n
    if ((await tsOf(mid)) < t) lo = mid + 1n
    else hi = mid
  }
  return lo
}

const out: any[] = []
for (const h of hidden) {
  const start = await firstBlockAtOrAfter(h.timestamp)
  for (let n = start; ; n++) {
    const blk = await client.getBlock({ blockNumber: n })
    if (Number(blk.timestamp) !== h.timestamp) break
    const receipts: any[] = await client.request({ method: 'eth_getBlockReceipts' as any, params: [`0x${n.toString(16)}`] as any })
    for (const rc of receipts) {
      for (const log of rc.logs) {
        if (log.address.toLowerCase() !== MORPHO || log.topics[0] !== TOPIC) continue
        const ev = decodeEventLog({ abi, data: log.data, topics: log.topics }) as any
        const key = `${rc.transactionHash.toLowerCase()}:${Number(log.logIndex)}`
        out.push({
          txHash: rc.transactionHash, blockNumber: Number(n), logIndex: Number(log.logIndex), timestamp: h.timestamp,
          inApi: known.has(key), marketId: ev.args.id as Hex, caller: ev.args.caller, borrower: ev.args.borrower,
          repaidAssets: ev.args.repaidAssets.toString(), repaidShares: ev.args.repaidShares.toString(),
          seizedAssets: ev.args.seizedAssets.toString(), badDebtAssets: ev.args.badDebtAssets.toString(),
          badDebtShares: ev.args.badDebtShares.toString(), txFrom: rc.from, txTo: rc.to,
        })
      }
    }
  }
}
console.log('found', out.length, 'notInApi', out.filter((o) => !o.inApi).length)
console.log(JSON.stringify(out.filter((o) => !o.inApi).map((o) => [o.txHash, o.marketId, o.repaidAssets, o.seizedAssets, o.caller]), null, 0))
writeFileSync(`${DIR}/b-recovered.json`, JSON.stringify(out, null, 1))
