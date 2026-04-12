"""Run daily evidence snapshots for policy and data platform golden path."""

# ============================================================================
# Imports
# ============================================================================

import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.golden_path_artifact_defaults import GOLDEN_PATH_ARTIFACTS_ROOT
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_RUN_DAILY_SNAPSHOTS_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/daily_snapshots.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'daily_snapshots.toml')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run daily SSOT evidence snapshots.', add_completion=False)

# Helpers


_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)


def _optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


_DEFAULTS = SimpleNamespace(
    snapshot_id=_optional_profile_text(_PROFILE['defaults']['snapshot_id']),
    skip_policy=bool(_PROFILE['defaults']['skip_policy']),
    include_work_tracking_ops_cycle=bool(_PROFILE['defaults']['include_work_tracking_ops_cycle']),
    work_tracking_source_provider=_optional_profile_text(
        _PROFILE['defaults']['work_tracking_source_provider']
    ),
    work_tracking_target_provider=_optional_profile_text(
        _PROFILE['defaults']['work_tracking_target_provider']
    ),
    work_tracking_run_master_switch_snapshot=bool(
        _PROFILE['defaults']['work_tracking_run_master_switch_snapshot']
    ),
    skip_golden_path=bool(_PROFILE['defaults']['skip_golden_path']),
    include_examples=bool(_PROFILE['defaults']['include_examples']),
    include_e2e=bool(_PROFILE['defaults']['include_e2e']),
    env_file=_optional_profile_text(_PROFILE['defaults']['env_file']),
    artifacts_dir=str(_PROFILE['defaults']['artifacts_dir'] or GOLDEN_PATH_ARTIFACTS_ROOT),
    continue_on_failure=bool(_PROFILE['defaults']['continue_on_failure']),
    verbose_output=bool(_PROFILE['defaults']['verbose_output']),
    evidence_dir=_optional_profile_text(_PROFILE['defaults']['evidence_dir']),
    evidence_tag=_optional_profile_text(_PROFILE['defaults']['evidence_tag']),
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    snapshot_id: Optional[str] = typer.Option(
        _DEFAULTS.snapshot_id,
        '--snapshot-id',
        help='Snapshot identifier override.',
    ),
    skip_policy: bool = typer.Option(
        _DEFAULTS.skip_policy,
        '--skip-policy',
        help='Skip policy gates.',
    ),
    include_work_tracking_ops_cycle: bool = typer.Option(
        _DEFAULTS.include_work_tracking_ops_cycle,
        '--include-work-tracking-ops-cycle',
        help='Include one work-tracking ops-cycle run in the snapshot chain.',
    ),
    work_tracking_source_provider: Optional[str] = typer.Option(
        _DEFAULTS.work_tracking_source_provider,
        '--work-tracking-source-provider',
        help='Optional source provider override for work-tracking ops-cycle.',
    ),
    work_tracking_target_provider: Optional[str] = typer.Option(
        _DEFAULTS.work_tracking_target_provider,
        '--work-tracking-target-provider',
        help='Optional target provider override for work-tracking ops-cycle.',
    ),
    work_tracking_run_master_switch_snapshot: bool = typer.Option(
        _DEFAULTS.work_tracking_run_master_switch_snapshot,
        '--work-tracking-run-master-switch-snapshot',
        help='Enable master-switch snapshot inside work-tracking ops-cycle.',
    ),
    skip_golden_path: bool = typer.Option(
        _DEFAULTS.skip_golden_path,
        '--skip-golden-path',
        help='Skip golden path run.',
    ),
    include_examples: bool = typer.Option(
        _DEFAULTS.include_examples,
        '--include-examples',
        help='Include data platform examples.',
    ),
    include_e2e: bool = typer.Option(
        _DEFAULTS.include_e2e,
        '--include-e2e',
        help='Include e2e examples.',
    ),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Environment file for examples.',
    ),
    artifacts_dir: str = typer.Option(
        _DEFAULTS.artifacts_dir,
        '--artifacts-dir',
        help='Artifacts directory for golden path.',
    ),
    continue_on_failure: bool = typer.Option(
        _DEFAULTS.continue_on_failure,
        '--continue-on-failure',
        help='Continue on failures.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        snapshot_id=snapshot_id,
        skip_policy=skip_policy,
        include_work_tracking_ops_cycle=include_work_tracking_ops_cycle,
        work_tracking_source_provider=work_tracking_source_provider,
        work_tracking_target_provider=work_tracking_target_provider,
        work_tracking_run_master_switch_snapshot=work_tracking_run_master_switch_snapshot,
        skip_golden_path=skip_golden_path,
        include_examples=include_examples,
        include_e2e=include_e2e,
        env_file=env_file,
        artifacts_dir=artifacts_dir,
        continue_on_failure=continue_on_failure,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute the daily snapshot workflow."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='daily-snapshot.log',
        metadata={
            'tool': 'run_daily_snapshots',
            'skip_policy': args.skip_policy,
            'include_work_tracking_ops_cycle': args.include_work_tracking_ops_cycle,
            'skip_golden_path': args.skip_golden_path,
            'include_examples': args.include_examples,
            'include_e2e': args.include_e2e,
        },
    )

    snapshot_id = _safe_id(args.snapshot_id or args.evidence_tag or _utc_stamp())
    base_evidence_dir = evidence.evidence_dir
    if args.snapshot_id is None and base_evidence_dir:
        record_assumption(
            base_evidence_dir,
            context='snapshot id not provided',
            decision=f'use auto snapshot id {snapshot_id}',
            alternatives=['explicit --snapshot-id'],
            reason='ensure reproducible evidence grouping without manual input',
        )
    if args.verbose_output:
        evidence.emit(f'snapshot_id={snapshot_id}')
        if base_evidence_dir:
            evidence.emit(f'evidence_dir={base_evidence_dir}')

    env = apply_pythonpath(root=root)

    steps: List[Dict[str, object]] = []
    started_at = _utc_now()
    exit_code = 0

    try:
        exit_code = _run_snapshot_steps(
            args,
            snapshot_id=snapshot_id,
            base_evidence_dir=base_evidence_dir,
            evidence=evidence,
            env=env,
            root=root,
            steps=steps,
        )
    finally:
        finished_at = _utc_now()
        summary_path = None
        if base_evidence_dir:
            summary_path = base_evidence_dir / 'daily-snapshot.json'
            payload = {
                'snapshot_id': snapshot_id,
                'started_at': started_at,
                'finished_at': finished_at,
                'steps': steps,
            }
            write_json_document(
                summary_path,
                payload,
                indent=2,
                sort_keys=True,
                ensure_ascii=True,
                encoding='utf-8',
            )
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'daily_snapshot',
            extra={
                'status': status,
                'exit_code': exit_code,
                'snapshot_id': snapshot_id,
                'summary': str(summary_path) if summary_path else None,
            },
        )
        evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_stamp() -> str:
    """Return utc stamp."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: Optional[str]) -> str:
    """Return safe ID."""
    if not value:
        return 'snapshot'
    cleaned = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            cleaned.append(ch)
        else:
            cleaned.append('_')
    candidate = ''.join(cleaned).strip('_')
    return candidate or 'snapshot'


def _build_command(
    base: List[str],
    evidence_dir: Optional[Path],
    *,
    include_evidence_dir: bool = True,
) -> List[str]:
    """Build command."""
    command = list(base)
    if include_evidence_dir and evidence_dir:
        command.extend(['--evidence-dir', str(evidence_dir)])
    return command


def _run_step(
    name: str,
    command: List[str],
    evidence_suffix: str,
    *,
    base_evidence_dir: Optional[Path],
    evidence: EvidenceSession,
    env: dict,
    root: Path,
    steps: List[Dict[str, object]],
    include_evidence_dir: bool = True,
) -> int:
    """Run step."""
    execute = make_evidence_execute(evidence)
    step_dir = base_evidence_dir / evidence_suffix if base_evidence_dir else None
    step_start = _utc_now()
    step_code = run_labeled_command(
        'Running {0}'.format(name),
        _build_command(command, step_dir, include_evidence_dir=include_evidence_dir),
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    step_end = _utc_now()
    steps.append(
        {
            'name': name,
            'command': command,
            'evidence_dir': str(step_dir) if step_dir else None,
            'started_at': step_start,
            'finished_at': step_end,
            'exit_code': step_code,
        }
    )
    return step_code


def _run_policy_step(
    args: SimpleNamespace,
    *,
    base_evidence_dir: Optional[Path],
    evidence: EvidenceSession,
    env: dict,
    root: Path,
    steps: List[Dict[str, object]],
) -> Optional[int]:
    """Run policy step."""
    if args.skip_policy:
        return None
    return _run_step(
        'policy_gates',
        [sys.executable, 'scripts/run/run_policy.py'],
        'policy',
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
    )


def _run_golden_path_step(
    args: SimpleNamespace,
    *,
    snapshot_id: str,
    base_evidence_dir: Optional[Path],
    evidence: EvidenceSession,
    env: dict,
    root: Path,
    steps: List[Dict[str, object]],
) -> Optional[int]:
    """Run golden path step."""
    if args.skip_golden_path:
        return None
    golden_args = [
        sys.executable,
        'scripts/run/run_data_platform_golden_path.py',
        '--artifacts-dir',
        args.artifacts_dir,
        '--run-id',
        snapshot_id,
    ]
    return _run_step(
        'data_platform_golden_path',
        golden_args,
        'golden-path',
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
    )


def _run_work_tracking_ops_cycle_step(
    args: SimpleNamespace,
    *,
    snapshot_id: str,
    base_evidence_dir: Optional[Path],
    evidence: EvidenceSession,
    env: dict,
    root: Path,
    steps: List[Dict[str, object]],
) -> Optional[int]:
    """Run optional work-tracking ops-cycle step."""
    if not bool(args.include_work_tracking_ops_cycle):
        return None
    ops_args = [
        sys.executable,
        'scripts/run/run_work_tracking_ops_cycle.py',
        '--run-id',
        '{0}_ops_cycle'.format(snapshot_id),
    ]
    source_provider = str(getattr(args, 'work_tracking_source_provider', '') or '').strip()
    if source_provider:
        ops_args.extend(['--source-provider', source_provider])
    target_provider = str(getattr(args, 'work_tracking_target_provider', '') or '').strip()
    if target_provider:
        ops_args.extend(['--target-provider', target_provider])
    if bool(getattr(args, 'work_tracking_run_master_switch_snapshot', False)):
        ops_args.append('--run-master-switch-snapshot')
    else:
        ops_args.append('--skip-master-switch-snapshot')
    env_file = str(getattr(args, 'env_file', '') or '').strip()
    if env_file:
        ops_args.extend(['--env-file', env_file])
    return _run_step(
        'work_tracking_ops_cycle',
        ops_args,
        'work-tracking-ops-cycle',
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
        include_evidence_dir=False,
    )


def _run_examples_step(
    args: SimpleNamespace,
    *,
    base_evidence_dir: Optional[Path],
    evidence: EvidenceSession,
    env: dict,
    root: Path,
    steps: List[Dict[str, object]],
) -> Optional[int]:
    """Run examples step."""
    if not args.include_examples:
        return None
    examples_args = [sys.executable, 'scripts/run/run_data_platform_examples.py']
    if args.include_e2e:
        examples_args.append('--include-e2e')
    if args.env_file:
        examples_args.extend(['--env-file', args.env_file])
    return _run_step(
        'data_platform_examples',
        examples_args,
        'examples',
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
    )


def _run_snapshot_steps(
    args: SimpleNamespace,
    *,
    snapshot_id: str,
    base_evidence_dir: Optional[Path],
    evidence: EvidenceSession,
    env: dict,
    root: Path,
    steps: List[Dict[str, object]],
) -> int:
    """Run snapshot steps."""
    exit_code = 0
    step_code = _run_policy_step(
        args,
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
    )
    if step_code is not None and step_code != 0:
        exit_code = step_code
        if not args.continue_on_failure:
            return exit_code

    step_code = _run_work_tracking_ops_cycle_step(
        args,
        snapshot_id=snapshot_id,
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
    )
    if step_code is not None and step_code != 0:
        exit_code = step_code
        if not args.continue_on_failure:
            return exit_code

    step_code = _run_golden_path_step(
        args,
        snapshot_id=snapshot_id,
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
    )
    if step_code is not None and step_code != 0:
        exit_code = step_code
        if not args.continue_on_failure:
            return exit_code

    step_code = _run_examples_step(
        args,
        base_evidence_dir=base_evidence_dir,
        evidence=evidence,
        env=env,
        root=root,
        steps=steps,
    )
    if step_code is not None and step_code != 0:
        exit_code = step_code
        if not args.continue_on_failure:
            return exit_code
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
