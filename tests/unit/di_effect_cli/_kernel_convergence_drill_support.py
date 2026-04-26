"""Support helpers for kernel-convergence drill command tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from typer.testing import CliRunner

import di_effect_cli.agents.commands.operations.control_loops as runtime_cmd
import di_effect_cli.agents.commands.operations.coordination as coord_cmd
import di_effect_cli.agents.commands.operations.diagnostics as diagnostics_cmd
import di_effect_cli.agents.commands.operations.observation as observe_cmd
import di_effect_cli.agents.state.runtime.coordination as coordination_runtime_mod
import di_effect_cli.agents.state.runtime.observation as observation_mod
import di_effect_cli.agents.state.runtime.presence as presence_mod
from tests._toml import write_toml_text_file
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot
from tests.unit.di_effect_cli._control_plane import patch_checkout_single_writer
from tests.unit.di_effect_cli._control_plane import patch_require_checkout_single_writer

# ============================================================================
# Test Data
# ============================================================================

RUNNER = CliRunner()

# ============================================================================
# Helpers
# ============================================================================


def _default_candidate(tasks, *args, **kwargs):  # noqa: ANN002, ANN003
    task_ids = sorted(str(task_id).strip() for task_id in tasks if str(task_id).strip())
    if not task_ids:
        return None
    task_id = 't2' if 't2' in task_ids else task_ids[0]
    return {
        'task_id': task_id,
        'score': 9 if task_id == 't2' else 4,
        'reasons': ['status next'] if task_id == 't2' else ['coordination reclaim'],
        'stale': False,
        'overlap': [],
        'blocked_overlap': [],
        'shared_overlap': [],
    }


def _result_text(result) -> str:
    return '\n'.join(
        text
        for text in (
            str(getattr(result, 'output', '') or '').strip(),
            str(getattr(result, 'stdout', '') or '').strip(),
            str(getattr(result, 'stderr', '') or '').strip(),
        )
        if text
    )


def _make_primary_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    write_toml_text_file(root / 'pyproject.toml', '[project]\nname = "di-effect"\n')
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    return root


def _make_linked_checkout(root: Path, *, primary_root: Path, worktree_name: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    linked_gitdir = primary_root / '.git' / 'worktrees' / worktree_name
    linked_gitdir.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text(f'gitdir: {linked_gitdir.as_posix()}\n', encoding='utf-8')
    write_toml_text_file(root / 'pyproject.toml', '[project]\nname = "di-effect"\n')
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    return root


def _patch_kernel_drill_runtime(
    monkeypatch,
    *,
    paths,
    tasks: dict,
    raw_awareness: dict,
    current_time: dict,
    claim_progress_timeout_seconds: int,
) -> None:
    def _snapshot(*args, **kwargs):  # noqa: ANN002, ANN003
        return make_control_plane_snapshot(
            paths,
            tasks=tasks,
            awareness=raw_awareness,
        )

    def _awareness(*args, **kwargs):  # noqa: ANN002, ANN003
        return coordination_runtime_mod.enrich_coordination_awareness(raw_awareness, paths=paths)

    monkeypatch.setattr(coordination_runtime_mod, 'now_ts', lambda: current_time['ts'])
    monkeypatch.setattr(
        coordination_runtime_mod,
        'load_runtime_directive',
        lambda *, paths=None: {
            'runtime_projection': {
                'coordination_policy': {
                    'blocking_escalation_seconds': 300,
                    'claim_progress_timeout_seconds': claim_progress_timeout_seconds,
                }
            }
        },
    )
    patch_require_checkout_single_writer(monkeypatch, coordination_runtime_mod)
    patch_checkout_single_writer(monkeypatch, coord_cmd)
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(coord_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(coord_cmd, 'resolve_control_plane_snapshot', _snapshot)
    monkeypatch.setattr(diagnostics_cmd, 'resolve_control_plane_snapshot', _snapshot)
    monkeypatch.setattr(runtime_cmd, 'resolve_control_plane_snapshot', _snapshot)
    monkeypatch.setattr(coord_cmd, 'project_agent_awareness', _awareness)
    monkeypatch.setattr(diagnostics_cmd, 'project_agent_awareness', _awareness)
    monkeypatch.setattr(runtime_cmd, 'project_agent_awareness', _awareness)
    monkeypatch.setattr(coord_cmd, 'append_event', lambda *args, **kwargs: None)
    monkeypatch.setattr(coord_cmd, 'ack_agent_observation', lambda *args, **kwargs: None)
    monkeypatch.setattr(coord_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _default_candidate)
    monkeypatch.setattr(runtime_cmd, 'select_candidate', _default_candidate)
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _value: None))


def _base_tasks() -> dict:
    return {
        't1': {
            'id': 't1',
            'title': 'Kernel shared task',
            'status': 'next',
            'responsible_agent_id': 'agent-a',
        },
        't2': {
            'id': 't2',
            'title': 'Independent task',
            'status': 'next',
            'responsible_agent_id': 'agent-a',
        },
    }


def _base_agents() -> dict:
    return {
        'agent-a': {
            'agent_id': 'agent-a',
            'heartbeat_present': True,
            'stale': False,
        },
        'agent-b': {
            'agent_id': 'agent-b',
            'heartbeat_present': True,
            'stale': False,
        },
    }


def _board_snapshot(*, paths, tasks: dict, awareness: dict):
    return make_control_plane_snapshot(
        paths,
        tasks=tasks,
        awareness=awareness,
    )


def _observation_tasks() -> dict:
    return {
        't1': {
            'id': 't1',
            'title': 'Kernel shared task',
            'status': 'next',
            'task_branch': 'task/t1',
            'responsible_agent_id': 'agent-a',
            'files': ['docs/spec.md'],
            'context_refs': ['docs/spec.md'],
            'subject_ids': ['repo.kernel'],
            'transitions': [
                {
                    'owner_surfaces': ['repo.kernel/**'],
                    'proof_set_ids': ['tests.unit.di_effect_cli.test_agents_kernel_convergence_override_drill'],
                }
            ],
        },
        't2': {
            'id': 't2',
            'title': 'Independent task',
            'status': 'next',
            'task_branch': 'task/t2',
            'responsible_agent_id': 'agent-a',
            'files': ['packages/t2.py'],
            'transitions': [
                {
                    'owner_surfaces': ['packages/t2/**'],
                    'proof_set_ids': ['tests.unit.di_effect_cli.test_agents_kernel_convergence_override_drill'],
                }
            ],
        },
    }


def _patch_kernel_drill_observation_runtime(
    monkeypatch,
    *,
    paths,
    tasks: dict,
    events: list,
    heartbeats: list,
    current_time: dict,
    claim_progress_timeout_seconds: int,
    claim_ts: str = '',
    claim_owner_agent_id: str = '',
) -> None:
    def _runtime_heartbeats() -> list:
        merged = {}
        for raw_heartbeat in heartbeats:
            heartbeat = dict(raw_heartbeat) if isinstance(raw_heartbeat, dict) else {}
            agent_id = str(heartbeat.get('agent_id') or '').strip()
            if not agent_id:
                continue
            merged[agent_id] = heartbeat
        for stored_heartbeat in presence_mod.load_agent_heartbeats(paths=paths):
            heartbeat = dict(stored_heartbeat) if isinstance(stored_heartbeat, dict) else {}
            agent_id = str(heartbeat.get('agent_id') or '').strip()
            if not agent_id:
                continue
            merged[agent_id] = heartbeat
        return [merged[agent_id] for agent_id in sorted(merged)]

    def _snapshot(*args, **kwargs):  # noqa: ANN002, ANN003
        return make_control_plane_snapshot(
            paths,
            tasks=tasks,
            events=events,
            heartbeats=_runtime_heartbeats(),
            derive_awareness=True,
        )

    monkeypatch.setattr(coordination_runtime_mod, 'now_ts', lambda: current_time['ts'])
    monkeypatch.setattr(
        coordination_runtime_mod,
        'load_runtime_directive',
        lambda *, paths=None: {
            'runtime_projection': {
                'coordination_policy': {
                    'blocking_escalation_seconds': 300,
                    'claim_progress_timeout_seconds': claim_progress_timeout_seconds,
                }
            }
        },
    )
    patch_require_checkout_single_writer(monkeypatch, coordination_runtime_mod)
    patch_require_checkout_single_writer(monkeypatch, presence_mod)
    patch_checkout_single_writer(monkeypatch, coord_cmd)
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    patch_checkout_single_writer(monkeypatch, observe_cmd)
    monkeypatch.setattr(coord_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(observe_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(coord_cmd, 'resolve_control_plane_snapshot', _snapshot)
    monkeypatch.setattr(diagnostics_cmd, 'resolve_control_plane_snapshot', _snapshot)
    monkeypatch.setattr(runtime_cmd, 'resolve_control_plane_snapshot', _snapshot)
    monkeypatch.setattr(observe_cmd, 'resolve_control_plane_snapshot', _snapshot)
    monkeypatch.setattr(
        coord_cmd, 'project_agent_awareness', observation_mod.project_agent_awareness
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'project_agent_awareness',
        observation_mod.project_agent_awareness,
    )
    monkeypatch.setattr(
        runtime_cmd, 'project_agent_awareness', observation_mod.project_agent_awareness
    )
    monkeypatch.setattr(presence_mod, 'sync_active_directive', lambda *, paths=paths: {})
    monkeypatch.setattr(coord_cmd, 'append_event', lambda *args, **kwargs: None)
    monkeypatch.setattr(coord_cmd, 'ack_agent_observation', lambda *args, **kwargs: None)
    monkeypatch.setattr(coord_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(observe_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _default_candidate)
    monkeypatch.setattr(runtime_cmd, 'select_candidate', _default_candidate)
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _value: None))

    if claim_ts and claim_owner_agent_id:
        previous_ts = current_time['ts']
        current_time['ts'] = claim_ts
        snapshot = _snapshot()
        coordination_runtime_mod.claim_coordination_actions(
            list(snapshot.awareness.get('coordination_actions') or []),
            actor_agent_id=claim_owner_agent_id,
            paths=paths,
            enforce_single_writer=False,
        )
        current_time['ts'] = previous_ts
