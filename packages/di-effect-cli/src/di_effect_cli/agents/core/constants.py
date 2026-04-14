"""Control-plane constants and defaults.

Responsibility: Define control-plane status, scoring, and git defaults used by coordination tooling.
Usage: Import constants to validate input and configure scoring/commit behavior.
Boundary: No runtime state or I/O; values are static defaults.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AGENT_ID_REQUIRED_MESSAGE',
    'DEFAULT_CLAIM_TTL_MIN',
    'DEFAULT_GIT_CONFIG',
    'NOTE_KIND_ALLOWED',
    'DEFAULT_SCORE_CONFIG',
    'OVERLAP_PREVIEW_LIMIT',
    'PRIORITY_MAX',
    'PRIORITY_MIN',
    'STALE_HEARTBEAT_THRESHOLD_SECONDS',
    'STATUS_LABELS',
    'STATUS_ORDER',
    'TASK_ID_RE',
]

# ============================================================================
# Types and Constants
# ============================================================================

STATUS_ORDER = ('now', 'next', 'blocked', 'done')
STATUS_LABELS = {
    'now': 'Now',
    'next': 'Next',
    'blocked': 'Blocked',
    'done': 'Done',
}

TASK_ID_RE = re.compile(r'^[a-z0-9][a-z0-9_-]*$')

DEFAULT_CLAIM_TTL_MIN = 120
STALE_HEARTBEAT_THRESHOLD_SECONDS = 120
OVERLAP_PREVIEW_LIMIT = 3
AGENT_ID_REQUIRED_MESSAGE = 'Missing agent id. Set AGENT_ID or pass --agent.'
PRIORITY_MIN = 0
PRIORITY_MAX = 5
NOTE_KIND_ALLOWED = ('note', 'context', 'handoff', 'decision', 'risk')

DEFAULT_SCORE_CONFIG = {
    'status_weight': {
        'now': 100,
        'next': 80,
        'blocked': 20,
        'done': -1000,
    },
    'priority_weight': 20,
    'unclaimed_bonus': 10,
    'now_without_claim_bonus': 25,
    'stale_claim_bonus': 15,
    'overlap_penalty': 30,
    'shared_overlap_penalty': 5,
    'missing_title_penalty': 10,
    'missing_files_penalty': 5,
    'blocked_missing_reason_penalty': 15,
    'age_minutes_weight': 0.05,
    'max_age_bonus': 30,
}

DEFAULT_GIT_CONFIG = {
    'enabled': False,
    'branch_strategy': 'agent',
    'branch_prefix': 'task',
    'commit_message_template': '{type}{scope}: {task_id} | {title}',
    'commit_type_default': 'chore',
    'commit_types': [
        'feat',
        'fix',
        'docs',
        'style',
        'refactor',
        'perf',
        'test',
        'build',
        'ci',
        'chore',
        'revert',
    ],
    'commit_subject_max': 72,
    'footers': [
        'Task: {task_id}',
        'Agent: {agent_id}',
    ],
    'require_claim': True,
    'require_clean': True,
    'require_index_clean': True,
    'auto_include_unrelated': True,
    'auto_include_untracked': True,
    'allow_untracked': True,
    'max_files': 15,
    'max_lines': 200,
    'sync_files_on_commit': True,
    'pre_commit_commands': [],
    'push': False,
    'remote': 'origin',
    'protect_shared_worktree_branch_switch': True,
    'push_cooldown_seconds': 300,
    'auto_commit': False,
    'auto_push': False,
    'auto_commit_plan': False,
    'commit_on_status': ['now', 'next', 'done'],
}
