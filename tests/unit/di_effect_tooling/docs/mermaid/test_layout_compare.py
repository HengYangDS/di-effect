"""Tests for ``di_effect_tooling.docs.mermaid.layout_compare``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.mermaid.layout_compare as mermaid_layout_compare
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests._namespace import TestNamespace
from tests._tooling_command_kernel_support import assert_main_delegates_to_run_app
from tests._tooling_reporting_support import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_write_renderer_config_sets_default_renderer(tmp_path: Path) -> None:
    base = {
        'theme': 'base',
        'flowchart': {'nodeSpacing': 36},
    }
    output = tmp_path / 'mermaid.elk.json'

    mermaid_layout_compare._write_renderer_config(base, 'elk', output)  # noqa: SLF001
    payload = mermaid_layout_compare._load_json(output)  # noqa: SLF001

    assert payload['flowchart']['defaultRenderer'] == 'elk'
    assert payload['flowchart']['nodeSpacing'] == 36


def test_build_render_command_includes_expected_flags() -> None:
    command = mermaid_layout_compare._build_render_command(  # noqa: SLF001
        root_path=Path('examples'),
        output_dir=Path('var/artifacts/docs/mermaid/layout-compare/elk'),
        config_path=Path('var/artifacts/docs/mermaid/layout-compare/configs/mermaid.elk.json'),
        jobs=4,
        cache=False,
        forbid_inline_neutral_theme=True,
        strip_default_renderer=True,
        paths=[Path('examples/README.md')],
    )

    assert '--root' in command
    assert 'examples' in command
    assert '--output-dir' in command
    assert '--mermaid-config' in command
    assert '--jobs' in command
    assert '--no-cache' in command
    assert '--forbid-inline-neutral-theme' in command
    assert '--strip-default-renderer' in command
    assert any(item.replace('\\', '/').endswith('examples/README.md') for item in command)


def test_run_mermaid_layout_compare_rejects_same_renderer(tmp_path: Path) -> None:
    args = TestNamespace(
        root='examples',
        base_config='.config/lint/markdown/mermaid.json',
        output_root='var/artifacts/docs/mermaid/layout-compare',
        renderer_a='elk',
        renderer_b='elk',
        jobs=None,
        cache=None,
        forbid_inline_neutral_theme=True,
        strip_default_renderer=True,
        paths=[],
    )

    with pytest.raises(typer.BadParameter) as excinfo:
        mermaid_layout_compare.run_mermaid_layout_compare(
            args, root=tmp_path, emit=lambda _msg: None
        )

    assert 'must be different' in str(excinfo.value)


def test_prepare_renderer_output_cleans_stale_artifacts(tmp_path: Path) -> None:
    output_dir = tmp_path / 'layout-compare' / 'elk'
    output_dir.mkdir(parents=True, exist_ok=True)
    stale = output_dir / 'old.svg'
    stale.write_text('<svg />\n', encoding='utf-8')

    mermaid_layout_compare._prepare_renderer_output(output_dir)  # noqa: SLF001

    assert output_dir.exists()
    assert not stale.exists()


def test_prepare_renderer_output_keeps_artifacts_when_clean_false(tmp_path: Path) -> None:
    output_dir = tmp_path / 'layout-compare' / 'elk'
    output_dir.mkdir(parents=True, exist_ok=True)
    cached = output_dir / 'cached.svg'
    cached.write_text('<svg />\n', encoding='utf-8')

    mermaid_layout_compare._prepare_renderer_output(  # noqa: SLF001
        output_dir,
        clean=False,
    )

    assert output_dir.exists()
    assert cached.exists()


def test_should_clean_output_matches_cache_policy() -> None:
    assert mermaid_layout_compare._should_clean_output(False) is True  # noqa: SLF001
    assert mermaid_layout_compare._should_clean_output(True) is False  # noqa: SLF001
    assert mermaid_layout_compare._should_clean_output(None) is False  # noqa: SLF001


def test_run_mermaid_layout_compare_executes_both_renderers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config_path = tmp_path / '.config' / 'lint' / 'markdown' / 'mermaid.json'
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('{"theme": "base", "flowchart": {"nodeSpacing": 36}}', encoding='utf-8')
    messages, emit = capture_message_sink()
    commands = []
    args = TestNamespace(
        root='examples',
        base_config='.config/lint/markdown/mermaid.json',
        output_root='var/artifacts/docs/mermaid/layout-compare',
        renderer_a='dagre',
        renderer_b='elk',
        jobs=3,
        cache=False,
        forbid_inline_neutral_theme=True,
        strip_default_renderer=True,
        paths=[Path('examples/README.md')],
    )

    monkeypatch.setattr(
        mermaid_layout_compare,
        'run_labeled_command',
        lambda label, command, cwd: (
            commands.append(
                {
                    'label': label,
                    'command': command,
                    'cwd': cwd,
                }
            )
            or 0
        ),
    )

    exit_code = mermaid_layout_compare.run_mermaid_layout_compare(
        args,
        root=tmp_path,
        emit=emit,
    )

    output_root = tmp_path / 'var' / 'artifacts' / 'docs' / 'mermaid' / 'layout-compare'

    assert exit_code == 0
    assert [item['label'] for item in commands] == [
        'Compare Mermaid layout (dagre)',
        'Compare Mermaid layout (elk)',
    ]
    assert all(item['cwd'] == tmp_path for item in commands)
    assert (output_root / 'configs' / 'mermaid.dagre.json').is_file()
    assert (output_root / 'configs' / 'mermaid.elk.json').is_file()
    assert (output_root / 'dagre').is_dir()
    assert (output_root / 'elk').is_dir()
    assert messages == [
        f'Layout comparison artifacts written to: {output_root}',
        'Renderer dagre: {}'.format(output_root / 'dagre'),
        'Renderer elk: {}'.format(output_root / 'elk'),
    ]


def test_run_command_passes_repo_root_and_emit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}

    monkeypatch.setattr(
        mermaid_layout_compare,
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
    monkeypatch.setattr(mermaid_layout_compare, 'repo_root', lambda: tmp_path)

    code = mermaid_layout_compare.run_command(
        ctx=TestNamespace(args=[]),
        root='examples',
        base_config='.config/lint/markdown/mermaid.json',
        output_root='var/artifacts/docs/mermaid/layout-compare',
        renderer_a='dagre',
        renderer_b='elk',
        jobs=4,
        cache=False,
        forbid_inline_neutral_theme=True,
        strip_default_renderer=True,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        paths=[Path('examples/README.md')],
    )

    assert code == 17
    assert calls['kwargs']['runner'] is mermaid_layout_compare.run_mermaid_layout_compare
    assert calls['kwargs']['runner_kwargs'] == {
        'root': tmp_path,
        'emit': mermaid_layout_compare.emit_line,
    }


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, mermaid_layout_compare)


def test_cli_help_renders_without_typer_context_errors() -> None:
    result = invoke_with_stable_terminal(CliRunner(), mermaid_layout_compare.app, ['run', '--help'])

    assert result.exit_code == 0
    assert result.exception is None
    output = unwrapped_plain_output(result.output)
    assert 'Usage:' in output
    assert '--renderer-a' in output


def test_custom_signature_omits_context_for_typer_compatibility() -> None:
    signature = mermaid_layout_compare.run_command.__signature__  # type: ignore[attr-defined]

    assert 'ctx' not in signature.parameters
