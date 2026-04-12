"""Tests for scripts.checks.check_mermaid_render."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_mermaid_render

# ============================================================================
# Tests
# ============================================================================


def test_has_legacy_neutral_theme_detects_neutral_inline_init():
    block = '%%{init: {"theme": "neutral"}}%%\nflowchart LR\nA --> B'
    assert check_mermaid_render._has_legacy_neutral_theme(block) is True  # noqa: SLF001


def test_has_legacy_neutral_theme_ignores_base_inline_init():
    block = '%%{init: {"theme": "base"}}%%\nflowchart LR\nA --> B'
    assert check_mermaid_render._has_legacy_neutral_theme(block) is False  # noqa: SLF001


def test_strip_inline_default_renderer_removes_override_only():
    block = (
        '%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre"}, "theme": "base"}}%%\n'
        'flowchart LR\n'
        'A --> B'
    )
    stripped = check_mermaid_render._strip_inline_default_renderer(block)  # noqa: SLF001
    assert '"defaultRenderer"' not in stripped
    assert '"curve"' in stripped
    assert '"theme"' in stripped


def test_strip_inline_default_renderer_removes_empty_init_line():
    block = '%%{init: {"flowchart": {"defaultRenderer": "elk"}}}%%\nflowchart LR\nA --> B'
    stripped = check_mermaid_render._strip_inline_default_renderer(block)  # noqa: SLF001
    assert stripped.startswith('flowchart LR')


def test_read_artifact_index_returns_empty_for_invalid_payload(tmp_path):
    index_path = tmp_path / '.artifact_index.json'
    index_path.write_text('[]\n', encoding='utf-8')
    payload = check_mermaid_render._read_artifact_index(index_path)  # noqa: SLF001
    assert payload == {}


def test_write_and_read_artifact_index_roundtrip(tmp_path):
    index_path = tmp_path / '.artifact_index.json'
    expected = {
        'a_01_aaaaaaaaaaaa.svg': 'docs/a.md',
        'b_01_bbbbbbbbbbbb.svg': 'examples/b.md',
    }
    check_mermaid_render._write_artifact_index(index_path, expected)  # noqa: SLF001
    actual = check_mermaid_render._read_artifact_index(index_path)  # noqa: SLF001
    assert actual == expected
    on_disk = json.loads(index_path.read_text(encoding='utf-8'))
    assert on_disk == expected


def test_prune_stale_scope_artifacts_only_prunes_current_scope(tmp_path):
    output_dir = tmp_path / 'artifacts'
    output_dir.mkdir(parents=True, exist_ok=True)

    keep_svg = 'a_01_111111111111.svg'
    stale_svg = 'a_02_222222222222.svg'
    other_scope_svg = 'b_01_333333333333.svg'
    for name in (keep_svg, stale_svg, other_scope_svg):
        stem = Path(name).stem
        for ext in ('.svg', '.mmd', '.sha256'):
            (output_dir / f'{stem}{ext}').write_text('x\n', encoding='utf-8')

    artifact_index = {
        keep_svg: 'docs/a.md',
        stale_svg: 'docs/a.md',
        other_scope_svg: 'docs/b.md',
    }
    pruned = check_mermaid_render._prune_stale_scope_artifacts(  # noqa: SLF001
        output_dir=output_dir,
        artifact_index=artifact_index,
        scope_sources={'docs/a.md'},
        expected_svg_names={keep_svg},
    )

    assert pruned == 1
    assert keep_svg in artifact_index
    assert stale_svg not in artifact_index
    assert other_scope_svg in artifact_index
    keep_stem = Path(keep_svg).stem
    stale_stem = Path(stale_svg).stem
    other_stem = Path(other_scope_svg).stem
    assert (output_dir / f'{keep_stem}.svg').exists()
    assert not (output_dir / f'{stale_stem}.svg').exists()
    assert (output_dir / f'{other_stem}.svg').exists()


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / 'mermaid.json'
    config_path.write_text('{}\n', encoding='utf-8')
    output_dir = tmp_path / 'artifacts'

    monkeypatch.setattr(check_mermaid_render, '_expand_paths', lambda paths, repo: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_mermaid_render._run(  # noqa: SLF001
        SimpleNamespace(
            paths=[Path('docs')],
            strip_default_renderer=False,
            forbid_legacy_neutral_theme=False,
            cache=True,
            jobs=0,
        ),
        tmp_path,
        tmp_path / 'docs',
        config_path,
        output_dir,
    )

    assert exit_code == 0
    assert messages == ['Mermaid render skipped: no Markdown files to scan.']


def test_run_emits_failure_report_for_legacy_theme_violations(monkeypatch, tmp_path: Path):
    reports = []
    config_path = tmp_path / 'mermaid.json'
    docs_dir = tmp_path / 'docs'
    doc_path = docs_dir / 'guide.md'
    output_dir = tmp_path / 'artifacts'
    config_path.write_text('{}\n', encoding='utf-8')
    docs_dir.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.setattr(check_mermaid_render, '_expand_paths', lambda paths, repo: [doc_path])
    monkeypatch.setattr(
        check_mermaid_render,
        '_extract_blocks',
        lambda _path: [(6, '%%{init: {"theme": "neutral"}}%%\nflowchart LR\nA --> B')],
    )
    monkeypatch.setattr(check_mermaid_render, '_render_block', lambda *args, **kwargs: 0)
    monkeypatch.setattr(check_mermaid_render, '_select_command', lambda _repo: ['mmdc'])
    monkeypatch.setattr(
        check_mermaid_render,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_mermaid_render._run(  # noqa: SLF001
        SimpleNamespace(
            paths=[Path('docs')],
            strip_default_renderer=False,
            forbid_legacy_neutral_theme=True,
            cache=True,
            jobs=0,
        ),
        tmp_path,
        docs_dir,
        config_path,
        output_dir,
    )

    assert exit_code == 1
    assert reports == [
        (
            check_mermaid_render._render_failure_report(  # noqa: SLF001
                markdown_files=1,
                files_with_blocks=1,
                total_blocks=1,
                rendered_invocations=1,
                skipped=0,
                deduped=0,
                render_failures=[],
                legacy_theme_issues=[
                    'docs/guide.md:6 Mermaid uses legacy inline theme "neutral"; '
                    'prefer global config or inline theme "base".'
                ],
            ),
            {'level': 'error'},
        )
    ]


def test_run_uses_root_safe_puppeteer_config(monkeypatch, tmp_path: Path):
    captured = {}
    config_path = tmp_path / 'mermaid.json'
    docs_dir = tmp_path / 'docs'
    doc_path = docs_dir / 'guide.md'
    output_dir = tmp_path / 'artifacts'
    config_path.write_text('{}\n', encoding='utf-8')
    docs_dir.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.setattr(check_mermaid_render, '_expand_paths', lambda paths, repo: [doc_path])
    monkeypatch.setattr(
        check_mermaid_render,
        '_extract_blocks',
        lambda _path: [(6, 'flowchart LR\nA --> B')],
    )
    monkeypatch.setattr(check_mermaid_render.os, 'geteuid', lambda: 0, raising=False)

    def _capture_render(*_args):
        puppeteer_config = _args[2]
        captured['path'] = puppeteer_config
        captured['payload'] = json.loads(puppeteer_config.read_text(encoding='utf-8'))
        output_path = _args[4]
        output_path.write_text('<svg/>\n', encoding='utf-8')
        return 0

    monkeypatch.setattr(check_mermaid_render, '_render_block', _capture_render)
    monkeypatch.setattr(check_mermaid_render, '_select_command', lambda _repo: ['mmdc'])

    exit_code = check_mermaid_render._run(  # noqa: SLF001
        SimpleNamespace(
            paths=[Path('docs')],
            strip_default_renderer=False,
            forbid_legacy_neutral_theme=False,
            cache=True,
            jobs=0,
        ),
        tmp_path,
        docs_dir,
        config_path,
        output_dir,
    )

    assert exit_code == 0
    assert captured['path'] == output_dir / '.puppeteer-root.json'
    assert captured['payload'] == {
        'args': ['--no-sandbox', '--disable-setuid-sandbox'],
    }
