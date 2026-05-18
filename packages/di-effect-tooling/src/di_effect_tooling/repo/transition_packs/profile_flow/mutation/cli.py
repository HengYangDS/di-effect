"""Transition mutation preflight CLI.

Responsibility: expose fail-closed mutation readiness for transition profiles.
Usage: invoke through ``di-effect repo transition mutation-preflight --profile profile.json``.
Boundary: presentation only; no mutation, rollback, provider execution, persistence, or IO.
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
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    TRANSITION_EXECUTION_LEVELS,
)
from di_effect_tooling.repo.transition_packs.profile_flow.mutation.preflight import (
    DEFAULT_MUTATION_PREFLIGHT_EFFECT_LEVEL,
)
from di_effect_tooling.repo.transition_packs.profile_flow.mutation.preflight import (
    build_transition_mutation_preflight_path,
)
from di_effect_tooling.repo.transition_packs.profile_flow.mutation.preflight import (
    transition_mutation_preflight_summary_lines,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.mutation-preflight')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition mutation preflight command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    try:
        payload = build_transition_mutation_preflight_path(
            Path(namespace.profile),
            kind=namespace.kind,
            pack_id=namespace.pack,
            mode=namespace.mode,
            effect_level=namespace.effect_level,
            filesystem_runtime=namespace.filesystem_runtime,
        )
    except (OSError, TypeError, ValueError) as exc:
        _emit_error('transition mutation preflight invalid', exc)
        return 2
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(transition_mutation_preflight_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    if payload.get('status') == 'blocked' and not namespace.allow_blocked:
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Report fail-closed mutation readiness for one transition profile.',
    )
    parser.add_argument('--profile', required=True, help='Path to a transition profile.')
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
        help='Controlled run mode override.',
    )
    parser.add_argument(
        '--effect-level',
        default=DEFAULT_MUTATION_PREFLIGHT_EFFECT_LEVEL,
        choices=TRANSITION_EXECUTION_LEVELS,
        help='Effect level to preflight.',
    )
    parser.add_argument(
        '--filesystem-runtime',
        action='store_true',
        help='Check apply readiness with the explicit local filesystem runtime closure.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    parser.add_argument(
        '--allow-blocked',
        action='store_true',
        help='Return zero when mutation readiness is blocked.',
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
