"""Daily snapshot workflow control.

Responsibility: run daily evidence snapshots from package-owned workflow commands.
Usage: invoke via `di-effect repo workflow daily-snapshot` or import helpers in tests.
Boundary: workflow orchestration and evidence lifecycle only; step planning lives in planning.py.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.runtime.time import utc_now
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.snapshots.daily.defaults import DEFAULTS
from di_effect_tooling.workflow.execution.snapshots.daily.planning import DailySnapshotStep
from di_effect_tooling.workflow.execution.snapshots.daily.planning import build_snapshot_steps
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.identifiers import normalize_execution_id
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run daily evidence snapshots.', add_completion=False)


@app.command(help='Run daily evidence snapshots.')
def run(  # noqa: PLR0913
    ctx: typer.Context,
    snapshot_id: Optional[str] = typer.Option(DEFAULTS.snapshot_id, '--snapshot-id'),
    evidence_tag: Optional[str] = evidence_tag_option(default=DEFAULTS.evidence_tag),
    skip_policy: bool = typer.Option(DEFAULTS.skip_policy, '--skip-policy'),
    include_work_tracking_sync: bool = typer.Option(
        DEFAULTS.include_work_tracking_sync,
        '--include-work-tracking-sync',
    ),
    work_tracking_source_provider: Optional[str] = typer.Option(
        DEFAULTS.work_tracking_source_provider,
        '--work-tracking-source-provider',
    ),
    work_tracking_target_provider: Optional[str] = typer.Option(
        DEFAULTS.work_tracking_target_provider,
        '--work-tracking-target-provider',
    ),
    skip_golden_path: bool = typer.Option(DEFAULTS.skip_golden_path, '--skip-golden-path'),
    include_examples: bool = typer.Option(DEFAULTS.include_examples, '--include-examples'),
    include_e2e: bool = typer.Option(DEFAULTS.include_e2e, '--include-e2e'),
    env_file: Optional[str] = env_file_option(default=DEFAULTS.env_file),
    artifacts_dir: str = typer.Option(DEFAULTS.artifacts_dir, '--artifacts-dir'),
    continue_on_failure: bool = typer.Option(
        DEFAULTS.continue_on_failure,
        '--continue-on-failure/--fail-fast',
    ),
    verbose_output: bool = typer.Option(DEFAULTS.verbose_output, '--verbose-output'),
    evidence_dir: Optional[str] = evidence_dir_option(default=DEFAULTS.evidence_dir),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run daily evidence snapshots."""
    return run_local_prepared_command(locals(), runner=run_daily_snapshots)


# ============================================================================
# Public API
# ============================================================================


def run_daily_snapshots(args: object, *, root: Optional[Path] = None) -> int:
    """Execute the daily snapshot workflow."""
    runtime_args = require_runtime_namespace(args)
    validate_evidence_options(
        namespace_optional_str(runtime_args, 'evidence_dir'),
        namespace_optional_str(runtime_args, 'evidence_tag'),
    )
    root_path = Path(root).resolve() if root is not None else repo_root()
    evidence = EvidenceSession.from_args(
        root=root_path,
        args=runtime_args,
        log_name='daily-snapshot.log',
        metadata={'tool': 'daily_snapshot'},
    )
    snapshot_id = normalize_execution_id(
        getattr(runtime_args, 'snapshot_id', None),
        default=utc_now_token(separator='_', suffix=''),
    )
    if getattr(runtime_args, 'snapshot_id', None) is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='snapshot id not provided',
            decision=f'use generated snapshot id {snapshot_id}',
            alternatives=['pass --snapshot-id'],
            reason='keep evidence grouped by stable id',
        )
    if bool(getattr(runtime_args, 'verbose_output', False)):
        evidence.emit(f'snapshot_id={snapshot_id}')
        if evidence.evidence_dir:
            evidence.emit(f'evidence_dir={evidence.evidence_dir}')
    env = apply_pythonpath(root=root_path)
    planned_steps = build_snapshot_steps(runtime_args, snapshot_id=snapshot_id)
    step_records: List[dict] = []
    exit_code = _run_snapshot_steps(
        planned_steps,
        base_evidence_dir=evidence.evidence_dir,
        evidence=evidence,
        env=env,
        root=root_path,
        steps=step_records,
        continue_on_failure=bool(getattr(runtime_args, 'continue_on_failure', False)),
    )
    _write_summary(evidence.evidence_dir, snapshot_id=snapshot_id, steps=step_records)
    finalize_evidence_run(
        evidence,
        'daily_snapshot',
        exit_code=exit_code,
        extra={'snapshot_id': snapshot_id},
    )
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _run_snapshot_steps(
    planned_steps: Sequence[DailySnapshotStep],
    *,
    base_evidence_dir: Optional[Path],
    evidence: EvidenceSession,
    env: Mapping[str, str],
    root: Path,
    steps: List[dict],
    continue_on_failure: bool,
) -> int:
    execute = make_evidence_execute(evidence)
    exit_code = 0
    for step in planned_steps:
        step_code = _run_step(
            step,
            base_evidence_dir=base_evidence_dir,
            evidence=evidence,
            env=env,
            root=root,
            steps=steps,
            execute=execute,
        )
        if step_code != 0 and exit_code == 0:
            exit_code = step_code
        if step_code != 0 and not continue_on_failure:
            break
    return exit_code


def _run_step(
    step: DailySnapshotStep,
    *,
    base_evidence_dir: Optional[Path],
    evidence: object,
    env: Mapping[str, str],
    root: Path,
    steps: List[dict],
    execute: Callable[[Sequence[str], Optional[Mapping[str, str]], Path], int],
) -> int:
    step_dir = base_evidence_dir / step.evidence_suffix if base_evidence_dir else None
    command = list(step.command)
    if step.include_evidence_dir and step_dir is not None:
        command.extend(['--evidence-dir', str(step_dir)])
    started_at = utc_now()
    exit_code = run_labeled_command(
        f'Running {step.name}',
        command,
        cwd=root,
        env=env,
        emit=getattr(evidence, 'emit', None),
        execute=execute,
        emit_failure=False,
    )
    steps.append(
        {
            'name': step.name,
            'command': list(step.command),
            'evidence_dir': str(step_dir) if step_dir else None,
            'started_at': started_at,
            'finished_at': utc_now(),
            'exit_code': exit_code,
        }
    )
    return exit_code


def _write_summary(
    evidence_dir: Optional[Path], *, snapshot_id: str, steps: Sequence[dict]
) -> None:
    if evidence_dir is None:
        return
    path = evidence_dir / 'daily-snapshot.json'
    payload = {'snapshot_id': snapshot_id, 'steps': list(steps)}
    write_json_document(path, payload, indent=2, sort_keys=True, ensure_parent=True)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
