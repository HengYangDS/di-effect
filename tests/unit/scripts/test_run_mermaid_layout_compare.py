"""Tests for scripts.run.run_mermaid_layout_compare."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from di_effect_tooling.cli.runtime import typer

from scripts.run import run_mermaid_layout_compare

# ============================================================================
# Tests
# ============================================================================


def test_write_renderer_config_sets_default_renderer(tmp_path):
    base = {
        'theme': 'base',
        'flowchart': {'nodeSpacing': 36},
    }
    output = tmp_path / 'mermaid.elk.json'
    run_mermaid_layout_compare._write_renderer_config(base, 'elk', output)  # noqa: SLF001
    payload = run_mermaid_layout_compare._load_json(output)  # noqa: SLF001
    assert payload['flowchart']['defaultRenderer'] == 'elk'
    assert payload['flowchart']['nodeSpacing'] == 36


def test_build_render_command_includes_expected_flags():
    command = run_mermaid_layout_compare._build_render_command(  # noqa: SLF001
        root_path=Path('examples'),
        output_dir=Path('var/artifacts/docs/mermaid/layout-compare/elk'),
        config_path=Path('var/artifacts/docs/mermaid/layout-compare/configs/mermaid.elk.json'),
        jobs=4,
        cache=False,
        forbid_legacy_neutral_theme=True,
        strip_default_renderer=True,
        paths=[Path('examples/README.md')],
    )
    assert '--root' in command
    assert 'examples' in command
    assert '--output-dir' in command
    assert '--mermaid-config' in command
    assert '--jobs' in command
    assert '--no-cache' in command
    assert '--forbid-legacy-neutral-theme' in command
    assert '--strip-default-renderer' in command
    assert any(item.replace('\\', '/').endswith('examples/README.md') for item in command)


def test_run_rejects_same_renderer():
    args = SimpleNamespace(
        root='examples',
        base_config='.config/lint/markdown/mermaid.json',
        output_root='var/artifacts/docs/mermaid/layout-compare',
        renderer_a='elk',
        renderer_b='elk',
        jobs=None,
        cache=None,
        forbid_legacy_neutral_theme=True,
        strip_default_renderer=True,
        paths=[],
    )
    with pytest.raises(typer.BadParameter) as excinfo:
        run_mermaid_layout_compare._run(args)  # noqa: SLF001
    assert 'must be different' in str(excinfo.value)


def test_prepare_renderer_output_cleans_stale_artifacts(tmp_path):
    output_dir = tmp_path / 'layout-compare' / 'elk'
    output_dir.mkdir(parents=True, exist_ok=True)
    stale = output_dir / 'old.svg'
    stale.write_text('<svg />\n', encoding='utf-8')
    run_mermaid_layout_compare._prepare_renderer_output(output_dir)  # noqa: SLF001
    assert output_dir.exists()
    assert not stale.exists()


def test_prepare_renderer_output_keeps_artifacts_when_clean_false(tmp_path):
    output_dir = tmp_path / 'layout-compare' / 'elk'
    output_dir.mkdir(parents=True, exist_ok=True)
    cached = output_dir / 'cached.svg'
    cached.write_text('<svg />\n', encoding='utf-8')
    run_mermaid_layout_compare._prepare_renderer_output(  # noqa: SLF001
        output_dir,
        clean=False,
    )
    assert output_dir.exists()
    assert cached.exists()


def test_should_clean_output_matches_cache_policy():
    assert run_mermaid_layout_compare._should_clean_output(False) is True  # noqa: SLF001
    assert run_mermaid_layout_compare._should_clean_output(True) is False  # noqa: SLF001
    assert run_mermaid_layout_compare._should_clean_output(None) is False  # noqa: SLF001
