// Read-only probe: find SVR DualAggregator fallback cutoff on Base. eth_call only.
import { createPublicClient, http, parseAbi, type Address } from "viem";
import { base } from "viem/chains";

const client = createPublicClient({ chain: base, transport: http("https://mainnet.base.org", { retryCount: 3, retryDelay: 1500 }) });

const proxies: Record<string, Address> = {
  "ETH/USD shared-svr-2 proxy": "0x50015f8b17fb2C290Dde41fDc246ed0dcEE93a8b",
  "BTC/USD shared-svr-2 proxy": "0xC01502b887D09B0f329981764268fC32a94cB453",
  "ETH/USD aave-svr proxy": "0xa4250cE1aA15Ff4cb5E5a8655293b65694e436Ed",
  "ETH/USD compound shared-svr proxy": "0x5731Ae06077c79A3B292498940211E0aE7130bd3",
};

const candidates = [
  "function getCutoffTime() view returns (uint32)",
  "function cutoffTime() view returns (uint32)",
  "function s_cutoffTime() view returns (uint32)",
  "function getCutoffTime() view returns (uint256)",
  "function getMaxSyncIterations() view returns (uint32)",
  "function typeAndVersion() view returns (string)",
  "function getSecondaryProxy() view returns (address)",
  "function getPrimaryProxy() view returns (address)",
];

async function main() {
  for (const [name, proxy] of Object.entries(proxies)) {
    let agg: Address | undefined;
    try {
      agg = await client.readContract({ address: proxy, abi: parseAbi(["function aggregator() view returns (address)"]), functionName: "aggregator" });
    } catch (e) { console.log(name, "aggregator() failed", (e as Error).message.split("\n")[0]); continue; }
    console.log(`\n${name} proxy=${proxy} aggregator=${agg}`);
    for (const sig of candidates) {
      const abi = parseAbi([sig]);
      const fn = (abi[0] as { name: string }).name;
      try {
        const r = await client.readContract({ address: agg, abi, functionName: fn as never });
        console.log(`  ${sig} -> ${String(r)}`);
      } catch { /* not present */ }
      await new Promise((r) => setTimeout(r, 250));
    }
  }
}
main();
