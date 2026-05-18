"""Transition readiness CLI.

Responsibility: expose current dual-rail runtime readiness through one read-only command-plane
surface.
Usage: invoke through ``di-effect repo transition readiness``.
Boundary: presentation only; no profile execution, proof IO, provider execution, persistence, or
mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_capsule_payload,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_capsule_summary_lines,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_payload,
)
from di_effect_tooling.repo.transition_packs.readiness.projection import (
    transition_readiness_summary_lines,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.readiness')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition readiness command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    payload = (
        transition_readiness_capsule_payload(
            rail=namespace.rail or '',
            pack_id=namespace.pack or '',
            slice_id=namespace.slice or '',
        )
        if namespace.capsule
        else transition_readiness_payload(
            rail=namespace.rail or '',
            pack_id=namespace.pack or '',
        )
    )
    if namespace.output == 'summary':
        lines = (
            transition_readiness_capsule_summary_lines(payload)
            if namespace.capsule
            else transition_readiness_summary_lines(payload)
        )
        sys.stdout.write('\n'.join(lines))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    if namespace.pack and not (payload.get('packs') or payload.get('pack_refs')):
        return 1
    if namespace.slice and payload.get('status') == 'warning':
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Report current dual-rail transition runtime readiness without executing it.',
    )
    parser.add_argument(
        '--rail',
        choices=('governance', 'capability'),
        help='Only report readiness for one rail.',
    )
    parser.add_argument(
        '--pack',
        help='Only report readiness for one pack id.',
    )
    parser.add_argument(
        '--slice',
        help='Select one readiness next-slice id when emitting a capsule.',
    )
    parser.add_argument(
        '--capsule',
        action='store_true',
        help='Emit the compact next-slice capsule instead of the full readiness payload.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    return parser
