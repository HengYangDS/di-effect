"""Transition profile template CLI.

Responsibility: expose static shared TransitionProfile template rendering.
Usage: invoke through ``di-effect repo transition profile-template --pack data-pipeline``.
Boundary: presentation only; no filesystem writes, scanning, proof execution, provider execution,
Chronicle writing, projection publishing, or mutation.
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
from di_effect_tooling.repo.transition_packs.scenarios import TRANSITION_PROFILE_SCENARIOS
from di_effect_tooling.repo.transition_packs.templates import build_transition_profile_template
from di_effect_tooling.repo.transition_packs.templates import (
    transition_profile_template_summary_lines,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.profile-template')

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition profile template command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    try:
        payload = build_transition_profile_template(
            pack_id=namespace.pack,
            rail=namespace.rail,
            scenario=namespace.scenario,
            profile_id=namespace.profile_id,
            mode=namespace.mode,
            root_refs=namespace.root,
            subject_refs=namespace.subject,
            proof_set_ids=namespace.proof,
            command_refs=namespace.command,
            evidence_sink_refs=namespace.evidence,
            allowed_interventions=namespace.intervention,
        )
    except (TypeError, ValueError) as exc:
        _emit_error('transition profile template invalid', exc)
        return 2
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(transition_profile_template_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Render a shared transition profile template from a current pack.',
    )
    parser.add_argument('--pack', default='', help='Current transition pack id.')
    parser.add_argument(
        '--rail',
        default='',
        choices=('', 'governance', 'capability'),
        help='Current transition rail; selects a pack when only one pack matches.',
    )
    parser.add_argument('--profile-id', default='', help='Profile id to render.')
    parser.add_argument(
        '--scenario',
        default='',
        choices=('', *TRANSITION_PROFILE_SCENARIOS),
        help='Current-LTS scenario preset.',
    )
    parser.add_argument(
        '--mode',
        default='',
        choices=('', 'observe', 'advise'),
        help='Gate A profile mode.',
    )
    parser.add_argument('--root', action='append', default=[], help='Root ref; may be repeated.')
    parser.add_argument(
        '--subject',
        action='append',
        default=[],
        help='Subject ref; may be repeated.',
    )
    parser.add_argument(
        '--proof',
        action='append',
        default=[],
        help='Proof set id; may be repeated.',
    )
    parser.add_argument(
        '--command',
        action='append',
        default=[],
        help='Proof command ref; may be repeated.',
    )
    parser.add_argument(
        '--evidence',
        action='append',
        default=[],
        help='Evidence sink ref; may be repeated.',
    )
    parser.add_argument(
        '--intervention',
        action='append',
        default=[],
        help='Allowed intervention; may be repeated.',
    )
    parser.add_argument(
        '--output',
        default='json',
        choices=('json', 'summary'),
        help='Output format.',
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
