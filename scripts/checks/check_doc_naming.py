#!/usr/bin/env python
"""Validate SSOT doc naming conventions.

Rules:
- Non-ADR docs use a single numeric prefix: NN_TITLE.md.
- No duplicate numeric prefixes inside NN_* folders (e.g., 04_CONNECTORS/04_01_*).
- README.md, NOTICE.md, REGISTRY.md are exempt.
- ADRs follow ADR-###-TITLE.md (plus ADR_* index/template files).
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
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ADR_ALLOW_FILES
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ADR_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_DOUBLE_PREFIX_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_NAME_PATTERN
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ROOT_ALLOW_FILES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


NAME_RE = re.compile(DOC_NAMING_NAME_PATTERN)
ADR_RE = re.compile(DOC_NAMING_ADR_PATTERN)
DOUBLE_PREFIX_RE = re.compile(DOC_NAMING_DOUBLE_PREFIX_PATTERN)

ALLOW_ROOT = set(DOC_NAMING_ROOT_ALLOW_FILES)
ALLOW_ADR = set(DOC_NAMING_ADR_ALLOW_FILES)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate SSOT doc naming conventions.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('docs/ssot', '--root', help='Root directory to scan.'),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate SSOT naming conventions for markdown files.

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


def _should_skip(path: Path, root: Path) -> bool:
    """Return True when naming rules should be skipped."""
    rel = path.relative_to(root).as_posix()
    if rel.startswith('adr/'):
        return path.name in ALLOW_ADR or ADR_RE.match(path.name) is not None
    return path.name in ALLOW_ROOT or path.name == 'README.md'


def _validate_naming(path: Path, root: Path) -> List[str]:
    """Return naming errors for a path relative to root."""
    errors: List[str] = []
    if _should_skip(path, root):
        return errors

    if not NAME_RE.match(path.name):
        errors.append(f'Invalid file name: {path.relative_to(root).as_posix()}')
        return errors

    if DOUBLE_PREFIX_RE.match(path.name):
        errors.append(f'Double numeric prefix: {path.relative_to(root).as_posix()}')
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
