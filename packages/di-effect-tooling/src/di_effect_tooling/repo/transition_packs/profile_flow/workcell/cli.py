"""Transition workcell CLI.

Responsibility: expose the compact transition workcell as a first-class command-plane payload.
Usage: invoke through ``di-effect repo transition workcell --profile profile.json``.
Boundary: presentation only; no provider execution, provider persistence, mutation, or rollback.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_contracts.repo.transitions.runtime.context.workcells import (
    transition_workcell_summary_lines,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.explain import TRANSITION_PROFILE_KIND_AUTO
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    TRANSITION_EXECUTION_LEVELS,
)
from di_effect_tooling.repo.transition_packs.profile_flow.running import run_transition_profile_path
from di_effect_tooling.repo.transition_packs.profile_flow.running import transition_context_capsule
from di_effect_tooling.repo.transition_packs.profile_flow.running import (
    transition_context_capsule_summary_lines,
)
from di_effect_tooling.repo.transition_packs.profile_flow.workcell.advice import (
    transition_advice_card,
)
from di_effect_tooling.repo.transition_packs.profile_flow.workcell.advice import (
    transition_advice_summary_lines,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.workcell')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition workcell command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    try:
        payload = run_transition_profile_path(
            Path(namespace.profile),
            kind=namespace.kind,
            pack_id=namespace.pack,
            mode=namespace.mode,
            effect_level=namespace.effect_level,
            filesystem_runtime=namespace.filesystem_runtime,
        )
    except (OSError, TypeError, ValueError) as exc:
        _emit_error('transition workcell invalid', exc)
        return 2
    output_payload = _output_payload(payload, capsule=namespace.capsule, advice=namespace.advice)
    if namespace.output == 'summary':
        lines = _summary_lines(
            payload,
            output_payload,
            capsule=namespace.capsule,
            advice=namespace.advice,
        )
        sys.stdout.write('\n'.join(lines))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(output_payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    if payload.get('status') == 'blocked':
        if namespace.allow_blocked:
            return 0
        return 1
    if payload.get('status') != 'succeeded' and not namespace.allow_warnings:
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _output_payload(
    payload: Mapping[str, object],
    *,
    capsule: bool,
    advice: bool,
) -> Mapping[str, object]:
    if advice:
        return transition_advice_card(payload)
    if capsule:
        return transition_context_capsule(payload)
    return _mapping(payload.get('transition_workcell'))


def _summary_lines(
    payload: Mapping[str, object],
    output_payload: Mapping[str, object],
    *,
    capsule: bool,
    advice: bool,
) -> Sequence[str]:
    if advice:
        return transition_advice_summary_lines(payload)
    if capsule:
        return transition_context_capsule_summary_lines(payload)
    return transition_workcell_summary_lines(output_payload)


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Emit the compact transition workcell for agent and human handoff.',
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
        default='',
        choices=('', *TRANSITION_EXECUTION_LEVELS),
        help='Controlled transaction effect level.',
    )
    parser.add_argument(
        '--filesystem-runtime',
        action='store_true',
        help='For apply, run explicit local proof/evidence/chronicle/projection closure.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    view_group = parser.add_mutually_exclusive_group()
    view_group.add_argument(
        '--capsule',
        action='store_true',
        help='Emit the smaller agent-facing transition context capsule.',
    )
    view_group.add_argument(
        '--advice',
        action='store_true',
        help='Emit the bounded actionable advice card from local advice refs.',
    )
    parser.add_argument(
        '--allow-warnings',
        action='store_true',
        help='Return zero even when diagnostics prevent run construction.',
    )
    parser.add_argument(
        '--allow-blocked',
        action='store_true',
        help='Return zero when the controlled transaction blocks before side effects.',
    )
    return parser


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _emit_error(reason: str, exc: BaseException) -> None:
    sys.stderr.write(
        json.dumps(
            {'status': 'failed', 'reason': reason, 'error': str(exc)},
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')
