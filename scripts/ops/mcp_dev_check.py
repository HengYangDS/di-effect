"""Run a lightweight MCP hygiene dev check pipeline."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from scripts.checks import check_mcp_render_contract
from scripts.checks import check_root_artifacts
from scripts.maintenance import heal_mcp_memory_root_pollution

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _default_steps() -> List[Tuple[str, Callable[[], int]]]:
    """Return the default MCP hygiene pipeline steps."""
    return [
        ('heal_mcp_memory_root_pollution', heal_mcp_memory_root_pollution.main),
        ('check_root_artifacts', check_root_artifacts.main),
        ('check_mcp_render_contract', check_mcp_render_contract.main),
    ]


def _run_steps(steps: Sequence[Tuple[str, Callable[[], int]]]) -> int:
    """Run step functions in order and fail fast on first non-zero exit."""
    for name, runner in steps:
        emit_line(f'Running {name}...')
        exit_code = int(runner())
        if exit_code != 0:
            emit_line(f'{name} failed with exit code {exit_code}.')
            return exit_code
    emit_line('MCP dev check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return _run_steps(_default_steps())


if __name__ == '__main__':
    raise SystemExit(main())
