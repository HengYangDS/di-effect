"""Tests for artifact defaults policy target scanning."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.artifacts.defaults as module
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Tests
# ============================================================================


def test_artifact_defaults_targets_resolve_to_current_modules() -> None:
    """Artifact-default policy targets must track canonical command modules."""
    root = repo_root()

    missing = [rel for rel in module._TARGET_POLICIES if not (root / rel).exists()]

    assert missing == []


def test_artifact_defaults_targets_do_not_use_removed_command_surfaces() -> None:
    """Artifact-default target policies must not track removed repo.commands modules."""
    old_targets = [
        rel
        for rel in module._TARGET_POLICIES
        if '/repo/commands/' in rel or 'di_effect_tooling/repo/commands/' in rel
    ]

    assert old_targets == []


def test_artifact_defaults_cover_chronicle_autonomy_fallback() -> None:
    """Chronicle fallback artifact paths must use shared autonomy constants."""
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/resolution.py'
        in module._TARGET_POLICIES
    )


def test_target_scan_paths_include_sibling_defaults_for_command_surfaces(tmp_path: Path) -> None:
    """Command surfaces may delegate artifact constants to sibling defaults modules."""
    package_dir = tmp_path / 'pkg'
    package_dir.mkdir()
    command_path = package_dir / 'command.py'
    command_path.write_text('from pkg.defaults import DEFAULTS\n', encoding='utf-8')
    defaults_path = package_dir / 'defaults.py'
    defaults_path.write_text(
        'from di_effect_tooling.repo.autonomy.artifacts.temporal import '
        'AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON\n',
        encoding='utf-8',
    )

    paths = module._target_scan_paths(tmp_path, command_path)

    assert paths == [command_path, defaults_path]
