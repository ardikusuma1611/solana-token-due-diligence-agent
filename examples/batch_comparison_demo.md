# Token Due-Diligence Comparison — ranked by risk flags

Fewest FAIL, then WARN, then UNKNOWN first. This is a screening
order for deeper review, not a ranking of investment quality.

| Rank | Token | Verdict | FAIL | WARN | UNKNOWN | Liquidity (USD) | Top-10 holders |
|---|---|---|---|---|---|---|---|
| 1 | Demo Longtail Token (DLT) | CAUTION | 0 | 2 | 1 | $85,000 | 38.5% |
| 2 | Demo Risky Token (DRT) | AVOID | 4 | 3 | 0 | $4,200 | 71.2% |

Data attribution: Offline fixture — fictional demo token, not market data

_Not financial advice._

---

# Token Due-Diligence Memo — Demo Longtail Token (DLT)

Generated: 2026-12-12T00:51:52+00:00 (UTC)  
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

# Token Due-Diligence Memo — Demo Risky Token (DRT)

Generated: 2026-12-12T00:51:52+00:00 (UTC)  
Verdict: **AVOID — at least one hard risk flag**

## Findings (every figure traces to its source field)

| Level | Check | Evidence | Source |
|---|---|---|---|
| FAIL | Liquidity | $4,200 — exits can move price violently | `market.liquidity_usd` |
| WARN | Volume/liquidity | 6.19x in 24h — churn/wash-trading risk | `market.volume_24h_usd / market.liquidity_usd` |
| FAIL | Holder concentration | Top 10 hold 71.2% | `onchain.top10_holder_pct` |
| FAIL | Mint authority | Still active — supply/accounts can be controlled | `security.mint_authority_active` |
| FAIL | Freeze authority | Still active — supply/accounts can be controlled | `security.freeze_authority_active` |
| WARN | 24h move | -68.0% — explain before acting | `market.price_change_24h_pct` |
| WARN | DEX pools | Single pool — venue concentration | `onchain.pool_count` |

## Decision log

- Read-only research only: no wallet connection, signing, or trading.
- Missing inputs stay UNKNOWN; the agent never estimates a figure.
- A clean memo is not a buy signal. Verify contract, team, and unlocks separately.

Data attribution: Offline fixture — fictional demo token, not market data

_Not financial advice._
