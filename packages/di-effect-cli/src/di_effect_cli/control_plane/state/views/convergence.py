"""Human-facing kernel-convergence view helpers.

Responsibility: Render readable convergence status from already-derived control-plane snapshots.
Usage: Import from doctor or board surfaces that need checkout/worktree synchronization truth.
Boundary: Pure presentation only; no control-plane reads, writes, or subprocess side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence

from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.repo.runtime.skill_activation.policy.obligations import (
    collect_activation_obligations,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import activation_skill_names

# ============================================================================
# Types and Constants
# ============================================================================

_PATH_PREVIEW_LIMIT = 8
_PEER_PREVIEW_LIMIT = 6
_WARNING_PREVIEW_LIMIT = 4
_OBLIGATION_PREVIEW_LIMIT = 3
_WORKTREE_PREVIEW_LIMIT = 5

# ============================================================================
# Public API
# ============================================================================


def convergence_report_section(convergence: Dict[str, object]) -> dict:
    """Return one human-readable kernel-convergence report section."""
    payload = mapping_payload(convergence)
    summary = mapping_payload(payload.get('summary'))
    current_checkout = mapping_payload(payload.get('current_checkout'))
    changed_scope = mapping_payload(payload.get('changed_scope'))
    worktree_intent = mapping_payload(payload.get('worktree_intent'))
    repo_local_mcp = mapping_payload(payload.get('repo_local_mcp'))
    readiness = mapping_payload(payload.get('readiness'))
    bullets = _convergence_bullets(payload)
    return section_payload(
        'Kernel Convergence',
        rows=[
            ('Readiness', _readiness_label(readiness)),
            ('Checkout', _checkout_label(current_checkout)),
            ('Primary', _primary_label(current_checkout)),
            ('Peers', _peer_summary(summary)),
            ('Worktrees', _worktree_intent_label(worktree_intent)),
            ('Changed scope', _changed_scope_label(changed_scope, summary)),
            ('Scope authority', text_token(changed_scope.get('authority')) or '(none)'),
            ('Repo-local MCP', _repo_local_mcp_label(repo_local_mcp)),
        ],
        bullets=bullets or ['(none)'],
    )


def convergence_board_lines(convergence: Dict[str, object]) -> List[str]:
    """Return one board section that exposes live kernel-convergence truth."""
    payload = mapping_payload(convergence)
    if not payload:
        return []
    summary = mapping_payload(payload.get('summary'))
    current_checkout = mapping_payload(payload.get('current_checkout'))
    changed_scope = mapping_payload(payload.get('changed_scope'))
    worktree_intent = mapping_payload(payload.get('worktree_intent'))
    repo_local_mcp = mapping_payload(payload.get('repo_local_mcp'))
    readiness = mapping_payload(payload.get('readiness'))
    lines = [
        '',
        '## Kernel Convergence',
        f'- Readiness: {_readiness_label(readiness)}',
        f'- Current checkout: {_checkout_label(current_checkout)} (primary={_primary_label(current_checkout)})',
        f'- Peers: {_peer_summary(summary)}',
        f'- Worktrees: {_worktree_intent_label(worktree_intent)}',
        '- Changed scope: {}; authority={}'.format(
            _changed_scope_label(changed_scope, summary),
            text_token(changed_scope.get('authority')) or '(none)',
        ),
        f'- Repo-local MCP: {_repo_local_mcp_label(repo_local_mcp)}',
    ]
    for bullet in _convergence_bullets(payload):
        lines.append(f'- {bullet}')
    return lines


# ============================================================================
# Private Helpers
# ============================================================================


def _convergence_bullets(payload: Mapping[str, object]) -> List[str]:
    changed_scope = mapping_payload(payload.get('changed_scope'))
    peers = mapping_payload(payload.get('peers'))
    worktree_intent = mapping_payload(payload.get('worktree_intent'))
    repo_local_mcp = mapping_payload(payload.get('repo_local_mcp'))
    mcp_runtime = mapping_payload(payload.get('mcp_runtime'))
    bullets: List[str] = []
    changed_paths = text_tokens(changed_scope.get('paths_preview'), split_commas=True)
    if changed_paths:
        bullets.append(f'Changed paths: {_preview_tokens(changed_paths, _PATH_PREVIEW_LIMIT)}')
    active_skills = list(activation_skill_names(changed_scope))
    if active_skills:
        bullets.append('Active skills: {}'.format(', '.join(active_skills)))
    bullets.extend(_activation_obligation_lines(changed_scope))
    peer_lines = _peer_lines(mapping_list(peers.get('agents')))
    for line in peer_lines[:_PEER_PREVIEW_LIMIT]:
        bullets.append(line)
    if len(peer_lines) > _PEER_PREVIEW_LIMIT:
        bullets.append(
            '{} more peer convergence row{} omitted.'.format(
                len(peer_lines) - _PEER_PREVIEW_LIMIT,
                '' if len(peer_lines) - _PEER_PREVIEW_LIMIT == 1 else 's',
            )
        )
    bullets.extend(_worktree_intent_lines(worktree_intent))
    bullets.extend(_readiness_remediation_lines(mapping_payload(payload.get('readiness'))))
    bullets.extend(_repo_local_mcp_lines(repo_local_mcp))
    bullets.extend(_mcp_runtime_lines(mcp_runtime))
    warnings = text_tokens(payload.get('warnings'), split_commas=True)
    if warnings:
        bullets.append('Warnings: {}'.format('; '.join(warnings[:_WARNING_PREVIEW_LIMIT])))
    return bullets


def _peer_lines(peers: Sequence[Mapping[str, object]]) -> List[str]:
    lines: List[str] = []
    for peer in peers:
        agent_id = text_token(peer.get('agent_id')) or 'unknown'
        fragments = ['stale' if bool(peer.get('stale')) else 'active']
        checkout = _checkout_label(peer)
        if checkout != '(unknown)':
            fragments.append(f'checkout={checkout}')
        directive_id = text_token(peer.get('directive_id'))
        if directive_id:
            fragments.append(
                'directive={}@r{}'.format(
                    directive_id,
                    int_token(peer.get('directive_revision')),
                )
            )
        subjects = text_tokens(peer.get('active_subject_ids'), split_commas=True)
        if subjects:
            fragments.append(f'subjects={_preview_tokens(subjects)}')
        refs = text_tokens(peer.get('coordination_context_refs'), split_commas=True)
        if refs:
            fragments.append(f'refs={_preview_tokens(refs)}')
        skills = list(activation_skill_names(peer))
        if skills:
            fragments.append(f'skills={_preview_tokens(skills)}')
        fragments.extend(_peer_activation_fragments(peer))
        lines.append('{}: {}'.format(agent_id, ', '.join(fragments)))
    return lines


def _activation_obligation_lines(payload: Mapping[str, object]) -> List[str]:
    obligations = collect_activation_obligations(payload)
    lines = []
    for key, label in (
        ('pre_reads', 'Skill pre-reads'),
        ('during_rules', 'Skill in-flight rules'),
        ('post_checks', 'Skill post-checks'),
        ('broadcast_targets', 'Skill broadcast targets'),
        ('closure_artifacts', 'Skill closure artifacts'),
    ):
        values = obligations.get(key) or []
        if values:
            lines.append(f'{label}: {_preview_tokens(values, _OBLIGATION_PREVIEW_LIMIT)}')
    return lines


def _peer_activation_fragments(payload: Mapping[str, object]) -> List[str]:
    obligations = collect_activation_obligations(payload)
    fragments = []
    for key, label in (
        ('pre_reads', 'pre'),
        ('during_rules', 'rules'),
        ('post_checks', 'checks'),
        ('broadcast_targets', 'broadcast'),
        ('closure_artifacts', 'closeout'),
    ):
        values = obligations.get(key) or []
        if values:
            fragments.append(f'{label}={_preview_tokens(values, _OBLIGATION_PREVIEW_LIMIT)}')
    return fragments


def _checkout_label(payload: Mapping[str, object]) -> str:
    checkout_root = text_token(payload.get('checkout_root'))
    checkout_branch = text_token(payload.get('checkout_branch'))
    checkout_head = _short_sha(payload.get('checkout_head_sha'))
    checkout_kind = text_token(payload.get('checkout_kind')) or 'unknown'
    if checkout_root and checkout_branch:
        label = f'{checkout_kind}:{_path_name(checkout_root)}@{checkout_branch}'
        return f'{label}#{checkout_head}' if checkout_head else label
    if checkout_root:
        label = f'{checkout_kind}:{_path_name(checkout_root)}'
        return f'{label}#{checkout_head}' if checkout_head else label
    return '(unknown)'


def _primary_label(payload: Mapping[str, object]) -> str:
    primary_root = text_token(payload.get('primary_root'))
    primary_branch = text_token(payload.get('primary_expected_branch'))
    if primary_root and primary_branch:
        return f'{_path_name(primary_root)}@{primary_branch}'
    if primary_root:
        return _path_name(primary_root)
    return '(unknown)'


def _changed_scope_label(
    changed_scope: Mapping[str, object],
    summary: Mapping[str, object],
) -> str:
    source = text_token(changed_scope.get('source')) or 'none'
    path_count = int_token(summary.get('changed_scope_paths'))
    return '{} ({} path{})'.format(
        source,
        path_count,
        '' if path_count == 1 else 's',
    )


def _peer_summary(summary: Mapping[str, object]) -> str:
    label = 'tracked={}, active={}, stale={}'.format(
        int_token(summary.get('tracked_peers')),
        int_token(summary.get('active_peers')),
        int_token(summary.get('stale_peers')),
    )
    stale_head = int_token(summary.get('stale_head_peers'))
    if stale_head:
        label = f'{label}, stale-head={stale_head}'
    return label


def _worktree_intent_label(worktree_intent: Mapping[str, object]) -> str:
    if not bool(worktree_intent.get('available')):
        return 'unavailable'
    summary = mapping_payload(worktree_intent.get('summary'))
    directive_drifts = int_token(summary.get('directive_drift_worktrees'))
    current_drifts = int_token(summary.get('current_directive_drift_worktrees'))
    peer_drifts = int_token(summary.get('peer_directive_drift_worktrees'))
    directive_drift_label = str(directive_drifts)
    if directive_drifts:
        directive_drift_label = f'{directive_drifts} (current={current_drifts}, peer={peer_drifts})'
    return 'tracked={}, dirty={}, openspec={}, directive-drift={}'.format(
        int_token(summary.get('tracked_worktrees')),
        int_token(summary.get('dirty_worktrees')),
        int_token(summary.get('active_openspec_changes')),
        directive_drift_label,
    )


def _worktree_intent_lines(worktree_intent: Mapping[str, object]) -> List[str]:
    if not bool(worktree_intent.get('available')):
        return []
    rows = mapping_list(worktree_intent.get('worktrees'))
    lines: List[str] = []
    for row in rows[:_WORKTREE_PREVIEW_LIMIT]:
        label = _worktree_row_label(row)
        if label:
            lines.append(label)
    if len(rows) > _WORKTREE_PREVIEW_LIMIT:
        lines.append(
            '{} more worktree intent row{} omitted.'.format(
                len(rows) - _WORKTREE_PREVIEW_LIMIT,
                '' if len(rows) - _WORKTREE_PREVIEW_LIMIT == 1 else 's',
            )
        )
    return lines


def _worktree_row_label(row: Mapping[str, object]) -> str:
    name = text_token(row.get('name')) or 'worktree'
    branch = text_token(row.get('branch'))
    fragments = []
    role = text_token(row.get('role'))
    if role:
        fragments.append(role)
    intent = text_token(row.get('intent_label'))
    if intent and intent != role:
        fragments.append(f'intent={intent}')
    if bool(row.get('dirty')):
        fragments.append('dirty={}'.format(int_token(row.get('dirty_path_count'))))
    prefixes = text_tokens(row.get('owned_path_prefixes'), split_commas=True)
    if prefixes:
        fragments.append(f'paths={_preview_tokens(prefixes, _OBLIGATION_PREVIEW_LIMIT)}')
    changes = text_tokens(row.get('active_openspec_change_ids'), split_commas=True)
    if changes:
        fragments.append(f'openspec={_preview_tokens(changes, _OBLIGATION_PREVIEW_LIMIT)}')
    if bool(row.get('directive_drift')):
        fragments.append('directive-drift')
    label = f'{name}@{branch}' if branch else name
    return 'Worktree {}: {}'.format(label, ', '.join(fragments) or 'clean')


def _readiness_label(payload: Mapping[str, object]) -> str:
    state = text_token(payload.get('state')) or 'unknown'
    if bool(payload.get('blocked')):
        return f'{state} (blocked)'
    return state


def _readiness_remediation_lines(readiness: Mapping[str, object]) -> List[str]:
    state = text_token(readiness.get('state'))
    if state == 'mcp_projection_drift':
        return []
    lines: List[str] = []
    for entry in mapping_list(readiness.get('remediation'))[:2]:
        command = text_token(entry.get('command'))
        if not command:
            continue
        kind = text_token(entry.get('kind'))
        message = text_token(entry.get('message'))
        if kind == 'sync-active-directive':
            lines.append(f'Readiness repair: {command}')
        elif message:
            lines.append(f'{message}: {command}')
        else:
            lines.append(command)
    return lines


def _repo_local_mcp_label(repo_local_mcp: Mapping[str, object]) -> str:
    present_clients = text_tokens(repo_local_mcp.get('present_clients'), split_commas=True)
    current_clients = text_tokens(repo_local_mcp.get('current_clients'), split_commas=True)
    drifted_clients = text_tokens(repo_local_mcp.get('drifted_clients'), split_commas=True)
    missing_clients = text_tokens(repo_local_mcp.get('missing_clients'), split_commas=True)
    labels = ['present={}'.format(', '.join(present_clients) or '(none)')]
    if current_clients and current_clients != present_clients:
        labels.append('current={}'.format(', '.join(current_clients)))
    if drifted_clients:
        labels.append('drifted={}'.format(', '.join(drifted_clients)))
    if missing_clients:
        labels.append('missing={}'.format(', '.join(missing_clients)))
    if not bool(repo_local_mcp.get('verification_available')) and text_token(
        repo_local_mcp.get('verification_error')
    ):
        labels.append('verification=unavailable')
    return '; '.join(labels)


def _repo_local_mcp_lines(repo_local_mcp: Mapping[str, object]) -> List[str]:
    remediation = mapping_list(repo_local_mcp.get('remediation'))
    if not remediation:
        return []
    lines: List[str] = []
    for entry in remediation[:2]:
        command = text_token(entry.get('command'))
        message = text_token(entry.get('message'))
        kind = text_token(entry.get('kind'))
        if not command:
            continue
        if kind == 'sync-repo-local-mcp':
            lines.append(f'Repo-local MCP repair: {command}')
            continue
        if kind == 'check-repo-local-mcp':
            lines.append(f'Repo-local MCP check: {command}')
            continue
        if message:
            lines.append(f'{message}: {command}')
        else:
            lines.append(command)
    return lines


def _mcp_runtime_lines(mcp_runtime: Mapping[str, object]) -> List[str]:
    stale_servers = int_token(mcp_runtime.get('stale_servers'))
    if not stale_servers:
        return []
    servers = mapping_list(mcp_runtime.get('servers'))
    names = [
        text_token(server.get('server_name'))
        for server in servers
        if bool(server.get('stale')) and text_token(server.get('server_name'))
    ]
    return [f'Stale MCP servers: {_preview_tokens(names) if names else stale_servers}']


def _preview_tokens(values: Sequence[str], limit: int = _PATH_PREVIEW_LIMIT) -> str:
    items = [token for token in values if text_token(token)]
    if not items:
        return '(none)'
    preview = items[:limit]
    rendered = ', '.join(preview)
    if len(items) > limit:
        rendered = f'{rendered}, +{len(items) - limit} more'
    return rendered


def _path_name(path_value: object) -> str:
    token = text_token(path_value)
    if not token:
        return 'unknown'
    return Path(token).resolve().name or token


def _short_sha(value: object) -> str:
    token = text_token(value)
    return token[:12] if token else ''
