import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["TOMMYAPI_OFFLINE"] = "1"

import tommyapi_mcp  # noqa: E402


class TestTommyAPIMCP(unittest.TestCase):
    def test_initialize_protocol_negotiation(self):
        for ver in ("2025-06-18", "2025-03-26", "2024-11-05"):
            res = tommyapi_mcp.handle_rpc({
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": ver, "capabilities": {}, "clientInfo": {"name": "unit", "version": "1.0"}},
            })
            self.assertEqual(res["result"]["protocolVersion"], ver)
            self.assertEqual(res["result"]["serverInfo"]["name"], "tommyapi-mcp")

    def test_notification_returns_none(self):
        res = tommyapi_mcp.handle_rpc({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertIsNone(res)

    def test_tools_list_exposes_five_tools(self):
        res = tommyapi_mcp.handle_rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = res["result"]["tools"]
        self.assertEqual(len(tools), 5)
        names = {t["name"] for t in tools}
        self.assertEqual(
            names,
            {
                "list_ai_models_pricing",
                "estimate_agent_token_cost",
                "get_no_kyc_usdt_pass",
                "chat_completion_166_models",
                "generate_media_url_guide",
            },
        )

    def test_list_ai_models_pricing_filters(self):
        res = tommyapi_mcp.handle_rpc({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "list_ai_models_pricing", "arguments": {"keyword": "claude"}},
        })
        self.assertFalse(res["result"]["isError"])
        sc = res["result"]["structuredContent"]
        self.assertGreaterEqual(sc["matched_count"], 1)
        self.assertIn("claude", sc["models"][0]["id"])

    def test_sora_query_routes_to_video_models(self):
        res = tommyapi_mcp.handle_rpc({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "list_ai_models_pricing", "arguments": {"keyword": "sora"}},
        })
        sc = res["result"]["structuredContent"]
        self.assertIn("routing_note", sc)
        self.assertGreaterEqual(len(sc["models"]), 1)

    def test_estimate_agent_token_cost(self):
        res = tommyapi_mcp.handle_rpc({
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "estimate_agent_token_cost",
                "arguments": {"agent_profile": "claude-code", "monthly_input_millions": 40, "monthly_output_millions": 8, "cache_hit_ratio": 0.75},
            },
        })
        sc = res["result"]["structuredContent"]
        self.assertEqual(sc["agent_profile"], "claude-code")
        self.assertGreaterEqual(len(sc["model_comparisons"]), 3)

    def test_get_no_kyc_usdt_pass(self):
        res = tommyapi_mcp.handle_rpc({
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {"name": "get_no_kyc_usdt_pass", "arguments": {}},
        })
        sc = res["result"]["structuredContent"]
        self.assertEqual(sc["checkout_url"], "https://tommyapi.com/crypto/")
        self.assertEqual(len(sc["passes"]), 3)

    def test_chat_completion_without_key_returns_onboarding(self):
        res = tommyapi_mcp.handle_rpc({
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "chat_completion_166_models", "arguments": {"prompt": "ping"}},
        })
        sc = res["result"]["structuredContent"]
        self.assertFalse(sc["authenticated"])
        self.assertIn("https://tommyapi.com/crypto/", sc["get_key_instantly_no_kyc"])

    def test_generate_media_url_guide(self):
        res = tommyapi_mcp.handle_rpc({
            "jsonrpc": "2.0",
            "id": 8,
            "method": "tools/call",
            "params": {"name": "generate_media_url_guide", "arguments": {"media_type": "video"}},
        })
        sc = res["result"]["structuredContent"]
        self.assertIn("ediclip_7track_studio", sc)

    def test_stdio_subprocess_roundtrip(self):
        input_lines = "\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
        ]) + "\n"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tommyapi_mcp.py")],
            input=input_lines,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "TOMMYAPI_OFFLINE": "1"},
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0)
        lines = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["id"], 1)
        self.assertEqual(len(lines[1]["result"]["tools"]), 5)


if __name__ == "__main__":
    unittest.main()
