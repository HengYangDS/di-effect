"""Print one canonical tool-stack default value."""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Dict
from typing import Sequence

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.tool_stack_compose_metadata import autonomy_gate_image
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_RUNTIME_SERVICE
from di_effect_tooling.repo.tool_stack_defaults import DATAHUB_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import DATAHUB_COMPOSE_REL

# ============================================================================
# Config
# ============================================================================

_STATIC_SUPPORTED_DEFAULTS: Dict[str, str] = {
    'autonomy.ci_service': AUTONOMY_CI_GATE_SERVICE,
    'autonomy.compose_rel': AUTONOMY_COMPOSE_REL,
    'autonomy.project_name': AUTONOMY_COMPOSE_PROJECT_NAME,
    'autonomy.runtime_service': AUTONOMY_RUNTIME_SERVICE,
    'datahub.compose_rel': DATAHUB_COMPOSE_REL,
    'datahub.project_name': DATAHUB_COMPOSE_PROJECT_NAME,
}
_DYNAMIC_SUPPORTED_DEFAULT_KEYS = ('autonomy.gate_image',)
_SUPPORTED_DEFAULT_KEYS = tuple(
    sorted((*tuple(_STATIC_SUPPORTED_DEFAULTS), *_DYNAMIC_SUPPORTED_DEFAULT_KEYS))
)


def _resolve_default_value(key: str) -> str:
    """Return one supported tool-stack default value.

    Args:
        key (str): Lookup key.

    Returns:
        str: Computed result.
    """
    if key == 'autonomy.gate_image':
        return autonomy_gate_image()
    return str(_STATIC_SUPPORTED_DEFAULTS[key])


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
            + '|'.join(_SUPPORTED_DEFAULT_KEYS)
            + '>'
        )
        return 2
    key = str(args[0]).strip()
    if key not in _SUPPORTED_DEFAULT_KEYS:
        emit_line(
            'Unsupported tool-stack default key: {0}. Expected one of: {1}'.format(
                key,
                ', '.join(_SUPPORTED_DEFAULT_KEYS),
            )
        )
        return 2
    emit_line(_resolve_default_value(key))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
