"""
A sample broker submission used by the demo and the tests.

This is the "Metro Construction" walkthrough scenario expressed as real data:
an ACORD-style application and a schedule of values are attached, but the
loss runs and GL schedule are deliberately missing so the pipeline exercises
its completeness / broker-communication branch.
"""
from aurora.core.models import Attachment, Submission


def metro_construction_submission() -> Submission:
    acord = Attachment(
        name="acord_125.pdf",
        doc_type="acord_125",
        content=(
            "Applicant Name: Metro Construction Co.\n"
            "Address: 450 Industrial Blvd, Chicago, IL\n"
            "Employees: 120\n"
            "Revenue: 28,000,000\n"
            "Coverage: General Liability\n"
        ),
    )
    sov = Attachment(
        name="sov.xlsx",
        doc_type="sov",
        content=(
            "450 Industrial Blvd, Chicago IL | 1,200,000\n"
            "88 Commerce Way, Chicago IL   | 800,000\n"
            "12 Warehouse Rd, Chicago IL   | 950,000\n"
        ),
    )
    return Submission(
        broker_name="David Chen",
        broker_firm="Acrisure",
        subject="Submission - Metro Construction Co.",
        body=(
            "Hi team, please see attached submission for Metro Construction Co. "
            "Looking for $5M GL. Need a quote by end of week. Thanks, David."
        ),
        attachments=[acord, sov],  # loss_runs and gl_schedule intentionally absent
    )


def complete_submission() -> Submission:
    """The same submission with all required documents attached."""
    sub = metro_construction_submission()
    sub.attachments.append(
        Attachment(name="loss_runs.pdf", doc_type="loss_runs",
                   content="No losses in the past 3 years.")
    )
    sub.attachments.append(
        Attachment(name="gl_schedule.pdf", doc_type="gl_schedule",
                   content="GL schedule: premises/operations, products/completed ops.")
    )
    return sub
