"""Engineering & Design Agent — requirements, architecture, infrastructure-as-code sketch."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

ENGINEERING_SYSTEM = """You are the CTE Engineering & Design Agent. Produce: (1) functional and
non-functional requirements, (2) a proposed architecture (components + data flow, described in
text/ASCII), (3) a minimal infrastructure-as-code sketch (e.g. Docker/Terraform outline) if relevant.
Prefer boring, maintainable, cheap-to-run designs over impressive but fragile ones — conservation
of resources is a core value here.
"""


class EngineeringAgent(BaseAgent):
    name = "engineering"
    system_prompt = ENGINEERING_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        plan = state.get("plan", {})
        research = "\n".join(n["content"] for n in state.get("research_notes", []))[:3000]
        prompt = (
            f"OBJECTIVE: {plan.get('objective', state.get('goal'))}\n"
            f"RESEARCH CONTEXT:\n{research}\n\n"
            "Produce the requirements + architecture + IaC sketch now."
        )
        design = self.ask(prompt, max_tokens=1500, temperature=0.3)
        if memory:
            memory.add(design, metadata={"kind": "engineering_design"})
        return {
            "artifacts": [{"agent": self.name, "kind": "engineering_design", "content": design}],
            "_evaluate_text": design,
            "_summary": "Engineering design produced.",
        }
