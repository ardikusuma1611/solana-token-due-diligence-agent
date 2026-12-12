# Solana Token Due-Diligence Agent

A read-only research agent for Solana long-tail tokens. Give it a token and it
produces a short due-diligence memo in which **every figure traces to its
source field** — and anything it could not verify is labelled `UNKNOWN`
instead of being estimated. It never connects a wallet, signs, or trades.

Built during the Long Tail hackathon window (from 1 Dec 2026) for the
**AI Agents with CoinGecko Data** track.

## Run the offline demo (no key needed)

```bash
python3 src/agent.py --fixture fixtures/demo_token.json
python3 -m unittest discover -s tests -v
```

The fixture is a fictional token, clearly labelled as demo data, so judges can
run the full pipeline deterministically without credentials.

## Compare several tokens (batch screening)

Repeat `--fixture` offline, or `--mint` live, to screen several tokens at
once. The output opens with a table ranked by risk flags (fewest FAIL, then
WARN, then UNKNOWN first — missing data never looks clean), followed by each
token's full memo. It is a screening order for deeper review, not a ranking
of investment quality.

```bash
python3 src/agent.py --fixture fixtures/demo_token.json \
                     --fixture fixtures/demo_token_risky.json
python3 src/agent.py --mint <MINT_A> --mint <MINT_B> --out comparison.md
```

## Machine-readable output for other agents

Add `--json` to any mode to get a JSON evidence bundle instead of Markdown:
ranked reports with verdict, flag counts, metrics, and every finding's level,
evidence, and source field. Missing metrics stay `null` and their checks stay
`UNKNOWN`, so a consuming agent or script sees the gaps explicitly instead of
a guessed number.

```bash
python3 src/agent.py --mint <MINT_A> --mint <MINT_B> --json --out bundle.json
```

## Run live

```bash
cp .env.example .env   # fill COINGECKO_API_KEY locally; never commit it
export $(grep -v '^#' .env | xargs)
python3 src/agent.py --coin-id solana --mint <SOLANA_MINT_ADDRESS> --out memo.md
```

## How CoinGecko API is used

- Live mode calls the CoinGecko REST API (`/coins/{id}`) for price, market
  cap, 24h volume, and 24h change, using the pro host for Analyst/hackathon
  keys and the demo host otherwise (`COINGECKO_PLAN`).
- `--mint <address>` calls the CoinGecko onchain endpoints
  (`/onchain/networks/solana/tokens/{address}?include=top_pools` for price,
  volume, and pool reserves summed as liquidity, plus
  `/onchain/networks/solana/tokens/{address}/info` for top-10 holder
  distribution). Response mapping is unit-tested; any field the API does not
  return stays `UNKNOWN` rather than being fabricated. Live-verified
  2026-12-12 with the hackathon Analyst key (see Screenshots below).
- CoinGecko data is attributed in every memo. No API key is committed;
  `.env.example` contains placeholders only.

## How Solana is used

- Read-only Solana JSON-RPC (`getAccountInfo`, `getTokenSupply`) verifies the
  mint account exists and reads its supply — no wallet, signing, or funds.
- The risk rules target Solana long-tail failure modes: thin DEX liquidity,
  top-10 holder concentration, live mint/freeze authority, single-pool
  venue concentration, and volume/liquidity churn.

## Rules (transparent, deterministic)

| Check | FAIL | WARN |
|---|---|---|
| Liquidity | < $10k | < $100k |
| Volume / liquidity (24h) | — | > 3x |
| Top-10 holders | ≥ 50% | ≥ 30% |
| Mint / freeze authority | still active | — |
| 24h move | — | \|move\| ≥ 50% |
| DEX pools | 0 | 1 |

Verdict: any FAIL → AVOID; ≥2 WARN → CAUTION; WARN/UNKNOWN → REVIEW;
otherwise NO HARD FLAGS FOUND. A clean memo is not a buy signal.

## Screenshots

![Demo memo from the fictional fixture](docs/screenshot-demo-memo.png)

![Transparent risk rules](docs/screenshot-rules.png)

![Live USDC memo from CoinGecko onchain data](docs/screenshot-live-usdc.png)

Live-verified 2026-12-12 against USDC on Solana (`examples/live_usdc_memo.md`):
liquidity, volume, top-10 holder share, mint/freeze authority, 24h move and pool
count all populated from CoinGecko onchain endpoints, plus read-only Solana RPC
mint/supply checks. Note the demo nuance: USDC is issuer-controlled, so active
mint/freeze authority is expected for a regulated stablecoin — the agent flags
it transparently and the human decides with context.

## Limits

Not financial advice. Contract verification, team, vesting/unlocks, and
socials still need human review; the agent's job is to make the first pass
fast, grounded, and honest about what it does not know.
