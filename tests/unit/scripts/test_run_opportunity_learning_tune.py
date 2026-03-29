"""Tests for scripts.maintenance.run_opportunity_learning_tune."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import run_opportunity_learning_tune as module

# ============================================================================
# Tests
# ============================================================================


def test_build_commands_includes_skill_and_refactor_tune_steps():
    commands = module._build_commands(profile='supervised')  # noqa: SLF001

    assert [row['label'] for row in commands] == [
        'Tune skill opportunity weights',
        'Tune skill sync policy',
        'Tune refactor opportunity weights',
        'Tune refactor sync policy',
    ]
    assert commands == [
        {
            'label': 'Tune skill opportunity weights',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_skill_opportunity_weights',
                '--profile',
                'supervised',
            ],
        },
        {
            'label': 'Tune skill sync policy',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_skill_sync_policy',
                '--profile',
                'supervised',
            ],
        },
        {
            'label': 'Tune refactor opportunity weights',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_refactor_opportunity_weights',
                '--profile',
                'supervised',
            ],
        },
        {
            'label': 'Tune refactor sync policy',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_refactor_sync_policy',
                '--profile',
                'supervised',
            ],
        },
    ]


def test_run_fail_fast_stops_after_first_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        calls.append((label, list(command), cwd))
        return 1 if label == 'Tune skill opportunity weights' else 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=True)
    )

    assert exit_code == 1
    assert [item[0] for item in calls] == ['Tune skill opportunity weights']
    assert any('profile=unattended' in line for line in emitted)
    assert any('failed=1' in line for line in emitted)


def test_run_keep_going_runs_all_steps_after_non_fatal_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        calls.append((label, list(command), cwd))
        if label == 'Tune skill sync policy':
            return 1
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='interactive', fail_fast=False)
    )

    assert exit_code == 1
    assert [item[0] for item in calls] == [
        'Tune skill opportunity weights',
        'Tune skill sync policy',
        'Tune refactor opportunity weights',
        'Tune refactor sync policy',
    ]
    assert all(item[2] == tmp_path for item in calls)
    assert any('commands=4' in line for line in emitted)
    assert any('failed=1' in line for line in emitted)
