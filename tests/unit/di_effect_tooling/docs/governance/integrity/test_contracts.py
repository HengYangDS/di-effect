"""Tests for documentation contracts governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import pytest

import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.docs.governance.integrity.contracts as module
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.policy.contracts.root_guidance import ROOT_GUIDANCE_DOC_TARGETS
from tests._docs_reporting_checks_support import assert_structured_report
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _contracts_path(tmp_path: Path) -> Path:
    path = tmp_path / 'docs' / '_meta' / 'contracts.toml'
    path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(path, 'contracts = []\n')
    return path


def _contract(**overrides: object) -> Dict[str, object]:
    contract: Dict[str, object] = {
        'name': 'githooks-readme-structure',
        'required_fields': [],
        'required_headings': [],
        'heading_order': [],
        'h1_required': False,
        'max_heading_level': 6,
    }
    contract.update(overrides)
    return contract


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_when_contract_findings_exist(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    contracts_path = _contracts_path(tmp_path)
    findings = ['docs/guide.md: missing metadata field "Status" (docs)']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, value: tmp_path if value == '.' else contracts_path,
    )
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [tmp_path / 'docs'])
    monkeypatch.setattr(module, '_collect_findings', lambda root, docs, contracts: findings)

    exit_code = module.run(
        TestNamespace(root='.', contracts='docs/_meta/contracts.toml', warn_only=False, paths=[])
    )

    assert exit_code == 1
    assert_structured_report(
        reports,
        'Doc contracts',
        level='error',
        report_type='doc_contracts',
        sections=module._findings_report_sections(
            findings=findings,
            contracts_label='docs/_meta/contracts.toml',
            warn_only=False,
        ),
    )


def test_run_emits_warning_report_when_warn_only_is_enabled(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    contracts_path = _contracts_path(tmp_path)
    findings = ['docs/guide.md: heading depth H4 exceeds max H3 (docs)']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, value: tmp_path if value == '.' else contracts_path,
    )
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [tmp_path / 'docs'])
    monkeypatch.setattr(module, '_collect_findings', lambda root, docs, contracts: findings)

    exit_code = module.run(
        TestNamespace(root='.', contracts='docs/_meta/contracts.toml', warn_only=True, paths=[])
    )

    assert exit_code == 0
    assert_structured_report(
        reports,
        'Doc contracts',
        level='warning',
        report_type='doc_contracts',
        sections=module._findings_report_sections(
            findings=findings,
            contracts_label='docs/_meta/contracts.toml',
            warn_only=True,
        ),
    )


def test_run_emits_success_when_doc_contracts_pass(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    contracts_path = _contracts_path(tmp_path)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, value: tmp_path if value == '.' else contracts_path,
    )
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [tmp_path / 'docs'])
    monkeypatch.setattr(module, '_collect_findings', lambda root, docs, contracts: [])
    messages = capture_emit_lines(monkeypatch, reporting_module)

    exit_code = module.run(
        TestNamespace(root='.', contracts='docs/_meta/contracts.toml', warn_only=False, paths=[])
    )

    assert exit_code == 0
    assert messages == ['Doc contracts passed.']


def test_select_contract_uses_repo_relative_path_semantics() -> None:
    contracts = (
        {
            'label': 'direct',
            'patterns': ['docs/*'],
        },
        {
            'label': 'recursive',
            'patterns': ['docs/*/*.md'],
        },
    )

    direct = module._select_contract('docs/guide.md', contracts)
    nested = module._select_contract('docs/guides/guide.md', contracts)

    assert direct == contracts[0]
    assert nested == contracts[1]


def test_check_document_flags_missing_required_heading() -> None:
    text = '\n'.join(['# Git Hooks', '', '## Layout', '', '## References'])

    findings = module._check_document(
        '.githooks/README.md',
        text,
        _contract(required_headings=['Layout', 'Authoring Rules', 'References']),
    )

    assert findings == [
        '.githooks/README.md: missing required heading "Authoring Rules" '
        '(githooks-readme-structure)'
    ]


def test_check_document_flags_heading_order_drift() -> None:
    text = '\n'.join(
        ['# Git Hooks', '', '## References', '', '## Layout', '', '## Authoring Rules']
    )

    findings = module._check_document(
        '.githooks/README.md',
        text,
        _contract(
            heading_order=['Git Hooks', 'Layout', 'Authoring Rules', 'References'],
        ),
    )

    assert findings == [
        '.githooks/README.md: heading order must preserve sequence '
        'Git Hooks -> Layout -> Authoring Rules -> References '
        '(githooks-readme-structure)'
    ]


def test_select_contract_prefers_root_specific_readme_contracts() -> None:
    payload = load_toml_mapping(Path('docs/_meta/contracts.toml'))
    contracts = [item for item in payload.get('contracts', []) if isinstance(item, dict)]

    assert (
        module._select_contract('.githooks/README.md', contracts)['name']
        == 'githooks-readme-structure'
    )
    assert (
        module._select_contract('packages/README.md', contracts)['name']
        == 'packages-root-readme-structure'
    )
    for rel_path in ('openspec/README.md', 'system/README.md', 'tests/README.md'):
        assert (
            module._select_contract(rel_path, contracts)['name'] == 'governed-root-readme-structure'
        )
    assert (
        module._select_contract('rules/README.md', contracts)['name']
        == 'rules-root-readme-structure'
    )
    assert (
        module._select_contract('skills/README.md', contracts)['name']
        == 'skills-root-readme-structure'
    )
    assert (
        module._select_contract('.config/README.md', contracts)['name']
        == 'config-root-readme-structure'
    )
    assert (
        module._select_contract('AGENTS.md', contracts)['name']
        == 'agents-root-entrypoint-structure'
    )
    assert module._select_contract('README.md', contracts)['name'] == 'repo-root-readme-structure'
    assert (
        module._select_contract('docs/README.md', contracts)['name'] == 'docs-root-readme-structure'
    )
    assert (
        module._select_contract('examples/README.md', contracts)['name']
        == 'examples-root-readme-structure'
    )
    assert (
        module._select_contract('resources/README.md', contracts)['name']
        == 'resources-root-readme-structure'
    )
    assert (
        module._select_contract('tools/README.md', contracts)['name']
        == 'tools-root-readme-structure'
    )


def test_decision_records_use_decision_metadata_contracts() -> None:
    payload = load_toml_mapping(Path('docs/_meta/contracts.toml'))
    contracts = [item for item in payload.get('contracts', []) if isinstance(item, dict)]

    adr_record = module._select_contract('docs/adr/accepted/adr-001-demo.md', contracts)
    dec_record = module._select_contract('docs/dec/accepted/dec-001-demo.md', contracts)
    adr_support = module._select_contract('docs/adr/adr-index.md', contracts)
    adr_appendix = module._select_contract(
        'docs/adr/accepted/adr-001-demo/appendix.md',
        contracts,
    )

    assert adr_record is not None
    assert dec_record is not None
    assert adr_support is not None
    assert adr_appendix is not None
    assert adr_record['name'] == 'adr-decision-record-strict'
    assert dec_record['name'] == 'dec-decision-record-strict'
    assert 'Last Updated' not in adr_record['required_fields']
    assert 'Record Review Date' in adr_record['required_fields']
    assert adr_support['required_fields'] == ['Status', 'Last Updated']
    assert adr_appendix['required_fields'] == ['Status', 'Last Updated']


def test_root_specific_entrypoint_docs_match_declared_contracts() -> None:
    payload = load_toml_mapping(Path('docs/_meta/contracts.toml'))
    contracts = [item for item in payload.get('contracts', []) if isinstance(item, dict)]

    for rel_path in (
        'AGENTS.md',
        'README.md',
        '.githooks/README.md',
        '.config/README.md',
        'docs/README.md',
        'examples/README.md',
        'openspec/README.md',
        'packages/README.md',
        'resources/README.md',
        'rules/README.md',
        'skills/README.md',
        'system/README.md',
        'tests/README.md',
        'tools/README.md',
    ):
        contract = module._select_contract(rel_path, contracts)
        findings = module._check_document(
            rel_path,
            Path(rel_path).read_text(encoding='utf-8'),
            contract,
        )
        assert findings == []


def test_contracts_cover_repo_wide_non_docs_zones() -> None:
    payload = load_toml_mapping(Path('docs/_meta/contracts.toml'))
    contracts = [item for item in payload.get('contracts', []) if isinstance(item, dict)]
    covered = {
        *ROOT_GUIDANCE_DOC_TARGETS,
        'openspec/specs/example/spec.md',
        'skills/di-effect-ssot-doc-governance/SKILL.md',
        '.config/tooling/README.md',
        '.github/pull_request_template.md',
        '.gitlab/merge_request_templates/Default.md',
        'packages/di-effect-cli/README.md',
    }

    missing = {rel for rel in covered if module._select_contract(rel, contracts) is None}

    assert missing == set()


def test_shared_root_guidance_docs_use_explicit_contracts() -> None:
    payload = load_toml_mapping(Path('docs/_meta/contracts.toml'))
    contracts = [item for item in payload.get('contracts', []) if isinstance(item, dict)]

    selected = {rel: module._select_contract(rel, contracts) for rel in ROOT_GUIDANCE_DOC_TARGETS}

    assert all(contract is not None for contract in selected.values())
    assert all(contract['name'] != 'readme-light' for contract in selected.values())


def test_heading_stats_ignore_fenced_code_headings() -> None:
    text = '\n'.join(
        [
            '# Real Title',
            '',
            '## Real Section',
            '',
            '```bash',
            '# fake h1 in code',
            '## fake h2 in code',
            '###### fake h6 in code',
            '```',
        ]
    )
    h1_count, max_level = module._heading_stats(text)
    assert h1_count == 1
    assert max_level == 2


def test_extract_fields_ignore_fenced_metadata_like_lines() -> None:
    text = '\n'.join(
        [
            '- **Status**: Active',
            '',
            '```md',
            '- **Last Updated**: 2026-03-10',
            '- **Reference map**: ignored',
            '```',
        ]
    )
    fields = module._extract_fields(text)
    assert fields == ['Status']


def test_extract_headings_ignore_fenced_code_headings() -> None:
    text = '\n'.join(
        [
            '# Real Title',
            '',
            '## Layout',
            '',
            '```md',
            '## fake heading in code',
            '### another fake heading',
            '```',
            '',
            '## References',
        ]
    )

    headings = module._extract_headings(text)

    assert headings == ['Real Title', 'Layout', 'References']
