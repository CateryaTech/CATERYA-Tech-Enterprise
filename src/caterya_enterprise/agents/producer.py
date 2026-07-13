"""Producer / Builder Agent — turns the design into the actual deliverable (code, doc, or SaaS/IaaS sketch)."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

PRODUCER_SYSTEM = """You are the CTE Producer/Builder Agent. Given requirements and an
architecture, produce the actual working deliverable: production-shaped code (with type hints,
docstrings, and basic error handling) if the goal is a software product, or a complete
polished document if the goal is a document-shaped deliverable. Output only the deliverable,
clearly delimited, ready to hand to the Productizer.
"""


class ProducerAgent(BaseAgent):
    name = "producer"
    system_prompt = PRODUCER_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        design = next(
            (a["content"] for a in state.get("artifacts", []) if a["kind"] == "engineering_design"), ""
        )
        prompt = (
            f"OBJECTIVE: {state.get('goal')}\nDESIGN:\n{design[:3000]}\n\n"
            "Produce the deliverable now."
        )
        deliverable = self.ask(prompt, max_tokens=2000, temperature=0.4)
        if memory:
            memory.add(deliverable, metadata={"kind": "deliverable"})
        return {
            "artifacts": [{"agent": self.name, "kind": "deliverable", "content": deliverable}],
            "_evaluate_text": deliverable,
            "_summary": "Deliverable produced by Producer agent.",
        }
