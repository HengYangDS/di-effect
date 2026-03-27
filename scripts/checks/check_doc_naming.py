#!/usr/bin/env python
"""Validate doc naming conventions.

Rules (lowercase-kebab-case):
- General files: lowercase-kebab-case (e.g. framework-overview.md)
- Ordered files: NN-lowercase-kebab (e.g. 01-executive-intent.md)
  Only allowed in specific directories (dec/, blueprint/, etc.)
- ADRs: ADR-NNN-TITLE.md (industry standard, uppercase allowed)
- README.md and REGISTRY.md: exempt everywhere
- Forbidden: NN_UPPER_SNAKE.md (old style)
"""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ADR_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_EXEMPT_DIRS
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_EXEMPT_FILES
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_FORBIDDEN_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_GENERAL_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ORDERED_DIRS
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ORDERED_PATTERN
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

GENERAL_RE = re.compile(DOC_NAMING_GENERAL_PATTERN)
ORDERED_RE = re.compile(DOC_NAMING_ORDERED_PATTERN)
ADR_RE = re.compile(DOC_NAMING_ADR_PATTERN)
FORBIDDEN_RE = re.compile(DOC_NAMING_FORBIDDEN_PATTERN)

EXEMPT = set(DOC_NAMING_EXEMPT_FILES)
ORDERED_DIRS = set(DOC_NAMING_ORDERED_DIRS)
EXEMPT_DIRS = set(DOC_NAMING_EXEMPT_DIRS)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate doc naming conventions.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('docs', '--root', help='Root directory to scan.'),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate naming conventions for markdown files.

    Args:
        ctx: Typer context.
        root: Root directory to scan.
        paths: Optional markdown file or directory paths.
        config_path: Optional config path override.
        config_section: Optional config section override.
        log_json: Whether to emit JSON logs.

    Returns:
        Exit code.
    """
    args = SimpleNamespace(root=root, paths=paths)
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


def _is_in_ordered_dir(path: Path) -> bool:
    """Return True if path is inside a directory that allows NN- prefix."""
    return bool(ORDERED_DIRS & set(path.parts))


def _is_in_adr_dir(path: Path, root: Path) -> bool:
    """Return True if path is inside the adr/ directory."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    return len(rel.parts) > 0 and rel.parts[0] == 'adr'


def _validate_naming(path: Path, root: Path) -> List[str]:
    """Return naming errors for a path relative to root."""
    errors: List[str] = []
    name = path.name
    rel = path.relative_to(root).as_posix()

    # Exempt files
    if name in EXEMPT:
        return errors

    # Check forbidden pattern first (old NN_UPPER style)
    if FORBIDDEN_RE.match(name):
        errors.append(f'Forbidden old-style name: {rel}')
        return errors

    # ADR files: ADR-NNN-TITLE.md
    if _is_in_adr_dir(path, root) and ADR_RE.match(name):
        return errors

    # Ordered files: NN-kebab.md — only in allowed dirs
    if ORDERED_RE.match(name):
        if _is_in_ordered_dir(path):
            return errors
        errors.append(f'Ordered prefix (NN-) not allowed here: {rel}')
        return errors

    # General files: lowercase-kebab.md
    if GENERAL_RE.match(name):
        return errors

    # ADR helper files in adr/ (e.g. appendix.md)
    if _is_in_adr_dir(path, root) and name == name.lower():
        return errors

    errors.append(f'Invalid file name (expected lowercase-kebab): {rel}')
    return errors


def _run(args) -> int:
    """Run."""
    repo = repo_root()
    root = Path(args.root)
    if not root.is_absolute():
        root = (repo / root).resolve()
    if not root.exists():
        emit_line(f'Root not found: {root}', file=sys.stderr)
        return 2

    errors: List[str] = []
    if args.paths:
        candidates = resolve_doc_paths(root, paths=args.paths, repo_root=repo)
    else:
        candidates = resolve_doc_paths(root, repo_root=repo)
    for path in candidates:
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if 'archives' in rel.parts:
            continue
        if EXEMPT_DIRS & set(rel.parts):
            continue
        if is_translation_backup(path):
            continue
        errors.extend(_validate_naming(path, root))

    if errors:
        emit_line('Doc naming validation errors:')
        for error in errors:
            emit_line(f'- {error}')
        return 1

    emit_line('Doc naming validation passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
