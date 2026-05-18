"""Governance observe and advise adapter protocols.

Responsibility: define bounded state scanning and advice production adapter contracts.
Usage: implement these protocols for observe/advise runtime adapters.
Boundary: protocol declarations only; no adapter invocation, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Protocol

# ============================================================================
# Protocols
# ============================================================================


class GovernanceStateScanner(Protocol):
    """Protocol for bounded external state observation adapters."""

    def scan_state(self, plan: object) -> object:
        """Return bounded state refs for one transition plan."""


class GovernanceAdviceProducer(Protocol):
    """Protocol for bounded observe/advise recommendation adapters."""

    def produce_advice(self, plan: object, evidence_bundle: object) -> object:
        """Return bounded advice refs for one transition plan and evidence bundle."""
