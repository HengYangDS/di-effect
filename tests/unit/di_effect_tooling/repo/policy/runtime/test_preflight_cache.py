"""Tests for policy runtime preflight cache owners."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core as cache_hit_core
import di_effect_tooling.repo.policy.runtime.preflight.cache_hits.entrypoints as cache_hit_entrypoints
import di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model as cache_hit_model
import di_effect_tooling.repo.policy.runtime.preflight_cache as preflight_cache
import di_effect_tooling.repo.policy.runtime.step_policy.preflight as step_policy_preflight
import di_effect_tooling.repo.policy.runtime.step_policy.step as step_policy_step
import tests._policy_preflight_cache_fixtures as _policy_preflight_cache_fixtures
from di_effect_tooling.cli.runtime.cache import load_cache_entries
from di_effect_tooling.cli.runtime.cache import resolve_cache_path
from tests._namespace import TestNamespace
from tests._tooling_output_capture import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_resolve_probe_payload_requires_enabled_binding_and_tokens() -> None:
    spec = cache_hit_model.PythonEntryPointProbeSpec(
        binding=_policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=1),
        module='demo.module',
        required_payload_tokens=('--check',),
    )
    step = {
        'command': ['python', '-m', 'demo.module', '--check', 'docs/guide.md'],
    }

    assert cache_hit_entrypoints.resolve_probe_payload(step, {}, spec=spec) is None
    assert (
        cache_hit_entrypoints.resolve_probe_payload(
            {'command': ['python', '-m', 'demo.module', 'docs/guide.md']},
            {'DI_EFFECT_DEMO_CACHE': '1'},
            spec=spec,
        )
        is None
    )
    assert cache_hit_entrypoints.resolve_probe_payload(
        step,
        {'DI_EFFECT_DEMO_CACHE': '1'},
        spec=spec,
    ) == ['--check', 'docs/guide.md']


def test_resolve_probe_payload_accepts_command_plane_root_command() -> None:
    spec = cache_hit_model.PythonEntryPointProbeSpec(
        binding=_policy_preflight_cache_fixtures.preflight_cache_binding(
            cache_env_name='DI_EFFECT_PYDOCLINT_CACHE',
            cache_path_env_name='DI_EFFECT_PYDOCLINT_CACHE_PATH',
            default_cache_path=Path('var/cache/quality/pydoclint.json'),
            cache_version=1,
        ),
        module='di_effect_tooling.python.cli.pydoclint',
    )

    assert cache_hit_entrypoints.resolve_probe_payload(
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'pydoclint',
                'packages/demo.py',
            ],
        },
        {'DI_EFFECT_PYDOCLINT_CACHE': '1'},
        spec=spec,
    ) == ['packages/demo.py']


def test_resolve_probe_payload_accepts_command_plane_bound_runtime_module() -> None:
    spec = cache_hit_model.PythonEntryPointProbeSpec(
        binding=_policy_preflight_cache_fixtures.preflight_cache_binding(
            cache_env_name='DI_EFFECT_MYPY_CACHE',
            cache_path_env_name='DI_EFFECT_MYPY_CACHE_PATH',
            default_cache_path=Path('var/cache/quality/mypy.json'),
            cache_version=1,
        ),
        module='di_effect_tooling.python.cli.mypy.control',
    )

    assert cache_hit_entrypoints.resolve_probe_payload(
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'mypy',
                '--no-daemon',
            ],
        },
        {'DI_EFFECT_MYPY_CACHE': '1'},
        spec=spec,
    ) == ['--no-daemon']


def test_probe_spec_from_authority_supports_named_cache_fields() -> None:
    authority = TestNamespace(
        cache_env='DI_EFFECT_DEMO_CACHE',
        cache_path_env='DI_EFFECT_DEMO_CACHE_PATH',
        default_cache_path=Path('var/cache/demo.json'),
        cache_version=3,
    )

    spec = cache_hit_model.PythonEntryPointProbeSpec.from_authority(
        authority,
        module='demo.module',
        required_payload_tokens=('--check',),
        cache_env_attr='cache_env',
        cache_path_env_attr='cache_path_env',
        default_cache_path_attr='default_cache_path',
        cache_version_attr='cache_version',
    )

    assert spec.module == 'demo.module'
    assert spec.required_payload_tokens == ('--check',)
    assert spec.binding == _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=3)


def test_command_payload_rejects_retired_repo_commands_script_paths() -> None:
    payload = cache_hit_entrypoints._command_payload_after_python_entrypoint(
        [
            'python',
            'di_effect_tooling/repo/commands/checks/demo.py',
            '--check',
        ],
        module='di_effect_tooling.repo.commands.checks.demo',
    )

    assert payload is None


def test_resolve_bound_cache_entries_uses_binding_authority(tmp_path: Path) -> None:
    calls = {}

    def _load_entries(path: Path, *, expected_version: int) -> dict:
        calls['path'] = path
        calls['expected_version'] = expected_version
        return {'ok': True}

    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)

    loaded = cache_hit_core.resolve_bound_cache_entries(
        tmp_path,
        {'DI_EFFECT_DEMO_CACHE_PATH': str(tmp_path / 'custom.json')},
        binding=binding,
        load_entries=_load_entries,
    )

    assert loaded == {'ok': True}
    assert calls == {
        'path': (tmp_path / 'custom.json').resolve(),
        'expected_version': 7,
    }


def test_resolve_bound_cache_entries_memoizes_stable_cache_file(tmp_path: Path) -> None:
    cache_path = tmp_path / 'custom.json'
    cache_path.write_text('{}\n', encoding='utf-8')
    calls = {'count': 0}

    def _load_entries(path: Path, *, expected_version: int) -> dict:
        calls['count'] += 1
        return {'path': path.as_posix(), 'version': expected_version}

    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)
    step_env = {'DI_EFFECT_DEMO_CACHE_PATH': str(cache_path)}

    assert cache_hit_core.resolve_bound_cache_entries(
        tmp_path,
        step_env,
        binding=binding,
        load_entries=_load_entries,
    ) == {'path': cache_path.resolve().as_posix(), 'version': 7}
    assert cache_hit_core.resolve_bound_cache_entries(
        tmp_path,
        step_env,
        binding=binding,
        load_entries=_load_entries,
    ) == {'path': cache_path.resolve().as_posix(), 'version': 7}
    assert calls == {'count': 1}


def test_resolve_bound_cache_entries_uses_root_relative_env_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / 'repo'
    cwd = tmp_path / 'cwd'
    root.mkdir()
    cwd.mkdir()
    calls = {}

    def _load_entries(path: Path, *, expected_version: int) -> dict:
        calls['path'] = path
        calls['expected_version'] = expected_version
        return {'ok': True}

    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)
    monkeypatch.chdir(cwd)

    loaded = cache_hit_core.resolve_bound_cache_entries(
        root,
        {'DI_EFFECT_DEMO_CACHE_PATH': 'var/cache/demo.json'},
        binding=binding,
        load_entries=_load_entries,
    )

    assert loaded == {'ok': True}
    assert calls == {
        'path': (root / 'var/cache/demo.json').resolve(),
        'expected_version': 7,
    }


def test_bound_cache_entry_matches_uses_binding_authority(tmp_path: Path) -> None:
    calls = {}
    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)

    def _load_entries(path: Path, *, expected_version: int) -> dict:
        calls['path'] = path
        calls['expected_version'] = expected_version
        return {'demo': {'fingerprint': 'fresh'}}

    assert cache_hit_core.bound_cache_entry_matches(
        tmp_path,
        {'DI_EFFECT_DEMO_CACHE_PATH': str(tmp_path / 'custom.json')},
        binding=binding,
        load_entries=_load_entries,
        key='demo',
        fingerprint='fresh',
    )
    assert calls == {
        'path': (tmp_path / 'custom.json').resolve(),
        'expected_version': 7,
    }


def test_bound_cache_entry_matches_emits_match_diagnostic(
    caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)
    cache_path = tmp_path / 'custom.json'

    def _load_entries(_path: Path, *, expected_version: int) -> dict:
        assert expected_version == 7
        return {'demo': {'fingerprint': 'fresh'}}

    assert cache_hit_core.bound_cache_entry_matches(
        tmp_path,
        {
            'DI_EFFECT_DEMO_CACHE_PATH': str(cache_path),
            'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1',
        },
        binding=binding,
        load_entries=_load_entries,
        key='demo',
        fingerprint='fresh',
    )

    assert (
        'Preflight cache match diagnostic: key=demo path=custom.json entries=1 '
        'load_reason=custom_loader cache_version=unchecked expected_version=7 '
        'key_present=yes cached_fingerprint=fresh expected_fingerprint=fresh '
        'outputs=unchecked hit=yes reason=match.' in caplog.text
    )


def test_bound_cache_entry_matches_reports_missing_key(
    caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)
    cache_path = tmp_path / 'custom.json'

    def _load_entries(_path: Path, *, expected_version: int) -> dict:
        assert expected_version == 7
        return {}

    assert not cache_hit_core.bound_cache_entry_matches(
        tmp_path,
        {
            'DI_EFFECT_DEMO_CACHE_PATH': str(cache_path),
            'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1',
        },
        binding=binding,
        load_entries=_load_entries,
        key='demo',
        fingerprint='fresh',
    )

    assert (
        'Preflight cache match diagnostic: key=demo path=custom.json entries=0 '
        'load_reason=custom_loader cache_version=unchecked expected_version=7 '
        'key_present=no cached_fingerprint=none expected_fingerprint=fresh '
        'outputs=unchecked hit=no reason=key_missing.' in caplog.text
    )


def test_bound_cache_entry_matches_reports_standard_cache_version_mismatch(
    caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)
    cache_path = tmp_path / 'custom.json'
    _policy_preflight_cache_fixtures.write_preflight_cache_hit(
        cache_path,
        version=6,
        key='demo',
    )

    assert not cache_hit_core.bound_cache_entry_matches(
        tmp_path,
        {
            'DI_EFFECT_DEMO_CACHE_PATH': str(cache_path),
            'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1',
        },
        binding=binding,
        load_entries=load_cache_entries,
        key='demo',
        fingerprint='fresh',
    )

    assert (
        'Preflight cache match diagnostic: key=demo path=custom.json entries=0 '
        'load_reason=version_mismatch cache_version=6 expected_version=7 '
        'key_present=no cached_fingerprint=none expected_fingerprint=fresh '
        'outputs=unchecked hit=no reason=key_missing.' in caplog.text
    )


def test_bound_cache_entry_matches_reports_root_relative_standard_cache_path(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    cwd = tmp_path / 'cwd'
    cache_path = root / 'var/cache/demo.json'
    cwd.mkdir()
    _policy_preflight_cache_fixtures.write_preflight_cache_hit(
        cache_path,
        version=7,
        key='demo',
    )
    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)
    monkeypatch.chdir(cwd)

    assert cache_hit_core.bound_cache_entry_matches(
        root,
        {
            'DI_EFFECT_DEMO_CACHE_PATH': 'var/cache/demo.json',
            'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1',
        },
        binding=binding,
        load_entries=load_cache_entries,
        key='demo',
        fingerprint='fresh',
    )

    assert (
        'Preflight cache match diagnostic: key=demo path=var/cache/demo.json entries=1 '
        'load_reason=ok cache_version=7 expected_version=7 '
        'key_present=yes cached_fingerprint=fresh expected_fingerprint=fresh '
        'outputs=unchecked hit=yes reason=match.' in caplog.text
    )


def test_bound_cache_entry_matches_uses_declared_repo_root_cache_path(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / 'repo'
    policy_root = repo_root / 'packages/di-effect-tooling'
    cache_path = repo_root / 'var/cache/demo.json'
    policy_root.mkdir(parents=True)
    _policy_preflight_cache_fixtures.write_preflight_cache_hit(
        cache_path,
        version=7,
        key='demo',
    )
    binding = _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=7)
    monkeypatch.setenv('DI_EFFECT_REPO_ROOT', str(repo_root))

    assert cache_hit_core.bound_cache_entry_matches(
        policy_root,
        {
            'DI_EFFECT_DEMO_CACHE_PATH': 'var/cache/demo.json',
            'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1',
        },
        binding=binding,
        load_entries=load_cache_entries,
        key='demo',
        fingerprint='fresh',
    )

    assert (
        'Preflight cache match diagnostic: key=demo path=var/cache/demo.json entries=1 '
        'load_reason=ok cache_version=7 expected_version=7 '
        'key_present=yes cached_fingerprint=fresh expected_fingerprint=fresh '
        'outputs=unchecked hit=yes reason=match.' in caplog.text
    )


def test_runtime_cache_resolve_cache_path_uses_root_relative_env_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / 'repo'
    cwd = tmp_path / 'cwd'
    root.mkdir()
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE_PATH', 'var/cache/demo.json')

    assert (
        resolve_cache_path(
            root=root,
            value=None,
            env_name='DI_EFFECT_DEMO_CACHE_PATH',
            default_path=Path('var/cache/default.json'),
        )
        == (root / 'var/cache/demo.json').resolve()
    )


def test_runtime_cache_resolve_cache_path_uses_declared_repo_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo_root = tmp_path / 'repo'
    policy_root = repo_root / 'packages/di-effect-tooling'
    policy_root.mkdir(parents=True)
    monkeypatch.setenv('DI_EFFECT_REPO_ROOT', str(repo_root))
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE_PATH', 'var/cache/demo.json')

    assert (
        resolve_cache_path(
            root=policy_root,
            value=None,
            env_name='DI_EFFECT_DEMO_CACHE_PATH',
            default_path=Path('var/cache/default.json'),
        )
        == (repo_root / 'var/cache/demo.json').resolve()
    )


def test_runtime_cache_resolve_default_path_uses_declared_repo_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo_root = tmp_path / 'repo'
    policy_root = repo_root / 'packages/di-effect-tooling'
    policy_root.mkdir(parents=True)
    monkeypatch.setenv('DI_EFFECT_REPO_ROOT', str(repo_root))

    assert (
        resolve_cache_path(
            root=policy_root,
            value=None,
            env_name='DI_EFFECT_DEMO_CACHE_PATH',
            default_path=Path('var/cache/default.json'),
        )
        == (repo_root / 'var/cache/default.json').resolve()
    )


def test_runtime_cache_resolve_default_path_ignores_unrelated_declared_repo_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo_root = tmp_path / 'repo'
    isolated_root = tmp_path / 'isolated'
    repo_root.mkdir()
    isolated_root.mkdir()
    monkeypatch.setenv('DI_EFFECT_REPO_ROOT', str(repo_root))

    assert (
        resolve_cache_path(
            root=isolated_root,
            value=None,
            env_name='DI_EFFECT_DEMO_CACHE_PATH',
            default_path=Path('var/cache/default.json'),
        )
        == (isolated_root / 'var/cache/default.json').resolve()
    )


def test_entrypoint_cache_hit_emits_payload_diagnostic(
    caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    spec = cache_hit_model.PythonEntryPointProbeSpec(
        binding=_policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=1),
        module='demo.module',
    )

    hit = cache_hit_entrypoints.entrypoint_cache_hit(
        tmp_path,
        {'command': ['python', '-m', 'other.module']},
        {'DI_EFFECT_DEMO_CACHE': '1', 'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1'},
        spec=spec,
        load_entries=_policy_preflight_cache_fixtures.fail_if_called(
            'payload miss should not load cache entries'
        ),
        key='demo',
        fingerprint=lambda _root: 'fresh',
    )

    assert hit is False
    assert (
        'Preflight cache payload diagnostic: key=demo module=demo.module '
        'reason=payload_unresolved payload=none command=python -m other.module.' in caplog.text
    )


def test_command_cache_context_matches_command_path_entry(tmp_path: Path) -> None:
    calls = {}
    cache_path = tmp_path / 'command.json'
    context = cache_hit_core.CommandCacheContext(
        ('demo', '--cache', '--cache-path', str(cache_path)),
        {},
        _policy_preflight_cache_fixtures.preflight_cache_binding(cache_version=4),
    )

    def _load_entries(path: Path, *, expected_version: int) -> dict:
        calls['path'] = path
        calls['expected_version'] = expected_version
        return {'demo': {'fingerprint': 'fresh'}}

    assert context.entry_matches(
        tmp_path,
        load_entries=_load_entries,
        key='demo',
        fingerprint='fresh',
    )
    assert calls == {'path': cache_path.resolve(), 'expected_version': 4}


def test_preflight_cache_skip_uses_declared_runtime_step_policy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    step = {'label': 'demo', 'step_id': 'demo.cache'}
    monkeypatch.setattr(
        preflight_cache,
        'resolve_policy_runtime_preflight_policy',
        lambda resolved_step: step_policy_preflight.PolicyRuntimePreflightPolicy(
            checker=lambda root, step, step_env: (
                root == tmp_path
                and step == {'label': 'demo', 'step_id': 'demo.cache'}
                and step_env == {'CACHE': '1'}
            ),
            messages=('Demo cache skipped.',),
        ),
    )

    skipped = preflight_cache._maybe_emit_preflight_cache_skip(
        step=step,
        step_env={'CACHE': '1'},
        root=tmp_path,
        evidence=evidence,
    )

    assert skipped is True
    assert evidence.messages == ['Demo cache skipped.']


def test_preflight_cache_diagnostics_report_missing_policy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    monkeypatch.setattr(
        preflight_cache,
        'resolve_policy_runtime_preflight_policy',
        lambda _step: None,
    )

    skipped = preflight_cache._maybe_emit_preflight_cache_skip(
        step={'label': 'demo', 'step_id': 'demo.cache'},
        step_env={'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1'},
        root=tmp_path,
        evidence=evidence,
    )

    assert skipped is False
    assert evidence.messages == [
        'Preflight cache diagnostic: demo (demo.cache) status=policy_missing '
        'reason=no declared preflight cache policy checker=none messages=0.'
    ]


def test_preflight_cache_diagnostics_report_miss(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)

    def _miss(_root: Path, _step: dict, _step_env: dict) -> bool:
        return False

    monkeypatch.setattr(
        preflight_cache,
        'resolve_policy_runtime_preflight_policy',
        lambda _step: step_policy_preflight.PolicyRuntimePreflightPolicy(
            checker=_miss,
            messages=('Demo cache skipped.',),
        ),
    )

    skipped = preflight_cache._maybe_emit_preflight_cache_skip(
        step={'label': 'demo', 'step_id': 'demo.cache'},
        step_env={'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1'},
        root=tmp_path,
        evidence=evidence,
    )

    assert skipped is False
    assert evidence.messages == [
        'Preflight cache diagnostic: demo (demo.cache) status=miss reason=cache miss '
        'checker=tests.unit.di_effect_tooling.repo.policy.runtime.test_preflight_cache.'
        'test_preflight_cache_diagnostics_report_miss.<locals>._miss messages=1.'
    ]


def test_preflight_cache_skips_checker_when_cache_controls_are_disabled(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)

    def _unexpected(_root: Path, _step: dict, _step_env: dict) -> bool:
        raise AssertionError('disabled cache probe should not run')

    monkeypatch.setattr(
        preflight_cache,
        'resolve_policy_runtime_preflight_policy',
        lambda _step: step_policy_preflight.PolicyRuntimePreflightPolicy(
            checker=_unexpected,
            messages=('Demo cache skipped.',),
        ),
    )
    monkeypatch.setattr(
        preflight_cache,
        'resolve_policy_runtime_step_policy',
        lambda _step: step_policy_step.PolicyRuntimeStepPolicy(
            'demo.cache',
            fast_env=(('DI_EFFECT_DEMO_CACHE', '1'),),
        ),
    )

    skipped = preflight_cache._maybe_emit_preflight_cache_skip(
        step={'label': 'demo', 'step_id': 'demo.cache'},
        step_env={'DI_EFFECT_DEMO_CACHE': '0', 'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1'},
        root=tmp_path,
        evidence=evidence,
    )

    assert skipped is False
    assert evidence.messages == [
        'Preflight cache diagnostic: demo (demo.cache) status=disabled '
        'reason=cache controls disabled checker=tests.unit.di_effect_tooling.repo.policy.'
        'runtime.test_preflight_cache.'
        'test_preflight_cache_skips_checker_when_cache_controls_are_disabled.<locals>._unexpected '
        'messages=1.'
    ]


def test_preflight_cache_diagnostics_report_hit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)

    def _hit(_root: Path, _step: dict, _step_env: dict) -> bool:
        return True

    monkeypatch.setattr(
        preflight_cache,
        'resolve_policy_runtime_preflight_policy',
        lambda _step: step_policy_preflight.PolicyRuntimePreflightPolicy(
            checker=_hit,
            messages=('Demo cache skipped.',),
        ),
    )

    skipped = preflight_cache._maybe_emit_preflight_cache_skip(
        step={'label': 'demo', 'step_id': 'demo.cache'},
        step_env={'DI_EFFECT_POLICY_CACHE_DIAGNOSTICS': '1'},
        root=tmp_path,
        evidence=evidence,
    )

    assert skipped is True
    assert evidence.messages == [
        'Demo cache skipped.',
        'Preflight cache diagnostic: demo (demo.cache) status=hit reason=cache hit '
        'checker=tests.unit.di_effect_tooling.repo.policy.runtime.test_preflight_cache.'
        'test_preflight_cache_diagnostics_report_hit.<locals>._hit messages=1.',
    ]
