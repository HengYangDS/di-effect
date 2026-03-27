"""Tests for scripts.docs.generate_ssot_views."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from typer.testing import CliRunner

from scripts.docs import generate_ssot_views

# ============================================================================
# Tests
# ============================================================================


def test_render_registry_md_uses_current_governance_links():
    content = generate_ssot_views._render_registry_md(  # noqa: SLF001
        documents=[],
        domains=[{'code': 'ROOT', 'name': 'Root', 'prefixes': ['']}],
    )

    assert '[`docs/_meta/registry.toml`](../_meta/registry.toml)' in content
    assert '[`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml)' in content
    assert '[`docs/_meta/redirects.toml`](../_meta/redirects.toml)' in content
    assert 'docs/ssot' not in content


def test_run_formats_generated_registry_markdown(tmp_path: Path, monkeypatch):
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    meta_dir.mkdir(parents=True, exist_ok=True)
    (docs_root / 'README.md').write_text('# Docs\n', encoding='utf-8')
    (meta_dir / 'taxonomy.toml').write_text(
        '[[domains]]\ncode = "ROOT"\nname = "Root"\nprefixes = [""]\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        generate_ssot_views,
        'format_markdown',
        lambda _path, content, *, config_dir=None: content + '\n<!-- formatted -->\n',
    )
    monkeypatch.setattr(generate_ssot_views, 'resolve_mdformat_config_dir', lambda _root: None)

    code = generate_ssot_views._run(  # noqa: SLF001
        SimpleNamespace(
            ssot_root='docs',
            taxonomy='docs/_meta/taxonomy.toml',
            registry='docs/_meta/registry.toml',
            registry_md='docs/operations/registry-guide.md',
            source='filesystem',
            prune=True,
            check=False,
        )
    )

    assert code == 0
    content = (docs_root / 'operations' / 'registry-guide.md').read_text(encoding='utf-8')
    assert content.endswith('\n<!-- formatted -->\n')


def test_cli_defaults_to_filesystem_source(monkeypatch):
    captured = {}

    def _fake_run(args):
        captured['source'] = args.source
        return 0

    monkeypatch.setattr(generate_ssot_views, '_run', _fake_run)
    monkeypatch.setattr(generate_ssot_views, 'apply_cli_options', lambda *args, **kwargs: None)

    result = CliRunner().invoke(generate_ssot_views.app, [])

    assert result.exit_code == 0
    assert captured['source'] == 'filesystem'
