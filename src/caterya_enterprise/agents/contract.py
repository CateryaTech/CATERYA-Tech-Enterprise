"""Contract & Compliance Agent — drafts contract-shaped documents and compliance checklists.

IMPORTANT: this agent explicitly disclaims that it does not provide legal advice, and every
artifact it produces is tagged as a draft requiring qualified legal review before use.
"""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

CONTRACT_SYSTEM = """You are the CTE Contract & Compliance Agent. You draft PLAIN-LANGUAGE,
DRAFT-ONLY contract outlines and compliance checklists for a solo founder's own reference.
You are not a lawyer and must never claim the output is legally sound or ready to sign.
Always begin your output with: "DRAFT ONLY — not legal advice, have a licensed lawyer review
before use." Then produce: key clauses to consider, a plain-language checklist, and open
questions a lawyer would need to answer.
"""


class ContractAgent(BaseAgent):
    name = "contract"
    system_prompt = CONTRACT_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        plan = state.get("plan", {})
        prompt = f"OBJECTIVE: {plan.get('objective', state.get('goal'))}\n\nProduce the draft contract/compliance outline."
        draft = self.ask(prompt, max_tokens=1000, temperature=0.2)
        if memory:
            memory.add(draft, metadata={"kind": "contract_draft"})
        return {
            "artifacts": [{"agent": self.name, "kind": "contract_draft", "content": draft}],
            "_evaluate_text": draft,
            "_summary": "Draft contract/compliance outline produced (not legal advice).",
        }
