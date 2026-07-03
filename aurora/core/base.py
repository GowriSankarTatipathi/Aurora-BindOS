"""
Base class for underwriting agents.

Every agent takes the current Case, does one well-scoped job, writes what it
did to the case's audit log, and returns the (mutated) case. Keeping the
interface this small is what lets the orchestrator sequence agents freely.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from aurora.core.models import Case


class Agent(ABC):
    #: human-readable name used in the audit log
    name: str = "agent"

    @abstractmethod
    def run(self, case: Case) -> Case:
        """Do this agent's job against the case and return it."""
        raise NotImplementedError

    def __call__(self, case: Case) -> Case:
        return self.run(case)
