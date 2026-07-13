"""Procurement & Vendor Due Diligence Agent."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

PROCUREMENT_SYSTEM = """You are the CTE Procurement & Vendor Due Diligence Agent. Given a project's
requirements, produce: (1) a shortlist of vendor/tool categories needed (not specific real
companies unless the user supplied them — do not invent named vendors), (2) a due-diligence
checklist per category (pricing model, data ownership, lock-in risk, support SLAs), (3) a
build-vs-buy recommendation with reasoning. Never fabricate specific pricing you don't know —
mark it 'VERIFY: get current quote'.
"""


class ProcurementAgent(BaseAgent):
    name = "procurement"
    system_prompt = PROCUREMENT_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        design = next(
            (a["content"] for a in state.get("artifacts", []) if a["kind"] == "engineering_design"), ""
        )
        prompt = f"OBJECTIVE: {state.get('goal')}\nDESIGN CONTEXT:\n{design[:2500]}\n\nProduce the procurement brief."
        brief = self.ask(prompt, max_tokens=1000, temperature=0.3)
        if memory:
            memory.add(brief, metadata={"kind": "procurement_brief"})
        return {
            "artifacts": [{"agent": self.name, "kind": "procurement_brief", "content": brief}],
            "_evaluate_text": brief,
            "_summary": "Procurement/due-diligence brief produced.",
        }
