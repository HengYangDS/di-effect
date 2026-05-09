"""Task lifecycle CLI contract declarations.

Responsibility: own shared task-branch, task-worktree, and closeout CLI argument semantics.
Usage: import these declarations from task lifecycle CLI modules instead of re-declaring flags.
Boundary: Typer declaration objects only; no command execution, path resolution, or git IO.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# CLI
# ============================================================================

TASK_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH',
    help='Task branch suffix or full task/* branch name.',
)
TASK_BRANCHES_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH...',
    help='One or more task branch suffixes or full task/* branch names.',
)
INTEGRATION_WORKTREE_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Explicit integration-worktree path override.',
)
TARGET_WORKTREE_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Explicit target worktree path override.',
)
ARCHIVE_ROOT_OPTION = typer.Option(
    None,
    '--archive-root',
    help='Explicit archive batch root override.',
)
BASE_REF_OPTION = typer.Option(
    None,
    '--base-ref',
    help='Explicit base ref override for new task branches.',
)
EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)
