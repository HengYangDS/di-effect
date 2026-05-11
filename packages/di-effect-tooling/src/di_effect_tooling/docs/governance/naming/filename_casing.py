"""Documentation filename-casing governance runtime.

Responsibility: validate repository Markdown filename casing against tracked policy exceptions.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: filename-casing validation plus report emission only; CLI parsing stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from pathlib import PurePosixPath
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.diagnostics.checks import visible_issue_messages
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.docs.governance.naming.defaults import DEFAULTS as DOC_NAMING_DEFAULTS
from di_effect_tooling.runtime.shape import path_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_CONVENTION_FILES = frozenset(DOC_NAMING_DEFAULTS.repo_convention_files)
_ROOT_ALLOWED_PATHS = frozenset(DOC_NAMING_DEFAULTS.root_allow_files)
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
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the filename-casing validation workflow."""
    root = Path(args.root).resolve()
    violations = _validate_policy_inventory(root)
    violations.extend(_check_filename_casing(root, paths=path_sequence(args.paths)))
    return emit_issue_check(
        'Filename casing',
        root,
        collect_issues=lambda _root: visible_issue_messages(violations),
        rows=(('Root', root.as_posix()),),
        hint='use lowercase Markdown filenames except for tracked convention and root-allowed exceptions',
        success_detail='all Markdown files use lowercase',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _check_filename_casing(
    root: Path = Path(),
    *,
    paths: Optional[Sequence[Path]] = None,
) -> List[str]:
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


def _markdown_rel_paths(
    root: Path,
    *,
    paths: Optional[Sequence[Path]] = None,
) -> List[PurePosixPath]:
    if paths:
        return _to_markdown_rel_paths(root, _expand_markdown_paths(root, paths))

    tracked = git_ls_files(root, ('.',), include_untracked=True, suffixes=('.md',))
    if tracked:
        rel_paths = _to_markdown_rel_paths(root, tracked)
        if rel_paths:
            return rel_paths

    return _to_markdown_rel_paths(root, sorted(root.rglob('*.md')))


def _validate_policy_inventory(root: Path) -> List[str]:
    rel_paths = _markdown_rel_paths(root)
    live_names = {rel.name for rel in rel_paths}
    live_names.update(entry.name for entry in root.iterdir() if entry.is_file())
    live_paths = {rel.as_posix() for rel in rel_paths}
    errors = [
        f'Configured repo convention filename not found under {root.as_posix()}: {name}'
        for name in sorted(_CONVENTION_FILES)
        if name not in live_names
    ]
    errors.extend(
        [
            f'Configured root-allowed Markdown path not found under {root.as_posix()}: {rel_path}'
            for rel_path in sorted(_ROOT_ALLOWED_PATHS)
            if rel_path not in live_paths
        ]
    )
    return errors


def _to_markdown_rel_paths(root: Path, candidates: Sequence[Path]) -> List[PurePosixPath]:
    rel_paths: List[PurePosixPath] = []
    seen = set()
    for markdown_path in candidates:
        try:
            rel_text = markdown_path.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel_text in seen:
            continue
        seen.add(rel_text)
        rel_paths.append(PurePosixPath(rel_text))
    return rel_paths


def _expand_markdown_paths(root: Path, paths: Sequence[Path]) -> List[Path]:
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
        for markdown_path in sorted(candidate.rglob('*.md')):
            if markdown_path in seen:
                continue
            seen.add(markdown_path)
            resolved.append(markdown_path)
    return resolved
