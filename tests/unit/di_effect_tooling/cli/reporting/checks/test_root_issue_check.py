"""Tests for the repo-root issue-check entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

import pytest

import di_effect_tooling.cli.reporting.checks.command_lifecycle as lifecycle_module
import di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope as changed_lifecycle_module
import di_effect_tooling.cli.reporting.checks.root_issue_check as module
from tests._tooling_output_capture import capture_issue_check_calls

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

# ============================================================================
# Private Helpers
# ============================================================================


def _run_declared_check(title: str, **kwargs: object) -> int:
    argv = cast('Sequence[str]', kwargs.pop('argv', []))
    return module.RootIssueCheck(title, **kwargs).run(argv)


# ============================================================================
# Tests
# ============================================================================


def test_root_issue_check_emits_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Successful checks should emit the standard success contract."""
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = _run_declared_check(
        'Repo layout',
        collect_issues=lambda _root: [],
        resolve_root=lambda: tmp_path,
        success_detail='clean tree',
        argv=[],
    )

    assert exit_code == 0
    assert len(calls) == 1
    title, subject, kwargs = calls[0]
    assert title == 'Repo layout'
    assert subject == tmp_path
    assert kwargs['success_detail'] == 'clean tree'


def test_root_issue_check_callable_uses_command_name_as_usage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """RootIssueCheck declarations are callable command-plane entrypoints."""
    usages = []
    monkeypatch.setattr(
        lifecycle_module,
        'emit_check_usage',
        lambda title, *, usage, description=None: usages.append((title, usage, description)),
    )
    check = module.RootIssueCheck(
        'Repo layout',
        collect_issues=lambda _root: [],
        resolve_root=lambda: tmp_path,
        description='check repo layout',
    )

    assert check(['--help'], command_name='di-effect repo check layout repo-root') == 0
    assert usages == [('Repo layout', 'di-effect repo check layout repo-root', 'check repo layout')]


def test_root_issue_check_callable_preserves_declared_usage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Explicit check usage keeps option details under command-plane delegation."""
    usages = []
    monkeypatch.setattr(
        lifecycle_module,
        'emit_check_usage',
        lambda title, *, usage, description=None: usages.append((title, usage, description)),
    )
    check = module.RootIssueCheck(
        'Repo layout',
        collect_issues=lambda _root: [],
        resolve_root=lambda: tmp_path,
        usage='di-effect repo check layout repo-root [--log-json]',
        description='check repo layout',
    )

    assert check(['--help'], command_name='di-effect repo check layout repo-root') == 0
    assert usages == [
        (
            'Repo layout',
            'di-effect repo check layout repo-root [--log-json]',
            'check repo layout',
        )
    ]


def test_root_issue_check_is_directly_command_plane_callable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Command-plane callables can bind the declaration directly without a local wrapper."""
    calls = capture_issue_check_calls(monkeypatch, module)
    check = module.RootIssueCheck(
        'Repo layout',
        collect_issues=lambda _root: [],
        resolve_root=lambda: tmp_path,
    )

    assert check([], command_name='di-effect repo check layout repo-root') == 0
    assert calls[0][0] == 'Repo layout'


def test_scoped_issue_check_callable_uses_command_name_as_usage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """ScopedIssueCheck declarations are callable command-plane entrypoints."""
    usages = []
    monkeypatch.setattr(
        changed_lifecycle_module,
        'emit_check_usage',
        lambda title, *, usage, description: usages.append((title, usage, description)),
    )
    check = module.ScopedIssueCheck(
        'Command literals',
        collect_result=lambda *_args, **_kwargs: object(),
        resolve_root=lambda: tmp_path,
        description='check command literals',
    )

    assert check(['--help'], command_name='di-effect repo check policy command-literals') == 0
    assert usages == [
        (
            'Command literals',
            'di-effect repo check policy command-literals',
            'check command literals',
        )
    ]


def test_root_issue_check_supports_issue_derived_hint(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Dynamic hints can depend on the final visible issue messages."""
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = _run_declared_check(
        'Repo layout',
        collect_issues=lambda _root: ['var/rogue'],
        hint_from_issues=lambda _root, issues: 'remove {}'.format(', '.join(issues)),
        resolve_root=lambda: tmp_path,
        argv=[],
    )

    assert exit_code == 1
    _, subject, kwargs = calls[0]
    hint_provider = cast('Callable[[object, Sequence[str]], str]', kwargs['hint_provider'])
    assert hint_provider(subject, ('var/rogue',)) == 'remove var/rogue'


def test_root_issue_check_skips_before_scanning(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Skip predicates express absent optional surfaces without local control-flow shells."""
    skips = []
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda title, *, reason: skips.append((title, reason)),
    )

    exit_code = _run_declared_check(
        'Repo layout',
        collect_issues=lambda _root: (_ for _ in ()).throw(AssertionError('should not scan')),
        resolve_root=lambda: tmp_path,
        skip_when=lambda _root: True,
        skip_reason='repo surface is absent',
        argv=[],
    )

    assert exit_code == 0
    assert skips == [('Repo layout', 'repo surface is absent')]


def test_root_issue_check_allows_positional_args_when_enabled(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Scoped check CLIs may opt into positional target arguments."""
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = _run_declared_check(
        'Repo layout',
        collect_issues=lambda _root: [],
        resolve_root=lambda: tmp_path,
        argv=['README.md'],
        allow_positional_args=True,
    )

    assert exit_code == 0
    assert len(calls) == 1
    assert calls[0][0] == 'Repo layout'
    assert calls[0][2]['success_detail'] is None


def test_root_issue_check_expands_targets_file_for_positional_collectors(tmp_path: Path) -> None:
    """Target-file scope is part of the shared positional check lifecycle."""
    targets_file = tmp_path / 'var/cache/policy/scoped_targets/root.txt'
    scoped_path = tmp_path / 'packages/scoped.py'
    scoped_path.parent.mkdir(parents=True)
    scoped_path.write_text('VALUE = 1\n', encoding='utf-8')
    targets_file.parent.mkdir(parents=True)
    targets_file.write_text('packages/scoped.py\n', encoding='utf-8')
    calls = []
    check = module.RootIssueCheck(
        'Repo layout',
        collect_issues_with_args=lambda _root, paths: calls.append(tuple(paths)) or [],
        resolve_root=lambda: tmp_path,
        allow_positional_args=True,
    )

    assert check.run(['--targets-file', targets_file.as_posix()]) == 0
    assert calls == [('packages/scoped.py',)]


def test_root_issue_check_rejects_options_even_when_positional_args_are_enabled(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Scoped check CLIs still reject unsupported options."""
    errors = []
    monkeypatch.setattr(
        lifecycle_module, 'emit_check_error', lambda title, reason: errors.append((title, reason))
    )

    exit_code = _run_declared_check(
        'Repo layout',
        collect_issues=lambda _root: [],
        resolve_root=lambda: tmp_path,
        argv=['--bogus'],
        allow_positional_args=True,
    )

    assert exit_code == 2
    assert errors == [('Repo layout', 'unsupported option(s): --bogus')]


def test_run_no_arg_check_cli_delegates_when_args_are_clean() -> None:
    """No-arg command surfaces should not hand-roll help/error shells."""
    calls = []

    exit_code = lifecycle_module.run_no_arg_check_cli(
        'Repo layout',
        [],
        usage='repo layout',
        description='check layout',
        run_check=lambda: calls.append('ran') or 0,
    )

    assert exit_code == 0
    assert calls == ['ran']


def test_run_positional_check_cli_delegates_clean_positionals() -> None:
    """Path-scoped no-option checks should share the same lifecycle owner."""
    calls = []

    exit_code = lifecycle_module.run_positional_check_cli(
        'Temporal runtime governance',
        ['tools/autonomy'],
        usage='repo check runtime temporal governance [PATH ...]',
        description='check temporal runtime governance',
        run_check=lambda paths: calls.append(paths) or 0,
    )

    assert exit_code == 0
    assert calls == [('tools/autonomy',)]


def test_run_positional_check_cli_expands_targets_file(tmp_path: Path) -> None:
    targets_file = tmp_path / 'var/cache/policy/scoped_targets/positional.txt'
    scoped_path = tmp_path / 'tools/autonomy/runtime.py'
    scoped_path.parent.mkdir(parents=True)
    scoped_path.write_text('VALUE = 1\n', encoding='utf-8')
    targets_file.parent.mkdir(parents=True)
    targets_file.write_text('tools/autonomy/runtime.py\n', encoding='utf-8')
    calls = []

    exit_code = lifecycle_module.run_positional_check_cli(
        'Temporal runtime governance',
        ['--targets-file', targets_file.as_posix()],
        usage='repo check runtime temporal governance [PATH ...]',
        description='check temporal runtime governance',
        run_check=lambda paths: calls.append(paths) or 0,
    )

    assert exit_code == 0
    assert calls == [('tools/autonomy/runtime.py',)]


def test_run_changed_scope_check_cli_expands_targets_file(tmp_path: Path) -> None:
    targets_file = tmp_path / 'var/cache/policy/scoped_targets/changed.txt'
    scoped_path = tmp_path / 'packages/demo/src/demo/__init__.py'
    scoped_path.parent.mkdir(parents=True)
    scoped_path.write_text('VALUE = 1\n', encoding='utf-8')
    targets_file.parent.mkdir(parents=True)
    targets_file.write_text('packages/demo/src/demo/__init__.py\n', encoding='utf-8')
    calls = []

    exit_code = changed_lifecycle_module.run_changed_scope_check_cli(
        'Module dependency contracts',
        ['--changed-only', '--targets-file', targets_file.as_posix()],
        usage='repo check dependencies module-contracts',
        description='check module dependency contracts',
        run_check=lambda args: calls.append(tuple(args.paths)) or 0,
    )

    assert exit_code == 0
    assert calls == [('packages/demo/src/demo/__init__.py',)]


def test_run_parsed_check_cli_handles_custom_help_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """Parsed command surfaces can share help emission without local branching."""
    usages = []
    monkeypatch.setattr(
        lifecycle_module,
        'emit_check_usage',
        lambda title, *, usage, description: usages.append((title, usage, description)),
    )

    exit_code = lifecycle_module.run_parsed_check_cli(
        'MCP render contract',
        ['help'],
        usage='di-effect repo check mcp render',
        description='render mcp payloads',
        parse_args=lambda _tokens: {'unused': True},
        run_check=lambda _parsed: 1,
        help_tokens=('-h', '--help', 'help'),
    )

    assert exit_code == 0
    assert usages == [
        ('MCP render contract', 'di-effect repo check mcp render', 'render mcp payloads')
    ]


def test_parse_flag_check_args_returns_runtime_namespace() -> None:
    parsed = lifecycle_module.parse_flag_check_args(['--repair'], flag='--repair', attr='repair')

    assert parsed.repair is True


def test_parse_flag_check_args_rejects_unknown_tokens() -> None:
    parsed = lifecycle_module.parse_flag_check_args(['--fast'], flag='--repair', attr='repair')

    assert parsed == 'unsupported argument(s): --fast'
