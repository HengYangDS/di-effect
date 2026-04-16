"""Tests for scripts.checks.check_mermaid_render."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_mermaid_render
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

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
    write_json_mapping_file(index_path, expected)
    actual = check_mermaid_render._read_artifact_index(index_path)  # noqa: SLF001
    assert actual == expected
    on_disk = load_json_mapping_file(index_path)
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


def test_run_prepares_cli_args_before_dispatch(monkeypatch, tmp_path: Path):
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_run(args, repo, root_path, config_path, output_dir):
        calls['run_args'] = args
        calls['repo'] = repo
        calls['root_path'] = root_path
        calls['config_path'] = config_path
        calls['output_dir'] = output_dir
        return 29

    monkeypatch.setattr(check_mermaid_render, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(check_mermaid_render, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_mermaid_render, 'get_env', lambda _name, default=None: default)
    monkeypatch.setattr(check_mermaid_render, 'get_env_bool', lambda _name, default=False: default)
    monkeypatch.setattr(
        check_mermaid_render,
        'normalize_path',
        lambda path, root: path if path.is_absolute() else root / path,
    )
    monkeypatch.setattr(check_mermaid_render, '_run', _fake_run)

    exit_code = check_mermaid_render.run(
        ctx=ctx,
        root='docs',
        mermaid_config='.config/mermaid.json',
        output_dir='var/artifacts/mermaid',
        jobs=0,
        cache=True,
        forbid_legacy_neutral_theme=True,
        strip_default_renderer=True,
        config_path='tooling.toml',
        config_section='scripts.checks.check_mermaid_render',
        log_json=True,
        paths=[Path('docs/guide.md')],
    )

    assert exit_code == 29
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(check_mermaid_render.__file__)
    assert calls['repo'] == tmp_path
    assert calls['root_path'] == tmp_path / 'docs'
    assert calls['config_path'] == tmp_path / '.config/mermaid.json'
    assert calls['output_dir'] == tmp_path / 'var/artifacts/mermaid'
    assert calls['run_args'].forbid_legacy_neutral_theme is True
    assert calls['run_args'].strip_default_renderer is True
    assert calls['run_args'].paths == [Path('docs/guide.md')]


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / 'mermaid.json'
    write_json_mapping_file(config_path, {}, indent=None)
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
    write_json_mapping_file(config_path, {}, indent=None)
    docs_dir.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.setattr(check_mermaid_render, '_expand_paths', lambda paths, repo: [doc_path])
    monkeypatch.setattr(
        check_mermaid_render,
        '_extract_blocks',
        lambda _path: [(6, '%%{init: {"theme": "neutral"}}%%\nflowchart LR\nA --> B')],
    )
    monkeypatch.setattr(check_mermaid_render, '_render_block', lambda *args, **kwargs: 0)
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


def test_render_block_includes_puppeteer_config_when_provided(monkeypatch, tmp_path: Path):
    calls = {}
    config_path = tmp_path / 'mermaid.json'
    input_path = tmp_path / 'diagram.mmd'
    output_path = tmp_path / 'diagram.svg'
    puppeteer_config_path = tmp_path / 'puppeteer.json'

    def _fake_run_command(cmd, cwd=None, capture_output=False):
        calls['cmd'] = list(cmd)
        calls['cwd'] = cwd
        calls['capture_output'] = capture_output
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(check_mermaid_render, 'run_command', _fake_run_command)

    exit_code = check_mermaid_render._render_block(  # noqa: SLF001
        ['mmdc'],
        config_path,
        input_path,
        output_path,
        tmp_path,
        puppeteer_config_path,
    )

    assert exit_code == 0
    assert calls['cwd'] == tmp_path
    assert calls['capture_output'] is False
    assert calls['cmd'] == [
        'mmdc',
        '-i',
        str(input_path),
        '-o',
        str(output_path),
        '--quiet',
        '--configFile',
        str(config_path),
        '--puppeteerConfigFile',
        str(puppeteer_config_path),
    ]


def test_run_writes_root_safe_puppeteer_config_for_root(monkeypatch, tmp_path: Path):
    notices = []
    captured = {}
    config_path = tmp_path / 'mermaid.json'
    docs_dir = tmp_path / 'docs'
    doc_path = docs_dir / 'guide.md'
    output_dir = tmp_path / 'artifacts'
    write_json_mapping_file(config_path, {}, indent=None)
    docs_dir.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.setattr(check_mermaid_render, '_expand_paths', lambda paths, repo: [doc_path])
    monkeypatch.setattr(
        check_mermaid_render,
        '_extract_blocks',
        lambda _path: [(6, 'flowchart LR\nA --> B')],
    )
    monkeypatch.setattr(
        check_mermaid_render,
        '_needs_root_safe_puppeteer_config',
        lambda: True,
    )
    monkeypatch.setattr(check_mermaid_render, '_select_command', lambda repo: ['mmdc'])
    monkeypatch.setattr(check_mermaid_render, '_resolve_jobs', lambda jobs, total_jobs: 1)
    monkeypatch.setattr(
        check_mermaid_render,
        'emit_check_notice',
        lambda _label, notice: notices.append(notice),
    )

    def _fake_render_block(
        cmd,
        config_path,
        input_path,
        output_path,
        root,
        puppeteer_config_path=None,
    ):
        captured['cmd'] = list(cmd)
        captured['root'] = root
        captured['puppeteer_config_path'] = puppeteer_config_path
        output_path.write_text('<svg/>\n', encoding='utf-8')
        return 0

    monkeypatch.setattr(check_mermaid_render, '_render_block', _fake_render_block)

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

    expected_path = output_dir / check_mermaid_render.DEFAULT_ROOT_PUPPETEER_CONFIG  # noqa: SLF001
    assert exit_code == 0
    assert captured['cmd'] == ['mmdc']
    assert captured['root'] == tmp_path
    assert captured['puppeteer_config_path'] == expected_path
    assert notices == ['running as root; auto-injecting Puppeteer no-sandbox config']
    assert json.loads(expected_path.read_text(encoding='utf-8')) == {
        'args': ['--no-sandbox', '--disable-setuid-sandbox']
    }
