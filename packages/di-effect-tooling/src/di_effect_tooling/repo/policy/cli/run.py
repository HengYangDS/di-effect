"""Run policy gates for SSOT alignment and dependency hygiene."""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import Callable
from collections.abc import Sequence
from contextlib import nullcontext
from functools import partial
from pathlib import Path

import di_effect_tooling.process.control_plane_env as process_control_plane_env
import di_effect_tooling.repo.policy.catalog.step_builder.api as policy_step_builder
import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.policy.model.modes as policy_modes
import di_effect_tooling.repo.policy.profiles.runtime as policy_profiles
import di_effect_tooling.repo.policy.runtime.execution.control as policy_execution
import di_effect_tooling.repo.policy.runtime.execution.timing as policy_execution_timing
import di_effect_tooling.repo.policy.runtime.listing as policy_listing
import di_effect_tooling.repo.policy.scope.changes as policy_changes
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.reporting.output import suppress_output
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import json_option
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.policy.cli.groups import _attach_step_groups
from di_effect_tooling.repo.python.target_files import SCOPED_TARGETS_DIR
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_table
from di_effect_tooling.repo.runtime.policy.profiles.action import load_action_profile
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_bool
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_int
from di_effect_tooling.repo.runtime.profile_defaults.sources import optional_profile_text
from di_effect_tooling.repo.work_tracking.providers import default_adapter_provider
from di_effect_tooling.repo.work_tracking.providers import default_master_provider
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Config
# ============================================================================

_WORK_TRACKING_PROVIDER_HELPERS = (default_master_provider, default_adapter_provider)
_ACTION_PROFILE_ID = 'act:run_policy'
_PROFILE = load_action_profile(_ACTION_PROFILE_ID)
_PROFILE_DEFAULTS = action_profile_table(_PROFILE, 'defaults', action_id=_ACTION_PROFILE_ID)
_PROFILE_PROFILES = mapping_or_empty(_PROFILE.get('profiles'))
_PROFILE_ENV_SETS = mapping_or_empty(_PROFILE.get('env_sets'))
_FAST_LOCAL_POLICY_MODES = (policy_constants.POLICY_MODE_FAST, policy_constants.POLICY_MODE_LOCAL)
_FAST_LOCAL_FULL_POLICY_MODES = (*_FAST_LOCAL_POLICY_MODES, policy_constants.POLICY_MODE_FULL)
_CHANGED_SCOPE_DEFAULTS = (
    (
        'docs_changed_only',
        policy_constants.POLICY_DOCS_CHANGED_ENV,
        _FAST_LOCAL_POLICY_MODES,
    ),
    (
        'mypy_changed_only',
        policy_constants.POLICY_MYPY_CHANGED_ENV,
        _FAST_LOCAL_FULL_POLICY_MODES,
    ),
    (
        'ty_changed_only',
        policy_constants.POLICY_TY_CHANGED_ENV,
        _FAST_LOCAL_FULL_POLICY_MODES,
    ),
    (
        'cli_changed_only',
        policy_constants.POLICY_CLI_CHANGED_ENV,
        _FAST_LOCAL_POLICY_MODES,
    ),
)
_DEFAULTS = RuntimeNamespace(
    **{
        field: bool(_PROFILE_DEFAULTS[field])
        for field in (
            'verbose_output',
            'list_gates',
            'list_json',
            'list_verbose',
            'fast',
            'changed_only',
        )
    },
    **{
        field: optional_profile_text(_PROFILE_DEFAULTS[field])
        for field in (
            'evidence_dir',
            'evidence_tag',
            'profile',
            'policy_mode',
            'base',
            'head',
            'mermaid_config',
        )
    },
    **{
        field: optional_profile_bool(_PROFILE_DEFAULTS[field], field=f'defaults.{field}')
        for field in (
            'docs_changed_only',
            'mypy_changed_only',
            'ty_changed_only',
            'cli_changed_only',
            'mermaid_cache',
        )
    },
    mermaid_jobs=optional_profile_int(
        _PROFILE_DEFAULTS['mermaid_jobs'], field='defaults.mermaid_jobs'
    ),
    governance_facts_manifest=optional_profile_text(
        _PROFILE_DEFAULTS.get('governance_facts_manifest')
    ),
    working_tree_scope=bool(_PROFILE_DEFAULTS.get('working_tree_scope', False)),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run di-effect policy gates.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    evidence_dir: str | None = evidence_dir_option(
        default=_DEFAULTS.evidence_dir,
        help_text='Evidence directory override.',
    ),
    evidence_tag: str | None = evidence_tag_option(
        default=_DEFAULTS.evidence_tag,
        help_text='Evidence tag override.',
    ),
    profile: str | None = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Named policy profile, for example kernel-convergence-closure.',
    ),
    list_gates: bool = typer.Option(
        _DEFAULTS.list_gates,
        '--list',
        help='List policy gates without running them.',
    ),
    list_json: bool = json_option(
        default=_DEFAULTS.list_json,
        help_text='Emit gate list as JSON (requires --list).',
    ),
    list_verbose: bool = typer.Option(
        _DEFAULTS.list_verbose,
        '--list-verbose',
        help='Include skipped steps and full commands in --list text output.',
    ),
    policy_mode: str | None = typer.Option(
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
    base: str | None = typer.Option(
        _DEFAULTS.base,
        '--base',
        help='Base git ref for changed-only.',
    ),
    head: str | None = typer.Option(
        _DEFAULTS.head,
        '--head',
        help='Head git ref for changed-only.',
    ),
    governance_facts_manifest: str | None = typer.Option(
        _DEFAULTS.governance_facts_manifest,
        '--governance-facts-manifest',
        help='Canonical governance-facts manifest overriding git diff scope.',
    ),
    working_tree_scope: bool = typer.Option(
        _DEFAULTS.working_tree_scope,
        '--working-tree-scope',
        help='Resolve changed-only policy scope directly from the current working tree.',
    ),
    docs_changed_only: bool | None = typer.Option(
        _DEFAULTS.docs_changed_only,
        '--docs-changed-only/--docs-full',
        help='Limit markdown/doc checks to changed markdown files.',
    ),
    mypy_changed_only: bool | None = typer.Option(
        _DEFAULTS.mypy_changed_only,
        '--mypy-changed-only/--mypy-full',
        help='Limit mypy to changed package Python files.',
    ),
    ty_changed_only: bool | None = typer.Option(
        _DEFAULTS.ty_changed_only,
        '--ty-changed-only/--ty-full',
        help='Limit ty to changed package Python files.',
    ),
    cli_changed_only: bool | None = typer.Option(
        _DEFAULTS.cli_changed_only,
        '--cli-changed-only/--cli-full',
        help='Limit CLI smoke/completions checks to changed CLI targets.',
    ),
    mermaid_jobs: int | None = typer.Option(
        _DEFAULTS.mermaid_jobs,
        '--mermaid-jobs',
        help='Override Mermaid render parallelism.',
    ),
    mermaid_cache: bool | None = typer.Option(
        _DEFAULTS.mermaid_cache,
        '--mermaid-cache/--no-mermaid-cache',
        help='Enable/disable Mermaid render cache.',
    ),
    mermaid_config: str | None = typer.Option(
        _DEFAULTS.mermaid_config,
        '--mermaid-config',
        help='Mermaid CLI config file path override.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run policy gates based on configured mode and changes."""
    return run_local_prepared_command(
        locals(),
        runner=_run_policy_gates,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_policy_profile(args: RuntimeNamespace) -> None:
    try:
        policy_profiles.apply_policy_profile_defaults(args, _PROFILE_PROFILES)
    except (TypeError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc


def _run_policy_gates(args: RuntimeNamespace) -> int:
    _apply_policy_profile(args)
    policy_modes._apply_policy_mode(args)
    _apply_changed_scope_defaults(args)
    policy_modes._validate_list_mode(args)
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    _apply_execution_defaults(args)
    root = repo_root()
    change_state = _resolve_change_scope_state(args, root)
    feature_flags = _resolve_policy_feature_flags(args.policy_mode)
    build_policy_steps = _policy_step_builder()
    steps = _build_policy_steps(
        args=args,
        root=root,
        change_state=change_state,
        feature_flags=feature_flags,
        build_policy_steps=build_policy_steps,
    )
    if _emit_requested_gate_list(args, steps, change_state):
        return 0
    return _run_policy_execution(
        args=args,
        root=root,
        change_state=change_state,
        feature_flags=feature_flags,
        build_policy_steps=build_policy_steps,
        steps=steps,
    )


def _apply_changed_scope_defaults(args: RuntimeNamespace) -> None:
    for attr, env_key, enabled_modes in _CHANGED_SCOPE_DEFAULTS:
        if getattr(args, attr) is not None:
            continue
        setattr(
            args,
            attr,
            get_env_bool(env_key, default=args.policy_mode in enabled_modes),
        )


def _apply_execution_defaults(args: RuntimeNamespace) -> None:
    if args.fast:
        args.changed_only = True
    if args.base is None:
        args.base = get_env('DI_EFFECT_DIFF_BASE', default=None)


def _requires_change_scope_resolution(args: RuntimeNamespace) -> bool:
    return any(
        bool(getattr(args, attr))
        for attr in (
            'changed_only',
            'docs_changed_only',
            'mypy_changed_only',
            'ty_changed_only',
            'cli_changed_only',
        )
    )


def _change_state(
    *,
    changed_files: list[str] | None,
    change_flags: dict[str, bool],
    docs_scoped_files: list[str] | None,
    step_base: str | None,
    step_head: str | None,
    scope_source: str,
) -> RuntimeNamespace:
    return RuntimeNamespace(
        changed_files=changed_files,
        change_flags=change_flags,
        docs_scoped_files=docs_scoped_files,
        step_base=step_base,
        step_head=step_head,
        scope_source=scope_source,
    )


def _resolve_change_scope_state(args: RuntimeNamespace, root: Path) -> RuntimeNamespace:
    if not _requires_change_scope_resolution(args):
        return _change_state(
            changed_files=None,
            change_flags={},
            docs_scoped_files=None,
            step_base=args.base,
            step_head=args.head,
            scope_source='none',
        )
    try:
        scope_source = policy_changes._resolve_requested_scope_source(args)
        if bool(getattr(args, 'list_gates', False)):
            return _change_state(
                changed_files=None,
                change_flags={},
                docs_scoped_files=None,
                step_base=None,
                step_head=None,
                scope_source=scope_source,
            )
        changed_files, change_flags = policy_changes._resolve_changed(root, args)
        if changed_files is None:
            raise CLIError(
                policy_changes._changed_scope_resolution_issue(),
                exit_code=2,
            )
        step_base, step_head = policy_changes._resolve_step_diff_window(args)
        return _change_state(
            changed_files=changed_files,
            change_flags=change_flags,
            docs_scoped_files=policy_changes._resolve_docs_scoped_files(root, args, changed_files),
            step_base=step_base,
            step_head=step_head,
            scope_source=scope_source,
        )
    except RuntimeError as exc:
        raise CLIError(str(exc), exit_code=2) from exc


def _resolve_policy_feature_flags(policy_mode: str) -> RuntimeNamespace:
    return RuntimeNamespace(
        section_governance_stage=policy_modes._resolve_section_governance_stage(policy_mode),
        work_tracking_lock_strict_readiness=get_env_bool(
            policy_constants.POLICY_WORK_TRACKING_STRICT_READINESS_ENV,
            default=False,
        ),
        active_scope_retired_terms_enabled=get_env_bool(
            policy_constants.POLICY_ACTIVE_SCOPE_RETIRED_TERMS_ENV,
            default=policy_mode == policy_constants.POLICY_MODE_SCHEDULED,
        ),
        planning_archive_candidate_queue_dry_run_enabled=get_env_bool(
            policy_constants.POLICY_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_ENV,
            default=False,
        ),
        non_semantic_naming_enabled=get_env_bool(
            policy_constants.POLICY_NON_SEMANTIC_NAMING_ENV,
            default=True,
        ),
    )


def _policy_step_builder() -> Callable[..., list[dict]]:
    return partial(
        policy_step_builder._policy_steps,
        env_get=get_env,
        env_get_bool_fn=get_env_bool,
    )


def _build_policy_steps(
    *,
    args: RuntimeNamespace,
    root: Path,
    change_state: RuntimeNamespace,
    feature_flags: RuntimeNamespace,
    build_policy_steps: Callable[..., list[dict]],
) -> list[dict]:
    step_build_context = suppress_output() if args.list_gates and args.list_json else nullcontext()
    with step_build_context:
        steps = build_policy_steps(
            args.changed_only,
            change_state.step_base,
            change_state.step_head,
            root,
            change_state.changed_files,
            change_state.docs_scoped_files,
            args.docs_changed_only,
            args.mypy_changed_only,
            args.cli_changed_only,
            change_state.change_flags,
            args.policy_mode,
            args.mermaid_jobs,
            args.mermaid_cache,
            args.mermaid_config,
            feature_flags.work_tracking_lock_strict_readiness,
            feature_flags.active_scope_retired_terms_enabled,
            feature_flags.planning_archive_candidate_queue_dry_run_enabled,
            feature_flags.non_semantic_naming_enabled,
            args.ty_changed_only,
        )
        steps.extend(
            policy_profiles.build_policy_profile_steps(
                getattr(args, 'profile', None),
                _PROFILE_PROFILES,
            )
        )
        steps = policy_profiles.apply_policy_profile_step_overrides(
            getattr(args, 'profile', None),
            _PROFILE_PROFILES,
            steps,
        )
    return _attach_step_groups(steps)


def _emit_requested_gate_list(
    args: RuntimeNamespace,
    steps: list[dict],
    change_state: RuntimeNamespace,
) -> bool:
    if not args.list_gates:
        return False
    policy_listing._emit_gate_list(
        steps,
        changed_only=args.changed_only,
        change_flags=change_state.change_flags,
        changed_files=change_state.changed_files,
        list_json=args.list_json,
        policy_mode=args.policy_mode,
        list_verbose=args.list_verbose,
        profile_name=getattr(args, 'profile', None),
        profile_description=policy_profiles.policy_profile_description(
            getattr(args, 'profile', None),
            _PROFILE_PROFILES,
        ),
    )
    return True


def _run_policy_execution(
    *,
    args: RuntimeNamespace,
    root: Path,
    change_state: RuntimeNamespace,
    feature_flags: RuntimeNamespace,
    build_policy_steps: Callable[..., list[dict]],
    steps: list[dict],
) -> int:
    env = apply_pythonpath()
    env.update(
        policy_profiles.policy_profile_env(
            getattr(args, 'profile', None),
            _PROFILE_PROFILES,
            _PROFILE_ENV_SETS,
        )
    )
    env.setdefault('DI_EFFECT_RESOURCE_STRICT', '1')
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='policy-gates.log',
        metadata=_policy_evidence_metadata(args, feature_flags, change_state),
    )
    _emit_policy_execution_preamble(
        evidence,
        env=env,
        args=args,
        feature_flags=feature_flags,
        change_state=change_state,
    )
    exit_code = 0
    auto_changed_scope_manifest: Path | None = None
    auto_scoped_target_files: list[Path] = []
    try:
        _refresh_execution_scope_state(
            args=args,
            root=root,
            change_state=change_state,
            steps=steps,
            evidence=evidence,
            build_policy_steps=build_policy_steps,
        )
        auto_changed_scope_manifest = _configure_changed_scope_manifest(
            args=args,
            root=root,
            env=env,
            change_state=change_state,
            evidence=evidence,
        )
        steps = _attach_step_groups(change_state.steps)
        auto_scoped_target_files = _configure_policy_scoped_target_files_env(
            env,
            root=root,
            steps=steps,
        )
        _emit_policy_scoped_target_files_summary(evidence, auto_scoped_target_files)
        exit_code = _execute_policy_steps(
            args=args,
            root=root,
            env=env,
            evidence=evidence,
            change_state=change_state,
            steps=steps,
        )
    finally:
        policy_changes._cleanup_auto_changed_scope_manifest(root, auto_changed_scope_manifest)
        _cleanup_policy_scoped_target_files(root, auto_scoped_target_files)
        finalize_evidence_run(
            evidence,
            'policy_gates',
            exit_code=exit_code,
        )
    return exit_code


def _configure_policy_scoped_target_files_env(
    env: dict[str, str],
    *,
    root: Path,
    steps: Sequence[dict],
) -> list[Path]:
    paths = _collect_policy_scoped_target_files(root, steps)
    if paths:
        env[process_control_plane_env.POLICY_SCOPED_TARGETS_ENV] = (
            process_control_plane_env.encode_policy_scoped_target_paths(paths)
        )
    else:
        env.pop(process_control_plane_env.POLICY_SCOPED_TARGETS_ENV, None)
    return list(paths)


def _collect_policy_scoped_target_files(root: Path, steps: Sequence[dict]) -> list[Path]:
    paths: list[Path] = []
    seen = set()
    for step in steps:
        command = step.get('command')
        if not isinstance(command, list):
            continue
        for index, token in enumerate(command[:-1]):
            if str(token) != '--targets-file':
                continue
            normalized = _normalize_policy_scoped_target_file(root, Path(str(command[index + 1])))
            if normalized is None:
                continue
            key = normalized.as_posix()
            if key in seen:
                continue
            seen.add(key)
            paths.append(normalized)
    return paths


def _normalize_policy_scoped_target_file(root: Path, path: Path) -> Path | None:
    root_path = root.resolve()
    auto_root = (root / SCOPED_TARGETS_DIR).resolve()
    candidate = path if path.is_absolute() else root / path
    try:
        resolved = candidate.resolve()
        resolved.relative_to(auto_root)
        return resolved.relative_to(root_path)
    except (OSError, ValueError):
        return None


def _cleanup_policy_scoped_target_files(root: Path, paths: Sequence[Path]) -> None:
    root_path = root.resolve()
    auto_root = (root / SCOPED_TARGETS_DIR).resolve()
    for path in paths:
        candidate = path if path.is_absolute() else root / path
        try:
            resolved = candidate.resolve()
            resolved.relative_to(auto_root)
            resolved.relative_to(root_path)
        except (OSError, ValueError):
            continue
        try:
            resolved.unlink(missing_ok=True)
        except OSError:
            continue
        _prune_empty_parents(resolved.parent, stop_at=(root / 'var').resolve())


def _emit_policy_scoped_target_files_summary(
    evidence: EvidenceSession,
    paths: Sequence[Path],
) -> None:
    evidence.emit(f'policy_scoped_target_files={len(paths)}')


def _prune_empty_parents(path: Path, *, stop_at: Path) -> None:
    current = path
    while True:
        try:
            current.relative_to(stop_at)
        except ValueError:
            return
        if current == stop_at:
            return
        try:
            current.rmdir()
        except OSError:
            return
        current = current.parent


def _policy_evidence_metadata(
    args: RuntimeNamespace,
    feature_flags: RuntimeNamespace,
    change_state: RuntimeNamespace,
) -> dict[str, object]:
    return {
        'tool': 'policy.run',
        'policy_mode': args.policy_mode,
        'profile': getattr(args, 'profile', None),
        'section_governance_stage': feature_flags.section_governance_stage,
        'changed_only': args.changed_only,
        'changed_scope_source': change_state.scope_source,
        'changed_files_count': (
            len(change_state.changed_files) if change_state.changed_files is not None else None
        ),
        'base': args.base,
        'head': args.head,
        'working_tree_scope': bool(args.working_tree_scope),
        'docs_changed_only': args.docs_changed_only,
        'mypy_changed_only': args.mypy_changed_only,
        'ty_changed_only': args.ty_changed_only,
        'cli_changed_only': args.cli_changed_only,
        'work_tracking_lock_strict_readiness': feature_flags.work_tracking_lock_strict_readiness,
        'active_scope_retired_terms_enabled': feature_flags.active_scope_retired_terms_enabled,
        'planning_archive_candidate_queue_dry_run_enabled': (
            feature_flags.planning_archive_candidate_queue_dry_run_enabled
        ),
        'non_semantic_naming_enabled': feature_flags.non_semantic_naming_enabled,
    }


def _emit_policy_execution_preamble(
    evidence: EvidenceSession,
    *,
    env: dict[str, str],
    args: RuntimeNamespace,
    feature_flags: RuntimeNamespace,
    change_state: RuntimeNamespace,
) -> None:
    evidence.emit(f'policy_mode={args.policy_mode}')
    evidence.emit(f'section_governance_stage={feature_flags.section_governance_stage}')
    evidence.emit(f'changed_scope_source={change_state.scope_source}')
    if change_state.changed_files is None:
        evidence.emit('changed_scope_files=full')
    else:
        evidence.emit(f'changed_scope_files={len(change_state.changed_files)}')
    if args.verbose_output:
        evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')


def _refresh_execution_scope_state(
    *,
    args: RuntimeNamespace,
    root: Path,
    change_state: RuntimeNamespace,
    steps: list[dict],
    evidence: EvidenceSession,
    build_policy_steps: Callable[..., list[dict]],
) -> None:
    try:
        (
            change_state.changed_files,
            change_state.change_flags,
            change_state.docs_scoped_files,
            change_state.steps,
        ) = policy_changes._handle_changed_only(
            args=args,
            changed_files=change_state.changed_files,
            change_flags=change_state.change_flags,
            docs_scoped_files=change_state.docs_scoped_files,
            root=root,
            steps=steps,
            evidence=evidence,
            build_steps=build_policy_steps,
        )
    except RuntimeError as exc:
        raise CLIError(str(exc), exit_code=2) from exc


def _configure_changed_scope_manifest(
    *,
    args: RuntimeNamespace,
    root: Path,
    env: dict[str, str],
    change_state: RuntimeNamespace,
    evidence: EvidenceSession,
) -> Path | None:
    manifest_path = policy_changes._configure_changed_scope_env(
        env,
        root=root,
        changed_only=bool(args.changed_only),
        changed_files=change_state.changed_files,
        evidence_dir=evidence.evidence_dir,
        governance_facts_manifest=args.governance_facts_manifest,
    )
    if manifest_path is not None:
        evidence.emit(f'changed_scope_manifest={manifest_path}')
    if (
        manifest_path is not None
        and evidence.evidence_dir is None
        and not str(args.governance_facts_manifest or '').strip()
    ):
        return manifest_path
    return None


def _execute_policy_steps(
    *,
    args: RuntimeNamespace,
    root: Path,
    env: dict[str, str],
    evidence: EvidenceSession,
    change_state: RuntimeNamespace,
    steps: list[dict],
) -> int:
    wall_started = time.monotonic()
    exit_code, ran_any, timings = policy_execution._run_steps(
        steps,
        args=args,
        env=env,
        root=root,
        evidence=evidence,
        change_flags=change_state.change_flags,
        changed_files=change_state.changed_files,
    )
    wall_seconds = time.monotonic() - wall_started
    policy_execution_timing._emit_timing_summary(
        evidence,
        timings,
        wall_seconds=wall_seconds,
        verbose=args.verbose_output,
    )
    exit_code = policy_execution_timing._record_timing_telemetry(
        evidence=evidence,
        root=root,
        policy_mode=args.policy_mode,
        changed_only=bool(args.changed_only),
        timings=timings,
        wall_seconds=wall_seconds,
        exit_code=exit_code,
    )
    if exit_code == 0:
        if args.changed_only and not ran_any:
            evidence.emit('No policy gates required for changed-only run.')
        else:
            evidence.emit('Policy gates completed successfully.')
    return exit_code


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
