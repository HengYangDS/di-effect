"""Transition profile check CLI.

Responsibility: expose low-token static profile readiness checks.
Usage: invoke through ``di-effect repo transition profile-check --profile profile.json``.
Boundary: presentation only; no scanning, proof execution, provider execution, persistence, or
mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.transition_packs.explain import TRANSITION_PROFILE_KIND_AUTO
from di_effect_tooling.repo.transition_packs.explain import explain_profile_path

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PROFILE_CHECK_SCHEMA_VERSION = 'di-effect.transition-profile.check.v1'

# ============================================================================
# Definition Bindings
# ============================================================================

_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.transition.profile-check')

# ============================================================================
# Public API
# ============================================================================


def profile_check_payload(explanation: Mapping[str, object]) -> Mapping[str, object]:
    """Return a compact check payload from one static profile explanation."""
    selected = _mapping(explanation.get('selected'))
    diagnostics = _mapping(explanation.get('diagnostics'))
    capability_contract = _capability_contract_ref(
        _mapping(explanation.get('capability_contract'))
        or _mapping(diagnostics.get('capability_contract'))
    )
    return {
        'schema_version': TRANSITION_PROFILE_CHECK_SCHEMA_VERSION,
        'status': explanation.get('status') or diagnostics.get('status') or 'unknown',
        'profile_kind': explanation.get('profile_kind') or '',
        'profile_path': explanation.get('profile_path') or '',
        'selected': {
            'profile_id': selected.get('profile_id') or '',
            'rail': selected.get('rail') or '',
            'pack_id': selected.get('pack_id') or '',
            'mode': selected.get('mode') or '',
            'subject_refs': selected.get('subject_refs') or [],
        },
        'capability_contract': capability_contract,
        'diagnostics': diagnostics,
        'next_actions': list(_tokens(explanation.get('next_actions'))),
    }


def profile_check_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable profile check lines."""
    selected = _mapping(payload.get('selected'))
    diagnostics = _mapping(payload.get('diagnostics'))
    warnings = _tokens(diagnostics.get('warnings'))
    lines = [
        'schema: {}'.format(
            payload.get('schema_version') or TRANSITION_PROFILE_CHECK_SCHEMA_VERSION
        ),
        'status: {}'.format(payload.get('status') or 'unknown'),
        'profile: {} rail={} pack={} mode={}'.format(
            selected.get('profile_id') or 'profile.default',
            selected.get('rail') or '-',
            selected.get('pack_id') or '-',
            selected.get('mode') or 'observe',
        ),
    ]
    if warnings:
        lines.append('warnings: {}'.format('; '.join(warnings)))
    contract = _mapping(payload.get('capability_contract'))
    if contract:
        lines.append('contract: {}'.format(contract.get('contract_id') or '-'))
    actions = _tokens(payload.get('next_actions'))
    if actions:
        lines.append(f'next: {actions[0]}')
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Check a transition profile without running it.',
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
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    parser.add_argument(
        '--allow-warnings',
        action='store_true',
        help='Return zero even when diagnostics contain warnings.',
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


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _capability_contract_ref(contract: Mapping[str, object]) -> Mapping[str, object]:
    if not contract:
        return {}
    authoring_contract = _mapping(contract.get('authoring_contract'))
    authoring_flow = _mapping(contract.get('authoring_flow'))
    return {
        'contract_id': contract.get('contract_id') or '',
        'runtime_plan_boundary': contract.get('runtime_plan_boundary') or '',
        'runtime_plan_lowering_refs': list(
            _tokens(authoring_flow.get('runtime_plan_lowering_refs'))
        ),
        'authoring_stages': list(_tokens(authoring_flow.get('stages'))),
        'proof_set_ids': list(_tokens(contract.get('proof_set_ids'))),
        'evidence_sink_refs': list(_tokens(contract.get('evidence_sink_refs'))),
        'required_profile_fields': list(
            _tokens(
                contract.get('required_profile_fields')
                or authoring_contract.get('required_profile_fields')
            )
        ),
    }


def _tokens(value: object) -> tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)


# ============================================================================
# Main
# ============================================================================


def main(
    args: Sequence[str] | None = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the transition profile check command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    try:
        explanation = explain_profile_path(
            Path(namespace.profile),
            kind=namespace.kind,
            pack_id=namespace.pack,
        )
    except (OSError, TypeError, ValueError) as exc:
        _emit_error('transition profile check invalid', exc)
        return 2
    payload = profile_check_payload(explanation)
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(profile_check_summary_lines(payload)))
        sys.stdout.write('\n')
    else:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    if payload.get('status') != 'ready' and not namespace.allow_warnings:
        return 1
    return 0
