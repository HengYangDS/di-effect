"""Package-impact summary link checks for release-doc deployment metadata.

Responsibility: parse package-impact summary blocks and validate package README links.
Usage: import from sibling release-doc modules or focused tests.
Boundary: in-document package-impact summary validation only; cross-document alignment lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.repo.package.metadata.deployment.release_docs.config import (
    PACKAGE_IMPACT_HEADING_RE,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.config import (
    PACKAGE_README_LINK_RE,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.discovery import (
    _is_versioned_release_notes_path,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.discovery import (
    _tracked_package_readme_targets,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.discovery import (
    _tracked_package_readme_targets_relative_to,
)
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING

# ============================================================================
# Public API
# ============================================================================


def extract_package_impact_blocks(text: str) -> tuple[str, ...]:
    """Return package-impact summary block payloads from one document."""
    blocks: list[str] = []
    collecting = False
    current: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if PACKAGE_IMPACT_HEADING_RE.match(line):
            if collecting:
                blocks.append('\n'.join(current))
                current = []
            collecting = True
            continue
        if collecting and re.match(r'^#{1,6}\s+', line):
            blocks.append('\n'.join(current))
            current = []
            collecting = False
        if collecting:
            current.append(raw_line)
    if collecting:
        blocks.append('\n'.join(current))
    return tuple(blocks)


def package_name_from_readme_target(target: str) -> str:
    """Return package directory name from one package README link target."""
    return Path(target).parts[-2]


def collect_package_impact_links(text: str) -> tuple[str, ...]:
    """Return package README targets referenced by package-impact blocks in first-seen order."""
    links: list[str] = []
    for block in extract_package_impact_blocks(text):
        for target in PACKAGE_README_LINK_RE.findall(block):
            if target in links:
                continue
            links.append(target)
    return tuple(links)


def collect_package_impact_summary_link_issues(root: Path, rel_path: str, text: str) -> list[str]:
    """Validate package-impact summary blocks contain tracked package README links."""
    if not _has_package_impact_summary_contract(rel_path):
        return []
    if PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING not in text:
        return []

    issues: list[str] = []
    blocks = extract_package_impact_blocks(text)
    if not blocks:
        return [f'{rel_path}: package impact summary section missing heading']

    tracked_targets = set(_tracked_targets_for_rel_path(root, rel_path))
    for index, block in enumerate(blocks, start=1):
        links = PACKAGE_README_LINK_RE.findall(block)
        if not links:
            issues.append(
                f'{rel_path}: package impact summary block {index} must link at least one package README'
            )
            continue
        for target in links:
            if target in tracked_targets:
                continue
            issues.append(
                f'{rel_path}: package impact summary block {index} links unknown package README {target!r}'
            )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _has_package_impact_summary_contract(rel_path: str) -> bool:
    return rel_path == PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH or _is_versioned_release_notes_path(
        rel_path
    )


def _tracked_targets_for_rel_path(root: Path, rel_path: str) -> tuple[str, ...]:
    if rel_path == PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH:
        return _tracked_package_readme_targets_relative_to(root, base=root)
    return _tracked_package_readme_targets(root)
