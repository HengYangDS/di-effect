"""Residual guard for tooling command-kernel entrypoints."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._factories import repository_root

# ============================================================================
# Private Helpers
# ============================================================================


def _retired_entrypoint_token() -> str:
    return ''.join(('apply_', 'cli_', 'options('))


# ============================================================================
# Tests
# ============================================================================


def test_tooling_entrypoints_do_not_use_retired_entrypoint_residual() -> None:
    root = repository_root()
    offenders = []
    token = _retired_entrypoint_token()

    rel_paths = (Path('packages/di-effect-tooling/src/di_effect_tooling/tools/likec4/command.py'),)
    shared_root = root / 'packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/shared'
    rel_paths = (
        *rel_paths,
        *(path.relative_to(root) for path in sorted(shared_root.glob('*.py')) if path.is_file()),
    )

    for rel_path in rel_paths:
        path = root / rel_path
        if token in path.read_text(encoding='utf-8'):
            offenders.append(rel_path.as_posix())

    assert offenders == []
