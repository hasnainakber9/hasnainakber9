// Locate rows the API counts (countTotal) but does not return, by bisecting the
// time window on countTotal vs the timestamps of rows actually returned.
import { readFileSync, writeFileSync } from 'node:fs'

const DIR = 'data'
const raw = JSON.parse(readFileSync(`${DIR}/b-raw.json`, 'utf8'))
const ts: number[] = raw.items.map((r: any) => Number(r.timestamp))
const FROM = 1794558745
const TO = 1795036986

async function count(a: number, b: number): Promise<number> {
  const query = `{ marketTransactions(first: 1, skip: 0, where:{chainId_in:[8453], type_in:[Liquidation], timestamp_gte:${a}, timestamp_lte:${b}}) { pageInfo{countTotal} } }`
  for (let i = 0; i < 6; i++) {
    try {
      const r = await fetch('https://api.morpho.org/graphql', {
        method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ query }),
      })
      const j = await r.json()
      if (j.errors) throw new Error(JSON.stringify(j.errors))
      return j.data.marketTransactions.pageInfo.countTotal
    } catch (e) {
      await new Promise((r) => setTimeout(r, 500 * 2 ** i))
    }
  }
  throw new Error('count failed')
}
const have = (a: number, b: number) => ts.filter((t) => t >= a && t <= b).length

const hidden: { timestamp: number; hidden: number }[] = []
let calls = 0
async function bisect(a: number, b: number, known?: number): Promise<void> {
  const c = known ?? (calls++, await count(a, b))
  const miss = c - have(a, b)
  if (miss <= 0) return
  if (a === b) { hidden.push({ timestamp: a, hidden: miss }); return }
  const m = Math.floor((a + b) / 2)
  calls++
  const left = await count(a, m)
  await bisect(a, m, left)
  await bisect(m + 1, b, c - left)
}
await bisect(FROM, TO)
console.log('calls', calls, 'hidden', hidden.reduce((s, h) => s + h.hidden, 0), hidden)
writeFileSync(`${DIR}/b-hidden.json`, JSON.stringify(hidden, null, 1))
