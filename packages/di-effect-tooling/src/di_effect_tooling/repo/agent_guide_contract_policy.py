"""Agent guide contract policy helpers.

Responsibility: Load tracked agent-entrypoint contracts from policy TOML.
Usage: Import constants in agent guidance checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AGENT_GUIDE_AUTHORITY_ORDER',
    'AGENT_GUIDE_BASELINE_MARKERS',
    'AGENT_GUIDE_REPORTING_MARKERS',
    'AGENT_GUIDE_REQUIRED_READING',
    'AGENT_GUIDE_REQUIRED_SECTIONS',
    'ROOT_AGENTS_CANONICAL_SURFACES',
    'ROOT_AGENTS_OPERATING_RULE_MARKERS',
    'ROOT_AGENTS_REQUIRED_SECTIONS',
    'RULES_ROOT_AUTHORITY_ORDER',
    'RULES_ROOT_ENTRY_POINTS',
    'RULES_ROOT_REQUIRED_SECTIONS',
]

# ============================================================================
# Types and Constants
# ============================================================================

AGENT_GUIDE_CONTRACT_POLICY_ENV = 'DI_EFFECT_AGENT_GUIDE_CONTRACT_POLICY_PATH'
AGENT_GUIDE_CONTRACT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/agent_guide_contract.toml')
AGENT_GUIDE_CONTRACT_POLICY_PATH = AGENT_GUIDE_CONTRACT_POLICY_DEFAULT_PATH.as_posix()

ROOT_AGENTS_REQUIRED_SECTIONS = None  # type: object
ROOT_AGENTS_CANONICAL_SURFACES = None  # type: object
ROOT_AGENTS_OPERATING_RULE_MARKERS = None  # type: object
RULES_ROOT_REQUIRED_SECTIONS = None  # type: object
RULES_ROOT_AUTHORITY_ORDER = None  # type: object
RULES_ROOT_ENTRY_POINTS = None  # type: object
AGENT_GUIDE_REQUIRED_SECTIONS = None  # type: object
AGENT_GUIDE_AUTHORITY_ORDER = None  # type: object
AGENT_GUIDE_REQUIRED_READING = None  # type: object
AGENT_GUIDE_BASELINE_MARKERS = None  # type: object
AGENT_GUIDE_REPORTING_MARKERS = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.

    Returns:
        Tuple[str, ...]: Normalized string values.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if not token or token in seen:
            continue
        seen.add(token)
        values.append(token)
    return tuple(values)


def _as_path_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of repo-relative paths.

    Args:
        raw (object): Candidate list payload.

    Returns:
        Tuple[str, ...]: Normalized repo-relative paths.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item)
        if not token or token in seen:
            continue
        seen.add(token)
        values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global ROOT_AGENTS_REQUIRED_SECTIONS  # noqa: PLW0603
    global ROOT_AGENTS_CANONICAL_SURFACES  # noqa: PLW0603
    global ROOT_AGENTS_OPERATING_RULE_MARKERS  # noqa: PLW0603
    global RULES_ROOT_REQUIRED_SECTIONS  # noqa: PLW0603
    global RULES_ROOT_AUTHORITY_ORDER  # noqa: PLW0603
    global RULES_ROOT_ENTRY_POINTS  # noqa: PLW0603
    global AGENT_GUIDE_REQUIRED_SECTIONS  # noqa: PLW0603
    global AGENT_GUIDE_AUTHORITY_ORDER  # noqa: PLW0603
    global AGENT_GUIDE_REQUIRED_READING  # noqa: PLW0603
    global AGENT_GUIDE_BASELINE_MARKERS  # noqa: PLW0603
    global AGENT_GUIDE_REPORTING_MARKERS  # noqa: PLW0603

    root_agents = payload['root_agents']
    rules_root = payload['rules_root']
    agent_guide = payload['agent_guide']

    ROOT_AGENTS_REQUIRED_SECTIONS = _as_string_tuple(root_agents['sections'])
    ROOT_AGENTS_CANONICAL_SURFACES = _as_path_tuple(root_agents['canonical_surfaces'])
    ROOT_AGENTS_OPERATING_RULE_MARKERS = _as_string_tuple(root_agents['operating_rule_markers'])
    RULES_ROOT_REQUIRED_SECTIONS = _as_string_tuple(rules_root['sections'])
    RULES_ROOT_AUTHORITY_ORDER = _as_path_tuple(rules_root['authority_order'])
    RULES_ROOT_ENTRY_POINTS = _as_path_tuple(rules_root['entry_points'])
    AGENT_GUIDE_REQUIRED_SECTIONS = _as_string_tuple(agent_guide['sections'])
    AGENT_GUIDE_AUTHORITY_ORDER = _as_path_tuple(agent_guide['authority_order'])
    AGENT_GUIDE_REQUIRED_READING = _as_path_tuple(agent_guide['required_reading'])
    AGENT_GUIDE_BASELINE_MARKERS = _as_string_tuple(agent_guide['baseline_markers'])
    AGENT_GUIDE_REPORTING_MARKERS = _as_string_tuple(agent_guide['reporting_markers'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=AGENT_GUIDE_CONTRACT_POLICY_ENV,
    default_rel=AGENT_GUIDE_CONTRACT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
