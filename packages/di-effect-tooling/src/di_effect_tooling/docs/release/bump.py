"""Bump tracked monorepo release versions from the canonical package source.

Responsibility: align tracked package ``project.version`` fields, internal release-train
dependency floors, and any affected package ``requirements.txt`` outputs to one explicit or
incremented semantic version.
Usage: run before updating the matching changelog section and before
the registered release-prepare command.
Boundary: edits tracked package and repo-root ``pyproject.toml`` files plus package
``requirements.txt`` outputs only; no package builds, tags, or remote actions.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.options import true_option
from di_effect_tooling.cli.runtime.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime.entrypoint import CLIError
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.docs.release.version_bump.messages import collect_follow_up_messages
from di_effect_tooling.docs.release.version_bump.messages import render_edit
from di_effect_tooling.docs.release.version_bump.messages import render_package_update_messages
from di_effect_tooling.docs.release.version_bump.planning import collect_updates
from di_effect_tooling.docs.release.version_bump.planning import package_records
from di_effect_tooling.docs.release.version_bump.planning import read_package_requirements_path
from di_effect_tooling.docs.release.version_bump.pyproject import read_project_version
from di_effect_tooling.docs.release.version_bump.pyproject import write_project_version
from di_effect_tooling.docs.release.version_bump.versioning import resolve_target
from di_effect_tooling.docs.release.version_bump.versioning import semver_key
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help=(
        'Align tracked release versions from the canonical package source. Accepts one explicit '
        'semantic version or one of patch, minor, or major.'
    ),
    add_completion=False,
)

TARGET_ARGUMENT = typer.Argument(
    ...,
    help='Explicit semantic version (for example 0.3.2 or v0.3.2) or one of patch/minor/major.',
)


@app.command()
def run(
    ctx: typer.Context,
    target: str = TARGET_ARGUMENT,
    *,
    update_root: bool = true_option(
        '--update-root/--no-update-root',
        help='Mirror the bumped release version in the repo-root tooling pyproject.',
    ),
    allow_downgrade: bool = false_option(
        '--allow-downgrade',
        help='Allow target versions older than the current canonical package version.',
    ),
    dry_run: bool = dry_run_option(
        help_text='Print the planned version updates without writing files.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the tracked release bump workflow."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:  # noqa: C901
    root = repo_root()
    packages, canonical_path = package_records(root)
    current_version = read_project_version(canonical_path)
    target_version = resolve_target(args.target, current_version=current_version)

    if not bool(args.allow_downgrade) and semver_key(target_version) < semver_key(current_version):
        message = f'target version {target_version} is older than current canonical version {current_version}'
        raise CLIError(
            message,
            exit_code=2,
            hint='pass --allow-downgrade only when you intentionally need a rollback edit',
        )

    package_updates, root_edit = collect_updates(
        root,
        packages=packages,
        target_version=target_version,
        update_root=bool(args.update_root),
    )

    if not package_updates and root_edit is None:
        emit_line(f'Tracked release versions already aligned at v{target_version}.')
        _emit_follow_up(root, version=target_version)
        return 0

    if bool(args.dry_run):
        if current_version == target_version:
            emit_line(f'DRY RUN: align tracked release version at v{target_version}.')
        else:
            emit_line(f'DRY RUN: release bump v{current_version} -> v{target_version}.')
        for update in package_updates:
            for message in render_package_update_messages(update, root=root, prefix='- '):
                emit_line(message)
        if root_edit is not None:
            emit_line(render_edit(root_edit, root=root, prefix='- '))
        _emit_follow_up(root, version=target_version)
        return 0

    if current_version == target_version:
        emit_line(f'Aligning tracked release version to v{target_version}.')
    else:
        emit_line(f'Bumping tracked release version v{current_version} -> v{target_version}.')
    for update in package_updates:
        write_text_path(
            update.package.pyproject_path, update.pyproject_content, encoding='utf-8', newline='\n'
        )
        if update.requirements_content is not None:
            write_text_path(
                read_package_requirements_path(update.package),
                update.requirements_content,
                encoding='utf-8',
                newline='\n',
            )
        for message in render_package_update_messages(update, root=root, prefix='Updated '):
            emit_line(message)
    if root_edit is not None:
        write_project_version(root_edit.path, version=root_edit.new_version)
        emit_line(render_edit(root_edit, root=root, prefix='Updated '))
    _emit_follow_up(root, version=target_version)
    return 0


def _emit_follow_up(root: Path, *, version: str) -> None:
    for message in collect_follow_up_messages(root, version=version):
        emit_line(message)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
