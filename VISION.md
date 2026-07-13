# VISION — CATERYA Tech Enterprise (CTE)

## Why CTE exists

A solo founder running an EPCF (Engineering, Procurement, Consultant, Contractor,
Finance) business normally has to *be* the researcher, architect, procurement
officer, lawyer-adjacent drafter, builder, marketer, financial controller, and
QA department — all at once. CTE is an autonomous AI workforce that takes on
those roles as a coordinated team of agents, so one person can run a business
that would normally need ten.

## Physics-inspired pillars

Every artifact any agent produces is scored against five pillars before it is
allowed to move forward in the pipeline:

| Pillar | Physical analogy | What it means for an agent's output |
|---|---|---|
| **Conservation** | Conservation of energy | Don't burn more tokens, time, or money than the task needs. |
| **Reciprocity** | Newton's third law (equal & opposite reaction) | The value returned to the user must be proportionate to what it costs/asks of them. |
| **Integrity** | Structural integrity | No fabricated facts; internally consistent; failure modes disclosed, not hidden. |
| **Sovereignty** | Closed-system boundary | The user's data and decisions stay under the user's control — nothing leaves the machine without explicit action. |
| **Resonance** | Resonant frequency matching | The output actually matches the goal/context — not generic boilerplate. |

The **Ethics & QC Agent** and the **BaseAgent** ethics gate apply these
pillars via an LLM-as-judge "debate" pattern (argue for, argue against,
resolve with a score) rather than a single-pass rubric — this catches
one-sided reasoning that a naive scorer would miss.

## Hybrid flow (text diagram)

```
                         ┌─────────────────────┐
                         │      SUPERVISOR      │◄────────────────────────┐
                         │ (routes + HITL gate) │                         │
                         └──────────┬───────────┘                         │
             ┌────────────┬─────────┼─────────┬────────────┐             │
             ▼            ▼         ▼         ▼             ▼             │
        ┌─────────┐ ┌──────────┐ ┌──────┐ ┌──────────┐ ┌──────────┐       │
        │ Planner │ │ Research │ │ Eng. │ │Procurement│ │ Contract │       │
        └────┬────┘ └────┬─────┘ └──┬───┘ └────┬─────┘ └────┬─────┘       │
             └────────────┴─────────┴──────────┴────────────┘             │
                                     │                                    │
                                     ▼                                    │
                              ┌─────────────┐                             │
                              │  Producer   │                             │
                              └──────┬──────┘                             │
                                     ▼                                    │
                            ┌─────────────────┐                          │
                            │   Ethics & QC   │──fail──►┌───────────┐     │
                            └────────┬────────┘         │ Corrector │─────┘
                                     │pass                └───────────┘
                     ┌───────────────┼────────────────┐
                     ▼               ▼                ▼
              ┌───────────┐   ┌───────────┐    ┌──────────┐
              │ Marketer  │   │  Finance  │    │ Quantum  │
              └─────┬─────┘   └─────┬─────┘    └────┬─────┘
                     └───────────────┴────────────────┘
                                     │
                                     ▼
                             ┌──────────────┐
                             │ Productizer  │
                             └──────┬───────┘
                                     ▼
                             ┌──────────────┐
                             │  Oversight   │──► END (+ Self-Improvement signal)
                             └──────────────┘
```

Every specialist agent reports back to the Supervisor after each step
(LangGraph conditional edges), so the Supervisor can re-route based on
what actually happened — not a fixed pipeline.

## Hybrid online/offline design

- **Offline-first**: `CTE_MODE=offline` routes every call through
  llama.cpp → Ollama only. No network access is required to run CTE at all.
- **Hybrid**: local backends are tried first; cloud is only used as a
  cost-aware fallback (Groq/Together preferred over Anthropic/OpenAI on
  price, unless you configure otherwise).
- **Privacy-sovereign**: `CTE_TELEMETRY=false` by default, all state
  (SQLite checkpoints, ChromaDB vectors, audit trail) lives under
  `./data` on the user's own machine. Nothing is sent anywhere unless a
  cloud LLM backend is explicitly configured and used.

## Self-improving loop

The **Oversight Agent** closes every run with a structured critique of
the routing/prompting that was used, written to the project's RAG memory.
Future runs' **Planner** and **Supervisor** agents pull relevant past
oversight notes from memory as context — a lightweight, fully local
form of continual improvement without any model fine-tuning.

## Quantum-native where relevant

The **Quantum Specialist Agent** wraps a real PennyLane variational
circuit (QAOA-style) for small combinatorial sub-problems that show up
naturally in EPCF work (budget-constrained selection among vendors,
tasks, or milestones). It automatically falls back to an exact classical
DP solver when no quantum backend is installed, so the rest of the
pipeline never depends on quantum hardware being available.
