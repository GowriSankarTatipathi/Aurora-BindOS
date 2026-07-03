"""
Tests for the underwriting pipeline.

These exercise both branches of the workflow (incomplete -> broker comms,
complete -> risk workbench) and a few agent-level behaviours. They run offline
(no API key) via the deterministic LLM backend.
"""
from aurora.core.orchestrator import Orchestrator
from aurora.core.models import CaseStatus
from aurora.agents.appetite import AppetiteRoutingAgent
from aurora.core.models import Case, Submission, Attachment, ExtractedFields
from samples.metro_construction import (
    metro_construction_submission,
    complete_submission,
)


def test_incomplete_submission_awaits_docs():
    case = Orchestrator().process(metro_construction_submission())
    assert case.status == CaseStatus.AWAITING_DOCS
    assert case.completeness == 50.0
    # two required docs missing -> two tasks + a drafted broker email
    missing = [t for t in case.tasks if "missing document" in t.description]
    assert len(missing) == 2
    assert any("additional documents needed" in n for n in case.notes)


def test_complete_submission_reaches_approval():
    case = Orchestrator().process(complete_submission())
    assert case.status == CaseStatus.AWAITING_APPROVAL
    assert case.completeness == 100.0
    assert any("UNDERWRITER BRIEF" in n for n in case.notes)


def test_intake_extracts_core_fields():
    case = Orchestrator().process(metro_construction_submission())
    f = case.extracted
    assert f.company_name == "Metro Construction Co."
    assert f.employees == 120
    assert f.coverage_type == "General Liability"
    assert len(f.locations) == 3


def test_high_limit_requires_senior_approval():
    case = Orchestrator().process(complete_submission())
    approval = [t for t in case.tasks if "approval required" in t.description]
    assert approval and "senior" in approval[0].description


def test_out_of_appetite_is_declined():
    sub = Submission(
        broker_name="X", broker_firm="Y", subject="z", body="Looking for $5M GL.",
        attachments=[Attachment("a", "acord_125",
                                "Applicant Name: Test\nCoverage: General Liability")],
    )
    case = Case(submission=sub)
    case.extracted = ExtractedFields(coverage_type="Marine Cargo", coverage_limit=1_000_000)
    AppetiteRoutingAgent().run(case)
    assert case.status == CaseStatus.DECLINED


def test_audit_log_is_populated():
    case = Orchestrator().process(metro_construction_submission())
    agents_seen = {e.agent for e in case.audit_log}
    assert "Orchestrator" in agents_seen
    assert "IntakeAgent" in agents_seen
    assert len(case.audit_log) >= 5
