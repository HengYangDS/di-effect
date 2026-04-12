"""Tests for scripts.run.run_docstr_coverage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.paths.formatting import format_path
from scripts.run import run_docstr_coverage

# ============================================================================
# Tests
# ============================================================================


def _as_path(path):
    return Path(path)


def _prepare_cli_args(_ctx, **kwargs):
    payload = {
        key: value
        for key, value in kwargs.items()
        if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
    }
    return SimpleNamespace(**payload)


def test_strip_top_level_paths_block_preserves_other_settings():
    raw = 'paths:\n- packages\nexclude: tests\nignore_patterns:\n  .*:\n  - ^demo$\n'

    stripped = run_docstr_coverage._strip_top_level_paths_block(raw)  # noqa: SLF001

    assert stripped == 'exclude: tests\nignore_patterns:\n  .*:\n  - ^demo$\n'


def test_resolve_command_config_keeps_original_when_paths_missing(tmp_path: Path):
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('exclude: tests\n', encoding='utf-8')

    with run_docstr_coverage._resolve_command_config(config_file, paths=None) as resolved:  # noqa: SLF001
        assert resolved == config_file


def test_resolve_docstr_coverage_command_prefers_active_python_scripts_dir(
    monkeypatch, tmp_path: Path
):
    script_dir = tmp_path / 'Scripts'
    script_dir.mkdir()
    command = script_dir / 'docstr-coverage.exe'
    command.write_text('', encoding='utf-8')
    python_executable = script_dir / 'python.exe'
    python_executable.write_text('', encoding='utf-8')

    monkeypatch.setattr(run_docstr_coverage, 'find_executable', lambda *_args: None)
    monkeypatch.setattr(run_docstr_coverage.sys, 'executable', str(python_executable))
    monkeypatch.setattr(
        run_docstr_coverage,
        'require_executable',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('require_executable should not run when the sibling executable exists')
        ),
    )

    resolved = run_docstr_coverage._resolve_docstr_coverage_command()  # noqa: SLF001

    assert resolved == str(command)


def test_run_docstr_coverage_strips_config_paths_when_targets_supplied(monkeypatch, tmp_path: Path):
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('paths:\n- packages\nexclude: tests\n', encoding='utf-8')
    output_file = tmp_path / 'docstr-coverage.txt'
    captured = {}

    monkeypatch.setattr(run_docstr_coverage, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(
        run_docstr_coverage, 'resolve_config_path', lambda config, root=None: Path(config)
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: 'docstr-coverage',
    )
    monkeypatch.setattr(run_docstr_coverage, 'ensure_output_file', Path)
    monkeypatch.setattr(run_docstr_coverage, 'emit_line', lambda *_args, **_kwargs: None)

    def _fake_run(command, *, env, cwd, handle):  # noqa: ANN001
        captured['command'] = list(command)
        captured['env'] = dict(env)
        captured['cwd'] = cwd
        captured['config_text'] = Path(command[2]).read_text(encoding='utf-8')
        handle.write('ok\n')
        return 0

    monkeypatch.setattr(run_docstr_coverage, '_run_with_stdout', _fake_run)

    code = run_docstr_coverage.run(
        ctx=None,
        paths=[Path('packages/demo.py')],
        config=config_file,
        output=output_file,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert code == 0
    assert captured['command'] == [
        'docstr-coverage',
        '--config',
        captured['command'][2],
        str(Path('packages/demo.py')),
    ]
    assert captured['command'][2] != str(config_file)
    assert captured['config_text'] == 'exclude: tests\n'
    assert captured['cwd'] == run_docstr_coverage.SCRIPT_ROOT
    assert captured['env']['PYTHONIOENCODING'] == 'utf-8'
    assert captured['env']['PYTHONUTF8'] == '1'


def test_run_docstr_coverage_emits_cache_hit(monkeypatch, tmp_path: Path):
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('exclude: tests\n', encoding='utf-8')
    output_file = tmp_path / 'docstr-coverage.txt'
    output_file.write_text('cached\n', encoding='utf-8')
    messages = []
    paths = [Path('packages/demo.py')]
    config_key = run_docstr_coverage._cache_key(config_file, paths)  # noqa: SLF001

    monkeypatch.setattr(run_docstr_coverage, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(
        run_docstr_coverage, 'resolve_config_path', lambda config, root=None: Path(config)
    )
    monkeypatch.setattr(run_docstr_coverage, 'ensure_output_file', _as_path)
    monkeypatch.setattr(
        run_docstr_coverage,
        'resolve_cache_enabled',
        lambda **kwargs: True,
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        'resolve_cache_path',
        lambda **kwargs: tmp_path / 'cache.json',
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        'load_cache_entries',
        lambda *args, **kwargs: {config_key: {'fingerprint': 'abc'}},
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        '_compute_fingerprint',
        lambda *args, **kwargs: 'abc',
    )
    monkeypatch.setattr(run_docstr_coverage, 'emit_line', messages.append)
    monkeypatch.setattr(
        run_docstr_coverage,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('command resolution should not run on cache hit')
        ),
    )

    code = run_docstr_coverage.run(
        ctx=None,
        paths=paths,
        config=config_file,
        output=output_file,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert code == 0
    assert messages == [
        'Docstring coverage skipped: cache hit.',
        'Output: {0}'.format(format_path(output_file, run_docstr_coverage.SCRIPT_ROOT)),
    ]


def test_run_docstr_coverage_only_caches_success(monkeypatch, tmp_path: Path):
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('exclude: tests\n', encoding='utf-8')
    output_file = tmp_path / 'docstr-coverage.txt'
    paths = [Path('packages/demo.py')]
    saved = []

    monkeypatch.setattr(run_docstr_coverage, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(
        run_docstr_coverage, 'resolve_config_path', lambda config, root=None: Path(config)
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: 'docstr-coverage',
    )
    monkeypatch.setattr(run_docstr_coverage, 'ensure_output_file', _as_path)
    monkeypatch.setattr(
        run_docstr_coverage,
        'resolve_cache_enabled',
        lambda **kwargs: True,
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        'resolve_cache_path',
        lambda **kwargs: tmp_path / 'cache.json',
    )
    monkeypatch.setattr(run_docstr_coverage, 'load_cache_entries', lambda *args, **kwargs: {})
    monkeypatch.setattr(
        run_docstr_coverage,
        '_compute_fingerprint',
        lambda *args, **kwargs: 'abc',
    )
    monkeypatch.setattr(
        run_docstr_coverage, 'save_cache_entries', lambda **kwargs: saved.append(kwargs)
    )
    monkeypatch.setattr(run_docstr_coverage, 'emit_line', lambda *_args, **_kwargs: None)

    def _fake_run(command, *, env, cwd, handle):  # noqa: ANN001
        handle.write('ok\n')
        return 1

    monkeypatch.setattr(run_docstr_coverage, '_run_with_stdout', _fake_run)

    code = run_docstr_coverage.run(
        ctx=None,
        paths=paths,
        config=config_file,
        output=output_file,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert code == 1
    assert saved == []

    monkeypatch.setattr(
        run_docstr_coverage,
        '_run_with_stdout',
        lambda *args, **kwargs: 0,
    )

    code = run_docstr_coverage.run(
        ctx=None,
        paths=paths,
        config=config_file,
        output=output_file,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert code == 0
    assert len(saved) == 1
    assert saved[0]['entries'][run_docstr_coverage._cache_key(config_file, paths)] == {  # noqa: SLF001
        'fingerprint': 'abc'
    }


def test_cache_key_includes_scoped_targets(tmp_path: Path):
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('exclude: tests\n', encoding='utf-8')

    first_key = run_docstr_coverage._cache_key(config_file, [Path('packages/a.py')])  # noqa: SLF001
    second_key = run_docstr_coverage._cache_key(config_file, [Path('packages/b.py')])  # noqa: SLF001

    assert first_key != second_key
    assert first_key.startswith(config_file.resolve().as_posix() + '::')
    assert second_key.startswith(config_file.resolve().as_posix() + '::')
