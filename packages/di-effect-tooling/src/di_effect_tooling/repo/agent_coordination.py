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
from typing import List
from typing import Optional

from di_effect_core.events.agent import AgentPulse
from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PULSE_DIR_REL',
    'STALE_AGENT_THRESHOLD_SECONDS',
    'emit_agent_pulse',
    'list_active_pulses',
    'prune_stale_pulses',
]

# ============================================================================
# Types and Constants
# ============================================================================

PULSE_DIR_REL = Path('var/tools/agents/pulses')
STALE_AGENT_THRESHOLD_SECONDS = 300.0  # 5 minutes

# ============================================================================
# Public API
# ============================================================================


def emit_agent_pulse(
    agent_id: str,
    *,
    stage: str,
    claim_ids: Optional[List[str]] = None,
    metadata: Optional[dict] = None,
    root: Optional[Path] = None,
) -> Path:
    """Emit one standardized agent heartbeat pulse.

    Args:
        agent_id (str): Unique identity of the agent.
        stage (str): Current governance stage.
        claim_ids (Optional[List[str]]): Active task claims.
        metadata (Optional[dict]): Supplemental metadata.
        root (Optional[Path]): Repository root.

    Returns:
        Path: The written pulse file path.
    """
    effective_root = root or repo_root()
    pulse_dir = effective_root / PULSE_DIR_REL
    pulse_dir.mkdir(parents=True, exist_ok=True)

    pulse = AgentPulse(
        agent_id=agent_id,
        pid=os.getpid(),
        stage=stage,
        timestamp=int(time.time()),
        claim_ids=claim_ids or [],
        metadata=metadata or {},
    )

    target_path = pulse_dir / f'{agent_id}.json'
    # Convert AgentPulse to dict for serialization
    # In foundation stage, we use a simple dict mapping
    payload = {
        'agent_id': pulse.agent_id,
        'pid': pulse.pid,
        'stage': pulse.stage,
        'timestamp': pulse.timestamp,
        'claim_ids': pulse.claim_ids,
        'metadata': pulse.metadata,
    }

    write_json_mapping(target_path, payload, indent=2, sort_keys=True)
    return target_path


def list_active_pulses(root: Optional[Path] = None) -> List[AgentPulse]:
    """Return a list of all current agent pulses from disk.

    Args:
        root (Optional[Path]): Repository root.

    Returns:
        List[AgentPulse]: List of loaded pulses.
    """
    effective_root = root or repo_root()
    pulse_dir = effective_root / PULSE_DIR_REL
    if not pulse_dir.is_dir():
        return []

    pulses = []
    for path in pulse_dir.glob('*.json'):
        payload = load_optional_json_mapping(path)
        if not payload:
            continue
        try:
            pulses.append(
                AgentPulse(
                    agent_id=str(payload.get('agent_id') or ''),
                    pid=int(payload.get('pid') or 0),
                    stage=str(payload.get('stage') or 'unknown'),
                    timestamp=int(payload.get('timestamp') or 0),
                    claim_ids=list(payload.get('claim_ids') or []),
                    metadata=dict(payload.get('metadata') or {}),
                )
            )
        except (ValueError, TypeError):
            continue
    return pulses


def prune_stale_pulses(root: Optional[Path] = None) -> int:
    """Remove pulse files for agents that have timed out.

    Args:
        root (Optional[Path]): Repository root.

    Returns:
        int: Number of pulses pruned.
    """
    effective_root = root or repo_root()
    pulse_dir = effective_root / PULSE_DIR_REL
    if not pulse_dir.is_dir():
        return 0

    now = time.time()
    pruned_count = 0
    for path in pulse_dir.glob('*.json'):
        payload = load_optional_json_mapping(path)
        if not payload:
            continue

        timestamp = int(payload.get('timestamp') or 0)
        if now - timestamp > STALE_AGENT_THRESHOLD_SECONDS:
            try:
                path.unlink()
            except FileNotFoundError:
                continue
            pruned_count += 1

    return pruned_count
