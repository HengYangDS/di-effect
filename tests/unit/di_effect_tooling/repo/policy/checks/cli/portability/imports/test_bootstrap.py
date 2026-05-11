"""Boundary tests for package-owned portability-check command surfaces."""

# ============================================================================
# Imports
# ============================================================================

from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_portability_command_surfaces_do_not_use_root_path_bootstrap() -> None:
    root = repository_root()
    portability_dir = (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'cli'
        / 'portability'
    )
    offenders = []

    for path in sorted(portability_dir.rglob('*.py')):
        text = path.read_text(encoding='utf-8')
        if 'repo_path_bootstrap' in text:
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
