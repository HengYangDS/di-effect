"""DocOS rollout command signature metadata."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.commands.checks.docs.commands import build_docs_tool_command

# ============================================================================
# Public API
# ============================================================================


def rollout_command_signature() -> dict[str, list[str]]:
    """Return the public DocOS rollout command signature used by generated API docs."""
    return {
        'command': build_docs_tool_command('release.rollout'),
        'modes': ['list', 'check', 'apply'],
        'batches': [
            'baseline',
            'plan',
            'control-plane',
            'scaffold',
            'quality',
            'rebalance',
            'cleanup',
        ],
    }
