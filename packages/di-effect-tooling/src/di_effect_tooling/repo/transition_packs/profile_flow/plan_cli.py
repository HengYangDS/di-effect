"""Transition plan CLI.

Responsibility: expose provider-neutral planning from transition profiles.
Usage: invoke through ``di-effect repo transition plan --profile profile.json``.
Boundary: planning presentation only; no proof execution, provider execution, IO, persistence, or
mutation.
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
from di_effect_tooling.repo.transition_packs.profile_flow.planning import (
    build_transition_plan_result,
)
from di_effect_tooling.repo.transition_packs.profile_flow.planning import (
    transition_plan_summary_lines,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.plan')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition plan command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    try:
        payload, plan = build_transition_plan_result(
            Path(namespace.profile),
            kind=namespace.kind,
            pack_id=namespace.pack,
            mode=namespace.mode,
        )
    except (OSError, TypeError, ValueError) as exc:
        _emit_error('transition plan invalid', exc)
        return 2
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(transition_plan_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    if plan is None and not namespace.allow_warnings:
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Build a provider-neutral transition plan without running it.',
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
    parser.add_argument('--pack', default='', help='Current transition pack id override.')
    parser.add_argument(
        '--mode',
        default='',
        choices=('', 'observe', 'advise'),
        help='Gate B plan mode override.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    parser.add_argument(
        '--allow-warnings',
        action='store_true',
        help='Return zero even when diagnostics prevent plan construction.',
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
