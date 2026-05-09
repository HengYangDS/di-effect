"""Validate tracked skill-activation contracts and resolve path matches.

Responsibility: keep skill routing machine-readable, detect uncovered governed roots, and
optionally persist one canonical activation payload for the current path scope.
Usage: run without arguments as a blocking governance check, or pass repo-relative paths to inspect
matched skills and their ordering.
Boundary: reads tracked policy + skill files and may write one repo-local activation manifest only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.process.control_plane_authority as control_plane_authority
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.report import emit_line
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.reporting.checks.status import emit_check_error_with_usage_status
from di_effect_tooling.cli.reporting.checks.status import emit_check_usage_status
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    load_governance_fact_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    build_command_plane_changed_scope_source_states,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    changed_scope_explicit_diff_requested,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    normalized_changed_scope_text_arg,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    select_command_plane_changed_scope_source,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import POLICY_PATH
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import collect_contract_issues
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import load_contract_payload
from di_effect_tooling.repo.runtime.skill_activation.model.payload import (
    materialize_activation_manifest,
)
from di_effect_tooling.repo.runtime.skill_activation.model.payload import resolve_activation_payload
from di_effect_tooling.repo.runtime.skill_activation.model.scope import (
    match_skill_names as resolve_match_skill_names,
)
from di_effect_tooling.repo.runtime.skill_activation.model.scope import normalize_paths
from di_effect_tooling.repo.runtime.skill_activation.model.scope import (
    path_match_lines as render_path_match_lines,
)
from di_effect_tooling.repo.runtime.skill_activation.views.reporting import (
    activation_brief_summary_lines,
)
from di_effect_tooling.repo.runtime.skill_activation.views.reporting import activation_summary_lines
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Skill activation contract'
_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('control-plane.check.skill-activation')
_TOOL_ID = 'control-plane.check.skill-activation'
_DEFAULT_DIFF_HEAD = 'HEAD'

# ============================================================================
# CLI
# ============================================================================

CHANGED_SCOPE_OPTION = '--changed-scope'
GOVERNANCE_FACTS_MANIFEST_OPTION = '--governance-facts-manifest'
WORKING_TREE_SCOPE_OPTION = '--working-tree-scope'
BASE_OPTION = '--base'
HEAD_OPTION = '--head'
WRITE_MANIFEST_OPTION = '--write-manifest'
VERBOSE_OPTION = '--verbose'
DETAILS_OPTION = '--details'

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ParsedArgs:
    """Normalized CLI arguments for the skill-activation guidance check."""

    use_changed_scope: bool
    governance_facts_manifest: Optional[str]
    working_tree_scope: bool
    base: Optional[str]
    head: Optional[str]
    write_manifest_path: Optional[str]
    verbose: bool
    explicit_paths: Tuple[str, ...]
    unexpected: Tuple[str, ...]


# This wrapper remains for focused tests that assert normalized contract structure.


def _parse_contract_payload(root: Path) -> Tuple[Tuple[str, ...], Tuple[Dict[str, object], ...]]:
    payload = load_contract_payload(root)
    required_roots_value = payload.get('required_roots')
    required_roots = (
        tuple(str(item) for item in required_roots_value)
        if isinstance(required_roots_value, tuple)
        else ()
    )
    rows_value = payload.get('skills')
    rows = (
        tuple(mapping_or_empty(item) for item in rows_value if isinstance(item, MappingABC))
        if isinstance(rows_value, tuple)
        else ()
    )
    return required_roots, rows


def _match_skill_names(rows: Sequence[Dict[str, object]], rel_path: str) -> Tuple[str, ...]:
    normalized = normalize_paths((rel_path,))
    if not normalized:
        return ()
    return resolve_match_skill_names(
        rows,
        normalized[0],
        matches_any_path_glob_fn=matches_any_path_glob,
    )


def _path_match_lines(rows: Sequence[Dict[str, object]], paths: Iterable[str]) -> List[str]:
    return render_path_match_lines(
        rows,
        tuple(paths),
        matches_any_path_glob_fn=matches_any_path_glob,
    )


def _resolve_requested_paths(
    root: Path,
    *,
    explicit_paths: Sequence[str],
    use_changed_scope: bool,
    governance_facts_manifest: Optional[str],
    working_tree_scope: bool,
    base: Optional[str],
    head: Optional[str],
) -> Tuple[str, ...]:
    merged_paths: List[str] = list(explicit_paths)
    changed_paths = _resolve_changed_scope_paths(
        root,
        use_changed_scope=use_changed_scope,
        governance_facts_manifest=governance_facts_manifest,
        working_tree_scope=working_tree_scope,
        base=base,
        head=head,
        explicit_paths_present=bool(explicit_paths),
    )
    if changed_paths:
        merged_paths = [*changed_paths, *merged_paths]
    return normalize_paths(merged_paths)


def _usage_command(command_name: str) -> str:
    return (
        f'{command_name} '
        f'[{CHANGED_SCOPE_OPTION} | {GOVERNANCE_FACTS_MANIFEST_OPTION} <repo-relative-json> | {WORKING_TREE_SCOPE_OPTION} | {BASE_OPTION} <ref> [{HEAD_OPTION} <ref>]] '
        f'[{WRITE_MANIFEST_OPTION} <repo-relative-json>] [{VERBOSE_OPTION}] [repo-relative-path ...]'
    )


def _parse_cli_tokens(tokens: Sequence[str]) -> _ParsedArgs:
    use_changed_scope = False
    governance_facts_manifest = None  # type: Optional[str]
    working_tree_scope = False
    base = None  # type: Optional[str]
    head = None  # type: Optional[str]
    write_manifest_path = None  # type: Optional[str]
    verbose = False
    explicit_paths: List[str] = []
    unexpected: List[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token in {VERBOSE_OPTION, DETAILS_OPTION}:
            verbose = True
            index += 1
            continue
        if token == CHANGED_SCOPE_OPTION:
            use_changed_scope = True
            index += 1
            continue
        if token == WORKING_TREE_SCOPE_OPTION:
            working_tree_scope = True
            index += 1
            continue
        if token in {
            GOVERNANCE_FACTS_MANIFEST_OPTION,
            BASE_OPTION,
            HEAD_OPTION,
            WRITE_MANIFEST_OPTION,
        }:
            value, index = _parse_option_value(tokens, index, token, unexpected=unexpected)
            if token == GOVERNANCE_FACTS_MANIFEST_OPTION:
                governance_facts_manifest = value
            elif token == BASE_OPTION:
                base = value
            elif token == HEAD_OPTION:
                head = value
            else:
                write_manifest_path = value
            continue
        if token.startswith('-'):
            unexpected.append(token)
            index += 1
            continue
        explicit_paths.append(token)
        index += 1
    return _ParsedArgs(
        use_changed_scope=use_changed_scope,
        governance_facts_manifest=governance_facts_manifest,
        working_tree_scope=working_tree_scope,
        base=base,
        head=head,
        write_manifest_path=write_manifest_path,
        verbose=verbose,
        explicit_paths=tuple(explicit_paths),
        unexpected=tuple(unexpected),
    )


def _parse_option_value(
    tokens: Sequence[str],
    index: int,
    option: str,
    *,
    unexpected: List[str],
) -> Tuple[Optional[str], int]:
    next_index = index + 1
    if next_index >= len(tokens):
        unexpected.append(option)
        return None, next_index
    value = normalized_changed_scope_text_arg(tokens[next_index]) or None
    if value is None:
        unexpected.append(option)
    return value, next_index + 1


def _resolve_changed_scope_paths(
    root: Path,
    *,
    use_changed_scope: bool,
    governance_facts_manifest: Optional[str],
    working_tree_scope: bool,
    base: Optional[str],
    head: Optional[str],
    explicit_paths_present: bool,
) -> Tuple[str, ...]:
    scope_source = _resolve_scope_source(
        use_changed_scope=use_changed_scope,
        governance_facts_manifest=governance_facts_manifest,
        working_tree_scope=working_tree_scope,
        base=base,
        head=head,
        explicit_paths_present=explicit_paths_present,
    )
    if not scope_source:
        return ()
    if scope_source == 'governance_facts_manifest':
        return _resolve_governance_manifest_scope(
            root,
            manifest_path=governance_facts_manifest,
        )
    if scope_source == 'frontloaded_scope':
        return _resolve_frontloaded_scope(root)
    base_token = normalized_changed_scope_text_arg(base)
    head_token = normalized_changed_scope_text_arg(head)
    changed_paths = git_changed_files(
        root,
        base=base_token or None,
        head=head_token or None,
        include_untracked=False,
        allow_bound_scope=False,
    )
    if changed_paths is None:
        raise RuntimeError('failed to resolve changed-scope paths from manifest or git state')
    return _filter_missing_scope_paths(root, changed_paths)


def _resolve_scope_source(
    *,
    use_changed_scope: bool,
    governance_facts_manifest: Optional[str],
    working_tree_scope: bool,
    base: Optional[str],
    head: Optional[str],
    explicit_paths_present: bool,
) -> str:
    diff_requested = changed_scope_explicit_diff_requested(
        base=base,
        head=head,
        default_head=_DEFAULT_DIFF_HEAD,
    )
    manifest_requested = bool(normalized_changed_scope_text_arg(governance_facts_manifest))
    if use_changed_scope:
        if manifest_requested or bool(working_tree_scope) or diff_requested:
            message = f'{CHANGED_SCOPE_OPTION} cannot be combined with {GOVERNANCE_FACTS_MANIFEST_OPTION}, {WORKING_TREE_SCOPE_OPTION}, {BASE_OPTION}, or {HEAD_OPTION}'
            raise ValueError(message)
        if control_plane_authority.governance_facts_authority_required():
            return 'frontloaded_scope'
        return 'working_tree_scope'
    frontloaded_scope = (
        not manifest_requested
        and not bool(working_tree_scope)
        and not diff_requested
        and not explicit_paths_present
        and control_plane_authority.governance_facts_authority_required()
    )
    return select_command_plane_changed_scope_source(
        _TOOL_ID,
        source_states=build_command_plane_changed_scope_source_states(
            _TOOL_ID,
            governance_facts_manifest=governance_facts_manifest,
            working_tree_scope=working_tree_scope,
            diff=diff_requested,
            frontloaded_scope=frontloaded_scope,
        ),
        require_scope=False,
    )


def _resolve_governance_manifest_scope(
    root: Path,
    *,
    manifest_path: Optional[str],
) -> Tuple[str, ...]:
    payload_paths = load_governance_fact_paths(
        root,
        manifest_path=normalized_changed_scope_text_arg(manifest_path),
    )
    if payload_paths is None:
        raise RuntimeError('failed to resolve changed-scope paths from manifest or git state')
    return _filter_missing_scope_paths(root, payload_paths)


def _resolve_frontloaded_scope(root: Path) -> Tuple[str, ...]:
    payload_paths = load_governance_fact_paths(root)
    if payload_paths is None:
        raise RuntimeError('failed to resolve changed-scope paths from manifest or git state')
    return _filter_missing_scope_paths(root, payload_paths)


def _filter_missing_scope_paths(root: Path, paths: Iterable[str]) -> Tuple[str, ...]:
    return tuple(path for path in normalize_paths(tuple(paths)) if (root / path).exists())


def _emit_help(command_name: str) -> int:
    return emit_check_usage_status(
        CHECK_TITLE,
        usage=_usage_command(command_name),
        description=(
            'Validate the tracked skill activation contracts, and when repo-relative paths or '
            'one changed-scope source are provided, emit a bounded skill routing summary. Use '
            f'{VERBOSE_OPTION} for path-by-path matches and obligations, or persist the canonical '
            f'activation payload with {WRITE_MANIFEST_OPTION}.'
        ),
    )


def _emit_unexpected_options(command_name: str, unexpected: Sequence[str]) -> int:
    return emit_check_error_with_usage_status(
        CHECK_TITLE,
        reason='unexpected option(s): {}'.format(', '.join(unexpected)),
        usage=_usage_command(command_name),
        description=(
            'Pass repo-relative paths, one changed-scope source, '
            f'{WRITE_MANIFEST_OPTION}, {VERBOSE_OPTION}, or no arguments for the blocking contract check.'
        ),
    )


def _emit_scope_error(command_name: str, reason: str) -> int:
    return emit_check_error_with_usage_status(
        CHECK_TITLE,
        reason=reason,
        usage=_usage_command(command_name),
        description=(
            'Choose one canonical changed-scope source, use '
            f'{CHANGED_SCOPE_OPTION} by itself, or pass explicit repo-relative paths.'
        ),
    )


def _emit_scope_resolution_failure(reason: str) -> int:
    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=[('Policy', POLICY_PATH.as_posix())],
        issues=[reason],
        hint='restore the changed-scope manifest or run inside a valid git worktree',
    )


def _emit_contract_issues(issues: Sequence[str]) -> int:
    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=[('Policy', POLICY_PATH.as_posix())],
        issues=list(issues),
        hint=(
            'update .config/tooling/repo/skill_activation_contracts.toml so core di-effect '
            'skills, governed roots, and optional path lookups resolve cleanly'
        ),
    )


def _enforce_repo_closure(parsed: _ParsedArgs, requested_paths: Sequence[str]) -> bool:
    return (
        not parsed.use_changed_scope
        and not parsed.governance_facts_manifest
        and not parsed.working_tree_scope
        and parsed.base is None
        and parsed.head is None
        and not requested_paths
    )


def _resolve_activation_outputs(
    root: Path,
    *,
    requested_paths: Sequence[str],
    write_manifest_path: Optional[str],
) -> Tuple[Optional[Dict[str, object]], Optional[str]]:
    if not requested_paths and write_manifest_path is None:
        return None, None
    if write_manifest_path is not None:
        activation_payload, written_manifest = materialize_activation_manifest(
            root,
            paths=requested_paths,
            output_path=write_manifest_path,
        )
        return activation_payload, written_manifest
    return resolve_activation_payload(root, paths=requested_paths), None


def _emit_requested_path_summary(
    root: Path,
    *,
    requested_paths: Sequence[str],
    activation_payload: Optional[Dict[str, object]],
    verbose: bool,
) -> None:
    if not requested_paths:
        return
    payload = (
        activation_payload
        if activation_payload is not None
        else resolve_activation_payload(root, paths=requested_paths)
    )
    lines = (
        _verbose_activation_summary_lines(root, requested_paths, payload)
        if verbose
        else activation_brief_summary_lines(
            payload,
            activation_source='resolved_paths',
            detail_hint=(
                f'add {VERBOSE_OPTION} for path matches and obligations, '
                f'or {WRITE_MANIFEST_OPTION} <repo-relative-json> for machine-readable detail'
            ),
        )
    )
    for line in lines:
        emit_line(line)


def _verbose_activation_summary_lines(
    root: Path,
    requested_paths: Sequence[str],
    payload: Dict[str, object],
) -> List[str]:
    required_roots, rows = _parse_contract_payload(root)
    del required_roots
    return [
        *_path_match_lines(rows, requested_paths),
        *activation_summary_lines(
            payload,
            activation_source='resolved_paths',
        ),
    ]


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """CLI entrypoint."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    if any(token in {'-h', '--help'} for token in tokens):
        return _emit_help(command_name)
    parsed = _parse_cli_tokens(tokens)
    if parsed.unexpected:
        return _emit_unexpected_options(command_name, parsed.unexpected)

    root = repo_root()
    try:
        requested_paths = _resolve_requested_paths(
            root,
            explicit_paths=parsed.explicit_paths,
            use_changed_scope=parsed.use_changed_scope,
            governance_facts_manifest=parsed.governance_facts_manifest,
            working_tree_scope=parsed.working_tree_scope,
            base=parsed.base,
            head=parsed.head,
        )
    except ValueError as exc:
        return _emit_scope_error(command_name, str(exc))
    except RuntimeError as exc:
        return _emit_scope_resolution_failure(str(exc))

    issues = collect_contract_issues(
        root,
        paths=requested_paths,
        enforce_repo_closure=_enforce_repo_closure(parsed, requested_paths),
    )
    if issues:
        return _emit_contract_issues(issues)

    activation_payload, written_manifest = _resolve_activation_outputs(
        root,
        requested_paths=requested_paths,
        write_manifest_path=parsed.write_manifest_path,
    )
    _emit_requested_path_summary(
        root,
        requested_paths=requested_paths,
        activation_payload=activation_payload,
        verbose=parsed.verbose,
    )
    if written_manifest is not None:
        emit_line(f'Skill activation manifest: {written_manifest}')
    emit_check_success(CHECK_TITLE)
    return 0
