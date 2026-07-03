"""
Orchestrator.

Coordinates the agents into an end-to-end underwriting workflow. It does not do
document work itself - it decides which agent runs next based on the state of
the case, which is what makes the pipeline "agentic" rather than a fixed script:

    intake -> appetite/routing -> completeness
        -> if incomplete: broker comms, then stop (awaiting docs)
        -> if complete and in appetite: risk workbench -> awaiting approval
        -> if out of appetite: declined

Every transition is written to the case audit log.
"""
from __future__ import annotations

from aurora.agents.appetite import AppetiteRoutingAgent
from aurora.agents.broker_comms import BrokerCommsAgent
from aurora.agents.completeness import CompletenessAgent
from aurora.agents.intake import IntakeAgent
from aurora.agents.risk_workbench import RiskWorkbenchAgent
from aurora.core.llm import LLMClient
from aurora.core.models import Case, CaseStatus, Submission


class Orchestrator:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()
        self.intake = IntakeAgent(self.llm)
        self.appetite = AppetiteRoutingAgent()
        self.completeness = CompletenessAgent()
        self.broker_comms = BrokerCommsAgent()
        self.risk = RiskWorkbenchAgent(self.llm)

    def process(self, submission: Submission) -> Case:
        case = Case(submission=submission)
        case.log("Orchestrator", "case_created",
                 f"Case {case.case_number} created for submission "
                 f"'{submission.subject}'.")

        # 1. Intake
        self.intake.run(case)

        # 2. Appetite / routing
        self.appetite.run(case)
        if case.status == CaseStatus.DECLINED:
            case.log("Orchestrator", "workflow_end", "Declined at appetite stage.")
            return case

        # 3. Completeness
        self.completeness.run(case)

        # 4. Branch on completeness
        if case.completeness < 100.0:
            self.broker_comms.run(case)
            case.status = CaseStatus.AWAITING_DOCS
            case.log("Orchestrator", "workflow_pause",
                     f"File {case.completeness}% complete - awaiting broker docs.")
            return case

        # 5. Complete file -> risk workbench -> human approval
        self.risk.run(case)
        case.log("Orchestrator", "workflow_end",
                 "Brief assembled - routed for human approval.")
        return case
