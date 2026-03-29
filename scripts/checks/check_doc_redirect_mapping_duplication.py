"""Prevent duplicate compatibility mapping sources from drifting from redirect SSOT."""

# ============================================================================
# Imports
# ============================================================================

import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.check_reporting import emit_check_usage
from di_effect_tooling.docs.control_plane import load_redirect_entries
from di_effect_tooling.docs.control_plane import resolve_redirect_target
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_redirect_mapping_policy import DOC_REDIRECT_MAPPING_REDIRECTS_PATH
from di_effect_tooling.repo.doc_redirect_mapping_policy import DOC_REDIRECT_MAPPING_SOURCES
from di_effect_tooling.repo.doc_redirect_mapping_policy import DocRedirectMappingSource
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ROOT = repo_root()
CompatibilityMappingSource = DocRedirectMappingSource
DEFAULT_REDIRECTS_PATH = DOC_REDIRECT_MAPPING_REDIRECTS_PATH
MAPPING_SOURCES: Tuple[CompatibilityMappingSource, ...] = DOC_REDIRECT_MAPPING_SOURCES

# ============================================================================
# CLI
# ============================================================================


def _parse_args(argv: Optional[Sequence[str]] = None) -> Tuple[SimpleNamespace, int]:
    """Parse CLI arguments."""
    tokens = list(argv or [])
    args = SimpleNamespace(
        changed_only=False,
        base=None,
        head=None,
        redirects=DEFAULT_REDIRECTS_PATH,
        paths=[],
    )
    if any(token in {'-h', '--help'} for token in tokens):
        emit_check_usage(
            'Doc redirect mapping duplication',
            usage=(
                'python -m scripts.checks.check_doc_redirect_mapping_duplication '
                '[--changed-only] [--base REF] [--head REF] [--redirects PATH] [PATH ...]'
            ),
            description=(
                'Check that explicit compatibility mapping tables do not duplicate or conflict '
                'with docs/_meta/redirects.toml.'
            ),
        )
        return args, 0

    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token in {'--base', '--head', '--redirects'}:
            if index + 1 >= len(tokens):
                emit_check_error(
                    'Doc redirect mapping duplication',
                    reason='missing value for option: {0}'.format(token),
                )
                return args, 2
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            elif token == '--head':
                args.head = value
            else:
                args.redirects = value
            index += 2
            continue
        if token.startswith('-'):
            emit_check_error(
                'Doc redirect mapping duplication',
                reason='unsupported option: {0}'.format(token),
            )
            return args, 2
        args.paths.append(token)
        index += 1
    return args, 0


# ============================================================================
# Public API
# ============================================================================


def _check_doc_redirect_mapping_duplication(
    root: Path,
    *,
    redirects_file: Path = Path(DEFAULT_REDIRECTS_PATH),
    mapping_sources: Sequence[CompatibilityMappingSource] = DOC_REDIRECT_MAPPING_SOURCES,
) -> List[str]:
    """Return duplicate/conflicting compatibility mapping issues."""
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


# ============================================================================
# Helpers
# ============================================================================


def _normalize_path(path: str) -> str:
    """Normalize one path to slash-separated repo-relative form."""
    rel = path.replace('\\', '/').strip()
    if rel.startswith('./'):
        return rel[2:]
    return rel


def _relevant_scope_paths(redirects_path: str) -> Tuple[str, ...]:
    """Return repo-relative files that affect this check."""
    return tuple(
        dict.fromkeys(
            [
                _normalize_path(redirects_path),
                *(_normalize_path(source.file_path) for source in MAPPING_SOURCES),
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
    """Resolve relevant changed files or explicit scope targets."""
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
    """Return the mapping sources that should be checked for one scope."""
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
    """Return duplication/conflict issues for one mapping source."""
    module = import_module(source.module)
    raw = getattr(module, source.attribute, None)
    if raw is None:
        return [f'{source.label}: missing attribute']
    if not isinstance(raw, tuple):
        return [f'{source.label}: expected tuple[(str, str), ...], got {type(raw).__name__}']

    issues: List[str] = []
    for index, entry in enumerate(raw):
        if not isinstance(entry, tuple) or len(entry) != 2:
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


def _run(args: SimpleNamespace) -> int:
    """Execute the duplication check."""
    scope_paths = _resolve_scope_paths(
        ROOT,
        changed_only=bool(args.changed_only),
        base=cast(Optional[str], args.base),
        head=cast(Optional[str], args.head),
        paths=tuple(cast(Sequence[str], args.paths)),
        redirects_path=cast(str, args.redirects),
    )
    if args.changed_only and scope_paths == ():
        emit_check_skip('Doc redirect mapping duplication', reason='no relevant files changed')
        return 0
    mapping_sources = _mapping_sources_for_scope(
        scope_paths,
        redirects_path=cast(str, args.redirects),
    )
    if (
        scope_paths is not None
        and not mapping_sources
        and _normalize_path(args.redirects) not in {_normalize_path(path) for path in scope_paths}
    ):
        emit_check_skip('Doc redirect mapping duplication', reason='no relevant files in scope')
        return 0
    issues = _check_doc_redirect_mapping_duplication(
        ROOT,
        redirects_file=Path(cast(str, args.redirects)),
        mapping_sources=mapping_sources,
    )
    if issues:
        emit_check_failure_report('Doc redirect mapping duplication', issues=issues)
        return 1
    emit_check_success(
        'Doc redirect mapping duplication',
        detail='no duplicated explicit mappings found',
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args, exit_code = _parse_args(argv)
    if exit_code != 0:
        return exit_code
    return _run(args)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
