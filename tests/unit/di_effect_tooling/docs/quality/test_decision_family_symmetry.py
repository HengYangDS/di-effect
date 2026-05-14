"""Tests for ADR/DEC family-surface symmetry checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.record_family.symmetry as module
from di_effect_tooling.docs.quality.decisions.record_family.contract import ADR_DECISION_FAMILY
from di_effect_tooling.docs.quality.decisions.record_family.contract import DEC_DECISION_FAMILY
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str = 'placeholder\n') -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _seed_family(root: Path, prefix: str) -> None:
    lower = prefix.lower()
    base = root / 'docs' / lower
    for dirname in ('accepted', 'archive', 'templates'):
        (base / dirname).mkdir(parents=True, exist_ok=True)
    _write(base / 'README.md')
    _write(base / '{}-index.md'.format(lower))
    _write(base / '{}-dependency-map.md'.format(lower))
    _write(base / '{}-code-links.md'.format(lower))


def _seed_decision_tree(root: Path) -> None:
    _seed_family(root, 'ADR')
    _seed_family(root, 'DEC')


# ============================================================================
# Tests
# ============================================================================


def test_decision_family_symmetry_accepts_canonical_layout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 0
    assert_check_success(
        messages,
        'Decision family symmetry',
        detail='2 decision-record family surface(s) checked',
    )


def test_decision_family_symmetry_rejects_family_reports_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    (tmp_path / 'docs' / 'adr' / 'reports').mkdir()
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert 'ADR: family-local reports directory is forbidden: docs/adr/reports' in report


def test_decision_family_symmetry_rejects_contract_drift() -> None:
    bad_metadata = DEC_DECISION_FAMILY.metadata._replace(frontmatter_allowed_fields=('id',))
    bad_dec_family = DEC_DECISION_FAMILY._replace(metadata=bad_metadata)

    findings = module._shared_contract_findings(  # noqa: SLF001
        (ADR_DECISION_FAMILY, bad_dec_family)
    )

    assert 'DEC: frontmatter allowed fields must match ADR' in findings
