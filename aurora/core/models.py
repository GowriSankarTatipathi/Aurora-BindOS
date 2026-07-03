"""
Core domain models for the underwriting-automation demo.

These dataclasses represent the objects an underwriting workflow moves through:
a broker Submission, the Case it becomes, the Tasks agents raise, and the
append-only AuditLog that records every action for traceability.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
import uuid


class CaseStatus(str, Enum):
    INTAKE = "intake"
    APPETITE_CHECK = "appetite_check"
    AWAITING_DOCS = "awaiting_docs"
    RISK_REVIEW = "risk_review"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    DECLINED = "declined"


class TaskStatus(str, Enum):
    OPEN = "open"
    DONE = "done"


@dataclass
class Attachment:
    """A document attached to a broker submission (ACORD form, SOV, loss runs...)."""
    name: str
    doc_type: str            # e.g. "acord_125", "sov", "loss_runs", "gl_schedule"
    content: str             # plain-text stand-in for the parsed document body


@dataclass
class Submission:
    """An inbound broker submission - the raw input to the pipeline."""
    broker_name: str
    broker_firm: str
    subject: str
    body: str
    attachments: list[Attachment] = field(default_factory=list)


@dataclass
class ExtractedFields:
    """Structured data pulled out of the submission by the intake agent."""
    company_name: Optional[str] = None
    address: Optional[str] = None
    employees: Optional[int] = None
    annual_revenue: Optional[float] = None
    coverage_type: Optional[str] = None
    coverage_limit: Optional[float] = None
    locations: list[dict] = field(default_factory=list)
    # per-field confidence 0-1; fields below a threshold get flagged for review
    confidence: dict = field(default_factory=dict)


@dataclass
class Task:
    description: str
    status: TaskStatus = TaskStatus.OPEN
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])


@dataclass
class AuditEntry:
    agent: str
    action: str
    detail: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Case:
    """
    The master record for a submission. Everything an agent does is written
    here, so the whole workflow is traceable end-to-end.
    """
    submission: Submission
    case_number: str = field(default_factory=lambda: f"COM-{uuid.uuid4().hex[:8].upper()}")
    status: CaseStatus = CaseStatus.INTAKE
    extracted: ExtractedFields = field(default_factory=ExtractedFields)
    tasks: list[Task] = field(default_factory=list)
    audit_log: list[AuditEntry] = field(default_factory=list)
    completeness: float = 0.0
    routed_queue: Optional[str] = None
    decision: Optional[str] = None
    notes: list[str] = field(default_factory=list)

    def log(self, agent: str, action: str, detail: str) -> None:
        self.audit_log.append(AuditEntry(agent=agent, action=action, detail=detail))

    def add_task(self, description: str) -> Task:
        task = Task(description=description)
        self.tasks.append(task)
        return task

    def open_tasks(self) -> list[Task]:
        return [t for t in self.tasks if t.status == TaskStatus.OPEN]
