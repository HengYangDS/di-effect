"""Tests for decision-record authoring workflows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.decisions.authoring as module
import di_effect_tooling.docs.decisions.record_rendering as record_rendering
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


def _record(record_id: str, title: str, *, supersedes: tuple = ()) -> str:
    text = record_rendering.render_new_record(
        record_id=record_id,
        title=title,
        date='2026-05-12',
        review_date='2026-05-13',
        summary=title,
        decision_makers='Architecture Committee | Repository Steward',
        owner='architecture-committee',
        scope='Global / Package Ontology',
        supersedes=supersedes,
        priority='P1',
        constraints='See [Constraints](#constraints)',
    )
    return record_rendering.replace_initial_ledger_date(text, '2026-05-12')


def _new_args(**overrides: object) -> TestNamespace:
    values = {
        'family': 'ADR',
        'title': 'Package Boundary',
        'decision_date': '2026-05-14',
        'review_date': '2026-05-14',
        'decision_makers': 'Architecture Committee | Repository Steward',
        'scope': 'Global / Package Ontology',
        'record_id': None,
        'summary': 'Package Boundary',
        'owner': 'architecture-committee',
        'supersedes': [],
        'priority': 'P1',
        'constraints': 'See [Constraints](#constraints)',
        'refresh_derived': False,
        'dry_run': False,
    }
    values.update(overrides)
    return TestNamespace(**values)


def _supersede_args(**overrides: object) -> TestNamespace:
    values = {
        'record_id': 'ADR-001',
        'superseded_by': 'ADR-002',
        'from_version': '1.0',
        'version': '1.1',
        'change_date': '2026-05-14',
        'review_date': '2026-05-14',
        'authority_delta': 'Supersede package boundary authority with ADR-002.',
        'evidence': '[Decision](#decision) + [Decision Change Ledger](#decision-change-ledger)',
        'refresh_derived': False,
        'dry_run': False,
    }
    values.update(overrides)
    return TestNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_new_creates_next_family_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_new(_new_args())

    assert exit_code == 0
    record = tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-package-boundary.md'
    assert record.is_file()
    text = record.read_text(encoding='utf-8')
    assert 'id: ADR-001-package-boundary\n' in text
    assert '# ADR-001: Package Boundary' in text
    assert '- **Status**: Accepted' in text
    assert '| 1.0     | 2026-05-14 | Accepted' in text
    assert_check_success(
        messages,
        'Decision new',
        detail='ADR-001 created at docs/adr/accepted/adr-001-package-boundary.md',
    )


def test_new_dry_run_does_not_create_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_new(_new_args(dry_run=True, record_id='DEC-012', family='DEC'))

    assert exit_code == 0
    assert not (tmp_path / 'docs' / 'dec').exists()
    assert_check_success(
        messages,
        'Decision new',
        detail='DEC-012 dry-run: docs/dec/accepted/dec-012-package-boundary.md',
    )


def test_supersede_moves_old_record_and_updates_reverse_edge(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    old_record = _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-old-boundary.md',
        _record('ADR-001', 'Old Boundary'),
    )
    new_record = _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-002-new-boundary.md',
        _record('ADR-002', 'New Boundary'),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_supersede(_supersede_args())

    assert exit_code == 0
    archived = tmp_path / 'docs' / 'adr' / 'archive' / old_record.name
    assert archived.is_file()
    assert not old_record.exists()
    old_text = archived.read_text(encoding='utf-8')
    new_text = new_record.read_text(encoding='utf-8')
    assert '- **Status**: Superseded' in old_text
    assert '- **Superseded By**: ADR-002' in old_text
    assert '| 1.1     | 2026-05-14 | Superseded' in old_text
    assert '- **Supersedes**: ADR-001' in new_text
    assert 'supersedes: ADR-001\n' in new_text
    assert_check_success(messages, 'Decision supersede', detail='ADR-001 superseded by ADR-002')


def test_archive_rejects_accepted_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-old-boundary.md',
        _record('ADR-001', 'Old Boundary'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_archive(
        TestNamespace(record_id='ADR-001', refresh_derived=False, dry_run=False)
    )

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision archive')
    assert 'ADR-001: use `di-effect docs decision supersede` before archive' in report


def test_check_runs_complete_decision_gate_set(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def _runner(name: str):
        def _run(args: object) -> int:
            calls.append((name, args))
            return 0

        return _run

    monkeypatch.setattr(module.adr_metadata_runtime, 'run', _runner('adr'))
    monkeypatch.setattr(module.dec_metadata_runtime, 'run', _runner('dec'))
    monkeypatch.setattr(module.decision_integrity_runtime, 'run', _runner('integrity'))
    monkeypatch.setattr(module.decision_artifacts_runtime, 'run', _runner('artifacts'))
    monkeypatch.setattr(module.decision_family_symmetry_runtime, 'run', _runner('symmetry'))
    monkeypatch.setattr(module.decision_boundary_runtime, 'run', _runner('boundary'))
    monkeypatch.setattr(module.version_history_runtime, 'run', _runner('version-history'))

    exit_code = module.run_check(TestNamespace())

    assert exit_code == 0
    assert [name for name, _args in calls] == [
        'adr',
        'dec',
        'integrity',
        'artifacts',
        'symmetry',
        'boundary',
        'version-history',
    ]
