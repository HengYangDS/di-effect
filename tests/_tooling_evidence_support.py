"""Shared evidence-session doubles for unit tests.

Boundary: test-only builders for runtime code that depends on ``EvidenceSession`` shape.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._namespace import TestNamespace
from tests._tooling_reporting_support import capture_message_sink

# ============================================================================
# Test Data
# ============================================================================

EvidenceCapture = tuple[TestNamespace, list[str]]

# ============================================================================
# Public API
# ============================================================================


def capture_evidence_session(
    evidence_dir: Path,
    *,
    write_prefix: str | None = None,
) -> EvidenceCapture:
    """Return one evidence-session test double plus captured messages."""
    messages, emit = capture_message_sink()

    def _write(message: str, *_args: object, **_kwargs: object) -> None:
        if write_prefix is not None:
            messages.append(f'{write_prefix}{message}')

    return (
        TestNamespace(
            evidence_dir=evidence_dir,
            emit=emit,
            write=_write,
            log_handle=None,
        ),
        messages,
    )
