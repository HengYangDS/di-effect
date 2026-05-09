"""Shared surface-plane rules for quality-tool inventory classification."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_TOOLING_SOURCE_ROOT = 'packages/di-effect-tooling/src/di_effect_tooling/'
_CHECK_SOURCE_SUFFIXES = (
    'docs/checks/commands/',
    'repo/commands/checks/',
    'repo/commands/lint/',
    'repo/package/cli/',
    'repo/policy/checks/cli/',
    'repo/runtime/checks/cli/',
    'repo/section_governance/cli/',
)
_RUN_SOURCE_SUFFIXES = (
    'docs/quality/strict/cli/',
    'mcp/',
    'repo/commands/maintenance/',
    'repo/commands/ops/',
    'repo/commands/smoke/',
    'repo/autonomy/runtime/docker/',
    'repo/ci/quality/cli/',
    'repo/integration/cli/',
    'repo/pre_commit/cli/',
    'repo/workspace/ide/',
    'work_tracking/runtime/cli/',
    'workflow/execution/orchestration/cli/',
)
_SURFACE_GROUP_RULE_ROWS = (
    ('checks.docs', ('docs/checks/commands/',)),
    ('checks.packages', ('repo/package/cli/',)),
    (
        'checks.policy',
        (
            'repo/commands/checks/',
            'repo/commands/lint/',
            'repo/policy/checks/cli/',
            'repo/runtime/checks/cli/',
            'repo/section_governance/cli/',
        ),
    ),
    ('run.delivery', ('workflow/execution/delivery/',)),
    (
        'run.docs',
        ('docs/checks/cli/', 'docs/quality/strict/cli/'),
    ),
    ('run.ide', ('repo/workspace/ide/',)),
    ('run.integration', ('repo/integration/cli/',)),
    ('run.openspec', ()),
    ('run.operational', ('mcp/',)),
    ('run.python', ('python/cli/',)),
    (
        'run.scenario',
        (
            'workflow/execution/examples.py',
            'workflow/execution/orchestration/cli/',
            'workflow/execution/snapshots/daily/',
        ),
    ),
    (
        'run.testing',
        ('tests/changed/cli/', 'tests/cli/', 'tests/matrix/'),
    ),
    (
        'run.work_tracking',
        (
            'repo/work_tracking/workflow/',
            'work_tracking/runtime/cli/',
            'work_tracking/sync/',
        ),
    ),
    (
        'run.other',
        (
            'repo/commands/maintenance/',
            'repo/commands/ops/',
            'repo/commands/smoke/',
            'repo/autonomy/runtime/docker/',
            'repo/autonomy/acceptance/',
            'repo/ci/',
            'repo/compliance/reporting/',
            'repo/package/build/',
            'repo/pre_commit/cli/',
            'workflow/execution/agentic_workflow.py',
        ),
    ),
)

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _SurfaceGroupRule:
    """One ordered semantic-group rule over canonical source paths."""

    group: str
    canonical_prefixes: Tuple[str, ...] = ()


def _tooling_prefixes(*suffixes: str) -> Tuple[str, ...]:
    return tuple(_TOOLING_SOURCE_ROOT + suffix for suffix in suffixes)


def _surface_group_rule(
    group: str,
    canonical_suffixes: Tuple[str, ...] = (),
) -> _SurfaceGroupRule:
    return _SurfaceGroupRule(group, _tooling_prefixes(*canonical_suffixes))


# ============================================================================
# Module State
# ============================================================================

QUALITY_TOOL_CHECK_SOURCE_PREFIXES = _tooling_prefixes(*_CHECK_SOURCE_SUFFIXES)
QUALITY_TOOL_RUN_SOURCE_PREFIXES = _tooling_prefixes(*_RUN_SOURCE_SUFFIXES)
QUALITY_TOOL_SURFACE_GROUP_RULES = tuple(
    _surface_group_rule(group, canonical_suffixes)
    for group, canonical_suffixes in _SURFACE_GROUP_RULE_ROWS
)
QUALITY_TOOL_SURFACE_GROUP_ORDER = tuple(rule.group for rule in QUALITY_TOOL_SURFACE_GROUP_RULES)
