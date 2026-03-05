"""Artifact policy constants for repo hygiene.

Responsibility: Define canonical artifact directories and tool state patterns.
Usage: Import constants from di_effect_tooling.artifacts.policy.
Boundary: No filesystem mutation or policy enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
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
from di_effect_tooling.repo.policy_loader import load_toml_policy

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
    TOOLS_STATE_DIRNAME,
    TMP_DIRNAME,
    VENV_DIRNAME,
)

_DEFAULT_VAR_ARTIFACT_SUBDIRS = (
    'docs',
    'e2e',
)

_DEFAULT_TOOLS_STATE_PATTERNS = (
    'tools/airflow/logs',
    'tools/airflow/airflow.db',
    'tools/bi/metabase-data',
    'tools/bi/superset_home',
    'tools/datahub/.datahub',
    'tools/dbt/target',
    'tools/dbt/.user.yml',
    'tools/dbt/var',
    'tools/dagster/dagster_home/.nux',
    'tools/dagster/dagster_home/.telemetry',
    'tools/dagster/dagster_home/artifacts',
    'tools/dagster/dagster_home/compute_logs',
    'tools/dagster/dagster_home/logs',
    'tools/dagster/dagster_home/storage',
)

_DEFAULT_TOOLS_CACHE_PATTERNS = ('tools/**/__pycache__',)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global VAR_ARTIFACT_SUBDIRS  # noqa: PLW0603
    global TOOLS_STATE_PATTERNS  # noqa: PLW0603
    global TOOLS_CACHE_PATTERNS  # noqa: PLW0603

    var = payload.get('var')
    if isinstance(var, dict):
        VAR_ARTIFACT_SUBDIRS = _as_string_tuple(
            var.get('artifact_subdirs'),
            fallback=_DEFAULT_VAR_ARTIFACT_SUBDIRS,
        )

    tools = payload.get('tools')
    if isinstance(tools, dict):
        TOOLS_STATE_PATTERNS = _as_string_tuple(
            tools.get('state_patterns'),
            fallback=_DEFAULT_TOOLS_STATE_PATTERNS,
        )
        TOOLS_CACHE_PATTERNS = _as_string_tuple(
            tools.get('cache_patterns'),
            fallback=_DEFAULT_TOOLS_CACHE_PATTERNS,
        )


# ============================================================================
# Module State
# ============================================================================

VAR_ARTIFACT_SUBDIRS = tuple(_DEFAULT_VAR_ARTIFACT_SUBDIRS)
TOOLS_STATE_PATTERNS = tuple(_DEFAULT_TOOLS_STATE_PATTERNS)
TOOLS_CACHE_PATTERNS = tuple(_DEFAULT_TOOLS_CACHE_PATTERNS)

_POLICY_PAYLOAD = load_toml_policy(
    env_key=ARTIFACT_POLICY_ENV,
    default_rel=ARTIFACT_POLICY_DEFAULT_PATH,
)
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
