"""Tests for the JSON-rendering CLI declaration."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.policy.checks.cli.rendering.json as module
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import (
    collect_json_rendering_check_result,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Tests
# ============================================================================


def test_json_rendering_cli_declares_cyclopts_app_contract() -> None:
    """The CLI surface exposes the JSON-rendering check as a Cyclopts leaf."""
    assert (
        build_command_plane_tool_text('repo.check.quality.json-rendering') == module.PUBLIC_COMMAND
    )
    assert module.app is not None
    assert callable(module.main)


def test_json_rendering_cli_reuses_scoped_check_lifecycle() -> None:
    """The Cyclopts leaf delegates scoped result lifecycle to the canonical owner."""
    assert isinstance(module._SCOPED_CHECK, ScopedIssueCheck)  # noqa: SLF001
    assert module._SCOPED_CHECK.title == CHECK_TITLE  # noqa: SLF001
    assert module._SCOPED_CHECK.hint == CHECK_HINT  # noqa: SLF001
    assert module._SCOPED_CHECK.collect_result is collect_json_rendering_check_result  # noqa: SLF001
    assert module._SCOPED_CHECK.cache_provider is module._cache_for_args  # noqa: SLF001


def test_json_rendering_run_preserves_scoped_collector_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The runtime boundary passes prepared Cyclopts args to the scoped lifecycle."""
    calls: dict[str, object] = {}

    class FakeScopedCheck:
        def run(self, args: object) -> int:
            calls['args'] = args
            return 17

    monkeypatch.setattr(module, '_SCOPED_CHECK', FakeScopedCheck())
    args = SimpleNamespace(
        paths=('packages/demo.py',),
        changed_only=True,
        base='origin/dev',
        head='HEAD',
    )

    exit_code = module.run(args)

    assert exit_code == 17
    assert calls['args'] is args


def test_json_rendering_cyclopts_main_passes_changed_scope_args(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The public Cyclopts entrypoint preserves changed-scope scoped-check args."""
    calls: dict[str, object] = {}

    class FakeScopedCheck:
        def run(self, args: object) -> int:
            calls['paths'] = tuple(args.paths)
            calls['changed_only'] = args.changed_only
            calls['base'] = args.base
            calls['head'] = args.head
            return 0

    monkeypatch.setattr(module, '_SCOPED_CHECK', FakeScopedCheck())

    assert (
        module.main(['--changed-only', '--base', 'origin/main', '--head', 'HEAD', 'demo.py']) == 0
    )
    assert calls == {
        'paths': ('demo.py',),
        'changed_only': True,
        'base': 'origin/main',
        'head': 'HEAD',
    }
