"""
Shared LangGraph state schema for the CTE Supervisor graph.

This is the single source of truth that flows through every node. Agents
read what they need from it and return a partial dict that LangGraph merges
back in (standard reducer pattern).
"""
from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, Optional, TypedDict

AgentName = Literal[
    "supervisor",
    "planner",
    "research",
    "engineering",
    "procurement",
    "contract",
    "producer",
    "ethics_qc",
    "corrector",
    "marketer",
    "finance",
    "quantum",
    "productizer",
    "oversight",
    "end",
]


def _append(existing: list, new: list) -> list:
    return existing + new


class CTEState(TypedDict, total=False):
    # --- identity & routing ---
    project_id: str
    goal: str
    domain: str  # one of: engineering, procurement, consultant, contractor, finance, general
    next_agent: AgentName
    route_history: Annotated[list[str], _append]

    # --- working memory of this run ---
    plan: Optional[dict[str, Any]]
    research_notes: Annotated[list[dict[str, Any]], _append]
    artifacts: Annotated[list[dict[str, Any]], _append]  # {"agent":..., "kind":..., "content":...}
    messages: Annotated[list[dict[str, Any]], _append]  # human-readable log for the UI

    # --- quality gate ---
    trust_scores: Annotated[list[dict[str, Any]], _append]
    revision_count: int
    max_revisions: int

    # --- human-in-the-loop ---
    requires_human_approval: bool
    human_approved: Optional[bool]
    human_feedback: Optional[str]

    # --- financial guardrails ---
    total_cost_usd: float

    # --- final output ---
    final_report: Optional[str]
    product_bundle_path: Optional[str]
