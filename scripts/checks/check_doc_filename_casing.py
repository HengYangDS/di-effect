"""Check that all Markdown filenames use lowercase.

Convention filenames (README, CHANGELOG, LICENSE, CONTRIBUTING, REGISTRY, SKILL) and
platform-required paths (.gitlab/) are exempt.

Usage:
    python -m scripts.checks.check_doc_filename_casing
    python -m scripts.checks.check_doc_filename_casing --root .
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from pathlib import PurePosixPath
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
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Types and Constants
# ============================================================================

_CONVENTION_STEMS = frozenset(
    {'README', 'CHANGELOG', 'LICENSE', 'CONTRIBUTING', 'REGISTRY', 'SKILL'}
)

_ROOT_ALLOWED_PATHS = frozenset({'AGENTS.md'})

_SKIP_DIRS = frozenset(
    {
        '.git',
        '.tox',
        'var',
        '__pycache__',
        '.idea',
        'node_modules',
    }
)

_PLATFORM_PREFIXES = ('.gitlab',)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check that Markdown filenames use lowercase.', add_completion=False)

ROOT_OPTION = typer.Option(
    '.',
    '--root',
    help='Repository root directory',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = ROOT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the filename casing check."""
    args = SimpleNamespace(root=root)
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
# Public API
# ============================================================================


def _check_filename_casing(root: Path = Path('.')) -> List[str]:
    """Return list of violation messages (empty == pass)."""
    violations: List[str] = []
    for rel in _markdown_rel_paths(root):
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        rel_text = rel.as_posix()
        if rel_text in _ROOT_ALLOWED_PATHS:
            continue
        if any(
            rel_text == prefix or rel_text.startswith(f'{prefix}/') for prefix in _PLATFORM_PREFIXES
        ):
            continue
        stem = rel.stem
        if stem in _CONVENTION_STEMS:
            continue
        if rel.name != rel.name.lower():
            violations.append(rel_text)
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the filename casing check."""
    violations = _check_filename_casing(Path(args.root))
    if violations:
        emit_line(f'Filename casing: {len(violations)} violations')
        for v in violations[:20]:
            emit_line(f'  {v}')
        if len(violations) > 20:
            emit_line(f'  ... and {len(violations) - 20} more')
        return 1

    emit_line('Filename casing: all Markdown files use lowercase.')
    return 0


def _markdown_rel_paths(root: Path) -> List[PurePosixPath]:
    """Return markdown relative paths from both the filesystem and git index."""
    rel_paths: List[PurePosixPath] = []
    seen = set()
    tracked = git_ls_files(root, ('.',), include_untracked=True, suffixes=('.md',))
    candidates = tracked if tracked is not None else sorted(root.rglob('*.md'))

    for md in candidates:
        rel_text = md.relative_to(root).as_posix()
        if rel_text in seen:
            continue
        seen.add(rel_text)
        rel_paths.append(PurePosixPath(rel_text))
    return rel_paths


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
