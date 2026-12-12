import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from agent import analyse, render_markdown  # noqa: E402

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "demo_token.json"


class AgentTests(unittest.TestCase):
    def test_fixture_verdict_and_unknowns(self):
        report = analyse(json.loads(FIXTURE.read_text()))
        self.assertIn("CAUTION", report.verdict)  # thin liquidity + holder concentration
        levels = {f.check: f.level for f in report.findings}
        self.assertEqual(levels["Freeze authority"], "UNKNOWN")
        self.assertEqual(levels["Mint authority"], "PASS")

    def test_hard_flag_forces_avoid(self):
        payload = {"token": {"name": "X", "symbol": "X"},
                   "market": {"liquidity_usd": 500},
                   "onchain": {}, "security": {"mint_authority_active": True}}
        self.assertIn("AVOID", analyse(payload).verdict)

    def test_missing_data_never_invented(self):
        memo = render_markdown(analyse({"token": {}}), "test")
        self.assertIn("UNKNOWN", memo)
        self.assertIn("Not financial advice", memo)


class ComparisonTests(unittest.TestCase):
    def _payload(self, symbol, liquidity, top10, mint_active):
        return {"token": {"name": symbol, "symbol": symbol},
                "market": {"liquidity_usd": liquidity, "volume_24h_usd": liquidity,
                           "price_change_24h_pct": 1.0},
                "onchain": {"top10_holder_pct": top10, "pool_count": 3},
                "security": {"mint_authority_active": mint_active,
                             "freeze_authority_active": False}}

    def test_ranking_fewest_hard_flags_first(self):
        from agent import rank_reports, render_comparison
        clean = analyse(self._payload("CLEAN", 500_000, 10.0, False))
        risky = analyse(self._payload("RISKY", 500, 80.0, True))
        unknown = analyse({"token": {"name": "MYSTERY", "symbol": "MYS"}})
        ranked = rank_reports([risky, unknown, clean])
        self.assertEqual([r.symbol for r in ranked], ["CLEAN", "MYS", "RISKY"])
        table = render_comparison([risky, clean], "test")
        self.assertIn("ranked by risk flags", table)
        self.assertLess(table.index("CLEAN"), table.index("RISKY"))


class JsonBundleTests(unittest.TestCase):
    def test_json_bundle_ranked_with_unknowns_preserved(self):
        from agent import render_json
        clean = analyse({"token": {"name": "Clean", "symbol": "CLEAN"},
                         "market": {"liquidity_usd": 500_000, "volume_24h_usd": 10_000,
                                    "price_change_24h_pct": 1.0},
                         "onchain": {"top10_holder_pct": 10.0, "pool_count": 3},
                         "security": {"mint_authority_active": False,
                                      "freeze_authority_active": False}})
        mystery = analyse({"token": {"name": "Mystery", "symbol": "MYS"}})
        bundle = json.loads(render_json([mystery, clean], "test attribution"))
        self.assertEqual(bundle["schema"], "solana-token-due-diligence/v1")
        self.assertTrue(bundle["read_only"])
        self.assertEqual([r["symbol"] for r in bundle["reports"]], ["CLEAN", "MYS"])
        self.assertEqual(bundle["reports"][0]["rank"], 1)
        mystery_levels = {f["check"]: f["level"] for f in bundle["reports"][1]["findings"]}
        self.assertEqual(mystery_levels["Liquidity"], "UNKNOWN")
        self.assertTrue(all(f["source"] for r in bundle["reports"] for f in r["findings"]))


if __name__ == "__main__":
    unittest.main()


class OnchainNormalizeTests(unittest.TestCase):
    def test_maps_pools_and_holders(self):
        from agent import normalize_onchain
        payload = normalize_onchain(
            {"data": {"attributes": {"name": "T", "symbol": "t", "price_usd": "1.5",
                                     "volume_usd": {"h24": "2000"},
                                     "price_change_percentage": {"h24": "-3.2"}}},
             "included": [{"type": "pool", "attributes": {"reserve_in_usd": "60000"}},
                          {"type": "pool", "attributes": {"reserve_in_usd": "40000"}}]},
            {"data": {"attributes": {"holders": {"distribution_percentage": {"top_10": "41.0"}}}}})
        self.assertEqual(payload["market"]["liquidity_usd"], 100000.0)
        self.assertEqual(payload["onchain"]["pool_count"], 2)
        self.assertEqual(payload["onchain"]["top10_holder_pct"], 41.0)

    def test_missing_fields_stay_unknown(self):
        from agent import normalize_onchain
        payload = normalize_onchain({}, {})
        self.assertIsNone(payload["market"]["liquidity_usd"])
        self.assertIsNone(payload["onchain"]["top10_holder_pct"])
