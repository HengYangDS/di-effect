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
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import is_ssot_doc_path
from di_effect_tooling.docs.paths import resolve_docs_root
from di_effect_tooling.docs.paths import resolve_ssot_roots
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.lint.gate_policy import POLICY_GATE_BANDIT_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_IMPORT_LINTER_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_PIP_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_ADVISORY_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_POLICY_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_GOVERNED_ROOT
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON,
)
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.layout import DOCS_DIRNAME
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_DUAL_TRACK_RECONCILE_POLICY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON,
)
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.work_tracking.runtime_env import build_work_tracking_env_cli_args
from scripts.run.policy import change_flags as policy_change_flags
from scripts.run.policy import changes as policy_changes
from scripts.run.policy import constants as policy_constants
from scripts.run.policy import execution as policy_execution
from scripts.run.policy import listing as policy_listing
from scripts.run.policy import modes as policy_modes
from scripts.run.policy import python_steps as policy_python_steps
from scripts.run.policy import shared as policy_shared
from scripts.run.policy import targets as policy_targets

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_RUN_POLICY_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/run_policy.toml')
_PROFILE_PKGDATA_REL = ('pkgdata', 'profiles', 'automation', 'run_policy.toml')
_POLICY_MODE_ENV = policy_constants.POLICY_MODE_ENV
_POLICY_DOCS_CHANGED_ENV = policy_constants.POLICY_DOCS_CHANGED_ENV
_POLICY_MYPY_CHANGED_ENV = policy_constants.POLICY_MYPY_CHANGED_ENV
_POLICY_CLI_CHANGED_ENV = policy_constants.POLICY_CLI_CHANGED_ENV
_POLICY_FORMAT_FULL_STRICT_ENV = policy_constants.POLICY_FORMAT_FULL_STRICT_ENV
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


def _env_int(name: str, *, default: int, minimum: int = 0) -> int:
    """Parse one integer environment value with fallback and lower bound.

    Args:
        name (str): Environment variable name.
        default (int): Fallback value when parse fails.
        minimum (int): Minimum returned value.

    Returns:
        int: Normalized integer value.
    """
    raw = str(get_env(name, default=str(default)) or '').strip()
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return value if value >= int(minimum) else int(minimum)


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


def _append_diff_window(command: List[str], *, base: Optional[str], head: Optional[str]) -> None:
    """Append optional diff window flags in stable argument order."""
    if base:
        command.extend(['--base', base])
    if head:
        command.extend(['--head', head])


def _append_changed_scope(command: List[str], *, base: Optional[str], head: Optional[str]) -> None:
    """Append changed-only scope flags with optional diff window."""
    command.append('--changed-only')
    _append_diff_window(command, base=base, head=head)


def _policy_steps(  # noqa: PLR0913, PLR0912, C901 - policy step builder
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    root: Path,
    changed_files: Optional[List[str]],
    docs_scoped_files: Optional[List[str]],
    docs_changed_only: bool,
    mypy_changed_only: bool,
    cli_changed_only: bool,
    flags: dict,
    policy_mode: str,
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
    work_tracking_lock_strict_readiness: bool = False,
    work_tracking_reconcile_enabled: bool = False,
    work_tracking_stability_window_enabled: bool = False,
    work_tracking_master_switch_enabled: bool = False,
    work_tracking_master_switch_snapshot_enabled: bool = False,
    work_tracking_ops_cycle_enabled: bool = False,
    active_scope_legacy_terms_enabled: bool = False,
    planning_archive_candidate_queue_dry_run_enabled: bool = False,
    non_semantic_naming_enabled: bool = False,
) -> List[dict]:
    """Return policy steps."""
    appendix_command = [sys.executable, 'scripts/generate/generate_policy_appendix.py']
    module_layout_command = [sys.executable, 'scripts/checks/check_module_layout.py']
    package_init_boundaries_command = [
        sys.executable,
        'scripts/checks/check_package_init_boundaries.py',
    ]
    visibility_command = [sys.executable, 'scripts/checks/check_visibility_paths.py']
    full_module_layout = get_env_bool('DI_EFFECT_MODULE_LAYOUT_FULL', default=False) or (
        policy_mode in (_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED)
    )
    module_layout_env = {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'} if full_module_layout else None
    if changed_only or not full_module_layout:
        _append_changed_scope(module_layout_command, base=base, head=head)
    if changed_only:
        _append_changed_scope(package_init_boundaries_command, base=base, head=head)
    full_visibility = get_env_bool('DI_EFFECT_VISIBILITY_FULL', default=False) or (
        policy_mode in (_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED)
    )
    if changed_only or not full_visibility:
        _append_changed_scope(visibility_command, base=base, head=head)
    mermaid_command = [
        sys.executable,
        'scripts/checks/check_mermaid_render.py',
        '--root',
        'docs',
    ]
    if mermaid_jobs is not None:
        mermaid_command.extend(['--jobs', str(mermaid_jobs)])
    if mermaid_cache is not None:
        mermaid_command.append('--cache' if mermaid_cache else '--no-cache')
    if mermaid_config is not None:
        mermaid_command.extend(['--mermaid-config', mermaid_config])
    target_files = docs_scoped_files if docs_scoped_files is not None else changed_files
    markdown_targets = _collect_markdown_targets(root, target_files)
    markdown_targets_for_checks = _filter_markdown_targets(
        markdown_targets,
        include_changes=_include_changes_md(policy_mode),
    )
    if markdown_targets_for_checks and not _should_inline_doc_targets(markdown_targets_for_checks):
        emit_line('Markdown targets too long for inline args; scanning full tree.')
        markdown_targets_for_checks = []
    docs_targets = [
        path for path in markdown_targets_for_checks if path.startswith(f'{DOCS_DIRNAME}/')
    ]
    if docs_targets:
        mermaid_command.extend(docs_targets)
    docs_root_value = DOC_NAMING_GOVERNED_ROOT
    docs_root_path = resolve_docs_root(docs_root_value, repo_root=root)
    doc_naming_targets = list(docs_targets)
    doc_registry_sync_command = [
        sys.executable,
        '-m',
        'scripts.docs.generate_ssot_views',
        '--check',
    ]
    ssot_targets = [
        path
        for path in markdown_targets_for_checks
        if is_ssot_doc_path(path, docs_dirname=DOCS_DIRNAME)
    ]
    if ssot_targets and not _should_inline_doc_targets(ssot_targets):
        emit_line('SSOT targets too long for inline args; scanning full tree.')
        ssot_targets = []
    ssot_scan_targets = list(ssot_targets)
    if not ssot_scan_targets:
        ssot_roots = resolve_ssot_roots(repo_root=root, docs_root=docs_root_path)
        ssot_scan_targets = [path.relative_to(root).as_posix() for path in ssot_roots]
    adr_targets = [path for path in ssot_scan_targets if path.startswith(f'{DOCS_DIRNAME}/adr/')]
    cli_targets = _collect_cli_smoke_targets(root, target_files)
    cli_smoke_command = (
        [sys.executable, 'scripts/checks/check_cli_smoke.py', *cli_targets]
        if cli_targets
        else [sys.executable, 'scripts/checks/check_cli_smoke.py']
    )
    cli_completions_command = (
        [sys.executable, 'scripts/checks/check_cli_completions.py', *cli_targets]
        if cli_targets
        else [sys.executable, 'scripts/checks/check_cli_completions.py']
    )
    bom_command = [sys.executable, 'scripts/checks/check_bom.py']
    if changed_only and changed_files is not None:
        bom_targets = _collect_bom_targets(root, changed_files)
        if bom_targets:
            if _should_inline_bom_targets(bom_targets):
                bom_command.extend(bom_targets)
            else:
                emit_line('BOM targets too long for inline args; scanning full tree.')
    section_governance_stage = _resolve_section_governance_stage(policy_mode)
    section_governance_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--atlas-out',
        'var/reports/compliance/section-governance.json',
    ]
    work_tracking_control_plane_lock_command = [
        sys.executable,
        'scripts/checks/check_work_tracking_control_plane_lock.py',
    ]
    if work_tracking_lock_strict_readiness:
        work_tracking_control_plane_lock_command.append('--strict-readiness')
    work_tracking_default_source = default_master_provider()
    work_tracking_default_target = default_adapter_provider(work_tracking_default_source)
    work_tracking_reconcile_source = str(
        get_env(
            _POLICY_WORK_TRACKING_RECONCILE_SOURCE_ENV,
            default=work_tracking_default_source,
        )
        or work_tracking_default_source
    )
    work_tracking_reconcile_target = str(
        get_env(
            _POLICY_WORK_TRACKING_RECONCILE_TARGET_ENV,
            default=work_tracking_default_target,
        )
        or work_tracking_default_target
    )
    work_tracking_reconcile_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_dual_track_reconcile',
        '--source-provider',
        work_tracking_reconcile_source,
        '--target-provider',
        work_tracking_reconcile_target,
        '--output-json',
        WORK_TRACKING_DUAL_TRACK_RECONCILE_POLICY_JSON,
    ]
    if get_env_bool(_POLICY_WORK_TRACKING_RECONCILE_EXIT_ON_DRIFT_ENV, default=True):
        work_tracking_reconcile_command.append('--exit-on-drift')
    work_tracking_stability_required_runs = _env_int(
        _POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS_ENV,
        default=5,
        minimum=1,
    )
    work_tracking_stability_max_allowed_drift = _env_int(
        _POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT_ENV,
        default=0,
        minimum=0,
    )
    work_tracking_stability_daily_index = str(
        get_env(
            _POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX_ENV,
            default=WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON,
        )
        or WORK_TRACKING_RECONCILE_DAILY_INDEX_NDJSON
    )
    work_tracking_stability_output_json = str(
        get_env(
            _POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON,
        )
        or WORK_TRACKING_STABILITY_WINDOW_POLICY_JSON
    )
    work_tracking_stability_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_stability_window',
        '--source-provider',
        work_tracking_reconcile_source,
        '--target-provider',
        work_tracking_reconcile_target,
        '--required-runs',
        str(work_tracking_stability_required_runs),
        '--max-allowed-drift',
        str(work_tracking_stability_max_allowed_drift),
        '--daily-index-file',
        work_tracking_stability_daily_index,
        '--output-json',
        work_tracking_stability_output_json,
    ]
    if get_env_bool(_POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS_ENV, default=True):
        work_tracking_stability_command.append('--require-ok-status')
    else:
        work_tracking_stability_command.append('--allow-non-ok-status')
    if get_env_bool(_POLICY_WORK_TRACKING_STABILITY_RUN_DAILY_ENV, default=False):
        work_tracking_stability_command.append('--run-daily-reconcile')
    else:
        work_tracking_stability_command.append('--skip-daily-reconcile')
    if get_env_bool(_POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT_ENV, default=False):
        work_tracking_stability_command.append('--daily-exit-on-drift')
    else:
        work_tracking_stability_command.append('--daily-allow-drift')
    work_tracking_master_switch_primary = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_ENV,
            default=work_tracking_reconcile_source,
        )
        or work_tracking_reconcile_source
    )
    work_tracking_master_switch_secondary = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_ENV,
            default=work_tracking_reconcile_target,
        )
        or work_tracking_reconcile_target
    )
    work_tracking_master_switch_env_file = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE_ENV,
            default='',
        )
        or ''
    ).strip()
    work_tracking_master_switch_no_env_file = get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE_ENV,
        default=False,
    )
    work_tracking_master_switch_use_mcp_auth_fallback = get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK_ENV,
        default=True,
    )
    work_tracking_master_switch_output_json = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_POLICY_JSON
    )
    work_tracking_master_switch_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_drill',
        '--primary-provider',
        work_tracking_master_switch_primary,
        '--secondary-provider',
        work_tracking_master_switch_secondary,
        *build_work_tracking_env_cli_args(
            env_file=work_tracking_master_switch_env_file,
            no_env_file=work_tracking_master_switch_no_env_file,
            use_mcp_auth_token_fallback=work_tracking_master_switch_use_mcp_auth_fallback,
        ),
        '--output-json',
        work_tracking_master_switch_output_json,
    ]
    if get_env_bool(_POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY_ENV, default=True):
        work_tracking_master_switch_command.append('--require-ready')
    else:
        work_tracking_master_switch_command.append('--allow-unready')
    if get_env_bool(_POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT_ENV, default=False):
        work_tracking_master_switch_command.append('--allow-drift')
    else:
        work_tracking_master_switch_command.append('--exit-on-drift')
    if get_env_bool(_POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE_ENV, default=True):
        work_tracking_master_switch_command.append('--continue-on-failure')
    else:
        work_tracking_master_switch_command.append('--fail-fast')
    if get_env_bool(_POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN_ENV, default=False):
        work_tracking_master_switch_command.append('--run-cutover-dry-run')
    else:
        work_tracking_master_switch_command.append('--skip-cutover-dry-run')
    work_tracking_snapshot_primary = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_PRIMARY_ENV,
            default=work_tracking_master_switch_primary,
        )
        or work_tracking_master_switch_primary
    )
    work_tracking_snapshot_secondary = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_SECONDARY_ENV,
            default=work_tracking_master_switch_secondary,
        )
        or work_tracking_master_switch_secondary
    )
    work_tracking_snapshot_env_file = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE_ENV,
            default=work_tracking_master_switch_env_file,
        )
        or work_tracking_master_switch_env_file
    ).strip()
    work_tracking_snapshot_no_env_file = get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_NO_ENV_FILE_ENV,
        default=False,
    )
    work_tracking_snapshot_use_mcp_auth_fallback = get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_USE_MCP_AUTH_FALLBACK_ENV,
        default=True,
    )
    work_tracking_snapshot_run_id = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_ID_ENV,
            default='',
        )
        or ''
    ).strip()
    work_tracking_snapshot_artifact_root = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARTIFACT_ROOT_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_RUNS_DIR
    )
    work_tracking_snapshot_archive_dir = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ARCHIVE_DIR_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_ARCHIVE_DIR
    )
    work_tracking_snapshot_latest_output_json = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_LATEST_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_LATEST_POLICY_JSON
    )
    work_tracking_snapshot_index_file = str(
        get_env(
            _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_INDEX_FILE_ENV,
            default=WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON,
        )
        or WORK_TRACKING_MASTER_SWITCH_DRILL_INDEX_POLICY_NDJSON
    )
    work_tracking_master_switch_snapshot_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_master_switch_snapshot',
        '--primary-provider',
        work_tracking_snapshot_primary,
        '--secondary-provider',
        work_tracking_snapshot_secondary,
        *build_work_tracking_env_cli_args(
            env_file=work_tracking_snapshot_env_file,
            no_env_file=work_tracking_snapshot_no_env_file,
            use_mcp_auth_token_fallback=work_tracking_snapshot_use_mcp_auth_fallback,
        ),
        '--artifact-root',
        work_tracking_snapshot_artifact_root,
        '--archive-dir',
        work_tracking_snapshot_archive_dir,
        '--latest-output-json',
        work_tracking_snapshot_latest_output_json,
        '--index-file',
        work_tracking_snapshot_index_file,
    ]
    if work_tracking_snapshot_run_id:
        work_tracking_master_switch_snapshot_command.extend(
            ['--run-id', work_tracking_snapshot_run_id]
        )
    if get_env_bool(_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_REQUIRE_READY_ENV, default=True):
        work_tracking_master_switch_snapshot_command.append('--require-ready')
    else:
        work_tracking_master_switch_snapshot_command.append('--allow-unready')
    if get_env_bool(_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ALLOW_DRIFT_ENV, default=False):
        work_tracking_master_switch_snapshot_command.append('--allow-drift')
    else:
        work_tracking_master_switch_snapshot_command.append('--exit-on-drift')
    if get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_CONTINUE_ON_FAILURE_ENV,
        default=True,
    ):
        work_tracking_master_switch_snapshot_command.append('--continue-on-failure')
    else:
        work_tracking_master_switch_snapshot_command.append('--fail-fast')
    if get_env_bool(
        _POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV,
        default=False,
    ):
        work_tracking_master_switch_snapshot_command.append('--run-cutover-dry-run')
    else:
        work_tracking_master_switch_snapshot_command.append('--skip-cutover-dry-run')
    work_tracking_ops_cycle_source = str(
        get_env(
            _POLICY_WORK_TRACKING_OPS_CYCLE_SOURCE_ENV,
            default=work_tracking_reconcile_source,
        )
        or work_tracking_reconcile_source
    )
    work_tracking_ops_cycle_target = str(
        get_env(
            _POLICY_WORK_TRACKING_OPS_CYCLE_TARGET_ENV,
            default=work_tracking_reconcile_target,
        )
        or work_tracking_reconcile_target
    )
    work_tracking_ops_cycle_env_file = str(
        get_env(
            _POLICY_WORK_TRACKING_OPS_CYCLE_ENV_FILE_ENV,
            default='',
        )
        or ''
    ).strip()
    work_tracking_ops_cycle_no_env_file = get_env_bool(
        _POLICY_WORK_TRACKING_OPS_CYCLE_NO_ENV_FILE_ENV,
        default=False,
    )
    work_tracking_ops_cycle_use_mcp_auth_fallback = get_env_bool(
        _POLICY_WORK_TRACKING_OPS_CYCLE_USE_MCP_AUTH_FALLBACK_ENV,
        default=True,
    )
    work_tracking_ops_cycle_output_json = str(
        get_env(
            _POLICY_WORK_TRACKING_OPS_CYCLE_OUTPUT_JSON_ENV,
            default=WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON,
        )
        or WORK_TRACKING_OPS_CYCLE_LATEST_POLICY_JSON
    )
    work_tracking_ops_cycle_archive_dir = str(
        get_env(
            _POLICY_WORK_TRACKING_OPS_CYCLE_ARCHIVE_DIR_ENV,
            default=WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR,
        )
        or WORK_TRACKING_OPS_CYCLE_ARCHIVE_POLICY_DIR
    )
    work_tracking_ops_cycle_index_file = str(
        get_env(
            _POLICY_WORK_TRACKING_OPS_CYCLE_INDEX_FILE_ENV,
            default=WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON,
        )
        or WORK_TRACKING_OPS_CYCLE_INDEX_POLICY_NDJSON
    )
    work_tracking_ops_cycle_stability_required_runs = _env_int(
        _POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRED_RUNS_ENV,
        default=5,
        minimum=1,
    )
    work_tracking_ops_cycle_stability_max_allowed_drift = _env_int(
        _POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_MAX_ALLOWED_DRIFT_ENV,
        default=0,
        minimum=0,
    )
    work_tracking_ops_cycle_command = [
        sys.executable,
        '-m',
        'scripts.run.run_work_tracking_ops_cycle',
        '--source-provider',
        work_tracking_ops_cycle_source,
        '--target-provider',
        work_tracking_ops_cycle_target,
        '--stability-required-runs',
        str(work_tracking_ops_cycle_stability_required_runs),
        '--stability-max-allowed-drift',
        str(work_tracking_ops_cycle_stability_max_allowed_drift),
        *build_work_tracking_env_cli_args(
            env_file=work_tracking_ops_cycle_env_file,
            no_env_file=work_tracking_ops_cycle_no_env_file,
            use_mcp_auth_token_fallback=work_tracking_ops_cycle_use_mcp_auth_fallback,
        ),
        '--output-json',
        work_tracking_ops_cycle_output_json,
        '--archive-dir',
        work_tracking_ops_cycle_archive_dir,
        '--index-file',
        work_tracking_ops_cycle_index_file,
    ]
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_DAILY_RECONCILE_ENV, default=True):
        work_tracking_ops_cycle_command.append('--run-daily-reconcile')
    else:
        work_tracking_ops_cycle_command.append('--skip-daily-reconcile')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_STABILITY_WINDOW_ENV, default=True):
        work_tracking_ops_cycle_command.append('--run-stability-window')
    else:
        work_tracking_ops_cycle_command.append('--skip-stability-window')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_RUN_MASTER_SWITCH_SNAPSHOT_ENV, default=False):
        work_tracking_ops_cycle_command.append('--run-master-switch-snapshot')
    else:
        work_tracking_ops_cycle_command.append('--skip-master-switch-snapshot')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_DAILY_EXIT_ON_DRIFT_ENV, default=False):
        work_tracking_ops_cycle_command.append('--daily-exit-on-drift')
    else:
        work_tracking_ops_cycle_command.append('--daily-allow-drift')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_STABILITY_REQUIRE_OK_STATUS_ENV, default=True):
        work_tracking_ops_cycle_command.append('--stability-require-ok-status')
    else:
        work_tracking_ops_cycle_command.append('--stability-allow-non-ok-status')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_REQUIRE_READY_ENV, default=True):
        work_tracking_ops_cycle_command.append('--snapshot-require-ready')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-allow-unready')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_ALLOW_DRIFT_ENV, default=True):
        work_tracking_ops_cycle_command.append('--snapshot-allow-drift')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-exit-on-drift')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_CONTINUE_ON_FAILURE_ENV, default=True):
        work_tracking_ops_cycle_command.append('--snapshot-continue-on-failure')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-fail-fast')
    if get_env_bool(
        _POLICY_WORK_TRACKING_OPS_CYCLE_SNAPSHOT_RUN_CUTOVER_DRY_RUN_ENV,
        default=False,
    ):
        work_tracking_ops_cycle_command.append('--snapshot-run-cutover-dry-run')
    else:
        work_tracking_ops_cycle_command.append('--snapshot-skip-cutover-dry-run')
    if get_env_bool(_POLICY_WORK_TRACKING_OPS_CYCLE_CONTINUE_ON_FAILURE_ENV, default=True):
        work_tracking_ops_cycle_command.append('--continue-on-failure')
    else:
        work_tracking_ops_cycle_command.append('--fail-fast')
    planning_archive_candidate_queue_dry_run_command = [
        sys.executable,
        '-m',
        'scripts.run.run_planning_archive_candidate_queue_dry_run',
        '--no-run-gates',
        '--report-json',
        DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON,
    ]
    non_semantic_naming_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_non_semantic_naming',
    ]
    semantic_identifier_review_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_semantic_identifier_review',
    ]
    doc_redirect_mapping_duplication_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_doc_redirect_mapping_duplication',
    ]
    package_metadata_policy_command = [
        sys.executable,
        'scripts/sync/sync_package_metadata_policy.py',
        '--check',
    ]
    script_literals_command = [sys.executable, 'scripts/checks/check_script_literals.py']
    tool_stack_drift_command = [sys.executable, 'scripts/checks/check_tool_stack_drift.py']
    cross_platform_compat_command = [
        sys.executable,
        'scripts/checks/check_cross_platform_compat.py',
        '--report-path',
        'var/reports/compliance/cross-platform-compat.json',
    ]
    if changed_only:
        _append_changed_scope(non_semantic_naming_command, base=base, head=head)
        _append_changed_scope(semantic_identifier_review_command, base=base, head=head)
        _append_changed_scope(doc_redirect_mapping_duplication_command, base=base, head=head)
        _append_changed_scope(package_metadata_policy_command, base=base, head=head)
        _append_changed_scope(script_literals_command, base=base, head=head)
        _append_changed_scope(tool_stack_drift_command, base=base, head=head)
        _append_changed_scope(cross_platform_compat_command, base=base, head=head)
        if changed_files:
            inline_targets = list(dict.fromkeys(changed_files))
            if _should_inline_bom_targets(inline_targets):
                package_metadata_policy_command.extend(inline_targets)
                script_literals_command.extend(inline_targets)
                tool_stack_drift_command.extend(inline_targets)
                cross_platform_compat_command.extend(inline_targets)
            else:
                emit_line(
                    'Changed target list too long for inline scope args; '
                    'script literals/tool-stack drift/cross-platform/package-metadata checks '
                    'will resolve git scope.'
                )
    if section_governance_stage == _SECTION_GOVERNANCE_STAGE_WARN:
        section_governance_command.append('--warn-only')
    elif section_governance_stage == _SECTION_GOVERNANCE_STAGE_CHANGED:
        _append_changed_scope(section_governance_command, base=base, head=head)
    elif (
        section_governance_stage == _SECTION_GOVERNANCE_STAGE_FULL
        and _SECTION_GOVERNANCE_TREND_BASELINE
    ):
        section_governance_command.extend(
            [
                '--trend-baseline',
                _SECTION_GOVERNANCE_TREND_BASELINE,
                '--fail-on-regression',
            ]
        )
    no_shims_command = [
        sys.executable,
        'scripts/checks/check_no_shims_or_deprecated.py',
    ]
    _append_changed_scope(no_shims_command, base=base, head=head)
    format_selection_changed_command = [
        sys.executable,
        'scripts/checks/check_format_selection.py',
    ]
    _append_changed_scope(format_selection_changed_command, base=base, head=head)
    format_selection_warning_command = [
        sys.executable,
        'scripts/checks/check_format_selection.py',
        '--warn-only',
    ]
    format_selection_full_strict = get_env_bool(_POLICY_FORMAT_FULL_STRICT_ENV, default=False)
    include_cli_checks = not (cli_changed_only and changed_files is not None and not cli_targets)
    py36_step = _build_py36_step(
        root,
        changed_only=changed_only,
        changed_files=changed_files,
        base=base,
        head=head,
    )
    doc_checks_enabled = not (
        docs_changed_only and docs_scoped_files is not None and not markdown_targets_for_checks
    )
    steps = [
        _make_step(
            'Validate policy registry',
            [sys.executable, 'scripts/checks/validate_policy_registry.py'],
            requires=['policy'],
        ),
        _make_step(
            'Export policy registry JSON',
            [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
            requires=['policy'],
        ),
        _make_step(
            'Generate policy appendix',
            appendix_command,
            requires=['policy', 'docs_ssot'],
        ),
        _make_step(
            'Check optional requirement groups',
            [sys.executable, 'scripts/generate/generate_optional_requirement_groups.py', '--check'],
            requires=['packages', 'pyproject', 'requirements'],
        ),
        _make_step(
            'Check package metadata policy tables',
            package_metadata_policy_command,
            requires=['packages', 'docs_ssot'],
        ),
        _make_step(
            'Check format selection guide allowlist',
            [sys.executable, 'scripts/sync/sync_format_selection_guide.py', '--check'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check MCP example overlay sync',
            [sys.executable, 'scripts/sync/sync_mcp_examples.py', '--check'],
            requires=['packages', 'cli'],
        ),
        _make_step(
            'Check dev requirements',
            [sys.executable, 'scripts/generate/generate_dev_requirements.py', '--check'],
            requires=['packages', 'requirements'],
        ),
        _make_step(
            'Check tooling lists',
            [sys.executable, 'scripts/sync/sync_tooling_lists.py', '--check'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check optional dependency usage',
            [sys.executable, 'scripts/checks/check_optional_dependencies.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check optional extras',
            [sys.executable, 'scripts/checks/check_optional_extras.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check pyproject layout',
            [sys.executable, 'scripts/checks/check_pyproject_layout.py'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check dependency consistency',
            [sys.executable, 'scripts/checks/check_dependency_consistency.py'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check dependency floors',
            [sys.executable, 'scripts/checks/check_dependency_floor.py'],
            requires=['requirements'],
        ),
        _make_step(
            'Check lock platform markers',
            [sys.executable, 'scripts/checks/check_lock_platform_markers.py'],
            requires=['requirements'],
        ),
        _make_step(
            'Check package metadata',
            [sys.executable, 'scripts/checks/check_package_metadata.py'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check package build targets',
            [sys.executable, 'scripts/checks/check_package_build_targets.py'],
            requires=['packages', 'pyproject'],
        ),
        *([py36_step] if py36_step else []),
        _make_step(
            'Check CLI framework',
            [sys.executable, 'scripts/checks/check_cli_framework.py'],
            requires=['cli_apps'],
        ),
        _make_step(
            'Check CLI config wiring',
            [sys.executable, 'scripts/checks/check_cli_config.py'],
            requires=['cli_apps'],
        ),
        *(
            [
                _make_step(
                    'Check CLI smoke',
                    cli_smoke_command,
                    requires=['cli_smoke'],
                )
            ]
            if include_cli_checks
            else []
        ),
        _make_step(
            'Check CLI inventory',
            [sys.executable, 'scripts/sync/sync_cli_inventory.py', '--check'],
            requires=['cli_inventory', 'docs_ssot'],
        ),
        _make_step(
            'Check quality tooling inventory',
            [sys.executable, 'scripts/generate/generate_quality_tool_inventory.py', '--check'],
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_POLICY_MODES),
        ),
        _make_step(
            'Check quality tooling inventory coverage',
            [sys.executable, 'scripts/checks/check_quality_tooling_inventory.py'],
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_COVERAGE_MODES),
        ),
        _make_step(
            'Audit strict quality profiles',
            [sys.executable, 'scripts/run/run_quality_strict_audits.py'],
            requires=['lint_config', 'text'],
            modes=list(QUALITY_STRICT_AUDIT_MODES),
        ),
        _make_step(
            'Audit advisory quality checks',
            [sys.executable, 'scripts/run/run_quality_advisory_audits.py'],
            requires=['text'],
            modes=list(QUALITY_ADVISORY_MODES),
        ),
        _make_step(
            'Check IDE settings',
            [
                sys.executable,
                'scripts/sync/sync_ide_settings.py',
                '--check',
                '--ide-dir',
                '.config/ide/pycharm',
            ],
            requires=[],
        ),
        _make_step(
            'Check CLI plugins',
            [sys.executable, '-m', 'di_effect_cli.doctor', 'doctor', 'plugins', '--check'],
            requires=['cli_apps'],
        ),
        _make_step(
            'Check plugin manifest schema',
            [sys.executable, 'scripts/checks/check_plugin_manifest_schema.py'],
            requires=['core'],
        ),
        *(
            [
                _make_step(
                    'Check CLI completions',
                    cli_completions_command,
                    requires=['cli_completions'],
                )
            ]
            if include_cli_checks
            else []
        ),
        _make_step(
            'Check TypeVar imports',
            [
                sys.executable,
                'scripts/checks/check_typevar_imports.py',
                str(package_module_path(CORE_PACKAGE, root)),
            ],
            requires=['core'],
        ),
        _make_step(
            'Check compat imports',
            [sys.executable, 'scripts/checks/check_compat_imports.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check compatibility-marker keywords',
            no_shims_command,
            requires=['text'],
        ),
        _make_step(
            'Check require_callable usage',
            [sys.executable, 'scripts/checks/check_require_callable.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check compat public exports',
            [sys.executable, 'scripts/checks/check_compat_public_api.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check assembly dependency contracts',
            [sys.executable, 'scripts/checks/check_assembly_dependency_contracts.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check package import contracts',
            [sys.executable, 'scripts/checks/check_package_import_contracts.py'],
            requires=['packages', 'config'],
        ),
        _make_step(
            'Check module dependency contracts',
            [sys.executable, 'scripts/checks/check_module_dependency_contracts.py'],
            requires=['packages', 'config'],
        ),
        _make_step(
            'Check import boundary contracts',
            [sys.executable, 'scripts/checks/check_import_boundary_contracts.py'],
            requires=['packages', 'tests', 'examples', 'scripts', 'tools', 'config'],
        ),
        _make_step(
            'Check import linter',
            [sys.executable, '-m', 'scripts.run.run_import_linter'],
            requires=['packages'],
            modes=list(POLICY_GATE_IMPORT_LINTER_MODES),
        ),
        _make_step(
            'Check BOM markers and line endings',
            bom_command,
            requires=['text'],
        ),
        _make_step(
            'Check doc registry sync',
            doc_registry_sync_command,
            requires=['docs', 'scripts'],
        ),
        _make_step(
            'Check doc naming',
            [
                sys.executable,
                'scripts/checks/check_doc_naming.py',
                '--root',
                docs_root_value,
                *doc_naming_targets,
            ],
            requires=['docs_md', 'doc_naming_policy'],
        ),
        _make_step(
            'Check doc filename casing',
            [
                sys.executable,
                'scripts/checks/check_doc_filename_casing.py',
                *markdown_targets_for_checks,
            ],
            requires=['markdown', 'doc_naming_policy'],
        ),
        _make_step(
            'Check doc path guidance',
            [sys.executable, 'scripts/checks/check_doc_path_guidance.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check doc placeholders',
            [
                sys.executable,
                'scripts/maintenance/scan_placeholders.py',
                '--root',
                docs_root_value,
                *ssot_scan_targets,
            ],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Heal MCP memory root pollution',
            [sys.executable, 'scripts/maintenance/heal_mcp_memory_root_pollution.py'],
        ),
        _make_step(
            'Check root artifacts', [sys.executable, 'scripts/checks/check_root_artifacts.py']
        ),
        _make_step(
            'Check OpenSpec artifact path contract',
            [sys.executable, 'scripts/checks/check_openspec_artifact_paths.py'],
            requires=['markdown', 'ci_templates'],
        ),
        _make_step(
            'Check agent backend contract',
            [sys.executable, 'scripts/checks/check_agent_backend_contract.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check MCP render contract',
            [sys.executable, 'scripts/checks/check_mcp_render_contract.py'],
            requires=['mcp', 'config'],
        ),
        _make_step(
            'Check MCP/service invocation evidence',
            [sys.executable, 'scripts/checks/check_mcp_service_invocations.py'],
        ),
        _make_step(
            'Check policy SSOT guard',
            [sys.executable, 'scripts/checks/check_policy_ssot_guard.py'],
            requires=['packages', 'config'],
        ),
        _make_step(
            'Check opportunity discovery scope',
            [sys.executable, 'scripts/checks/check_opportunity_discovery_scope.py'],
            requires=['packages', 'scripts', 'tests', 'examples', 'tools'],
        ),
        _make_step(
            'Check config layout', [sys.executable, 'scripts/checks/check_config_layout.py']
        ),
        _make_step(
            'Check action profile contracts',
            [sys.executable, 'scripts/checks/check_action_profile_contracts.py'],
            requires=['scripts', 'config'],
        ),
        _make_step('Check tool-stack drift', tool_stack_drift_command, requires=['text']),
        _make_step('Check section governance', section_governance_command),
        _make_step(
            'Check governance mapping',
            [sys.executable, 'scripts/generate/generate_governance_mapping.py', '--check'],
            requires=['governance_reporting'],
        ),
        _make_step(
            'Generate governance scorecard',
            [sys.executable, 'scripts/maintenance/generate_governance_scorecard.py'],
            requires=['governance_reporting'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check CI template consistency',
            [sys.executable, 'scripts/checks/check_ci_template_consistency.py'],
            requires=['ci_templates'],
        ),
        _make_step(
            'Check format selection (changed, blocking)',
            format_selection_changed_command,
            requires=['text'],
            modes=[_POLICY_MODE_FAST, _POLICY_MODE_LOCAL],
        ),
        _make_step(
            'Check format selection (full, warning)',
            format_selection_warning_command,
            requires=['text'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        *(
            [
                _make_step(
                    'Check format selection (full, blocking)',
                    [sys.executable, 'scripts/checks/check_format_selection.py'],
                    requires=['text'],
                    modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
                )
            ]
            if format_selection_full_strict
            else []
        ),
        _make_step(
            'Check format template schema',
            [sys.executable, 'scripts/checks/check_format_template_schema.py'],
            requires=['text'],
        ),
        _make_step('Check var layout', [sys.executable, 'scripts/checks/check_var_layout.py']),
        _make_step(
            'Check tools state',
            [sys.executable, 'scripts/checks/check_tools_state.py'],
            requires=['tools', 'config'],
        ),
        _make_step(
            'Check test layout',
            [sys.executable, 'scripts/checks/check_test_layout.py'],
            requires=['tests'],
        ),
        _make_step(
            'Check module layout',
            module_layout_command,
            requires=['python'],
            env=module_layout_env,
        ),
        _make_step(
            'Check package init boundaries',
            package_init_boundaries_command,
            requires=['packages'],
        ),
        _make_step(
            'Check package data layout',
            [sys.executable, 'scripts/checks/check_package_data_layout.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check private import boundaries',
            visibility_command,
            requires=['packages'],
        ),
        _make_step(
            'Check non-canonical artifact paths',
            [sys.executable, 'scripts/checks/check_noncanonical_artifact_paths.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check script literals',
            script_literals_command,
            requires=['text'],
        ),
        _make_step(
            'Check path-resolution wrappers',
            [sys.executable, 'scripts/checks/check_path_resolution_wrappers.py'],
            requires=['scripts'],
        ),
        _make_step(
            'Check artifact path defaults',
            [sys.executable, 'scripts/checks/check_artifact_path_defaults.py'],
            requires=['scripts'],
        ),
        _make_step(
            'Check script private-access',
            [sys.executable, 'scripts/checks/check_script_private_access.py'],
            requires=['scripts'],
        ),
        _make_step(
            'Check tracked backup/residual artifacts',
            [sys.executable, 'scripts/checks/check_no_backup_artifacts.py'],
            requires=['text'],
        ),
        _make_step(
            'Check Bandit security',
            [sys.executable, '-m', 'scripts.run.run_bandit'],
            requires=['packages'],
            modes=list(POLICY_GATE_BANDIT_MODES),
        ),
        _make_step(
            'Check pip-audit security',
            [sys.executable, '-m', 'scripts.run.run_pip_audit'],
            requires=['requirements', 'pyproject'],
            modes=list(POLICY_GATE_PIP_AUDIT_MODES),
        ),
        _make_step(
            'Check Temporal runtime governance',
            [sys.executable, 'scripts/checks/check_temporal_runtime_governance.py'],
            requires=['text'],
        ),
        _make_step(
            'Check Temporal domain boundaries',
            [sys.executable, 'scripts/checks/check_temporal_domain_boundaries.py'],
            requires=['text'],
        ),
        _make_step(
            'Audit process lifecycle governance',
            [sys.executable, 'scripts/maintenance/audit_process_lifecycle.py', '--strict'],
            requires=['text'],
        ),
        _make_step(
            'Check spec deltas',
            [sys.executable, 'scripts/checks/check_spec_deltas.py'],
        ),
        _make_step(
            'Check OpenSpec taxonomy overview',
            [sys.executable, 'scripts/checks/check_openspec_taxonomy_overview.py'],
        ),
        _make_step(
            'Generate OpenSpec routing signals',
            [sys.executable, '-m', 'scripts.maintenance.generate_openspec_routing_signals'],
        ),
        _make_step(
            'Check OpenSpec change completeness',
            [sys.executable, 'scripts/checks/check_openspec_change_completeness.py'],
        ),
        _make_step(
            'Check OpenSpec archive layout',
            [
                sys.executable,
                '-m',
                'scripts.maintenance.normalize_openspec_archive_layout',
                '--check',
            ],
        ),
        _make_step(
            'Check work-tracking control-plane lock',
            work_tracking_control_plane_lock_command,
        ),
        *(
            [
                _make_step(
                    'Reconcile work-tracking dual-track state',
                    work_tracking_reconcile_command,
                )
            ]
            if work_tracking_reconcile_enabled
            else []
        ),
        *(
            [
                _make_step(
                    'Check work-tracking stability window',
                    work_tracking_stability_command,
                )
            ]
            if work_tracking_stability_window_enabled
            else []
        ),
        *(
            [
                _make_step(
                    'Run work-tracking master-switch drill',
                    work_tracking_master_switch_command,
                )
            ]
            if work_tracking_master_switch_enabled
            else []
        ),
        *(
            [
                _make_step(
                    'Run work-tracking master-switch snapshot',
                    work_tracking_master_switch_snapshot_command,
                )
            ]
            if work_tracking_master_switch_snapshot_enabled
            else []
        ),
        *(
            [
                _make_step(
                    'Run work-tracking ops cycle',
                    work_tracking_ops_cycle_command,
                )
            ]
            if work_tracking_ops_cycle_enabled
            else []
        ),
        *(
            [
                _make_step(
                    'Check non-semantic naming',
                    non_semantic_naming_command,
                    requires=['text'],
                ),
                _make_step(
                    'Check semantic identifier review',
                    semantic_identifier_review_command,
                    requires=['text'],
                ),
                _make_step(
                    'Check doc redirect mapping duplication',
                    doc_redirect_mapping_duplication_command,
                    requires=['text'],
                ),
            ]
            if non_semantic_naming_enabled
            else []
        ),
        *(
            [
                _make_step(
                    'Check active-scope legacy terms',
                    [sys.executable, '-m', 'scripts.checks.check_active_legacy_terms'],
                )
            ]
            if active_scope_legacy_terms_enabled
            else []
        ),
        *(
            [
                _make_step(
                    'Run planning/02 archive queue dry-run',
                    planning_archive_candidate_queue_dry_run_command,
                )
            ]
            if planning_archive_candidate_queue_dry_run_enabled
            else []
        ),
        _make_step(
            'Check agentic workflow summary contract',
            [sys.executable, 'scripts/checks/check_agentic_workflow_summary_contract.py'],
        ),
        _make_step(
            'Generate handoff recovery contract',
            [sys.executable, '-m', 'scripts.maintenance.generate_handoff_recovery_contract'],
            requires=['handoff', 'scripts'],
        ),
        _make_step(
            'Check handoff recovery contract',
            [sys.executable, 'scripts/checks/check_handoff_recovery_contract.py'],
            requires=['handoff', 'scripts'],
        ),
        _make_step(
            'Check cross-platform compatibility',
            cross_platform_compat_command,
            requires=['text'],
        ),
        _make_step(
            'Check guidelines links',
            [sys.executable, 'scripts/checks/check_guidelines_links.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check resource registry',
            [sys.executable, 'scripts/generate/generate_resource_registry.py', '--check'],
            requires=['resources'],
        ),
        _make_step(
            'Check resource schema',
            [sys.executable, 'scripts/checks/check_resource_schema.py'],
            requires=['resources'],
        ),
        _make_step(
            'Check resource URIs',
            [sys.executable, 'scripts/checks/check_resource_uris.py'],
            requires=['resources', 'text'],
        ),
        _make_step(
            'Check resource script locations',
            [sys.executable, 'scripts/checks/check_resource_script_locations.py'],
            requires=['resources', 'text'],
        ),
        _make_step(
            'Generate compliance report',
            [sys.executable, 'scripts/run/run_compliance_report.py'],
            requires=['text'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check compliance diff',
            [
                sys.executable,
                'scripts/maintenance/diff_compliance_report.py',
                '--baseline',
                'resources/locks/format-compliance.baseline.json',
                '--fail-on-new',
            ],
            requires=['text'],
            modes=[_POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Generate format migration audit',
            [sys.executable, 'scripts/maintenance/format_migration_audit.py'],
            requires=['text'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check Mermaid label length',
            [
                sys.executable,
                'scripts/checks/check_mermaid_label_len.py',
                '--root',
                docs_root_value,
                *ssot_scan_targets,
            ],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check doc anchors',
            [sys.executable, 'scripts/checks/check_doc_anchors.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check doc registry',
            [sys.executable, 'scripts/checks/check_doc_registry.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check docs toctree',
            [sys.executable, 'scripts/maintenance/generate_docs_toctree.py', '--check'],
            requires=['docs'],
        ),
        _make_step(
            'Check ADR metadata',
            [sys.executable, 'scripts/checks/check_adr_metadata.py', *adr_targets]
            if adr_targets
            else [sys.executable, 'scripts/checks/check_adr_metadata.py'],
            requires=['docs_ssot_adr'],
        ),
        _make_step(
            'Check ADR code links',
            [sys.executable, 'scripts/checks/check_adr_code_links.py'],
            requires=['docs_ssot_adr', 'packages'],
        ),
        _make_step(
            'Check superseded ADR references',
            [sys.executable, 'scripts/checks/check_superseded_adr_refs.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check markdown line breaks',
            [
                sys.executable,
                'scripts/checks/check_markdown_line_breaks.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_line_breaks.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check compact metric lines',
            [
                sys.executable,
                'scripts/maintenance/normalize_markdown_compact_metrics.py',
                '--check',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [
                sys.executable,
                'scripts/maintenance/normalize_markdown_compact_metrics.py',
                '--check',
            ],
            requires=['markdown'],
        ),
        _make_step(
            'Check markdown format (mdformat)',
            [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
            ],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check markdown math formulas',
            [
                sys.executable,
                'scripts/checks/check_markdown_math_formulas.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_math_formulas.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check markdown format',
            [
                sys.executable,
                'scripts/checks/check_markdown_format.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_format.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check markdown structure',
            [
                sys.executable,
                'scripts/checks/check_markdown_structure.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_structure.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check markdown lint',
            [
                sys.executable,
                'scripts/checks/check_markdown_lint.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_lint.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check Mermaid render',
            mermaid_command,
            requires=['docs', 'lint_config'],
        ),
        _make_step(
            'Run full doc checks',
            [sys.executable, 'scripts/run/run_doc_checks.py'],
            requires=['docs'],
            modes=[_POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check SSOT metadata',
            [sys.executable, 'scripts/checks/check_ssot_metadata.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check pipeline specs',
            [sys.executable, 'scripts/checks/check_pipeline_specs.py'],
            requires=['packages', 'examples'],
        ),
        _make_step(
            'Check version history',
            [sys.executable, 'scripts/checks/check_version_history.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check CJK in SSOT docs',
            [sys.executable, 'scripts/checks/check_no_cjk.py', *ssot_scan_targets],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check design doc counts',
            [sys.executable, 'scripts/sync/update_design_doc_counts.py', '--check'],
            requires=['docs_ssot_md'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
    ]
    if not doc_checks_enabled:
        doc_labels = {
            'Check doc naming',
            'Check doc filename casing',
            'Check doc path guidance',
            'Check doc placeholders',
            'Check Mermaid label length',
            'Check doc anchors',
            'Check doc registry',
            'Check docs toctree',
            'Check ADR metadata',
            'Check ADR code links',
            'Check superseded ADR references',
            'Check markdown line breaks',
            'Check compact metric lines',
            'Check markdown format (mdformat)',
            'Check markdown math formulas',
            'Check markdown format',
            'Check markdown structure',
            'Check markdown lint',
            'Check Mermaid render',
            'Run full doc checks',
            'Check SSOT metadata',
            'Check version history',
            'Check CJK in SSOT docs',
            'Check design doc counts',
        }
        for step in steps:
            if step['label'] in doc_labels:
                step['disabled'] = True
    ruff_targets = _collect_ruff_targets(root, changed_files, flags)
    if sys.version_info >= (3, 7) and ruff_targets:
        if not _should_inline_ruff_targets(ruff_targets):
            emit_line('Ruff targets too long for inline args; using default Ruff scope.')
            ruff_targets = _ruff_default_paths()
        steps.extend(
            [
                _make_step(
                    'Check ruff format',
                    [sys.executable, '-m', 'ruff', 'format', '--check', *ruff_targets],
                    requires=['python', 'pyproject'],
                ),
                _make_step(
                    'Check ruff lint',
                    [sys.executable, '-m', 'ruff', 'check', *ruff_targets],
                    requires=['python', 'pyproject'],
                ),
            ]
        )
    _append_pydoclint_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    _append_public_import_contracts_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    _append_docstr_coverage_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    _append_mypy_step(
        steps,
        root=root,
        changed_files=changed_files,
        mypy_changed_only=mypy_changed_only,
    )
    _append_ty_step(
        steps,
        root=root,
        changed_files=changed_files,
        ty_changed_only=True,
    )
    if policy_mode == _POLICY_MODE_LOCAL and changed_only and changed_files is not None:
        _apply_local_overrides(steps)
    return steps


def _apply_local_overrides(steps: List[dict]) -> None:
    """Apply local overrides to step requirements."""
    overrides = {
        'Check IDE settings': ['idea', 'ide_config'],
        'Check config layout': ['config'],
    }
    for step in steps:
        requires = overrides.get(step.get('label'))
        if not requires:
            continue
        step['requires'] = requires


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
