// Read-only: pull Base Morpho liquidations in the observation window and summarise liquidator concentration.
import { writeFileSync } from "node:fs";

const API = "https://api.morpho.org/graphql";
const FROM = 1794558745;
const TO = 1795036986;
const OUT = "data/liquidations_window.json";

const q = (first: number, skip: number) => `{
  marketTransactions(first:${first}, skip:${skip}, orderBy: Timestamp, orderDirection: Asc, where:{chainId_in:[8453], type_in:[Liquidation], timestamp_gte:${FROM}, timestamp_lte:${TO}}) {
    pageInfo { countTotal count }
    items { txHash blockNumber timestamp
      market { marketId listed lltv loanAsset{symbol decimals price{usd}} collateralAsset{symbol decimals price{usd}} oracle{address} }
      user { address }
      data { ... on MarketTransactionLiquidationData { liquidator repaidAssets seizedAssets badDebtAssets } } }
  }
}`;

async function post(body: string, attempt = 0): Promise<any> {
  const r = await fetch(API, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ query: body }) });
  const j = await r.json();
  if (j.errors) {
    if (attempt < 3) { await new Promise((s) => setTimeout(s, 2000 * (attempt + 1))); return post(body, attempt + 1); }
    throw new Error(JSON.stringify(j.errors).slice(0, 400));
  }
  return j.data;
}

async function main() {
  const first = 1000;
  const all: any[] = [];
  let total = 0;
  for (let skip = 0; ; skip += first) {
    const d = await post(q(first, skip));
    const mt = d.marketTransactions;
    total = mt.pageInfo.countTotal;
    all.push(...mt.items);
    console.log(`skip=${skip} got=${mt.items.length} countTotal=${total}`);
    if (skip + first >= total) break;
    await new Promise((s) => setTimeout(s, 500));
  }
  const uniq = new Map(all.map((x) => [`${x.txHash}:${x.user.address}:${x.market.marketId}`, x]));
  writeFileSync(OUT, JSON.stringify([...uniq.values()]));
  const rows = [...uniq.values()];
  const byLiq = new Map<string, { n: number; usd: number; txs: Set<string> }>();
  let totUsd = 0;
  for (const x of rows) {
    const p = x.market.loanAsset.price?.usd ?? 0;
    const usd = (Number(x.data.repaidAssets) / 10 ** x.market.loanAsset.decimals) * p;
    totUsd += usd;
    const k = x.data.liquidator.toLowerCase();
    const e = byLiq.get(k) ?? { n: 0, usd: 0, txs: new Set() };
    e.n++; e.usd += usd; e.txs.add(x.txHash); byLiq.set(k, e);
  }
  const sorted = [...byLiq.entries()].sort((a, b) => b[1].usd - a[1].usd);
  console.log(`rows=${rows.length} (countTotal=${total}) distinctLiquidators=${byLiq.size} repaidUSD(current prices)=${totUsd.toFixed(0)}`);
  let cum = 0;
  for (const [k, v] of sorted.slice(0, 12)) {
    cum += v.usd;
    console.log(`${k} rows=${v.n} txs=${v.txs.size} repaidUSD=${v.usd.toFixed(0)} share=${((100 * v.usd) / totUsd).toFixed(1)}% cum=${((100 * cum) / totUsd).toFixed(1)}%`);
  }
  const small = rows.filter((x) => (Number(x.data.repaidAssets) / 10 ** x.market.loanAsset.decimals) * (x.market.loanAsset.price?.usd ?? 0) <= 1000);
  const smallLiq = new Set(small.map((x) => x.data.liquidator.toLowerCase()));
  console.log(`rows with repaid <= $1000 (current prices): ${small.length}, distinct liquidators among them: ${smallLiq.size}`);
}
main();
