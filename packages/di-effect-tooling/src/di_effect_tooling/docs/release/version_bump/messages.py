"""User-facing message helpers for release documentation version bumps.

Responsibility: render planned or applied version-bump messages and release-flow follow-up guidance.
Usage: import from the bump CLI only.
Boundary: message construction only; planning and file mutation live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package.metadata.deployment.release_docs.changelog import (
    extract_changelog_release_section,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

from .config import CHANGELOG_REL_PATH
from .config import RELEASE_NOTES_FILENAME
from .models import _PackageUpdate
from .models import _VersionEdit

# ============================================================================
# Public API
# ============================================================================


def render_edit(edit: _VersionEdit, *, root: Path, prefix: str) -> str:
    """Render one planned or applied edit line."""
    return f'{prefix}{format_path(edit.path, root)}: {edit.old_version} -> {edit.new_version}'


def render_package_update_messages(
    update: _PackageUpdate,
    *,
    root: Path,
    prefix: str,
) -> List[str]:
    """Return one package update as ordered user-facing messages."""
    messages: List[str] = []
    if update.old_version != update.new_version:
        messages.append(
            render_edit(
                _VersionEdit(
                    path=update.package.pyproject_path,
                    old_version=update.old_version,
                    new_version=update.new_version,
                ),
                root=root,
                prefix=prefix,
            )
        )
    if update.dependency_floor_updates:
        messages.append(_render_dependency_alignment(update, root=root, prefix=prefix))
    if update.requirements_content is not None:
        messages.append(
            f'{prefix}{format_path(update.package.directory / "requirements.txt", root)}: '
            'regenerated from project.dependencies'
        )
    return messages


def collect_follow_up_messages(root: Path, *, version: str) -> Tuple[str, ...]:
    """Return post-bump follow-up messages for the next release flow step."""
    release_notes_rel_path = CHANGELOG_REL_PATH.parent / RELEASE_NOTES_FILENAME.format(
        version=version
    )
    messages: List[str] = []
    if (root / release_notes_rel_path).is_file():
        messages.append(
            f'Notice: {release_notes_rel_path.as_posix()} already exists; rerun prepare with --force or --no-scaffold if needed.'
        )

    if _changelog_has_release_section(root, version=version):
        messages.append(
            'Next: run {}.'.format(build_command_plane_tool_text('docs.release.prepare', version))
        )
        return tuple(messages)

    messages.append(
        f'Next: add {CHANGELOG_REL_PATH.as_posix()} release section for {version}, then run '
        f'{build_command_plane_tool_text("docs.release.prepare", version)}.'
    )
    return tuple(messages)


# ============================================================================
# Private Helpers
# ============================================================================


def _render_dependency_alignment(
    update: _PackageUpdate,
    *,
    root: Path,
    prefix: str,
) -> str:
    noun = 'floor' if update.dependency_floor_updates == 1 else 'floors'
    return f'{prefix}{format_path(update.package.pyproject_path, root)}: aligned {update.dependency_floor_updates} internal dependency {noun} to >={update.new_version}'


def _changelog_has_release_section(root: Path, *, version: str) -> bool:
    changelog_path = root / CHANGELOG_REL_PATH
    if not changelog_path.is_file():
        return False
    changelog_text = read_text(changelog_path, encoding='utf-8')
    return extract_changelog_release_section(changelog_text, version) is not None
