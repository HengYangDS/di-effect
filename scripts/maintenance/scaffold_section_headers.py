"""Scaffold section-header blocks for changed or selected non-Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_CONFIG_PATH
from di_effect_tooling.repo.root import repo_root
from scripts.checks import check_section_governance

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_MARKDOWN_SUFFIXES = ('.md', '.markdown', '.mdx')
_DIFF_BASE_FALLBACK = (
    'origin/main',
    'origin/master',
    'main',
    'master',
    'HEAD~1',
    'HEAD',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Scaffold section headers for non-Markdown files.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='File paths to scaffold section headers for.',
)
CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Scaffold only changed non-Markdown files.',
)
BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Base git ref for --changed-only (defaults to resolved upstream).',
)
HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Head git ref for --changed-only.',
)
CHECK_ONLY_OPTION = typer.Option(
    False,
    '--check-only',
    help='Check candidates without writing file changes.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    check_only: bool = CHECK_ONLY_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Scaffold section headers for selected file set."""
    args = SimpleNamespace(
        paths=paths,
        changed_only=changed_only,
        base=base,
        head=head,
        check_only=check_only,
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


def _normalize_input_paths(root: Path, paths: Iterable[Path]) -> List[str]:
    """Normalize candidate paths to repo-relative POSIX strings."""
    normalized: List[str] = []
    seen = set()
    for raw in paths:
        candidate = Path(str(raw))
        if not candidate.is_absolute():
            candidate = root / candidate
        resolved = candidate.resolve()
        if not resolved.exists() or not resolved.is_file():
            continue
        try:
            rel = resolved.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel in seen:
            continue
        seen.add(rel)
        normalized.append(rel)
    return normalized


def _resolve_changed_paths(root: Path, *, base: Optional[str], head: Optional[str]) -> List[str]:
    """Resolve changed files for changed-only mode."""
    clean_base = (base or '').strip() or None
    clean_head = (head or '').strip() or None
    if clean_base is None and clean_head is None:
        changed = git_changed_files(root, base=None, head=None)
        return [] if changed is None else changed
    resolved_base = resolve_diff_base(
        root,
        clean_base,
        use_upstream=True,
        fallback=_DIFF_BASE_FALLBACK,
    )
    changed = git_changed_files(root, base=resolved_base, head=clean_head)
    return [] if changed is None else changed


def _filter_non_markdown(paths: Iterable[str]) -> List[str]:
    """Filter out Markdown candidates from path list."""
    filtered: List[str] = []
    seen = set()
    for item in paths:
        token = item.replace('\\', '/').lstrip('./').strip()
        if not token:
            continue
        suffix = Path(token).suffix.lower()
        if suffix in _MARKDOWN_SUFFIXES:
            continue
        if token in seen:
            continue
        seen.add(token)
        filtered.append(token)
    return filtered


def _section_governance_config(root: Path) -> str:
    """Resolve section-governance config path for delegation."""
    candidate = Path(SECTION_GOVERNANCE_CONFIG_PATH)
    if candidate.is_absolute():
        return candidate.as_posix()
    return (root / candidate).as_posix()


def _run(args: SimpleNamespace) -> int:
    """Execute section-header scaffolding workflow."""
    root = repo_root()
    if args.paths and args.changed_only:
        emit_line('--changed-only cannot be combined with explicit paths.', file=sys.stderr)
        return 2
    if not args.paths and not args.changed_only:
        emit_line('Provide file paths or --changed-only.', file=sys.stderr)
        return 2

    candidates: List[str]
    if args.changed_only:
        candidates = _filter_non_markdown(
            _resolve_changed_paths(root, base=args.base, head=args.head)
        )
    else:
        candidates = _filter_non_markdown(_normalize_input_paths(root, args.paths))
    if not candidates:
        emit_line('No non-Markdown files selected for section-header scaffolding.')
        return 0

    delegated = [
        '--check' if args.check_only else '--fix',
        '--init-missing-sections',
        '--config',
        _section_governance_config(root),
        *candidates,
    ]
    emit_line('Delegating to section governance for {0} file(s).'.format(len(candidates)))
    return check_section_governance.main(delegated)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
