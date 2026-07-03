"""
Broker Communications Agent.

When documents are missing, drafts a clear, specific request email back to the
broker. The draft is written to the case (and returned) rather than sent -
sending is a side effect a human or an integration would own.
"""
from __future__ import annotations

from aurora.core.base import Agent
from aurora.core.models import Case, Task, TaskStatus


DOC_LABELS = {
    "loss_runs": "3-year loss runs (claims history)",
    "gl_schedule": "General Liability schedule",
    "sov": "Schedule of Values",
    "acord_125": "ACORD 125 application",
}


class BrokerCommsAgent(Agent):
    name = "BrokerCommsAgent"

    def run(self, case: Case) -> Case:
        missing_tasks = [
            t for t in case.open_tasks()
            if t.description.startswith("Obtain missing document")
        ]
        if not missing_tasks:
            case.log(self.name, "no_action", "No missing documents to request.")
            return case

        wanted = [t.description.split(": ")[-1] for t in missing_tasks]
        pretty = "\n".join(f"  - {DOC_LABELS.get(d, d)}" for d in wanted)

        draft = (
            f"To: {case.submission.broker_name} <{case.submission.broker_firm}>\n"
            f"Subject: {case.case_number} - additional documents needed\n\n"
            f"Hi {case.submission.broker_name.split()[0]},\n\n"
            f"Thanks for the submission for "
            f"{case.extracted.company_name or 'your client'}. "
            f"To continue our review we still need:\n{pretty}\n\n"
            f"Once we have these we can proceed to underwriting.\n\n"
            f"Best regards,\nUnderwriting Operations"
        )
        case.notes.append(draft)
        case.log(self.name, "drafted_broker_request",
                 f"Drafted request for {len(wanted)} missing item(s).")
        return case
