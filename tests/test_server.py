from unittest.mock import AsyncMock, MagicMock, patch
import pytest
import server


@pytest.mark.asyncio
async def test_search_dex_pairs_sorts_by_liquidity():
    mock_payload = {
        "pairs": [
            {
                "chainId": "ethereum",
                "dexId": "uniswap",
                "pairAddress": "0x111",
                "baseToken": {"symbol": "AAA"},
                "quoteToken": {"symbol": "USDC"},
                "priceUsd": "1.25",
                "liquidity": {"usd": 5000.0},
                "volume": {"h24": 12000.0},
                "url": "https://dexscreener.com",
            },
            {
                "chainId": "base",
                "dexId": "aerodrome",
                "pairAddress": "0x222",
                "baseToken": {"symbol": "AAA"},
                "quoteToken": {"symbol": "WETH"},
                "priceUsd": "1.26",
                "liquidity": {"usd": 85000.0},
                "volume": {"h24": 310000.0},
                "url": "https://dexscreener.com",
            },
        ]
    }
    with patch("server._get_json", new=AsyncMock(return_value=mock_payload)):
        res = await server.search_dex_pairs("AAA", limit=2)
    assert len(res) == 2
    assert res[0]["pair_address"] == "0x222"
    assert res[0]["liquidity_usd"] == 85000.0


@pytest.mark.asyncio
async def test_get_token_liquidity_filters_small_pools():
    mock_pools = [
        {"chainId": "base", "dexId": "uniswap", "pairAddress": "0xA", "baseToken": {"symbol": "T"}, "quoteToken": {"symbol": "USDC"}, "liquidity": {"usd": 200.0}},
        {"chainId": "base", "dexId": "aerodrome", "pairAddress": "0xB", "baseToken": {"symbol": "T"}, "quoteToken": {"symbol": "WETH"}, "liquidity": {"usd": 45000.0}},
    ]
    with patch("server._get_json", new=AsyncMock(return_value=mock_pools)):
        res = await server.get_token_liquidity("base", "0xToken", min_liquidity_usd=1000.0)
    assert res["pools_count"] == 1
    assert res["total_liquidity_usd"] == 45000.0


@pytest.mark.asyncio
async def test_get_wallet_and_gas_parses_hex():
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = [
        {"jsonrpc": "2.0", "id": 1, "result": hex(2 * 10**18)},
        {"jsonrpc": "2.0", "id": 2, "result": hex(15 * 10**9)},
    ]
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post = AsyncMock(return_value=mock_resp)
    with patch("httpx.AsyncClient", return_value=mock_client):
        res = await server.get_wallet_and_gas("0x0000000000000000000000000000000000000001")
    assert res["balance_native"] == 2.0
    assert res["gas_price_gwei"] == 15.0