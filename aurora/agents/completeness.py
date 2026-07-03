"""
Completeness Agent.

Checks the submitted documents against the checklist required for the coverage
line, computes a completeness percentage, and raises a task for each missing
item so the broker-communications agent can chase them.
"""
from __future__ import annotations

from aurora.core.base import Agent
from aurora.core.models import Case


# Required documents per coverage line.
REQUIRED_DOCS = {
    "General Liability": ["acord_125", "sov", "loss_runs", "gl_schedule"],
    "Property": ["acord_125", "sov", "loss_runs"],
}


class CompletenessAgent(Agent):
    name = "CompletenessAgent"

    def run(self, case: Case) -> Case:
        coverage = case.extracted.coverage_type or ""
        required = REQUIRED_DOCS.get(coverage, ["acord_125"])
        present = {a.doc_type for a in case.submission.attachments}

        missing = [d for d in required if d not in present]
        case.completeness = round(100 * (len(required) - len(missing)) / len(required), 1)

        for doc in missing:
            case.add_task(f"Obtain missing document from broker: {doc}")

        case.log(
            self.name,
            "completeness_check",
            f"{case.completeness}% complete. "
            f"Missing: {missing or 'none'}.",
        )
        return case
