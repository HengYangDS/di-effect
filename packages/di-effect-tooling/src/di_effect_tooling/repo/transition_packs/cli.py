"""Transition pack catalog CLI.

Responsibility: expose the current governance and capability transition packs through one
command-plane callable.
Usage: invoke through ``di-effect repo transition packs``.
Boundary: catalog presentation only; no pack execution, proof IO, provider execution, or mutation.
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
from di_effect_tooling.repo.transition_packs.catalog import transition_pack_catalog_payload
from di_effect_tooling.repo.transition_packs.catalog import transition_pack_summary_lines

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.packs')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition pack catalog command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    payload = transition_pack_catalog_payload(
        rail=namespace.rail or '',
        pack_id=namespace.pack or '',
    )
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(transition_pack_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    if namespace.pack and not payload.get('count'):
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='List current governance and capability transition packs.',
    )
    parser.add_argument(
        '--rail',
        choices=('governance', 'capability'),
        help='Only list packs for one rail.',
    )
    parser.add_argument(
        '--pack',
        help='Only list one pack id.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    return parser
