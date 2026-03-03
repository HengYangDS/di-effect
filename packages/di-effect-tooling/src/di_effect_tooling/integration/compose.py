"""Docker Compose argument helpers.

Responsibility: Normalize compose CLI argument construction.
Usage: Reuse in integration run scripts for profile/file argument shaping.
Boundary: Builds argv only; does not execute commands.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_compose_base_args',
    'parse_profiles',
]

# ============================================================================
# Public API
# ============================================================================


def parse_profiles(value: str) -> List[str]:
    """Parse a comma-separated profile string into a normalized list.

    Args:
        value (str): Raw profile value from CLI/options.

    Returns:
        List[str]: Non-empty profile names in input order.
    """
    tokens = []
    for raw in value.split(','):
        item = raw.strip()
        if item:
            tokens.append(item)
    return tokens


def build_compose_base_args(compose_file: Path, profiles: Sequence[str]) -> List[str]:
    """Build docker compose argv prefix with optional profiles.

    Args:
        compose_file (Path): Compose YAML file path.
        profiles (Sequence[str]): Compose profile names.

    Returns:
        List[str]: Base command args for compose subcommands.
    """
    args = ['docker', 'compose', '-f', str(compose_file)]
    for profile in profiles:
        args.extend(['--profile', profile])
    return args
