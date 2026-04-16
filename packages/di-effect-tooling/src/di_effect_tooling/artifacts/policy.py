"""Artifact policy constants for repo hygiene.

Responsibility: Define canonical artifact directories and tool state patterns.
Usage: Import constants from di_effect_tooling.artifacts.policy.
Boundary: No filesystem mutation or policy enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.layout import ARTIFACTS_DIRNAME
from di_effect_tooling.repo.layout import BENCHMARKS_DIRNAME
from di_effect_tooling.repo.layout import CACHE_DIRNAME
from di_effect_tooling.repo.layout import DATA_DIRNAME
from di_effect_tooling.repo.layout import EVIDENCE_DIRNAME
from di_effect_tooling.repo.layout import REPORTS_DIRNAME
from di_effect_tooling.repo.layout import TMP_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout import VENV_DIRNAME
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ARTIFACT_POLICY_DEFAULT_PATH',
    'ARTIFACT_POLICY_ENV',
    'ARTIFACT_POLICY_PATH',
    'TOOLS_CACHE_PATTERNS',
    'TOOLS_STATE_PATTERNS',
    'VAR_ARTIFACT_SUBDIRS',
    'VAR_CANONICAL_DIRS',
]

# ============================================================================
# Types and Constants
# ============================================================================

ARTIFACT_POLICY_ENV = 'DI_EFFECT_ARTIFACT_POLICY_PATH'
ARTIFACT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/artifacts.toml')
ARTIFACT_POLICY_PATH = ARTIFACT_POLICY_DEFAULT_PATH.as_posix()

VAR_CANONICAL_DIRS = (
    ARTIFACTS_DIRNAME,
    BENCHMARKS_DIRNAME,
    CACHE_DIRNAME,
    DATA_DIRNAME,
    EVIDENCE_DIRNAME,
    REPORTS_DIRNAME,
    'system',
    TOOLS_STATE_DIRNAME,
    TMP_DIRNAME,
    VENV_DIRNAME,
)

VAR_ARTIFACT_SUBDIRS = None  # type: object
TOOLS_STATE_PATTERNS = None  # type: object
TOOLS_CACHE_PATTERNS = None  # type: object


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.

    Returns:
        Tuple[str, ...]: Normalized string tuple.

    Raises:
        TypeError: Raised when the payload is not a list of strings.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global VAR_ARTIFACT_SUBDIRS  # noqa: PLW0603
    global TOOLS_STATE_PATTERNS  # noqa: PLW0603
    global TOOLS_CACHE_PATTERNS  # noqa: PLW0603

    var = payload['var']
    VAR_ARTIFACT_SUBDIRS = _as_string_tuple(var['artifact_subdirs'])

    tools = payload['tools']
    TOOLS_STATE_PATTERNS = _as_string_tuple(tools['state_patterns'])
    TOOLS_CACHE_PATTERNS = _as_string_tuple(tools['cache_patterns'])


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=ARTIFACT_POLICY_ENV,
    default_rel=ARTIFACT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
