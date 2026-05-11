"""Tests for changed-scope guidance issue collection helpers."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.scope.guidance as module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _configure_state(
    monkeypatch: pytest.MonkeyPatch,  # noqa: ANN001
    *,
    targets: object,
    ignore_blocks: object,
    patterns: object,
) -> None:
    monkeypatch.setattr(
        module,
        '_load_module_state',
        lambda: TestNamespace(
            check_hint='demo hint',
            targets=tuple(targets),
            ignore_blocks=tuple(ignore_blocks),
            patterns=tuple(patterns),
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_bare_policy_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(tmp_path / 'docs' / 'guide.md', 'di-effect policy run --mode fast\n')
    _configure_state(
        monkeypatch,
        targets=('docs/**/*.md',),
        ignore_blocks=(),
        patterns=(
            (
                'policy changed-scope guidance without explicit scope',
                re.compile(r'di-effect\s+policy\s+run\s+--mode\s+fast'),
            ),
        ),
    )

    result = module.collect_changed_scope_guidance_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == (
        'docs/guide.md:1 publishes bare changed-scope guidance '
        '`policy changed-scope guidance without explicit scope`',
    )


def test_collect_issues_skips_inventory_block(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / 'docs' / 'runbook.md',
        '\n'.join(
            (
                '<!-- CLI-INVENTORY:START -->',
                '| `di-effect test changed` | run tests |',
                '<!-- CLI-INVENTORY:END -->',
            )
        )
        + '\n',
    )
    _configure_state(
        monkeypatch,
        targets=('docs/**/*.md',),
        ignore_blocks=(('<!-- CLI-INVENTORY:START -->', '<!-- CLI-INVENTORY:END -->'),),
        patterns=(
            (
                'changed-tests guidance without explicit scope',
                re.compile(r'di-effect\s+test\s+changed'),
            ),
        ),
    )

    result = module.collect_changed_scope_guidance_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == ()


def test_collect_issues_filters_changed_scope_to_governed_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(tmp_path / 'docs' / 'guide.md', 'di-effect test changed --fast\n')
    write_text_fixture(tmp_path / 'notes.txt', 'di-effect test changed --fast\n')
    _configure_state(
        monkeypatch,
        targets=('docs/**/*.md',),
        ignore_blocks=(),
        patterns=(
            (
                'changed-tests guidance without explicit scope',
                re.compile(r'di-effect\s+test\s+changed'),
            ),
        ),
    )
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *args, **kwargs: ['docs/guide.md', 'notes.txt'],
    )

    result = module.collect_changed_scope_guidance_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=True,
        base='origin/main',
        head='HEAD',
    )

    assert result.scope_paths == (tmp_path / 'docs' / 'guide.md',)
    assert result.issues == (
        'docs/guide.md:1 publishes bare changed-scope guidance '
        '`changed-tests guidance without explicit scope`',
    )


def test_collect_issues_scans_package_cli_surfaces(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo_pkg' / 'cli' / 'run.py',
        '"""Run via di-effect test changed."""\n',
    )
    _configure_state(
        monkeypatch,
        targets=('packages/*/src/**/cli/*.py',),
        ignore_blocks=(),
        patterns=(
            (
                'changed-tests guidance without explicit scope',
                re.compile(r'di-effect\s+test\s+changed'),
            ),
        ),
    )

    result = module.collect_changed_scope_guidance_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.scope_paths == (
        tmp_path / 'packages' / 'demo' / 'src' / 'demo_pkg' / 'cli' / 'run.py',
    )
    assert result.issues == (
        'packages/demo/src/demo_pkg/cli/run.py:1 publishes bare changed-scope guidance '
        '`changed-tests guidance without explicit scope`',
    )


def test_default_patterns_flag_policy_fast_alias(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(tmp_path / 'docs' / 'guide.md', 'di-effect policy run --fast\n')
    _configure_state(
        monkeypatch,
        targets=('docs/**/*.md',),
        ignore_blocks=(),
        patterns=module._load_module_state().patterns,
    )

    result = module.collect_changed_scope_guidance_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == (
        'docs/guide.md:1 publishes bare changed-scope guidance '
        '`policy changed-scope guidance without explicit scope`',
    )


def test_default_patterns_allow_explicit_head_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(tmp_path / 'docs' / 'guide.md', 'di-effect test changed --head HEAD~1\n')
    _configure_state(
        monkeypatch,
        targets=('docs/**/*.md',),
        ignore_blocks=(),
        patterns=module._load_module_state().patterns,
    )

    result = module.collect_changed_scope_guidance_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == ()


def test_default_patterns_flag_bare_materialize_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / 'docs' / 'guide.md',
        'di-effect repo changed-scope materialize-governance-facts\n',
    )
    _configure_state(
        monkeypatch,
        targets=('docs/**/*.md',),
        ignore_blocks=(),
        patterns=module._load_module_state().patterns,
    )

    result = module.collect_changed_scope_guidance_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == (
        'docs/guide.md:1 publishes bare changed-scope guidance '
        '`governance-facts materialization guidance without explicit scope`',
    )
