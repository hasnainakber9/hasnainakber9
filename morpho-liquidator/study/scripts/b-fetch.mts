// Method B step 1: pull every Base liquidation in the window from the Morpho API.
import { writeFileSync } from 'node:fs'

const OUT = 'data/b-raw.json'
const FROM = 1794558745
const TO = 1795036986
const PAGE = 1000

const q = (skip: number) => `{
  marketTransactions(first: ${PAGE}, skip: ${skip}, orderBy: Timestamp, orderDirection: Asc,
    where:{chainId_in:[8453], type_in:[Liquidation], timestamp_gte:${FROM}, timestamp_lte:${TO}}) {
    pageInfo{countTotal count}
    items{ txHash blockNumber txIndex logIndex timestamp
      market{ marketId listed lltv loanAsset{address symbol decimals price{usd}} collateralAsset{address symbol decimals price{usd}} oracle{address} }
      user{address}
      data{ ... on MarketTransactionLiquidationData { liquidator repaidAssets repaidShares seizedAssets badDebtAssets badDebtShares } } }
  } }`

async function gql(query: string): Promise<any> {
  for (let a = 0; a < 6; a++) {
    try {
      const r = await fetch('https://api.morpho.org/graphql', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ query }),
      })
      const j = await r.json()
      if (j.errors) throw new Error(JSON.stringify(j.errors).slice(0, 400))
      return j.data
    } catch (e) {
      console.error('retry', a, String(e).slice(0, 200))
      await new Promise((r) => setTimeout(r, 1000 * 2 ** a))
    }
  }
  throw new Error('gql failed')
}

const all: any[] = []
let total = -1
for (let skip = 0; ; skip += PAGE) {
  const d = (await gql(q(skip))).marketTransactions
  total = d.pageInfo.countTotal
  all.push(...d.items)
  console.log('skip', skip, 'got', d.items.length, 'countTotal', total)
  if (skip + PAGE >= total) break
}
const keys = new Set(all.map((r) => `${r.txHash}:${r.logIndex}`))
console.log('rows', all.length, 'unique', keys.size, 'countTotal', total)
writeFileSync(OUT, JSON.stringify({ countTotal: total, fetchedAt: new Date().toISOString(), items: all }))
