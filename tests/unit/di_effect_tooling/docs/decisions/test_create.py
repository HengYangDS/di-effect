"""Tests for decision-record creation runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.decisions.lifecycle.create as module
import di_effect_tooling.docs.decisions.lifecycle.transaction as transaction_module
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


def _args(**overrides: object) -> TestNamespace:
    values: dict[str, object] = {
        'kind': 'DEC',
        'title': 'Decision Creation Flow',
        'slug': None,
        'record_id': 'DEC-012',
        'decision_date': '2026-05-14',
        'review_date': '2026-05-14',
        'owner': 'architecture-committee',
        'summary': None,
        'scope': None,
        'decision_makers': 'Architecture Committee | Repository Steward',
        'priority': 'P1',
        'authority_delta': 'Initial accepted decision-creation ruling.',
        'refresh_derived': False,
        'dry_run': False,
    }
    values.update(overrides)
    return TestNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_decision_create_writes_canonical_dec_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_args())

    assert exit_code == 0
    record = tmp_path / 'docs/decisions/dec/accepted/dec-012-decision-creation-flow.md'
    assert record.is_file()
    text = record.read_text(encoding='utf-8')
    assert 'id: DEC-012-decision-creation-flow\n' in text
    assert '# DEC-012: Decision Creation Flow' in text
    assert text.index('- **Decision Makers**:') < text.index('- **Status**:')
    assert text.index('- **Decision Change Date**:') < text.index('- **Record Review Date**:')
    assert text.index('- **Record Review Date**:') < text.index('- **Scope**:')
    assert '- **Decision Version**: 1.0' in text
    assert '| 1.0     | 2026-05-14 | Accepted' in text
    assert '[Consequences](#consequences) + [Decision](#decision)' in text
    assert 'TBD.' not in text
    assert_check_success(
        messages,
        'Decision create',
        detail=(
            'DEC-012 created at docs/decisions/dec/accepted/dec-012-decision-creation-flow.md; '
            'precheck: 0 derived artifact(s) planned'
        ),
    )


def test_decision_create_dry_run_does_not_write(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_args(dry_run=True))

    assert exit_code == 0
    assert not (tmp_path / 'docs/decisions/dec/accepted/dec-012-decision-creation-flow.md').exists()
    assert_check_success(
        messages,
        'Decision create',
        detail=(
            'DEC-012 dry-run: docs/decisions/dec/accepted/dec-012-decision-creation-flow.md; '
            'precheck: 1 file(s) planned'
        ),
    )


def test_decision_create_rollback_removes_new_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = tmp_path / 'docs/decisions/dec/accepted/dec-012-decision-creation-flow.md'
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
        module.run(_args(refresh_derived=True))

    assert not record.exists()
    assert not new_artifact.exists()
    assert existing_artifact.read_text(encoding='utf-8') == 'old\n'


def test_decision_create_rejects_existing_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(tmp_path / 'docs/decisions/dec/accepted/dec-012-decision-creation-flow.md', 'existing\n')
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(_args())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision create')
    assert 'docs/decisions/dec/accepted/dec-012-decision-creation-flow.md already exists' in report
