"""
Intake & Structuring Agent.

Reads the raw submission (ACORD-style application, schedule of values, free-text
cover note) and turns it into structured fields on the case, each with a
confidence score. Low-confidence fields are noted for human review.
"""
from __future__ import annotations

import json
import re

from aurora.core.base import Agent
from aurora.core.llm import LLMClient
from aurora.core.models import Case, CaseStatus, ExtractedFields


class IntakeAgent(Agent):
    name = "IntakeAgent"

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()

    def run(self, case: Case) -> Case:
        sub = case.submission
        fields = ExtractedFields()

        # 1) Parse the structured ACORD-style application (regex over its text body)
        acord = next((a for a in sub.attachments if a.doc_type == "acord_125"), None)
        if acord:
            self._parse_acord(acord.content, fields)

        # 2) Parse the schedule of values (locations + building values)
        sov = next((a for a in sub.attachments if a.doc_type == "sov"), None)
        if sov:
            self._parse_sov(sov.content, fields)

        # 3) Use the LLM for the free-text cover note (coverage ask, deadline)
        note = self.llm.complete(
            system="You extract insurance submission facts. Reply with JSON only.",
            user=f"Broker cover note:\n{sub.body}\n\nExtract coverage_type, "
                 f"coverage_limit (number), and deadline if present.",
        )
        self._merge_llm(note, fields)

        case.extracted = fields
        case.status = CaseStatus.APPETITE_CHECK

        low_conf = [k for k, v in fields.confidence.items() if v < 0.90]
        case.log(
            self.name,
            "parsed_submission",
            f"Extracted {len(fields.confidence)} fields "
            f"({sum(1 for a in sub.attachments)} attachments). "
            f"Low-confidence (<90%): {low_conf or 'none'}.",
        )
        for f in low_conf:
            case.add_task(f"Verify low-confidence field: {f}")
        return case

    # --- parsers -------------------------------------------------------------
    def _parse_acord(self, text: str, fields: ExtractedFields) -> None:
        patterns = {
            "company_name": (r"Applicant(?:\s*Name)?[:\s]+([^\n]+)", 0.99),
            "address":      (r"Address[:\s]+([^\n]+)", 0.97),
            "employees":    (r"Employees[:\s]+(\d+)", 0.98),
            "annual_revenue": (r"Revenue[:\s]+\$?([\d,]+)", 0.93),
        }
        for key, (pat, conf) in patterns.items():
            m = re.search(pat, text, re.I)
            if m:
                val = m.group(1).strip()
                if key == "employees":
                    val = int(val)
                elif key == "annual_revenue":
                    val = float(val.replace(",", ""))
                setattr(fields, key, val)
                fields.confidence[key] = conf

    def _parse_sov(self, text: str, fields: ExtractedFields) -> None:
        # each SOV line: "<address> | <building value>"
        for line in text.splitlines():
            if "|" in line:
                addr, _, value = line.partition("|")
                money = re.sub(r"[^\d.]", "", value)
                if money:
                    fields.locations.append(
                        {"address": addr.strip(), "value": float(money)}
                    )
        if fields.locations:
            fields.confidence["locations"] = 0.95

    def _merge_llm(self, raw: str, fields: ExtractedFields) -> None:
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return
        if data.get("coverage_type"):
            fields.coverage_type = data["coverage_type"]
            fields.confidence["coverage_type"] = 0.96
        if data.get("coverage_limit"):
            try:
                fields.coverage_limit = float(data["coverage_limit"])
                fields.confidence["coverage_limit"] = 0.94
            except (ValueError, TypeError):
                pass
