#!/usr/bin/env python
"""Check format selection rules for conditional formats.

Exit codes:
  0: ok
  1: violations found
  2: usage error
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.format.checks import collect_extension_violations_scoped
from di_effect_tooling.format.checks import collect_json_allowlist_violations_scoped
from di_effect_tooling.format.checks import collect_json_violations_scoped
from di_effect_tooling.format.exceptions import build_format_exception_report
from di_effect_tooling.format.policy import EXT_ALLOWLIST
from di_effect_tooling.format.policy import ROOT_ALLOWED_FILES
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Optional[List[str]] = None) -> Tuple[SimpleNamespace, int]:
    """Parse CLI arguments."""
    tokens = list(argv or [])
    args = SimpleNamespace(
        changed_only=False,
        base=None,
        head=None,
        warn_only=False,
    )
    if any(token in {'-h', '--help'} for token in tokens):
        emit_line(
            'Usage: python -m scripts.checks.check_format_selection '
            '[--changed-only] [--base REF] [--head REF] [--warn-only]'
        )
        emit_line('Check format selection policy.')
        return args, 0

    unsupported: List[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token == '--warn-only':
            args.warn_only = True
            index += 1
            continue
        if token in {'--base', '--head'}:
            if index + 1 >= len(tokens):
                emit_check_error(
                    'Format selection',
                    reason='missing value for option: {0}'.format(token),
                )
                return args, 2
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            else:
                args.head = value
            index += 2
            continue
        unsupported.append(token)
        index += 1

    if unsupported:
        emit_check_error(
            'Format selection',
            reason='unsupported option(s): {0}'.format(' '.join(sorted(set(unsupported)))),
        )
        return args, 2
    return args, 0


def _normalize_paths(paths: List[str]) -> List[str]:
    """Normalize path strings to repo-relative POSIX style."""
    normalized: List[str] = []
    seen = set()
    for raw in paths:
        rel = raw.replace('\\', '/').strip()
        if rel.startswith('./'):
            rel = rel[2:]
        if not rel or rel in seen:
            continue
        seen.add(rel)
        normalized.append(rel)
    return normalized


def _resolve_scope_paths(
    root: Path,
    *,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Tuple[Optional[List[str]], Optional[str]]:
    """Resolve scoped changed paths for checks."""
    if not changed_only:
        return None, None
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None, 'failed to resolve changed files for --changed-only scope'
    return _normalize_paths(changed), None


def _emit_allowed_prefixes() -> None:
    """Emit allowed prefixes."""
    for ext, prefixes in sorted(EXT_ALLOWLIST.items()):
        prefix_list = ', '.join(sorted(prefixes)) if prefixes else '(none)'
        emit_line(f'- {ext}: {prefix_list}')


def _emit_allowed_root_files() -> None:
    """Emit allowed root files."""
    for name in sorted(ROOT_ALLOWED_FILES):
        emit_line(f'- {name}')


def _emit_violations(
    violations: List[Tuple[str, str]],
    json_violations: List[Tuple[str, str]],
    json_allowlist_violations: List[str],
    exception_issues: List[str],
    *,
    warn_only: bool,
    changed_only: bool,
    scoped_paths: Optional[List[str]],
) -> int:
    """Emit violations."""
    if (
        not violations
        and not json_violations
        and not json_allowlist_violations
        and not exception_issues
    ):
        if changed_only:
            count = len(scoped_paths or [])
            emit_line(f'Format selection check passed (changed scope: {count} file(s)).')
        else:
            emit_line('Format selection check passed.')
        return 0

    heading = (
        'Format selection warnings (warning-only mode):'
        if warn_only
        else 'Format selection violations (use TOML/JSON or tool-bound locations):'
    )
    emit_line(heading)
    for rel, ext in sorted(violations):
        emit_line(f'- {rel} ({ext})')
    if json_violations:
        emit_line('')
        emit_line('JSON format violations (migrate to TOML):')
        for rel, reason in sorted(json_violations):
            emit_line(f'- {rel}: {reason}')
    if json_allowlist_violations:
        emit_line('')
        emit_line('JSON allowlist violations (move to TOML/YAML or approved location):')
        for rel in sorted(json_allowlist_violations):
            emit_line(f'- {rel}')
    if exception_issues:
        emit_line('')
        emit_line('Format exception registry violations:')
        for issue in sorted(exception_issues):
            emit_line(f'- {issue}')
    emit_line('')
    emit_line('Allowed prefixes by extension:')
    _emit_allowed_prefixes()
    emit_line('')
    emit_line('Allowed root files:')
    _emit_allowed_root_files()
    emit_line('')
    emit_line('See docs/guides/reference/format-selection-guide.md for policy.')
    if warn_only:
        emit_line('Warning-only mode enabled; policy gate did not fail.')
        return 0
    return 1


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    args, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code
    root = repo_root()
    scoped_paths, scope_error = _resolve_scope_paths(
        root,
        changed_only=args.changed_only,
        base=args.base,
        head=args.head,
    )
    if scope_error:
        emit_check_error('Format selection', reason=scope_error)
        return 2
    violations = collect_extension_violations_scoped(root, scoped_paths)
    json_violations = collect_json_violations_scoped(root, scoped_paths)
    json_allowlist_violations = collect_json_allowlist_violations_scoped(root, scoped_paths)
    registry_report = build_format_exception_report(root)
    exception_issues = [str(issue) for issue in registry_report.get('issues', [])]
    for entry in registry_report.get('expired', []):
        if not isinstance(entry, dict):
            continue
        exception_issues.append(
            'Expired format exception: {0} (owner={1}, expires_on={2})'.format(
                entry.get('path', '?'),
                entry.get('owner', '?'),
                entry.get('expires_on', '?'),
            )
        )
    return _emit_violations(
        violations,
        json_violations,
        json_allowlist_violations,
        exception_issues,
        warn_only=args.warn_only,
        changed_only=args.changed_only,
        scoped_paths=scoped_paths,
    )


if __name__ == '__main__':
    raise SystemExit(main())
