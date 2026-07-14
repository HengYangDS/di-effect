"""Focused behavior coverage for shared `.githooks` runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests._githooks import load_repo_githook_module

# ============================================================================
# Test Data
# ============================================================================

_HOOK_RUNTIME_LOCKING_MODULE_PATH = Path('.githooks/_hook/runtime/locking.py')
_PRE_PUSH_SCOPE_MODULE_PATH = Path('.githooks/_pre_push/ci_templates.py')
_PRE_PUSH_RUNTIME_SCOPE_MODULE_PATH = Path('.githooks/_pre_push/runtime/scope.py')
_ZERO_GIT_SHA = '0' * 40

# ============================================================================
# Private Helpers
# ============================================================================


def _load_locking_module() -> object:
    """Return the tracked shared locking helper module."""
    return load_repo_githook_module(
        '_test_hook_runtime_locking',
        _HOOK_RUNTIME_LOCKING_MODULE_PATH,
    )


def _load_pre_push_scope_module() -> object:
    """Return the tracked pre-push scope helper module."""
    return load_repo_githook_module(
        '_test_pre_push_scope_runtime',
        _PRE_PUSH_SCOPE_MODULE_PATH,
    )


def _load_pre_push_runtime_scope_module() -> object:
    """Return the tracked pre-push runtime scope helper module."""
    return load_repo_githook_module(
        '_test_pre_push_runtime_scope',
        _PRE_PUSH_RUNTIME_SCOPE_MODULE_PATH,
    )


# ============================================================================
# Tests
# ============================================================================


def test_can_reap_lock_when_owner_pid_is_dead(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module = _load_locking_module()
    lock_path = tmp_path / 'git-ops.lock'
    lock_path.write_text('pid=41\n', encoding='utf-8')

    def _unexpected_stale_check(_path: Path, *, stale_seconds: float) -> bool:
        del stale_seconds
        raise AssertionError('staleness fallback should not run when the owner pid is dead')

    monkeypatch.setattr(module, '_lock_owner_pid', lambda _path: 41)
    monkeypatch.setattr(module, '_pid_is_alive', lambda pid: False)
    monkeypatch.setattr(module, '_is_lock_stale', _unexpected_stale_check)

    assert module._can_reap_lock(lock_path, stale_seconds=30.0) is True  # noqa: SLF001


def test_reap_stale_index_lock_skips_when_git_process_is_running(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_locking_module()
    lock_path = tmp_path / '.git' / 'index.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text('', encoding='utf-8')

    monkeypatch.setattr(module, '_is_lock_stale', lambda _path, *, stale_seconds: True)
    monkeypatch.setattr(module, '_git_process_running', lambda: True)

    assert (
        module._reap_stale_index_lock(  # noqa: SLF001
            root=tmp_path,
            stale_seconds=30.0,
            hook_label='pre-push',
        )
        is False
    )
    assert lock_path.exists()


def test_collect_push_changed_files_merges_new_branch_and_update_ranges(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_pre_push_scope_module()
    new_branch_sha = 'a' * 40
    remote_sha = 'b' * 40
    local_sha = 'c' * 40
    calls = []

    def _resolve_new_branch(root: Path, resolved_local_sha: str, **_kwargs: object) -> object:
        assert root == tmp_path
        calls.append(('new', resolved_local_sha))
        return {'docs/guide.md'}

    def _collect_diff(root: Path, revision_range: str, **_kwargs: object) -> object:
        assert root == tmp_path
        calls.append(('diff', revision_range))
        return {'ci/pipeline.yml'}

    monkeypatch.setattr(module, '_resolve_new_branch_changed_files', _resolve_new_branch)
    monkeypatch.setattr(module, '_collect_diff_names', _collect_diff)

    payload = '\n'.join(
        [
            f'refs/heads/feature {new_branch_sha} refs/heads/feature {_ZERO_GIT_SHA}',
            f'refs/heads/main {local_sha} refs/heads/main {remote_sha}',
        ]
    )

    assert module._collect_push_changed_files(  # noqa: SLF001
        tmp_path,
        payload,
        git_executable=lambda: 'git',
        run_capture=lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('run_capture should not be called directly in this test')
        ),
        zero_git_sha=_ZERO_GIT_SHA,
        stdin_ref_field_count=4,
    ) == {'docs/guide.md', 'ci/pipeline.yml'}
    assert calls == [
        ('new', new_branch_sha),
        ('diff', f'{remote_sha}..{local_sha}'),
    ]


def test_collect_push_changed_files_returns_none_for_invalid_ref_row(tmp_path: Path) -> None:
    module = _load_pre_push_scope_module()

    assert (
        module._collect_push_changed_files(  # noqa: SLF001
            tmp_path,
            'broken row',
            git_executable=lambda: 'git',
            run_capture=lambda *args, **kwargs: (0, '', ''),
            zero_git_sha=_ZERO_GIT_SHA,
            stdin_ref_field_count=4,
        )
        is None
    )


def test_collect_push_governance_files_uses_target_side_diff_filter(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_pre_push_scope_module()
    remote_sha = 'b' * 40
    local_sha = 'c' * 40
    calls = []

    def _collect_diff(
        root: Path,
        revision_range: str,
        *,
        diff_filter: str = '',
        **_kwargs: object,
    ) -> object:
        assert root == tmp_path
        calls.append((revision_range, diff_filter))
        return {'docs/guide.md'}

    monkeypatch.setattr(module, '_collect_diff_names', _collect_diff)

    payload = f'refs/heads/main {local_sha} refs/heads/main {remote_sha}'

    assert module._collect_push_governance_files(  # noqa: SLF001
        tmp_path,
        payload,
        git_executable=lambda: 'git',
        run_capture=lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('run_capture should not be called directly in this test')
        ),
        zero_git_sha=_ZERO_GIT_SHA,
        stdin_ref_field_count=4,
    ) == {'docs/guide.md'}
    assert calls == [(f'{remote_sha}..{local_sha}', 'ACMRT')]


def test_pre_push_materializes_target_scope_but_retains_deletions_for_planning(
    tmp_path: Path,
) -> None:
    module = _load_pre_push_runtime_scope_module()
    stderr = StringIO()
    captured = {}
    runtime = SimpleNamespace(
        resolve_template_check_scope_from_payload=lambda _root, _payload: (
            {'AGENTS.md', '.node-version'},
            False,
        ),
        collect_push_governance_files=lambda _root, _payload: {'AGENTS.md'},
        materialize_resolved_governance_facts=lambda _root, *, paths: (
            captured.setdefault('paths', tuple(paths)),
            'var/tools/autonomy/cache/pre-push-governance-facts.json',
        ),
        stderr=stderr,
        monotonic=lambda: 0.0,
        finalize_pre_push=lambda **_kwargs: 1,
    )
    state = module._RunState(  # noqa: SLF001
        root=tmp_path,
        started_total=0.0,
        host_mode=True,
        force_docker_mode=False,
        strict_mode=False,
        run_hardening=False,
    )

    module._resolve_changed_scope(  # noqa: SLF001
        runtime=runtime,
        state=state,
        push_stdin='push-payload',
    )

    assert state.changed_files == {'AGENTS.md', '.node-version'}
    assert state.governance_files == {'AGENTS.md'}
    assert state.full_policy_required is True
    assert (
        module._materialize_scope_manifest(  # noqa: SLF001
            runtime=runtime,
            state=state,
            resolved_paths=module._resolved_governance_scope_paths(state=state),  # noqa: SLF001
        )
        is None
    )
    assert captured['paths'] == ('AGENTS.md',)
    assert stderr.getvalue() == ''


def test_resolve_template_check_scope_from_payload_emits_conservative_summary(
    tmp_path: Path,
) -> None:
    module = _load_pre_push_scope_module()
    stdout = StringIO()

    assert module._resolve_template_check_scope_from_payload(  # noqa: SLF001
        tmp_path,
        'stdin-payload',
        collect_push_changed_files=lambda root, payload: None,
        requires_ci_template_checks=lambda changed_files: True,
        stdout=stdout,
    ) == (None, True)
    assert stdout.getvalue() == (
        '[pre-push] changed-files scope unavailable; running conservative checks.\n'
    )


def test_pre_push_full_policy_scan_triggers_on_module_governance_surface() -> None:
    module = _load_pre_push_runtime_scope_module()

    assert (
        module._requires_full_policy_scan(  # noqa: SLF001
            ['rules/lint/module_layout.schema.json']
        )
        is True
    )
    assert (
        module._requires_full_policy_scan(  # noqa: SLF001
            ['packages/di-effect-core/src/di_effect_core/container.py']
        )
        is False
    )


def test_pre_push_full_policy_scan_triggers_on_strict_audit_owner() -> None:
    module = _load_pre_push_runtime_scope_module()

    assert (
        module._requires_full_policy_scan(  # noqa: SLF001
            ['packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/cli/audits.py']
        )
        is True
    )
