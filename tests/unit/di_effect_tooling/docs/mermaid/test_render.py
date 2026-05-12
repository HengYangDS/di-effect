"""Tests for ``di_effect_tooling.docs.mermaid.render``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.mermaid.render as mermaid_render
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app

# ============================================================================
# Tests
# ============================================================================


def test_build_mermaid_render_command_includes_optional_flags() -> None:
    command = mermaid_render.build_mermaid_render_command(
        root='docs',
        jobs=4,
        cache=False,
        mermaid_config='.config/lint/markdown/mermaid.json',
        forbid_inline_neutral_theme=True,
        strip_default_renderer=True,
        paths=[Path('docs/README.md')],
    )

    assert '--root' in command
    assert 'docs' in command
    assert '--jobs' in command
    assert '4' in command
    assert '--no-cache' in command
    assert '--mermaid-config' in command
    assert '.config/lint/markdown/mermaid.json' in command
    assert '--forbid-inline-neutral-theme' in command
    assert '--strip-default-renderer' in command
    assert any(item.replace('\\', '/').endswith('docs/README.md') for item in command)


def test_run_mermaid_render_executes_checker_in_repo_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    args = TestNamespace(
        root='docs',
        jobs=2,
        cache=True,
        mermaid_config='.config/lint/markdown/mermaid.json',
        forbid_inline_neutral_theme=True,
        strip_default_renderer=True,
        paths=[Path('docs/README.md')],
    )

    monkeypatch.setattr(
        mermaid_render,
        'run_labeled_command',
        lambda label, command, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': command,
                    'cwd': cwd,
                }
            )
            or 0
        ),
    )

    exit_code = mermaid_render.run_mermaid_render(args, root=tmp_path)

    assert exit_code == 0
    assert captured['label'] == 'Running Mermaid render checks'
    assert captured['cwd'] == tmp_path
    assert '--cache' in captured['command']
    assert '--forbid-inline-neutral-theme' in captured['command']
    assert '--strip-default-renderer' in captured['command']
    assert any(item.replace('\\', '/').endswith('docs/README.md') for item in captured['command'])


def test_run_command_passes_repo_root_runner_kwargs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}

    monkeypatch.setattr(
        mermaid_render,
        'run_local_prepared_command',
        lambda command_locals, **kwargs: (
            calls.update(
                {
                    'command_locals': dict(command_locals),
                    'kwargs': dict(kwargs),
                }
            )
            or 17
        ),
    )
    monkeypatch.setattr(mermaid_render, 'repo_root', lambda: tmp_path)

    code = mermaid_render.run_command(
        ctx=TestNamespace(args=[]),
        root='docs',
        jobs=4,
        cache=True,
        mermaid_config='.config/lint/markdown/mermaid.json',
        forbid_inline_neutral_theme=True,
        strip_default_renderer=True,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        paths=[Path('docs/README.md')],
    )

    assert code == 17
    assert calls['kwargs']['runner'] is mermaid_render.run_mermaid_render
    assert calls['kwargs']['runner_kwargs'] == {'root': tmp_path}


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, mermaid_render)


def test_cli_help_renders_without_typer_context_errors() -> None:
    result = invoke_with_stable_terminal(CliRunner(), mermaid_render.app, ['run', '--help'])

    assert result.exit_code == 0
    assert result.exception is None
    output = unwrapped_plain_output(result.output)
    assert 'Usage:' in output
    assert '--mermaid-config' in output
