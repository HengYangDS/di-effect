"""Tests for Markdown lint command construction."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

import pytest

import di_effect_tooling.docs.quality.markdown.lint_runtime as lint_runtime

# ============================================================================
# Tests
# ============================================================================


def test_build_markdownlint_command_uses_tracked_npx_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: Dict[str, object] = {}

    def fake_build_npx_command(*args: object, **kwargs: object) -> List[str]:
        captured['args'] = args
        captured['kwargs'] = kwargs
        return ['/usr/bin/npx', '--yes', 'markdownlint-cli2@0.16.0']

    monkeypatch.setattr(lint_runtime, 'build_npx_command', fake_build_npx_command)

    command = lint_runtime.build_markdownlint_command(['docs/guide.md'])

    assert command[:3] == ['/usr/bin/npx', '--yes', 'markdownlint-cli2@0.16.0']
    assert '--config' in command
    assert '--cache' in command
    assert '--no-globs' in command
    assert ':docs/guide.md' in command
    assert captured['args'] == (lint_runtime.MARKDOWN_LINT_NPX_PACKAGE,)
    kwargs = captured['kwargs']
    assert isinstance(kwargs, dict)
    assert kwargs['exec_name'] == lint_runtime.MARKDOWNLINT_EXECUTABLE


def test_build_markdownlint_command_prefers_resolved_local_executable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        lint_runtime,
        'build_npx_command',
        lambda *args, **kwargs: ['/usr/local/bin/markdownlint-cli2'],
    )

    command = lint_runtime.build_markdownlint_command(['docs/guide.md'], cache=False)

    assert command[0] == '/usr/local/bin/markdownlint-cli2'
    assert '--cache' not in command


def test_build_markdownlint_command_does_not_require_npx_during_planning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        lint_runtime,
        'build_npx_command',
        lambda *args, **kwargs: ['npx', '--yes', lint_runtime.MARKDOWN_LINT_NPX_PACKAGE],
    )

    command = lint_runtime.build_markdownlint_command(['docs/guide.md'])

    assert command[:3] == ['npx', '--yes', lint_runtime.MARKDOWN_LINT_NPX_PACKAGE]
