"""Shared defaults for refactor/skill opportunity artifact paths.

Responsibility: Provide canonical paths for opportunity discovery/tuning workflows.
Usage: Import constants/helpers instead of hard-coded refactor/skills artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'REFACTOR_ARTIFACTS_ROOT',
    'REFACTOR_GRAPH_INDEX_JSON',
    'REFACTOR_OPPORTUNITIES_JSON',
    'REFACTOR_OPPORTUNITIES_MARKDOWN',
    'REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON',
    'REFACTOR_OPPORTUNITY_TASKS_JSON',
    'REFACTOR_OPPORTUNITY_WEIGHTS_JSON',
    'SKILLS_ARTIFACTS_ROOT',
    'SKILLS_OPPORTUNITIES_JSON',
    'SKILLS_OPPORTUNITY_SYNC_POLICY_JSON',
    'SKILLS_OPPORTUNITY_TASKS_JSON',
    'refactor_opportunity_tasks_runtime_json',
]

# ============================================================================
# Types and Constants
# ============================================================================

# Refactor opportunities
REFACTOR_ARTIFACTS_ROOT = 'var/artifacts/refactor'
REFACTOR_OPPORTUNITIES_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunities.json'
REFACTOR_OPPORTUNITIES_MARKDOWN = REFACTOR_ARTIFACTS_ROOT + '/opportunities.md'
REFACTOR_GRAPH_INDEX_JSON = REFACTOR_ARTIFACTS_ROOT + '/graph_index.json'
_REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON = (
    REFACTOR_ARTIFACTS_ROOT + '/abstraction_recommendations.json'
)
_REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN = (
    REFACTOR_ARTIFACTS_ROOT + '/abstraction_recommendations.md'
)
REFACTOR_OPPORTUNITY_TASKS_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunity_tasks.json'
REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunity_sync_policy.json'
REFACTOR_OPPORTUNITY_WEIGHTS_JSON = REFACTOR_ARTIFACTS_ROOT + '/opportunity_weights.json'
_REFACTOR_HISTORY_DIR = REFACTOR_ARTIFACTS_ROOT + '/history'
_REFACTOR_HISTORY_OPPORTUNITIES_GLOB = _REFACTOR_HISTORY_DIR + '/opportunities_*.json'
_REFACTOR_HISTORY_OPPORTUNITY_TASKS_GLOB = _REFACTOR_HISTORY_DIR + '/opportunity_tasks_*.json'
REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON = _REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON
REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN = _REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN
REFACTOR_HISTORY_DIR = _REFACTOR_HISTORY_DIR
REFACTOR_HISTORY_OPPORTUNITIES_GLOB = _REFACTOR_HISTORY_OPPORTUNITIES_GLOB
REFACTOR_HISTORY_OPPORTUNITY_TASKS_GLOB = _REFACTOR_HISTORY_OPPORTUNITY_TASKS_GLOB

# Skill opportunities
SKILLS_ARTIFACTS_ROOT = 'var/artifacts/skills'
SKILLS_OPPORTUNITIES_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunities.json'
_SKILLS_OPPORTUNITIES_MARKDOWN = SKILLS_ARTIFACTS_ROOT + '/opportunities.md'
SKILLS_OPPORTUNITY_TASKS_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunity_tasks.json'
SKILLS_OPPORTUNITY_SYNC_POLICY_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunity_sync_policy.json'
_SKILLS_OPPORTUNITY_WEIGHTS_JSON = SKILLS_ARTIFACTS_ROOT + '/opportunity_weights.json'
_SKILLS_HISTORY_DIR = SKILLS_ARTIFACTS_ROOT + '/history'
_SKILLS_HISTORY_OPPORTUNITIES_GLOB = _SKILLS_HISTORY_DIR + '/opportunities_*.json'
_SKILLS_HISTORY_OPPORTUNITY_TASKS_GLOB = _SKILLS_HISTORY_DIR + '/opportunity_tasks_*.json'
SKILLS_OPPORTUNITIES_MARKDOWN = _SKILLS_OPPORTUNITIES_MARKDOWN
SKILLS_OPPORTUNITY_WEIGHTS_JSON = _SKILLS_OPPORTUNITY_WEIGHTS_JSON
SKILLS_HISTORY_DIR = _SKILLS_HISTORY_DIR
SKILLS_HISTORY_OPPORTUNITIES_GLOB = _SKILLS_HISTORY_OPPORTUNITIES_GLOB
SKILLS_HISTORY_OPPORTUNITY_TASKS_GLOB = _SKILLS_HISTORY_OPPORTUNITY_TASKS_GLOB

# ============================================================================
# Public API
# ============================================================================


def refactor_opportunity_tasks_runtime_json(provider_token: str) -> str:
    """Return runtime-scoped refactor opportunity task snapshot path.

    Args:
        provider_token (str): Work-tracking provider token used in the filename.

    Returns:
        str: Provider-scoped runtime snapshot path under refactor artifacts.
    """
    token = str(provider_token or '').strip().lower() or 'unknown'
    return REFACTOR_ARTIFACTS_ROOT + '/opportunity_tasks.{0}_runtime.json'.format(token)


# ============================================================================
# Private Helpers
# ============================================================================


def __getattr__(name: str) -> str:
    """Provide compatibility access for legacy path constants.

    Args:
        name (str): Requested legacy constant name.

    Returns:
        str: Resolved legacy constant value.

    Raises:
        AttributeError: If the requested legacy constant is unknown.
    """
    legacy_constants = (
        ('REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON', _REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON),
        (
            'REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN',
            _REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN,
        ),
        ('REFACTOR_HISTORY_DIR', _REFACTOR_HISTORY_DIR),
        ('REFACTOR_HISTORY_OPPORTUNITIES_GLOB', _REFACTOR_HISTORY_OPPORTUNITIES_GLOB),
        ('REFACTOR_HISTORY_OPPORTUNITY_TASKS_GLOB', _REFACTOR_HISTORY_OPPORTUNITY_TASKS_GLOB),
        ('SKILLS_HISTORY_DIR', _SKILLS_HISTORY_DIR),
        ('SKILLS_HISTORY_OPPORTUNITIES_GLOB', _SKILLS_HISTORY_OPPORTUNITIES_GLOB),
        ('SKILLS_HISTORY_OPPORTUNITY_TASKS_GLOB', _SKILLS_HISTORY_OPPORTUNITY_TASKS_GLOB),
        ('SKILLS_OPPORTUNITIES_MARKDOWN', _SKILLS_OPPORTUNITIES_MARKDOWN),
        ('SKILLS_OPPORTUNITY_WEIGHTS_JSON', _SKILLS_OPPORTUNITY_WEIGHTS_JSON),
    )
    for key, value in legacy_constants:
        if name == key:
            return value
    raise AttributeError(name)
