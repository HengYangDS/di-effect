"""Tests for scripts.checks.check_markdown_lint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_markdown_lint as module


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


# ============================================================================
# Tests
# ============================================================================


def test_defaults_come_from_policy():
    assert module.MARKDOWNLINT_NPX_PACKAGE == module.MARKDOWN_LINT_NPX_PACKAGE
    assert module.DEFAULT_CACHE_PATH.as_posix() == module.MARKDOWN_LINT_DEFAULT_CACHE_PATH
    assert [path.as_posix() for path in module.LEGACY_CONFIGS] == list(
        module.MARKDOWN_LINT_LEGACY_CONFIGS
    )


def test_resolve_cache_path_uses_policy_default(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(module.CACHE_PATH_ENV, raising=False)
    cache_path = module._resolve_cache_path(tmp_path, None)  # noqa: SLF001
    assert cache_path == (tmp_path / module.MARKDOWN_LINT_DEFAULT_CACHE_PATH).resolve()


def test_find_legacy_configs_uses_policy_paths(tmp_path: Path, monkeypatch):
    legacy_a = tmp_path / 'legacy' / 'a.yaml'
    legacy_b = tmp_path / 'legacy' / 'b.yaml'
    legacy_a.parent.mkdir(parents=True, exist_ok=True)
    legacy_a.write_text('x\n', encoding='utf-8')
    legacy_b.write_text('y\n', encoding='utf-8')
    monkeypatch.setattr(module, 'LEGACY_CONFIGS', [Path('legacy/a.yaml'), Path('legacy/b.yaml')])

    hits = module._find_legacy_configs(tmp_path)  # noqa: SLF001

    assert hits == [legacy_a, legacy_b]


def test_write_scoped_config_uses_policy_output_path(tmp_path: Path, monkeypatch):
    config_path = tmp_path / 'cfg.yaml'
    config_path.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')
    docs_path = tmp_path / 'docs' / 'a.md'
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    docs_path.write_text('# title\n', encoding='utf-8')
    monkeypatch.setattr(module, 'MARKDOWN_LINT_SCOPED_OUTPUT_PATH', 'tmp/scoped-mdlint.yaml')

    scoped = module._write_scoped_config(config_path, [docs_path], tmp_path)  # noqa: SLF001

    assert scoped == tmp_path / 'tmp' / 'scoped-mdlint.yaml'
    assert scoped.exists()


def test_to_markdownlint_literal_paths_uses_repo_relative_literals(tmp_path: Path):
    docs_path = tmp_path / 'docs' / 'a.md'
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    docs_path.write_text('# title\n', encoding='utf-8')

    literals = module._to_markdownlint_literal_paths(  # noqa: SLF001
        [docs_path, Path('docs/a.md')],
        tmp_path,
    )

    assert literals == [':docs/a.md', ':docs/a.md']


def test_run_markdownlint_command_uses_no_globs_for_scoped_paths(monkeypatch, tmp_path: Path):
    observed = {}

    monkeypatch.setattr(module, '_select_command', lambda: ['npx', '--yes', 'markdownlint-cli2'])

    def _fake_run_command(command, cwd=None):  # noqa: ANN001
        observed['command'] = command
        observed['cwd'] = cwd
        return type('Result', (), {'returncode': 0})()

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    exit_code = module._run_markdownlint_command(  # noqa: SLF001
        tmp_path / 'cfg.yaml',
        [Path('docs/a.md')],
        tmp_path,
        no_globs=True,
    )

    assert exit_code == 0
    assert observed['command'] == [
        'npx',
        '--yes',
        'markdownlint-cli2',
        '--config',
        str(tmp_path / 'cfg.yaml'),
        '--no-globs',
        ':docs/a.md',
    ]
    assert observed['cwd'] == tmp_path


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / module.MARKDOWNLINT_CONFIG
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.run(  # type: ignore[misc]
        None,
        config=str(module.MARKDOWNLINT_CONFIG),
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[Path('docs')],
    )

    assert exit_code == 0
    assert messages == ['Markdown lint skipped: no markdown files to check.']


def test_run_uses_no_globs_for_explicit_scoped_paths(monkeypatch, tmp_path: Path):
    config_path = tmp_path / module.MARKDOWNLINT_CONFIG
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')
    markdown_path = tmp_path / 'docs' / 'guide.md'
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text('# Guide\n', encoding='utf-8')
    observed = {}

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [markdown_path])
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda value: False)

    def _fail_write_scoped_config(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('scoped config should not be written for explicit path linting')

    monkeypatch.setattr(module, '_write_scoped_config', _fail_write_scoped_config)

    def _fake_run_markdownlint_command(config, paths, root, *, no_globs):  # noqa: ANN001
        observed['config'] = config
        observed['paths'] = paths
        observed['root'] = root
        observed['no_globs'] = no_globs
        return 0

    monkeypatch.setattr(module, '_run_markdownlint_command', _fake_run_markdownlint_command)

    exit_code = module.run(  # type: ignore[misc]
        None,
        config=str(module.MARKDOWNLINT_CONFIG),
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[Path('docs/guide.md')],
    )

    assert exit_code == 0
    assert observed == {
        'config': config_path,
        'paths': [markdown_path],
        'root': tmp_path,
        'no_globs': True,
    }


def test_run_emits_cache_skip(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / module.MARKDOWNLINT_CONFIG
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')
    markdown_path = tmp_path / 'docs' / 'guide.md'
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [markdown_path])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda value: True)
    monkeypatch.setattr(module, '_resolve_cache_path', lambda root, value: tmp_path / 'cache.json')
    monkeypatch.setattr(
        module,
        '_load_cache',
        lambda path: {module._cache_key(config_path): {'fingerprint': 'abc'}},
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda config, paths, root: 'abc')

    exit_code = module.run(  # type: ignore[misc]
        None,
        config=str(module.MARKDOWNLINT_CONFIG),
        cache=True,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[Path('docs')],
    )

    assert exit_code == 0
    assert messages == ['Markdown lint skipped: cache hit.']
