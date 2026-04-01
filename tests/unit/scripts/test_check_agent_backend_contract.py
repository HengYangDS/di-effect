"""Tests for scripts.checks.check_agent_backend_contract."""

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_agent_backend_contract as module


def test_collect_issues_reports_vendor_root_marker(tmp_path: Path):
    readme = tmp_path / 'README.md'
    readme.write_text(
        'Canonical workflow lives under `.vendor-root/skills/`.\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [readme])  # noqa: SLF001

    assert len(issues) == 1
    assert '.<backend>/' in issues[0]


def test_collect_issues_reports_vendor_init_command(tmp_path: Path):
    guide = tmp_path / 'docs' / 'guides' / 'reference' / 'workflow.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('Run `openspec init --tools codex` before proposing.\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, [guide])  # noqa: SLF001

    assert len(issues) == 1
    assert 'openspec init --tools <vendor>' in issues[0]


def test_collect_issues_reports_backend_specific_skill_path_reference(tmp_path: Path):
    readme = tmp_path / 'README.md'
    readme.write_text(
        'Canonical skill interface lives at `skills/demo-skill/agents/openai.yaml`.\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [readme])  # noqa: SLF001

    assert len(issues) == 1
    assert 'skills/<skill>/agents/<backend>.yaml' in issues[0]


def test_collect_issues_allows_negative_backend_constraints(tmp_path: Path):
    spec_path = tmp_path / 'openspec' / 'specs' / 'proof-baseline' / 'spec.md'
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(
        'Tracked workflow MUST NOT require `.codex/`, another backend-named root, or any other vendor root.\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [spec_path])  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_quality_scenario_examples(tmp_path: Path):
    spec_path = tmp_path / 'openspec' / 'specs' / 'proof-baseline' / 'spec.md'
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(
        'WHEN a maintainer adds `.codex/`, another backend-named root, or any other vendor root as a canonical workflow dependency.\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [spec_path])  # noqa: SLF001

    assert issues == []


def test_main_ignores_archived_changes(monkeypatch, tmp_path: Path):
    archived = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md'
    archived.parent.mkdir(parents=True, exist_ok=True)
    archived.write_text('Historical `.vendor-root/commands/` reference.\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    assert module.main() == 0


def test_collect_issues_reports_backend_specific_skill_filename_path(tmp_path: Path):
    metadata = tmp_path / 'skills' / 'openspec-propose' / 'agents' / 'openai.yaml'
    metadata.parent.mkdir(parents=True, exist_ok=True)
    metadata.write_text('interface:\n  default_prompt: "Use shared skills"\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, [metadata])  # noqa: SLF001

    assert len(issues) == 1
    assert 'must use "interface.yaml"' in issues[0]


def test_scan_paths_includes_root_agents(tmp_path: Path):
    agents = tmp_path / 'AGENTS.md'
    agents.write_text('# root\n', encoding='utf-8')

    paths = module._scan_paths(tmp_path)  # noqa: SLF001

    assert agents in paths


def test_main_emits_failure_report_when_backend_markers_exist(monkeypatch, tmp_path: Path):
    reports = []
    readme = tmp_path / 'README.md'
    readme.write_text('Canonical workflow lives under `.codex/skills/`.\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Agent backend contract'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']
    assert 'Agent backend contract' in report
    assert 'use shared tracked skills under skills/' in report.lower()


def test_main_emits_success_when_backend_markers_are_absent(monkeypatch, tmp_path: Path):
    messages = []
    readme = tmp_path / 'README.md'
    readme.write_text('Repository truth lives in tracked docs and skills.\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Agent backend contract passed.']
