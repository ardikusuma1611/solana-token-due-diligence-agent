#!/usr/bin/env python3
"""Solana Token Due-Diligence Agent.

Read-only research agent built for the Long Tail: AI Agents with CoinGecko
Data track. It never trades, signs, or moves funds. Every figure in the memo
is copied from an input payload and labelled with its source field; missing
data is reported as UNKNOWN instead of being estimated.

Modes:
  --fixture fixtures/demo_token.json   Offline, deterministic demo.
  --coin-id <coingecko-id>             Live CoinGecko REST (needs API key).
  --mint <solana-mint-address>         Adds read-only Solana RPC checks.

Repeat --fixture or --mint to compare several tokens in one ranked
risk table (fewest hard flags first), followed by each full memo.
Add --json for a machine-readable evidence bundle other agents can
consume directly (same findings, sources, and UNKNOWNs as the memo).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

COINGECKO_PRO = "https://pro-api.coingecko.com/api/v3"
COINGECKO_DEMO = "https://api.coingecko.com/api/v3"
SOLANA_RPC_DEFAULT = "https://api.mainnet-beta.solana.com"


@dataclass
class Finding:
    level: str  # PASS | WARN | FAIL | UNKNOWN
    check: str
    evidence: str
    source: str


@dataclass
class Report:
    name: str
    symbol: str
    generated_at: str
    findings: list[Finding] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)

    @property
    def verdict(self) -> str:
        levels = [f.level for f in self.findings]
        if "FAIL" in levels:
            return "AVOID — at least one hard risk flag"
        if levels.count("WARN") >= 2:
            return "CAUTION — multiple soft risk flags"
        if "WARN" in levels or "UNKNOWN" in levels:
            return "REVIEW — incomplete or mixed evidence"
        return "NO HARD FLAGS FOUND — still not financial advice"


def _num(value):
    return value if isinstance(value, (int, float)) else None


def analyse(payload: dict) -> Report:
    """Apply transparent, deterministic rules to a normalised payload."""
    token = payload.get("token", {})
    market = payload.get("market", {})
    onchain = payload.get("onchain", {})
    security = payload.get("security", {})
    report = Report(
        name=str(token.get("name", "UNKNOWN")),
        symbol=str(token.get("symbol", "UNKNOWN")).upper(),
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        metrics={**market, **{f"onchain.{k}": v for k, v in onchain.items()}},
    )
    add = report.findings.append

    liquidity = _num(market.get("liquidity_usd"))
    if liquidity is None:
        add(Finding("UNKNOWN", "Liquidity", "No liquidity figure supplied", "market.liquidity_usd"))
    elif liquidity < 10_000:
        add(Finding("FAIL", "Liquidity", f"${liquidity:,.0f} — exits can move price violently", "market.liquidity_usd"))
    elif liquidity < 100_000:
        add(Finding("WARN", "Liquidity", f"${liquidity:,.0f} — thin for size", "market.liquidity_usd"))
    else:
        add(Finding("PASS", "Liquidity", f"${liquidity:,.0f}", "market.liquidity_usd"))

    volume = _num(market.get("volume_24h_usd"))
    if volume is None or liquidity in (None, 0):
        add(Finding("UNKNOWN", "Volume/liquidity", "Needs both 24h volume and liquidity", "market.volume_24h_usd"))
    else:
        ratio = volume / liquidity
        level = "WARN" if ratio > 3 else "PASS"
        add(Finding(level, "Volume/liquidity", f"{ratio:.2f}x in 24h" + (" — churn/wash-trading risk" if ratio > 3 else ""), "market.volume_24h_usd / market.liquidity_usd"))

    top10 = _num(onchain.get("top10_holder_pct"))
    if top10 is None:
        add(Finding("UNKNOWN", "Holder concentration", "Top-10 holder share not supplied", "onchain.top10_holder_pct"))
    elif top10 >= 50:
        add(Finding("FAIL", "Holder concentration", f"Top 10 hold {top10:.1f}%", "onchain.top10_holder_pct"))
    elif top10 >= 30:
        add(Finding("WARN", "Holder concentration", f"Top 10 hold {top10:.1f}%", "onchain.top10_holder_pct"))
    else:
        add(Finding("PASS", "Holder concentration", f"Top 10 hold {top10:.1f}%", "onchain.top10_holder_pct"))

    for key, label in (("mint_authority_active", "Mint authority"), ("freeze_authority_active", "Freeze authority")):
        value = security.get(key)
        if value is None:
            add(Finding("UNKNOWN", label, "Not verified on-chain", f"security.{key}"))
        elif value:
            add(Finding("FAIL", label, "Still active — supply/accounts can be controlled", f"security.{key}"))
        else:
            add(Finding("PASS", label, "Renounced / not set", f"security.{key}"))

    change = _num(market.get("price_change_24h_pct"))
    if change is None:
        add(Finding("UNKNOWN", "24h move", "No price-change figure supplied", "market.price_change_24h_pct"))
    elif abs(change) >= 50:
        add(Finding("WARN", "24h move", f"{change:+.1f}% — explain before acting", "market.price_change_24h_pct"))
    else:
        add(Finding("PASS", "24h move", f"{change:+.1f}%", "market.price_change_24h_pct"))

    pools = onchain.get("pool_count")
    if pools is None:
        add(Finding("UNKNOWN", "DEX pools", "Pool count not supplied", "onchain.pool_count"))
    elif pools == 0:
        add(Finding("FAIL", "DEX pools", "No pools found", "onchain.pool_count"))
    elif pools == 1:
        add(Finding("WARN", "DEX pools", "Single pool — venue concentration", "onchain.pool_count"))
    else:
        add(Finding("PASS", "DEX pools", f"{pools} pools", "onchain.pool_count"))
    return report


def render_markdown(report: Report, attribution: str) -> str:
    lines = [
        f"# Token Due-Diligence Memo — {report.name} ({report.symbol})",
        "",
        f"Generated: {report.generated_at} (UTC)  ",
        f"Verdict: **{report.verdict}**",
        "",
        "## Findings (every figure traces to its source field)",
        "",
        "| Level | Check | Evidence | Source |",
        "|---|---|---|---|",
    ]
    lines += [f"| {f.level} | {f.check} | {f.evidence} | `{f.source}` |" for f in report.findings]
    lines += [
        "",
        "## Decision log",
        "",
        "- Read-only research only: no wallet connection, signing, or trading.",
        "- Missing inputs stay UNKNOWN; the agent never estimates a figure.",
        "- A clean memo is not a buy signal. Verify contract, team, and unlocks separately.",
        "",
        f"Data attribution: {attribution}",
        "",
        "_Not financial advice._",
    ]
    return "\n".join(lines) + "\n"


def _counts(report: Report) -> dict:
    levels = [f.level for f in report.findings]
    return {level: levels.count(level) for level in ("FAIL", "WARN", "UNKNOWN", "PASS")}


def rank_reports(reports: list[Report]) -> list[Report]:
    """Fewest hard flags first; ties broken by WARN then UNKNOWN counts.

    Ranking is a screening order, not a quality score: a token can rank
    first here and still be a bad idea. UNKNOWNs count against a token so
    missing data never looks like a clean bill of health.
    """
    return sorted(reports, key=lambda r: (_counts(r)["FAIL"], _counts(r)["WARN"],
                                          _counts(r)["UNKNOWN"], r.symbol))


def render_comparison(reports: list[Report], attribution: str) -> str:
    ranked = rank_reports(reports)
    lines = [
        "# Token Due-Diligence Comparison — ranked by risk flags",
        "",
        "Fewest FAIL, then WARN, then UNKNOWN first. This is a screening",
        "order for deeper review, not a ranking of investment quality.",
        "",
        "| Rank | Token | Verdict | FAIL | WARN | UNKNOWN | Liquidity (USD) | Top-10 holders |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i, report in enumerate(ranked, 1):
        counts = _counts(report)
        liquidity = _num(report.metrics.get("liquidity_usd"))
        top10 = _num(report.metrics.get("onchain.top10_holder_pct"))
        lines.append(
            f"| {i} | {report.name} ({report.symbol}) | {report.verdict.split(' — ')[0]} "
            f"| {counts['FAIL']} | {counts['WARN']} | {counts['UNKNOWN']} "
            f"| {'$' + format(liquidity, ',.0f') if liquidity is not None else 'UNKNOWN'} "
            f"| {format(top10, '.1f') + '%' if top10 is not None else 'UNKNOWN'} |")
    lines += ["", f"Data attribution: {attribution}", "", "_Not financial advice._", ""]
    lines += ["---", ""]
    lines += [render_markdown(report, attribution) for report in ranked]
    return "\n".join(lines)


def render_json(reports: list[Report], attribution: str) -> str:
    """Machine-readable evidence bundle for other agents/tools.

    Same content as the Markdown memo — findings with source fields,
    flag counts, ranked order — with missing metrics kept as null so a
    consuming agent sees UNKNOWN explicitly instead of a guessed number.
    """
    bundle = {
        "schema": "solana-token-due-diligence/v1",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "attribution": attribution,
        "read_only": True,
        "disclaimer": "Not financial advice. A clean report is not a buy signal.",
        "ranking_basis": "fewest FAIL, then WARN, then UNKNOWN (screening order, not investment quality)",
        "reports": [
            {
                "rank": i,
                "name": report.name,
                "symbol": report.symbol,
                "verdict": report.verdict,
                "flag_counts": _counts(report),
                "metrics": report.metrics,
                "findings": [
                    {"level": f.level, "check": f.check,
                     "evidence": f.evidence, "source": f.source}
                    for f in report.findings
                ],
            }
            for i, report in enumerate(rank_reports(reports), 1)
        ],
    }
    return json.dumps(bundle, indent=2) + "\n"


def http_json(url: str, headers: dict | None = None, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Accept": "application/json", **(headers or {})})
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - fixed https hosts / user RPC
        return json.loads(resp.read().decode())


def fetch_coingecko(coin_id: str) -> dict:
    """Fetch coin market data. Key type selects pro vs demo host."""
    key = os.environ.get("COINGECKO_API_KEY", "")
    if not key:
        raise SystemExit("COINGECKO_API_KEY is not set. Use --fixture for the offline demo.")
    pro = os.environ.get("COINGECKO_PLAN", "pro").lower() == "pro"
    base = COINGECKO_PRO if pro else COINGECKO_DEMO
    header = "x-cg-pro-api-key" if pro else "x-cg-demo-api-key"
    raw = http_json(
        f"{base}/coins/{coin_id}?localization=false&tickers=false&community_data=false&developer_data=false",
        headers={header: key},
    )
    md = raw.get("market_data", {})
    return {
        "token": {"name": raw.get("name"), "symbol": raw.get("symbol")},
        "market": {
            "price_usd": (md.get("current_price") or {}).get("usd"),
            "market_cap_usd": (md.get("market_cap") or {}).get("usd"),
            "volume_24h_usd": (md.get("total_volume") or {}).get("usd"),
            "price_change_24h_pct": md.get("price_change_percentage_24h"),
            # Liquidity / holder / security fields come from CoinGecko onchain
            # endpoints; left absent here so the memo honestly says UNKNOWN
            # until those calls are wired with the hackathon Analyst key.
        },
        "onchain": {},
        "security": {},
        "_attribution": "CoinGecko API",
    }


def _float(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def normalize_onchain(token_data: dict, token_info: dict) -> dict:
    """Map CoinGecko onchain responses to the memo payload. Defensive:
    any field the API does not return stays absent (-> UNKNOWN)."""
    attrs = (token_data.get("data") or {}).get("attributes") or {}
    pools = [i.get("attributes") or {} for i in token_data.get("included") or []
             if i.get("type") == "pool"]
    reserves = [r for r in (_float(p.get("reserve_in_usd")) for p in pools) if r is not None]
    info_attrs = (token_info.get("data") or {}).get("attributes") or {}
    holders = info_attrs.get("holders") or {}
    distribution = holders.get("distribution_percentage") or {}
    top10 = _float(distribution.get("top_10"))
    volume = attrs.get("volume_usd") or {}
    change = attrs.get("price_change_percentage") or {}
    if not change and pools:  # live API puts price change on pools, not token
        change = pools[0].get("price_change_percentage") or {}
    def _yesno(v):
        return {"yes": True, "no": False}.get(str(v).lower()) if v is not None else None
    return {
        "token": {"name": attrs.get("name") or info_attrs.get("name"),
                  "symbol": attrs.get("symbol") or info_attrs.get("symbol")},
        "market": {
            "price_usd": _float(attrs.get("price_usd")),
            "market_cap_usd": _float(attrs.get("market_cap_usd")),
            "liquidity_usd": _float(attrs.get("total_reserve_in_usd")) or (sum(reserves) if reserves else None),
            "volume_24h_usd": _float(volume.get("h24")),
            "price_change_24h_pct": _float(change.get("h24")),
        },
        "onchain": {"top10_holder_pct": top10,
                    "holder_count": holders.get("count"),
                    "gt_score": _float(info_attrs.get("gt_score")),
                    "pool_count": len(pools) if pools else None},
        "security": {"mint_authority_active": _yesno(info_attrs.get("mint_authority")),
                     "freeze_authority_active": _yesno(info_attrs.get("freeze_authority"))},
        "_attribution": "CoinGecko API (onchain token data, top pools, token info)",
    }


def fetch_onchain(mint: str) -> dict:
    """CoinGecko onchain endpoints for a Solana mint (needs API key)."""
    key = os.environ.get("COINGECKO_API_KEY", "")
    if not key:
        raise SystemExit("COINGECKO_API_KEY is not set. Use --fixture for the offline demo.")
    pro = os.environ.get("COINGECKO_PLAN", "pro").lower() == "pro"
    base = COINGECKO_PRO if pro else COINGECKO_DEMO
    header = "x-cg-pro-api-key" if pro else "x-cg-demo-api-key"
    token_data = http_json(
        f"{base}/onchain/networks/solana/tokens/{mint}?include=top_pools",
        headers={header: key})
    token_info = http_json(
        f"{base}/onchain/networks/solana/tokens/{mint}/info",
        headers={header: key})
    return normalize_onchain(token_data, token_info)


def solana_mint_check(mint: str, rpc: str) -> dict:
    """Read-only Solana RPC: does the mint account exist, and its supply?"""
    account = http_json(rpc, body={"jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
                                   "params": [mint, {"encoding": "base64"}]})
    supply = http_json(rpc, body={"jsonrpc": "2.0", "id": 2, "method": "getTokenSupply", "params": [mint]})
    return {
        "mint_account_exists": bool((account.get("result") or {}).get("value")),
        "token_supply": ((supply.get("result") or {}).get("value") or {}).get("uiAmountString"),
        "rpc": rpc,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", action="append",
                        help="Path to a normalised JSON payload (offline demo); repeat to compare")
    parser.add_argument("--coin-id", help="CoinGecko coin id for live market data")
    parser.add_argument("--mint", action="append",
                        help="Solana mint address; repeat to compare several mints")
    parser.add_argument("--json", action="store_true",
                        help="Emit a machine-readable JSON evidence bundle instead of Markdown")
    parser.add_argument("--out", help="Write memo to this path instead of stdout")
    args = parser.parse_args(argv)
    fixtures = args.fixture or []
    mints = args.mint or []

    if (fixtures and (args.coin_id or mints)) or (args.coin_id and len(mints) > 1) \
            or not (fixtures or args.coin_id or mints):
        parser.error("choose --fixture (repeatable), --coin-id, or --mint (repeatable)")
    payloads: list[dict] = []
    if fixtures:
        payloads = [json.loads(Path(path).read_text()) for path in fixtures]
        attribution = "; ".join(sorted({p.get("_attribution", "Offline fixture (fictional demo data)")
                                        for p in payloads}))
    elif args.coin_id:
        payloads = [fetch_coingecko(args.coin_id)]
        attribution = payloads[0].pop("_attribution", "CoinGecko API")
    else:
        payloads = [fetch_onchain(mint) for mint in mints]
        attribution = payloads[0].pop("_attribution", "CoinGecko API")
        for payload in payloads[1:]:
            payload.pop("_attribution", None)
    # Read-only RPC mint/supply check for each live mint. With --coin-id a
    # single --mint adds the check to that coin's memo, as before.
    rpc = os.environ.get("SOLANA_RPC_URL", SOLANA_RPC_DEFAULT)
    for mint, payload in zip(mints, payloads):
        payload.setdefault("onchain", {}).update(solana_mint_check(mint, rpc))
    reports = [analyse(payload) for payload in payloads]
    if args.json:
        memo = render_json(reports, attribution)
    elif len(reports) > 1:
        memo = render_comparison(reports, attribution)
    else:
        memo = render_markdown(reports[0], attribution)
    if args.out:
        Path(args.out).write_text(memo)
        print(f"Wrote {args.out}")
    else:
        print(memo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
