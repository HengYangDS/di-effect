"""Run the meta-thinking autonomous reflection cycle.

Responsibility: entrypoint for repository structural self-audit.
Usage: python -m scripts.maintenance.run_meta_thinking_cycle
Boundary: depends on di_effect_tooling.
"""

from pathlib import Path
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.meta_thinking import run_reflection_cycle
from di_effect_tooling.repo.root import resolve_repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run the repository meta-thinking cycle.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    """Run one reflection cycle and emit the health summary."""
    args = prepare_cli_args(
        ctx,
        repo_root=repo_root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = resolve_repo_root(Path(args.repo_root) if args.repo_root else None)
    reflection = run_reflection_cycle(root)

    typer.echo('Meta-Thinking Cycle Complete')
    typer.echo('---------------------------')
    typer.echo(f'Repository Health Score: {reflection["repository_health_score"]}%')
    typer.echo(f'Compaction Required: {reflection["compaction_required_count"]} subject(s)')
    if reflection['compaction_subjects']:
        for subject in reflection['compaction_subjects']:
            typer.echo(f'  - {subject}')
    typer.echo(f'Architecture Violations: {reflection["architecture_violations_count"]}')


# ============================================================================
# Main
# ============================================================================


if __name__ == '__main__':
    run_app(app)
