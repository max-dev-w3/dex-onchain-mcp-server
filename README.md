# DEX & On-Chain MCP Server (`dex-onchain-mcp-server`)
[![M8ven Score](https://m8ven.ai/badge/mcp/max-dev-w3-dex-onchain-mcp-server-3wy7kj?v=b5613f466be4ca677285c3c248ac807b)](https://m8ven.ai/mcp/max-dev-w3-dex-onchain-mcp-server-3wy7kj?s=readme)

Lightweight, zero-API-key **Model Context Protocol (MCP)** server in Python (`MCPServer` + `httpx`) that equips AI agents (`Claude`, `Cursor`, custom LLM agents) with real-time DEX market data, pool liquidity checks, and EVM wallet/gas telemetry.

## Available MCP Tools

1. **`search_dex_pairs(query, limit=5)`** — searches active DEX trading pairs across chains by ticker, name, or token address and ranks results by USD liquidity.
2. **`get_token_liquidity(chain_id, token_address, min_liquidity_usd=1000.0)`** — aggregates top DEX pools and total USD liquidity for a token on a target chain (`ethereum`, `base`, `arbitrum`, `solana`, `bsc`).
3. **`get_wallet_and_gas(wallet_address, rpc_url=...)`** — executes batched JSON-RPC calls (`eth_getBalance`, `eth_gasPrice`) to return native wallet balance and current gas price in Gwei.

## Quickstart & Testing

```bash
pip install -r requirements.txt
pytest -v
python server.py
```

### Claude Desktop / MCP Client Config Example

```json
{
  "mcpServers": {
    "dex-onchain": {
      "command": "python",
      "args": ["C:/dev/dex-onchain-mcp-server/server.py"]
    }
  }
}
```
