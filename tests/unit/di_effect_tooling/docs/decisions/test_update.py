"""Tests for decision-record metadata update runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.decisions.lifecycle.transaction as transaction_module
import di_effect_tooling.docs.decisions.lifecycle.update as module
from tests._decision_family_registry_fixture import seed_decision_family_registry
from tests._docs_check_reporting_assertions import assert_check_success
from tests._docs_check_reporting_assertions import assert_failure_metadata
from tests._docs_check_reporting_assertions import capture_lines
from tests._docs_check_reporting_assertions import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _seed_registry(tmp_path: Path) -> None:
    seed_decision_family_registry(tmp_path)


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
            f'id: {kind}-001-demo',
            f'kind: {kind}',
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
            f'# {kind}-001: Demo',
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
            f'- **Reference map**: [{kind} Index](../README.md)',
            '',
            '## Context',
            '',
            'Why this decision exists.',
            '',
            '## Decision',
            '',
            'What this decision requires.',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                    |',
            '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ------------------------------------------- |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Context](#context) + [Decision](#decision) |',
            '',
        ]
    )


def _valid_update_args(**overrides: object) -> TestNamespace:
    values: dict[str, object] = {
        'record_id': 'ADR-001',
        'from_version': '1.0',
        'version': '1.1',
        'change_date': '2026-05-13',
        'review_date': '2026-05-14',
        'change_class': 'Mechanized',
        'authority_delta': _REAL_AUTHORITY_DELTA,
        'evidence': _REAL_EVIDENCE,
        'refresh_derived': False,
        'dry_run': False,
    }
    values.update(overrides)
    return TestNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_decision_update_rewrites_metadata_frontmatter_and_latest_ledger_row(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR')
        .replace("summary: 'Demo'", "summary: 'Existing summary'")
        .replace('links:', 'links:\n  - openspec/specs/demo/spec.md'),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_valid_update_args())

    assert exit_code == 0
    assert_check_success(
        messages,
        'Decision update',
        detail=(
            'ADR-001 updated at docs/decisions/adr/accepted/adr-001-demo.md; '
            'precheck: 0 derived artifact(s) planned'
        ),
    )
    updated = record.read_text(encoding='utf-8')
    assert 'id: ADR-001-demo\n' in updated
    assert 'id: ADR-001-001-demo' not in updated
    assert "summary: 'Existing summary'\n" in updated
    assert 'supersedes:\n' in updated
    assert 'superseded_by:\n' in updated
    assert 'supersedes: \n' not in updated
    assert 'superseded_by: \n' not in updated
    assert 'links:\n  - openspec/specs/demo/spec.md\n' in updated
    assert '\n---\n\n# ADR-001: Demo\n' in updated
    assert 'decision_version: 1.1\n' in updated
    assert '- **Decision Version**: 1.1' in updated
    assert updated.index('- **Decision Makers**:') < updated.index('- **Priority**:')
    assert updated.index('- **Decision Change Date**:') < updated.index('- **Record Review Date**:')
    assert updated.index('- **Record Review Date**:') < updated.index('- **Scope**:')
    assert '| 1.1     | 2026-05-13 | Mechanized   |' in updated
    assert f'| {_REAL_AUTHORITY_DELTA} | {_REAL_IMPACT} | {_REAL_EVIDENCE} |' in updated
    assert '| 1.0     | 2026-05-12 | Accepted     | Initial ruling' in updated
    assert '[Context](#context) + [Decision](#decision)' in updated
    assert updated.index('| 1.1     | 2026-05-13') < updated.index('| 1.0     | 2026-05-12')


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
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(record_id='DEC-001', version='1.1'))

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('DEC')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'DEC-001: --from-version is required for every decision update' in report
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
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        _valid_update_args(
            version='1.0',
            review_date='2026-05-13',
            change_class='Clarified',
            authority_delta='Clarified wording.',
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
        '| 1.1     | 2026-05-13 | Clarified    | Earlier draft   | '
        'Narrows interpretation without expanding decision authority. | Prior proof    |\n'
    )
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        record_text,
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        _valid_update_args(
            change_date='2026-05-14',
            review_date='2026-05-14',
            change_class='Clarified',
            authority_delta='Clarified wording.',
        )
    )

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == record_text
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'ADR-001: --version 1.1 already exists in Decision Change Ledger' in report


def test_decision_update_requires_source_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_valid_update_args(from_version=None))

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('ADR')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'ADR-001: --from-version is required for every decision update' in report


def test_decision_update_rejects_source_version_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_valid_update_args(from_version='0.9'))

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('ADR')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'ADR-001: --from-version 0.9 must match current Decision Version 1.0' in report


def test_decision_update_rejects_malformed_source_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_valid_update_args(record_id='DEC-001', from_version='one'))

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('DEC')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'DEC-001: --from-version must use major.minor form' in report


def test_decision_update_dry_run_does_not_write_or_refresh_artifacts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR'),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_valid_update_args(dry_run=True, refresh_derived=False))

    assert exit_code == 0
    assert record.read_text(encoding='utf-8') == _decision_record('ADR')
    assert_check_success(
        messages,
        'Decision update',
        detail=(
            'ADR-001 dry-run: docs/decisions/adr/accepted/adr-001-demo.md 1.0 -> 1.1; '
            'precheck: 1 file(s) planned'
        ),
    )


def test_decision_update_rollback_removes_new_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_text = _decision_record('DEC')
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        original_text,
    )
    new_artifact = tmp_path / 'docs/_generated/new-decision-view.md'
    existing_artifact = _write(tmp_path / 'docs/_generated/existing.md', 'old\n')
    original_replace = transaction_module.Path.replace
    replace_calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _plan_artifacts(**_kwargs: object) -> tuple:
        return [
            module.TextUpdate(path=new_artifact, before='', after='new\n'),
            module.TextUpdate(path=existing_artifact, before='old\n', after='updated\n'),
        ], []

    def _replace(src: Path, dst: str) -> Path:
        replace_calls.append(Path(dst))
        if len(replace_calls) == 3:
            raise RuntimeError('simulated write failure')
        return original_replace(src, dst)

    monkeypatch.setattr(module, 'plan_decision_artifact_updates', _plan_artifacts)
    monkeypatch.setattr(transaction_module.Path, 'replace', _replace)

    with pytest.raises(RuntimeError, match='simulated write failure'):
        module.run(_valid_update_args(record_id='DEC-001', refresh_derived=True))

    assert record.read_text(encoding='utf-8') == original_text
    assert not new_artifact.exists()
    assert existing_artifact.read_text(encoding='utf-8') == 'old\n'


def test_decision_update_rejects_generic_authority_and_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        _valid_update_args(
            record_id='DEC-001',
            authority_delta='Automated metadata update.',
            evidence='unit test',
        )
    )

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('DEC')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'DEC-001: --authority-delta must describe the concrete authority change' in report
    assert (
        'DEC-001: --evidence must reference concrete body, spec, proof, or review evidence'
        in report
    )


def test_decision_update_rejects_underspecific_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        _valid_update_args(
            record_id='DEC-001',
            evidence='[Decision](#decision)',
        )
    )

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('DEC')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'DEC-001: --evidence must not point only at a broad record section' in report


def test_decision_update_rejects_unresolved_evidence_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        _valid_update_args(
            record_id='DEC-001',
            evidence='[Decision](#decision) + docs/missing-proof.md',
        )
    )

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('DEC')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'DEC-001: --evidence reference docs/missing-proof.md does not exist' in report


def test_decision_update_rejects_external_evidence_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        _valid_update_args(
            record_id='DEC-001',
            evidence='[External proof](https://example.com/proof)',
        )
    )

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('DEC')
    report = assert_failure_metadata(reports, 'Decision update')
    assert (
        'DEC-001: --evidence reference [External proof](https://example.com/proof) '
        'must be repository-local'
    ) in report


def test_decision_update_rejects_generic_authority_delta(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'decisions' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _decision_record('ADR'),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_valid_update_args(authority_delta='version bump'))

    assert exit_code == 1
    assert record.read_text(encoding='utf-8') == _decision_record('ADR')
    report = assert_failure_metadata(reports, 'Decision update')
    assert 'ADR-001: --authority-delta must describe the concrete authority change' in report


def test_decision_update_refreshes_artifacts_after_successful_write(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(
        tmp_path / 'docs' / 'decisions' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _decision_record('DEC'),
    )
    messages = capture_lines(monkeypatch)
    plan_calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _plan_artifacts(**_kwargs: object) -> tuple:
        plan_calls.append('plan')
        return [], []

    monkeypatch.setattr(module, 'plan_decision_artifact_updates', _plan_artifacts)

    exit_code = module.run(_valid_update_args(record_id='DEC-001', refresh_derived=True))

    assert exit_code == 0
    assert plan_calls == ['plan']
    assert_check_success(
        messages,
        'Decision update',
        detail=(
            'DEC-001 updated at docs/decisions/dec/accepted/dec-001-demo.md; '
            'precheck: 0 derived artifact(s) planned'
        ),
    )


# ============================================================================
# Module State
# ============================================================================

_REAL_AUTHORITY_DELTA = 'Mechanized decision update authoring safety.'
_REAL_IMPACT = (
    'Binds the ruling to enforcement, generated surfaces, or proof. '
    'mechanized decision update authoring safety.'
)
_REAL_EVIDENCE = '[Decision](#decision) + [Decision Change Ledger](#decision-change-ledger)'
