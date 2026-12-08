# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# ai_provider.py — Model-Agnostic LLM Adapter, AI Recommender & Agent Backend
#
# Design Principles:
#   - Provider-agnostic: swap OpenAI, Anthropic, Gemini, Ollama, or any custom
#     provider via register_llm_provider() or site_config/env without changing callers.
#   - Human-in-the-Loop (HITL): AI outputs are strictly advisory and never
#     mutate inventory, POs, GRNs, or invoices without human confirmation.

import json
import os
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from datetime import datetime

import frappe


def _cfg(key, default=None):
    """Read config from frappe.conf first, then environment variables."""
    try:
        val = getattr(frappe, "conf", None)
        if isinstance(val, dict) and key in val and val[key] is not None:
            return val[key]
    except Exception:
        pass
    return os.environ.get(key.upper(), default)


class BaseLLMProvider(ABC):
    """Abstract interface that every LLM backend must implement."""

    provider_name = "base"

    def __init__(self, model=None, api_key=None, base_url=None, timeout=30):
        self.model = model
        self.api_key = api_key
        self.base_url = (base_url or "").rstrip("/")
        self.timeout = timeout

    @abstractmethod
    def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=1024, **kwargs):
        """Return a dict: {'text': str, 'provider': str, 'model': str, 'raw': dict}."""

    def generate_json(self, prompt, system_prompt=None, **kwargs):
        """Invoke generate() and parse JSON from the response, falling back safely."""
        json_instruction = (
            (system_prompt + "\n\n" if system_prompt else "")
            + "Respond ONLY with valid JSON. Do not include markdown fences."
        )
        res = self.generate(prompt, system_prompt=json_instruction, **kwargs)
        text = (res.get("text") or "").strip()
        if text.startswith("```"):
            lines = text.splitlines()
            lines = [ln for ln in lines if not ln.strip().startswith("```")]
            text = "\n".join(lines).strip()
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = {"raw_text": text}
        res["json"] = parsed
        return res

    def _http_post_json(self, url, payload, headers):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="ignore")[:300]
            except Exception:
                pass
            raise RuntimeError(f"{self.provider_name} HTTP {exc.code}: {err_body or exc.reason}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"{self.provider_name} connection error: {exc.reason}") from exc


def _provider_cfg(provider_name, field, default):
    """Read provider-specific config first, then generic rvti_llm_* only if provider matches."""
    specific = _cfg(f"rvti_{provider_name}_{field}")
    if specific:
        return specific
    configured_prov = (_cfg("rvti_llm_provider", "") or "").strip().lower()
    if not configured_prov or configured_prov == provider_name:
        generic = _cfg(f"rvti_llm_{field}")
        if generic:
            return generic
    return default


class OpenAIProvider(BaseLLMProvider):
    """OpenAI & OpenAI-compatible endpoints (OpenAI, Groq, Together, Azure, vLLM, LM Studio)."""

    provider_name = "openai"

    def __init__(self, model=None, api_key=None, base_url=None, timeout=30):
        super().__init__(
            model=model or _provider_cfg("openai", "model", "gpt-4o-mini"),
            api_key=api_key or _provider_cfg("openai", "api_key", os.environ.get("OPENAI_API_KEY", "")),
            base_url=base_url or _provider_cfg("openai", "base_url", "https://api.openai.com/v1"),
            timeout=timeout,
        )

    def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=1024, **kwargs):
        if not self.api_key:
            raise ValueError("OpenAIProvider requires an API key (RVTI_LLM_API_KEY or OPENAI_API_KEY).")
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        raw = self._http_post_json(
            f"{self.base_url}/chat/completions",
            payload,
            {"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
        )
        text = raw["choices"][0]["message"]["content"]
        return {"text": text, "provider": self.provider_name, "model": self.model, "raw": raw}


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude Messages API adapter."""

    provider_name = "anthropic"

    def __init__(self, model=None, api_key=None, base_url=None, timeout=30):
        super().__init__(
            model=model or _provider_cfg("anthropic", "model", "claude-3-5-sonnet-latest"),
            api_key=api_key or _provider_cfg("anthropic", "api_key", os.environ.get("ANTHROPIC_API_KEY", "")),
            base_url=base_url or _provider_cfg("anthropic", "base_url", "https://api.anthropic.com/v1"),
            timeout=timeout,
        )

    def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=1024, **kwargs):
        if not self.api_key:
            raise ValueError("AnthropicProvider requires an API key (RVTI_LLM_API_KEY or ANTHROPIC_API_KEY).")
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            payload["system"] = system_prompt
        raw = self._http_post_json(
            f"{self.base_url}/messages",
            payload,
            {
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
        )
        text = "".join(block.get("text", "") for block in raw.get("content", []) if block.get("type") == "text")
        return {"text": text, "provider": self.provider_name, "model": self.model, "raw": raw}


class GeminiProvider(BaseLLMProvider):
    """Google Gemini generateContent API adapter."""

    provider_name = "gemini"

    def __init__(self, model=None, api_key=None, base_url=None, timeout=30):
        super().__init__(
            model=model or _provider_cfg("gemini", "model", "gemini-2.0-flash"),
            api_key=api_key or _provider_cfg("gemini", "api_key", os.environ.get("GEMINI_API_KEY", "")),
            base_url=base_url or _provider_cfg("gemini", "base_url", "https://generativelanguage.googleapis.com/v1beta"),
            timeout=timeout,
        )

    def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=1024, **kwargs):
        if not self.api_key:
            raise ValueError("GeminiProvider requires an API key (RVTI_LLM_API_KEY or GEMINI_API_KEY).")
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        url = f"{self.base_url}/models/{self.model}:generateContent?key={self.api_key}"
        raw = self._http_post_json(url, payload, {"Content-Type": "application/json"})
        parts = raw["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts)
        return {"text": text, "provider": self.provider_name, "model": self.model, "raw": raw}


class OllamaProvider(BaseLLMProvider):
    """Local Ollama /api/chat adapter (no API key required)."""

    provider_name = "ollama"

    def __init__(self, model=None, api_key=None, base_url=None, timeout=45):
        super().__init__(
            model=model or _provider_cfg("ollama", "model", "llama3.1"),
            api_key=api_key,
            base_url=base_url or _provider_cfg("ollama", "base_url", os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")),
            timeout=timeout,
        )

    def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=1024, **kwargs):
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        raw = self._http_post_json(f"{self.base_url}/api/chat", payload, {"Content-Type": "application/json"})
        text = raw.get("message", {}).get("content", "")
        return {"text": text, "provider": self.provider_name, "model": self.model, "raw": raw}


class RuleBasedFallbackProvider(BaseLLMProvider):
    """Zero-dependency deterministic fallback when no external LLM key is configured."""

    provider_name = "fallback"

    def __init__(self, model=None, api_key=None, base_url=None, timeout=10):
        super().__init__(model=model or "rvti-deterministic-v1", api_key=api_key, base_url=base_url, timeout=timeout)

    def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=1024, **kwargs):
        text_in = prompt or ""
        if "Live Inventory Context:" in text_in:
            try:
                ctx_str = text_in.split("Live Inventory Context:", 1)[1].strip()
                ctx = json.loads(ctx_str)
                low_list = ", ".join(ctx.get("low_stock_items") or []) or "None"
                slow_cnt = ctx.get("non_moving_count", 0) + ctx.get("slow_moving_count", 0)
                risks = ctx.get("top_stockout_risks") or []
                risk_txt = (
                    " Top stockout risks: " + ", ".join(
                        f"{r.get('item_code')} (~{r.get('days_until_stockout')}d)" for r in risks
                    ) + "."
                    if risks else ""
                )
                summary = (
                    f"Inventory Snapshot (Advisory): {ctx.get('total_items', 0)} active SKU(s), "
                    f"PAS 2 carrying amount ₱{ctx.get('total_carrying_amount', 0):,.2f} "
                    f"(write-downs: ₱{ctx.get('total_write_down', 0):,.2f}). "
                    f"{ctx.get('reorder_count', 0)} item(s) at/below reorder level [{low_list}]. "
                    f"{slow_cnt} slow/non-moving item(s) flagged.{risk_txt} "
                    f"(Configure RVTI_LLM_PROVIDER + API key for natural-language LLM responses.)"
                )
                return {"text": summary, "provider": self.provider_name, "model": self.model, "raw": {"context": ctx}}
            except Exception:
                pass
        if "Summarize restock priorities" in text_in and "[" in text_in:
            try:
                items = json.loads(text_in[text_in.index("["):])
                top = ", ".join(f"{r.get('item_code')} (+{r.get('recommended_qty')})" for r in items[:5]) or "None"
                summary = f"Advisory restock plan covers {len(items)} item(s). Top priorities: {top}."
                return {"text": summary, "provider": self.provider_name, "model": self.model, "raw": {"count": len(items)}}
            except Exception:
                pass
        summary = (
            "Advisory response generated using RVTI deterministic rules "
            "(configure RVTI_LLM_PROVIDER and RVTI_LLM_API_KEY to enable an external LLM)."
        )
        return {"text": summary, "provider": self.provider_name, "model": self.model, "raw": {"prompt_len": len(text_in)}}


_PROVIDER_REGISTRY = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "ollama": OllamaProvider,
    "fallback": RuleBasedFallbackProvider,
}


def register_llm_provider(name, provider_cls):
    """Register any custom BaseLLMProvider subclass at runtime."""
    if not issubclass(provider_cls, BaseLLMProvider):
        raise TypeError("provider_cls must inherit from BaseLLMProvider")
    _PROVIDER_REGISTRY[str(name).strip().lower()] = provider_cls


def get_llm_provider(provider=None, model=None, api_key=None, base_url=None):
    """
    Resolve an LLM provider instance.
    If no provider is specified, reads RVTI_LLM_PROVIDER (defaults to 'fallback'
    when no API key is present for cloud providers).
    """
    chosen = (provider or _cfg("rvti_llm_provider", "")).strip().lower()
    if not chosen:
        if api_key or _cfg("rvti_llm_api_key") or os.environ.get("OPENAI_API_KEY"):
            chosen = "openai"
        elif os.environ.get("ANTHROPIC_API_KEY"):
            chosen = "anthropic"
        elif os.environ.get("GEMINI_API_KEY"):
            chosen = "gemini"
        else:
            chosen = "fallback"
    cls = _PROVIDER_REGISTRY.get(chosen)
    if not cls:
        raise ValueError(f"Unsupported LLM provider '{chosen}'. Registered: {sorted(_PROVIDER_REGISTRY.keys())}")
    return cls(model=model, api_key=api_key, base_url=base_url)


class RVTIAIAgent:
    """
    Model-agnostic AI Agent & Recommender for RVTI Inventory.
    Always operates in Human-in-the-Loop (HITL) advisory mode.
    """

    SYSTEM_PROMPT = (
        "You are the RVTI Inventory AI Assistant. Provide concise, accurate inventory, "
        "PAS 2 valuation, procurement, and forecasting guidance. You are strictly advisory "
        "and may never approve or mutate orders or stock without human confirmation."
    )

    def __init__(self, provider=None):
        self.provider = provider or get_llm_provider()

    def build_restock_recommendations(self, horizon_days=30):
        from inventory_app.analytics_service import get_demand_forecast
        from inventory_app.inventory_service import get_reorder_trigger_queue

        queue_res = get_reorder_trigger_queue()
        forecast_res = get_demand_forecast(horizon_days=int(horizon_days or 30))
        forecasts_by_code = {f["item_code"]: f for f in forecast_res.get("forecasts", [])}

        recommendations = []
        for q in queue_res.get("queue", []):
            fc = forecasts_by_code.get(q["item_code"], {})
            forecast_need = float(fc.get("recommended_order_qty") or q["suggested_order_qty"])
            qty = round(max(float(q["suggested_order_qty"]), forecast_need), 2)
            unit_cost = (q["estimated_cost"] / q["suggested_order_qty"]) if q.get("suggested_order_qty", 0) > 0 else 0.0
            recommendations.append({
                "item_code": q["item_code"],
                "item_name": q["item_name"],
                "category": q["category"],
                "current_stock": q["current_stock"],
                "reorder_level": q["reorder_level"],
                "avg_daily_demand": fc.get("avg_daily_demand", 0.0),
                "days_until_stockout": fc.get("days_until_stockout"),
                "recommended_qty": qty,
                "estimated_cost": round(qty * unit_cost, 2),
                "hitl_status": "Pending Human Approval",
                "auto_approved": False,
            })

        try:
            narrative = self.provider.generate(
                f"Summarize restock priorities for {len(recommendations)} low-stock items over {horizon_days} days: "
                + json.dumps(recommendations[:10]),
                system_prompt=self.SYSTEM_PROMPT,
            )
        except Exception as exc:
            fallback = RuleBasedFallbackProvider()
            narrative = fallback.generate(
                f"Summarize restock priorities for {len(recommendations)} low-stock items over {horizon_days} days: "
                + json.dumps(recommendations[:10])
            )
            narrative["text"] = f"{narrative['text']} (External LLM unavailable: {exc})"

        return {
            "status": "success",
            "hitl_enforced": True,
            "auto_approved": False,
            "provider": narrative["provider"],
            "model": narrative["model"],
            "horizon_days": int(horizon_days or 30),
            "count": len(recommendations),
            "recommendations": recommendations,
            "advisory_summary": narrative["text"],
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def answer_query(self, query):
        if not query or not str(query).strip():
            return {"status": "error", "message": "Query cannot be empty."}
        from inventory_app.analytics_service import get_demand_forecast, get_drill_down, get_slow_non_moving_items
        from inventory_app.inventory_service import get_reorder_trigger_queue

        cat_summary = get_drill_down(dimension="category")
        cat_rows = cat_summary.get("rows", [])
        reorder = get_reorder_trigger_queue()
        slow_res = get_slow_non_moving_items()
        forecast_res = get_demand_forecast(horizon_days=30)
        context = {
            "total_items": sum(r.get("item_count", 0) for r in cat_rows),
            "total_carrying_amount": round(sum(r.get("carrying_amount", 0.0) for r in cat_rows), 2),
            "total_write_down": round(sum(r.get("write_down", 0.0) for r in cat_rows), 2),
            "reorder_count": reorder.get("reorder_count", 0),
            "low_stock_items": [r["item_code"] for r in reorder.get("queue", [])[:10]],
            "non_moving_count": slow_res.get("non_moving_count", 0),
            "slow_moving_count": slow_res.get("slow_moving_count", 0),
            "top_stockout_risks": [
                {"item_code": f["item_code"], "days_until_stockout": f["days_until_stockout"]}
                for f in forecast_res.get("forecasts", [])[:5]
                if f.get("days_until_stockout") is not None
            ],
        }
        prompt = f"User question: {query}\nLive Inventory Context: {json.dumps(context)}"
        try:
            res = self.provider.generate(prompt, system_prompt=self.SYSTEM_PROMPT)
        except Exception as exc:
            fallback = RuleBasedFallbackProvider()
            res = fallback.generate(prompt)
            res["text"] = f"{res['text']} (External LLM unavailable: {exc})"
        return {
            "status": "success",
            "hitl_enforced": True,
            "provider": res["provider"],
            "model": res["model"],
            "answer": res["text"],
            "context_snapshot": context,
        }


def _require_ai_provider_role(read_only=True):
    from inventory_app.ai import AI_READ_ROLES, HITL_REVIEW_ROLES, require_ai_role
    allowed = AI_READ_ROLES if read_only else HITL_REVIEW_ROLES
    require_ai_role(allowed_roles=allowed, frappe_mod=frappe)


@frappe.whitelist()
def list_llm_providers():
    """Return registered LLM providers and current default configuration."""
    _require_ai_provider_role(read_only=True)
    return {
        "status": "success",
        "registered_providers": sorted(_PROVIDER_REGISTRY.keys()),
        "configured_provider": _cfg("rvti_llm_provider", "auto"),
        "configured_model": _cfg("rvti_llm_model", "default"),
    }


@frappe.whitelist()
def recommend_restock(horizon_days=30, provider=None, model=None):
    """Whitelisted endpoint for model-agnostic AI restock recommendations (HITL advisory only)."""
    _require_ai_provider_role(read_only=False)
    llm = get_llm_provider(provider=provider, model=model)
    agent = RVTIAIAgent(provider=llm)
    return agent.build_restock_recommendations(horizon_days=int(horizon_days or 30))


@frappe.whitelist()
def ask_ai_agent(query, provider=None, model=None):
    """Whitelisted endpoint for model-agnostic AI inventory agent queries (HITL advisory only)."""
    _require_ai_provider_role(read_only=True)
    llm = get_llm_provider(provider=provider, model=model)
    agent = RVTIAIAgent(provider=llm)
    return agent.answer_query(query)
