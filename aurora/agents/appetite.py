"""
Appetite & Routing Agent.

Decides whether this carrier wants to write this business (its "appetite"),
and if so, routes the case to the correct underwriting queue. Appetite rules
are declared as data so they are easy to read, test, and change.
"""
from __future__ import annotations

from aurora.core.base import Agent
from aurora.core.models import Case, CaseStatus


# Simple, transparent appetite rulebook. In a real carrier this would be a
# governed ruleset; here it is plain data so the logic is obvious and testable.
APPETITE_RULES = {
    "General Liability": {
        "max_limit": 10_000_000,
        "excluded_sectors": {"mining", "aviation"},
        "queue": "Regional UW - GL",
    },
    "Property": {
        "max_limit": 25_000_000,
        "excluded_sectors": {"offshore"},
        "queue": "Regional UW - Property",
    },
}


class AppetiteRoutingAgent(Agent):
    name = "AppetiteRoutingAgent"

    def run(self, case: Case) -> Case:
        f = case.extracted
        rule = APPETITE_RULES.get(f.coverage_type or "")

        if rule is None:
            case.decision = "declined"
            case.status = CaseStatus.DECLINED
            case.log(self.name, "appetite_declined",
                     f"No appetite for coverage '{f.coverage_type}'.")
            return case

        if f.coverage_limit and f.coverage_limit > rule["max_limit"]:
            case.decision = "declined"
            case.status = CaseStatus.DECLINED
            case.log(self.name, "appetite_declined",
                     f"Limit {f.coverage_limit:,.0f} exceeds max "
                     f"{rule['max_limit']:,.0f} for {f.coverage_type}.")
            return case

        case.routed_queue = rule["queue"]
        case.status = CaseStatus.AWAITING_DOCS
        case.log(self.name, "appetite_passed_routed",
                 f"In appetite for {f.coverage_type}. Routed to "
                 f"'{rule['queue']}'.")
        return case
