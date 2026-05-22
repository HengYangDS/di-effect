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


def test_normalize_reports_root_quarantines_unregistered_report_bucket(tmp_path: Path) -> None:
    var_root = tmp_path / 'var'
    reports_root = var_root / 'reports'
    quality_root = reports_root / 'quality'
    rogue_root = reports_root / 'tool-selection'
    quality_root.mkdir(parents=True)
    rogue_root.mkdir()
    (rogue_root / 'ty.log').write_text('ok\n', encoding='utf-8')
    actions = []

    module._normalize_reports_root(var_root, actions, apply=True)  # noqa: SLF001

    assert quality_root.is_dir()
    assert not rogue_root.exists()
    assert (
        var_root / 'tmp' / 'noncanonical' / 'reports_root' / 'tool-selection' / 'ty.log'
    ).is_file()
    assert actions == [
        'MOVE {} -> {}'.format(
            rogue_root,
            var_root / 'tmp' / 'noncanonical' / 'reports_root' / 'tool-selection',
        )
    ]


def test_normalize_artifact_and_evidence_roots_match_var_layout_check(
    tmp_path: Path,
) -> None:
    var_root = tmp_path / 'var'
    artifacts_root = var_root / 'artifacts'
    evidence_root = var_root / 'evidence'
    rogue_artifact = artifacts_root / 'rogue'
    rogue_evidence = evidence_root / 'notes.json'
    artifacts_root.mkdir(parents=True)
    evidence_root.mkdir(parents=True)
    rogue_artifact.mkdir()
    rogue_evidence.write_text('{}\n', encoding='utf-8')
    actions = []

    module._normalize_artifacts_root(var_root, actions, apply=True)  # noqa: SLF001
    module._normalize_evidence_root(var_root, actions, apply=True)  # noqa: SLF001

    assert not rogue_artifact.exists()
    assert not rogue_evidence.exists()
    assert (var_root / 'tmp' / 'noncanonical' / 'artifacts_root' / 'rogue').is_dir()
    assert (var_root / 'tmp' / 'noncanonical' / 'evidence_root' / 'notes.json').is_file()


def test_normalize_var_root_quarantines_canonical_name_files(tmp_path: Path) -> None:
    var_root = tmp_path / 'var'
    var_root.mkdir()
    reports_file = var_root / 'reports'
    reports_file.write_text('not a directory\n', encoding='utf-8')
    actions = []

    module._normalize_var_root(var_root, actions, apply=True)  # noqa: SLF001

    assert not reports_file.exists()
    assert (var_root / 'tmp' / 'noncanonical' / 'root' / 'reports').is_file()
