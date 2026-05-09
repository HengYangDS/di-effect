"""Tests for var-layout normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.layout.normalization.var_state as module

# ============================================================================
# Tests
# ============================================================================


def test_normalize_tools_root_quarantines_unregistered_runtime_subject(tmp_path: Path) -> None:
    var_root = tmp_path / 'var'
    tools_root = var_root / 'tools'
    control_plane_root = tools_root / 'control_plane'
    agents_root = tools_root / 'agents'
    control_plane_root.mkdir(parents=True)
    agents_root.mkdir()
    (agents_root / 'directive.json').write_text('{}\n', encoding='utf-8')
    actions = []

    module._normalize_tools_root(var_root, actions, apply=True)  # noqa: SLF001

    assert control_plane_root.is_dir()
    assert not agents_root.exists()
    assert (
        var_root / 'tmp' / 'noncanonical' / 'tools_root' / 'agents' / 'directive.json'
    ).is_file()
    assert actions == [
        'MOVE {} -> {}'.format(
            agents_root,
            var_root / 'tmp' / 'noncanonical' / 'tools_root' / 'agents',
        )
    ]
