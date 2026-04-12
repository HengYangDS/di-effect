"""Residual guard for maintenance command-kernel entrypoints."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Tests
# ============================================================================


def _retired_entrypoint_token() -> str:
    return ''.join(('apply_', 'cli_', 'options('))


def test_scripts_maintenance_do_not_use_retired_entrypoint_residual() -> None:
    root = Path(__file__).resolve().parents[3]
    offenders = []
    token = _retired_entrypoint_token()

    for path in sorted((root / 'scripts' / 'maintenance').rglob('*.py')):
        if token in path.read_text(encoding='utf-8'):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
