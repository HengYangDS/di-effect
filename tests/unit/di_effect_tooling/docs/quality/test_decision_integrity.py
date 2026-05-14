"""Tests for cross-family decision-record integrity checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.decision_integrity as module
from tests._decision_registry_support import seed_decision_family_registry
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import capture_lines
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _record(prefix: str, status: str, *, supersedes: str = '', superseded_by: str = '') -> str:
    return '\n'.join(
        [
            f'# {prefix}-001: Demo',
            '',
            '- **Decision Makers**: Architecture Committee',
            '- **Priority**: P0',
            f'- **Status**: {status}',
            '- **Decision Date**: 2026-05-12',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Record Review Date**: 2026-05-13',
            f'- **Supersedes**: {supersedes}',
            f'- **Superseded By**: {superseded_by}',
            '- **Scope**: Demo',
            '- **Constraints**: See Constraints',
            '- **Reference map**: Demo',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                                        |',
            '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | --------------------------------------------------------------- |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |',
            '',
        ]
    )


def _registry() -> str:
    return '\n'.join(
        [
            '[[documents]]',
            'path = "adr/accepted/adr-001-demo.md"',
            'type = "decision"',
            'domain = "ADR"',
            'status = "accepted"',
            '',
            '[[documents]]',
            'path = "adr/archive/adr-002-demo.md"',
            'type = "decision"',
            'domain = "ADR"',
            'status = "superseded"',
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_decision_integrity_accepts_registry_and_supersession_graph(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_decision_family_registry(tmp_path)
    _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _record('ADR', 'Accepted', supersedes='ADR-002'),
    )
    _write(
        tmp_path / 'docs' / 'adr' / 'archive' / 'adr-002-demo.md',
        _record('ADR', 'Superseded', superseded_by='ADR-001'),
    )
    _write(tmp_path / 'docs' / '_meta' / 'registry.toml', _registry())
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 0
    assert_check_success(messages, 'Decision integrity', detail='2 decision record(s) checked')


def test_decision_integrity_reports_missing_reverse_edge() -> None:
    records = {
        'ADR-001': module._DecisionRecord(  # noqa: SLF001
            record_id='ADR-001',
            prefix='ADR',
            path=Path('docs/adr/accepted/adr-001-demo.md'),
            rel_path='docs/adr/accepted/adr-001-demo.md',
            registry_path='adr/accepted/adr-001-demo.md',
            status='Accepted',
            decision_version='1.0',
            supersedes={'ADR-002'},
            superseded_by=set(),
        ),
        'ADR-002': module._DecisionRecord(  # noqa: SLF001
            record_id='ADR-002',
            prefix='ADR',
            path=Path('docs/adr/archive/adr-002-demo.md'),
            rel_path='docs/adr/archive/adr-002-demo.md',
            registry_path='adr/archive/adr-002-demo.md',
            status='Superseded',
            decision_version='1.0',
            supersedes=set(),
            superseded_by=set(),
        ),
    }

    findings = module._supersession_reverse_findings(records)  # noqa: SLF001

    assert findings == [
        'docs/adr/accepted/adr-001-demo.md: ADR-001 supersedes ADR-002 but reverse '
        'Superseded By is missing'
    ]
