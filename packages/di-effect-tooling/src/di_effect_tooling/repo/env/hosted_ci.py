"""Hosted CI environment detection.

Responsibility: classify process environments that belong to hosted CI providers.
Usage: import from CI gates and repo checks that skip local-only invariants in hosted CI.
Boundary: environment classification only; no command execution or policy reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Mapping
from typing import Optional

# ============================================================================
# Types and Constants
# ============================================================================

HOSTED_CI_ENV_NAMES = ('GITLAB_CI', 'GITHUB_ACTIONS', 'CI')
_FALSE_ENV_VALUES = {'0', 'false', 'no', 'off'}

# ============================================================================
# Public API
# ============================================================================


def is_hosted_ci_environment(environ: Optional[Mapping[str, str]] = None) -> bool:
    """Return whether one environment mapping represents a hosted CI process."""
    env = os.environ if environ is None else environ
    for name in HOSTED_CI_ENV_NAMES:
        token = str(env.get(name, '') or '').strip().lower()
        if token and token not in _FALSE_ENV_VALUES:
            return True
    return False
