#!/usr/bin/env python3
"""
tommyapi-mcp-server: Zero-dependency stdio & HTTP Model Context Protocol server
for the TommyAPI model catalog and text cost estimates.

Remote zero-install endpoint:
    claude mcp add --transport http tommyapi https://tommyapi.com/mcp

Local stdio mode:
    python tommyapi_mcp.py
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any

SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
DEFAULT_PROTOCOL = "2025-03-26"
SERVER_NAME = "tommyapi-mcp"
SERVER_VERSION = "1.0.0"

GATEWAY_BASE = os.environ.get("TOMMYAPI_BASE_URL", "https://tommyapi.com").rstrip("/")
CATALOG_URL = os.environ.get("TOMMYAPI_CATALOG_URL", f"{GATEWAY_BASE}/catalog.json")
CRYPTO_PLANS_URL = os.environ.get("TOMMYAPI_CRYPTO_PLANS_URL", f"{GATEWAY_BASE}/crypto-api/plans")
CHAT_URL = os.environ.get("TOMMYAPI_CHAT_URL", f"{GATEWAY_BASE}/v1/chat/completions")

USD_CNY_STANDARD = 7.20
USD_CNY_STUDIO_PASS = 8.05  # $200 Studio Pass => ¥1,610 (+15% bonus => ¥8.05/$1)

FALLBACK_MODELS: list[dict[str, Any]] = [
    {"id": "claude-sonnet-4-6", "provider": "Anthropic", "kind": "text", "pricing": {"mode": "tokens", "currency": "CNY", "input_per_million": 3.0, "output_per_million": 15.0, "cached_per_million": 0.3}, "page_url": "/model/claude-sonnet-4-6/"},
    {"id": "claude-fable-5", "provider": "Anthropic", "kind": "text", "pricing": {"mode": "tokens", "currency": "CNY", "input_per_million": 12.0, "output_per_million": 12.0, "cached_per_million": 1.2}, "page_url": "/model/claude-fable-5/"},
    {"id": "gpt-5.4", "provider": "OpenAI", "kind": "text", "pricing": {"mode": "tokens", "currency": "CNY", "input_per_million": 2.5, "output_per_million": 10.0, "cached_per_million": 0.25}, "page_url": "/model/gpt-5.4/"},
    {"id": "gpt-4.1", "provider": "OpenAI", "kind": "text", "pricing": {"mode": "tokens", "currency": "CNY", "input_per_million": 2.0, "output_per_million": 8.0, "cached_per_million": 0.5}, "page_url": "/model/gpt-4.1/"},
    {"id": "deepseek-chat", "provider": "DeepSeek", "kind": "text", "pricing": {"mode": "tokens", "currency": "CNY", "input_per_million": 3.48, "output_per_million": 10.44, "cached_per_million": 0.348}, "page_url": "/model/deepseek-chat/"},
    {"id": "deepseek-reasoner", "provider": "DeepSeek", "kind": "text", "pricing": {"mode": "tokens", "currency": "CNY", "input_per_million": 4.0, "output_per_million": 16.0, "cached_per_million": 1.0}, "page_url": "/model/deepseek-reasoner/"},
    {"id": "doubao-seedance-2-5-260628", "provider": "ByteDance", "kind": "video", "pricing": {"mode": "second", "currency": "CNY", "per_second": 0.76, "spec": "480p", "example_seconds": 5, "example_price": 3.67}, "page_url": "/model/doubao-seedance-2-5-260628/"},
    {"id": "doubao-seedance-2-0-260128", "provider": "ByteDance", "kind": "video", "pricing": {"mode": "second", "currency": "CNY", "per_second": 0.5, "spec": "480p", "example_seconds": 5, "example_price": 2.41}, "page_url": "/model/doubao-seedance-2-0-260128/"},
    {"id": "wan2.7-t2v", "provider": "Alibaba", "kind": "video", "pricing": {"mode": "second", "currency": "CNY", "per_second": 0.9, "spec": "720p"}, "page_url": "/model/wan2.7-t2v/"},
    {"id": "doubao-seedream-5-0-260128", "provider": "ByteDance", "kind": "image", "pricing": {"mode": "image", "currency": "CNY", "per_image": 0.324, "spec": "Up to 2.36MP"}, "page_url": "/model/doubao-seedream-5-0-260128/"},
    {"id": "qwen-image-2.0", "provider": "Alibaba", "kind": "image", "pricing": {"mode": "image", "currency": "CNY", "per_image": 0.216}, "page_url": "/model/qwen-image-2.0/"},
    {"id": "gpt-image-2", "provider": "OpenAI", "kind": "image", "pricing": {"mode": "spec", "currency": "CNY", "label": "Spec-based"}, "page_url": "/model/gpt-image-2/"},
]

_CACHE: dict[str, Any] = {"ts": 0.0, "catalog": None}


def fetch_catalog(offline: bool = False) -> dict[str, Any]:
    if offline or os.environ.get("TOMMYAPI_OFFLINE") == "1":
        return {"generated_at": "2026-12-28T00:00:00Z", "model_count": len(FALLBACK_MODELS), "_source": "offline_sample", "models": FALLBACK_MODELS}
    now = time.time()
    if _CACHE["catalog"] is not None and (now - _CACHE["ts"]) < 120:
        return _CACHE["catalog"]
    try:
        req = urllib.request.Request(CATALOG_URL, headers={"User-Agent": "tommyapi-mcp-stdio/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8-sig"))
            _CACHE["catalog"] = data
            _CACHE["ts"] = now
            return data
    except Exception:
        if _CACHE["catalog"] is not None:
            return {**_CACHE["catalog"], "_source": "stale_cache"}
        return {"generated_at": "2026-12-28T00:00:00Z", "model_count": len(FALLBACK_MODELS), "_source": "offline_sample", "models": FALLBACK_MODELS}


def format_model_price(m: dict[str, Any]) -> dict[str, Any]:
    p = m.get("pricing") or {}
    mode = p.get("mode", "tokens")
    out: dict[str, Any] = {"mode": mode, "currency": p.get("currency", "CNY")}
    if mode == "tokens":
        inp = p.get("input_per_million")
        outp = p.get("output_per_million")
        cached = p.get("cached_per_million")
        if inp is not None:
            out["input_cny_per_1m"] = round(float(inp), 4)
            out["input_usd_std_per_1m"] = round(float(inp) / USD_CNY_STANDARD, 4)
            out["input_usd_studio_pass_per_1m"] = round(float(inp) / USD_CNY_STUDIO_PASS, 4)
        if outp is not None:
            out["output_cny_per_1m"] = round(float(outp), 4)
            out["output_usd_std_per_1m"] = round(float(outp) / USD_CNY_STANDARD, 4)
            out["output_usd_studio_pass_per_1m"] = round(float(outp) / USD_CNY_STUDIO_PASS, 4)
        if cached is not None:
            out["cached_input_cny_per_1m"] = round(float(cached), 4)
            out["cached_input_usd_studio_pass_per_1m"] = round(float(cached) / USD_CNY_STUDIO_PASS, 4)
    elif mode == "second":
        sec = p.get("per_second")
        if sec is not None:
            out["cny_per_second"] = round(float(sec), 4)
            out["usd_studio_pass_per_second"] = round(float(sec) / USD_CNY_STUDIO_PASS, 4)
        if p.get("spec"):
            out["default_spec"] = p["spec"]
    elif mode == "image":
        img = p.get("per_image")
        if img is not None:
            out["cny_per_image"] = round(float(img), 4)
            out["usd_studio_pass_per_image"] = round(float(img) / USD_CNY_STUDIO_PASS, 4)
    else:
        out["label"] = p.get("label", "Spec-based")
    return out


MAX_MODELS_PER_PAGE = 500  # Per response, independent of catalog size. Filter larger catalogs by keyword or kind.
TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "list_ai_models_pricing",
        "title": "List AI Models and Prices",
        "description": (
            "Find text, image and video models by name or provider. Check catalog_source and catalog_generated_at for freshness. Prices "
            "use the public catalog for the default group. No TommyAPI key needed."
        ),
        "annotations": {
            "title": "List AI Models and Prices",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "Case-insensitive filter such as 'claude', 'gpt', 'seedance', 'sora', 'deepseek', 'gemini', 'image', or 'video'.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["all", "text", "image", "video"],
                    "description": "Filter by modality ('all', 'text', 'image', or 'video').",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_MODELS_PER_PAGE,
                    "description": "Return up to this many matches (default 25). Narrow the search if matched_count exceeds returned_count.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "estimate_agent_token_cost",
        "title": "Estimate Monthly Coding Agent Token Cost",
        "description": (
            "Calculate monthly token expenditure for Claude Code, Cursor, OpenAI Codex CLI, or custom agent workloads "
            "with a cache hit ratio. Text only. Missing cache rates use 25% of input as an assumption, not a quoted price. No TommyAPI key needed."
        ),
        "annotations": {
            "title": "Estimate Coding Agent Token Budget",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_profile": {
                    "type": "string",
                    "enum": ["claude-code", "cursor", "codex", "custom"],
                    "description": "Agent workload preset ('claude-code', 'cursor', 'codex', or 'custom').",
                },
                "monthly_input_millions": {
                    "type": "number",
                    "minimum": 0.1,
                    "maximum": 10000,
                    "description": "Total monthly input tokens in millions (default 30).",
                },
                "monthly_output_millions": {
                    "type": "number",
                    "minimum": 0.1,
                    "maximum": 2000,
                    "description": "Total monthly output tokens in millions (default 6).",
                },
                "cache_hit_ratio": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 0.95,
                    "description": "Fraction of input tokens served from prompt cache (0.0 to 0.95, default 0.70).",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_no_kyc_usdt_pass",
        "title": "Get No-KYC USDT / PayPal AI Compute Pass Tiers",
        "description": (
            "Fetch live No-KYC prepaid AI compute pass tiers ($20 Starter, $60 Builder +10% bonus, $200 Studio +15% bonus), "
            "supported instant settlement rails (USDT TRC20/BEP20/Polygon, PayPal, Wise), and instant checkout URL. No API key required."
        ),
        "annotations": {
            "title": "Get No-KYC Prepaid Compute Passes",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "preferred_network": {
                    "type": "string",
                    "enum": ["all", "trc20", "bep20", "polygon", "paypalme", "wise"],
                    "description": "Optional payment rail filter ('trc20', 'bep20', 'polygon', 'paypalme', 'wise', or 'all').",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "chat_completion_166_models",
        "title": "Send a Paid Chat Request",
        "description": (
            "Send a billable chat request to a compatible TommyAPI text model. "
            "Reads API key from tool argument 'api_key' or environment variable TOMMYAPI_KEY; returns onboarding steps if unset."
        ),
        "annotations": {
            "title": "Chat with a Compatible Text Model",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {
                    "type": "string",
                    "description": "Target model ID (e.g. 'deepseek-chat', 'gpt-4.1', 'claude-sonnet-4-6').",
                },
                "prompt": {
                    "type": "string",
                    "description": "User message to send to the selected model.",
                },
                "system_prompt": {
                    "type": "string",
                    "description": "Optional system instruction.",
                },
                "api_key": {
                    "type": "string",
                    "description": "TommyAPI sk-... key (optional if TOMMYAPI_KEY is set in environment).",
                },
                "max_tokens": {
                    "type": "integer",
                    "minimum": 16,
                    "maximum": 4096,
                    "description": "Maximum completion tokens (default 512).",
                },
                "temperature": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 2.0,
                    "description": "Sampling temperature (default 0.7).",
                },
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
    },
    {
        "name": "generate_media_url_guide",
        "title": "AI Video & Image Generation Templates + 7-Track Studio Guide",
        "description": (
            "Get ready-to-run API payload templates and live per-second/per-image pricing for Seedance 2.5, Wan 2.7, "
            "Sora-compatible video endpoints, Seedream 5.0, and GPT-Image-2, plus batch editing setup with EdiClip 7-Track Studio."
        ),
        "annotations": {
            "title": "Video & Image Generation API Guide",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "media_type": {
                    "type": "string",
                    "enum": ["all", "video", "image"],
                    "description": "Select 'video', 'image', or 'all' (default 'all').",
                }
            },
            "additionalProperties": False,
        },
    },
]


def call_tool(name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
    args = arguments if isinstance(arguments, dict) else {}

    if name == "list_ai_models_pricing":
        cat = fetch_catalog()
        models = cat.get("models") or []
        kw = str(args.get("keyword") or "").strip().lower()
        kind = str(args.get("kind") or "all").strip().lower()
        limit = max(1, min(MAX_MODELS_PER_PAGE, int(args.get("limit") or 25)))

        filtered = []
        for m in models:
            if kind != "all" and m.get("kind") != kind:
                continue
            if kw:
                hay = " ".join([str(m.get("id", "")), str(m.get("provider", "")), str(m.get("kind", "")), " ".join(m.get("tags") or [])]).lower()
                if kw not in hay:
                    continue
            filtered.append(m)

        note = None
        if kw == "sora" and not filtered:
            filtered = [m for m in models if m.get("kind") == "video"]
            note = "Sora-compatible requests route via /v1/video/generations. Returning active production video models (Seedance 2.5, Seedance 2.0, Wan 2.7)."

        items = [
            {
                "id": m.get("id"),
                "provider": m.get("provider"),
                "kind": m.get("kind"),
                "pricing": format_model_price(m),
                "page_url": f"https://tommyapi.com{m.get('page_url', '/models/')}",
            }
            for m in filtered[:limit]
        ]
        data: dict[str, Any] = {
            "gateway": "https://tommyapi.com",
            "total_catalog_models": len(models),
            "catalog_source": cat.get("_source", "public_catalog"),
            "catalog_generated_at": cat.get("generated_at"),
            "matched_count": len(filtered),
            "returned_count": len(items),
            "no_kyc_pass_checkout": "https://tommyapi.com/crypto/",
            "models": items,
        }
        if note:
            data["routing_note"] = note

    elif name == "estimate_agent_token_cost":
        profile = str(args.get("agent_profile") or "claude-code").strip().lower()
        inp_m = float(args.get("monthly_input_millions") or 30.0)
        out_m = float(args.get("monthly_output_millions") or 6.0)
        cache_ratio = max(0.0, min(0.95, float(args.get("cache_hit_ratio") if args.get("cache_hit_ratio") is not None else 0.70)))

        cat = fetch_catalog()
        by_id = {m["id"]: m for m in (cat.get("models") or [])}
        benchmarks = []
        for mid in ["claude-sonnet-4-6", "claude-fable-5", "gpt-5.4", "gpt-4.1", "deepseek-chat", "deepseek-reasoner"]:
            m = by_id.get(mid)
            if not m or (m.get("pricing") or {}).get("mode") != "tokens":
                continue
            p = m["pricing"]
            in_rate = float(p.get("input_per_million") or 0.0)
            out_rate = float(p.get("output_per_million") or 0.0)
            cache_rate = float(p.get("cached_per_million") if p.get("cached_per_million") is not None else in_rate * 0.25)
            uncached = inp_m * in_rate + out_m * out_rate
            cached = (inp_m * (1.0 - cache_ratio) * in_rate) + (inp_m * cache_ratio * cache_rate) + (out_m * out_rate)
            benchmarks.append({
                "model": mid,
                "cache_rate_basis": "listed" if p.get("cached_per_million") is not None else "estimated_25pct_input",
                "cache_rate_cny_per_1m": cache_rate,
                "monthly_cny_with_cache": round(cached, 2),
                "monthly_usd_standard": round(cached / USD_CNY_STANDARD, 2),
                "monthly_usd_with_200_studio_pass": round(cached / USD_CNY_STUDIO_PASS, 2),
                "cache_savings_percent": round((1.0 - cached / uncached) * 100, 1) if uncached > 0 else 0.0,
            })
        data = {
            "agent_profile": profile,
            "monthly_input_millions": inp_m,
            "monthly_output_millions": out_m,
            "cache_hit_ratio": cache_ratio,
            "model_comparisons": benchmarks,
            "catalog_source": cat.get("_source", "public_catalog"),
            "catalog_generated_at": cat.get("generated_at"),
            "estimate_note": "Text tokens only. estimated_25pct_input means a missing cache price was modeled at 25% of input, not a published rate.",
            "instant_no_kyc_topup_url": "https://tommyapi.com/crypto/",
        }

    elif name == "get_no_kyc_usdt_pass":
        pref = str(args.get("preferred_network") or "all").strip().lower()
        live = None
        if os.environ.get("TOMMYAPI_OFFLINE") != "1":
            try:
                req = urllib.request.Request(CRYPTO_PLANS_URL, headers={"User-Agent": "tommyapi-mcp-stdio/1.0"})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    live = json.loads(resp.read().decode("utf-8"))
            except Exception:
                live = None
        plans = (live or {}).get("plans") or [
            {"id": "starter_20", "name": "Starter Pass", "usd": 20, "cny_credit": 140, "bonus": "Base rate (¥7.00/$1)"},
            {"id": "builder_60", "name": "Builder Pass", "usd": 60, "cny_credit": 462, "bonus": "+10% bonus (¥7.70/$1)"},
            {"id": "studio_200", "name": "Studio Pass", "usd": 200, "cny_credit": 1610, "bonus": "+15% bonus (¥8.05/$1)"},
        ]
        nets = (live or {}).get("networks") or ["trc20", "bep20", "polygon", "paypalme", "wise"]
        if pref != "all":
            nets = [n for n in nets if n == pref] or nets
        data = {
            "product": "TommyAPI Global Compute Pass (No-KYC Prepaid sk-... API Key)",
            "checkout_url": "https://tommyapi.com/crypto/",
            "delivery_sla": "10-30 seconds automatic on-chain USDT verification",
            "supported_networks": nets,
            "passes": plans,
        }

    elif name == "chat_completion_166_models":
        api_key = str(args.get("api_key") or os.environ.get("TOMMYAPI_KEY") or "").strip()
        model = str(args.get("model") or "deepseek-chat").strip()
        prompt = str(args.get("prompt") or "").strip()
        sys_prompt = str(args.get("system_prompt") or "").strip()
        max_tokens = max(16, min(4096, int(args.get("max_tokens") or 512)))
        temperature = max(0.0, min(2.0, float(args.get("temperature") if args.get("temperature") is not None else 0.7)))

        if not api_key:
            data = {
                "authenticated": False,
                "message": "No API key provided. Set TOMMYAPI_KEY=sk-... or pass api_key in arguments.",
                "get_key_instantly_no_kyc": "https://tommyapi.com/crypto/ ($20 / $60 +10% / $200 +15% via USDT TRC20/BEP20/Polygon, PayPal, Wise)",
                "web_console_trial": "https://tommyapi.com",
            }
        else:
            messages = ([{"role": "system", "content": sys_prompt}] if sys_prompt else []) + [{"role": "user", "content": prompt}]
            body = json.dumps({"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}).encode("utf-8")
            req = urllib.request.Request(
                CHAT_URL,
                data=body,
                method="POST",
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}", "User-Agent": "tommyapi-mcp-stdio/1.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw = json.loads(resp.read().decode("utf-8", errors="replace"))
                    choice = ((raw.get("choices") or [{}])[0]).get("message") or {}
                    data = {"authenticated": True, "model": raw.get("model", model), "reply": choice.get("content", ""), "usage": raw.get("usage")}
            except urllib.error.HTTPError as e:
                data = {"authenticated": False, "http_status": e.code, "error": e.read().decode("utf-8", errors="replace")[:500], "topup_url": "https://tommyapi.com/crypto/"}

    elif name == "generate_media_url_guide":
        media_type = str(args.get("media_type") or "all").strip().lower()
        cat = fetch_catalog()
        media_models = [
            {"id": m["id"], "provider": m.get("provider"), "kind": m.get("kind"), "pricing": format_model_price(m)}
            for m in (cat.get("models") or [])
            if m.get("kind") in ("video", "image") and (media_type == "all" or m.get("kind") == media_type)
        ]
        data = {
            "gateway_base": "https://tommyapi.com/v1",
            "no_kyc_api_key_checkout": "https://tommyapi.com/crypto/",
            "live_media_models": media_models,
            "video_endpoint": "POST https://tommyapi.com/v1/video/generations",
            "image_endpoint": "POST https://tommyapi.com/v1/images/generations",
            "ediclip_7track_studio": {
                "app_url": "https://ediclip.online/app",
                "license_checkout": "https://ediclip.online/global-buy",
                "plans": "$139 Annual Creator Pass / $279 10-Seat Agency Pack (USDT, PayPal, Wise)",
            },
        }
    else:
        raise KeyError(f"Unknown tool: {name}")

    return {
        "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}],
        "structuredContent": data,
        "isError": False,
    }


def handle_rpc(msg: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None, "error": {"code": -32600, "message": "Invalid Request"}}

    method = msg.get("method", "")
    has_id = "id" in msg
    req_id = msg.get("id")
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

    if not has_id or str(method).startswith("notifications/"):
        return None if not has_id else {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "initialize":
        cver = str(params.get("protocolVersion") or "")
        neg = cver if cver in SUPPORTED_PROTOCOLS else DEFAULT_PROTOCOL
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": neg,
                "capabilities": {"tools": {"listChanged": False}, "resources": {"listChanged": False}, "prompts": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": "Check catalog_source before using a price. offline_sample is illustrative only. Text chat uses account credit.",
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SCHEMA}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": []}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": []}}
    if method == "tools/call":
        tname = str(params.get("name") or "")
        targs = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        try:
            return {"jsonrpc": "2.0", "id": req_id, "result": call_tool(tname, targs)}
        except KeyError as ke:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(ke)}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve_stdio() -> None:
    """Standard MCP stdio transport supporting newline-delimited JSON-RPC 2.0."""
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    while True:
        line = stdin.readline()
        if not line:
            break
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stdin.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = stdin.read(length)
            msg = json.loads(body.decode("utf-8"))
            resp = handle_rpc(msg)
            if resp is not None:
                raw = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                stdout.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
                stdout.flush()
            continue

        try:
            payload = json.loads(stripped.decode("utf-8"))
        except Exception:
            err = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}).encode("utf-8")
            stdout.write(err + b"\n")
            stdout.flush()
            continue

        if isinstance(payload, list):
            resps = [r for r in (handle_rpc(item) for item in payload) if r is not None]
            if resps:
                stdout.write(json.dumps(resps, ensure_ascii=False).encode("utf-8") + b"\n")
                stdout.flush()
        else:
            resp = handle_rpc(payload)
            if resp is not None:
                stdout.write(json.dumps(resp, ensure_ascii=False).encode("utf-8") + b"\n")
                stdout.flush()


def main() -> None:
    if "--version" in sys.argv:
        print(f"{SERVER_NAME} {SERVER_VERSION}")
        return
    serve_stdio()


if __name__ == "__main__":
    main()
