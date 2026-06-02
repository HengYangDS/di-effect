"""Tests for exception-budget diff parsing."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.policy.budget.exception as module

# ============================================================================
# Tests
# ============================================================================


def test_main_invokes_cyclopts_entrypoint_with_budget_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    exit_code = module.main(
        [
            '--policy',
            'custom.toml',
            '--base',
            'origin/dev',
            '--head',
            'HEAD',
            '--allow-increase',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].policy == 'custom.toml'
    assert captured[0].base == 'origin/dev'
    assert captured[0].head == 'HEAD'
    assert captured[0].allow_increase is True


def test_parse_added_lines_reports_protected_budget_growth() -> None:
    diff = '\n'.join(
        [
            'diff --git a/.config/tooling/repo/example_allowlist.toml b/.config/tooling/repo/example_allowlist.toml',
            '--- a/.config/tooling/repo/example_allowlist.toml',
            '+++ b/.config/tooling/repo/example_allowlist.toml',
            '@@ -1,0 +1,2 @@',
            '+# comment',
            '+allowed = ["new"]',
        ]
    )

    additions = module._parse_added_lines(  # noqa: SLF001
        diff,
        protected_patterns=('.config/tooling/repo/*allowlist*.toml',),
    )

    assert additions == [('.config/tooling/repo/example_allowlist.toml', 2, 'allowed = ["new"]')]


def test_parse_added_lines_ignores_unprotected_paths() -> None:
    diff = '\n'.join(
        [
            'diff --git a/docs/example.md b/docs/example.md',
            '--- a/docs/example.md',
            '+++ b/docs/example.md',
            '@@ -1,0 +1 @@',
            '+allowed = ["new"]',
        ]
    )

    additions = module._parse_added_lines(  # noqa: SLF001
        diff,
        protected_patterns=('.config/tooling/repo/*allowlist*.toml',),
    )

    assert additions == []


def test_protected_patterns_loads_rules_table_only() -> None:
    patterns = module._protected_patterns(  # noqa: SLF001
        {
            'meta': {'protected_path_patterns': ['ignored']},
            'rules': {'protected_path_patterns': ['rules/*.json', 'rules/*.json']},
        }
    )

    assert patterns == ('rules/*.json',)


def test_git_pathspec_args_scope_patterns_to_repo_root() -> None:
    args = module._git_pathspec_args(  # noqa: SLF001
        ('/.config/tooling/repo/**/*allow*.toml', 'rules/lint/baselines/*.json')
    )

    assert args == (
        '--',
        ':(top,glob).config/tooling/repo/**/*allow*.toml',
        ':(top,glob)rules/lint/baselines/*.json',
    )


def test_collect_budget_file_lines_reports_budget_lines(tmp_path: Path) -> None:
    baseline = tmp_path / 'rules' / 'lint' / 'baselines' / 'new.json'
    baseline.parent.mkdir(parents=True)
    baseline.write_text('{\n  "diagnostics": []\n}\n', encoding='utf-8')

    additions = module._collect_budget_file_lines(  # noqa: SLF001
        tmp_path,
        'rules/lint/baselines/new.json',
    )

    assert additions == [
        ('rules/lint/baselines/new.json', 1, '{'),
        ('rules/lint/baselines/new.json', 2, '"diagnostics": []'),
        ('rules/lint/baselines/new.json', 3, '}'),
    ]
