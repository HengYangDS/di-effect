"""Tests for run_policy listing and execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.repo.policy.execution as policy_execution
import di_effect_tooling.repo.policy.listing as policy_listing
import di_effect_tooling.repo.policy.preflight_cache as policy_preflight_cache
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from tests._json import load_jsonl_documents
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


class _FakeEvidence:
    def __init__(self, evidence_dir=None):
        self.lines = []
        self.evidence_dir = evidence_dir
        self.latest = []
        self.closed = []

    def emit(self, line):  # noqa: ANN001
        self.lines.append(str(line))

    def run_command(self, _command, env=None, cwd=None):  # noqa: ANN001
        _ = (env, cwd)
        return 0

    def record_latest(self, name, extra=None):  # noqa: ANN001
        self.latest.append((name, extra))

    def close(self, status, exit_code):  # noqa: ANN001
        self.closed.append((status, exit_code))


def test_policy_list_compact_output_shows_summary_and_runnable_steps_only(monkeypatch):
    emitted = []
    monkeypatch.setattr(policy_listing, 'emit_line', emitted.append)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    policy_listing._print_steps(  # noqa: SLF001
        steps,
        changed_only=True,
        flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
        policy_mode='local',
        list_verbose=False,
    )
    assert any(line.startswith('Summary: run=1 skip=1 total=2') for line in emitted)
    assert any(line == '  [run] Run script policy' for line in emitted)
    assert not any('Skip docs policy' in line for line in emitted)
    assert not any('scripts/checks/check_script_private_access.py' in line for line in emitted)
    assert any(line.startswith('Tip: add --list-verbose') for line in emitted)


def test_policy_list_verbose_output_includes_skipped_steps_and_commands(monkeypatch):
    emitted = []
    monkeypatch.setattr(policy_listing, 'emit_line', emitted.append)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    policy_listing._print_steps(  # noqa: SLF001
        steps,
        changed_only=True,
        flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
        policy_mode='local',
        list_verbose=True,
    )
    assert any(line.startswith('[run] Run script policy') for line in emitted)
    assert any(line.startswith('[skip] Skip docs policy') for line in emitted)
    assert any('scripts/checks/check_script_private_access.py' in line for line in emitted)
    assert any('scripts/checks/check_doc_registry.py' in line for line in emitted)


def test_policy_list_payload_contains_summary_totals():
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
            'group_key': 'repo_structure',
            'group_order': 4,
            'sequence': 10,
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
            'group_key': 'repo_structure',
            'group_order': 4,
            'sequence': 11,
        },
    ]
    payload = policy_listing._list_steps_payload(  # noqa: SLF001
        steps,
        changed_only=True,
        flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
        policy_mode='local',
    )
    assert payload['summary']['run'] == 1
    assert payload['summary']['skip'] == 1
    assert payload['summary']['total'] == 2
    assert payload['summary']['groups'] == [
        {
            'group': 'Repo Structure',
            'run': 1,
            'skip': 1,
            'total': 2,
        }
    ]


def test_policy_execution_suppresses_skip_lines_without_verbose(tmp_path):
    evidence = _FakeEvidence()
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=False)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    exit_code, ran_any, _timings = policy_execution._run_steps(  # noqa: SLF001
        steps,
        args=args,
        env={},
        root=tmp_path,
        evidence=evidence,
        change_flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
    )
    assert exit_code == 0
    assert ran_any is True
    assert any('Policy group: Repo Structure (run=1, skip=1)' in line for line in evidence.lines)
    assert not any(line.startswith('Skipping ') for line in evidence.lines)


def test_policy_execution_emits_skip_lines_when_verbose(tmp_path):
    evidence = _FakeEvidence()
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=True)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    exit_code, ran_any, _timings = policy_execution._run_steps(  # noqa: SLF001
        steps,
        args=args,
        env={},
        root=tmp_path,
        evidence=evidence,
        change_flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
    )
    assert exit_code == 0
    assert ran_any is True
    assert any(line.startswith('Skipping Skip docs policy') for line in evidence.lines)


def test_policy_execution_parallel_readonly_enabled_by_default(monkeypatch):
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=False)
    monkeypatch.delenv('DI_EFFECT_POLICY_PARALLEL_READONLY', raising=False)
    assert policy_execution._parallel_readonly_enabled(args) is True  # noqa: SLF001


def test_policy_execution_parallel_readonly_enabled_in_full_mode(monkeypatch):
    args = SimpleNamespace(changed_only=False, policy_mode='full', verbose_output=False)
    monkeypatch.delenv('DI_EFFECT_POLICY_PARALLEL_READONLY', raising=False)
    assert policy_execution._parallel_readonly_enabled(args) is True  # noqa: SLF001


def test_policy_execution_parallel_readonly_classifier():
    assert (
        policy_execution._is_read_only_parallel_step(  # noqa: SLF001
            {
                'label': 'Check script literals',
                'command': [
                    'python',
                    '-m',
                    'scripts.checks.check_script_literals',
                    '--changed-only',
                ],
            }
        )
        is True
    )
    assert (
        policy_execution._is_read_only_parallel_step(  # noqa: SLF001
            {
                'label': 'Sync templates',
                'command': ['python', '-m', 'scripts.sync.sync_ci_templates'],
            }
        )
        is False
    )


def test_policy_execution_preflight_skip_avoids_sequential_process_spawn(tmp_path, monkeypatch):
    evidence = _FakeEvidence()
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=False)
    step = {
        'label': 'Check compat imports',
        'command': ['python', 'scripts/checks/check_compat_imports.py'],
        'requires': ['compat_imports'],
        'group': 'Repo Structure',
    }

    monkeypatch.setattr(policy_execution, '_parallel_readonly_enabled', lambda _args: False)
    monkeypatch.setattr(
        policy_preflight_cache,
        '_maybe_emit_preflight_cache_skip',
        lambda **kwargs: True,
    )
    monkeypatch.setattr(
        policy_execution,
        'run_labeled_command',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('run_labeled_command should not run on preflight cache hit')
        ),
    )

    exit_code, ran_any, timings = policy_execution._run_steps(  # noqa: SLF001
        [step],
        args=args,
        env={},
        root=tmp_path,
        evidence=evidence,
        change_flags={'compat_imports': True},
        changed_files=['scripts/checks/check_compat_imports.py'],
    )

    assert exit_code == 0
    assert ran_any is True
    assert len(timings) == 1
    assert timings[0]['label'] == 'Check compat imports'
    assert timings[0]['exit_code'] == 0


def test_policy_execution_preflight_skip_avoids_parallel_process_spawn(tmp_path, monkeypatch):
    evidence = _FakeEvidence()
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=False)
    step = {
        'label': 'Check module dependency contracts',
        'command': ['python', 'scripts/checks/check_module_dependency_contracts.py'],
        'requires': ['packages', 'config'],
        'group': 'Repo Structure',
    }

    monkeypatch.setattr(
        policy_preflight_cache,
        '_maybe_emit_preflight_cache_skip',
        lambda **kwargs: True,
    )
    monkeypatch.setattr(
        policy_execution,
        'run_labeled_command',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('run_labeled_command should not run on preflight cache hit')
        ),
    )

    exit_code, ran_any, timings = policy_execution._run_steps(  # noqa: SLF001
        [step],
        args=args,
        env={},
        root=tmp_path,
        evidence=evidence,
        change_flags={'packages': True, 'config': True},
        changed_files=['packages/demo/src/demo.py'],
    )

    assert exit_code == 0
    assert ran_any is True
    assert len(timings) == 1
    assert timings[0]['label'] == 'Check module dependency contracts'
    assert timings[0]['exit_code'] == 0


def test_import_boundary_contracts_preflight_cache_hit_uses_step_env_manifest(
    tmp_path, monkeypatch
):
    from scripts.checks import check_import_boundary_contracts as import_boundary_contracts

    manifest = tmp_path / 'changed-files.txt'
    scoped_file = tmp_path / 'scripts' / 'runner.py'
    ignored_file = tmp_path / 'tools' / 'ignored.py'
    scoped_file.parent.mkdir(parents=True, exist_ok=True)
    ignored_file.parent.mkdir(parents=True, exist_ok=True)
    scoped_file.write_text('VALUE = 1\n', encoding='utf-8')
    ignored_file.write_text('VALUE = 2\n', encoding='utf-8')
    manifest.write_text('scripts/runner.py\n', encoding='utf-8')

    monkeypatch.setattr(
        import_boundary_contracts,
        '_compute_fingerprint',
        lambda *args, **kwargs: 'abc',
    )
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            import_boundary_contracts._cache_key([scoped_file]): {'fingerprint': 'abc'}  # noqa: SLF001
        },
    )

    step = {'command': ['python', 'scripts/checks/check_import_boundary_contracts.py']}
    step_env = {
        import_boundary_contracts.CACHE_ENV: '1',
        'DI_EFFECT_CHANGED_FILES_MANIFEST': str(manifest),
    }

    assert (
        policy_preflight_cache._import_boundary_contracts_preflight_cache_hit(  # noqa: SLF001
            tmp_path,
            step,
            step_env,
        )
        is True
    )


def test_import_boundary_contracts_preflight_skip_emits_cache_hit(tmp_path, monkeypatch):
    evidence = _FakeEvidence()

    monkeypatch.setattr(
        policy_preflight_cache,
        '_import_boundary_contracts_preflight_cache_hit',
        lambda *_args, **_kwargs: True,
    )

    assert (
        policy_preflight_cache._maybe_emit_preflight_cache_skip(  # noqa: SLF001
            label='Check import boundary contracts',
            step={'command': ['python', 'scripts/checks/check_import_boundary_contracts.py']},
            step_env={},
            root=tmp_path,
            evidence=evidence,
        )
        is True
    )
    assert 'Import boundary contracts skipped: cache hit.' in evidence.lines


def test_compat_imports_preflight_cache_hit_prefers_repo_state(tmp_path, monkeypatch):
    compat_imports = policy_preflight_cache.compat_imports_logic

    target = tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / 'protocols.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('from typing_extensions import Protocol\n', encoding='utf-8')

    monkeypatch.setattr(
        compat_imports,
        'compute_compat_repo_state',
        lambda *args, **kwargs: {'head': 'abc', 'dirty': 'def'},
    )
    monkeypatch.setattr(
        compat_imports,
        'compute_fingerprint',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('compute_fingerprint should not run on repo-state cache hit')
        ),
    )
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            compat_imports.cache_key([target.resolve()]): {
                'fingerprint': 'stale',
                'repo_state': {'head': 'abc', 'dirty': 'def'},
            }
        },
    )

    step = {
        'command': [
            'python',
            'scripts/checks/check_compat_imports.py',
            'packages/pkg-demo/src/pkg_demo/protocols.py',
        ],
    }
    step_env = {policy_preflight_cache.compat_imports_state.CACHE_ENV: '1'}

    assert (
        policy_preflight_cache._compat_imports_preflight_cache_hit(tmp_path, step, step_env) is True
    )  # noqa: SLF001


def test_pydoclint_preflight_cache_hit_uses_batch_entries(tmp_path, monkeypatch):
    from scripts.run import run_pydoclint

    package_target = 'packages/demo/src/di_effect_demo/api.py'
    script_target = 'scripts/checks/check_demo.py'
    package_file = tmp_path / Path(package_target)
    script_file = tmp_path / Path(script_target)
    package_file.parent.mkdir(parents=True, exist_ok=True)
    script_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    script_file.write_text('VALUE = 2\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'pydoclint': {'style': 'google'}}})

    package_fingerprint = run_pydoclint._compute_fingerprint(tmp_path, [package_target])  # noqa: SLF001
    script_fingerprint = run_pydoclint._compute_fingerprint(tmp_path, [script_target])  # noqa: SLF001
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            run_pydoclint._cache_key([package_target]): {'fingerprint': package_fingerprint},  # noqa: SLF001
            run_pydoclint._cache_key([script_target]): {'fingerprint': script_fingerprint},  # noqa: SLF001
        },
    )

    step = {
        'command': ['python', 'scripts/run/run_pydoclint.py', package_target, script_target],
    }
    step_env = {run_pydoclint.CACHE_ENV: '1'}

    assert policy_preflight_cache._pydoclint_preflight_cache_hit(tmp_path, step, step_env) is True  # noqa: SLF001


def test_mypy_preflight_cache_hit_uses_batch_entries(tmp_path, monkeypatch):
    from scripts.run import run_mypy

    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target
    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.12'}}})

    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)

    fingerprint = run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [target],
        python_exe=current_python,
        python_version=(3, 12),
        env={},
    )
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            run_mypy._cache_key([target]): {'fingerprint': fingerprint}  # noqa: SLF001
        },
    )

    step = {
        'command': ['python', 'scripts/run/run_mypy.py', target],
    }
    step_env = {run_mypy.CACHE_ENV: '1'}

    assert policy_preflight_cache._mypy_preflight_cache_hit(tmp_path, step, step_env) is True  # noqa: SLF001


def test_mypy_preflight_cache_hit_uses_typed_ast_fallback_target(tmp_path, monkeypatch):
    from scripts.run import run_mypy

    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target
    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.6'}}})

    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.6')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_has_typed_ast', lambda _python_exe: False)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)

    fingerprint = run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [target],
        python_exe=current_python,
        python_version=(3, 8),
        env={},
    )
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            run_mypy._cache_key([target]): {'fingerprint': fingerprint}  # noqa: SLF001
        },
    )

    step = {
        'command': ['python', 'scripts/run/run_mypy.py', target],
    }
    step_env = {
        run_mypy.CACHE_ENV: '1',
        run_mypy.MYPY_TYPED_AST_FALLBACK_ENV: '1',
    }

    assert policy_preflight_cache._mypy_preflight_cache_hit(tmp_path, step, step_env) is True  # noqa: SLF001


def test_docstring_coverage_preflight_cache_hit_uses_scoped_key(tmp_path, monkeypatch):
    from scripts.run import run_docstr_coverage

    config_path = tmp_path / '.config' / 'lint' / 'python' / 'docstr-coverage-strict.yaml'
    target = Path('packages/demo.py')
    target_file = tmp_path / target
    output_file = tmp_path / 'var' / 'reports' / 'quality' / 'docstr-coverage.txt'
    config_path.parent.mkdir(parents=True, exist_ok=True)
    target_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('exclude: tests\n', encoding='utf-8')
    target_file.write_text('VALUE = 1\n', encoding='utf-8')
    output_file.write_text('cached\n', encoding='utf-8')

    monkeypatch.setattr(run_docstr_coverage, 'SCRIPT_ROOT', tmp_path)
    monkeypatch.setattr(run_docstr_coverage, 'DEFAULT_OUTPUT', output_file)
    monkeypatch.setattr(run_docstr_coverage, 'ensure_output_file', lambda _path: output_file)
    monkeypatch.setattr(
        run_docstr_coverage,
        'resolve_config_path',
        lambda _config, root=None: config_path,
    )
    fingerprint = run_docstr_coverage._compute_fingerprint(config_path, [target], tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            run_docstr_coverage._cache_key(config_path, [target]): {'fingerprint': fingerprint}  # noqa: SLF001
        },
    )

    step = {
        'command': [
            'python',
            'scripts/run/run_docstr_coverage.py',
            '--docstr-config',
            '.config/lint/python/docstr-coverage-strict.yaml',
            str(target),
        ],
    }
    step_env = {run_docstr_coverage.DOCSTR_COVERAGE_CACHE_ENABLE_ENV: '1'}

    assert (
        policy_preflight_cache._docstring_coverage_preflight_cache_hit(tmp_path, step, step_env)  # noqa: SLF001
        is True
    )


def test_package_import_contracts_preflight_cache_hit(tmp_path, monkeypatch):
    package_import_contracts = policy_preflight_cache.package_import_contracts_logic

    package_dir = tmp_path / 'packages' / 'di-effect-cli'
    src_file = package_dir / 'src' / 'di_effect_cli' / '__init__.py'
    src_file.parent.mkdir(parents=True, exist_ok=True)
    src_file.write_text('print("ok")\n', encoding='utf-8')
    write_toml_mapping(
        package_dir / 'pyproject.toml',
        {
            'project': {
                'name': 'di-effect-cli',
                'version': '0.1.0',
                'dependencies': [],
            }
        },
    )

    script_path = tmp_path / 'scripts/checks/check_package_import_contracts.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('# test script\n', encoding='utf-8')

    fingerprint = package_import_contracts.compute_fingerprint(
        tmp_path,
        [package_dir],
        input_paths=policy_preflight_cache.package_import_contracts_state.PACKAGE_IMPORT_CONTRACTS_CACHE_INPUT_PATHS,
        script_path=script_path,
    )
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            package_import_contracts.cache_key([package_dir]): {'fingerprint': fingerprint}
        },
    )

    step = {
        'command': [
            'python',
            'scripts/checks/check_package_import_contracts.py',
            'packages/di-effect-cli/src/di_effect_cli/__init__.py',
        ],
    }
    step_env = {policy_preflight_cache.package_import_contracts_state.CACHE_ENV: '1'}

    assert (
        policy_preflight_cache._package_import_contracts_preflight_cache_hit(  # noqa: SLF001
            tmp_path,
            step,
            step_env,
        )
        is True
    )


def test_openspec_artifact_paths_preflight_cache_hit(tmp_path, monkeypatch):
    from scripts.checks import check_openspec_artifact_paths as openspec_artifact_paths

    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('canonical path\n', encoding='utf-8')

    fingerprint = openspec_artifact_paths._compute_fingerprint(tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        policy_preflight_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            openspec_artifact_paths._CACHE_KEY: {'fingerprint': fingerprint}  # noqa: SLF001
        },
    )

    step = {'command': ['python', 'scripts/checks/check_openspec_artifact_paths.py']}
    step_env = {openspec_artifact_paths.CACHE_ENV: '1'}

    assert (
        policy_preflight_cache._openspec_artifact_paths_preflight_cache_hit(  # noqa: SLF001
            tmp_path,
            step,
            step_env,
        )
        is True
    )


def test_policy_timing_summary_reports_wall_and_step_sum():
    evidence = _FakeEvidence()

    policy_execution._emit_timing_summary(  # noqa: SLF001
        evidence,
        [
            {'label': 'Check script literals', 'seconds': 0.5, 'exit_code': 0},
            {'label': 'Check compat imports', 'seconds': 0.5, 'exit_code': 0},
        ],
        wall_seconds=0.55,
    )

    assert any('wall=0.55s step_sum=1.00s across 2 step(s).' in line for line in evidence.lines)


def test_policy_timing_telemetry_writes_jsonl(tmp_path, monkeypatch):
    evidence = _FakeEvidence()
    events = tmp_path / 'policy-timing.jsonl'
    monkeypatch.setenv('DI_EFFECT_POLICY_TIMING_EVENTS', str(events))
    code = policy_execution._record_timing_telemetry(  # noqa: SLF001
        evidence=evidence,
        root=tmp_path,
        policy_mode='local',
        changed_only=True,
        timings=[{'label': 'Check script literals', 'seconds': 0.5, 'exit_code': 0}],
        exit_code=0,
    )
    assert code == 0
    lines = events.read_text(encoding='utf-8').splitlines()
    assert len(lines) == 1
    payload = parse_json_mapping_text(lines[0])
    assert payload['event'] == 'policy_timing'
    assert payload['policy_mode'] == 'local'
    assert payload['changed_only'] is True
    assert payload['step_count'] == 1
    assert payload['total_seconds'] == 0.5
    assert payload['wall_seconds'] == 0.5
    assert payload['budget_exceeded'] is False


def test_policy_timing_telemetry_can_enforce_budget(tmp_path, monkeypatch):
    evidence = _FakeEvidence()
    events = tmp_path / 'policy-timing.jsonl'
    monkeypatch.setenv('DI_EFFECT_POLICY_TIMING_EVENTS', str(events))
    monkeypatch.setenv('DI_EFFECT_POLICY_PERF_ENFORCE', '1')
    monkeypatch.setenv('DI_EFFECT_POLICY_LOCAL_BUDGET_SECONDS', '0.2')
    code = policy_execution._record_timing_telemetry(  # noqa: SLF001
        evidence=evidence,
        root=tmp_path,
        policy_mode='local',
        changed_only=False,
        timings=[{'label': 'Check script literals', 'seconds': 0.5, 'exit_code': 0}],
        exit_code=0,
    )
    assert code == 2
    assert any('budget exceeded' in line.lower() for line in evidence.lines)


def test_policy_timing_telemetry_uses_wall_time_for_budget(tmp_path, monkeypatch):
    evidence = _FakeEvidence()
    events = tmp_path / 'policy-timing.jsonl'
    monkeypatch.setenv('DI_EFFECT_POLICY_TIMING_EVENTS', str(events))
    monkeypatch.setenv('DI_EFFECT_POLICY_LOCAL_BUDGET_SECONDS', '0.6')
    code = policy_execution._record_timing_telemetry(  # noqa: SLF001
        evidence=evidence,
        root=tmp_path,
        policy_mode='local',
        changed_only=False,
        timings=[
            {'label': 'Check script literals', 'seconds': 0.5, 'exit_code': 0},
            {'label': 'Check compat imports', 'seconds': 0.5, 'exit_code': 0},
        ],
        wall_seconds=0.55,
        exit_code=0,
    )

    assert code == 0
    payload = load_jsonl_documents(events)[0]
    assert payload['total_seconds'] == 1.0
    assert payload['wall_seconds'] == 0.55
    assert payload['budget_exceeded'] is False
    assert not any('budget exceeded' in line.lower() for line in evidence.lines)
