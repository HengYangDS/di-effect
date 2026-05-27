"""Release-doc contract constants for package deployment metadata.

Responsibility: define canonical release-doc vocabulary, regexes, and target-path rules.
Usage: import from sibling release-doc support modules only.
Boundary: constant declarations only; no file access, scanning, or import-time state.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_HUB_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING

# ============================================================================
# Types and Constants
# ============================================================================

RELEASE_DOCS_ROOT = Path('docs') / 'operations' / 'release'
VERSIONED_RELEASE_NOTES_GLOB = 'release-notes-v*.md'
VERSIONED_RELEASE_NOTES_LABEL = 'release-notes-v<semver>.md'
VERSIONED_RELEASE_NOTES_PATH_RE = re.compile(
    r'^docs/operations/release/release-notes-v(?P<version>\d+\.\d+\.\d+)\.md$'
)
RELEASE_HUB_CURRENT_EXAMPLE_RE = re.compile(
    r'\[release-notes-v(?P<version>\d+\.\d+\.\d+)\.md\]\(release-notes-v(?P=version)\.md\)'
)
TARGET_PATHS = (
    'docs/guides/reference/runbook-registry.md',
    'docs/guides/reference/package-metadata-policy.md',
    PACKAGE_RELEASE_HISTORY_HUB_PATH,
    PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH,
    'docs/operations/release/gitlab-release-guide.md',
)
PACKAGE_IMPACT_HEADING_RE = re.compile(
    rf'^#{{2,6}}\s+{re.escape(PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING)}\s*$',
    re.IGNORECASE,
)
PACKAGE_README_LINK_RE = re.compile(
    r'\[[^\]]+\]\(((?:\.\./\.\./\.\./)?packages/[^)\s]+/README\.md)\)'
)
RELEASE_TAG_LINE_RE = re.compile(r'^-\s+\*\*Git Tag\*\*:\s+v?(\d+\.\d+\.\d+)\s*$')
CHANGELOG_RELEASE_HEADING_RE = re.compile(r'^##\s+\[(\d+\.\d+\.\d+)\](?:\s+-.*)?\s*$')
