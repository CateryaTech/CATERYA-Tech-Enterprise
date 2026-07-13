# Roadmap — Next 3 Months

## Month 1 — Harden the core
- [ ] Replace prompt-only agents (Procurement, Contract, Marketer, Finance) with
      tool-augmented versions (web search for research, real vendor APIs where legal).
  - [ ] Add streaming token output to the Streamlit hub instead of full-response blocks.
- [ ] Add per-agent unit tests with a mocked LLMRouter (no live backend needed in CI).
- [ ] Add structured logging (JSON logs) alongside the existing audit trail.
- [ ] Add a `human_feedback` loop: let HITL approval carry free-text feedback into Corrector.

## Month 2 — Depth per domain
- [ ] Engineering Agent: emit real Terraform/Docker Compose files, not just prose sketches.
- [ ] Finance Agent: pluggable real financial-modeling library (e.g. simple DCF via `numpy-financial`).
- [ ] Quantum Agent: extend beyond knapsack to a second problem class (e.g. scheduling/TSP-lite)
      and benchmark quantum vs classical solution quality on synthetic instances.
- [ ] Productizer: support multiple bundle "shapes" (SaaS starter, consulting report, IaC package).
- [ ] Self-Improvement Loop v2: have Oversight write prompt-diff suggestions that a human can
      approve to auto-patch agent system prompts (with full audit trail + rollback).

## Month 3 — Productionization & multi-surface
- [ ] FastAPI wrapper (`api/main.py`) exposing the graph as a REST + SSE streaming API.
- [ ] Gradio alternative UI for HF Spaces users who prefer it over Streamlit.
- [ ] NiceGUI desktop build + packaging (PyInstaller) for offline desktop distribution.
- [ ] Mobile PWA shell hitting the FastAPI backend; Termux quick-start guide.
- [ ] Load-test the SQLite checkpointer path; add optional Postgres checkpointer for
      users who outgrow single-file SQLite (still self-hosted, still no required external SaaS).
- [ ] Security pass: prompt-injection resistance review for all agents that ingest
      external text (Research, Procurement), rate limiting on cloud LLM spend.

## Ongoing (every month)
- [ ] Re-run `tests/test_graph_smoke.py` plus new unit tests in CI on every PR.
- [ ] Review the audit trail (`data/audit_trail.jsonl`) for trust-score drift.
- [ ] Revisit ethics evaluator thresholds against real user feedback.
