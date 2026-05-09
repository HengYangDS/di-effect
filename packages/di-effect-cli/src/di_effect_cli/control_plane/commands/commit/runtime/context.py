"""Commit-command context loading helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue

from .models.context import CommitContext
from .models.context import CommitTaskBinding
from .models.message import ResolvedCommitMessage

# ============================================================================
# Public API
# ============================================================================


def apply_default_commit_args(args: DynamicValue) -> None:
    """Populate optional commit CLI attributes expected by the runtime."""
    defaults = {
        'json': False,
        'json_lines': False,
        'error_only': False,
        'json_tag': '',
    }
    for attr, default in defaults.items():
        if not hasattr(args, attr):
            setattr(args, attr, default)


def apply_commit_cli_overrides(*, args: DynamicValue, config: Dict[str, object]) -> None:
    """Apply CLI flags that override or normalize commit runtime config."""
    if args.json_lines or args.error_only:
        args.json = True
    if args.plan:
        args.dry_run = True
    if args.branch_strategy:
        config['branch_strategy'] = args.branch_strategy
    if args.branch_prefix:
        config['branch_prefix'] = args.branch_prefix
    if args.message_template:
        config['commit_message_template'] = args.message_template
    if args.remote:
        config['remote'] = args.remote
    if args.push is not None:
        config['push'] = args.push


def build_json_context(*, agent_id: str, args: DynamicValue) -> Dict[str, object]:
    """Build the base JSON payload context shared by commit outputs."""
    json_context: Dict[str, object] = {'agent_id': agent_id}
    if args.json_tag:
        json_context['tag'] = args.json_tag
    return json_context


def require_enabled_error(*, args: DynamicValue, config: Dict[str, object]) -> str:
    """Return the disabled-auto-commit error when strict enablement is required."""
    if args.require_enabled and (not config.get('enabled') or not config.get('auto_commit')):
        return 'Git auto-commit is disabled in config.'
    return ''


def load_commit_context(
    *,
    deps: Mapping[str, DynamicValue],
    args: DynamicValue,
    config: Dict[str, object],
    paths: DynamicValue,
    snapshot: DynamicValue,
    agent_id: str,
    json_context: Dict[str, object],
) -> Tuple[Optional[CommitContext], str, bool]:
    """Resolve the task binding and commit message into a full commit context."""
    binding, binding_error, benign = _resolve_commit_task_binding(
        deps=deps,
        args=args,
        config=config,
        snapshot=snapshot,
        agent_id=agent_id,
    )
    if binding is None:
        return None, binding_error, benign
    resolved_message, message_error = _resolve_commit_message(
        deps=deps,
        args=args,
        config=config,
        binding=binding,
        agent_id=agent_id,
        json_context=json_context,
    )
    if resolved_message is None:
        return None, message_error, False
    return (
        CommitContext(
            args=args,
            config=config,
            paths=paths,
            snapshot=snapshot,
            agent_id=agent_id,
            task_id=binding.task_id,
            task_data=binding.task_data,
            lease=binding.lease,
            expected_branch=binding.expected_branch,
            subject=resolved_message.subject,
            body=resolved_message.body,
            json_context=resolved_message.json_context,
        ),
        '',
        False,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_commit_task_binding(
    *,
    deps: Mapping[str, DynamicValue],
    args: DynamicValue,
    config: Dict[str, object],
    snapshot: DynamicValue,
    agent_id: str,
) -> Tuple[Optional[CommitTaskBinding], str, bool]:
    task_id, task_id_error, benign = _resolve_commit_task_id(
        deps=deps,
        requested_task_id=args.task_id,
        agent_id=agent_id,
        leases=snapshot.leases,
    )
    if task_id_error:
        return None, task_id_error, benign
    validation_error = deps['validate_task_id'](task_id)
    if validation_error:
        return None, validation_error, False
    task = snapshot.tasks.get(task_id)
    if task is None:
        return None, f'Task {task_id} not found. Use task add first.', False
    lease = snapshot.leases.get(task_id)
    lease_error = _commit_lease_error(
        config=config,
        task_id=task_id,
        lease=lease,
        agent_id=agent_id,
    )
    if lease_error:
        return None, lease_error, False
    enabled_error, benign = _commit_enabled_status_error(
        args=args,
        config=config,
        task_data=task,
    )
    if enabled_error:
        return None, enabled_error, benign
    return (
        CommitTaskBinding(
            task_id=task_id,
            task_data=task,
            lease=lease,
            expected_branch=deps['expected_task_branch'](task_id, task),
        ),
        '',
        False,
    )


def _resolve_commit_task_id(
    *,
    deps: Mapping[str, DynamicValue],
    requested_task_id: str,
    agent_id: str,
    leases: Dict[str, Dict[str, object]],
) -> Tuple[str, str, bool]:
    if requested_task_id:
        return requested_task_id, '', False
    agent_leases = deps['leases_for_agent'](agent_id, leases)
    if not agent_leases:
        return '', f'No leases found for agent {agent_id}.', True
    if len(agent_leases) > 1:
        summary = ', '.join(sorted([lease['task_id'] for lease in agent_leases]))
        return '', f'Multiple leases found. Use --task. Leases: {summary}', False
    return str(agent_leases[0].get('task_id') or '').strip(), '', False


def _commit_lease_error(
    *,
    config: Dict[str, object],
    task_id: str,
    lease: Optional[Dict[str, object]],
    agent_id: str,
) -> str:
    if not config.get('require_lease'):
        return ''
    if not lease:
        return f'Task {task_id} is not leased. Acquire the lease first.'
    if lease.get('agent') != agent_id:
        return 'Task {} is leased to {}.'.format(task_id, lease.get('agent'))
    if lease.get('stale'):
        return f'Lease for {task_id} is stale. Refresh or take over.'
    return ''


def _commit_enabled_status_error(
    *,
    args: DynamicValue,
    config: Dict[str, object],
    task_data: Dict[str, object],
) -> Tuple[str, bool]:
    if not args.require_enabled:
        return '', False
    status = _task_status(task_data)
    allowed_status = _configured_status_tokens(config.get('commit_on_status'))
    if not allowed_status or status in allowed_status:
        return '', False
    return f'Task status {status} is not eligible for auto-commit.', True


def _resolve_commit_message(
    *,
    deps: Mapping[str, DynamicValue],
    args: DynamicValue,
    config: Dict[str, object],
    binding: CommitTaskBinding,
    agent_id: str,
    json_context: Dict[str, object],
) -> Tuple[Optional[ResolvedCommitMessage], str]:
    scope = str(binding.task_data.get('scope') or '')
    status = _task_status(binding.task_data)
    priority = binding.task_data.get('priority') or 0
    resolved_json_context = dict(json_context)
    resolved_json_context.update(
        {
            'task_id': binding.task_id,
            'task_branch': binding.expected_branch,
            'status': status,
            'scope': scope,
            'priority': priority,
        }
    )
    commit_type = _task_commit_type(binding.task_data, config)
    values = {
        'task_id': binding.task_id,
        'title': _task_title(binding.task_id, binding.task_data),
        'scope': _format_scope_token(scope),
        'scope_raw': scope,
        'type': commit_type,
        'commit_type': commit_type,
        'agent_id': agent_id,
        'status': status,
        'priority': priority,
    }
    try:
        subject, body = deps['build_commit_message'](args, config, values)
    except ValueError as exc:
        return None, str(exc)
    return ResolvedCommitMessage(subject=subject, body=body, json_context=resolved_json_context), ''


def _task_title(task_id: str, task_data: Dict[str, object]) -> str:
    title = str(task_data.get('title') or '')
    if title == 'UNDEFINED':
        return task_id
    return title


def _task_commit_type(task_data: Dict[str, object], config: Dict[str, object]) -> str:
    commit_type = str(task_data.get('commit_type') or '').strip()
    if not commit_type:
        commit_type = str(config.get('commit_type_default') or '').strip()
    return commit_type.lower() if commit_type else ''


def _task_status(task_data: Dict[str, object]) -> str:
    return str(task_data.get('status') or 'next')


def _configured_status_tokens(value: object) -> Tuple[str, ...]:
    """Return configured status tokens from scalar or sequence config values."""
    if not value:
        return ()
    raw_values = value if isinstance(value, (list, tuple, set)) else (value,)
    return tuple(str(item).strip() for item in raw_values if str(item).strip())


def _format_scope_token(scope: str) -> str:
    """Return a formatted scope token for Conventional Commit headers."""
    scope = scope.strip()
    if not scope:
        return ''
    return f'({scope})'
