"""Output tests for scripts.checks.check_doc_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_contracts as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _contracts_path(tmp_path: Path) -> Path:
    path = tmp_path / 'docs' / '_meta' / 'contracts.toml'
    path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(path, 'contracts = []\n')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_when_contract_findings_exist(monkeypatch, tmp_path: Path):
    reports = []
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
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(root='.', contracts='docs/_meta/contracts.toml', warn_only=False, paths=[])
    )

    assert exit_code == 1
    assert reports == [
        (
            module._render_findings_report(  # noqa: SLF001
                findings=findings,
                contracts_label='docs/_meta/contracts.toml',
                warn_only=False,
            ),
            {
                'level': 'error',
                'report_type': 'doc_contracts',
                'report_title': 'Doc contracts',
                'report_sections': module._findings_report_sections(  # noqa: SLF001
                    findings=findings,
                    contracts_label='docs/_meta/contracts.toml',
                    warn_only=False,
                ),
            },
        )
    ]


def test_run_emits_warning_report_when_warn_only_is_enabled(monkeypatch, tmp_path: Path):
    reports = []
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
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(root='.', contracts='docs/_meta/contracts.toml', warn_only=True, paths=[])
    )

    assert exit_code == 0
    assert reports == [
        (
            module._render_findings_report(  # noqa: SLF001
                findings=findings,
                contracts_label='docs/_meta/contracts.toml',
                warn_only=True,
            ),
            {
                'level': 'warning',
                'report_type': 'doc_contracts',
                'report_title': 'Doc contracts',
                'report_sections': module._findings_report_sections(  # noqa: SLF001
                    findings=findings,
                    contracts_label='docs/_meta/contracts.toml',
                    warn_only=True,
                ),
            },
        )
    ]


def test_run_emits_success_when_doc_contracts_pass(monkeypatch, tmp_path: Path):
    messages = []
    contracts_path = _contracts_path(tmp_path)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, value: tmp_path if value == '.' else contracts_path,
    )
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [tmp_path / 'docs'])
    monkeypatch.setattr(module, '_collect_findings', lambda root, docs, contracts: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(root='.', contracts='docs/_meta/contracts.toml', warn_only=False, paths=[])
    )

    assert exit_code == 0
    assert messages == ['Doc contracts passed.']
