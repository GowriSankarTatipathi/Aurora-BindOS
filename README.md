# Underwriting Automation Demo — a multi-agent pipeline

A working, self-contained demonstration of **agentic automation applied to
commercial insurance underwriting intake**. A broker submission (application
form, schedule of values, cover note) is processed end-to-end by a small set of
cooperating agents coordinated by an orchestrator, producing a structured case,
an audit trail, tasks for anything missing, and a routing/approval decision.

Built in 2026 as a personal project to explore multi-agent orchestration,
LLM-assisted document understanding, and human-in-the-loop workflow design. It
runs **offline out of the box** (no API key required) and can optionally call a
real LLM.

> **Scope, honestly stated:** this is a demonstration on synthetic sample data,
> not a production system, and the timings/figures it prints are for the sample
> scenario. It exists to show the architecture and the code, not to report
> validated production metrics.

---

## What it does

Given a broker submission, the pipeline:

1. **Intake & Structuring** — parses the application form and schedule of values
   into structured fields with per-field confidence scores; uses an LLM for the
   free-text cover note. Low-confidence fields are flagged for human review.
2. **Appetite & Routing** — checks a transparent appetite rulebook (coverage
   line, limit, excluded sectors) and routes in-appetite cases to the correct
   underwriting queue; declines the rest.
3. **Completeness** — checks submitted documents against the checklist for the
   coverage line, computes a completeness %, and raises a task per missing item.
4. **Broker Communications** — if documents are missing, drafts a specific
   request email back to the broker (drafted, not sent — sending is left to a
   human or an integration).
5. **Risk Workbench** — once a file is complete, assembles the underwriter brief
   and applies an authority check that decides whether a **senior underwriter**
   must approve (human-in-the-loop for high-limit cases).

The **orchestrator** decides which agent runs next from the state of the case,
so the flow branches (incomplete → broker comms; out-of-appetite → declined;
complete → risk workbench) rather than running a fixed script. Every transition
is written to an append-only audit log.

---

## Architecture

```
                 ┌────────────────┐
   Submission ──▶│  Orchestrator  │  decides next agent from case state
                 └───────┬────────┘
                         │
   ┌─────────────┬───────┼─────────────┬────────────────┐
   ▼             ▼       ▼             ▼                ▼
 Intake &    Appetite &  Completeness  Broker Comms   Risk Workbench
 Structuring Routing     check         (missing docs) (brief + authority)
   │             │       │             │                │
   └─────────────┴───────┴─────────────┴────────────────┘
                         │
                         ▼
                 Case + audit log + tasks + decision
```

- `aurora/core/models.py` — domain models (Submission, Case, Task, AuditEntry)
- `aurora/core/base.py` — the small `Agent` interface every agent implements
- `aurora/core/llm.py` — LLM client with real (Anthropic/OpenAI) and offline backends
- `aurora/core/orchestrator.py` — state-driven agent sequencing
- `aurora/agents/` — the five agents
- `aurora/api.py` — optional FastAPI wrapper
- `samples/` — the sample submission used by the demo and tests
- `tests/` — pytest suite covering both branches

---

## Quick start

```bash
git clone https://github.com/GowriSankarTatipathi/aurora-underwriting.git
cd aurora-underwriting

# runs with the standard library only — no install, no API key
python -m aurora.run              # incomplete submission → broker-comms branch
python -m aurora.run --complete   # complete submission → risk-workbench branch
```

Example output (incomplete submission):

```
=== Case COM-XXXXXXXX ===
Status      : awaiting_docs
Completeness: 50.0%
Routed queue: Regional UW - GL

--- Audit trail ---
  [Orchestrator        ] case_created           Case COM-... created ...
  [IntakeAgent         ] parsed_submission      Extracted 7 fields ...
  [AppetiteRoutingAgent] appetite_passed_routed In appetite for General Liability ...
  [CompletenessAgent   ] completeness_check     50.0% complete. Missing: ['loss_runs', 'gl_schedule'].
  [BrokerCommsAgent    ] drafted_broker_request Drafted request for 2 missing item(s).
  ...
```

### Use a real LLM (optional)

```bash
pip install anthropic          # or: pip install openai
export AURORA_LLM=anthropic
export ANTHROPIC_API_KEY=sk-...
python -m aurora.run
```

### Run the API (optional)

```bash
pip install fastapi uvicorn
uvicorn aurora.api:app --reload
# open http://127.0.0.1:8000/docs
```

### Run the tests

```bash
pip install pytest
python -m pytest -v
```

---

## Design notes

- **Small agent interface.** Each agent takes a `Case`, does one job, logs it,
  and returns the case. That uniformity is what lets the orchestrator sequence
  and branch freely.
- **Offline-first.** The deterministic LLM fallback keeps the project runnable
  and testable anywhere (including CI) without credentials.
- **Auditability.** Every action is appended to the case audit log, mirroring
  the traceability real underwriting operations require.
- **Human-in-the-loop.** High-limit cases are explicitly routed for senior
  approval rather than auto-approved.

## Possible next steps

- Real document parsing (PDF/Excel) instead of the text stand-ins
- Persistence (Postgres) and a task/worker queue for concurrency
- A richer appetite/pricing model
- A small web UI over the API

## License

MIT — see [LICENSE](LICENSE).
