TommyAPI MCP Server (Remote HTTP & Zero-Dependency Local Stdio)
===============================================================

How much would 1,000 coding requests a month cost? With 20,000 input tokens and 2,000 output tokens each, our `claude-sonnet-4-6` example comes to ¥90.00. If 18,000 of those input tokens per request hit the cache, the estimate drops to ¥41.40 at the rates we checked on 28 Dec 2026.

[Change the numbers in the calculator (中文)](https://tommyapi.com/pricing/compare/?utm_source=github&utm_medium=referral&utm_campaign=mcp_cost&utm_content=mcp_check#calls=1000&input=20000&output=2000&cached=18000&model=claude-sonnet-4-6) · [See current rates and get a key (English)](https://tommyapi.com/en/?utm_source=github&utm_medium=referral&utm_campaign=mcp_cost&utm_content=mcp_en)

You can check the math without a [TommyAPI](https://tommyapi.com) account or API key. The two pricing tools below don't send prompts to a model. Your MCP client may charge for its own model use.

Check a price before you send a prompt
--------------------------------------

1. Connect to `https://tommyapi.com/mcp` over Streamable HTTP or run the local server below.
2. Call `list_ai_models_pricing` with `{"keyword":"claude-sonnet-4-6","kind":"text","limit":1}`. Check the exact ID, since a keyword can match several models.
3. Call `estimate_agent_token_cost` with these arguments. Find `claude-sonnet-4-6` in `model_comparisons` and read `monthly_cny_with_cache`. Change `cache_hit_ratio` to `0` to compare.

```json
{
  "agent_profile": "claude-code",
  "monthly_input_millions": 20,
  "monthly_output_millions": 2,
  "cache_hit_ratio": 0.9
}
```

We got the same estimates over HTTP and with the local sample. Here are the default rates in CNY per million tokens. The 18 million cache hits count toward the 20 million input tokens.

| Input mix | Input cost | Output cost | Monthly estimate |
| --- | ---: | ---: | ---: |
| No hits | 20 × ¥3 | 2 × ¥15 | ¥90.00 |
| 90% hits | 2 × ¥3 + 18 × ¥0.30 | 2 × ¥15 | ¥41.40 |

Your actual bill can include cache writes, retries and other charges. If a cache price is missing, the estimator uses 25% of the input rate as a placeholder. Set the ratio to zero if you don't have a confirmed rate or expect no hits.


Option 1 - Zero-Install Remote MCP (`https://tommyapi.com/mcp`)
---------------------------------------------------------------

For [Claude Code](https://code.claude.com/docs/en/mcp), start without a key:

```bash
claude mcp add --transport http tommyapi https://tommyapi.com/mcp
```

For [VS Code with Copilot](https://code.visualstudio.com/docs/agent-customization/mcp-servers), select Copilot, run Chat: Open Customizations, then choose MCP Servers → Add Server. Enter `https://tommyapi.com/mcp` as the server URL. Check that you can run the price lookup above.

If your client accepts a portable `mcpServers` block, merge this entry into the existing list:

```json
{
  "mcpServers": {
    "tommyapi": {
      "type": "http",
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
      "args": ["/absolute/path/to/tommyapi-mcp-server/tommyapi_mcp.py"]
    }
  }
}
```

Use the full path to your interpreter if the client can't find `python`. Version 1.0.0 can fall back to a 12-model sample if the catalog is unavailable. Check the [catalog](https://tommyapi.com/models/) before relying on a quote.


Exposed MCP Tools
-----------------

| Tool | TommyAPI key | What it does |
| --- | --- | --- |
| `list_ai_models_pricing` | No | Finds catalog entries and shows rates and model page links. |
| `estimate_agent_token_cost` | No | Compares a shortlist of text models. Enter positive input and output amounts in millions. |
| `get_no_kyc_usdt_pass` | No | Looks up [prepaid options](https://tommyapi.com/crypto/). Check the current terms there before buying. |
| `generate_media_url_guide` | No | Returns sample requests for images and video, with a link to [EdiClip 7-Track AI Video Studio](https://ediclip.online/global-buy). It doesn't generate media. |
| `chat_completion_166_models` | Yes, for inference | Sends a paid request for a compatible text model. The tool name refers to the catalog size at launch. |

New accounts don't include free credit. If a text route fails, it may switch to DeepSeek. For paid chat, use a protected authorization header on the hosted server or set `TOMMYAPI_KEY` in the local server's environment. Keep keys out of prompts and shared files.


Glama MCP Directory & Online Inspector
--------------------------------------

The badge links to the registry. When we checked on 28 Dec 2026, the badge loaded but the listing returned 404. You can still connect directly or use [Glama's MCP Inspector](https://glama.ai/mcp/inspector) for a price lookup without a key.

[![Tommyapi/tommyapi-mcp-server MCP server](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server/badges/score.svg)](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server)


Running Unit Tests
------------------

```bash
python -m unittest discover -s tests -v
```


License
-------

MIT License. See [LICENSE](LICENSE).
