"""Resolve changed-file scope and changed-only execution contracts.

Responsibility: resolve changed-scope manifests and fallback behavior for policy runs.
Usage: import from policy CLI and runtime orchestration that needs changed-only coordination.
Boundary: changed-scope resolution and execution invariants only; no step execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_tooling.process.control_plane_authority as control_plane_env
import di_effect_tooling.repo.policy.scope.change_flags as policy_change_flags
from di_effect_compat.stdlib.pathlib import unlink_missing_ok
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.process.changed_scope import is_volatile_changed_scope_artifact_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    bind_frontloaded_governance_facts_env,
)
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    clear_changed_scope_control_plane_env,
)
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    materialize_changed_scope_governance_facts_and_bind_env,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    require_frontloaded_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_explicit_governance_facts_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_changed_scope_guidance_for_tool,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    build_command_plane_changed_scope_source_states_from_args,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    changed_scope_explicit_diff_requested,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    normalized_changed_scope_bool_flag,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    normalized_changed_scope_text_arg,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    select_command_plane_changed_scope_source,
)

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_GOVERNANCE_FACTS_MANIFEST_DIR = Path('var') / 'cache' / 'policy' / 'governance_facts'
_POLICY_LEGACY_CHANGED_SCOPE_MANIFEST_DIR = Path('var') / 'tmp' / 'changed-scope' / 'policy'

# ============================================================================
# Private Helpers
# ============================================================================


def _configure_changed_scope_env(
    env: Dict[str, str],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
    evidence_dir: Optional[Path],
    governance_facts_manifest: Optional[str] = None,
) -> Optional[Path]:
    clear_changed_scope_control_plane_env(env)
    explicit_manifest = _normalize_manifest_token(governance_facts_manifest)
    if explicit_manifest is not None:
        bind_frontloaded_governance_facts_env(env, explicit_manifest, root=root)
        return explicit_manifest
    if not changed_only or changed_files is None:
        return None
    return _materialize_changed_scope_governance_facts(
        root,
        changed_files,
        env=env,
        evidence_dir=evidence_dir,
    )


def _resolve_explicit_governance_facts_changed(
    root: Path,
    manifest_path: str,
) -> List[str]:
    return list(resolve_explicit_governance_facts_changed_scope_paths(root, manifest_path))


def _changed_scope_resolution_issue() -> str:
    guidance = resolve_command_plane_changed_scope_guidance_for_tool('policy.run')
    if guidance is None:
        return (
            'policy changed-only execution requires explicit scope or front-loaded governance '
            'facts; use --governance-facts-manifest, --working-tree-scope, or --base/--head'
        )
    return guidance.render_missing_scope_message()


def _explicit_diff_scope_requested(args: object) -> bool:
    return changed_scope_explicit_diff_requested(
        base=getattr(args, 'base', None),
        head=getattr(args, 'head', None),
    )


def _resolve_bound_governance_facts_changed(root: Path) -> List[str]:
    try:
        return list(require_frontloaded_changed_scope_paths(root))
    except RuntimeError as exc:
        message = f'changed-scope control plane is invalid: {exc}'
        raise RuntimeError(message) from exc


def _resolve_requested_scope_source(args: object) -> str:
    governance_manifest_enabled = bool(
        normalized_changed_scope_text_arg(getattr(args, 'governance_facts_manifest', None))
    )
    working_tree_enabled = normalized_changed_scope_bool_flag(
        getattr(args, 'working_tree_scope', False)
    )
    diff_enabled = _explicit_diff_scope_requested(args)
    frontloaded_enabled = (
        control_plane_env.governance_facts_authority_required()
        and not governance_manifest_enabled
        and not working_tree_enabled
        and not diff_enabled
    )
    try:
        source_states = build_command_plane_changed_scope_source_states_from_args(
            'policy.run',
            args,
            diff=diff_enabled,
            frontloaded_scope=frontloaded_enabled,
        )
        selected = select_command_plane_changed_scope_source(
            'policy.run',
            source_states=source_states,
            require_scope=False,
        )
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc
    if not selected:
        return 'unresolved'
    return selected


def _materialize_changed_scope_governance_facts(
    root: Path,
    changed_files: List[str],
    *,
    env: Dict[str, str],
    evidence_dir: Optional[Path],
) -> Path:
    base_dir = (
        evidence_dir if evidence_dir is not None else root / _POLICY_GOVERNANCE_FACTS_MANIFEST_DIR
    )
    filename = f'governance-facts-{os.getpid()}-{int(time.time() * 1000000)}.json'
    manifest_path = base_dir / filename
    items = _normalize_changed_files(changed_files)
    materialize_changed_scope_governance_facts_and_bind_env(
        env,
        root=root,
        paths=items,
        output_path=manifest_path,
    )
    return manifest_path


def _cleanup_auto_changed_scope_manifest(
    root: Path,
    manifest_path: Optional[Path],
) -> None:
    if manifest_path is None:
        return
    manifest = manifest_path if manifest_path.is_absolute() else root / manifest_path
    try:
        resolved_manifest = manifest.resolve()
    except OSError:
        return
    owned_roots = (
        (root / _POLICY_GOVERNANCE_FACTS_MANIFEST_DIR).resolve(),
        (root / _POLICY_LEGACY_CHANGED_SCOPE_MANIFEST_DIR).resolve(),
    )
    if not _path_is_under_any_root(resolved_manifest, owned_roots):
        return
    try:
        unlink_missing_ok(resolved_manifest)
    except OSError:
        return
    _prune_empty_parents(resolved_manifest.parent, stop_at=(root / 'var').resolve())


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


def _path_is_under_any_root(path: Path, roots: Tuple[Path, ...]) -> bool:
    for root in roots:
        try:
            path.relative_to(root)
        except ValueError:
            continue
        return True
    return False


def _normalize_changed_files(changed_files: List[str]) -> List[str]:
    items: List[str] = []
    seen = set()
    for raw in changed_files:
        normalized = str(raw or '').strip().replace('\\', '/')
        if (
            not normalized
            or normalized in seen
            or is_volatile_changed_scope_artifact_path(normalized)
        ):
            continue
        seen.add(normalized)
        items.append(normalized)
    return items


def _normalize_manifest_token(value: Optional[str]) -> Optional[Path]:
    token = normalized_changed_scope_text_arg(value)
    if not token:
        return None
    return Path(token)


def _resolve_step_diff_window(args: RuntimeNamespace) -> Tuple[Optional[str], Optional[str]]:
    if _resolve_requested_scope_source(args) != 'diff':
        return None, None
    base = normalized_changed_scope_text_arg(getattr(args, 'base', None))
    head = normalized_changed_scope_text_arg(getattr(args, 'head', None))
    return (base or None), (head or None)


def _resolve_changed(root: Path, args: RuntimeNamespace) -> tuple:
    changed_files: Optional[List[str]] = None
    change_flags: Dict[str, bool] = {}
    governance_manifest_path = normalized_changed_scope_text_arg(
        getattr(args, 'governance_facts_manifest', None)
    )
    if (
        args.changed_only
        or args.docs_changed_only
        or args.mypy_changed_only
        or args.cli_changed_only
    ):
        scope_source = _resolve_requested_scope_source(args)
        if scope_source == 'governance_facts_manifest':
            changed_files = _resolve_explicit_governance_facts_changed(
                root,
                governance_manifest_path,
            )
        elif scope_source == 'working_tree_scope':
            changed_files = list(
                resolve_changed_scope_paths(
                    root,
                    working_tree_scope=True,
                    include_untracked=True,
                )
            )
        elif scope_source == 'diff':
            base = normalized_changed_scope_text_arg(getattr(args, 'base', None)) or None
            head = normalized_changed_scope_text_arg(getattr(args, 'head', None)) or None
            changed_files = list(resolve_changed_scope_paths(root, base=base, head=head))
        elif scope_source == 'frontloaded_scope':
            changed_files = _resolve_bound_governance_facts_changed(root)
        if changed_files is not None:
            change_flags = policy_change_flags._build_change_flags(changed_files)
            change_flags.update(policy_change_flags._resolve_cli_change_flags(root, changed_files))
    return changed_files, change_flags


def _resolve_docs_scoped_files(
    root: Path, args: RuntimeNamespace, changed_files: Optional[List[str]]
) -> Optional[List[str]]:
    _ = root
    if not args.docs_changed_only:
        return None
    return changed_files


def _handle_changed_only(
    args: RuntimeNamespace,
    changed_files: Optional[List[str]],
    change_flags: Dict[str, bool],
    docs_scoped_files: Optional[List[str]],
    root: Path,
    steps: List[dict],
    evidence: EvidenceSession,
    build_steps: Callable[..., List[dict]],
) -> tuple:
    _ = (root, steps, build_steps)
    if not args.changed_only:
        return changed_files, change_flags, docs_scoped_files, steps
    if changed_files is None:
        raise RuntimeError(_changed_scope_resolution_issue())
    scope_source = _resolve_requested_scope_source(args)
    evidence.emit(f'changed_files={len(changed_files)}')
    evidence.emit(
        f'changed_scope_summary: source={scope_source} '
        f'semantics={_changed_scope_semantics(args, scope_source)}.'
    )
    return changed_files, change_flags, docs_scoped_files, steps


def _changed_scope_semantics(args: RuntimeNamespace, scope_source: str) -> str:
    source = str(scope_source or '').strip()
    if source == 'working_tree_scope':
        return 'working-tree plus staged plus untracked'
    if source == 'diff':
        base = normalized_changed_scope_text_arg(getattr(args, 'base', None)) or 'working-tree'
        head = normalized_changed_scope_text_arg(getattr(args, 'head', None)) or 'working-tree'
        return f'diff {base}..{head}'
    if source == 'governance_facts_manifest':
        return 'explicit governance-facts manifest'
    if source == 'frontloaded_scope':
        return 'frontloaded governance facts'
    return 'unresolved'
