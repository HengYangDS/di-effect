"""Python 3.12 epoch readiness CLI surface."""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from di_effect_governance.epoch.python312 import PYTHON312_EPOCH_READINESS_REPORT_REF
from di_effect_governance.epoch.python312 import build_python312_epoch_readiness
from di_effect_governance.epoch.python312 import python312_epoch_summary_lines
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping

# ============================================================================
# Definition Bindings
# ============================================================================

_DEFAULT_COMMAND_NAME = 'di-effect repo epoch python312-readiness'

# ============================================================================
# Public API
# ============================================================================


def main(
    args: Sequence[str] | None = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the Python 3.12 epoch readiness command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    root = Path(namespace.root).resolve()
    payload = build_python312_epoch_readiness(root)
    if namespace.record:
        output_path = root / Path(namespace.report_ref)
        write_json_mapping(output_path, payload, ensure_parent=True, sort_keys=True)
    if namespace.output == 'summary':
        sys.stdout.write('\n'.join(python312_epoch_summary_lines(payload)))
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
        description='Emit a read-only Python 3.12 epoch activation readiness record.',
    )
    parser.add_argument(
        '--root',
        default='.',
        help='Repository root to inspect.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('json', 'summary'),
        help='Output format.',
    )
    parser.add_argument(
        '--record',
        action='store_true',
        help='Write the readiness record to the coordination artifact path.',
    )
    parser.add_argument(
        '--report-ref',
        default=PYTHON312_EPOCH_READINESS_REPORT_REF,
        help='Repo-relative readiness report path used with --record.',
    )
    return parser
