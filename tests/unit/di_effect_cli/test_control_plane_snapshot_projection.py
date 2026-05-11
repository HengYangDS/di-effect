"""Tests for control-plane snapshot projection helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

import di_effect_cli.control_plane.state.views.board as board_module
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _Snapshot:
    """Minimal attrs-backed snapshot fixture."""

    paths: object
    awareness: Dict[str, object]


# ============================================================================
# Tests
# ============================================================================


def test_snapshot_with_awareness_handles_attrs_snapshots() -> None:
    snapshot = _Snapshot(paths=object(), awareness={'old': True})

    projected = board_module._snapshot_with_awareness(snapshot, {'new': True})  # noqa: SLF001

    assert isinstance(projected, _Snapshot)
    assert projected.paths is snapshot.paths
    assert projected.awareness == {'new': True}
