"""Package-root release-history guidance constants.

Responsibility: define package-root README release-history diagnostics and remediation guidance.
Usage: import from package-root layout checks that report release-history ownership violations.
Boundary: package-root messages only; shared release paths and renderers live in release_history.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_HUB_PATH

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_ROOT_README_MISSING_RELEASE_HISTORY_MESSAGE = (
    'package root README is required to expose canonical release history'
)
PACKAGE_ROOT_RELEASE_HISTORY_HINT = (
    f'package roots never own release history; keep it only in {PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}, link both it and {PACKAGE_RELEASE_HISTORY_HUB_PATH} '
    'from each package README'
)
