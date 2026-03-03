"""Run docformatter with environment guards."""

# ============================================================================
# Imports
# ============================================================================

import sys

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    if sys.version_info >= (3, 14):
        emit_line('Docformatter skipped: unsupported Python version >= 3.14')
        return 0
    if not require_module(
        'docformatter',
        install_hint='Docformatter not installed; install dev requirements to enable',
    ):
        return 1
    root = repo_root()
    command = [
        sys.executable,
        '-m',
        'docformatter',
        '--in-place',
        '--config',
        'pyproject.toml',
    ]
    if len(sys.argv) > 1:
        command.extend(sys.argv[1:])
    return run_labeled_command('Running docformatter', command, cwd=root)


if __name__ == '__main__':
    raise SystemExit(main())
