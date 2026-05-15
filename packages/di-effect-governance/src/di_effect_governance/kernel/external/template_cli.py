"""External governance profile template CLI.

Responsibility: expose starter profile rendering for external project governance.
Usage: invoke through ``di-effect repo governance external-template``.
Boundary: presentation only; no filesystem writes, proof execution, or runtime adapters.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from typing import Optional
from typing import Sequence

from di_effect_governance.kernel.external.templates import (
    build_external_governance_profile_template,
)
from di_effect_governance.kernel.external.templates import (
    external_governance_template_summary_lines,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMMAND_NAME = 'di-effect repo governance external-template'

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the external governance template command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    payload = build_external_governance_profile_template(
        profile_id=namespace.profile_id,
        repo_kind=namespace.repo_kind,
        root_refs=namespace.root,
        subject_ids=namespace.subject,
        owner_surfaces=namespace.owner_surface,
        proof_set_ids=namespace.proof,
        commands=namespace.command,
        evidence_sink_refs=namespace.evidence,
        mode=namespace.mode,
        allowed_interventions=namespace.intervention,
    )
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(external_governance_template_summary_lines(payload)))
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
        description='Render a starter external governance profile JSON payload.',
    )
    parser.add_argument('--profile-id', default='', help='External governance profile id.')
    parser.add_argument('--repo-kind', default='python', help='External project kind.')
    parser.add_argument('--root', action='append', default=[], help='Project root ref.')
    parser.add_argument('--subject', action='append', default=[], help='Governed subject id.')
    parser.add_argument(
        '--owner-surface',
        action='append',
        default=[],
        help='Owner surface for the corresponding subject.',
    )
    parser.add_argument('--proof', action='append', default=[], help='Proof set id.')
    parser.add_argument('--command', action='append', default=[], help='Proof command ref.')
    parser.add_argument('--evidence', action='append', default=[], help='Evidence sink ref.')
    parser.add_argument(
        '--mode',
        default='observe',
        choices=('observe', 'advise'),
        help='Profile mode.',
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
