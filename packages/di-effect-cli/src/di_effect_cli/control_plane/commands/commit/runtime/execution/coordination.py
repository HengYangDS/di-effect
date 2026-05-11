"""Commit workflow coordination helpers."""

# ============================================================================
# Public API
# ============================================================================


def coordination_task_ids(task_id: str) -> object:
    """Return the coordination task-id sequence for one commit workflow."""
    return [task_id] if str(task_id or '').strip() else ()
