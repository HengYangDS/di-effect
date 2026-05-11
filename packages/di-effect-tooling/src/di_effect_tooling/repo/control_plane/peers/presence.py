"""Peer-presence summary projection for the control plane."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence

from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.numbers import optional_int_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.control_plane.checkout import same_worktree_root
from di_effect_tooling.repo.control_plane.presence import normalize_presence_projection
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_fields,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_present,
)
from di_effect_tooling.repo.task_branch.identity import TASK_ID_RE

# ============================================================================
# Types and Constants
# ============================================================================

_TEXT_TOKENS = partial(text_tokens, split_commas=True)

# ============================================================================
# Public API
# ============================================================================


def build_peer_presence_summary(
    heartbeats: Sequence[Mapping[str, Any]],
    *,
    current_checkout: Mapping[str, Any],
    stale_after_seconds: int = 120,
) -> Dict[str, Any]:
    """Return the canonical peer-projection summary for one convergence snapshot."""
    current_checkout_root = text_token(current_checkout.get('checkout_root'))
    current_primary_root = text_token(current_checkout.get('primary_root'))
    current_head_sha = text_token(current_checkout.get('checkout_head_sha'))
    agents: List[Dict[str, Any]] = []
    active_peers = 0
    stale_peers = 0
    stale_head_peers = 0
    warnings: List[str] = []
    for raw_heartbeat in heartbeats:
        heartbeat = dict(raw_heartbeat) if isinstance(raw_heartbeat, Mapping) else {}
        agent_id = text_token(heartbeat.get('agent_id'))
        if not agent_id:
            continue
        normalize_presence_projection(heartbeat)
        checkout_metadata = canonical_checkout_metadata(heartbeat)
        age_seconds = optional_int_token(heartbeat.get('age_seconds')) or 0
        is_stale = age_seconds > stale_after_seconds
        if is_stale:
            stale_peers += 1
        else:
            active_peers += 1
        peer_head_sha = text_token(checkout_metadata.get('checkout_head_sha'))
        shares_checkout_with_current = same_worktree_root(
            checkout_metadata.get('checkout_root'),
            current_checkout_root,
        )
        head_status = _peer_checkout_head_status(
            current_head_sha=current_head_sha,
            peer_head_sha=peer_head_sha,
            shares_checkout_with_current=shares_checkout_with_current,
        )
        if head_status == 'stale' and not is_stale:
            stale_head_peers += 1
        peer_source = dict(heartbeat)
        peer_source.update(checkout_metadata)
        peer_source.update(
            {
                'agent_id': agent_id,
                'age_seconds': age_seconds,
                'stale': is_stale,
                'observed_ts': heartbeat.get('observed_ts') or heartbeat.get('ts'),
                'checkout_head_sha': peer_head_sha,
                'checkout_head_status': head_status,
                'shares_checkout_with_current': shares_checkout_with_current,
                'checkout_head_matches_current': head_status == 'current',
                'shares_primary_root_with_current': same_worktree_root(
                    checkout_metadata.get('primary_root'),
                    current_primary_root,
                ),
            }
        )
        peer_payload: Dict[str, Any] = project_mapping(peer_source, _PEER_PRESENCE_FIELDS)
        _apply_activation_control_plane_projection(peer_payload, heartbeat)
        if (
            peer_payload['kind'] == 'pulse'
            and not peer_payload['active_task_ids']
            and not peer_payload['coordination_task_ids']
            and not peer_payload['active_subject_ids']
            and not peer_payload['coordination_subject_ids']
        ):
            warnings.append(
                f'Pulse for {agent_id} does not project any canonical task or scope fields.'
            )
        if is_stale:
            warnings.append(
                f'Peer {agent_id} heartbeat stale ({age_seconds}s); this agent may be operating on stale memory.'
            )
        if (
            current_primary_root
            and peer_payload['primary_root']
            and not peer_payload['shares_primary_root_with_current']
        ):
            warnings.append(
                'Peer {} publishes primary root {}, which differs from current {}.'.format(
                    agent_id,
                    peer_payload['primary_root'],
                    current_primary_root,
                )
            )
        if (
            peer_payload['shares_checkout_with_current']
            and current_head_sha
            and peer_payload['checkout_head_sha']
            and peer_payload['checkout_head_status'] == 'stale'
        ):
            warnings.append(
                'Peer {} heartbeat was recorded at HEAD {}, but current checkout HEAD is {}; '
                'this agent may be operating on stale repository truth.'.format(
                    agent_id,
                    peer_payload['checkout_head_sha'],
                    current_head_sha,
                )
            )
        agents.append(peer_payload)
    agents.sort(key=lambda item: str(item.get('agent_id') or '').strip())
    if agents and not active_peers:
        warnings.append(
            'All tracked peer heartbeats are stale; multi-agent coordination may be operating on stale memory.'
        )
    return {
        'agents': agents,
        'active_peers': active_peers,
        'stale_peers': stale_peers,
        'stale_head_peers': stale_head_peers,
        'warnings': text_tokens(warnings),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _peer_checkout_head_status(
    *,
    current_head_sha: str,
    peer_head_sha: str,
    shares_checkout_with_current: bool,
) -> str:
    if not shares_checkout_with_current:
        return 'different-checkout'
    if not current_head_sha or not peer_head_sha:
        return 'unknown'
    return 'current' if current_head_sha == peer_head_sha else 'stale'


def _apply_activation_control_plane_projection(
    payload: Dict[str, Any],
    source: Mapping[str, Any],
) -> None:
    if not activation_control_plane_present(source):
        return
    payload.update(
        activation_control_plane_fields(
            source,
            activation_source=source.get('activation_source'),
        )
    )


def _normalize_task_ids(value: object) -> List[str]:
    normalized: List[str] = []
    for token in text_tokens(value, split_commas=True):
        if not TASK_ID_RE.match(token):
            continue
        normalized.append(token)
    return normalized


def _normalize_context_refs(value: object) -> List[str]:
    normalized: List[str] = []
    seen = set()
    for token in text_tokens(value, split_commas=True):
        item = token.replace('\\', '/')
        if not item or item in seen:
            continue
        seen.add(item)
        normalized.append(item)
    return normalized


# ============================================================================
# Module State
# ============================================================================

_PEER_PRESENCE_FIELDS = (
    projection_field('agent_id', normalizer=text_token, default='unknown'),
    *projection_fields(('kind', 'stage'), normalizer=text_token, default=''),
    projection_field('age_seconds', normalizer=lambda value: optional_int_token(value) or 0),
    projection_field('stale', normalizer=bool, default=False),
    projection_field('active_task_ids', normalizer=_normalize_task_ids, default=[]),
    projection_field('coordination_task_ids', normalizer=_normalize_task_ids, default=[]),
    projection_field('active_subject_ids', normalizer=_TEXT_TOKENS, default=[]),
    projection_field('coordination_subject_ids', normalizer=_TEXT_TOKENS, default=[]),
    projection_field('active_context_refs', normalizer=_normalize_context_refs, default=[]),
    projection_field('coordination_context_refs', normalizer=_normalize_context_refs, default=[]),
    *projection_fields(
        (
            'observed_event_id',
            'observed_ts',
            'provider',
            'model',
            'capabilities',
            'directive_id',
        ),
        normalizer=text_token,
        default='',
    ),
    projection_field('directive_revision', normalizer=lambda value: optional_int_token(value) or 0),
    *projection_fields(
        (
            'changed_scope_authority',
            'governance_facts_manifest',
            'active_skill_manifest',
            'checkout_root',
            'checkout_branch',
            'checkout_head_sha',
            'checkout_head_status',
            'checkout_kind',
            'primary_root',
            'primary_expected_branch',
            'expected_checkout_root',
        ),
        normalizer=text_token,
        default='',
    ),
    *projection_fields(
        (
            'shares_checkout_with_current',
            'checkout_head_matches_current',
            'shares_primary_root_with_current',
        ),
        normalizer=bool,
        default=False,
    ),
)
