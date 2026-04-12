"""Residual guard for tooling command-kernel entrypoints."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Tests
# ============================================================================


def _retired_entrypoint_token() -> str:
    return ''.join(('apply_', 'cli_', 'options('))


def test_tooling_entrypoints_do_not_use_retired_entrypoint_residual() -> None:
    root = Path(__file__).resolve().parents[3]
    offenders = []
    token = _retired_entrypoint_token()

    for rel_path in (
        Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py'),
        Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/shared.py'),
        Path('packages/di-effect-tooling/src/di_effect_tooling/tools/likec4.py'),
    ):
        path = root / rel_path
        if token in path.read_text(encoding='utf-8'):
            offenders.append(rel_path.as_posix())

    assert offenders == []
