"""
Cost & Resource Tracker + Full Audit Trail.

Every LLM call and every agent action is logged to a local, append-only
JSONL file under CTE_DATA_DIR. Nothing leaves the machine (zero telemetry).
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Optional

from caterya_enterprise.config import settings

logger = logging.getLogger("caterya.cost_tracker")


@dataclass
class CostEntry:
    timestamp: float
    provider: str
    model: str
    cost_usd: float
    latency_s: float


@dataclass
class AuditEntry:
    timestamp: float
    project_id: str
    agent: str
    action: str
    detail: dict[str, Any]
    trust_score: Optional[float] = None


class CostTracker:
    """Accumulates spend within a run and persists an audit trail to disk."""

    def __init__(self) -> None:
        self._entries: list[CostEntry] = []
        self.audit_path: Path = settings.data_dir / "audit_trail.jsonl"

    def record(self, provider: str, model: str, cost_usd: float, latency_s: float) -> None:
        entry = CostEntry(time.time(), provider, model, cost_usd, latency_s)
        self._entries.append(entry)
        if self.total_cost() > settings.max_usd_per_run:
            logger.warning(
                "Run cost $%.4f exceeds CTE_MAX_USD_PER_RUN ($%.2f). "
                "Consider switching CTE_MODE to 'offline'.",
                self.total_cost(),
                settings.max_usd_per_run,
            )

    def total_cost(self) -> float:
        return sum(e.cost_usd for e in self._entries)

    def summary(self) -> dict[str, Any]:
        by_provider: dict[str, float] = {}
        for e in self._entries:
            by_provider[e.provider] = by_provider.get(e.provider, 0.0) + e.cost_usd
        return {
            "total_cost_usd": round(self.total_cost(), 6),
            "num_calls": len(self._entries),
            "by_provider": {k: round(v, 6) for k, v in by_provider.items()},
        }

    def audit(
        self,
        project_id: str,
        agent: str,
        action: str,
        detail: dict[str, Any],
        trust_score: Optional[float] = None,
    ) -> None:
        entry = AuditEntry(time.time(), project_id, agent, action, detail, trust_score)
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        with self.audit_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")

    def read_audit(self, project_id: Optional[str] = None) -> list[dict[str, Any]]:
        if not self.audit_path.exists():
            return []
        rows = [json.loads(line) for line in self.audit_path.read_text(encoding="utf-8").splitlines() if line]
        if project_id:
            rows = [r for r in rows if r["project_id"] == project_id]
        return rows
