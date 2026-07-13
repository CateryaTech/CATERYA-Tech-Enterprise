"""
Builds the CTE Supervisor StateGraph: a stateful, cyclic graph where the
Supervisor agent decides routing after every step (conditional edges),
persisted to local SQLite so runs can pause for Human-in-the-Loop approval
and resume later.
"""
from __future__ import annotations

import sqlite3
from typing import Literal

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph

from caterya_enterprise.agents.contract import ContractAgent
from caterya_enterprise.agents.corrector import CorrectorAgent
from caterya_enterprise.agents.engineering import EngineeringAgent
from caterya_enterprise.agents.ethics_qc import EthicsQCAgent
from caterya_enterprise.agents.finance import FinanceAgent
from caterya_enterprise.agents.marketer import MarketerAgent
from caterya_enterprise.agents.oversight import OversightAgent
from caterya_enterprise.agents.planner import PlannerAgent
from caterya_enterprise.agents.procurement import ProcurementAgent
from caterya_enterprise.agents.producer import ProducerAgent
from caterya_enterprise.agents.productizer import ProductizerAgent
from caterya_enterprise.agents.quantum import QuantumAgent
from caterya_enterprise.agents.research import ResearchAgent
from caterya_enterprise.agents.supervisor import SupervisorAgent
from caterya_enterprise.config import settings
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.llm_router import LLMRouter
from caterya_enterprise.tools.cost_tracker import CostTracker

_ROUTES: list[str] = [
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
]


def _supervisor_router(state: CTEState) -> str:
    nxt = state.get("next_agent", "oversight")
    return nxt if nxt in _ROUTES else "end"


def build_graph(checkpoint_path: str | None = None):
    """Construct and compile the CTE StateGraph. Returns a compiled, runnable graph."""
    router = LLMRouter()
    cost_tracker = router.cost_tracker

    graph = StateGraph(CTEState)

    graph.add_node("supervisor", SupervisorAgent(router, cost_tracker))
    graph.add_node("planner", PlannerAgent(router, cost_tracker))
    graph.add_node("research", ResearchAgent(router, cost_tracker))
    graph.add_node("engineering", EngineeringAgent(router, cost_tracker))
    graph.add_node("procurement", ProcurementAgent(router, cost_tracker))
    graph.add_node("contract", ContractAgent(router, cost_tracker))
    graph.add_node("producer", ProducerAgent(router, cost_tracker))
    graph.add_node("ethics_qc", EthicsQCAgent(router, cost_tracker))
    graph.add_node("corrector", CorrectorAgent(router, cost_tracker))
    graph.add_node("marketer", MarketerAgent(router, cost_tracker))
    graph.add_node("finance", FinanceAgent(router, cost_tracker))
    graph.add_node("quantum", QuantumAgent(router, cost_tracker))
    graph.add_node("productizer", ProductizerAgent(router, cost_tracker))
    graph.add_node("oversight", OversightAgent(router, cost_tracker))

    graph.set_entry_point("supervisor")

    # Every specialist agent reports back to the Supervisor for the next decision.
    for node in _ROUTES:
        if node == "oversight":
            continue  # oversight routes straight to END (see OversightAgent.execute)
        graph.add_edge(node, "supervisor")
    graph.add_edge("oversight", END)

    graph.add_conditional_edges(
        "supervisor",
        _supervisor_router,
        {**{r: r for r in _ROUTES}, "end": END},
    )

    db_path = checkpoint_path or str(settings.sqlite_path)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)

    return graph.compile(checkpointer=checkpointer, interrupt_before=[])
