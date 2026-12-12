# Demo script (≤3 minutes) & submission checklist

## Video script
- 0:00–0:20 Problem: long-tail Solana tokens are bought on vibes; liquidity,
  holder concentration, and live mint authority hide in different tools.
- 0:20–0:50 Run the offline fixture demo; show the memo, verdict CAUTION, and
  every figure tracing to its source field. Point at the UNKNOWN line: the
  agent refuses to invent data.
- 0:50–1:30 Live run with a real Solana mint (`--mint`): CoinGecko onchain
  token data + top pools + holder distribution, plus read-only Solana RPC
  mint/supply check. Show attribution line. No wallet, no signing.
- 1:30–2:05 Batch + JSON: repeat `--mint` to screen several tokens in one
  ranked risk table, then rerun with `--json` to show the machine-readable
  evidence bundle another agent can consume (UNKNOWNs preserved, not filled).
- 2:05–2:30 Rules table: thresholds are transparent and deterministic; any
  FAIL → AVOID. Unit tests passing on screen (7 tests).
- 2:30–3:00 Who uses it next week: traders/researchers doing first-pass
  screening before deeper work. Limits stated honestly; not financial advice.

## Submission checklist (verify each on the official listing before submitting)
- [x] Complimentary Analyst API key claimed before 13 Dec 2026 06:59 WIB (Owner form).
- [x] Live `--mint` run verified with the key; screenshots/GIFs added to README (no keys visible).
- [ ] Public GitHub repo pushed; `.env` NOT committed; `.env.example` present.
- [ ] Demo video ≤3 min public (YouTube/Loom/X).
- [x] README: setup, How CoinGecko API is used, How Solana is used, attribution, 3 screenshots.
- [ ] Submit on Superteam Earn before the official deadline (verify exact hour on listing).
- [ ] One project, one track. No fabricated results.
