"""Package-impact alignment checks for release-doc deployment metadata.

Responsibility: validate versioned release-notes package-impact summaries against changelog release sections.
Usage: import from release-doc issue composition or focused alignment tests.
Boundary: cross-document package-impact alignment only; package-impact link parsing lives in `summary`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package.metadata.deployment.release_docs.changelog import (
    extract_changelog_release_section,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.config import (
    RELEASE_TAG_LINE_RE,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.config import (
    VERSIONED_RELEASE_NOTES_LABEL,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.discovery import (
    _tracked_package_readme_targets,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.discovery import (
    _version_from_release_notes_path,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.discovery import (
    _versioned_release_notes_paths,
)
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING

from .summary import collect_package_impact_links
from .summary import package_name_from_readme_target

# ============================================================================
# Public API
# ============================================================================


def collect_package_impact_summary_alignment_issues(root: Path) -> List[str]:
    """Validate release-notes package-impact summaries align with changelog release sections."""
    changelog_rel_path = PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
    changelog_path = root / changelog_rel_path
    if not changelog_path.is_file():
        return []

    notes_paths = _versioned_release_notes_paths(root)
    if not notes_paths:
        return [
            f'docs/operations/release: missing versioned release notes file matching {VERSIONED_RELEASE_NOTES_LABEL}'
        ]

    changelog_text = read_text(changelog_path, encoding='utf-8')
    if PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING not in changelog_text:
        return []

    tracked_targets: Set[str] = set(_tracked_package_readme_targets(root))
    issues: List[str] = []
    for notes_rel_path in notes_paths:
        issues.extend(
            _check_release_notes_package_impact_alignment(
                root,
                changelog_rel_path=changelog_rel_path,
                changelog_text=changelog_text,
                tracked_targets=tracked_targets,
                notes_rel_path=notes_rel_path,
            )
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _extract_release_notes_version(text: str) -> Optional[str]:
    for line in text.splitlines():
        match = RELEASE_TAG_LINE_RE.match(line.strip())
        if match:
            return match.group(1)
    return None


def _resolve_release_notes_alignment_version(
    notes_rel_path: str,
    notes_text: str,
) -> Tuple[Optional[str], Optional[str]]:
    filename_version = _version_from_release_notes_path(notes_rel_path)
    if filename_version is None:
        return None, None

    version = _extract_release_notes_version(notes_text)
    if version is None:
        return None, (
            f'{notes_rel_path}: unable to resolve release version for package impact summary alignment'
        )
    if version != filename_version:
        return (
            None,
            f'{notes_rel_path}: file name version {filename_version} does not match declared Git Tag v{version}',
        )
    return version, None


def _package_impact_mismatch_issue(
    *,
    notes_rel_path: str,
    changelog_rel_path: str,
    version: str,
    changelog_links: Tuple[str, ...],
    notes_links: Tuple[str, ...],
) -> Optional[str]:
    changelog_set = set(changelog_links)
    notes_set = set(notes_links)
    if changelog_set == notes_set and changelog_links == notes_links:
        return None

    missing = sorted(package_name_from_readme_target(item) for item in changelog_set - notes_set)
    extra = sorted(package_name_from_readme_target(item) for item in notes_set - changelog_set)
    details: List[str] = []
    if missing:
        details.append('missing {}'.format(', '.join(missing)))
    if extra:
        details.append('extra {}'.format(', '.join(extra)))
    if details:
        return '{}: package impact summary package set does not match {} [{}] ({})'.format(
            notes_rel_path,
            changelog_rel_path,
            version,
            '; '.join(details),
        )

    expected = ', '.join(package_name_from_readme_target(item) for item in changelog_links)
    found = ', '.join(package_name_from_readme_target(item) for item in notes_links)
    return (
        f'{notes_rel_path}: package impact summary package order does not match {changelog_rel_path} [{version}] '
        f'(expected {expected}; found {found})'
    )


def _check_release_notes_package_impact_alignment(
    root: Path,
    *,
    changelog_rel_path: str,
    changelog_text: str,
    tracked_targets: Set[str],
    notes_rel_path: str,
) -> List[str]:
    notes_text = read_text(root / notes_rel_path, encoding='utf-8')
    if PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING not in notes_text:
        return []

    version, version_issue = _resolve_release_notes_alignment_version(notes_rel_path, notes_text)
    if version_issue is not None:
        return [version_issue]
    if version is None:
        return []

    changelog_section = extract_changelog_release_section(changelog_text, version)
    if changelog_section is None:
        return [
            f'{notes_rel_path}: {changelog_rel_path} is missing release section for package impact summary alignment [{version}]'
        ]

    changelog_links = collect_package_impact_links(changelog_section)
    notes_links = collect_package_impact_links(notes_text)
    if not set(changelog_links).issubset(tracked_targets):
        return []
    if not set(notes_links).issubset(tracked_targets):
        return []

    mismatch = _package_impact_mismatch_issue(
        notes_rel_path=notes_rel_path,
        changelog_rel_path=changelog_rel_path,
        version=version,
        changelog_links=changelog_links,
        notes_links=notes_links,
    )
    return [] if mismatch is None else [mismatch]
