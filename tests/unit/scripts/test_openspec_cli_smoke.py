"""Smoke tests for project-local OpenSpec schema integration."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict

import pytest

from di_effect_tooling.process.commands import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.process.commands import resolve_local_openspec_command
from di_effect_tooling.repo.openspec_archive_cleanup import apply_archive_cleanup
from tests._json import parse_json_mapping_text

# ============================================================================
# Test Data
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]


def _resolve_openspec_command():
    return resolve_local_openspec_command()


LIVE_SPEC_TEXT = """# Change Lifecycle

## Purpose

Demo live change lifecycle contract.

## Requirements

### Requirement: Demo Existing
The system MUST keep the original change lifecycle behavior.

#### Scenario: Demo Existing
- GIVEN an active change flow
- WHEN archive has not run
- THEN the original requirement remains active
"""

PROPOSAL_TEXT = """# Proposal: Smoke Archive

## Why

Need to verify that official archive flow and repo-local cleanup stay aligned.

## What Changes

In scope:
- Update change lifecycle archive smoke coverage.

Out of scope:
- Any unrelated capability or workflow change.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `change-lifecycle`: change=extend archive verification behavior

## Impact

- Affected code/tests:
  - tests/unit/scripts/test_openspec_cli_smoke.py
- Interfaces, migrations, or operational risks:
  - low-risk test-only coverage update
"""

DESIGN_TEXT = """# Design: Smoke Archive

## Context

This change validates that the repository reuses official OpenSpec archive semantics.

## Goals / Non-Goals

**Goals:**
- Prove project-local schema instructions resolve through the official CLI.
- Prove repo-local archive cleanup only normalizes post-archive residue.

**Non-Goals:**
- Introduce a parallel active/archive folder workflow.

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:
  - `openspec new change`
  - `openspec instructions`
  - `openspec archive`
- Repo-local extensions retained:
  - `apply_archive_cleanup`
- Rejected parallel workflow:
  - shadow `active/` or `archive/` trees because official OpenSpec already owns lifecycle semantics

## Decisions

- Keep the smoke change focused on one modified capability.

## Risks / Trade-offs

- CLI output may drift across OpenSpec releases.

## Migration Plan

- Create a temporary change.
- Archive it through the official CLI.
- Normalize the archived tasks through repo-local cleanup.

## Open Questions

- None.
"""

TASKS_TEXT = """# Tasks: Smoke Archive

## Status

- State: implemented
- Progress: 2/2 completed
- Last Updated: 2026-03-25

## 1. Implementation

- [x] 1.1 Prepare the delta spec.
- [x] 1.2 Validate archive behavior.
"""

DELTA_SPEC_TEXT = """## MODIFIED Requirements

### Requirement: Demo Existing
The system MUST keep the original change lifecycle behavior and record archive smoke verification.

#### Scenario: Demo Existing
- GIVEN an active change lifecycle flow
- WHEN archive runs
- THEN the updated requirement is merged into the live change lifecycle spec
"""

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _init_workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / 'workspace'
    openspec_root = workspace / 'openspec'
    _write(
        openspec_root / 'config.yaml',
        (REPO_ROOT / 'openspec' / 'config.yaml').read_text(encoding='utf-8'),
    )
    shutil.copytree(
        REPO_ROOT / 'openspec' / 'schemas' / 'di-effect-spec-driven',
        openspec_root / 'schemas' / 'di-effect-spec-driven',
    )
    (openspec_root / 'changes' / 'archive').mkdir(parents=True, exist_ok=True)
    _write(openspec_root / 'specs' / 'change-lifecycle' / 'spec.md', LIVE_SPEC_TEXT)
    return workspace


def _run_openspec(workspace: Path, *args: str) -> subprocess.CompletedProcess:
    command = _resolve_openspec_command()
    assert command is not None
    result = subprocess.run(
        [*command, *args],
        cwd=workspace,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding='utf-8',
        errors=EXTERNAL_TEXT_ERRORS,
        check=False,
    )
    if result.returncode != 0:
        message = 'openspec command failed: {0}\nstdout:\n{1}\nstderr:\n{2}'.format(
            ' '.join(args), result.stdout, result.stderr
        )
        raise AssertionError(message)
    return result


def _instruction_json(workspace: Path, artifact: str, *, change: str) -> Dict[str, object]:
    result = _run_openspec(workspace, 'instructions', artifact, '--change', change, '--json')
    return parse_json_mapping_text(result.stdout)


def _scaffold_completed_change(workspace: Path, change: str) -> Path:
    _run_openspec(workspace, 'new', 'change', change)
    change_root = workspace / 'openspec' / 'changes' / change
    _write(change_root / 'proposal.md', PROPOSAL_TEXT)
    _write(change_root / 'design.md', DESIGN_TEXT)
    _write(change_root / 'tasks.md', TASKS_TEXT)
    _write(change_root / 'specs' / 'change-lifecycle' / 'spec.md', DELTA_SPEC_TEXT)
    return change_root


# ============================================================================
# Tests
# ============================================================================


def test_resolve_openspec_command_uses_shared_local_resolution(monkeypatch):
    current_module = sys.modules[__name__]
    monkeypatch.setattr(
        current_module,
        'resolve_local_openspec_command',
        lambda: ['C:/tools/openspec.cmd'],
    )

    assert _resolve_openspec_command() == ['C:/tools/openspec.cmd']


def test_run_openspec_supports_composite_local_command(monkeypatch, tmp_path: Path) -> None:
    captured = {}
    current_module = sys.modules[__name__]
    monkeypatch.setattr(
        current_module,
        '_resolve_openspec_command',
        lambda: ['/usr/bin/pwsh', '-NoProfile', '-File', '/tmp/openspec.ps1'],
    )

    def _fake_run(command, **kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        _ = kwargs
        return subprocess.CompletedProcess(command, 0, stdout='ok', stderr='')

    monkeypatch.setattr(subprocess, 'run', _fake_run)

    result = _run_openspec(tmp_path, 'list', '--json')

    assert captured['command'] == [
        '/usr/bin/pwsh',
        '-NoProfile',
        '-File',
        '/tmp/openspec.ps1',
        'list',
        '--json',
    ]
    assert result.returncode == 0


@pytest.mark.skipif(
    _resolve_openspec_command() is None, reason='openspec CLI is required for smoke tests'
)
def test_project_local_schema_instructions_include_repo_rules(tmp_path: Path) -> None:
    workspace = _init_workspace(tmp_path)
    change_root = _scaffold_completed_change(workspace, 'smoke-probe')

    metadata_text = (change_root / '.openspec.yaml').read_text(encoding='utf-8')
    proposal = _instruction_json(workspace, 'proposal', change='smoke-probe')
    design = _instruction_json(workspace, 'design', change='smoke-probe')
    tasks = _instruction_json(workspace, 'tasks', change='smoke-probe')

    assert 'schema: di-effect-spec-driven' in metadata_text

    assert proposal['schemaName'] == 'di-effect-spec-driven'
    assert 'openspec/specs/<capability>/spec.md' in str(proposal['context'])
    assert 'openspec/changes/<slug>/' in str(proposal['context'])
    assert '## What Changes' in str(proposal['template'])
    assert 'change=LIVE_BEHAVIOR_CHANGE' in str(proposal['template'])
    assert 'Out of scope:' in str(proposal['template'])

    assert design['schemaName'] == 'di-effect-spec-driven'
    assert '## Official vs Repo-Local Boundary' in str(design['template'])
    assert 'parallel workflow was rejected' in str(design['instruction'])

    assert tasks['schemaName'] == 'di-effect-spec-driven'
    assert '## Status' in str(tasks['template'])
    assert '## Change Preparation' in str(tasks['template'])
    assert 'State' in str(tasks['instruction'])
    assert 'Progress' in str(tasks['instruction'])


@pytest.mark.skipif(
    _resolve_openspec_command() is None, reason='openspec CLI is required for smoke tests'
)
def test_official_archive_plus_cleanup_normalizes_archive_tasks(tmp_path: Path) -> None:
    workspace = _init_workspace(tmp_path)
    _scaffold_completed_change(workspace, 'smoke-archive')

    archive_result = _run_openspec(workspace, 'archive', 'smoke-archive', '--yes')

    live_spec_text = (workspace / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md').read_text(
        encoding='utf-8'
    )
    archive_root = workspace / 'openspec' / 'changes' / 'archive'
    archived_dirs = list(archive_root.glob('*-smoke-archive'))

    assert "archived as '" in archive_result.stdout
    assert 'record archive smoke verification' in live_spec_text
    assert len(archived_dirs) == 1

    tasks_path = archived_dirs[0] / 'tasks.md'
    archived_tasks_before = tasks_path.read_text(encoding='utf-8')
    assert '- State: implemented' in archived_tasks_before

    actions = apply_archive_cleanup(archive_root)

    archived_tasks_after = tasks_path.read_text(encoding='utf-8')
    assert any(action.startswith('SYNC_STATUS ') for action in actions)
    assert '- State: archived' in archived_tasks_after
    assert '- Progress: 2/2 completed' in archived_tasks_after
    assert '## Completed Work' in archived_tasks_after
