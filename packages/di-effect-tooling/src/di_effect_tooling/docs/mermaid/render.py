"""Mermaid render CLI and runtime.

Responsibility: expose the canonical Mermaid render CLI surface and execute the checker command for
one prepared invocation.
Usage: invoke via `di-effect docs mermaid render`.
Boundary: command assembly, CLI binding, plus subprocess dispatch only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import List
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.context_types import CallbackContext
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.mermaid.command_signatures import build_render_command_signature
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

from .commands import build_mermaid_check_command

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULTS = RuntimeNamespace(
    root='docs',
    jobs=None,
    cache=None,
    mermaid_config=None,
    forbid_inline_neutral_theme=False,
    strip_default_renderer=False,
)

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to --root).',
)

# ============================================================================
# Public API
# ============================================================================


def run_command(ctx: CallbackContext = None, **command_locals: object) -> int:
    """Run Mermaid render checks with optional overrides."""
    resolved_locals = dict(command_locals)
    if ctx is not None:
        if 'ctx' in resolved_locals:
            raise TypeError('ctx provided twice')
        resolved_locals['ctx'] = ctx
    return run_local_prepared_command(
        resolved_locals,
        runner=run_mermaid_render,
        runner_kwargs={'root': repo_root()},
    )


def build_app() -> object:
    """Build the Typer application for Mermaid render checks."""
    app = typer.Typer(help='Run Mermaid render checks.', add_completion=False)
    cast(Any, run_command).__signature__ = build_render_command_signature(
        _DEFAULTS,
        paths_argument=PATHS_ARGUMENT,
        config_option=CONFIG_OPTION,
        config_section_option=CONFIG_SECTION_OPTION,
        log_json_option=LOG_JSON_OPTION,
    )
    app.command('run')(run_command)
    return app


def build_mermaid_render_command(
    *,
    root: str,
    jobs: Optional[int],
    cache: Optional[bool],
    mermaid_config: Optional[str],
    forbid_inline_neutral_theme: bool = False,
    strip_default_renderer: bool = False,
    paths: Sequence[Path],
) -> List[str]:
    """Build the Mermaid render command for the checked scope."""
    return build_mermaid_check_command(
        root=root,
        jobs=jobs,
        cache=cache,
        mermaid_config=mermaid_config,
        forbid_inline_neutral_theme=forbid_inline_neutral_theme,
        strip_default_renderer=strip_default_renderer,
        paths=paths,
    )


def run_mermaid_render(args: RuntimeNamespace, *, root: Path) -> int:
    """Execute Mermaid render checks for one prepared argument object."""
    command = build_mermaid_render_command(
        root=args.root,
        jobs=args.jobs,
        cache=args.cache,
        mermaid_config=args.mermaid_config,
        forbid_inline_neutral_theme=bool(getattr(args, 'forbid_inline_neutral_theme', False)),
        strip_default_renderer=bool(getattr(args, 'strip_default_renderer', False)),
        paths=args.paths,
    )
    return run_labeled_command('Running Mermaid render checks', command, cwd=root)


# ============================================================================
# Module State
# ============================================================================

app = build_app()

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
