"""Check repo Markdown filename casing against the tracked naming policy.

Repo-wide convention files stay uppercase only when listed in the structured
exception registry in `.config/tooling/repo/doc_naming.toml`. Platform-required
paths under `.gitlab/` are exempt.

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
from typing import Sequence

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_REPO_CONVENTION_FILES
from di_effect_tooling.repo.doc_naming_policy import DOC_NAMING_ROOT_ALLOW_FILES

# ============================================================================
# Types and Constants
# ============================================================================

_CONVENTION_FILES = frozenset(DOC_NAMING_REPO_CONVENTION_FILES)

_ROOT_ALLOWED_PATHS = frozenset(DOC_NAMING_ROOT_ALLOW_FILES)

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

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = ROOT_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the filename casing check."""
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
# Public API
# ============================================================================


def _check_filename_casing(
    root: Path = Path('.'),
    *,
    paths: Optional[Sequence[Path]] = None,
) -> List[str]:
    """Return list of violation messages (empty == pass)."""
    violations: List[str] = []
    for rel in _markdown_rel_paths(root, paths=paths):
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        rel_text = rel.as_posix()
        if rel_text in _ROOT_ALLOWED_PATHS:
            continue
        if any(
            rel_text == prefix or rel_text.startswith(f'{prefix}/') for prefix in _PLATFORM_PREFIXES
        ):
            continue
        if rel.name in _CONVENTION_FILES:
            continue
        if rel.name != rel.name.lower():
            violations.append(rel_text)
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _render_violation_bullets(violations: Sequence[str], *, limit: int = 20) -> List[str]:
    """Return capped violation bullets with overflow summary when needed."""
    bullets = list(violations[:limit])
    if len(violations) > limit:
        bullets.append('... and {0} more'.format(len(violations) - limit))
    return bullets


def _run(args: SimpleNamespace) -> int:
    """Execute the filename casing check."""
    root = Path(args.root).resolve()
    violations = _validate_policy_inventory(root)
    violations.extend(_check_filename_casing(root, paths=getattr(args, 'paths', None)))
    if violations:
        emit_check_failure_report(
            'Filename casing',
            rows=[('Root', root.as_posix())],
            issues=_render_violation_bullets(violations),
            hint='use lowercase Markdown filenames except for tracked convention and root-allowed exceptions',
        )
        return 1

    emit_check_success('Filename casing', detail='all Markdown files use lowercase')
    return 0


def _markdown_rel_paths(
    root: Path, *, paths: Optional[Sequence[Path]] = None
) -> List[PurePosixPath]:
    """Return markdown relative paths from both the filesystem and git index."""
    if paths:
        return _to_markdown_rel_paths(root, _expand_markdown_paths(root, paths))

    tracked = git_ls_files(root, ('.',), include_untracked=True, suffixes=('.md',))
    if tracked:
        rel_paths = _to_markdown_rel_paths(root, tracked)
        if rel_paths:
            return rel_paths

    # Ignored or non-repo roots can produce an empty git scope even when files exist on disk.
    return _to_markdown_rel_paths(root, sorted(root.rglob('*.md')))


def _validate_policy_inventory(root: Path) -> List[str]:
    """Return policy drift errors for configured casing exceptions."""
    rel_paths = _markdown_rel_paths(root)
    live_names = {rel.name for rel in rel_paths}
    live_names.update(entry.name for entry in root.iterdir() if entry.is_file())
    live_paths = {rel.as_posix() for rel in rel_paths}
    errors = [
        'Configured repo convention filename not found under {0}: {1}'.format(
            root.as_posix(),
            name,
        )
        for name in sorted(_CONVENTION_FILES)
        if name not in live_names
    ]
    errors.extend(
        [
            'Configured root-allowed Markdown path not found under {0}: {1}'.format(
                root.as_posix(),
                rel_path,
            )
            for rel_path in sorted(_ROOT_ALLOWED_PATHS)
            if rel_path not in live_paths
        ]
    )
    return errors


def _to_markdown_rel_paths(root: Path, candidates: Sequence[Path]) -> List[PurePosixPath]:
    """Normalize candidate paths to unique repo-relative markdown paths."""
    rel_paths: List[PurePosixPath] = []
    seen = set()
    for md in candidates:
        try:
            rel_text = md.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel_text in seen:
            continue
        seen.add(rel_text)
        rel_paths.append(PurePosixPath(rel_text))
    return rel_paths


def _expand_markdown_paths(root: Path, paths: Sequence[Path]) -> List[Path]:
    """Resolve explicit markdown file or directory inputs under ``root``."""
    resolved: List[Path] = []
    seen = set()
    for raw in paths:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = (root / candidate).resolve()
        if candidate.is_file():
            if candidate.suffix.lower() != '.md':
                continue
            if candidate not in seen:
                seen.add(candidate)
                resolved.append(candidate)
            continue
        if not candidate.is_dir():
            continue
        for md in sorted(candidate.rglob('*.md')):
            if md in seen:
                continue
            seen.add(md)
            resolved.append(md)
    return resolved


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
