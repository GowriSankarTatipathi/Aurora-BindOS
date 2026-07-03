"""
LLM client abstraction.

The pipeline calls an LLM for the genuinely fuzzy jobs (reading a free-text
broker note, summarising exposure). To keep the repo runnable by anyone -
including in CI with no API key - this exposes a single `complete()` call with
two backends:

  * "anthropic" / "openai" : real API calls, used when a key is present
  * "offline"              : a deterministic, rule-based stand-in

The offline backend means `python -m aurora.run` works out of the box; set
AURORA_LLM=anthropic and ANTHROPIC_API_KEY=... to use a real model.
"""
from __future__ import annotations

import json
import os
import re


class LLMClient:
    def __init__(self, backend: str | None = None):
        self.backend = backend or os.getenv("AURORA_LLM", "offline")

    def complete(self, system: str, user: str) -> str:
        if self.backend == "anthropic":
            return self._anthropic(system, user)
        if self.backend == "openai":
            return self._openai(system, user)
        return self._offline(system, user)

    # --- real backends (only imported if used) -------------------------------
    def _anthropic(self, system: str, user: str) -> str:
        import anthropic  # pip install anthropic

        client = anthropic.Anthropic()
        msg = client.messages.create(
            model=os.getenv("AURORA_MODEL", "claude-3-5-sonnet-latest"),
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return msg.content[0].text

    def _openai(self, system: str, user: str) -> str:
        from openai import OpenAI  # pip install openai

        client = OpenAI()
        resp = client.chat.completions.create(
            model=os.getenv("AURORA_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return resp.choices[0].message.content

    # --- offline deterministic fallback --------------------------------------
    def _offline(self, system: str, user: str) -> str:
        """
        A tiny rule-based stand-in. It is intentionally simple: it pulls a few
        fields out of the text so the pipeline can run end-to-end with no key.
        Real reasoning quality comes from the API backends above.
        """
        text = user
        out: dict = {}

        m = re.search(r"\$?([\d,.]+)\s*(?:million|M)\b", text, re.I)
        if m:
            out["coverage_limit"] = float(m.group(1).replace(",", "")) * 1_000_000

        if re.search(r"general liability|\bGL\b", text, re.I):
            out["coverage_type"] = "General Liability"

        m = re.search(r"deadline[:\s]*([^\n.]+)", text, re.I)
        if m:
            out["deadline"] = m.group(1).strip()

        # crude summary line
        out["summary"] = " ".join(text.split())[:180]
        return json.dumps(out)
