"""
Intelligent Hybrid LLM Router.

Priority order is configurable via CTE_MODE:
  - "offline": llama.cpp -> Ollama -> (fails loud, no silent cloud fallback)
  - "hybrid" : llama.cpp -> Ollama -> cheapest available cloud provider
  - "cloud"  : cheapest available cloud provider -> local as last resort

Design goals:
  - Never crash the whole graph because one backend is missing; degrade gracefully.
  - Track every call's cost/latency for the Cost & Resource Tracker.
  - Interface-agnostic: agents call `router.complete(...)`, never a specific SDK.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from caterya_enterprise.config import settings
from caterya_enterprise.tools.cost_tracker import CostTracker

logger = logging.getLogger("caterya.llm_router")

# Rough, editable public per-1M-token price table (USD) used only for budgeting estimates.
_PRICE_TABLE = {
    "anthropic": {"input": 3.00, "output": 15.00},
    "openai": {"input": 0.40, "output": 1.60},
    "groq": {"input": 0.05, "output": 0.08},
    "together": {"input": 0.18, "output": 0.18},
    "fireworks": {"input": 0.20, "output": 0.20},
    "openrouter": {"input": 0.15, "output": 0.60},
    "local": {"input": 0.0, "output": 0.0},
}


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    latency_s: float
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    degraded: bool = False


class LLMRouter:
    """Routes a completion request through local-first or cloud-first chains."""

    def __init__(self, cost_tracker: Optional[CostTracker] = None) -> None:
        self.cost_tracker = cost_tracker or CostTracker()
        self._client = httpx.Client(timeout=120.0)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def complete(
        self,
        prompt: str,
        system: str = "",
        max_tokens: int = 1024,
        temperature: float = 0.3,
        prefer: Optional[str] = None,
    ) -> LLMResponse:
        """Route a single completion request through the configured chain."""
        chain = self._build_chain(prefer)
        last_error: Optional[Exception] = None

        for backend in chain:
            try:
                return self._call_backend(backend, prompt, system, max_tokens, temperature)
            except Exception as exc:  # noqa: BLE001 - deliberately broad, we degrade gracefully
                logger.warning("Backend '%s' failed: %s", backend, exc)
                last_error = exc
                continue

        # Every backend failed: return a clearly-marked degraded response instead of crashing.
        logger.error("All LLM backends failed. Last error: %s", last_error)
        return LLMResponse(
            text=(
                "[CTE-DEGRADED] No LLM backend was reachable. Configure at least one of: "
                "Ollama (local), llama.cpp (local), or a cloud API key in .env."
            ),
            provider="none",
            model="none",
            latency_s=0.0,
            degraded=True,
        )

    # ------------------------------------------------------------------ #
    # Chain construction
    # ------------------------------------------------------------------ #
    def _build_chain(self, prefer: Optional[str]) -> list[str]:
        if prefer:
            return [prefer]

        local_chain = ["llamacpp", "ollama"]
        # Cheapest-first ordering; providers with no configured API key are skipped
        # automatically, so users only need to set whichever keys they actually have.
        cloud_chain = [
            p
            for p in ("groq", "together", "fireworks", "openrouter", "anthropic", "openai")
            if getattr(settings, f"{p}_api_key", "")
        ]

        if settings.mode == "offline":
            return local_chain
        if settings.mode == "cloud":
            return cloud_chain + local_chain
        # hybrid (default)
        return local_chain + cloud_chain

    # ------------------------------------------------------------------ #
    # Backend dispatch
    # ------------------------------------------------------------------ #
    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
    def _call_backend(
        self, backend: str, prompt: str, system: str, max_tokens: int, temperature: float
    ) -> LLMResponse:
        start = time.time()

        if backend == "ollama":
            text = self._call_ollama(prompt, system, max_tokens, temperature)
            provider, model = "local", settings.ollama_model
        elif backend == "llamacpp":
            text = self._call_llamacpp(prompt, system, max_tokens, temperature)
            provider, model = "local", settings.llamacpp_model_path or "llama.cpp"
        elif backend == "anthropic":
            text = self._call_anthropic(prompt, system, max_tokens, temperature)
            provider, model = "anthropic", settings.anthropic_model
        elif backend == "openai":
            text = self._call_openai(prompt, system, max_tokens, temperature)
            provider, model = "openai", settings.openai_model
        elif backend == "groq":
            text = self._call_groq(prompt, system, max_tokens, temperature)
            provider, model = "groq", settings.groq_model
        elif backend == "together":
            text = self._call_together(prompt, system, max_tokens, temperature)
            provider, model = "together", settings.together_model
        elif backend == "fireworks":
            text = self._call_fireworks(prompt, system, max_tokens, temperature)
            provider, model = "fireworks", settings.fireworks_model
        elif backend == "openrouter":
            text = self._call_openrouter(prompt, system, max_tokens, temperature)
            provider, model = "openrouter", settings.openrouter_model
        else:
            raise ValueError(f"Unknown backend: {backend}")

        latency = time.time() - start
        in_tok = max(1, len(prompt) // 4)
        out_tok = max(1, len(text) // 4)
        price = _PRICE_TABLE.get(provider, _PRICE_TABLE["local"])
        cost = (in_tok / 1_000_000) * price["input"] + (out_tok / 1_000_000) * price["output"]

        self.cost_tracker.record(provider=provider, model=model, cost_usd=cost, latency_s=latency)

        return LLMResponse(
            text=text,
            provider=provider,
            model=model,
            latency_s=latency,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost_usd=cost,
        )

    # ------------------------------------------------------------------ #
    # Local backends
    # ------------------------------------------------------------------ #
    def _call_ollama(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        payload: dict[str, Any] = {
            "model": settings.ollama_model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        headers: dict[str, str] = {}
        # If OLLAMA_API_KEY is set (Ollama Cloud/Turbo), talk to the cloud host with a
        # Bearer token instead of assuming a local daemon on localhost:11434.
        if settings.ollama_api_key:
            host = settings.ollama_cloud_host
            headers["Authorization"] = f"Bearer {settings.ollama_api_key}"
        else:
            host = settings.ollama_host
        resp = self._client.post(f"{host}/api/generate", json=payload, headers=headers)
        resp.raise_for_status()
        return resp.json().get("response", "").strip()

    def _call_llamacpp(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        if not settings.llamacpp_model_path:
            raise RuntimeError("LLAMACPP_MODEL_PATH not configured")
        from llama_cpp import Llama  # local import: heavy, optional dependency

        if not hasattr(self, "_llama_instance"):
            self._llama_instance = Llama(
                model_path=settings.llamacpp_model_path,
                n_ctx=settings.llamacpp_n_ctx,
                verbose=False,
            )
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        out = self._llama_instance(
            full_prompt, max_tokens=max_tokens, temperature=temperature, stop=["</s>"]
        )
        return out["choices"][0]["text"].strip()

    # ------------------------------------------------------------------ #
    # Cloud backends (all optional, only invoked if key is present)
    # ------------------------------------------------------------------ #
    def _call_anthropic(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        import anthropic

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        msg = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system or "You are a helpful enterprise AI agent.",
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in msg.content if block.type == "text").strip()

    def _call_openai(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        resp = client.chat.completions.create(
            model=settings.openai_model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system or "You are a helpful enterprise AI agent."},
                {"role": "user", "content": prompt},
            ],
        )
        return (resp.choices[0].message.content or "").strip()

    def _call_groq(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        from groq import Groq

        client = Groq(api_key=settings.groq_api_key)
        resp = client.chat.completions.create(
            model=settings.groq_model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system or "You are a helpful enterprise AI agent."},
                {"role": "user", "content": prompt},
            ],
        )
        return (resp.choices[0].message.content or "").strip()

    def _call_together(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        from together import Together

        client = Together(api_key=settings.together_api_key)
        resp = client.chat.completions.create(
            model=settings.together_model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system or "You are a helpful enterprise AI agent."},
                {"role": "user", "content": prompt},
            ],
        )
        return (resp.choices[0].message.content or "").strip()

    def _call_fireworks(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        # Fireworks exposes an OpenAI-compatible Chat Completions endpoint.
        resp = self._client.post(
            "https://api.fireworks.ai/inference/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.fireworks_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.fireworks_model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": [
                    {"role": "system", "content": system or "You are a helpful enterprise AI agent."},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def _call_openrouter(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        # OpenRouter is also OpenAI-compatible; routes to whichever underlying model you pick.
        resp = self._client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.openrouter_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.openrouter_model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": [
                    {"role": "system", "content": system or "You are a helpful enterprise AI agent."},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
