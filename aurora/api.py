"""
Optional FastAPI wrapper around the pipeline.

Exposes a single endpoint that accepts a submission and returns the processed
case (status, completeness, audit trail, tasks, notes). Run with:

    pip install fastapi uvicorn
    uvicorn aurora.api:app --reload

Then POST to /submissions - or open /docs for the interactive UI.
"""
from __future__ import annotations

from typing import Optional

try:
    from fastapi import FastAPI
    from pydantic import BaseModel
except ImportError:  # keep the core package importable without FastAPI
    FastAPI = None  # type: ignore

from aurora.core.orchestrator import Orchestrator
from aurora.core.models import Attachment, Submission


if FastAPI is not None:
    app = FastAPI(title="Underwriting Automation Demo", version="0.1.0")

    class AttachmentIn(BaseModel):
        name: str
        doc_type: str
        content: str

    class SubmissionIn(BaseModel):
        broker_name: str
        broker_firm: str
        subject: str
        body: str
        attachments: list[AttachmentIn] = []

    @app.post("/submissions")
    def process_submission(payload: SubmissionIn) -> dict:
        submission = Submission(
            broker_name=payload.broker_name,
            broker_firm=payload.broker_firm,
            subject=payload.subject,
            body=payload.body,
            attachments=[
                Attachment(a.name, a.doc_type, a.content) for a in payload.attachments
            ],
        )
        case = Orchestrator().process(submission)
        return {
            "case_number": case.case_number,
            "status": case.status.value,
            "completeness": case.completeness,
            "routed_queue": case.routed_queue,
            "decision": case.decision,
            "tasks": [{"description": t.description, "status": t.status.value}
                      for t in case.tasks],
            "audit_log": [{"agent": e.agent, "action": e.action, "detail": e.detail}
                          for e in case.audit_log],
            "notes": case.notes,
        }

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}
