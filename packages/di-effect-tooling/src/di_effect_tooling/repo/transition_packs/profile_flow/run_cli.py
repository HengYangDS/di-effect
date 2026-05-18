"""Controlled transition run CLI.

Responsibility: expose controlled transition transaction projections.
Usage: invoke through ``di-effect repo transition run --profile profile.json``.
Boundary: controlled run presentation plus explicit local filesystem runtime only; no provider
execution, provider persistence, rollback, or mutation.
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
from di_effect_tooling.repo.transition_packs.profile_flow.running import run_transition_profile_path
from di_effect_tooling.repo.transition_packs.profile_flow.running import (
    transition_run_summary_lines,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.run')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the controlled transition run command."""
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
        _emit_error('transition run invalid', exc)
        return 2
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(transition_run_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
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


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description=(
            'Run a controlled transition transaction; apply requires explicit local filesystem '
            'runtime and never executes providers or mutation.'
        ),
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
        help='Controlled run mode override.',
    )
    parser.add_argument(
        '--effect-level',
        default='',
        choices=('', *TRANSITION_EXECUTION_LEVELS),
        help='Controlled transaction effect level.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    parser.add_argument(
        '--filesystem-runtime',
        action='store_true',
        help=(
            'For --effect-level advise/apply, run explicit local filesystem adapters and write '
            'local evidence/chronicle/projection JSON.'
        ),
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


def _emit_error(reason: str, exc: BaseException) -> None:
    sys.stderr.write(
        json.dumps(
            {'status': 'failed', 'reason': reason, 'error': str(exc)},
            indent=2,
            sort_keys=True,
        )
    )
    sys.stderr.write('\n')
