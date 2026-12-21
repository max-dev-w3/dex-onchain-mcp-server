import os
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

mcp = MCPServer("dex-onchain-mcp")

READ_ONLY_ANNOTATIONS = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)

DEXSCREENER_BASE = "https://api.dexscreener" + ".com"
DEFAULT_RPC_URL = os.getenv("EVM_RPC_URL", "https://ethereum-rpc.publicnode" + ".com")
HTTP_TIMEOUT = 12.0


async def _get_json(url: str) -> Any:
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        resp = await client.get(url, headers={"Accept": "application/json"})
        resp.raise_for_status()
        return resp.json()


def _format_pair(pair: dict[str, Any]) -> dict[str, Any]:
    base = pair.get("baseToken") or {}
    quote = pair.get("quoteToken") or {}
    liq = pair.get("liquidity") or {}
    vol = pair.get("volume") or {}
    return {
        "chain": pair.get("chainId"),
        "dex": pair.get("dexId"),
        "pair_address": pair.get("pairAddress"),
        "symbol": f"{base.get('symbol', '?')}/{quote.get('symbol', '?')}",
        "price_usd": pair.get("priceUsd"),
        "liquidity_usd": liq.get("usd", 0.0),
        "volume_24h_usd": vol.get("h24", 0.0),
        "url": pair.get("url"),
    }


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
async def search_dex_pairs(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Search active DEX trading pairs by token symbol, name, or contract address."""
    clean_q = query.strip()
    if not clean_q:
        return []
    url = f"{DEXSCREENER_BASE}/latest/dex/search?q={clean_q}"
    data = await _get_json(url)
    pairs = data.get("pairs") or []
    sorted_pairs = sorted(
        pairs,
        key=lambda p: float((p.get("liquidity") or {}).get("usd") or 0.0),
        reverse=True,
    )
    return [_format_pair(p) for p in sorted_pairs[: max(1, min(limit, 15))]]


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
async def get_token_liquidity(chain_id: str, token_address: str, min_liquidity_usd: float = 1000.0) -> dict[str, Any]:
    """Get top DEX liquidity pools for a token on a specific chain."""
    chain = chain_id.strip().lower()
    addr = token_address.strip()
    url = f"{DEXSCREENER_BASE}/token-pairs/v1/{chain}/{addr}"
    raw_pairs = await _get_json(url)

    pairs = raw_pairs if isinstance(raw_pairs, list) else (raw_pairs.get("pairs") or [])
    filtered = [
        _format_pair(p)
        for p in pairs
        if float((p.get("liquidity") or {}).get("usd") or 0.0) >= min_liquidity_usd
    ]
    filtered.sort(key=lambda x: float(x.get("liquidity_usd") or 0.0), reverse=True)
    total_liq = round(sum(float(x.get("liquidity_usd") or 0.0) for x in filtered), 2)

    return {
        "chain": chain,
        "token_address": addr,
        "pools_count": len(filtered),
        "total_liquidity_usd": total_liq,
        "top_pools": filtered[:5],
    }


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
async def get_wallet_and_gas(wallet_address: str, rpc_url: str = DEFAULT_RPC_URL) -> dict[str, Any]:
    """Fetch native EVM wallet balance and current network gas price via JSON-RPC."""
    addr = wallet_address.strip()
    payload = [
        {"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]},
        {"jsonrpc": "2.0", "id": 2, "method": "eth_gasPrice", "params": []},
    ]
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        resp = await client.post(rpc_url, json=payload)
        resp.raise_for_status()
        results = resp.json()

    by_id = {item.get("id"): item for item in results} if isinstance(results, list) else {}
    bal_hex = (by_id.get(1) or {}).get("result", "0x0")
    gas_hex = (by_id.get(2) or {}).get("result", "0x0")

    return {
        "wallet_address": addr,
        "rpc_url": rpc_url,
        "balance_native": round(int(bal_hex, 16) / 10**18, 6),
        "gas_price_gwei": round(int(gas_hex, 16) / 10**9, 3),
    }


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
