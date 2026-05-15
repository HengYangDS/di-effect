"""Tests for autonomy long-run checkpoint payloads and CLI."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

from di_effect_tooling.repo.autonomy.artifacts.longrun import AUTONOMY_LONGRUN_DIR
from di_effect_tooling.repo.autonomy.artifacts.longrun import AUTONOMY_LONGRUN_EVENTS_JSONL
from di_effect_tooling.repo.autonomy.artifacts.longrun import (
    AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
)
from di_effect_tooling.repo.autonomy.longrun import cli
from di_effect_tooling.repo.autonomy.longrun.checkpoint import build_longrun_checkpoint
from di_effect_tooling.repo.autonomy.longrun.checkpoint import build_longrun_event
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)

# ============================================================================
# Tests
# ============================================================================


def test_longrun_artifact_paths_are_under_autonomy_root() -> None:
    assert AUTONOMY_LONGRUN_DIR == 'var/artifacts/autonomy/longrun'
    assert AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON.startswith(AUTONOMY_LONGRUN_DIR + '/')
    assert AUTONOMY_LONGRUN_EVENTS_JSONL.startswith(AUTONOMY_LONGRUN_DIR + '/')


def test_longrun_checkpoint_selects_next_phase_after_completion() -> None:
    payload = build_longrun_checkpoint(
        goal='finish long-running agentic batch',
        profile='PyCharm AI Chat',
        phase_specs=(
            'phase-1:OpenSpec:in_progress',
            'phase-2:Implementation:pending:write code and tests',
        ),
        completed_phase_ids=('phase-1',),
        evidence_refs=('openspec/changes/mechanize-agentic-longrun-execution/proposal.md',),
        generated_at='2026-05-15T00:00:00Z',
    )

    assert payload['schema_version'] == 'di-effect.autonomy-longrun-checkpoint.v1'
    assert payload['status'] == 'running'
    assert payload['profile'] == 'pycharm-ai-chat'
    assert payload['completed_phase_count'] == 1
    assert payload['phase_count'] == 2
    assert payload['active_phase_id'] == 'phase-2'
    assert payload['phases'][0]['status'] == 'completed'
    assert payload['phases'][1]['status'] == 'in_progress'
    assert payload['next_action']['summary'] == 'write code and tests'
    assert payload['policy']['executes_processes'] is False
    assert payload['policy']['mutates_repository'] is False


def test_longrun_event_is_compact() -> None:
    payload = build_longrun_checkpoint(
        goal='ship',
        phase_specs=('phase-1:Implement:completed',),
        workcell_refs=('var/artifacts/autonomy/workcell.json',),
        generated_at='2026-05-15T00:00:00Z',
    )

    event = build_longrun_event(payload)

    assert event['schema_version'] == 'di-effect.autonomy-longrun-event.v1'
    assert event['status'] == 'completed'
    assert event['phase_count'] == 1
    assert event['transition_workcell_refs'] == ['var/artifacts/autonomy/workcell.json']
    assert 'phases' not in event


def test_longrun_cli_writes_checkpoint_and_event(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: object,
) -> None:
    monkeypatch.setattr(cli, 'repo_root', lambda: tmp_path)

    exit_code = cli.main(
        [
            '--goal',
            'finish current task',
            '--phase',
            'design:Design:completed',
            '--phase',
            'implementation:Implementation:pending',
            '--evidence-ref',
            'docs/evidence.md',
        ]
    )

    assert exit_code == 0
    checkpoint_path = tmp_path / AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON
    events_path = tmp_path / AUTONOMY_LONGRUN_EVENTS_JSONL
    checkpoint = json.loads(checkpoint_path.read_text(encoding='utf-8'))
    events = [
        json.loads(line)
        for line in events_path.read_text(encoding='utf-8').splitlines()
        if line.strip()
    ]
    output = capsys.readouterr().out

    assert checkpoint['active_phase_id'] == 'implementation'
    assert checkpoint['completed_phase_count'] == 1
    assert checkpoint['evidence_refs'] == ['docs/evidence.md']
    assert events[-1]['event'] == 'autonomy.longrun.checkpoint'
    assert 'progress: 1/2' in output
    assert str(checkpoint_path) in output


def test_longrun_cli_resume_from_checkpoint_is_read_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: object,
) -> None:
    monkeypatch.setattr(cli, 'repo_root', lambda: tmp_path)
    checkpoint_path = tmp_path / 'checkpoint.json'
    checkpoint_path.write_text(
        json.dumps(
            build_longrun_checkpoint(
                goal='resume current task',
                phase_specs=('implementation:Implementation:in_progress:keep coding',),
                generated_at='2026-05-15T00:00:00Z',
            ),
            indent=2,
            sort_keys=True,
        ),
        encoding='utf-8',
    )

    exit_code = cli.main(['--resume-from', str(checkpoint_path)])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert 'active_phase: implementation' in output
    assert 'next_action: keep coding' in output
    assert 'events:' not in output
    assert not (tmp_path / AUTONOMY_LONGRUN_EVENTS_JSONL).exists()
    assert not (tmp_path / AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON).exists()


def test_longrun_command_plane_registration_is_importable() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.autonomy.longrun')

    assert spec is not None
    assert spec.path == ('repo', 'autonomy', 'longrun')
    assert spec.kind == 'callable'
    assert spec.module == 'di_effect_tooling.repo.autonomy.longrun.cli'
    assert (
        build_command_plane_tool_text('repo.autonomy.longrun', '--profile', 'pycharm')
        == 'di-effect repo autonomy longrun --profile pycharm'
    )
