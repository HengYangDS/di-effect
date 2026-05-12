"""Agent coordination and pulse management logic.

Responsibility: implement heartbeat emission and stale agent detection.
Usage: import from common agent runtime or Control Plane sync logic.
Boundary: local filesystem coordination only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_compat.stdlib.pathlib import unlink_missing_ok
from di_effect_core.events.agent import AgentPulse
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping
from di_effect_tooling.process.control_plane_authority import (
    clear_noncanonical_changed_manifest_fields,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.changed_scope.control_plane_env import (
    canonical_changed_scope_authority,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_fields,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_present,
)
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    clear_activation_control_plane_fields,
)
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

PULSE_DIR_REL = Path('var/tools/control_plane/pulses')
STALE_AGENT_THRESHOLD_SECONDS = 300.0  # 5 minutes

# ============================================================================
# Public API
# ============================================================================


def emit_agent_pulse(
    agent_id: str,
    *,
    stage: str,
    subject_ids: Optional[List[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
    root: Optional[Path] = None,
) -> Path:
    """Emit one standardized agent heartbeat pulse."""
    effective_root = root or repo_root()
    normalized_metadata = _normalized_pulse_metadata(metadata)
    pulse = AgentPulse(
        agent_id=agent_id,
        pid=os.getpid(),
        stage=stage,
        timestamp=int(time.time()),
        subject_ids=subject_ids or [],
        metadata=normalized_metadata,
    )

    payload = {
        'agent_id': pulse.agent_id,
        'pid': pulse.pid,
        'stage': pulse.stage,
        'timestamp': pulse.timestamp,
        'subject_ids': pulse.subject_ids,
        'metadata': pulse.metadata,
    }
    return write_json_mapping_output(
        effective_root,
        PULSE_DIR_REL / f'{agent_id}.json',
        payload,
        indent=2,
        sort_keys=True,
    )


def list_active_pulses(root: Optional[Path] = None) -> List[AgentPulse]:
    """Return a list of all current agent pulses from disk."""
    effective_root = root or repo_root()
    pulse_dir = effective_root / PULSE_DIR_REL
    if not pulse_dir.is_dir():
        return []

    pulses = []
    for path in pulse_dir.glob('*.json'):
        payload = mapping_or_empty(load_optional_json_mapping(path))
        if not payload:
            continue
        try:
            pulses.append(
                AgentPulse(
                    agent_id=str(payload.get('agent_id') or ''),
                    pid=int_token(payload.get('pid')),
                    stage=str(payload.get('stage') or 'unknown'),
                    timestamp=int_token(payload.get('timestamp')),
                    subject_ids=string_sequence(payload.get('subject_ids')),
                    metadata=mapping_or_empty(payload.get('metadata')),
                )
            )
        except (ValueError, TypeError):
            continue
    return pulses


def prune_stale_pulses(root: Optional[Path] = None) -> int:
    """Remove pulse files for agents that have timed out."""
    effective_root = root or repo_root()
    pulse_dir = effective_root / PULSE_DIR_REL
    if not pulse_dir.is_dir():
        return 0

    now = time.time()
    pruned_count = 0
    for path in pulse_dir.glob('*.json'):
        payload = mapping_or_empty(load_optional_json_mapping(path))
        if not payload:
            continue

        timestamp = int_token(payload.get('timestamp'))
        if now - timestamp > STALE_AGENT_THRESHOLD_SECONDS:
            unlink_missing_ok(path)
            pruned_count += 1

    return pruned_count


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_pulse_metadata(metadata: Optional[Mapping[str, object]]) -> Dict[str, object]:
    payload = mapping_or_empty(metadata)
    authority = canonical_changed_scope_authority(
        authority=payload.get('changed_scope_authority'),
        governance_facts_manifest=payload.get('governance_facts_manifest'),
    )
    if authority:
        payload['changed_scope_authority'] = authority
    else:
        payload.pop('changed_scope_authority', None)
    if activation_control_plane_present(payload):
        payload.update(
            activation_control_plane_fields(
                payload,
                activation_source=payload.get('activation_source'),
            )
        )
    else:
        clear_activation_control_plane_fields(payload)
    clear_noncanonical_changed_manifest_fields(payload)
    return payload
