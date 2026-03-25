"""Tests for scripts.checks.check_agent_backend_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_agent_backend_contract as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_vendor_root_marker(tmp_path: Path):
    readme = tmp_path / 'README.md'
    readme.write_text('Canonical workflow lives under `.codex/skills/`.\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, [readme])  # noqa: SLF001

    assert len(issues) == 1
    assert '.codex/' in issues[0]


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
    spec_path = tmp_path / 'openspec' / 'specs' / 'agentic' / 'spec.md'
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(
        'Tracked workflow MUST NOT require `.codex/`, `.claude/`, or another vendor root.\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [spec_path])  # noqa: SLF001

    assert issues == []


def test_collect_issues_allows_quality_scenario_examples(tmp_path: Path):
    spec_path = tmp_path / 'openspec' / 'specs' / 'quality' / 'spec.md'
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(
        'WHEN a maintainer adds `.codex/`, `.claude/`, or another vendor root as a canonical workflow dependency.\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path, [spec_path])  # noqa: SLF001

    assert issues == []


def test_main_ignores_archived_changes(monkeypatch, tmp_path: Path):
    archived = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-25-demo' / 'proposal.md'
    archived.parent.mkdir(parents=True, exist_ok=True)
    archived.write_text('Historical `.claude/commands/` reference.\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    assert module.main() == 0


def test_collect_issues_reports_backend_specific_skill_filename_path(tmp_path: Path):
    metadata = tmp_path / 'skills' / 'openspec-propose' / 'agents' / 'openai.yaml'
    metadata.parent.mkdir(parents=True, exist_ok=True)
    metadata.write_text('interface:\n  default_prompt: "Use shared skills"\n', encoding='utf-8')

    issues = module._collect_issues(tmp_path, [metadata])  # noqa: SLF001

    assert len(issues) == 1
    assert 'must use "interface.yaml"' in issues[0]


def test_scan_paths_includes_skill_agent_yaml(tmp_path: Path):
    metadata = tmp_path / 'skills' / 'openspec-propose' / 'agents' / 'interface.yaml'
    metadata.parent.mkdir(parents=True, exist_ok=True)
    metadata.write_text('interface:\n  default_prompt: "Use shared skills"\n', encoding='utf-8')

    paths = module._scan_paths(tmp_path)  # noqa: SLF001

    assert metadata in paths
