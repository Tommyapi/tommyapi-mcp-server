TommyAPI MCP Server (Remote HTTP & Zero-Dependency Local Stdio)
===============================================================

[![Tommyapi/tommyapi-mcp-server MCP server](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server/badges/score.svg)](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-tommyapi-tommyapi-mcp-server-9967d162/badge.svg)](https://www.tensorblock.co/mcp/servers/github-tommyapi-tommyapi-mcp-server-9967d162)


Model Context Protocol (MCP) server for [TommyAPI](https://tommyapi.com), exposing live pricing across 166 models, monthly coding-agent token budget calculators, No-KYC prepaid compute pass lookup, and single-key OpenAI or Anthropic chat completions.

Connect directly to the hosted Streamable HTTP endpoint (`https://tommyapi.com/mcp`) with zero local packages, or run the single-file Python `stdio` server (`tommyapi_mcp.py`) using only the Python 3.9+ standard library.

* Hosted Remote MCP Endpoint (zero install): `https://tommyapi.com/mcp`
* Instant No-KYC Compute Pass (`$20` / `$60 +10%` / `$200 +15%` via USDT TRC20/BEP20/Polygon, PayPal, or Wise): https://tommyapi.com/crypto/
* Web Console & Trial Quota: https://tommyapi.com


Option 1 - Zero-Install Remote MCP (`https://tommyapi.com/mcp`)
---------------------------------------------------------------

Point Claude Code, Cursor, VS Code, or Windsurf straight at the hosted Streamable HTTP server. Four read-only pricing and budget tools work immediately without an API key.

Claude Code CLI:

```bash
#  Anonymous read-only mode (live 166-model pricing, budget estimator, media API templates)
claude mcp add --transport http tommyapi https://tommyapi.com/mcp

#  Authenticated mode (adds live chat_completion_166_models execution)
claude mcp add --transport http tommyapi https://tommyapi.com/mcp \
  --header "Authorization: Bearer sk-YOUR_TOMMYAPI_KEY"
```

Cursor / VS Code / Windsurf (`mcp.json`):

```json
{
  "mcpServers": {
    "tommyapi": {
      "url": "https://tommyapi.com/mcp"
    }
  }
}
```


Option 2 - Local Python `stdio` Server (Zero Dependencies)
----------------------------------------------------------

`tommyapi_mcp.py` imports only Python standard library modules (`json`, `urllib.request`, `sys`). No `pip install` step is needed on Python 3.9+.

```bash
git clone https://github.com/Tommyapi/tommyapi-mcp-server.git
cd tommyapi-mcp-server
python tommyapi_mcp.py --version
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "tommyapi": {
      "command": "python",
      "args": ["/absolute/path/to/tommyapi-mcp-server/tommyapi_mcp.py"],
      "env": {
        "TOMMYAPI_KEY": "sk-YOUR_OPTIONAL_KEY"
      }
    }
  }
}
```


Exposed MCP Tools
-----------------

| Tool Name | Auth Required | What It Does |
| --- | --- | --- |
| `list_ai_models_pricing` | None | Searches all 166 models in real time (`claude`, `gpt`, `deepseek`, `seedance`, `wan2.7`, `image`, `video`) and returns CNY + USD rates, prompt-cache hit rates, and endpoints. |
| `estimate_agent_token_cost` | None | Simulates monthly spend for Claude Code, Cursor, or Codex CLI workloads across cached vs uncached input ratios and compares prepaid pass bonus tiers. |
| `get_no_kyc_usdt_pass` | None | Queries `/crypto-api/plans` for live `$20` Starter (`¥140`), `$60` Builder (`¥462`, `+10%`), and `$200` Studio (`¥1,610`, `+15%`) prepaid passes settled in 10-30s on-chain. |
| `chat_completion_166_models` | Optional `sk-...` | Proxies chat completions to `https://tommyapi.com/v1/chat/completions` across 166 models. Returns quick setup steps when called without a key. |
| `generate_media_url_guide` | None | Outputs `curl` payloads and live per-second or per-image pricing for ByteDance Seedance 2.5, Wan 2.7, Seedream 5.0, and GPT-Image-2, plus batch timeline assembly with [EdiClip 7-Track AI Video Studio](https://ediclip.online/global-buy). |


Glama MCP Directory & Online Inspector
--------------------------------------

You can inspect `tommyapi-mcp-server` on the [Glama MCP Server Directory](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server) before running anything locally:

* Browse all 5 tool schemas and check the server's Tool Definition Quality Score (TDQS)
* Test live tool calls in your browser using [MCP Inspector](https://glama.ai/mcp/inspector)


Running Unit Tests
------------------

```bash
python -m unittest discover -s tests -v
```


License
-------

MIT License. See [LICENSE](LICENSE).
