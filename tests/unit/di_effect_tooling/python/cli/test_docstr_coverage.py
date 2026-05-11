"""Tests for the package-owned docstr-coverage runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.python.cli.docstr_coverage as run_docstr_coverage
from di_effect_stdlib.io.paths import format_path
from tests._factories import capture_write_text_path
from tests._factories import path_args
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_check_skips
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _patch_runtime(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    monkeypatch.setattr(run_docstr_coverage, 'repo_root', lambda: root)
    monkeypatch.delenv(run_docstr_coverage.CACHE_ENV, raising=False)
    monkeypatch.delenv(run_docstr_coverage.CACHE_PATH_ENV, raising=False)
    monkeypatch.setattr(
        run_docstr_coverage,
        'resolve_config_path',
        lambda config, root=None: Path(config),
    )
    monkeypatch.setattr(run_docstr_coverage, 'ensure_output_file', Path)


def _write_cache(path: Path, entries: dict) -> None:
    write_json_mapping_file(
        path,
        {'version': run_docstr_coverage.CACHE_VERSION, 'entries': entries},
        ensure_parent=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_strip_top_level_paths_block_preserves_other_settings() -> None:
    raw = 'paths:\n- packages\nexclude: tests\nignore_patterns:\n  .*:\n  - ^demo$\n'

    stripped = run_docstr_coverage._strip_top_level_paths_block(raw)  # noqa: SLF001

    assert stripped == 'exclude: tests\nignore_patterns:\n  .*:\n  - ^demo$\n'


def test_resolve_command_config_keeps_original_when_paths_missing(tmp_path: Path) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('exclude: tests\n', encoding='utf-8')

    with run_docstr_coverage._resolve_command_config(config_file, paths=None) as resolved:  # noqa: SLF001
        assert resolved == config_file


def test_resolve_command_config_uses_write_text_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('paths:\n- packages\nexclude: tests\n', encoding='utf-8')
    captured = {}

    monkeypatch.setattr(
        run_docstr_coverage,
        'write_text_path',
        capture_write_text_path(captured, content_key='payload', coerce_path=True),
    )

    with run_docstr_coverage._resolve_command_config(  # noqa: SLF001
        config_file,
        paths=[Path('packages/demo.py')],
    ) as resolved:
        assert resolved.name == config_file.name

    assert captured['path'].name == config_file.name
    assert captured['payload'] == 'exclude: tests\n'
    assert captured['kwargs'] == {'encoding': 'utf-8'}


def test_resolve_docstr_coverage_command_prefers_active_python_scripts_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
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


def test_run_explain_policy_prints_live_policy_without_executable_resolution(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    output_file = tmp_path / 'docstr-coverage.txt'
    lines = []
    monkeypatch.setattr(run_docstr_coverage, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_docstr_coverage,
        'resolve_config_path',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('explain mode must not resolve config')
        ),
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('explain mode must not resolve docstr-coverage')
        ),
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        'emit_line',
        lambda *values, **kwargs: lines.append(' '.join(str(value) for value in values)),  # noqa: ARG005
    )

    code = run_docstr_coverage.run(
        TestNamespace(
            paths=None,
            config=config_file,
            output=output_file,
            explain_policy=True,
        )
    )

    assert code == 0
    assert any('python_quality.docstring_coverage_target_dirs' in line for line in lines)
    assert any('python_quality.docstring_target_dirs' in line for line in lines)
    assert any('public API docstring presence' in line for line in lines)
    assert any('pydoclint owns those contract checks' in line for line in lines)
    assert any(format_path(config_file, tmp_path) in line for line in lines)
    assert any(format_path(output_file, tmp_path) in line for line in lines)


def test_run_strips_config_paths_when_targets_supplied(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    output_file = tmp_path / 'docstr-coverage.txt'
    captured = {}
    config_file.write_text('paths:\n- packages\nexclude: tests\n', encoding='utf-8')
    _patch_runtime(monkeypatch, tmp_path)
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: 'docstr-coverage',
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        'emit_line',
        lambda *_args, **_kwargs: None,
    )

    def _fake_run(command: object, *, env: object, cwd: object, handle: object) -> int:  # noqa: ANN001
        captured['command'] = list(command)
        captured['env'] = dict(env)
        captured['cwd'] = cwd
        captured['config_text'] = Path(command[2]).read_text(encoding='utf-8')
        handle.write('ok\n')
        return 0

    monkeypatch.setattr(run_docstr_coverage, '_run_with_stdout', _fake_run)

    code = run_docstr_coverage.run(
        path_args('packages/demo.py', config=config_file, output=output_file)
    )

    assert code == 0
    assert captured['command'] == [
        'docstr-coverage',
        '--config',
        captured['command'][2],
        'packages/demo.py',
    ]
    assert captured['command'][2] != str(config_file)
    assert captured['config_text'] == 'exclude: tests\n'
    assert captured['cwd'] == tmp_path
    assert captured['env']['PYTHONIOENCODING'] == 'utf-8'
    assert captured['env']['PYTHONUTF8'] == '1'


def test_run_rejects_non_package_targets(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    output_file = tmp_path / 'docstr-coverage.txt'
    errors = []
    config_file.write_text('paths:\n- packages\nexclude: tests\n', encoding='utf-8')
    _patch_runtime(monkeypatch, tmp_path)
    monkeypatch.setattr(
        run_docstr_coverage,
        'emit_check_error',
        lambda label, *, reason: errors.append(f'{label}: {reason}'),
    )

    code = run_docstr_coverage.run(
        path_args('tools/demo.py', config=config_file, output=output_file)
    )

    assert code == 2
    assert errors == [
        'Docstring coverage: docstring coverage targets outside configured coverage scope '
        '(python_quality.docstring_coverage_target_dirs): tools/demo.py'
    ]


def test_run_emits_cache_hit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    output_file = tmp_path / 'docstr-coverage.txt'
    paths = [Path('packages/demo.py')]
    config_key = run_docstr_coverage._cache_key(config_file, paths)  # noqa: SLF001
    config_file.write_text('exclude: tests\n', encoding='utf-8')
    output_file.write_text('cached\n', encoding='utf-8')
    _patch_runtime(monkeypatch, tmp_path)
    monkeypatch.setenv(run_docstr_coverage.CACHE_ENV, '1')
    monkeypatch.setattr(run_docstr_coverage, '_compute_fingerprint', lambda *_args: 'abc')
    _write_cache(
        tmp_path / run_docstr_coverage.DEFAULT_CACHE_PATH,
        {config_key: {'fingerprint': 'abc'}},
    )
    messages = capture_emit_lines(monkeypatch, run_docstr_coverage)
    capture_check_skips(monkeypatch, run_docstr_coverage, messages=messages)
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('command resolution should not run on cache hit')
        ),
    )

    code = run_docstr_coverage.run(
        path_args('packages/demo.py', config=config_file, output=output_file)
    )

    assert code == 0
    assert messages == [
        'Docstring coverage skipped: cache hit.',
        f'Output: {format_path(output_file, tmp_path)}',
    ]


def test_run_emits_cache_hit_for_config_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    output_file = tmp_path / 'docstr-coverage.txt'
    package_file = tmp_path / 'packages/demo/src/demo/module.py'
    package_file.parent.mkdir(parents=True)
    package_file.write_text('def public():\n    return None\n', encoding='utf-8')
    config_file.write_text('paths:\n- packages\nexclude: tests\n', encoding='utf-8')
    output_file.write_text('cached\n', encoding='utf-8')
    _patch_runtime(monkeypatch, tmp_path)
    monkeypatch.setenv(run_docstr_coverage.CACHE_ENV, '1')
    _write_cache(
        tmp_path / run_docstr_coverage.DEFAULT_CACHE_PATH,
        {
            run_docstr_coverage._cache_key(  # noqa: SLF001
                config_file,
                [Path('packages')],
            ): {
                'fingerprint': run_docstr_coverage._compute_fingerprint(  # noqa: SLF001
                    config_file,
                    [Path('packages')],
                    tmp_path,
                )
            }
        },
    )
    messages = capture_emit_lines(monkeypatch, run_docstr_coverage)
    capture_check_skips(monkeypatch, run_docstr_coverage, messages=messages)
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('command resolution should not run on cache hit')
        ),
    )

    code = run_docstr_coverage.run(path_args(config=config_file, output=output_file))

    assert code == 0
    assert messages == [
        'Docstring coverage skipped: cache hit.',
        f'Output: {format_path(output_file, tmp_path)}',
    ]


def test_compute_fingerprint_tracks_files_under_config_paths(tmp_path: Path) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    package_file = tmp_path / 'packages/demo/src/demo/module.py'
    package_file.parent.mkdir(parents=True)
    config_file.write_text('paths:\n- packages\nexclude: tests\n', encoding='utf-8')
    package_file.write_text('def public():\n    return None\n', encoding='utf-8')

    before = run_docstr_coverage._compute_fingerprint(  # noqa: SLF001
        config_file,
        [Path('packages')],
        tmp_path,
    )
    package_file.write_text('def public():\n    return 1\n', encoding='utf-8')
    after = run_docstr_coverage._compute_fingerprint(  # noqa: SLF001
        config_file,
        [Path('packages')],
        tmp_path,
    )

    assert before
    assert after
    assert before != after


def test_run_ignores_config_only_cache_key(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    output_file = tmp_path / 'docstr-coverage.txt'
    calls = []
    config_file.write_text('exclude: tests\n', encoding='utf-8')
    _patch_runtime(monkeypatch, tmp_path)
    monkeypatch.setenv(run_docstr_coverage.CACHE_ENV, '1')
    monkeypatch.setattr(run_docstr_coverage, '_compute_fingerprint', lambda *_args: 'abc')
    _write_cache(
        tmp_path / run_docstr_coverage.DEFAULT_CACHE_PATH,
        {run_docstr_coverage._cache_key(config_file): {'fingerprint': 'abc'}},  # noqa: SLF001
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: 'docstr-coverage',
    )
    silence_emit_lines(monkeypatch, run_docstr_coverage)
    monkeypatch.setattr(
        run_docstr_coverage,
        'emit_check_skip',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('config-only cache key must not trigger cache hit')
        ),
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        '_run_with_stdout',
        lambda *args, **kwargs: calls.append((args, kwargs)) or 0,
    )

    code = run_docstr_coverage.run(
        path_args('packages/demo.py', config=config_file, output=output_file)
    )

    assert code == 0
    assert len(calls) == 1


def test_run_only_caches_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    output_file = tmp_path / 'docstr-coverage.txt'
    cache_path = tmp_path / run_docstr_coverage.DEFAULT_CACHE_PATH
    config_file.write_text('exclude: tests\n', encoding='utf-8')
    _patch_runtime(monkeypatch, tmp_path)
    monkeypatch.setenv(run_docstr_coverage.CACHE_ENV, '1')
    monkeypatch.setattr(run_docstr_coverage, '_compute_fingerprint', lambda *_args: 'abc')
    monkeypatch.setattr(
        run_docstr_coverage,
        '_resolve_docstr_coverage_command',
        lambda *_args, **_kwargs: 'docstr-coverage',
    )
    monkeypatch.setattr(
        run_docstr_coverage,
        'emit_line',
        lambda *_args, **_kwargs: None,
    )

    def _fake_run(command: object, *, env: object, cwd: object, handle: object) -> int:  # noqa: ANN001
        handle.write('ok\n')
        return 1

    monkeypatch.setattr(run_docstr_coverage, '_run_with_stdout', _fake_run)

    assert (
        run_docstr_coverage.run(
            path_args('packages/demo.py', config=config_file, output=output_file)
        )
        == 1
    )
    assert not cache_path.exists()

    monkeypatch.setattr(
        run_docstr_coverage,
        '_run_with_stdout',
        lambda *args, **kwargs: 0,
    )

    assert (
        run_docstr_coverage.run(
            path_args('packages/demo.py', config=config_file, output=output_file)
        )
        == 0
    )
    assert load_json_mapping_file(cache_path) == {
        'version': run_docstr_coverage.CACHE_VERSION,
        'entries': {
            run_docstr_coverage._cache_key(  # noqa: SLF001
                config_file,
                [Path('packages/demo.py')],
            ): {'fingerprint': 'abc'}
        },
    }


def test_cache_key_includes_scoped_targets(tmp_path: Path) -> None:
    config_file = tmp_path / 'docstr-coverage.yaml'
    config_file.write_text('exclude: tests\n', encoding='utf-8')

    first_key = run_docstr_coverage._cache_key(config_file, [Path('packages/a.py')])  # noqa: SLF001
    second_key = run_docstr_coverage._cache_key(config_file, [Path('packages/b.py')])  # noqa: SLF001

    assert first_key != second_key
    assert first_key.startswith(config_file.resolve().as_posix() + '::')
    assert second_key.startswith(config_file.resolve().as_posix() + '::')
