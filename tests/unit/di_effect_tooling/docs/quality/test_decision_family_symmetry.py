"""Tests for ADR/DEC family-surface symmetry checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from attrs import evolve

import di_effect_tooling.docs.quality.decisions.record_family.symmetry as module
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    decision_record_family_specs,
)
from tests._docs_check_reporting_assertions import assert_check_success
from tests._docs_check_reporting_assertions import assert_failure_metadata
from tests._docs_check_reporting_assertions import capture_lines
from tests._docs_check_reporting_assertions import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================

ADR_DECISION_FAMILY, DEC_DECISION_FAMILY = decision_record_family_specs()


def _write(path: Path, text: str = 'placeholder\n') -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _seed_family(root: Path, prefix: str) -> None:
    lower = prefix.lower()
    base = root / 'docs' / 'decisions' / lower
    for dirname in ('accepted', 'archive', 'templates'):
        (base / dirname).mkdir(parents=True, exist_ok=True)
    _write(
        base / 'README.md',
        'di-effect docs decision create\ndi-effect docs decision update\ndi-effect docs decision transaction\ndi-effect docs decision supersede\ndi-effect docs decision archive\ndi-effect docs decision refresh\ndi-effect docs decision check\ndi-effect docs check quality decision-family-symmetry\ndi-effect docs check quality decision-integrity\ndi-effect docs check quality decision-conflicts\ndi-effect docs check quality decision-boundary',
    )
    _write(base / f'{lower}-index.md')
    _write(base / f'{lower}-dependency-map.md')
    _write(base / f'{lower}-code-links.md')
    _write(base / 'templates' / f'{lower}-template.md', _template_text(prefix))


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
            f'id: {prefix}-000-short-slug',
            '---',
            '',
            f'# {prefix}-000: Template',
            '',
            *fields,
            '',
            'Decision Record Operating Model',
            'Decision Change Ledger',
            'di-effect docs decision update',
            'di-effect docs decision transaction',
            'di-effect docs decision refresh',
            'di-effect docs check quality decision-family-symmetry',
            'di-effect docs check quality decision-integrity',
            'di-effect docs check quality decision-conflicts',
            'di-effect docs check quality decision-boundary',
            '',
        ]
    )


def _seed_decision_tree(root: Path) -> None:
    _write(root / 'docs' / '_meta' / 'decision_families.toml', _registry_text())
    _seed_family(root, 'ADR')
    _seed_family(root, 'DEC')


def _registry_text() -> str:
    return (
        """
schema_version = 1

[[families]]
id = "adr"
prefix = "ADR"
root = "docs/decisions/adr"
accepted_root = "docs/decisions/adr/accepted"
archive_root = "docs/decisions/adr/archive"
readme_path = "docs/decisions/adr/README.md"
index_path = "docs/decisions/adr/adr-index.md"
dependency_map_path = "docs/decisions/adr/adr-dependency-map.md"
code_links_path = "docs/decisions/adr/adr-code-links.md"
template_root = "docs/decisions/adr/templates"
template_path = "docs/decisions/adr/templates/adr-template.md"
authority_surface = "Architecture authority"
authority_boundary = "Architecture invariants and runtime contracts."
index_replace_after = "## Index\\n"
index_insert_before = "---\\n\\n## Reading Order"
dependency_map_replace_after = "By ADR:\\n"
dependency_map_insert_before = "[registry-policy-registry-config]:"
required_fields = ["Decision Makers", "Priority", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Scope", "Constraints", "Reference map"]
metadata_field_order = ["Decision Makers", "Priority", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Supersedes", "Superseded By", "Scope", "Constraints", "Reference map"]
authority_terms = ["architecture", "runtime", "package", "kernel"]
forbidden_fields = []
cross_family_reference_roles = ["constrains", "depends-on", "governs", "implements", "references", "supersedes"]

[[families]]
id = "dec"
prefix = "DEC"
root = "docs/decisions/dec"
accepted_root = "docs/decisions/dec/accepted"
archive_root = "docs/decisions/dec/archive"
readme_path = "docs/decisions/dec/README.md"
index_path = "docs/decisions/dec/dec-index.md"
dependency_map_path = "docs/decisions/dec/dec-dependency-map.md"
code_links_path = "docs/decisions/dec/dec-code-links.md"
template_root = "docs/decisions/dec/templates"
template_path = "docs/decisions/dec/templates/dec-template.md"
authority_surface = "Tooling and process authority"
authority_boundary = "Tooling, process, projection, and command-plane choices."
index_replace_after = "## Index\\n"
index_insert_before = "---\\n\\n## Reading Order"
dependency_map_replace_after = "## Reference Map\\n"
dependency_map_insert_before = "---\\n\\n## Maintenance Notes"
required_fields = ["Decision Makers", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Scope", "Reference map"]
metadata_field_order = ["Decision Makers", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Supersedes", "Superseded By", "Scope", "Reference map"]
authority_terms = ["tooling", "process", "governance", "workflow"]
forbidden_fields = ["Priority", "Constraints"]
cross_family_reference_roles = ["constrains", "depends-on", "governs", "implements", "references", "supersedes"]
""".strip()
        + '\n'
    )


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
    (tmp_path / 'docs' / 'decisions' / 'adr' / 'reports').mkdir()
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert 'ADR: family-local reports directory is forbidden: docs/decisions/adr/reports' in report


def test_decision_family_symmetry_rejects_missing_family_registry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_family(tmp_path, 'ADR')
    _seed_family(tmp_path, 'DEC')
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert 'docs/_meta/decision_families.toml: missing decision-family registry' in report


def test_decision_family_symmetry_rejects_noncanonical_template_identifier(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    template = tmp_path / 'docs' / 'decisions' / 'adr' / 'templates' / 'adr-template.md'
    template.write_text(_template_text('ADR').replace('ADR-000', 'ADR-0000'), encoding='utf-8')
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert (
        'ADR: docs/decisions/adr/templates/adr-template.md sample identifiers must use three digits '
        'such as ADR-000'
    ) in report


def test_decision_family_symmetry_rejects_template_metadata_order_drift(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    template = tmp_path / 'docs' / 'decisions' / 'dec' / 'templates' / 'dec-template.md'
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
        'DEC: docs/decisions/dec/templates/dec-template.md body metadata fields must appear in '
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
    bad_metadata = evolve(DEC_DECISION_FAMILY.metadata, frontmatter_allowed_fields=('id',))
    bad_dec_family = evolve(DEC_DECISION_FAMILY, metadata=bad_metadata)

    findings = module._shared_contract_findings(  # noqa: SLF001
        (ADR_DECISION_FAMILY, bad_dec_family)
    )

    assert 'DEC: frontmatter allowed fields must match ADR' in findings


def test_decision_family_symmetry_rejects_template_command_drift(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_decision_tree(tmp_path)
    (tmp_path / 'docs' / 'decisions' / 'dec' / 'templates' / 'dec-template.md').write_text(
        'Decision Change Ledger\n',
        encoding='utf-8',
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace())

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision family symmetry')
    assert (
        'DEC: docs/decisions/dec/templates/dec-template.md template must mention '
        '`di-effect docs check quality decision-boundary`'
    ) in report
