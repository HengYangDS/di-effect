"""Smoke check for artifact hygiene (root artifact guard)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from scripts.checks import check_root_artifacts

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    offenders = check_root_artifacts._collect_root_artifacts(root)  # noqa: SLF001
    if offenders:
        emit_line('Artifact hygiene smoke failed:')
        for path in offenders:
            emit_line(f'- {path.relative_to(root)}')
        emit_line('Use var/ for artifacts and clean root with RUN-51 when needed.')
        return 1
    emit_line('Artifact hygiene smoke passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
