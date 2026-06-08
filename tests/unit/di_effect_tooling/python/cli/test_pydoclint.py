"""Tests for the package-owned pydoclint runtime."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

import pytest

import di_effect_tooling.python.cli.pydoclint as run_pydoclint
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_target_cache_key
from tests._factories import path_args
from tests._factories import write_text_fixture
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace
from tests._namespace import command_result
from tests._tooling_reporting_support import capture_check_skips

# ============================================================================
# Private Helpers
# ============================================================================


def _write_target(root: Path, target: str, *, text: str = 'VALUE = 1\n') -> None:
    write_text_fixture(root / target, text)


def _write_config(root: Path, *, exclude: str = '') -> None:
    payload = {'style': 'google', 'skip-checking-short-docstrings': True}
    if exclude:
        payload['exclude'] = exclude
    write_toml_mapping(root / 'pyproject.toml', {'tool': {'pydoclint': payload}})


def _patch_runtime(monkeypatch: pytest.MonkeyPatch, root: Path, *, targets: list[str]) -> None:
    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '1')
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: root)
    monkeypatch.setattr(run_pydoclint, 'require_module', lambda *args, **kwargs: True)
    monkeypatch.setattr(run_pydoclint, '_resolve_targets', lambda _root, _paths: list(targets))


def _cache_key(*targets: str) -> str:
    """Return the canonical scoped-cache key for one target batch."""
    return compute_target_cache_key(targets)


def _write_cache(root: Path, entries: object) -> Path:
    cache_path = root / run_pydoclint.DEFAULT_CACHE_PATH
    write_json_mapping_file(
        cache_path,
        {'version': run_pydoclint.CACHE_VERSION, 'entries': entries},
        sort_keys=False,
        ensure_parent=True,
    )
    return cache_path


def _read_cache(root: Path) -> Mapping[str, object]:
    return cast(
        'Mapping[str, object]', load_json_mapping_file(root / run_pydoclint.DEFAULT_CACHE_PATH)
    )


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ('changed_files', 'expected'),
    [
        (
            ['packages/demo/src/di_effect_demo/api.py', 'docs/guide.md'],
            ['packages/demo/src/di_effect_demo/api.py'],
        ),
        (['docs/guide.md'], list(run_pydoclint.PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)),
    ],
)
def test_resolve_default_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    changed_files: list[str],
    expected: list[str],
) -> None:
    _write_target(tmp_path, 'packages/demo/src/di_effect_demo/api.py')
    monkeypatch.setattr(
        run_pydoclint.python_targets,
        'git_changed_files',
        lambda _root, base, head: changed_files,
    )

    targets = run_pydoclint._resolve_default_targets(tmp_path)  # noqa: SLF001

    assert targets == expected


def test_run_pydoclint_targets_batches_changed_files_by_package(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_target(tmp_path, 'packages/di-effect-cli/src/di_effect_cli/app.py')
    _write_target(tmp_path, 'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py')
    _write_target(tmp_path, 'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py')
    calls = []
    lines = []

    def _run_command(command: list[str], *, cwd: Path, capture_output: bool) -> TestNamespace:
        calls.append((list(command), cwd, capture_output))
        return command_result(stdout='upstream success noise\n')

    monkeypatch.setattr(
        run_pydoclint,
        'run_process_command',
        _run_command,
    )
    monkeypatch.setattr(run_pydoclint, '_pydoclint_workers', lambda _batch_count: 1)
    monkeypatch.setattr(
        run_pydoclint,
        'emit_line',
        lambda *values, **kwargs: lines.append(' '.join(str(value) for value in values)),  # noqa: ARG005
    )

    code = run_pydoclint._run_pydoclint_targets(  # noqa: SLF001
        tmp_path,
        [
            'packages/di-effect-cli/src/di_effect_cli/app.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
        ],
    )

    assert code == 0
    assert calls == [
        (
            [
                run_pydoclint.sys.executable,
                str(tmp_path / run_pydoclint._PYDOCLINT_RUNNER_PATH),  # noqa: SLF001
                '--config',
                'pyproject.toml',
                'packages/di-effect-cli/src/di_effect_cli/app.py',
            ],
            tmp_path,
            True,
        ),
        (
            [
                run_pydoclint.sys.executable,
                str(tmp_path / run_pydoclint._PYDOCLINT_RUNNER_PATH),  # noqa: SLF001
                '--config',
                'pyproject.toml',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
            ],
            tmp_path,
            True,
        ),
    ]
    assert lines[0] == 'Running pydoclint: 3 target(s) across 2 batch(es).'
    assert lines[1].startswith(
        'Pydoclint passed: 3 target(s) with 1 worker(s), cumulative subprocess='
    )


def test_run_pydoclint_targets_ignores_missing_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = 'packages/di-effect-cli/src/di_effect_cli/app.py'
    _write_target(tmp_path, target)
    calls = []

    def _run_command(command: list[str], *, cwd: Path, capture_output: bool) -> TestNamespace:
        calls.append((list(command), cwd, capture_output))
        return command_result()

    monkeypatch.setattr(
        run_pydoclint,
        'run_process_command',
        _run_command,
    )
    monkeypatch.setattr(run_pydoclint, '_pydoclint_workers', lambda _batch_count: 1)

    code = run_pydoclint._run_pydoclint_targets(  # noqa: SLF001
        tmp_path,
        [
            target,
            'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/refactor_scan.py',
        ],
    )

    assert code == 0
    assert calls == [
        (
            [
                run_pydoclint.sys.executable,
                str(tmp_path / run_pydoclint._PYDOCLINT_RUNNER_PATH),  # noqa: SLF001
                '--config',
                'pyproject.toml',
                target,
            ],
            tmp_path,
            True,
        )
    ]


def test_run_pydoclint_replays_upstream_output_only_on_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = 'packages/di-effect-cli/src/di_effect_cli/app.py'
    _write_target(tmp_path, target)
    lines = []
    monkeypatch.setattr(
        run_pydoclint,
        'run_process_command',
        lambda *_args, **_kwargs: command_result(
            returncode=1, stdout='DOC101: missing argument\n', stderr='trace detail\n'
        ),
    )
    monkeypatch.setattr(run_pydoclint, '_pydoclint_workers', lambda _batch_count: 1)
    monkeypatch.setattr(
        run_pydoclint,
        'emit_line',
        lambda *values, **kwargs: lines.append(' '.join(str(value) for value in values)),  # noqa: ARG005
    )

    code = run_pydoclint._run_pydoclint_targets(tmp_path, [target])  # noqa: SLF001

    assert code == 1
    assert lines == [
        'Running pydoclint: 1 target(s) across 1 batch(es).',
        'Failed: Running pydoclint (exit code 1)',
        'pydoclint stdout:',
        'DOC101: missing argument',
        'pydoclint stderr:',
        'trace detail',
    ]


def test_pydoclint_workers_scales_from_cpu_for_heavy_batches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(run_pydoclint, 'available_cpu_count', lambda: 18)
    monkeypatch.delenv(run_pydoclint.WORKERS_ENV, raising=False)

    assert run_pydoclint._pydoclint_workers(12) == 6  # noqa: SLF001


def test_pydoclint_workers_respects_env_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(run_pydoclint, 'available_cpu_count', lambda: 18)
    monkeypatch.setenv(run_pydoclint.WORKERS_ENV, '2')

    assert run_pydoclint._pydoclint_workers(12) == 2  # noqa: SLF001


def test_run_accepts_configured_non_package_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = 'tools/demo.py'
    executed = []
    _write_target(tmp_path, target)
    _write_config(tmp_path)
    _patch_runtime(monkeypatch, tmp_path, targets=[target])
    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '0')
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda _root, batches: executed.append([list(batch) for batch in batches]) or 0,
    )

    assert run_pydoclint.run(path_args(target)) == 0
    assert executed == [[[target]]]


def test_run_rejects_targets_outside_docstring_scope(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = 'docs/demo.py'
    errors = []
    _write_target(tmp_path, target)
    _write_config(tmp_path)
    _patch_runtime(monkeypatch, tmp_path, targets=[target])
    monkeypatch.setattr(
        run_pydoclint,
        'emit_check_error',
        lambda label, *, reason: errors.append(f'{label}: {reason}'),
    )

    assert run_pydoclint.run(path_args(target)) == 2
    assert errors == [
        'Pydoclint: pydoclint targets outside configured docstring scope '
        '(python_quality.docstring_target_dirs): docs/demo.py'
    ]


def test_run_rejects_masked_package_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = 'packages/demo/src/di_effect_demo/docs/content.py'
    errors = []
    _write_target(tmp_path, target)
    _write_config(tmp_path, exclude='docs')
    _patch_runtime(monkeypatch, tmp_path, targets=[target])
    monkeypatch.setattr(
        run_pydoclint,
        'emit_check_error',
        lambda label, *, reason: errors.append(f'{label}: {reason}'),
    )

    assert run_pydoclint.run(path_args(target)) == 2
    assert errors == [
        f'Pydoclint: pyproject.toml tool.pydoclint.exclude masks selected target(s): {target}'
    ]


def test_run_accepts_package_targets_with_nested_docs_segment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = 'packages/demo/src/di_effect_demo/docs/content.py'
    executed = []
    _write_target(tmp_path, target)
    _write_config(
        tmp_path,
        exclude=r'^(?:\\.git|\\.venv|\\.tox|build|dist|var|docs|tests|scripts|tools|examples|\\.githooks)(?:[\\\\/]|$)',
    )
    _patch_runtime(monkeypatch, tmp_path, targets=[target])
    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '0')
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda _root, batches: executed.append([list(batch) for batch in batches]) or 0,
    )

    assert run_pydoclint.run(path_args(target)) == 0
    assert executed == [[[target]]]


def test_run_explain_policy_prints_live_policy_without_requiring_pydoclint(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_config(tmp_path, exclude=r'^(?:docs|scripts)(?:[\\/]|$)')
    lines = []
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_pydoclint,
        'require_module',
        lambda *args, **kwargs: (_ for _ in ()).throw(  # noqa: ARG005
            AssertionError('explain mode must not require pydoclint')
        ),
    )
    monkeypatch.setattr(
        run_pydoclint,
        'emit_line',
        lambda *values, **kwargs: lines.append(' '.join(str(value) for value in values)),  # noqa: ARG005
    )

    code = run_pydoclint.run(TestNamespace(paths=None, explain_policy=True))

    assert code == 0
    assert any('python_quality.docstring_target_dirs' in line for line in lines)
    assert any('python_quality.docstring_coverage_target_dirs' in line for line in lines)
    assert any('skip-checking-short-docstrings=True' in line for line in lines)
    assert any('structured Google docstrings are contracts' in line for line in lines)
    assert any('^(?:docs|scripts)(?:[\\\\/]|$)' in line for line in lines)


def test_run_installs_docstring_parser_compat_after_module_check(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import docstring_parser.common as common

    monkeypatch.delattr(common, 'DocstringAttr', raising=False)
    monkeypatch.delattr(common, 'DocstringYields', raising=False)
    _patch_runtime(monkeypatch, tmp_path, targets=[])

    assert run_pydoclint.run(TestNamespace(paths=None, explain_policy=False)) == 0
    assert hasattr(common, 'DocstringAttr')
    assert hasattr(common, 'DocstringYields')


def test_run_skips_scoped_targets_on_cache_hit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = 'packages/demo/src/di_effect_demo/api.py'
    _write_target(tmp_path, target)
    _write_config(tmp_path)
    _patch_runtime(monkeypatch, tmp_path, targets=[target])
    _write_cache(tmp_path, {_cache_key(target): {'fingerprint': 'abc'}})
    monkeypatch.setattr(run_pydoclint, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    messages = capture_check_skips(monkeypatch, run_pydoclint)
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_run_pydoclint_batches should not run on cache hit')
        ),
    )

    assert run_pydoclint.run(path_args(target)) == 0
    assert messages == ['Pydoclint skipped: cache hit.']


def test_run_only_caches_success_for_scoped_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = 'packages/demo/src/di_effect_demo/api.py'
    _write_target(tmp_path, target)
    _write_config(tmp_path)
    _patch_runtime(monkeypatch, tmp_path, targets=[target])
    monkeypatch.setattr(run_pydoclint, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(run_pydoclint, '_run_pydoclint_batches', lambda *args, **kwargs: 1)

    assert run_pydoclint.run(path_args(target)) == 1
    assert not (tmp_path / run_pydoclint.DEFAULT_CACHE_PATH).exists()

    monkeypatch.setattr(run_pydoclint, '_run_pydoclint_batches', lambda *args, **kwargs: 0)

    assert run_pydoclint.run(path_args(target)) == 0
    assert _read_cache(tmp_path)['entries'] == {_cache_key(target): {'fingerprint': 'abc'}}


def test_run_expands_directory_targets_and_caches_resolved_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []
    target = 'packages/demo/src/di_effect_demo/api.py'
    _write_target(tmp_path, target)
    _write_config(tmp_path)
    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '1')
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_pydoclint, 'require_module', lambda *args, **kwargs: True)
    monkeypatch.setattr(run_pydoclint, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda _root, batches: calls.append([list(batch) for batch in batches]) or 0,
    )

    assert run_pydoclint.run(path_args('packages')) == 0
    assert calls == [[[target]]]
    assert _read_cache(tmp_path)['entries'] == {_cache_key(target): {'fingerprint': 'abc'}}


def test_run_runs_only_uncached_batches(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    package_target = 'packages/demo/src/di_effect_demo/api.py'
    package_target_two = 'packages/extra/src/di_effect_extra/api.py'
    executed = []
    _write_target(tmp_path, package_target)
    _write_target(tmp_path, package_target_two, text='VALUE = 2\n')
    _write_config(tmp_path)
    _patch_runtime(monkeypatch, tmp_path, targets=[package_target, package_target_two])
    _write_cache(tmp_path, {_cache_key(package_target): {'fingerprint': 'pkg-fingerprint'}})

    def _fake_fingerprint(_root: object, targets: Sequence[str]) -> str:
        fingerprints: dict[tuple[str, ...], str] = {
            (package_target, package_target_two): 'full-fingerprint',
            (package_target,): 'pkg-fingerprint',
            (package_target_two,): 'pkg-two-fingerprint',
        }
        return fingerprints[tuple(targets)]

    monkeypatch.setattr(run_pydoclint, '_compute_fingerprint', _fake_fingerprint)
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda _root, batches: executed.append([list(batch) for batch in batches]) or 0,
    )

    assert run_pydoclint.run(path_args(package_target, package_target_two)) == 0
    assert executed == [[[package_target_two]]]
    assert _read_cache(tmp_path)['entries'] == {
        _cache_key(package_target): {'fingerprint': 'pkg-fingerprint'},
        _cache_key(package_target_two): {'fingerprint': 'pkg-two-fingerprint'},
    }
