"""
Run the underwriting pipeline on a sample submission and print the result.

Usage:
    python -m aurora.run              # incomplete submission (broker-comms branch)
    python -m aurora.run --complete   # complete submission (risk-workbench branch)

Set AURORA_LLM=anthropic (and ANTHROPIC_API_KEY) to use a real model; otherwise
an offline deterministic backend is used so it runs anywhere.
"""
from __future__ import annotations

import argparse

from aurora.core.orchestrator import Orchestrator
from aurora.core.models import Case
from samples.metro_construction import (
    metro_construction_submission,
    complete_submission,
)


def print_case(case: Case) -> None:
    print(f"\n=== Case {case.case_number} ===")
    print(f"Status      : {case.status.value}")
    print(f"Completeness: {case.completeness}%")
    print(f"Routed queue: {case.routed_queue or '-'}")
    if case.decision:
        print(f"Decision    : {case.decision}")

    print("\n--- Audit trail ---")
    for e in case.audit_log:
        print(f"  [{e.agent:22}] {e.action:24} {e.detail}")

    if case.tasks:
        print("\n--- Tasks ---")
        for t in case.tasks:
            print(f"  ({t.status.value}) {t.description}")

    if case.notes:
        print("\n--- Notes / drafts ---")
        for n in case.notes:
            print("  " + n.replace("\n", "\n  "))
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Underwriting-automation demo")
    parser.add_argument("--complete", action="store_true",
                        help="use a submission with all documents present")
    args = parser.parse_args()

    submission = (
        complete_submission() if args.complete
        else metro_construction_submission()
    )
    case = Orchestrator().process(submission)
    print_case(case)


if __name__ == "__main__":
    main()
