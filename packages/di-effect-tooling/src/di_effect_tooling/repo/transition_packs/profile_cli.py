"""Transition profile explanation CLI.

Responsibility: expose static Gate A profile explanation as a command-plane callable.
Usage: invoke through ``di-effect repo transition explain-profile --profile profile.json``.
Boundary: presentation only; no scanning, proof execution, evidence writing, Chronicle writing,
provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.explain import TRANSITION_PROFILE_KIND_AUTO
from di_effect_tooling.repo.transition_packs.explain import explain_profile_path
from di_effect_tooling.repo.transition_packs.explain import transition_profile_explain_summary_lines

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.explain-profile')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition profile explanation command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    try:
        payload = explain_profile_path(
            Path(namespace.profile),
            kind=namespace.kind,
            pack_id=namespace.pack,
        )
    except (OSError, TypeError, ValueError) as exc:
        _emit_error('transition profile invalid', exc)
        return 2
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(transition_profile_explain_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    if namespace.strict and payload.get('status') != 'ready':
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Explain a governance or capability transition profile without running it.',
    )
    parser.add_argument(
        '--profile',
        required=True,
        help='Path to an external governance or shared transition profile.',
    )
    parser.add_argument(
        '--kind',
        default=TRANSITION_PROFILE_KIND_AUTO,
        choices=(TRANSITION_PROFILE_KIND_AUTO, 'external-governance', 'transition-profile'),
        help='Profile file kind.',
    )
    parser.add_argument(
        '--pack',
        default='',
        help='Current transition pack id for shared capability profiles.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    parser.add_argument(
        '--strict',
        action='store_true',
        help='Return non-zero when static profile diagnostics report warnings.',
    )
    return parser


def _emit_error(reason: str, exc: BaseException) -> None:
    sys.stderr.write(
        json.dumps(
            {'status': 'failed', 'reason': reason, 'error': str(exc)},
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')
