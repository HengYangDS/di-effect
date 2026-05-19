"""Commit runtime context data contracts."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommitTaskBinding:
    """Resolved task and lease binding for one commit workflow."""

    task_id: str
    task_data: dict[str, Any]
    lease: dict[str, Any] | None
    expected_branch: str


@frozen
class CommitContext:
    """Resolved immutable commit workflow context."""

    args: Any
    config: dict[str, Any]
    paths: Any
    snapshot: Any
    agent_id: str
    task_id: str
    task_data: dict[str, Any]
    lease: dict[str, Any] | None
    expected_branch: str
    subject: str
    body: str
    json_context: dict[str, Any]
