import { createPublicClient, http, parseAbi } from 'viem';
import { base } from 'viem/chains';
const c = createPublicClient({ chain: base, transport: http('https://mainnet.base.org') });
const proxies: Record<string, `0x${string}`> = {
  'ETH/USD Shared SVR': '0x50015f8b17fb2C290Dde41fDc246ed0dcEE93a8b',
  'BTC/USD Shared SVR': '0xC01502b887D09B0f329981764268fC32a94cB453',
  'ETH/USD Compound SVR': '0x5731Ae06077c79A3B292498940211E0aE7130bd3',
  'BTC/USD Aave SVR': '0x32F587986D3fb47601157c19615d568BeD0BCabc',
  'CBBTC/USD Compound SVR': '0x10509b4053385b49145Fab2D6B1c58e96Eac5b79',
};
const abi = parseAbi([
  'function aggregator() view returns (address)',
  'function getCutoffTime() view returns (uint32)',
  'function s_cutoffTime() view returns (uint32)',
  'function cutoffTime() view returns (uint32)',
  'function typeAndVersion() view returns (string)',
  'function getMaxSyncIterations() view returns (uint32)',
]);
for (const [name, p] of Object.entries(proxies)) {
  const agg = await c.readContract({ address: p, abi, functionName: 'aggregator' });
  const out: any = { name, proxy: p, agg };
  for (const fn of ['typeAndVersion', 'getCutoffTime', 's_cutoffTime', 'cutoffTime'] as const) {
    try { out[fn] = String(await c.readContract({ address: agg, abi, functionName: fn })); } catch (e: any) { out[fn] = 'ERR'; }
  }
  console.log(JSON.stringify(out));
}
