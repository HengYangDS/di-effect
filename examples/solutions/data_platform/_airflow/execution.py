"""Airflow execution helpers for data-platform example projections."""

# ============================================================================
# Private Helpers
# ============================================================================


def _run_hot_path_reconcile_step(step_name: str) -> dict[str, object]:
    """Run one hot-path reconcile step."""
    return {'step': step_name, 'status': 'ok'}
