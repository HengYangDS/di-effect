"""Version-bump configuration for release documentation workflows.

Responsibility: define canonical paths, regexes, and accepted bump levels for tracked release
version updates.
Usage: import from sibling version-bump modules only.
Boundary: constant declarations only; no file I/O or mutation logic.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_PYPROJECT_REL_PATH = Path('pyproject.toml')
CHANGELOG_REL_PATH = Path(PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH)
RELEASE_NOTES_FILENAME = 'release-notes-v{version}.md'
SEMVER_RE = re.compile(r'^v?(\d+\.\d+\.\d+)$')
PROJECT_VERSION_LINE_RE = re.compile(r'^(?P<indent>\s*)version\s*=\s*"(?P<version>[^"]+)"\s*$')
INTERNAL_DEPENDENCY_FLOOR_RE = re.compile(
    r'^(?P<prefix>\s*di-effect-[A-Za-z0-9-]+(?:\[[^]]+\])?\s*>=\s*)'
    r'(?P<version>\d+\.\d+\.\d+)(?P<suffix>.*)$'
)
BUMP_LEVELS = ('patch', 'minor', 'major')
