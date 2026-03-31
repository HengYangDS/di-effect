"""Run policy gates for SSOT alignment and dependency hygiene."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.lint import gate_policy as lint_gate_policy
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from scripts.run.policy import change_flags as policy_change_flags
from scripts.run.policy import changes as policy_changes
from scripts.run.policy import constants as policy_constants
from scripts.run.policy import execution as policy_execution
from scripts.run.policy import listing as policy_listing
from scripts.run.policy import modes as policy_modes
from scripts.run.policy import python_steps as policy_python_steps
from scripts.run.policy import shared as policy_shared
from scripts.run.policy import step_builder as policy_step_builder
from scripts.run.policy import targets as policy_targets

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PYTHON_EXECUTABLE = sys.executable
_WORK_TRACKING_PROVIDER_HELPERS = (default_master_provider, default_adapter_provider)
_PROFILE_ENV = 'DI_EFFECT_RUN_POLICY_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/run_policy.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'run_policy.toml')
_POLICY_MODE_ENV = policy_constants.POLICY_MODE_ENV
_POLICY_DOCS_CHANGED_ENV = policy_constants.POLICY_DOCS_CHANGED_ENV
_POLICY_MYPY_CHANGED_ENV = policy_constants.POLICY_MYPY_CHANGED_ENV
_POLICY_CLI_CHANGED_ENV = policy_constants.POLICY_CLI_CHANGED_ENV
_POLICY_WORK_TRACKING_STRICT_READINESS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STRICT_READINESS_ENV
)
_POLICY_WORK_TRACKING_RECONCILE_ENV = policy_constants.POLICY_WORK_TRACKING_RECONCILE_ENV
_POLICY_WORK_TRACKING_RECONCILE_EXIT_ON_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_RECONCILE_EXIT_ON_DRIFT_ENV
)
_POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV
)
_POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV = (
    policy_constants.POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV
)
_POLICY_WORK_TRACKING_STABILITY_WINDOW_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_WINDOW_ENV
)
_POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV
)
_POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV
)
_POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV
)
_POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV
)
_POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV
)
_POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV
)
_POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV = policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ENV
_POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV
)
_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_ENV = policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_ENV
_POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV
)
QUALITY_INVENTORY_POLICY_MODES = lint_gate_policy.QUALITY_INVENTORY_POLICY_MODES

_POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV
)
_POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV = (
    policy_constants.POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV
)
_POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV = policy_constants.POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV
_POLICY_NON_SEMANTIC_NAMING_ENV = policy_constants.POLICY_NON_SEMANTIC_NAMING_ENV
_POLICY_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_ENV = (
    policy_constants.POLICY_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_ENV
)
_SECTION_GOVERNANCE_STAGE_ENV = policy_constants.SECTION_GOVERNANCE_STAGE_ENV
_POLICY_MODE_FAST = policy_constants.POLICY_MODE_FAST
_POLICY_MODE_LOCAL = policy_constants.POLICY_MODE_LOCAL
_POLICY_MODE_FULL = policy_constants.POLICY_MODE_FULL
_POLICY_MODE_SCHEDULED = policy_constants.POLICY_MODE_SCHEDULED
_SECTION_GOVERNANCE_STAGE_WARN = policy_constants.SECTION_GOVERNANCE_STAGE_WARN
_SECTION_GOVERNANCE_STAGE_CHANGED = policy_constants.SECTION_GOVERNANCE_STAGE_CHANGED
_SECTION_GOVERNANCE_STAGE_FULL = policy_constants.SECTION_GOVERNANCE_STAGE_FULL
_SECTION_GOVERNANCE_STAGES = policy_constants.SECTION_GOVERNANCE_STAGES
_SECTION_GOVERNANCE_TREND_BASELINE = policy_constants.SECTION_GOVERNANCE_TREND_BASELINE
_POLICY_MODES = policy_constants.POLICY_MODES
_POLICY_CHANGES_MD_ENV = policy_constants.POLICY_CHANGES_MD_ENV
_MAX_INLINE_TARGETS = policy_constants.MAX_INLINE_TARGETS
_MAX_INLINE_TARGETS_LEN = policy_constants.MAX_INLINE_TARGETS_LEN
_CLI_TOOLING_PATHS = policy_constants.CLI_TOOLING_PATHS
_TEXT_SUFFIXES = policy_constants.TEXT_SUFFIXES
_FAST_POLICY_MODES = policy_constants.FAST_POLICY_MODES
_CLEAR_PYTHONPATH_LABELS = policy_constants.CLEAR_PYTHONPATH_LABELS
_FAST_STEP_ENV_OVERRIDES = policy_constants.FAST_STEP_ENV_OVERRIDES

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run di-effect policy gates.', add_completion=False)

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


def _optional_profile_int(value: object, *, field: str) -> Optional[int]:
    """Parse one optional integer profile field from a string sentinel."""
    text = str(value or '').strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f'{field} must be an integer string or blank') from exc


def _optional_profile_bool(value: object, *, field: str) -> Optional[bool]:
    """Parse one optional boolean profile field from auto/true/false text."""
    text = str(value or '').strip().lower()
    if not text or text == 'auto':
        return None
    if text in {'1', 'true', 'yes', 'on'}:
        return True
    if text in {'0', 'false', 'no', 'off'}:
        return False
    raise ValueError(f'{field} must be one of: auto, true, false')


_DEFAULTS = SimpleNamespace(
    verbose_output=bool(_PROFILE['defaults']['verbose_output']),
    evidence_dir=_optional_profile_text(_PROFILE['defaults']['evidence_dir']),
    evidence_tag=_optional_profile_text(_PROFILE['defaults']['evidence_tag']),
    list_gates=bool(_PROFILE['defaults']['list_gates']),
    list_json=bool(_PROFILE['defaults']['list_json']),
    list_verbose=bool(_PROFILE['defaults']['list_verbose']),
    policy_mode=_optional_profile_text(_PROFILE['defaults']['policy_mode']),
    fast=bool(_PROFILE['defaults']['fast']),
    changed_only=bool(_PROFILE['defaults']['changed_only']),
    base=_optional_profile_text(_PROFILE['defaults']['base']),
    head=_optional_profile_text(_PROFILE['defaults']['head']),
    docs_changed_only=_optional_profile_bool(
        _PROFILE['defaults']['docs_changed_only'],
        field='defaults.docs_changed_only',
    ),
    mypy_changed_only=_optional_profile_bool(
        _PROFILE['defaults']['mypy_changed_only'],
        field='defaults.mypy_changed_only',
    ),
    cli_changed_only=_optional_profile_bool(
        _PROFILE['defaults']['cli_changed_only'],
        field='defaults.cli_changed_only',
    ),
    mermaid_jobs=_optional_profile_int(
        _PROFILE['defaults']['mermaid_jobs'],
        field='defaults.mermaid_jobs',
    ),
    mermaid_cache=_optional_profile_bool(
        _PROFILE['defaults']['mermaid_cache'],
        field='defaults.mermaid_cache',
    ),
    mermaid_config=_optional_profile_text(_PROFILE['defaults']['mermaid_config']),
)


@app.command()
def run(  # noqa: PLR0913, C901 - CLI options surface
    ctx: typer.Context,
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
    list_gates: bool = typer.Option(
        _DEFAULTS.list_gates,
        '--list',
        help='List policy gates without running them.',
    ),
    list_json: bool = typer.Option(
        _DEFAULTS.list_json,
        '--json',
        help='Emit gate list as JSON (requires --list).',
    ),
    list_verbose: bool = typer.Option(
        _DEFAULTS.list_verbose,
        '--list-verbose',
        help='Include skipped steps and full commands in --list text output.',
    ),
    policy_mode: Optional[str] = typer.Option(
        _DEFAULTS.policy_mode,
        '--mode',
        help='Policy mode: fast, full, or scheduled.',
    ),
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Run fast policy mode (changed-only).',
    ),
    changed_only: bool = typer.Option(
        _DEFAULTS.changed_only,
        '--changed-only',
        help='Only run checks relevant to changed files.',
    ),
    base: Optional[str] = typer.Option(
        _DEFAULTS.base,
        '--base',
        help='Base git ref for changed-only.',
    ),
    head: Optional[str] = typer.Option(
        _DEFAULTS.head,
        '--head',
        help='Head git ref for changed-only.',
    ),
    docs_changed_only: Optional[bool] = typer.Option(
        _DEFAULTS.docs_changed_only,
        '--docs-changed-only/--docs-full',
        help='Limit markdown/doc checks to changed markdown files.',
    ),
    mypy_changed_only: Optional[bool] = typer.Option(
        _DEFAULTS.mypy_changed_only,
        '--mypy-changed-only/--mypy-full',
        help='Limit mypy to changed package Python files.',
    ),
    cli_changed_only: Optional[bool] = typer.Option(
        _DEFAULTS.cli_changed_only,
        '--cli-changed-only/--cli-full',
        help='Limit CLI smoke/completions checks to changed CLI targets.',
    ),
    mermaid_jobs: Optional[int] = typer.Option(
        _DEFAULTS.mermaid_jobs,
        '--mermaid-jobs',
        help='Override Mermaid render parallelism.',
    ),
    mermaid_cache: Optional[bool] = typer.Option(
        _DEFAULTS.mermaid_cache,
        '--mermaid-cache/--no-mermaid-cache',
        help='Enable/disable Mermaid render cache.',
    ),
    mermaid_config: Optional[str] = typer.Option(
        _DEFAULTS.mermaid_config,
        '--mermaid-config',
        help='Mermaid CLI config file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run policy gates based on configured mode and changes."""
    args = SimpleNamespace(
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
        list_gates=list_gates,
        list_json=list_json,
        list_verbose=list_verbose,
        policy_mode=policy_mode,
        fast=fast,
        changed_only=changed_only,
        base=base,
        head=head,
        docs_changed_only=docs_changed_only,
        mypy_changed_only=mypy_changed_only,
        cli_changed_only=cli_changed_only,
        mermaid_jobs=mermaid_jobs,
        mermaid_cache=mermaid_cache,
        mermaid_config=mermaid_config,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    _apply_policy_mode(args)
    if args.docs_changed_only is None:
        default_docs_changed = args.policy_mode in {_POLICY_MODE_FAST, _POLICY_MODE_LOCAL}
        args.docs_changed_only = get_env_bool(
            _POLICY_DOCS_CHANGED_ENV, default=default_docs_changed
        )
    if args.mypy_changed_only is None:
        default_mypy_changed = args.policy_mode in {
            _POLICY_MODE_FAST,
            _POLICY_MODE_LOCAL,
            _POLICY_MODE_FULL,
        }
        args.mypy_changed_only = get_env_bool(
            _POLICY_MYPY_CHANGED_ENV, default=default_mypy_changed
        )
    if args.cli_changed_only is None:
        default_cli_changed = args.policy_mode in {_POLICY_MODE_FAST, _POLICY_MODE_LOCAL}
        args.cli_changed_only = get_env_bool(_POLICY_CLI_CHANGED_ENV, default=default_cli_changed)
    _validate_list_mode(args)
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    if args.fast:
        args.changed_only = True
    if args.base is None:
        args.base = get_env('DI_EFFECT_DIFF_BASE', default=None)
    root = repo_root()
    if args.list_gates:
        changed_files = None
        change_flags = {}
        docs_scoped_files = None
    else:
        changed_files, change_flags = _resolve_changed(root, args)
        docs_scoped_files = _resolve_docs_scoped_files(root, args, changed_files)
    section_governance_stage = _resolve_section_governance_stage(args.policy_mode)
    work_tracking_lock_strict_readiness = get_env_bool(
        _POLICY_WORK_TRACKING_STRICT_READINESS_ENV,
        default=False,
    )
    work_tracking_reconcile_enabled = get_env_bool(
        _POLICY_WORK_TRACKING_RECONCILE_ENV,
        default=False,
    )
    work_tracking_stability_window_enabled = get_env_bool(
        _POLICY_WORK_TRACKING_STABILITY_WINDOW_ENV,
        default=False,
    )
    work_tracking_master_switch_enabled = get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_ENV,
        default=False,
    )
    work_tracking_master_switch_snapshot_enabled = get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV,
        default=False,
    )
    work_tracking_ops_cycle_enabled = get_env_bool(
        _POLICY_WORK_TRACKING_OPS_CYCLE_ENV,
        default=False,
    )
    active_scope_legacy_terms_enabled = _resolve_active_scope_legacy_terms_enabled(args.policy_mode)
    non_semantic_naming_enabled = _resolve_non_semantic_naming_enabled(args.policy_mode)
    planning_archive_candidate_queue_dry_run_enabled = get_env_bool(
        _POLICY_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_ENV,
        default=False,
    )
    steps = _policy_steps(
        args.changed_only,
        args.base,
        args.head,
        root,
        changed_files,
        docs_scoped_files,
        args.docs_changed_only,
        args.mypy_changed_only,
        args.cli_changed_only,
        change_flags,
        args.policy_mode,
        args.mermaid_jobs,
        args.mermaid_cache,
        args.mermaid_config,
        work_tracking_lock_strict_readiness,
        work_tracking_reconcile_enabled,
        work_tracking_stability_window_enabled,
        work_tracking_master_switch_enabled,
        work_tracking_master_switch_snapshot_enabled,
        work_tracking_ops_cycle_enabled,
        active_scope_legacy_terms_enabled,
        planning_archive_candidate_queue_dry_run_enabled,
        non_semantic_naming_enabled,
    )
    steps = _attach_step_groups(steps)
    if args.list_gates:
        _emit_gate_list(
            steps,
            changed_only=args.changed_only,
            change_flags=change_flags,
            changed_files=changed_files,
            list_json=args.list_json,
            policy_mode=args.policy_mode,
            list_verbose=args.list_verbose,
        )
        return 0
    env = apply_pythonpath()
    env.setdefault('DI_EFFECT_RESOURCE_STRICT', '1')
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='policy-gates.log',
        metadata={
            'tool': 'run_policy',
            'policy_mode': args.policy_mode,
            'section_governance_stage': section_governance_stage,
            'changed_only': args.changed_only,
            'base': args.base,
            'head': args.head,
            'docs_changed_only': args.docs_changed_only,
            'cli_changed_only': args.cli_changed_only,
            'work_tracking_lock_strict_readiness': work_tracking_lock_strict_readiness,
            'work_tracking_reconcile_enabled': work_tracking_reconcile_enabled,
            'work_tracking_stability_window_enabled': work_tracking_stability_window_enabled,
            'work_tracking_master_switch_enabled': work_tracking_master_switch_enabled,
            'work_tracking_master_switch_snapshot_enabled': (
                work_tracking_master_switch_snapshot_enabled
            ),
            'work_tracking_ops_cycle_enabled': work_tracking_ops_cycle_enabled,
            'active_scope_legacy_terms_enabled': active_scope_legacy_terms_enabled,
            'planning_archive_candidate_queue_dry_run_enabled': (
                planning_archive_candidate_queue_dry_run_enabled
            ),
            'non_semantic_naming_enabled': non_semantic_naming_enabled,
        },
    )

    evidence.emit(f'policy_mode={args.policy_mode}')
    evidence.emit(f'section_governance_stage={section_governance_stage}')
    if args.verbose_output:
        evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')
    if args.docs_changed_only and docs_scoped_files is None:
        evidence.emit('docs_changed_only requested but diff unavailable; running full doc checks.')
    if args.cli_changed_only and changed_files is None:
        evidence.emit('cli_changed_only requested but diff unavailable; running full CLI checks.')

    changed_files, change_flags, docs_scoped_files, steps = _handle_changed_only(
        args,
        changed_files,
        change_flags,
        docs_scoped_files,
        root,
        steps,
        evidence,
        _policy_steps,
    )
    manifest_path = policy_changes._configure_changed_scope_env(
        env,
        root=root,
        changed_only=bool(args.changed_only),
        changed_files=changed_files,
        evidence_dir=evidence.evidence_dir,
    )
    if manifest_path is not None and args.verbose_output:
        evidence.emit('changed_scope_manifest={0}'.format(manifest_path))
    steps = _attach_step_groups(steps)

    exit_code = 0
    try:
        exit_code, ran_any, timings = _run_steps(
            steps,
            args=args,
            env=env,
            root=root,
            evidence=evidence,
            change_flags=change_flags,
            changed_files=changed_files,
        )
        _emit_timing_summary(evidence, timings, verbose=args.verbose_output)
        exit_code = _record_timing_telemetry(
            evidence=evidence,
            root=root,
            policy_mode=args.policy_mode,
            changed_only=bool(args.changed_only),
            timings=timings,
            exit_code=exit_code,
        )
        if exit_code == 0:
            if args.changed_only and not ran_any:
                evidence.emit('No policy gates required for changed-only run.')
            else:
                evidence.emit('Policy gates completed successfully.')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'policy_gates',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Helpers
# ============================================================================

_normalize_changed = policy_change_flags._normalize_changed
_has_prefix = policy_change_flags._has_prefix
_has_suffix = policy_change_flags._has_suffix
_is_text_path = policy_change_flags._is_text_path
_build_change_flags = policy_change_flags._build_change_flags
_ruff_default_paths = policy_targets._ruff_default_paths
_collect_ruff_targets = policy_targets._collect_ruff_targets
_collect_pydoclint_targets = policy_targets._collect_pydoclint_targets
_collect_docstr_targets = policy_targets._collect_docstr_targets
_path_under_roots = policy_targets._path_under_roots
_py36_allowed_roots = policy_targets._py36_allowed_roots
_collect_py36_targets = policy_targets._collect_py36_targets
_collect_changed_package_python_targets = policy_targets._collect_changed_package_python_targets
_collect_changed_python_targets = policy_targets._collect_changed_python_targets
_append_pydoclint_step = policy_python_steps._append_pydoclint_step
_append_docstr_coverage_step = policy_python_steps._append_docstr_coverage_step
_append_public_import_contracts_step = policy_python_steps._append_public_import_contracts_step
_append_mypy_step = policy_python_steps._append_mypy_step
_append_ty_step = policy_python_steps._append_ty_step
_build_py36_step = policy_python_steps._build_py36_step
_collect_markdown_targets = policy_targets._collect_markdown_targets
_include_changes_md = policy_targets._include_changes_md
_filter_markdown_targets = policy_targets._filter_markdown_targets
_is_cli_script_path = policy_change_flags._is_cli_script_path
_is_cli_script_file = policy_change_flags._is_cli_script_file
_collect_cli_smoke_targets = policy_change_flags._collect_cli_smoke_targets
_collect_bom_targets = policy_targets._collect_bom_targets
_should_inline_bom_targets = policy_targets._should_inline_targets
_should_inline_doc_targets = policy_targets._should_inline_targets
_should_inline_ruff_targets = policy_targets._should_inline_targets
_has_missing_cli_scripts = policy_change_flags._has_missing_cli_scripts
_resolve_cli_change_flags = policy_change_flags._resolve_cli_change_flags

_make_step = policy_shared._make_step
_should_run_step = policy_shared._should_run_step
_append_changed_scope = policy_step_builder._append_changed_scope
_append_diff_window = policy_step_builder._append_diff_window
_apply_local_overrides = policy_step_builder._apply_local_overrides
_env_int = policy_step_builder._env_int


def _policy_steps(*args, **kwargs):  # noqa: ANN202, ANN001
    """Delegate policy-step construction through the run_policy patch surface."""
    kwargs.setdefault('env_get', get_env)
    kwargs.setdefault('env_get_bool_fn', get_env_bool)
    return policy_step_builder._policy_steps(*args, **kwargs)


def _resolve_active_scope_legacy_terms_enabled(policy_mode: str) -> bool:
    """Return whether active-scope legacy term gate should run."""
    scheduled_default = policy_mode == _POLICY_MODE_SCHEDULED
    return get_env_bool(
        _POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV,
        default=scheduled_default,
    )


def _resolve_non_semantic_naming_enabled(policy_mode: str) -> bool:
    """Return whether non-semantic naming gate should run."""
    _ = policy_mode
    return get_env_bool(
        _POLICY_NON_SEMANTIC_NAMING_ENV,
        default=True,
    )


_print_steps = policy_listing._print_steps
_list_steps_payload = policy_listing._list_steps_payload

_validate_list_mode = policy_modes._validate_list_mode
_normalize_policy_mode = policy_modes._normalize_policy_mode
_apply_policy_mode = policy_modes._apply_policy_mode
_normalize_section_governance_stage = policy_modes._normalize_section_governance_stage
_resolve_section_governance_stage = policy_modes._resolve_section_governance_stage

_resolve_changed = policy_changes._resolve_changed
_resolve_docs_scoped_files = policy_changes._resolve_docs_scoped_files


def _handle_changed_only(
    args: SimpleNamespace,
    changed_files: Optional[List[str]],
    change_flags: dict,
    docs_scoped_files: Optional[List[str]],
    root: Path,
    steps: List[dict],
    evidence: EvidenceSession,
    build_steps=None,
) -> tuple:
    """Fallback wrapper that keeps legacy patch points for tests and callers."""
    step_builder = _policy_steps if build_steps is None else build_steps
    return policy_changes._handle_changed_only(
        args=args,
        changed_files=changed_files,
        change_flags=change_flags,
        docs_scoped_files=docs_scoped_files,
        root=root,
        steps=steps,
        evidence=evidence,
        build_steps=step_builder,
        assumption_recorder=record_assumption,
    )


_emit_gate_list = policy_listing._emit_gate_list

_step_env = policy_shared._build_step_env
_attach_step_groups = policy_shared._attach_step_groups
_run_steps = policy_execution._run_steps

_emit_timing_summary = policy_execution._emit_timing_summary
_record_timing_telemetry = policy_execution._record_timing_telemetry

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
