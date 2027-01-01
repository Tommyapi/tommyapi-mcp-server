TommyAPI MCP Server (Remote HTTP & Zero-Dependency Local Stdio)
===============================================================

How much would 1,000 coding requests a month cost? With 20,000 input tokens and 2,000 output tokens each, our `claude-sonnet-4-6` example comes to ¥90.00. If 18,000 of those input tokens per request hit the cache, the estimate drops to ¥41.40 at the default rates we checked on 1 Jan 2027 (UTC).

[Try your cache hit rate](https://tommyapi.com/mcp?utm_source=github&utm_medium=referral&utm_campaign=cache_check&utm_content=server_en) · [用自己的用量试算](https://tommyapi.com/mcp?utm_source=github&utm_medium=referral&utm_campaign=cache_check&utm_content=server_zh#zh)

Change the monthly volumes and move the slider. The calculation runs in your browser. No sign-in or API key needed.

[Compare models (中文)](https://tommyapi.com/pricing/compare/?utm_source=github&utm_medium=referral&utm_campaign=mcp_cost&utm_content=mcp_check#calls=1000&input=20000&output=2000&cached=18000&model=claude-sonnet-4-6) · [See current rates and get a key (English)](https://tommyapi.com/en/?utm_source=github&utm_medium=referral&utm_campaign=mcp_cost&utm_content=mcp_en)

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

The web calculator, the remote server and the local Python server gave the same two estimates. Here are the default rates in CNY per million tokens. The 18 million cache hits count toward the 20 million input tokens.

| Input mix | Input cost | Output cost | Monthly estimate |
| --- | ---: | ---: | ---: |
| No hits | 20 × ¥3 | 2 × ¥15 | ¥90.00 |
| 90% hits | 2 × ¥3 + 18 × ¥0.30 | 2 × ¥15 | ¥41.40 |

Your actual bill can include cache writes, retries and other charges. Check `cache_rate_basis` in each row. `listed` uses the catalog's cache rate. `estimated_25pct_input` uses a placeholder of 25% of the input rate when the catalog has no cache price. Set the ratio to zero if you don't have a confirmed rate or expect no hits.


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

<details>
<summary>WorkBuddy 查价示例 · 10 元跑 60 次，还够重试几次？</summary>

用 GPT-6.3 Astra 读报价，假设每次请求输入 10000、输出 2000 个 token，不用缓存。按 2026 年 12 月 28 日 TommyAPI 默认组的单价，跑完 60 次还能重试 2 次。60 次花 9.60 元，62 次花 9.92 元，第 63 次就到了 10.08 元。一份报价可能用掉好几次请求。

[打开接入卡，选「读文档」核算](https://tommyapi.com/start/workbuddy/?utm_source=github&utm_medium=referral&utm_campaign=wb_rate_check&utm_content=wc_retry#fees)。只想算费用，到这里就够了。改预算或换型号都不用填密钥。

想让 WorkBuddy 查今天的价格，参照[腾讯的连接器说明](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Connector)，从「专家·技能·连接器」进入「连接器」，点「自定义连接器」。这里添加的是查价工具，不会切换对话模型。

如果界面接受 JSON，按[连接器格式](https://open.workbuddy.cn/docs/connector)添加下面这一项，保留已有配置。不要把这个地址填到自定义模型的 Endpoint 里。

```json
{
  "mcpServers": {
    "tommyapi-rates": {
      "type": "streamableHttp",
      "url": "https://tommyapi.com/mcp",
      "disabledTools": [
        "chat_completion_166_models",
        "estimate_agent_token_cost",
        "generate_media_url_guide",
        "get_no_kyc_usdt_pass"
      ]
    }
  }
}
```

确认这个连接器只启用了 `list_ai_models_pricing` 再试。看不到工具列表、出现其他工具或要求填密钥时，先停用，改用接入卡。只提供公开型号，不要发原始报价单。WorkBuddy 处理对话可能消耗积分。

> 只用 list_ai_models_pricing 查 gpt-6.3-astra。请核对完整型号，报出每百万输入和输出的价格。每次输入 10000、输出 2000 个 token，不用缓存。10 元跑 60 次，还够重试几次？把第 63 次后的总价也算给我。

我们用 MCP 客户端查过这个型号，当时输入每百万 8 元，输出每百万 40 元，一次是 (10000 × 8 + 2000 × 40) ÷ 1000000 = 0.16 元。还没在 WorkBuddy 桌面端试过。这里的次数是估算，实际扣费看账单。

</details>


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

Use the full path to your interpreter if the client can't find `python`. The local server can show a small built-in sample if it can't reach the catalog.

How current is the estimate?
----------------------------

On the hosted server and the latest `main` branch, both pricing tools return `catalog_source` and `catalog_generated_at`.

| Source | What to check |
| --- | --- |
| `public_catalog` | Check the timestamp and the exact model ID against the [price list](https://tommyapi.com/models/). |
| `stale_cache` | The refresh failed. Retry before quoting a customer. |
| `offline_sample` | Example data only. It doesn't describe today's catalog. |

For a small response, pass a model name or provider as `keyword`. The list tool returns up to 25 rows by default. Use `{"limit":500}` for a larger list. If `returned_count` is smaller than `matched_count`, narrow the search with `keyword` or `kind`.

查价前先看 `catalog_source` 和时间。看到 `stale_cache` 是上次的价格，看到 `offline_sample` 是离线样例。某款模型没列缓存价时，工具按输入单价的四分之一估算，别拿这个数报价。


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


Glama MCP Directory
-------------------

[Glama lists the open-source server](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server) (checked 1 Jan 2027 UTC). We couldn't verify a separate hosted connector listing. To use the hosted service, connect directly to `https://tommyapi.com/mcp`.

[![Tommyapi/tommyapi-mcp-server MCP server](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server/badges/score.svg)](https://glama.ai/mcp/servers/Tommyapi/tommyapi-mcp-server)


Running Unit Tests
------------------

```bash
python -m unittest discover -s tests -v
```


License
-------

MIT License. See [LICENSE](LICENSE).
