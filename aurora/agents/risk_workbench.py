"""
Risk Workbench Agent.

Assembles the underwriter brief once a file is complete: a concise exposure
summary plus an authority check that decides whether the case can be approved
at the regional level or needs a senior underwriter (human-in-the-loop).
"""
from __future__ import annotations

from aurora.core.base import Agent
from aurora.core.llm import LLMClient
from aurora.core.models import Case, CaseStatus


# Above this limit, a senior underwriter must approve.
SENIOR_APPROVAL_THRESHOLD = 5_000_000


class RiskWorkbenchAgent(Agent):
    name = "RiskWorkbenchAgent"

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()

    def run(self, case: Case) -> Case:
        f = case.extracted
        total_tiv = sum(loc.get("value", 0) for loc in f.locations)

        summary = (
            f"{f.company_name or 'Applicant'} - {f.coverage_type} "
            f"${(f.coverage_limit or 0):,.0f}. "
            f"{f.employees or '?'} employees, "
            f"{len(f.locations)} location(s), "
            f"total insured value ${total_tiv:,.0f}."
        )
        case.notes.append(f"UNDERWRITER BRIEF: {summary}")

        needs_senior = (f.coverage_limit or 0) >= SENIOR_APPROVAL_THRESHOLD
        case.status = CaseStatus.AWAITING_APPROVAL
        authority = "senior underwriter" if needs_senior else "regional underwriter"

        case.log(
            self.name,
            "brief_assembled",
            f"Brief ready. Requires {authority} approval "
            f"(limit {'>=' if needs_senior else '<'} "
            f"${SENIOR_APPROVAL_THRESHOLD:,.0f}).",
        )
        case.add_task(f"Human approval required: {authority}")
        return case
