"""Commit runtime context data contracts."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommitTaskBinding:
    """Resolved task and lease binding for one commit workflow."""

    task_id: str
    task_data: Dict[str, Any]
    lease: Optional[Dict[str, Any]]
    expected_branch: str


@frozen
class CommitContext:
    """Resolved immutable commit workflow context."""

    args: Any
    config: Dict[str, Any]
    paths: Any
    snapshot: Any
    agent_id: str
    task_id: str
    task_data: Dict[str, Any]
    lease: Optional[Dict[str, Any]]
    expected_branch: str
    subject: str
    body: str
    json_context: Dict[str, Any]
