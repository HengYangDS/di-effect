"""Enforce section header governance across non-Markdown text files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.section_governance_analysis import analyze_file
from di_effect_tooling.repo.section_governance_exceptions import apply_exceptions
from di_effect_tooling.repo.section_governance_policy import SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
from di_effect_tooling.repo.section_governance_policy import (
    SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH,
)
from di_effect_tooling.repo.section_governance_policy import load_exceptions
from di_effect_tooling.repo.section_governance_policy import load_policy
from di_effect_tooling.repo.section_governance_policy import resolve_env_policy_defaults
from di_effect_tooling.repo.section_governance_reporting import build_atlas
from di_effect_tooling.repo.section_governance_reporting import compare_baseline
from di_effect_tooling.repo.section_governance_reporting import load_trend_baseline
from di_effect_tooling.repo.section_governance_reporting import render_section_governance_report
from di_effect_tooling.repo.section_governance_reporting import summarize_results
from di_effect_tooling.repo.section_governance_reporting import write_atlas
from di_effect_tooling.repo.section_governance_result_models import FileResult
from di_effect_tooling.repo.section_governance_targets import filter_targets
from di_effect_tooling.repo.section_governance_targets import resolve_candidates
from di_effect_tooling.repo.section_governance_targets import resolve_profile

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class SectionGovernanceOptions:
    """Normalized CLI options for section governance."""

    check: bool
    fix: bool
    changed_only: bool
    base: Optional[str]
    head: Optional[str]
    config: str
    exceptions: str
    atlas_out: Optional[str]
    profile: Tuple[str, ...]
    warn_only: bool
    dry_run: bool
    init_missing_sections: bool
    trend_baseline: Optional[str]
    fail_on_regression: bool
    paths: Tuple[str, ...]


# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check/fix section-header governance for non-Markdown text files.',
    add_completion=False,
)
PROFILE_OPTION = typer.Option(
    None,
    '--profile',
    help='Restrict execution to one or more profile names.',
)
PATHS_ARGUMENT = typer.Argument(None)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(
        False,
        '--check',
        help='Retained for CLI compatibility; check-only is the default behavior.',
    ),
    fix: bool = typer.Option(False, '--fix', help='Apply in-place fixes when possible.'),
    changed_only: bool = typer.Option(
        False,
        '--changed-only',
        help='Restrict scanning to changed files when git diff data is available.',
    ),
    base: Optional[str] = typer.Option(None, '--base', help='Base git ref for changed-only scans.'),
    head: Optional[str] = typer.Option(None, '--head', help='Head git ref for changed-only scans.'),
    policy_config: str = typer.Option(
        SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH,
        '--policy-config',
        help='Section-governance policy path.',
    ),
    exceptions: str = typer.Option(
        SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH,
        '--exceptions',
        help='Section-governance exceptions registry path.',
    ),
    atlas_out: Optional[str] = typer.Option(
        None,
        '--atlas-out',
        help='Optional machine-readable atlas output path.',
    ),
    profile: Optional[List[str]] = PROFILE_OPTION,
    warn_only: bool = typer.Option(
        False,
        '--warn-only',
        help='Report violations as warnings without failing the command.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Show which files would change; requires --fix.',
    ),
    init_missing_sections: bool = typer.Option(
        False,
        '--init-missing-sections',
        help='Bootstrap missing sections when profile rules provide them; requires --fix.',
    ),
    trend_baseline: Optional[str] = typer.Option(
        None,
        '--trend-baseline',
        help='Optional trend baseline JSON path.',
    ),
    fail_on_regression: bool = typer.Option(
        False,
        '--fail-on-regression',
        help='Fail when trend-baseline metrics regress.',
    ),
    paths: Optional[List[str]] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the section-governance check."""
    args = SimpleNamespace(
        check=check,
        fix=fix,
        changed_only=changed_only,
        base=base,
        head=head,
        policy_config=policy_config,
        exceptions=exceptions,
        atlas_out=atlas_out,
        profile=list(profile or ()),
        warn_only=warn_only,
        dry_run=dry_run,
        init_missing_sections=init_missing_sections,
        trend_baseline=trend_baseline,
        fail_on_regression=fail_on_regression,
        paths=list(paths or ()),
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    options = SectionGovernanceOptions(
        check=bool(args.check),
        fix=bool(args.fix),
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
        config=str(args.policy_config),
        exceptions=str(args.exceptions),
        atlas_out=args.atlas_out,
        profile=tuple(args.profile or ()),
        warn_only=bool(args.warn_only),
        dry_run=bool(args.dry_run),
        init_missing_sections=bool(args.init_missing_sections),
        trend_baseline=args.trend_baseline,
        fail_on_regression=bool(args.fail_on_regression),
        paths=tuple(args.paths or ()),
    )
    return _run(options)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_repo_path(root: Path, raw_path: str) -> Path:
    """Resolve one possibly-relative path against the repository root."""
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return root / path


def _validate_options(options: SectionGovernanceOptions) -> Optional[str]:
    """Return a user-facing validation error for invalid option combinations."""
    if options.dry_run and not options.fix:
        return '--dry-run requires --fix'
    if options.init_missing_sections and not options.fix:
        return '--init-missing-sections requires --fix'
    return None


def _run(options: SectionGovernanceOptions) -> int:
    """Execute section-governance checks for the provided options."""
    validation_error = _validate_options(options)
    if validation_error is not None:
        emit_check_error('Section governance', reason=validation_error)
        return 2

    root = repo_root()
    config_path = _resolve_repo_path(root, options.config)

    try:
        policy = load_policy(config_path)
    except (ValueError, TypeError) as exc:
        emit_check_error('Section governance', reason=str(exc))
        return 2
    env_exceptions_default, env_trend_baseline_default, _env_root_profile = (
        resolve_env_policy_defaults()
    )

    selected_profiles = {name.strip().lower() for name in options.profile if name.strip()}
    known_profiles = {profile.name.lower() for profile in policy.profiles}
    unknown_profiles = sorted(selected_profiles - known_profiles)
    if unknown_profiles:
        emit_check_error(
            'Section governance',
            reason='unknown profile(s): {0}'.format(', '.join(unknown_profiles)),
        )
        return 2

    exceptions_token = options.exceptions
    if exceptions_token == SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH:
        exceptions_token = env_exceptions_default or policy.default_exceptions_path
    exceptions_path = _resolve_repo_path(root, exceptions_token)

    if options.fail_on_regression and not (
        options.trend_baseline or env_trend_baseline_default or policy.trend_baseline_path
    ):
        emit_check_error(
            'Section governance',
            reason='--fail-on-regression requires --trend-baseline or policy meta.trend_baseline',
        )
        return 2

    default_exceptions_path = None
    if policy.default_exceptions_path:
        default_exceptions_path = _resolve_repo_path(root, policy.default_exceptions_path)

    exceptions, exception_issues = load_exceptions(
        exceptions_path,
        default_path=default_exceptions_path,
    )

    candidates, fallback_from_changed_only = resolve_candidates(root, options)
    targets = filter_targets(candidates, policy)

    results: List[FileResult] = []
    for candidate in targets:
        profile = resolve_profile(candidate.rel_path, policy, selected_profiles)
        if profile is None:
            continue
        results.append(
            analyze_file(
                candidate.path,
                candidate.rel_path,
                policy.rules,
                profile,
                fix=options.fix,
                dry_run=options.dry_run,
                init_missing_sections=options.init_missing_sections,
            )
        )

    filtered_results, suppressed_total = apply_exceptions(results, exceptions)

    supplemental_issues: List[str] = [
        'exceptions:{0}'.format(message) for message in exception_issues
    ]
    trend_baseline_path = None
    trend_compare = None
    trend_baseline_token = options.trend_baseline
    if not trend_baseline_token and options.fail_on_regression:
        trend_baseline_token = env_trend_baseline_default or policy.trend_baseline_path
    if trend_baseline_token:
        trend_baseline_path = _resolve_repo_path(root, trend_baseline_token)
        baseline_payload, baseline_issues = load_trend_baseline(trend_baseline_path)
        supplemental_issues.extend('baseline:{0}'.format(message) for message in baseline_issues)
        if not baseline_issues:
            summary_for_trend = summarize_results(filtered_results)
            trend_compare, regression_issues = compare_baseline(
                summary_for_trend,
                baseline_payload,
            )
            if options.fail_on_regression:
                supplemental_issues.extend(
                    'regression:{0}'.format(message) for message in regression_issues
                )

    if options.atlas_out:
        atlas = build_atlas(
            config_path=config_path,
            exceptions_path=exceptions_path,
            changed_only=options.changed_only,
            fallback_from_changed_only=fallback_from_changed_only,
            selected_profiles=sorted(selected_profiles),
            results=filtered_results,
            trend_baseline_path=trend_baseline_path,
            trend_compare=trend_compare,
        )
        write_atlas(root, options.atlas_out, atlas)

    file_issues: List[str] = []
    updated_files: List[str] = []
    would_update_files: List[str] = []
    for result in filtered_results:
        if result.updated:
            updated_files.append(result.path)
        if result.would_update:
            would_update_files.append(result.path)
        for issue in result.issues:
            file_issues.append('{0}:{1}'.format(result.path, issue))

    all_issues = list(file_issues)
    all_issues.extend(supplemental_issues)
    if all_issues:
        status = 'warning' if options.warn_only else 'failed'
        emit_report(
            render_section_governance_report(
                status=status,
                results=filtered_results,
                file_issues=file_issues,
                supplemental_issues=supplemental_issues,
                suppressed_total=suppressed_total,
                fix=options.fix,
                dry_run=options.dry_run,
                updated_files=updated_files,
                would_update_files=would_update_files,
            ),
            level='warning' if options.warn_only else 'error',
        )
        if options.warn_only:
            return 0
        return 1

    if options.fix and (updated_files or would_update_files):
        emit_report(
            render_section_governance_report(
                status='passed',
                results=filtered_results,
                file_issues=(),
                supplemental_issues=(),
                suppressed_total=suppressed_total,
                fix=options.fix,
                dry_run=options.dry_run,
                updated_files=updated_files,
                would_update_files=would_update_files,
            )
        )

    if options.fix and options.dry_run:
        if would_update_files:
            emit_check_success(
                'Section governance',
                detail='dry-run; {0} file(s) would update'.format(len(would_update_files)),
            )
            return 0
        emit_check_success('Section governance', detail='dry-run; no file updates needed')
        return 0
    if options.fix and updated_files:
        emit_check_success(
            'Section governance',
            detail='updated {0} file(s)'.format(len(updated_files)),
        )
        return 0
    if options.fix:
        emit_check_success('Section governance', detail='already satisfied for selected files')
        return 0
    if suppressed_total > 0:
        emit_check_success(
            'Section governance',
            detail='clean after suppressing {0} issue(s) via exceptions'.format(suppressed_total),
        )
        return 0
    emit_check_success('Section governance')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
