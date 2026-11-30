// Read-only: classify each window liquidation tx by its `to` address (Atlas SVR contract or not).
import { readFileSync, writeFileSync } from "node:fs";

const DIR = "data";
const ATLAS = "0x583dcfef0d240dc80753f0f0b26513fee27d9b77";
const RPC = "https://mainnet.base.org";
const rows: any[] = JSON.parse(readFileSync(`${DIR}/liquidations_window.json`, "utf8"));
const txs = [...new Set(rows.map((r) => r.txHash.toLowerCase()))];
console.log(`rows=${rows.length} uniqueTxs=${txs.length}`);

async function batch(hashes: string[], attempt = 0): Promise<any[]> {
  const body = hashes.map((h, i) => ({ jsonrpc: "2.0", id: i, method: "eth_getTransactionByHash", params: [h] }));
  try {
    const r = await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
    const j = await r.json();
    if (!Array.isArray(j) || j.some((x: any) => x.error)) throw new Error(JSON.stringify(j).slice(0, 200));
    return j.sort((a: any, b: any) => a.id - b.id).map((x: any) => x.result);
  } catch (e) {
    if (attempt < 5) { await new Promise((s) => setTimeout(s, 1500 * 2 ** attempt)); return batch(hashes, attempt + 1); }
    throw e;
  }
}

async function main() {
  const info = new Map<string, { to: string; from: string; tip: string | null; type: string }>();
  for (let i = 0; i < txs.length; i += 10) {
    const chunk = txs.slice(i, i + 10);
    const res = await batch(chunk);
    res.forEach((t, k) => info.set(chunk[k], { to: (t?.to ?? "").toLowerCase(), from: (t?.from ?? "").toLowerCase(), tip: t?.maxPriorityFeePerGas ?? null, type: t?.type ?? "" }));
    await new Promise((s) => setTimeout(s, 400));
  }
  writeFileSync(`${DIR}/liquidation_tx_to.json`, JSON.stringify(Object.fromEntries(info)));
  let atlasRows = 0, atlasUsd = 0, totUsd = 0, small = 0, smallAtlas = 0;
  const atlasTx = new Set<string>();
  const toCounts = new Map<string, number>();
  for (const r of rows) {
    const h = r.txHash.toLowerCase();
    const to = info.get(h)?.to ?? "";
    const usd = (Number(r.data.repaidAssets) / 10 ** r.market.loanAsset.decimals) * (r.market.loanAsset.price?.usd ?? 0);
    totUsd += usd;
    const isAtlas = to === ATLAS;
    if (isAtlas) { atlasRows++; atlasUsd += usd; atlasTx.add(h); }
    if (usd <= 1000) { small++; if (isAtlas) smallAtlas++; }
  }
  for (const h of txs) { const to = info.get(h)?.to ?? ""; toCounts.set(to, (toCounts.get(to) ?? 0) + 1); }
  console.log(`Atlas txs=${atlasTx.size}/${txs.length}; Atlas rows=${atlasRows}/${rows.length}; Atlas repaidUSD share=${((100 * atlasUsd) / totUsd).toFixed(1)}% (current prices)`);
  console.log(`rows repaid<=$1000: ${small}, of which via Atlas: ${smallAtlas}`);
  console.log("top tx.to targets:", [...toCounts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 10));
}
main();
