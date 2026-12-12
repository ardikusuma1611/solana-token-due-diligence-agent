# Token Due-Diligence Memo — Demo Longtail Token (DLT)

Generated: 2026-12-11T22:54:52+00:00 (UTC)  
Verdict: **CAUTION — multiple soft risk flags**

## Findings (every figure traces to its source field)

| Level | Check | Evidence | Source |
|---|---|---|---|
| WARN | Liquidity | $85,000 — thin for size | `market.liquidity_usd` |
| PASS | Volume/liquidity | 1.41x in 24h | `market.volume_24h_usd / market.liquidity_usd` |
| WARN | Holder concentration | Top 10 hold 38.5% | `onchain.top10_holder_pct` |
| PASS | Mint authority | Renounced / not set | `security.mint_authority_active` |
| UNKNOWN | Freeze authority | Not verified on-chain | `security.freeze_authority_active` |
| PASS | 24h move | +12.4% | `market.price_change_24h_pct` |
| PASS | DEX pools | 3 pools | `onchain.pool_count` |

## Decision log

- Read-only research only: no wallet connection, signing, or trading.
- Missing inputs stay UNKNOWN; the agent never estimates a figure.
- A clean memo is not a buy signal. Verify contract, team, and unlocks separately.

Data attribution: Offline fixture — fictional demo token, not market data

_Not financial advice._
