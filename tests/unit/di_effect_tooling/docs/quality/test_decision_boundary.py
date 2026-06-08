"""Tests for ADR/DEC authority-boundary validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.record_family.boundary as module
from tests._decision_family_registry_fixture import seed_decision_family_registry
from tests._docs_check_reporting_assertions import assert_check_success
from tests._docs_check_reporting_assertions import assert_failure_metadata
from tests._docs_check_reporting_assertions import capture_lines
from tests._docs_check_reporting_assertions import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _dec(scope: str, extra_field: str = '') -> str:
    lines = [
        '# DEC-001: Demo',
        '',
        '- **Decision Makers**: Architecture Committee | Repository Steward',
        '- **Status**: Accepted',
        '- **Decision Date**: 2026-05-12',
        '- **Decision Version**: 1.0',
        '- **Decision Change Date**: 2026-05-12',
        '- **Record Review Date**: 2026-05-13',
    ]
    if extra_field:
        lines.append(extra_field)
    lines.extend(
        [
            f'- **Scope**: {scope}',
            '- **Reference map**: [DEC Index](../dec-index.md)',
        ]
    )
    return '\n'.join(lines)


# ============================================================================
# Tests
# ============================================================================


def test_decision_boundary_accepts_process_owned_dec(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_decision_family_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _dec('Architecture modeling | Tooling configuration'),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 0
    assert_check_success(
        messages,
        'Decision boundary',
        detail='ADR/DEC authority boundaries are classified',
    )


def test_decision_boundary_rejects_adr_only_dec_metadata(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_decision_family_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _dec('Package ontology', extra_field='- **Priority**: P0'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision boundary')
    assert (
        'docs/decisions/dec/accepted/dec-001-demo.md: DEC records must not declare ADR-only field Priority'
        in report
    )
    assert 'DEC scope looks architecture-owned' in report


def test_decision_boundary_rejects_authority_overlap_without_owning_terms(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_decision_family_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _dec('Kernel runtime package topology'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision boundary')
    assert 'DEC text looks architecture-owned' in report
