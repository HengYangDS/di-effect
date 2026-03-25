"""Print one canonical tool-stack default value."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Dict
from typing import Sequence

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_GATE_IMAGE
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_RUNTIME_SERVICE

# ============================================================================
# Config
# ============================================================================

_SUPPORTED_DEFAULTS: Dict[str, str] = {
    'autonomy.ci_service': AUTONOMY_CI_GATE_SERVICE,
    'autonomy.compose_rel': AUTONOMY_COMPOSE_REL,
    'autonomy.gate_image': AUTONOMY_GATE_IMAGE,
    'autonomy.project_name': AUTONOMY_COMPOSE_PROJECT_NAME,
    'autonomy.runtime_service': AUTONOMY_RUNTIME_SERVICE,
}

# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] = ()) -> int:
    """Print one supported tool-stack default value.

    Args:
        argv (Sequence[str]): Optional CLI arguments. Falls back to ``sys.argv[1:]``.

    Returns:
        int: Zero on success, otherwise a usage error code.
    """
    args = list(argv) if argv else list(sys.argv[1:])
    if len(args) != 1:
        emit_line(
            'Usage: python -m di_effect_tooling.repo.print_tool_stack_default <'
            + '|'.join(sorted(_SUPPORTED_DEFAULTS))
            + '>'
        )
        return 2
    key = str(args[0]).strip()
    value = _SUPPORTED_DEFAULTS.get(key)
    if value is None:
        emit_line(
            'Unsupported tool-stack default key: {0}. Expected one of: {1}'.format(
                key,
                ', '.join(sorted(_SUPPORTED_DEFAULTS)),
            )
        )
        return 2
    emit_line(value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
