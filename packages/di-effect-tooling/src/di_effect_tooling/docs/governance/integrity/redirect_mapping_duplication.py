"""Documentation redirect-mapping governance runtime.

Responsibility: detect explicit redirect-mapping duplication or conflict against canonical redirect SSOT.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: redirect-mapping validation plus report emission only; CLI parsing stays in the family command surface.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.docs.docos.control_plane import load_redirect_entries
from di_effect_tooling.docs.docos.control_plane import resolve_redirect_target
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.repo.docs.governance.redirect_mapping import (
    DOC_REDIRECT_MAPPING_REDIRECTS_PATH,
)
from di_effect_tooling.repo.docs.governance.redirect_mapping import DOC_REDIRECT_MAPPING_SOURCES
from di_effect_tooling.repo.docs.governance.redirect_mapping import DocRedirectMappingSource
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

CompatibilityMappingSource = DocRedirectMappingSource
DEFAULT_REDIRECTS_PATH = DOC_REDIRECT_MAPPING_REDIRECTS_PATH
_MAPPING_ROW_WIDTH = 2

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the redirect-mapping duplication workflow."""
    root = repo_root()
    paths = tuple(string_sequence(args.paths))
    scope_paths = _resolve_scope_paths(
        root,
        changed_only=bool(args.changed_only),
        base=getattr(args, 'base', None),
        head=getattr(args, 'head', None),
        paths=paths,
        redirects_path=str(args.redirects),
    )
    if args.changed_only and scope_paths == ():
        emit_check_skip('Doc redirect mapping duplication', reason='no relevant files changed')
        return 0
    mapping_sources = _mapping_sources_for_scope(
        scope_paths,
        redirects_path=str(args.redirects),
    )
    if (
        scope_paths is not None
        and not mapping_sources
        and _normalize_path(str(args.redirects))
        not in {_normalize_path(path) for path in scope_paths}
    ):
        emit_check_skip('Doc redirect mapping duplication', reason='no relevant files in scope')
        return 0
    issues = _check_redirect_mapping_duplication(
        root,
        redirects_file=Path(str(args.redirects)),
        mapping_sources=mapping_sources,
    )
    return emit_issue_check(
        'Doc redirect mapping duplication',
        root,
        collect_issues=lambda _root: issues,
        success_detail='no duplicated explicit mappings found',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _check_redirect_mapping_duplication(
    root: Path,
    *,
    redirects_file: Path = Path(DEFAULT_REDIRECTS_PATH),
    mapping_sources: Sequence[CompatibilityMappingSource] = DOC_REDIRECT_MAPPING_SOURCES,
) -> List[str]:
    redirects_path = root / redirects_file
    if not redirects_path.is_file():
        return [f'Redirects file not found: {redirects_file.as_posix()}']

    redirect_entries = load_redirect_entries(redirects_path)
    issues: List[str] = []
    for source in mapping_sources:
        issues.extend(
            _check_mapping_source_against_redirects(
                redirect_entries,
                source=source,
            )
        )
    return issues


def _normalize_path(path: str) -> str:
    rel = path.replace('\\', '/').strip()
    if rel.startswith('./'):
        return rel[2:]
    return rel


def _relevant_scope_paths(redirects_path: str) -> Tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            [
                _normalize_path(redirects_path),
                *(_normalize_path(source.file_path) for source in DOC_REDIRECT_MAPPING_SOURCES),
            ]
        )
    )


def _resolve_scope_paths(
    root: Path,
    *,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    paths: Sequence[str],
    redirects_path: str,
) -> Optional[Tuple[str, ...]]:
    relevant = set(_relevant_scope_paths(redirects_path))
    if paths:
        return tuple(
            sorted({_normalize_path(path) for path in paths if _normalize_path(path) in relevant})
        )
    if not changed_only:
        return None
    base_ref = resolve_diff_base(root, base)
    changed = git_changed_files(root, base_ref, head)
    if changed is None:
        emit_check_notice(
            'Doc redirect mapping duplication',
            notice='unable to resolve git diff; falling back to full scan',
        )
        return None
    return tuple(
        sorted({rel for rel in (_normalize_path(path) for path in changed) if rel in relevant})
    )


def _mapping_sources_for_scope(
    scope_paths: Optional[Sequence[str]],
    *,
    redirects_path: str,
    mapping_sources: Sequence[CompatibilityMappingSource] = DOC_REDIRECT_MAPPING_SOURCES,
) -> Tuple[CompatibilityMappingSource, ...]:
    if scope_paths is None:
        return tuple(mapping_sources)
    normalized = {_normalize_path(path) for path in scope_paths}
    if _normalize_path(redirects_path) in normalized:
        return tuple(mapping_sources)
    return tuple(
        source for source in mapping_sources if _normalize_path(source.file_path) in normalized
    )


def _check_mapping_source_against_redirects(
    redirect_entries: Sequence[dict],
    *,
    source: CompatibilityMappingSource,
) -> List[str]:
    module = import_module(source.module)
    raw = getattr(module, source.attribute, None)
    if raw is None:
        return [f'{source.label}: missing attribute']
    if not isinstance(raw, tuple):
        return [f'{source.label}: expected tuple[(str, str), ...], got {type(raw).__name__}']

    issues: List[str] = []
    for index, entry in enumerate(raw):
        if not isinstance(entry, tuple) or len(entry) != _MAPPING_ROW_WIDTH:
            issues.append(f'{source.label}: invalid mapping row at index {index}')
            continue
        old_rel, actual_rel = entry
        if not isinstance(old_rel, str) or not isinstance(actual_rel, str):
            issues.append(f'{source.label}: mapping row {index} must be (str, str)')
            continue
        normalized_old = _normalize_path(old_rel)
        normalized_actual = _normalize_path(actual_rel)
        if not normalized_old.startswith('docs/') or not normalized_old.endswith('.md'):
            continue
        redirected = resolve_redirect_target(normalized_old[len('docs/') :], redirect_entries)
        if redirected == normalized_old[len('docs/') :] or not redirected.endswith('.md'):
            continue
        redirected_full = f'docs/{redirected}'
        if redirected_full == normalized_actual:
            issues.append(
                f'{source.label}: explicit mapping duplicates redirect SSOT: '
                f'{normalized_old} -> {normalized_actual}'
            )
        else:
            issues.append(
                f'{source.label}: explicit mapping conflicts with redirect SSOT for '
                f'{normalized_old}: redirect={redirected_full}, explicit={normalized_actual}'
            )
    return issues
