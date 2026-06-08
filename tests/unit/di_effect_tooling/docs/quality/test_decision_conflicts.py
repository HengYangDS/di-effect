"""Tests for ADR/DEC structural conflict detector."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.structural.conflicts as module
from tests._decision_family_registry_fixture import seed_decision_family_registry
from tests._docs_check_reporting_assertions import assert_check_success
from tests._docs_check_reporting_assertions import capture_lines
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _record(
    status: str, latest_class: str, *, supersedes: str = '', superseded_by: str = ''
) -> str:
    return '\n'.join(
        [
            '# ADR-001: Demo',
            '',
            '- **Decision Makers**: Architecture Committee',
            f'- **Status**: {status}',
            '- **Decision Date**: 2026-05-12',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Record Review Date**: 2026-05-13',
            f'- **Supersedes**: {supersedes}',
            f'- **Superseded By**: {superseded_by}',
            '- **Scope**: Demo',
            '- **Reference map**: Demo',
            '',
            '## Decision',
            '',
            'Decision text.',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                |',
            '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ----------------------- |',
            f'| 1.0     | 2026-05-12 | {latest_class.ljust(12)} | Initial ruling  | Establishes initial decision authority for the declared scope. | [Decision](#decision)   |',
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_decision_conflicts_accepts_consistent_records(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_decision_family_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _record('Accepted', 'Accepted'),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 0
    assert_check_success(
        messages,
        'Decision conflicts',
        detail='ADR/DEC structural conflict detector found no blocking conflicts',
    )


def test_decision_conflicts_reports_status_ledger_conflict(tmp_path: Path) -> None:
    seed_decision_family_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _record('Accepted', 'Superseded'),
    )

    findings = module.decision_conflict_findings(tmp_path)

    assert findings == [
        'docs/decisions/adr/accepted/adr-001-demo.md: accepted record latest ledger class is Superseded'
    ]


def test_decision_conflicts_reports_duplicate_primary_ids(tmp_path: Path) -> None:
    seed_decision_family_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _record('Accepted', 'Accepted'),
    )
    _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'archive' / 'adr-001-demo.md',
        _record('Superseded', 'Superseded', superseded_by='ADR-002'),
    )

    findings = module.decision_conflict_findings(tmp_path)

    assert findings[0].startswith('ADR-001: decision id is present at multiple primary paths:')
