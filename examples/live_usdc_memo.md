# Token Due-Diligence Memo — USD Coin (USDC)

Generated: 2026-12-11T23:44:24+00:00 (UTC)  
Verdict: **AVOID — at least one hard risk flag**

## Findings (every figure traces to its source field)

| Level | Check | Evidence | Source |
|---|---|---|---|
| PASS | Liquidity | $295,956,185 | `market.liquidity_usd` |
| PASS | Volume/liquidity | 1.71x in 24h | `market.volume_24h_usd / market.liquidity_usd` |
| WARN | Holder concentration | Top 10 hold 42.3% | `onchain.top10_holder_pct` |
| FAIL | Mint authority | Still active — supply/accounts can be controlled | `security.mint_authority_active` |
| FAIL | Freeze authority | Still active — supply/accounts can be controlled | `security.freeze_authority_active` |
| PASS | 24h move | +0.2% | `market.price_change_24h_pct` |
| PASS | DEX pools | 3 pools | `onchain.pool_count` |

## Decision log

- Read-only research only: no wallet connection, signing, or trading.
- Missing inputs stay UNKNOWN; the agent never estimates a figure.
- A clean memo is not a buy signal. Verify contract, team, and unlocks separately.

Data attribution: CoinGecko API (onchain token data, top pools, token info)

_Not financial advice._
