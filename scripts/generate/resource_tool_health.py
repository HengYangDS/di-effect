"""Health-check runner helpers for resource tool CLI."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import List
from typing import Tuple

from di_effect_tooling.process.commands import run_command

# ============================================================================
# Helpers
# ============================================================================


def run_health_checks(*, python_executable: str, emit: Callable[[str], None]) -> int:
    """Run the resource health check command chain.

    Args:
        python_executable (str): Python interpreter path for subcommands.
        emit (Callable[[str], None]): Output sink used for status lines.

    Returns:
        int: Exit code.
    """
    commands: Tuple[Tuple[str, List[str]], ...] = (
        (
            'registry',
            [python_executable, 'scripts/generate/generate_resource_registry.py', '--check'],
        ),
        ('schema', [python_executable, 'scripts/checks/check_resource_schema.py']),
        ('uris', [python_executable, 'scripts/checks/check_resource_uris.py']),
        (
            'locations',
            [python_executable, 'scripts/checks/check_resource_script_locations.py'],
        ),
    )
    for label, command in commands:
        emit(f'Running {label} check...')
        result = run_command(command, check=False)
        if result.returncode != 0:
            emit(f'FAILED: {label} check')
            return int(result.returncode)
    emit('Resource health check passed.')
    return 0
