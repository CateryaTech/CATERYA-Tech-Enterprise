"""Research & Analyst Agent — market/technical/vendor research and due-diligence groundwork."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

RESEARCH_SYSTEM = """You are the CTE Research & Analyst Agent. Produce a structured research
brief covering: market context, comparable solutions/competitors, technical constraints,
and open questions that need human or vendor input. Be explicit about what is inference vs.
verified fact — you have no live internet access, so flag anything time-sensitive as
'VERIFY: <what to check>' rather than stating it as current fact.
"""


class ResearchAgent(BaseAgent):
    name = "research"
    system_prompt = RESEARCH_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        plan = state.get("plan", {})
        context = memory.context_block(state.get("goal", "")) if memory else ""
        prompt = (
            f"OBJECTIVE: {plan.get('objective', state.get('goal'))}\n"
            f"MILESTONES: {plan.get('milestones', [])}\n"
            f"PRIOR PROJECT MEMORY (may be empty):\n{context}\n\n"
            "Write the research brief now."
        )
        brief = self.ask(prompt, max_tokens=1200, temperature=0.3)

        if memory:
            memory.add(brief, metadata={"kind": "research_brief"})

        note = {"title": "Research Brief", "content": brief}
        return {
            "research_notes": [note],
            "artifacts": [{"agent": self.name, "kind": "research_brief", "content": brief}],
            "_evaluate_text": brief,
            "_summary": "Research brief produced.",
        }
