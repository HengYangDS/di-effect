"""Tests for scripts.git.setup."""

# ============================================================================
# Imports
# ============================================================================

from scripts.git import setup as module

# ============================================================================
# Tests
# ============================================================================


def test_apply_setup_runs_workspace_doctor_by_default(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(module, '_configure_local', lambda root: calls.append(('local', root)))
    monkeypatch.setattr(module, '_configure_global', lambda: calls.append(('global', None)))
    monkeypatch.setattr(
        module,
        '_register_maintenance',
        lambda root: calls.append(('maintenance', root)),
    )
    monkeypatch.setattr(module, '_doctor_workspace', lambda root: calls.append(('doctor', root)))

    module._apply_setup(  # noqa: SLF001
        '/repo',
        global_prune=False,
        workspace_doctor=True,
        skip_maintenance_register=False,
    )

    assert calls == [
        ('local', '/repo'),
        ('maintenance', '/repo'),
        ('doctor', '/repo'),
    ]


def test_apply_setup_can_skip_workspace_doctor_and_enable_global_prune(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(module, '_configure_local', lambda root: calls.append(('local', root)))
    monkeypatch.setattr(module, '_configure_global', lambda: calls.append(('global', None)))
    monkeypatch.setattr(
        module,
        '_register_maintenance',
        lambda root: calls.append(('maintenance', root)),
    )
    monkeypatch.setattr(module, '_doctor_workspace', lambda root: calls.append(('doctor', root)))

    module._apply_setup(  # noqa: SLF001
        '/repo',
        global_prune=True,
        workspace_doctor=False,
        skip_maintenance_register=True,
    )

    assert calls == [
        ('local', '/repo'),
        ('global', None),
    ]


def test_doctor_workspace_invokes_bootstrap_local_workspace(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(module.sys, 'executable', '/envs/di-effect/bin/python')
    monkeypatch.setattr(
        module,
        '_run_cmd',
        lambda args, check=True, cwd=None: calls.append((list(args), check, cwd)),
    )

    module._doctor_workspace('/repo')  # noqa: SLF001

    assert calls == [
        (
            [
                '/envs/di-effect/bin/python',
                '-m',
                'scripts.ops.bootstrap_local_workspace',
                'doctor',
            ],
            True,
            '/repo',
        )
    ]
