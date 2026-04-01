"""Tests for scripts.checks.check_import_boundary_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.git.commands as git_commands
from scripts.checks import check_import_boundary_contracts as module

# ============================================================================
# Helpers
# ============================================================================


@pytest.fixture(autouse=True)
def _clear_changed_scope(monkeypatch):
    git_commands._MANIFEST_CACHE = ('', None, None)  # noqa: SLF001
    monkeypatch.delenv('DI_EFFECT_CHANGED_FILES_MANIFEST', raising=False)


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_internal_module_boundary_violations_flags_forbidden_import(tmp_path: Path):
    _write(tmp_path / 'scripts' / 'runner.py', 'import di_effect_core.injector.plan_ops\n')

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any('scripts/runner.py:1' in item for item in violations)
    assert any('di_effect_core.injector.plan_ops' in item for item in violations)


def test_collect_internal_module_boundary_violations_skips_exempt_paths(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'runtime.py',
        'import di_effect_core.injector.plan_ops\n',
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_collect_internal_module_boundary_violations_flags_shadowing(tmp_path: Path):
    _write(
        tmp_path / 'tools' / 'shadow.py',
        'def Result():\n    return 1\n\nInjector = object()\n',
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any('function "Result" shadows core primitive' in item for item in violations)
    assert any('assignment "Injector" shadows core primitive' in item for item in violations)


def test_collect_source_scope_violations_flags_disallowed_package(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_tooling\nimport di_effect_governance\n',
    )
    monkeypatch.setattr(
        module,
        '_ORDERED_SOURCE_SCOPE_ROWS',
        [SimpleNamespace(path_prefix='scripts/', source_scope_id='act:repo-scripts')],
    )
    monkeypatch.setattr(
        module, '_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX', {'scripts/': {'di-effect-tooling'}}
    )
    monkeypatch.setattr(module, 'IMPORT_BOUNDARY_SCAN_ROOTS', ('scripts',))

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert len(violations) == 1
    assert 'di-effect-governance' in violations[0]
    assert 'act:repo-scripts' in violations[0]


def test_collect_source_scope_violations_flags_missing_scope(tmp_path: Path, monkeypatch):
    _write(tmp_path / 'scripts' / 'runner.py', 'import di_effect_tooling\n')
    monkeypatch.setattr(module, '_ORDERED_SOURCE_SCOPE_ROWS', [])
    monkeypatch.setattr(module, '_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX', {})
    monkeypatch.setattr(module, 'IMPORT_BOUNDARY_SCAN_ROOTS', ('scripts',))

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'scripts/runner.py:1: source scope is undefined; update import_boundary_contracts.toml [source_scope]'
    ]


def test_collect_internal_module_boundary_violations_scopes_to_manifest_files(
    tmp_path: Path,
    monkeypatch,
):
    manifest = tmp_path / 'changed-files.txt'
    _write(tmp_path / 'scripts' / 'runner.py', 'import di_effect_core.injector.plan_ops\n')
    _write(tmp_path / 'tools' / 'ignored.py', 'def Result():\n    return 1\n')
    manifest.write_text('scripts/runner.py\n', encoding='utf-8')
    git_commands._MANIFEST_CACHE = ('', None, None)  # noqa: SLF001
    monkeypatch.setenv('DI_EFFECT_CHANGED_FILES_MANIFEST', str(manifest))
    monkeypatch.setattr(module, 'IMPORT_BOUNDARY_SCAN_ROOTS', ('scripts', 'tools'))

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any('scripts/runner.py:1' in item for item in violations)
    assert not any('tools/ignored.py' in item for item in violations)


def test_collect_source_scope_violations_scopes_to_manifest_files(tmp_path: Path, monkeypatch):
    manifest = tmp_path / 'changed-files.txt'
    _write(tmp_path / 'scripts' / 'runner.py', 'import di_effect_tooling\n')
    _write(tmp_path / 'tools' / 'blocked.py', 'import di_effect_governance\n')
    manifest.write_text('scripts/runner.py\n', encoding='utf-8')
    git_commands._MANIFEST_CACHE = ('', None, None)  # noqa: SLF001
    monkeypatch.setenv('DI_EFFECT_CHANGED_FILES_MANIFEST', str(manifest))
    monkeypatch.setattr(
        module,
        '_ORDERED_SOURCE_SCOPE_ROWS',
        [
            SimpleNamespace(path_prefix='scripts/', source_scope_id='act:repo-scripts'),
            SimpleNamespace(path_prefix='tools/', source_scope_id='act:repo-tools'),
        ],
    )
    monkeypatch.setattr(
        module,
        '_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX',
        {
            'scripts/': {'di-effect-tooling'},
            'tools/': {'di-effect-tooling'},
        },
    )
    monkeypatch.setattr(module, 'IMPORT_BOUNDARY_SCAN_ROOTS', ('scripts', 'tools'))

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_main_collects_both_violation_sets_in_single_read_pass(tmp_path: Path, monkeypatch):
    read_calls = []
    _write(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_core.injector.plan_ops\nimport di_effect_governance\n',
    )
    original_read_text = module.read_text

    def _counting_read_text(*args, **kwargs):  # noqa: ANN001
        read_calls.append(args[0])
        return original_read_text(*args, **kwargs)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'read_text', _counting_read_text)
    monkeypatch.setattr(module, 'emit_report', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        module,
        '_ORDERED_SOURCE_SCOPE_ROWS',
        [SimpleNamespace(path_prefix='scripts/', source_scope_id='act:repo-scripts')],
    )
    monkeypatch.setattr(
        module,
        '_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX',
        {'scripts/': {'di-effect-tooling'}},
    )
    monkeypatch.setattr(module, 'IMPORT_BOUNDARY_SCAN_ROOTS', ('scripts',))

    exit_code = module.main()

    assert exit_code == 1
    assert read_calls == [tmp_path / 'scripts' / 'runner.py']


def test_main_emits_structured_failure_report(monkeypatch, tmp_path: Path):
    reports = []
    internal = ['scripts/runner.py:1: forbidden core-internal module import']
    source_scope = ['scripts/runner.py:2: import boundary contract violation']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda root, boundary_files=None: (internal, source_scope),
    )
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(internal, source_scope),  # noqa: SLF001
            {
                'level': 'error',
                'report_type': 'import_boundary_contracts',
                'report_title': 'Import boundary contracts',
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    internal_violations=internal,
                    source_scope_violations=source_scope,
                ),
            },
        )
    ]


def test_main_emits_success_when_boundary_checks_are_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda root, boundary_files=None: ([], []),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Import boundary contracts passed.']


def test_main_skips_on_cache_hit(monkeypatch, tmp_path: Path):
    boundary_file = tmp_path / 'scripts' / 'runner.py'
    messages = []

    _write(boundary_file, 'import di_effect_tooling\n')
    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_boundary_files', lambda root, env=None: [boundary_file])
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {
            module._cache_key([boundary_file]): {'fingerprint': 'abc'}  # noqa: SLF001
        },
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_collect_boundary_violations should not run on cache hit')
        ),
    )

    assert module.main() == 0
    assert messages == ['Import boundary contracts skipped: cache hit.']


def test_main_only_caches_success(monkeypatch, tmp_path: Path):
    boundary_file = tmp_path / 'scripts' / 'runner.py'
    saved = []

    _write(boundary_file, 'import di_effect_tooling\n')
    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_boundary_files', lambda root, env=None: [boundary_file])
    monkeypatch.setattr(module, 'load_cache_entries', lambda *args, **kwargs: {})  # noqa: SLF001
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(module, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_report', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_check_success', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda *_args, **_kwargs: (['scripts/runner.py:1: violation'], []),
    )

    assert module.main() == 1
    assert saved == []

    monkeypatch.setattr(module, '_collect_boundary_violations', lambda *_args, **_kwargs: ([], []))

    assert module.main() == 0
    assert len(saved) == 1
    assert saved[0]['entries'][module._cache_key([boundary_file])] == {'fingerprint': 'abc'}  # noqa: SLF001
