"""Tests for decision-record metadata update runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.decision_automation.update as module
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _decision_record(kind: str) -> str:
    return '\n'.join(
        [
            '---',
            'id: {}-001-demo'.format(kind),
            'kind: {}'.format(kind),
            'status: accepted',
            'owner: architecture-committee',
            'date: 2026-05-12',
            'decision_version: 1.0',
            'decision_changed: 2026-05-12',
            'record_reviewed: 2026-05-13',
            "summary: 'Demo'",
            'supersedes:',
            'superseded_by:',
            'links:',
            '---',
            '',
            '# {}-001: Demo'.format(kind),
            '',
            '- **Record Review Date**: 2026-05-13',
            '- **Decision Makers**: Architecture Committee | Repository Steward',
            '- **Priority**: P0',
            '- **Status**: Accepted',
            '- **Decision Date**: 2026-05-12',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Scope**: Demo',
            '- **Constraints**: See [Constraints](#constraints)',
            '- **Reference map**: [{} Index](../README.md)'.format(kind),
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Evidence      |',
            '| ------- | ---------- | ------------ | --------------- | ------------- |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Decision body |',
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_decision_update_rewrites_metadata_frontmatter_and_latest_ledger_row(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR'),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        TestNamespace(
            record_id='ADR-001',
            version='1.1',
            change_date='2026-05-13',
            review_date='2026-05-14',
            change_class='Mechanized',
            authority_delta='Automated metadata update.',
            evidence='unit test',
            refresh_derived=False,
        )
    )

    assert exit_code == 0
    assert_check_success(
        messages,
        'Decision update',
        detail='ADR-001 updated at docs/adr/accepted/adr-001-demo.md',
    )
    updated = record.read_text(encoding='utf-8')
    assert 'id: ADR-001-demo\n' in updated
    assert 'id: ADR-001-001-demo' not in updated
    assert 'decision_version: 1.1\n' in updated
    assert '- **Decision Version**: 1.1' in updated
    assert '| 1.1 | 2026-05-13 | Mechanized | Automated metadata update. | unit test |' in updated
    assert '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Decision body |' in updated
    assert updated.index('| 1.1 | 2026-05-13') < updated.index('| 1.0     | 2026-05-12')


def test_decision_update_reports_unknown_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(record_id='DEC-999'))

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'unknown decision record: DEC-999' in report


def test_decision_update_requires_explicit_ledger_authority(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(record_id='DEC-001', version='1.1'))

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('DEC')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'DEC-001: --change-date is required for every decision update' in report
    assert 'DEC-001: --review-date is required for every decision update' in report
    assert 'DEC-001: --change-class is required for every decision update' in report
    assert 'DEC-001: --authority-delta is required for every decision update' in report
    assert 'DEC-001: --evidence is required for every decision update' in report


def test_decision_update_rejects_non_advancing_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        TestNamespace(
            record_id='ADR-001',
            version='1.0',
            change_date='2026-05-13',
            review_date='2026-05-13',
            change_class='Clarified',
            authority_delta='Clarified wording.',
            evidence='unit test',
            refresh_derived=False,
        )
    )

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('ADR')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'ADR-001: --version 1.0 must be greater than current Decision Version 1.0' in report


def test_decision_update_rejects_duplicate_ledger_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record_text = _decision_record('ADR') + (
        '| 1.1     | 2026-05-13 | Clarified    | Earlier draft   | Prior proof    |\n'
    )
    record = _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-demo.md',
        record_text,
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        TestNamespace(
            record_id='ADR-001',
            version='1.1',
            change_date='2026-05-14',
            review_date='2026-05-14',
            change_class='Clarified',
            authority_delta='Clarified wording.',
            evidence='unit test',
            refresh_derived=False,
        )
    )

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == record_text
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'ADR-001: --version 1.1 already exists in Decision Change Ledger' in report
