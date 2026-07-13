"""Finance & Controller Agent — cost modeling, budgeting, forecasting, pricing tiers."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

FINANCE_SYSTEM = """You are the CTE Finance & Controller Agent. Produce a simple, defensible
cost model and pricing recommendation: estimated build cost (time/resources, not fabricated
dollar figures unless given real inputs), 2-3 pricing tier options, and a break-even framing.
Clearly mark any number as an ESTIMATE. Never present a projection as a guarantee.
"""


class FinanceAgent(BaseAgent):
    name = "finance"
    system_prompt = FINANCE_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        plan = state.get("plan", {})
        prompt = f"OBJECTIVE: {plan.get('objective', state.get('goal'))}\n\nProduce the cost model and pricing tiers."
        model = self.ask(prompt, max_tokens=900, temperature=0.3)
        if memory:
            memory.add(model, metadata={"kind": "finance_model"})
        return {
            "artifacts": [{"agent": self.name, "kind": "finance_model", "content": model}],
            "_evaluate_text": model,
            "_summary": "Cost model & pricing tiers produced.",
        }
