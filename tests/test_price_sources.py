"""Price-only regression cases. No credentials, API calls or external catalog required."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tommyapi_mcp as server  # noqa: E402


class TestPriceSources(unittest.TestCase):
    def call(self, tool="list_ai_models_pricing", **arguments):
        reply = server.handle_rpc({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        })["result"]
        self.assertFalse(reply.get("isError"))
        self.assertEqual(json.loads(reply["content"][0]["text"]), reply["structuredContent"])
        return reply["structuredContent"]

    @staticmethod
    def catalog(count):
        return {
            "generated_at": "2026-12-30T00:00:00Z",
            "models": [{"id": "text-%s" % i, "kind": "text", "pricing": {}} for i in range(count)],
        }

    def test_price_list_exceeds_original_catalog_size(self):
        data = self.catalog(171)
        with patch.object(server, "fetch_catalog", return_value=data):
            self.assertEqual(self.call()["returned_count"], 25)
            self.assertEqual(self.call(limit=166)["returned_count"], 166)
            result = self.call(limit=500)
            self.assertEqual(result["catalog_source"], "public_catalog")
            self.assertEqual(result["catalog_generated_at"], data["generated_at"])
            self.assertEqual(result["total_catalog_models"], 171)
            self.assertEqual([r["id"] for r in result["models"]], [m["id"] for m in data["models"]])
            self.assertEqual(self.call(keyword="text-170")["matched_count"], 1)

    def test_page_cap_and_schema_match(self):
        schema = next(t for t in server.TOOLS_SCHEMA if t["name"] == "list_ai_models_pricing")
        self.assertEqual(schema["inputSchema"]["properties"]["limit"]["maximum"], 500)
        with patch.object(server, "fetch_catalog", return_value=self.catalog(501)):
            result = self.call(limit=1000)
            self.assertEqual(result["matched_count"], 501)
            self.assertEqual(result["returned_count"], 500)

    def test_offline_count_and_source(self):
        with patch.dict(server.os.environ, {"TOMMYAPI_OFFLINE": "1"}):
            catalog = self.call(limit=500)
            quote = self.call("estimate_agent_token_cost")
        for result in (catalog, quote):
            self.assertEqual(result["catalog_source"], "offline_sample")
        self.assertEqual(catalog["total_catalog_models"], len(server.FALLBACK_MODELS))
        self.assertEqual(catalog["returned_count"], len(server.FALLBACK_MODELS))

    def test_catalog_refresh_failure(self):
        old = self.catalog(2)
        with patch.dict(server.os.environ, {"TOMMYAPI_OFFLINE": "0"}), \
                patch.object(server.urllib.request, "urlopen", side_effect=OSError), \
                patch.object(server, "_CACHE", {"catalog": old, "ts": 0}):
            cached = self.call()
            self.assertEqual(cached["catalog_source"], "stale_cache")
            self.assertEqual(cached["catalog_generated_at"], old["generated_at"])
            self.assertNotIn("_source", old)
            server._CACHE["catalog"] = None
            self.assertEqual(self.call()["catalog_source"], "offline_sample")

    def test_cache_price_zero_missing_and_listed(self):
        data = self.catalog(0)
        for name, price in [("claude-sonnet-4-6", 0.30), ("gpt-4.1", None), ("gpt-5.4", 0)]:
            data["models"].append({
                "id": name,
                "pricing": {"mode": "tokens", "input_per_million": 3,
                            "output_per_million": 15, "cached_per_million": price},
            })
        with patch.object(server, "fetch_catalog", return_value=data):
            def estimate(hit):
                result = self.call("estimate_agent_token_cost", agent_profile="claude-code",
                                   monthly_input_millions=20, monthly_output_millions=2,
                                   cache_hit_ratio=hit)
                self.assertEqual(result["catalog_source"], "public_catalog")
                return {row["model"]: row for row in result["model_comparisons"]}
            self.assertEqual(estimate(0)["claude-sonnet-4-6"]["monthly_cny_with_cache"], 90)
            rows = estimate(0.9)
        self.assertEqual(rows["claude-sonnet-4-6"]["monthly_cny_with_cache"], 41.4)
        self.assertEqual(rows["claude-sonnet-4-6"]["cache_rate_basis"], "listed")
        self.assertEqual(rows["gpt-4.1"]["cache_rate_basis"], "estimated_25pct_input")
        self.assertEqual(rows["gpt-4.1"]["cache_rate_cny_per_1m"], 0.75)
        self.assertEqual(rows["gpt-5.4"]["cache_rate_basis"], "listed")
        self.assertEqual(rows["gpt-5.4"]["cache_rate_cny_per_1m"], 0)
