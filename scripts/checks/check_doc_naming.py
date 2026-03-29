#!/usr/bin/env python
"""Validate governed-doc naming conventions.

Rules:
- General docs: lowercase-kebab-case (for example `framework-overview.md`)
- Ordered docs: `NN-lowercase-kebab.md` in policy-listed series directories only
- ADR docs: `adr-NNN-lowercase-kebab.md`
- Governed-doc convention files come from the structured exception registry in
  `.config/tooling/repo/doc_naming.toml`
- Forbidden legacy form: `NN_UPPER_SNAKE.md`
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Set

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ADR_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_DOCS_CONVENTION_FILES
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_EXEMPT_DIRS
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_EXEMPT_FILES
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_FORBIDDEN_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_GENERAL_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_GOVERNED_ROOT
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
DOCS_CONVENTION_FILES = tuple(DOC_NAMING_DOCS_CONVENTION_FILES)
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
    root: str = typer.Option(DOC_NAMING_GOVERNED_ROOT, '--root', help='Root directory to scan.'),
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


def _live_convention_files(root: Path, *, repo: Path) -> set:
    """Return live convention filenames under the governed docs root."""
    names = set()
    for rel in _live_doc_rel_paths(root, repo=repo):
        names.add(rel.name)
    return names


def _live_doc_rel_paths(
    root: Path,
    *,
    repo: Path,
    include_exempt_dirs: bool = False,
) -> List[Path]:
    """Return governed doc paths relative to ``root``."""
    files = resolve_doc_paths(root, repo_root=repo)
    rel_paths: List[Path] = []
    for path in files:
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if 'archives' in rel.parts:
            continue
        if not include_exempt_dirs and EXEMPT_DIRS & set(rel.parts):
            continue
        if is_translation_backup(path):
            continue
        rel_paths.append(rel)
    return rel_paths


def _validate_convention_inventory(root: Path, *, repo: Path) -> List[str]:
    """Return policy drift errors for configured docs convention files."""
    live = _live_convention_files(root, repo=repo)
    return [
        'Configured docs convention filename not found under {0}: {1}'.format(
            root.as_posix(),
            name,
        )
        for name in DOCS_CONVENTION_FILES
        if name not in live
    ]


def _validate_ordered_dir_inventory(root: Path, *, repo: Path) -> List[str]:
    """Return policy drift errors for configured ordered dir segments."""
    live_dirs: Set[str] = set()
    for rel in _live_doc_rel_paths(root, repo=repo):
        if not ORDERED_RE.match(rel.name):
            continue
        live_dirs.update(rel.parts[:-1])
    return [
        'Configured ordered dir not found under {0}: {1}'.format(
            root.as_posix(),
            name,
        )
        for name in ORDERED_DIRS
        if name not in live_dirs
    ]


def _validate_exempt_dir_inventory(root: Path, *, repo: Path) -> List[str]:
    """Return policy drift errors for configured exempt dir segments."""
    live_dirs: Set[str] = set()
    for rel in _live_doc_rel_paths(root, repo=repo, include_exempt_dirs=True):
        live_dirs.update(rel.parts[:-1])
    return [
        'Configured exempt dir not found under {0}: {1}'.format(
            root.as_posix(),
            name,
        )
        for name in EXEMPT_DIRS
        if name not in live_dirs
    ]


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
        emit_check_error('Doc naming', reason='root not found: {0}'.format(root))
        return 2

    errors = _validate_convention_inventory(root, repo=repo)
    errors.extend(_validate_ordered_dir_inventory(root, repo=repo))
    errors.extend(_validate_exempt_dir_inventory(root, repo=repo))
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
        emit_check_failure_report(
            'Doc naming',
            issues=errors,
            hint='rename markdown files to governed kebab-case, ordered-series, or ADR naming patterns',
        )
        return 1

    emit_check_success('Doc naming')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
