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
    _write(
        base / 'README.md',
        '\n'.join(
            [
                'di-effect docs decision create',
                'di-effect docs decision update',
                'di-effect docs decision supersede',
                'di-effect docs decision archive',
                'di-effect docs decision refresh',
                'di-effect docs decision check',
                'di-effect docs check quality decision-family-symmetry',
                'di-effect docs check quality decision-integrity',
                'di-effect docs check quality decision-boundary',
            ]
        ),
    )
    _write(base / '{}-index.md'.format(lower))
    _write(base / '{}-dependency-map.md'.format(lower))
    _write(base / '{}-code-links.md'.format(lower))
    _write(base / 'templates' / '{}-template.md'.format(lower), _template_text(prefix))


def _template_text(prefix: str) -> str:
    if prefix == 'ADR':
        fields = [
            '- **Decision Makers**: Architecture Committee | Tech Lead',
            '- **Priority**: P0 | P1 | P2',
            '- **Status**: Draft',
            '- **Decision Date**: YYYY-MM-DD',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: YYYY-MM-DD',
            '- **Record Review Date**: YYYY-MM-DD',
            '- **Scope**: [System] / [Core | Module | Global] / [Subsystem]',
            '- **Constraints**: See [Constraints](#constraints)',
            '- **Reference map**: [ADR Index](../adr-index.md)',
        ]
    else:
        fields = [
            '- **Decision Makers**: [Team] | [Role]',
            '- **Status**: Draft | Accepted | Superseded',
            '- **Decision Date**: YYYY-MM-DD',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: YYYY-MM-DD',
            '- **Record Review Date**: YYYY-MM-DD',
            '- **Scope**: [Tooling]',
            '- **Reference map**: [DEC Index](../dec-index.md)',
        ]
    return '\n'.join(
        [
            '---',
            'id: {}-000-short-slug'.format(prefix),
            '---',
            '',
            '# {}-000: Template'.format(prefix),
            '',
            *fields,
            '',
            'Decision Record Operating Model',
            'Decision Change Ledger',
            'di-effect docs decision update',
            'di-effect docs decision refresh',
            'di-effect docs check quality decision-family-symmetry',
            'di-effect docs check quality decision-integrity',
            'di-effect docs check quality decision-boundary',
            '',
        ]
    )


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


def test_decision_family_symmetry_rejects_noncanonical_template_identifier(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    template = tmp_path / 'docs' / 'adr' / 'templates' / 'adr-template.md'
    template.write_text(_template_text('ADR').replace('ADR-000', 'ADR-0000'), encoding='utf-8')
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert (
        'ADR: docs/adr/templates/adr-template.md sample identifiers must use three digits '
        'such as ADR-000'
    ) in report


def test_decision_family_symmetry_rejects_template_metadata_order_drift(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    template = tmp_path / 'docs' / 'dec' / 'templates' / 'dec-template.md'
    text = _template_text('DEC').replace('- **Record Review Date**: YYYY-MM-DD\n', '')
    text = text.replace(
        '- **Decision Makers**: [Team] | [Role]\n',
        '- **Record Review Date**: YYYY-MM-DD\n- **Decision Makers**: [Team] | [Role]\n',
    )
    template.write_text(text, encoding='utf-8')
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert (
        'DEC: docs/dec/templates/dec-template.md body metadata fields must appear in '
        'canonical order: Decision Makers, Status, Decision Date, Decision Version, '
        'Decision Change Date, Record Review Date, Scope, Reference map'
    ) in report


def test_decision_family_symmetry_rejects_governance_doc_closeout_drift(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    _write(
        tmp_path / 'docs' / 'operations' / 'decision-record-system-audit.md',
        '# Decision Record System Audit\n\n## Residual Watch Items\n\n- stale\n',
    )
    _write(
        tmp_path / 'docs' / 'operations' / 'decision-record-closeout-plan.md',
        '# Decision Record Governance Closeout Plan\n\nNo correctness backlog remains.\n',
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert (
        'docs/operations/decision-record-system-audit.md: residual watch-item section '
        'contradicts the closeout plan no-correctness-backlog state'
    ) in report


def test_decision_family_symmetry_rejects_contract_drift() -> None:
    bad_metadata = DEC_DECISION_FAMILY.metadata._replace(frontmatter_allowed_fields=('id',))
    bad_dec_family = DEC_DECISION_FAMILY._replace(metadata=bad_metadata)

    findings = module._shared_contract_findings(  # noqa: SLF001
        (ADR_DECISION_FAMILY, bad_dec_family)
    )

    assert 'DEC: frontmatter allowed fields must match ADR' in findings


def test_decision_family_symmetry_rejects_template_command_drift(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    (tmp_path / 'docs' / 'dec' / 'templates' / 'dec-template.md').write_text(
        'Decision Change Ledger\n',
        encoding='utf-8',
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert (
        'DEC: docs/dec/templates/dec-template.md template must mention '
        '`di-effect docs check quality decision-boundary`'
    ) in report
