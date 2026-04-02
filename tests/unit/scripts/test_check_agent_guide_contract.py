"""Tests for scripts.checks.check_agent_guide_contract."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_agent_guide_contract as module

# ============================================================================
# Helpers
# ============================================================================


def _write_valid_contract_root(root):
    (root / 'rules' / 'agents').mkdir(parents=True, exist_ok=True)
    (root / 'AGENTS.md').write_text(
        '\n'.join(
            [
                '# Agent Entry Points',
                '',
                '## Canonical Surfaces',
                '',
                '- Core agent workflow rules: [rules/agents/agents.md](rules/agents/agents.md)',
                '- Shared and repo-local tracked skills: [skills/README.md](skills/README.md)',
                '- Machine-readable agent manifest: [docs/_meta/agent_manifest.json](docs/_meta/agent_manifest.json)',
                '- OpenSpec change workflow and lifecycle guidance: [openspec/changes/README.md](openspec/changes/README.md)',
                '- MCP runtime and bridge guidance: [tools/mcp/README.md](tools/mcp/README.md)',
                '',
                '## Operating Rules',
                '',
                '- If a task requires tracked repo changes, create or reuse a linked `task/*` worktree first.',
                '- Branch roles are part of the repo contract: `task/*` and `integration/*` stay local-only, and `submit/*` is the only developer-publishable remote branch.',
                '- Do not suggest or perform remote publication of `task/*` or `integration/*`; for remote review use `python -m scripts.git.export_submit_branch task/<task-id> --push`, and for local closure use `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.',
                '- Do not treat `.codex/`, `.claude/`, or any other host-specific root as repository truth.',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (root / 'rules' / 'README.md').write_text(
        '\n'.join(
            [
                '# Rules System',
                '',
                '## First Principles',
                '',
                '- Rules guide behavior.',
                '',
                '## Authority Order',
                '',
                '1. SSOT: [Docs Index](../docs/README.md)',
                '1. ADRs: [ADR Index](../docs/adr/adr-index.md)',
                '1. Rules: [rules/README.md](README.md)',
                '',
                '## Placement Taxonomy',
                '',
                '- Agent execution protocol: [rules/agents/](./agents/agents.md)',
                '',
                '## Entry Points',
                '',
                '- Agents: start at [rules/agents/agents.md](./agents/agents.md).',
                '- Hosts/tooling: start at [AGENTS.md](../AGENTS.md).',
                '- Humans: start at [rules/guidelines.md](./guidelines.md).',
                '- Lint/CI: start at [rules/lint/README.md](./lint/README.md).',
                '',
                '## Coordination',
                '',
                '- Control-plane coordination is the standard protocol.',
                '',
                '## Change Discipline',
                '',
                '- Keep links current.',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (root / 'rules' / 'agents' / 'agents.md').write_text(
        '\n'.join(
            [
                '# Agent Guide',
                '',
                '## Scope',
                '',
                '- Repo root: current checkout root.',
                '- Branch-role contract: `task/*` is local execution state, `integration/*` is local proof state, and `submit/*` is the only developer-publishable remote review branch.',
                '',
                '## Authority Order',
                '',
                '1. Architecture & Guides: [Docs Index](../../docs/README.md)',
                '1. ADRs: [ADR Index](../../docs/adr/adr-index.md)',
                '1. Rules: [rules/README.md](../README.md)',
                '',
                '## Required Reading (SSOT-first)',
                '',
                '1. [rules/README.md](../README.md)',
                '1. [rules/agents/agents.md](./agents.md)',
                '1. [rules/agents/autonomy.md](./autonomy.md)',
                '1. [rules/agents/coordination.md](./coordination.md)',
                '1. [rules/guidelines.md](../guidelines.md)',
                '1. [docs/README.md](../../docs/README.md)',
                '1. [docs/adr/adr-index.md](../../docs/adr/adr-index.md)',
                '1. [docs/guides/reference/repo-layout.md](../../docs/guides/reference/repo-layout.md)',
                '1. [docs/guides/reference/autonomous-execution.md](../../docs/guides/reference/autonomous-execution.md)',
                '1. [docs/guides/reference/runbook-registry.md](../../docs/guides/reference/runbook-registry.md)',
                '',
                '## Execution Baselines',
                '',
                '- If the current checkout is the primary checkout and the task needs tracked repo changes, stop and bootstrap or reuse a linked `task/*` worktree first.',
                '- Never suggest or perform remote publication of `task/*` or `integration/*`; for remote review, use `python -m scripts.git.export_submit_branch task/<task-id> --push`, and for local closure, use `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.',
                '- Evidence required: cite concrete files or sections for decisions and refactors.',
                '- Stop when evidence conflicts or is missing; do not improvise.',
                '',
                '## Autonomy and Reporting',
                '',
                '- Store evidence under `var/evidence/<tag>/` when required.',
                '- Ensure each response includes a comprehensive Next Steps section, even if work is complete.',
                '',
                '## Coordination (Control Plane)',
                '',
                '- Control-plane coordination is the standard multi-agent workflow.',
                '',
                '## Change Boundaries',
                '',
                '- Do not add new top-level directories without SSOT approval.',
                '- Update SSOT/ADR before code when changing public APIs or architecture contracts.',
                '',
                '## Engineering Guidance',
                '',
                '- Engineering principles and decision frameworks live in [rules/guidelines.md](../guidelines.md).',
            ]
        )
        + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_accepts_valid_agent_entrypoints(tmp_path):
    _write_valid_contract_root(tmp_path)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_reports_root_canonical_surface_drift(tmp_path):
    _write_valid_contract_root(tmp_path)
    (tmp_path / 'AGENTS.md').write_text(
        '# Agent Entry Points\n\n## Canonical Surfaces\n\n- [rules/README.md](rules/README.md)\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('AGENTS.md#Canonical Surfaces targets drifted' in issue for issue in issues)


def test_collect_issues_reports_rules_root_authority_drift(tmp_path):
    _write_valid_contract_root(tmp_path)
    (tmp_path / 'rules' / 'README.md').write_text(
        '\n'.join(
            [
                '# Rules System',
                '',
                '## First Principles',
                '',
                '- Rules guide behavior.',
                '',
                '## Authority Order',
                '',
                '1. Rules: [rules/README.md](README.md)',
                '',
                '## Placement Taxonomy',
                '',
                '- Agent execution protocol.',
                '',
                '## Entry Points',
                '',
                '- Agents: start at [rules/agents/agents.md](./agents/agents.md).',
                '- Hosts/tooling: start at [AGENTS.md](../AGENTS.md).',
                '- Humans: start at [rules/guidelines.md](./guidelines.md).',
                '- Lint/CI: start at [rules/lint/README.md](./lint/README.md).',
                '',
                '## Coordination',
                '',
                '- Control-plane coordination is the standard protocol.',
                '',
                '## Change Discipline',
                '',
                '- Keep links current.',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('rules/README.md#Authority Order targets drifted' in issue for issue in issues)


def test_collect_issues_reports_root_operating_rule_marker_drift(tmp_path):
    _write_valid_contract_root(tmp_path)
    agents = tmp_path / 'AGENTS.md'
    agents.write_text(
        agents.read_text(encoding='utf-8').replace(
            '- Branch roles are part of the repo contract: `task/*` and `integration/*` stay local-only, and `submit/*` is the only developer-publishable remote branch.\n',
            '',
        ),
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('AGENTS.md missing required marker' in issue for issue in issues)


def test_collect_issues_reports_agent_baseline_marker_drift(tmp_path):
    _write_valid_contract_root(tmp_path)
    agent_guide = tmp_path / 'rules' / 'agents' / 'agents.md'
    agent_guide.write_text(
        agent_guide.read_text(encoding='utf-8').replace(
            '- Never suggest or perform remote publication of `task/*` or `integration/*`; for remote review, use `python -m scripts.git.export_submit_branch task/<task-id> --push`, and for local closure, use `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.\n',
            '',
        ),
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('rules/agents/agents.md missing required marker' in issue for issue in issues)


def test_collect_issues_accepts_wrapped_marker_text(tmp_path):
    _write_valid_contract_root(tmp_path)
    agent_guide = tmp_path / 'rules' / 'agents' / 'agents.md'
    agent_guide.write_text(
        agent_guide.read_text(encoding='utf-8').replace(
            '- Never suggest or perform remote publication of `task/*` or `integration/*`; for remote review, use `python -m scripts.git.export_submit_branch task/<task-id> --push`, and for local closure, use `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.\n',
            '- Never suggest or perform remote publication of `task/*` or `integration/*`; for remote review,\n'
            '  use `python -m scripts.git.export_submit_branch task/<task-id> --push`, and for local closure,\n'
            '  use `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.\n',
        ),
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_reports_required_reading_drift(tmp_path):
    _write_valid_contract_root(tmp_path)
    agent_guide = tmp_path / 'rules' / 'agents' / 'agents.md'
    agent_guide.write_text(
        agent_guide.read_text(encoding='utf-8').replace(
            '1. [docs/guides/reference/runbook-registry.md](../../docs/guides/reference/runbook-registry.md)\n',
            '',
        ),
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any(
        'rules/agents/agents.md#Required Reading (SSOT-first) targets drifted' in issue
        for issue in issues
    )


def test_main_emits_failure_report(monkeypatch, tmp_path):
    reports = []

    _write_valid_contract_root(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root: ['AGENTS.md missing required marker "linked `task/*` worktree"'],
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    assert reports[0][1]['level'] == 'error'
    assert reports[0][1]['report_type'] == 'check_failure'
    assert 'Agent guide contract' in reports[0][0]
    assert 'linked `task/*` worktree' in reports[0][0]


def test_main_emits_success_when_contract_is_clean(monkeypatch, tmp_path):
    messages = []

    _write_valid_contract_root(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Agent guide contract passed.']
