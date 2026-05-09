"""Lease worktree bootstrap runtime.

Responsibility: redirect lease acquisition from the primary checkout into the task worktree.
Usage: called by lease-acquire preflight when automatic worktree bootstrap is enabled.
Boundary: bootstrap dispatch only; the task worktree performs the real lease mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.tokens.text import first_text_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_is
from di_effect_tooling.process.commands.argv import build_repo_local_di_effect_command

# ============================================================================
# Public API
# ============================================================================


def maybe_bootstrap_lease_acquire(
    *,
    args: DynamicValue,
    agent_id: str,
    task: Optional[Dict],
    paths: DynamicValue,
    deps: DynamicValue,
) -> Optional[int]:
    """Redirect primary-checkout lease acquisition into the task worktree when required."""
    if os.environ.get(deps.lease_acquire_worktree_bootstrap_env) == '1':
        return None
    if not bool(getattr(args, 'bootstrap_worktree', True)):
        return None
    task_id = text_token(getattr(args, 'task_id', ''))
    task_branch_token = first_text_token((task or {}).get('task_branch'), task_id) or task_id
    try:
        binding = deps.describe_task_worktree_binding(
            paths.root,
            branch_name=task_branch_token,
            current_root=paths.root,
        )
    except RuntimeError as exc:
        return deps.fail(str(exc))
    if not text_token_is(getattr(binding, 'current_checkout_kind', ''), 'primary'):
        return None
    try:
        bootstrap = deps.ensure_task_worktree(
            paths.root,
            branch_name=binding.task_branch,
            current_root=paths.root,
        )
    except (RuntimeError, ValueError) as exc:
        return deps.fail(str(exc))
    env = deps.apply_pythonpath(root=bootstrap.worktree_path)
    env[deps.lease_acquire_worktree_bootstrap_env] = '1'
    env['AGENT_ID'] = agent_id
    command = build_repo_local_di_effect_command(
        bootstrap.worktree_path,
        'control-plane',
        'lease-acquire',
        task_id,
        '--ttl-min',
        str(
            int(
                getattr(args, 'ttl_minutes', deps.DEFAULT_LEASE_TTL_MIN)
                or deps.DEFAULT_LEASE_TTL_MIN
            )
        ),
    )
    if bool(getattr(args, 'force', False)):
        command.append('--force')
    if bool(getattr(args, 'sync_files', False)):
        command.append('--sync-files')
    result = deps.run_command(
        command,
        cwd=bootstrap.worktree_path,
        env=env,
        capture_output=True,
        encoding='utf-8',
    )
    if deps.command_ok(result):
        return 0
    detail = deps.command_detail(result)
    message = 'Failed to acquire the lease for {} from task worktree {}: {}'.format(
        task_id,
        bootstrap.worktree_path.as_posix(),
        detail or 'unknown error',
    )
    return deps.fail(message)
