import { createPublicClient, http, parseAbi } from "viem";
import { base } from "viem/chains";
const c = createPublicClient({ chain: base, transport: http("https://mainnet.base.org", { retryCount: 3, retryDelay: 1500 }) });
const ATLAS = "0x583dcFef0D240DC80753F0F0B26513feE27D9B77" as const;
const DC = "0xa5E1a36938769cbd5a26f5e19D8FCB379f597c83" as const;
const tries: [`0x${string}`, string][] = [
  [ATLAS, "function ESCROW_DURATION() view returns (uint256)"],
  [DC, "function getSolverGasLimit() view returns (uint32)"],
  [DC, "function getBidFormat(bytes) view returns (address)"],
  [DC, "function getDAppSignatory() view returns (address)"],
];
for (const [a, s] of tries) {
  const abi = parseAbi([s]); const fn = (abi[0] as any).name;
  try { const args = (abi[0] as any).inputs.length ? ["0x"] : []; console.log(a, s, "->", String(await c.readContract({ address: a, abi, functionName: fn, args } as any))); }
  catch (e) { console.log(a, s, "-> n/a", (e as Error).message.split("\n")[0].slice(0, 120)); }
  await new Promise((r) => setTimeout(r, 300));
}
