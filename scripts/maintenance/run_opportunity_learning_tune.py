"""Run the opportunity learning/tuning bundle and verify fresh skill task sync."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_tooling.repo.opportunity_learning_runtime as learning_tune_runtime
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITY_TASKS_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_SYNC_POLICY_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_TASKS_JSON
from di_effect_tooling.repo.opportunity_learning_runtime import describe_opportunity_sync_snapshot
from di_effect_tooling.repo.opportunity_learning_runtime import load_refactor_sync_summary
from di_effect_tooling.repo.opportunity_learning_runtime import load_skill_discovery_health
from di_effect_tooling.repo.opportunity_learning_runtime import load_skill_sync_summary
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command
from di_effect_tooling.workflow.telemetry import parse_utc_timestamp

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
UNATTENDED_PROFILE = 'unattended'
PROFILE_DEFAULT = UNATTENDED_PROFILE
VALID_PROFILES = {'interactive', 'supervised', UNATTENDED_PROFILE}
DISCOVER_SKILL_OPPORTUNITIES_LABEL = 'Discover skill opportunities'
SYNC_SKILL_TASKS_LABEL = 'Sync skill evolution tasks'
REPORT_FRESHNESS_GRACE_SECONDS = 2
UNATTENDED_SKILL_SYNC_CANARY_CREATE_LIMIT = 1

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run the shared opportunity learning/tuning bundle and verify fresh skill sync.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    profile: str = typer.Option(
        PROFILE_DEFAULT,
        '--profile',
        help='Tuning profile: interactive, supervised, or unattended.',
    ),
    fail_fast: bool = typer.Option(
        False,
        '--fail-fast/--keep-going',
        help='Stop after the first failed tune step.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the opportunity learning/tuning bundle."""
    args = SimpleNamespace(profile=profile, fail_fast=fail_fast)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    profile_value = str(args.profile or '').strip().lower()
    if profile_value not in VALID_PROFILES:
        raise typer.BadParameter('profile must be interactive, supervised, or unattended.')
    args.profile = profile_value
    return _run(args)


def _summarize_skip_reasons(raw: object) -> Dict[str, object]:
    """Expose the shared skip-summary helper for local compatibility tests."""
    return learning_tune_runtime._summarize_skip_reasons(raw)  # noqa: SLF001


def _build_bundle_command(*, profile: str, fail_fast: bool) -> List[str]:
    """Expose the shared bundle-command builder for local compatibility tests."""
    return learning_tune_runtime.build_bundle_command(profile=profile, fail_fast=fail_fast)


def _run(args: SimpleNamespace) -> int:
    """Execute the tune bundle with consistent labeling."""
    root = repo_root()
    failures: List[Dict[str, object]] = []
    commands = _build_commands(profile=str(args.profile))
    discovery_report_status = 'not_checked'
    discovery_health_status = 'not_checked'
    discovery_status = 'not_checked'
    sync_report_status = 'not_checked'
    sync_planned_summary = 'not_checked'
    sync_refresh_summary = 'not_checked'
    sync_preview_summary = 'not_checked'
    sync_top_skip_summary = 'not_checked'
    sync_open_skip_summary = 'not_checked'
    sync_capacity_skip_summary = 'not_checked'
    sync_converged_skip_summary = 'not_checked'
    sync_business_skip_summary = 'not_checked'
    refactor_report_status = 'not_checked'
    refactor_generated_at = 'not_checked'
    refactor_age_minutes = 'not_checked'
    refactor_planned_summary = 'not_checked'
    refactor_refresh_summary = 'not_checked'
    refactor_preview_summary = 'not_checked'
    refactor_top_skip_summary = 'not_checked'
    refactor_capacity_skip_summary = 'not_checked'
    refactor_converged_skip_summary = 'not_checked'
    refactor_business_skip_summary = 'not_checked'
    for row in commands:
        label = str(row.get('label') or '')
        command = list(row.get('command') or [])
        command_started_at = datetime.now(timezone.utc)
        exit_code = int(run_labeled_command(label, command, cwd=root))
        if exit_code != 0:
            failures.append({'label': label, 'exit_code': exit_code})
            if label == DISCOVER_SKILL_OPPORTUNITIES_LABEL:
                discovery_report_status = 'command_failed'
                discovery_health_status = 'command_failed'
                discovery_status = 'command_failed'
            if label == SYNC_SKILL_TASKS_LABEL:
                sync_report_status = 'command_failed'
            if bool(args.fail_fast):
                break
            continue
        if label == DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            (
                discovery_report_status,
                discovery_health_status,
                discovery_status,
                discovery_failure,
                input_issues,
            ) = _verify_discovery_report(
                root=root,
                started_at=command_started_at,
            )
            if input_issues:
                emit_line(
                    'Opportunity discovery health {0}: status={1}, inputs={2}, path={3}'.format(
                        discovery_health_status,
                        discovery_status,
                        ', '.join(input_issues),
                        root / SKILLS_OPPORTUNITIES_JSON,
                    )
                )
            if discovery_failure is not None:
                failures.append(discovery_failure)
                emit_line(
                    'Opportunity learning tune discovery report check failed: status={0}, path={1}'.format(
                        discovery_report_status,
                        root / SKILLS_OPPORTUNITIES_JSON,
                    )
                )
                if bool(args.fail_fast):
                    break
            continue
        if label == SYNC_SKILL_TASKS_LABEL:
            sync_report_status, sync_failure = _verify_sync_report(
                root=root,
                started_at=command_started_at,
            )
            if sync_report_status == 'fresh':
                sync_summary = load_skill_sync_summary(root=root)
                sync_operator_view = describe_opportunity_sync_snapshot(sync_summary)
                sync_planned_summary = str(sync_operator_view.get('planned') or '0')
                sync_refresh_summary = str(sync_operator_view.get('refreshed') or '0')
                sync_preview_summary = str(sync_operator_view.get('preview_actions') or '0')
                sync_top_skip_summary = str(sync_operator_view.get('top_skip') or 'none')
                sync_open_skip_summary = str(sync_operator_view.get('open_skips') or '0(none)')
                sync_capacity_skip_summary = str(
                    sync_operator_view.get('capacity_skips') or '0(none)'
                )
                sync_converged_skip_summary = str(
                    sync_operator_view.get('converged_skips') or '0(none)'
                )
                sync_business_skip_summary = str(
                    sync_operator_view.get('business_skips') or '0(none)'
                )
                emit_line(
                    'Opportunity sync summary: provider={0}, mode={1}/{2}, planned={3}, refreshed={4}, preview_actions={5}, skipped={6}, open_skips={7}, capacity_skips={8}, converged_skips={9}, business_skips={10}, top_skip={11}'.format(
                        str(sync_operator_view.get('provider') or 'unknown'),
                        str(sync_operator_view.get('execution_mode') or 'dry-run'),
                        str(sync_operator_view.get('apply_mode') or 'unknown'),
                        sync_planned_summary,
                        sync_refresh_summary,
                        sync_preview_summary,
                        int(sync_operator_view.get('skipped') or 0),
                        sync_open_skip_summary,
                        sync_capacity_skip_summary,
                        sync_converged_skip_summary,
                        sync_business_skip_summary,
                        sync_top_skip_summary,
                    )
                )
            if sync_failure is not None:
                failures.append(sync_failure)
                emit_line(
                    'Opportunity learning tune sync report check failed: status={0}, path={1}'.format(
                        sync_report_status,
                        root / SKILLS_OPPORTUNITY_TASKS_JSON,
                    )
                )
                if bool(args.fail_fast):
                    break
    refactor_summary = load_refactor_sync_summary(root=root)
    refactor_snapshot = describe_opportunity_sync_snapshot(refactor_summary)
    refactor_report_status = str(refactor_snapshot.get('report_status') or 'missing')
    refactor_generated_at = str(refactor_snapshot.get('generated_at') or 'none')
    refactor_age_value = refactor_snapshot.get('age_minutes')
    refactor_age_minutes = (
        'none' if refactor_age_value in (None, '', 'none') else str(refactor_age_value)
    )
    refactor_planned_summary = str(refactor_snapshot.get('planned') or '0')
    refactor_refresh_summary = str(refactor_snapshot.get('refreshed') or '0')
    refactor_preview_summary = str(refactor_snapshot.get('preview_actions') or '0')
    refactor_top_skip_summary = str(refactor_snapshot.get('top_skip') or 'none')
    refactor_capacity_skip_summary = str(refactor_snapshot.get('capacity_skips') or '0(none)')
    refactor_converged_skip_summary = str(refactor_snapshot.get('converged_skips') or '0(none)')
    refactor_business_skip_summary = str(refactor_snapshot.get('business_skips') or '0(none)')
    if bool(refactor_summary.get('report_present')):
        emit_line(
            'Refactor sync snapshot: report={0}, generated_at={1}, age_minutes={2}, provider={3}, mode={4}/{5}, planned={6}, refreshed={7}, preview_actions={8}, skipped={9}, capacity_skips={10}, converged_skips={11}, business_skips={12}, top_skip={13}'.format(
                refactor_report_status,
                refactor_generated_at,
                refactor_age_minutes,
                str(refactor_snapshot.get('provider') or 'unknown'),
                str(refactor_snapshot.get('execution_mode') or 'dry-run'),
                str(refactor_snapshot.get('apply_mode') or 'unknown'),
                refactor_planned_summary,
                refactor_refresh_summary,
                refactor_preview_summary,
                int(refactor_snapshot.get('skipped') or 0),
                refactor_capacity_skip_summary,
                refactor_converged_skip_summary,
                refactor_business_skip_summary,
                refactor_top_skip_summary,
            )
        )
    else:
        refactor_report_status = 'missing'
        refactor_generated_at = 'none'
        refactor_age_minutes = 'none'
        emit_line(
            'Refactor sync snapshot: report=missing, path={0}'.format(
                root / REFACTOR_OPPORTUNITY_TASKS_JSON,
            )
        )
    emit_line(
        'Opportunity learning tune: profile={0}, commands={1}, failed={2}, discovery_report={3}, discovery_inputs={4}, discovery_status={5}, sync_report={6}, sync_planned={7}, sync_refreshed={8}, sync_preview_actions={9}, sync_open_skips={10}, sync_capacity_skips={11}, sync_converged_skips={12}, sync_business_skips={13}, sync_top_skip={14}, refactor_report={15}, refactor_generated_at={16}, refactor_age_minutes={17}, refactor_planned={18}, refactor_refreshed={19}, refactor_preview_actions={20}, refactor_capacity_skips={21}, refactor_converged_skips={22}, refactor_business_skips={23}, refactor_top_skip={24}'.format(
            args.profile,
            len(commands),
            len(failures),
            discovery_report_status,
            discovery_health_status,
            discovery_status,
            sync_report_status,
            sync_planned_summary,
            sync_refresh_summary,
            sync_preview_summary,
            sync_open_skip_summary,
            sync_capacity_skip_summary,
            sync_converged_skip_summary,
            sync_business_skip_summary,
            sync_top_skip_summary,
            refactor_report_status,
            refactor_generated_at,
            refactor_age_minutes,
            refactor_planned_summary,
            refactor_refresh_summary,
            refactor_preview_summary,
            refactor_capacity_skip_summary,
            refactor_converged_skip_summary,
            refactor_business_skip_summary,
            refactor_top_skip_summary,
        )
    )
    return 0 if not failures else 1


def __getattr__(name: str) -> object:
    """Expose bounded compatibility helpers without reintroducing public definitions."""
    if name == 'build_bundle_command':
        return _build_bundle_command
    raise AttributeError(name)


def _build_commands(*, profile: str) -> List[Dict[str, object]]:
    """Build the ordered tune command bundle."""
    python = sys.executable
    normalized_profile = str(profile).strip().lower() or PROFILE_DEFAULT
    return [
        {
            'label': 'Tune skill opportunity weights',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_skill_opportunity_weights',
                '--profile',
                normalized_profile,
            ],
        },
        {
            'label': DISCOVER_SKILL_OPPORTUNITIES_LABEL,
            'command': [
                python,
                '-m',
                'scripts.maintenance.discover_skill_opportunities',
            ],
        },
        {
            'label': 'Tune skill sync policy',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_skill_sync_policy',
                '--profile',
                normalized_profile,
            ],
        },
        {
            'label': 'Tune refactor opportunity weights',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_refactor_opportunity_weights',
                '--profile',
                normalized_profile,
            ],
        },
        {
            'label': 'Tune refactor sync policy',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_refactor_sync_policy',
                '--profile',
                normalized_profile,
            ],
        },
        {
            'label': SYNC_SKILL_TASKS_LABEL,
            'command': _build_skill_sync_command(
                python=python,
                profile=normalized_profile,
            ),
        },
    ]


def _build_skill_sync_command(*, python: str, profile: str) -> List[str]:
    """Build the sync command, using canary mode for unattended runs."""
    command = [
        python,
        '-m',
        'scripts.maintenance.sync_skill_evolution_tasks',
        '--apply',
        '--policy-json',
        SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
    ]
    if str(profile).strip().lower() == UNATTENDED_PROFILE:
        command.extend(
            [
                '--apply-mode',
                'canary',
                '--canary-create-limit',
                str(UNATTENDED_SKILL_SYNC_CANARY_CREATE_LIMIT),
            ]
        )
    return command


def _verify_discovery_report(
    *,
    root: Path,
    started_at: datetime,
) -> Tuple[str, str, str, Optional[Dict[str, object]], List[str]]:
    """Verify that the discovery report was refreshed and expose health details."""
    report_path = root / SKILLS_OPPORTUNITIES_JSON
    if not report_path.exists():
        return (
            'missing',
            'not_checked',
            'not_checked',
            {
                'label': DISCOVER_SKILL_OPPORTUNITIES_LABEL,
                'exit_code': 1,
                'reason': 'missing',
            },
            [],
        )
    freshness_cutoff = started_at - timedelta(seconds=REPORT_FRESHNESS_GRACE_SECONDS)
    modified_at = datetime.fromtimestamp(report_path.stat().st_mtime, tz=timezone.utc)
    payload = _load_json(report_path)
    generated_at = parse_utc_timestamp(str(payload.get('generated_at') or ''))
    if modified_at < freshness_cutoff and (generated_at is None or generated_at < freshness_cutoff):
        return (
            'stale',
            'not_checked',
            'not_checked',
            {
                'label': DISCOVER_SKILL_OPPORTUNITIES_LABEL,
                'exit_code': 1,
                'reason': 'stale',
            },
            [],
        )
    discovery_health = load_skill_discovery_health(root=root)
    discovery_status = str(discovery_health.get('status') or 'unknown')
    discovery_health_status = str(discovery_health.get('inputs_status') or 'healthy')
    return (
        'fresh',
        discovery_health_status,
        discovery_status,
        None,
        [
            str(item).strip()
            for item in (
                list(discovery_health.get('blocking_inputs') or [])
                + list(discovery_health.get('warning_inputs') or [])
            )
            if str(item).strip()
        ],
    )


def _verify_sync_report(
    *, root: Path, started_at: datetime
) -> Tuple[str, Optional[Dict[str, object]]]:
    """Verify that the sync report was refreshed by this bundle run."""
    report_path = root / SKILLS_OPPORTUNITY_TASKS_JSON
    if not report_path.exists():
        return 'missing', {'label': SYNC_SKILL_TASKS_LABEL, 'exit_code': 1, 'reason': 'missing'}
    freshness_cutoff = started_at - timedelta(seconds=REPORT_FRESHNESS_GRACE_SECONDS)
    modified_at = datetime.fromtimestamp(report_path.stat().st_mtime, tz=timezone.utc)
    if modified_at >= freshness_cutoff:
        return 'fresh', None
    payload = _load_json(report_path)
    generated_at = parse_utc_timestamp(str(payload.get('generated_at') or ''))
    if generated_at is not None and generated_at >= freshness_cutoff:
        return 'fresh', None
    return 'stale', {'label': SYNC_SKILL_TASKS_LABEL, 'exit_code': 1, 'reason': 'stale'}


def _load_json(path: Path) -> Dict[str, object]:
    """Load one JSON object with safe fallback."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
