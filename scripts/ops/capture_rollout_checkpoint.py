#!/usr/bin/env python
"""Capture rollout checkpoint and handoff artifacts for cross-dialog recovery."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_contracts.repo.transition_capsule import build_transition_capsule
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
<<<<<<< HEAD
||||||| cdf0a5b61
=======

>>>>>>> dev
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_head_branch
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_CAPTURE_ROLLOUT_CHECKPOINT_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/capture_rollout_checkpoint.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'capture_rollout_checkpoint.toml')
_STATUS_CHOICES = {'green', 'yellow', 'red'}

_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)

_DEFAULTS = SimpleNamespace(
    status=str(_PROFILE['defaults']['status']),
    write_handoff=bool(_PROFILE['defaults']['write_handoff']),
    output_root=str(_PROFILE['defaults']['output_root']),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Capture rollout checkpoint and handoff artifacts for cross-dialog recovery.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    stage: str = typer.Option(..., '--stage', help='Active rollout stage id.'),
    next_action: str = typer.Option(..., '--next-action', help='Exact next action to execute.'),
    status: str = typer.Option(
        _DEFAULTS.status,
        '--status',
        help='Checkpoint status: green, yellow, or red.',
    ),
    checkpoint_id: str = typer.Option(
        '',
        '--checkpoint-id',
        help='Checkpoint id override (default: UTC timestamp).',
    ),
    owner: str = typer.Option(
        '',
        '--owner',
        help='Checkpoint owner override (default: AGENT_ID/USERNAME env).',
    ),
    branch: str = typer.Option(
        '',
        '--branch',
        help='Branch override (default: current git branch).',
    ),
    in_progress: List[str] = typer.Option(  # noqa: B008
        None,
        '--in-progress',
        help='In-progress work item id (repeatable).',
    ),
    blocked: List[str] = typer.Option(  # noqa: B008
        None,
        '--blocked',
        help='Blocked work item id (repeatable).',
    ),
    work_item: List[str] = typer.Option(  # noqa: B008
        None,
        '--work-item',
        help='Active work item id (repeatable).',
    ),
    spec_ref: List[str] = typer.Option(  # noqa: B008
        None,
        '--spec-ref',
        help='Touched spec/change/decision path (repeatable).',
    ),
    evidence_ref: List[str] = typer.Option(  # noqa: B008
        None,
        '--evidence-ref',
        help='Validation evidence path (repeatable).',
    ),
    recovery_command: List[str] = typer.Option(  # noqa: B008
        None,
        '--recovery-command',
        help='Executable recovery command suggestion (repeatable).',
    ),
    handoff_last_step: str = typer.Option(
        '',
        '--handoff-last-step',
        help='Last completed step summary.',
    ),
    handoff_rollback_hint: str = typer.Option(
        '',
        '--handoff-rollback-hint',
        help='Rollback hint for in-flight action.',
    ),
    write_handoff: bool = typer.Option(
        _DEFAULTS.write_handoff,
        '--write-handoff/--no-handoff',
        help='Write markdown handoff artifact.',
    ),
    output_root: str = typer.Option(
        _DEFAULTS.output_root,
        '--output-root',
        help='Rollout state root path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run checkpoint capture."""
    args = prepare_cli_args(
        ctx,
        stage=stage,
        next_action=next_action,
        status=status,
        checkpoint_id=checkpoint_id,
        owner=owner,
        branch=branch,
        in_progress=in_progress or [],
        blocked=blocked or [],
        work_item=work_item or [],
        spec_ref=spec_ref or [],
        evidence_ref=evidence_ref or [],
        recovery_command=recovery_command or [],
        handoff_last_step=handoff_last_step,
        handoff_rollback_hint=handoff_rollback_hint,
        write_handoff=write_handoff,
        output_root=output_root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute checkpoint/handoff write path."""
    status_value = args.status.strip().lower()
    if status_value not in _STATUS_CHOICES:
        raise typer.BadParameter('status must be one of: green, yellow, red')

    root = repo_root()
    output_root = root / args.output_root
    checkpoints_dir = output_root / 'checkpoints'
    handoffs_dir = output_root / 'handoffs'
    checkpoints_dir.mkdir(parents=True, exist_ok=True)
    handoffs_dir.mkdir(parents=True, exist_ok=True)

    checkpoint_id = args.checkpoint_id.strip() or _default_checkpoint_id(args.stage.strip())
    payload = _build_checkpoint_payload(args, status=status_value, checkpoint_id=checkpoint_id)

    checkpoint_path = checkpoints_dir / '{0}.json'.format(checkpoint_id)
    write_json_document(
        checkpoint_path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
    )
    emit_line('Wrote checkpoint: {0}'.format(checkpoint_path.relative_to(root).as_posix()))

    if args.write_handoff:
        handoff_path = handoffs_dir / '{0}.md'.format(checkpoint_id)
        write_text(handoff_path, _render_handoff(payload, args), encoding='utf-8')
        emit_line('Wrote handoff: {0}'.format(handoff_path.relative_to(root).as_posix()))

    return 0


def _build_checkpoint_payload(
    args: SimpleNamespace,
    *,
    status: str,
    checkpoint_id: str,
) -> dict:
    """Build checkpoint payload with required sections."""
    owner = args.owner.strip() or _resolve_owner()
    branch = args.branch.strip() or _resolve_branch()
    timestamp = _utc_iso()
    transition_capsule = build_transition_capsule(
        updated=timestamp,
        actor_id=owner,
        branch=branch,
        subject_kind='stage',
        subject_id=args.stage.strip(),
        status=status,
        last_step=args.handoff_last_step.strip(),
        next_action=args.next_action.strip(),
        rollback_hint=args.handoff_rollback_hint.strip()
        or 'Revert the current step commit and resume from previous checkpoint.',
        blockers=_dedupe(args.blocked),
        work_items=_dedupe(args.work_item),
        in_progress=_dedupe(args.in_progress),
        spec_refs=_dedupe(args.spec_ref),
        evidence_refs=_dedupe(args.evidence_ref),
        recovery_commands=_dedupe(args.recovery_command),
    )
    return {
        'checkpoint_id': checkpoint_id,
        'metadata': {
            'timestamp': str(transition_capsule.get('updated') or ''),
            'owner': str(transition_capsule.get('actor_id') or ''),
            'branch': str(transition_capsule.get('branch') or ''),
            'stage': args.stage.strip(),
            'status': str(transition_capsule.get('status') or ''),
        },
        'work_ledger': {
            'work_items': list(transition_capsule.get('work_items') or []),
            'in_progress': list(transition_capsule.get('in_progress') or []),
            'blocked': list(transition_capsule.get('blockers') or []),
            'next_action': str(transition_capsule.get('next_action') or ''),
            'recovery_commands': list(transition_capsule.get('recovery_commands') or []),
        },
        'spec_ledger': {
            'touched_refs': list(transition_capsule.get('spec_refs') or []),
        },
        'validation_ledger': {
            'evidence_refs': list(transition_capsule.get('evidence_refs') or []),
        },
        'transition_capsule': transition_capsule,
    }


def _render_handoff(payload: dict, args: SimpleNamespace) -> str:
    """Render handoff markdown from checkpoint payload."""
    metadata = payload.get('metadata', {})
    capsule = resolve_transition_capsule_snapshot(payload)
    status = str(capsule.get('status', '')).strip().lower()
    blocked = list(capsule.get('blockers') or [])
    work_items = list(capsule.get('work_items') or [])
    in_progress = list(capsule.get('in_progress') or [])
    recovery_commands = list(capsule.get('recovery_commands') or [])
    evidence_refs = list(capsule.get('evidence_refs') or [])
    touched_refs = list(capsule.get('spec_refs') or [])
    stage = str(capsule.get('subject_id') or metadata.get('stage') or '').strip()

    lines = [
        '# Handoff: {0}'.format(payload.get('checkpoint_id', 'unknown')),
        '',
        '- **Timestamp**: {0}'.format(capsule.get('updated') or metadata.get('timestamp', '')),
        '- **Owner**: {0}'.format(capsule.get('actor_id') or metadata.get('owner', '')),
        '- **Branch**: {0}'.format(capsule.get('branch') or metadata.get('branch', '')),
        '- **Stage**: {0}'.format(stage),
        '- **Status**: {0}'.format(capsule.get('status') or metadata.get('status', '')),
        '',
        '---',
        '',
        '## Last Completed Step',
        '',
        str(capsule.get('last_step') or args.handoff_last_step.strip() or 'TBD'),
        '',
        '---',
        '',
        '## Recovery Start Step',
        '',
        str(capsule.get('next_action') or ''),
        '',
        '---',
        '',
        '## Blockers',
        '',
    ]
    if isinstance(blocked, list) and blocked:
        lines.extend(['- {0}'.format(item) for item in blocked])
    elif status == 'red':
        lines.append('- TODO: fill blocker detail for red status.')
    else:
        lines.append('- None')

    lines.extend(
        [
            '',
            '---',
            '',
            '## Work Items',
            '',
        ]
    )
    if isinstance(work_items, list) and work_items:
        lines.extend(['- {0}'.format(item) for item in work_items])
    else:
        lines.append('- None')

    lines.extend(
        [
            '',
            '---',
            '',
            '## In Progress',
            '',
        ]
    )
    if isinstance(in_progress, list) and in_progress:
        lines.extend(['- {0}'.format(item) for item in in_progress])
    else:
        lines.append('- None')

    lines.extend(
        [
            '',
            '---',
            '',
            '## Evidence References',
            '',
        ]
    )
    if isinstance(evidence_refs, list) and evidence_refs:
        lines.extend(['- {0}'.format(item) for item in evidence_refs])
    else:
        lines.append('- None')

    lines.extend(
        [
            '',
            '---',
            '',
            '## Spec References',
            '',
        ]
    )
    if isinstance(touched_refs, list) and touched_refs:
        lines.extend(['- {0}'.format(item) for item in touched_refs])
    else:
        lines.append('- None')

    lines.extend(
        [
            '',
            '---',
            '',
            '## Recommended Commands',
            '',
        ]
    )
    if recovery_commands:
        lines.extend(['- `{0}`'.format(item) for item in recovery_commands])
    elif str(capsule.get('next_action') or '').strip():
        lines.append('- `{0}`'.format(str(capsule.get('next_action') or '').strip()))
    else:
        lines.append('- None')

    lines.extend(
        [
            '',
            '---',
            '',
            '## Rollback Hint',
            '',
            str(capsule.get('rollback_hint') or '')
            or args.handoff_rollback_hint.strip()
            or 'Revert the current step commit and resume from previous checkpoint.',
            '',
        ]
    )
    return '\n'.join(lines)


def _resolve_owner() -> str:
    """Resolve owner from environment with stable fallback."""
    for key in ('AGENT_ID', 'USERNAME', 'USER'):
        raw = str((os.environ.get(key) or '')).strip()
        if raw:
            return raw
    return 'unknown'


def _resolve_branch() -> str:
    """Resolve current git branch with safe fallback."""
    branch = git_head_branch(repo_root())
    token = (branch or '').strip()
    return token or 'unknown'


def _dedupe(values: List[str]) -> List[str]:
    """Return stable deduped non-empty values."""
    result: List[str] = []
    for raw in values:
        token = str(raw).strip()
        if token and token not in result:
            result.append(token)
    return result


def _utc_iso() -> str:
    """Return UTC timestamp in ISO8601 seconds precision."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _utc_id() -> str:
    """Return compact UTC timestamp id."""
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def _default_checkpoint_id(stage: str) -> str:
    """Return a default checkpoint id that is stage-aware and collision-resistant."""
    stage_token = _normalize_stage_token(stage)
    return '{0}-{1}'.format(_utc_id(), stage_token)


def _normalize_stage_token(stage: str) -> str:
    """Normalize stage text into a stable token for artifact filenames."""
    token = re.sub(r'[^a-z0-9]+', '-', str(stage).strip().lower())
    token = token.strip('-')
    return token or 'stage'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
