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
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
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
# CLI
# ============================================================================

app = typer.Typer(help='Check format selection policy.', add_completion=False)

CHANGED_ONLY_OPT = typer.Option(False, '--changed-only', help='Check only changed files.')
BASE_OPT = typer.Option(None, '--base', help='Git base ref for changed-only scans.')
HEAD_OPT = typer.Option(None, '--head', help='Git head ref for changed-only scans.')


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = CHANGED_ONLY_OPT,
    base: Optional[str] = BASE_OPT,
    head: Optional[str] = HEAD_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the format-selection policy check."""
    args = SimpleNamespace(
        changed_only=changed_only,
        base=base,
        head=head,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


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
    changed_only: bool,
    scoped_paths: Optional[List[str]],
) -> int:
    """Emit format-selection violations."""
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

    emit_line('Format selection violations (use TOML/JSON or tool-bound locations):')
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
    return 1


def _run(args: SimpleNamespace) -> int:
    """Execute the format-selection policy check."""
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
        changed_only=bool(args.changed_only),
        scoped_paths=scoped_paths,
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
