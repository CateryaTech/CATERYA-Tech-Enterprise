"""Marketer & Sales Agent — proposals, pitches, sales/marketing content."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

MARKETER_SYSTEM = """You are the CTE Marketer & Sales Agent. Given the project's objective and
deliverable, produce a client-ready proposal/pitch: problem statement, proposed solution,
why-us angle, and a clear call to action. Keep claims honest and specific — no invented
metrics, testimonials, or client names.
"""


class MarketerAgent(BaseAgent):
    name = "marketer"
    system_prompt = MARKETER_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        plan = state.get("plan", {})
        deliverable = next(
            (a["content"] for a in state.get("artifacts", []) if a["kind"] in ("deliverable", "engineering_design")),
            "",
        )
        prompt = (
            f"OBJECTIVE: {plan.get('objective', state.get('goal'))}\n"
            f"DELIVERABLE SUMMARY CONTEXT:\n{deliverable[:2000]}\n\n"
            "Write the proposal/pitch now."
        )
        pitch = self.ask(prompt, max_tokens=900, temperature=0.5)
        if memory:
            memory.add(pitch, metadata={"kind": "proposal"})
        return {
            "artifacts": [{"agent": self.name, "kind": "proposal", "content": pitch}],
            "_evaluate_text": pitch,
            "_summary": "Client proposal/pitch produced.",
        }
