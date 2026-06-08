"""Prepare one local release flow from the central changelog.

Responsibility: Orchestrate release-notes scaffolding, package builds, deployment checks, and
scoped Markdown lint for one semantic version.
Usage: Run via the CLI after updating the matching changelog release section and before creating a
GitLab release.
Boundary: Executes local repo commands only; no network access or remote publication.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import TypedDict

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.command_plane_projection import canonicalize_command_plane_tokens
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
from di_effect_tooling.process.commands.rendering import format_command
from di_effect_tooling.repo.package.metadata.deployment.contracts import (
    collect_release_prepare_preflight_issues,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.changelog import (
    extract_changelog_release_section,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.config import (
    RELEASE_HUB_CURRENT_EXAMPLE_RE,
)
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_serial

# ============================================================================
# Types and Constants
# ============================================================================

RELEASE_DOCS_ROOT = Path('docs') / 'operations' / 'release'
CHANGELOG_REL_PATH = Path(PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH)
RELEASE_HUB_README_REL_PATH = RELEASE_DOCS_ROOT / 'README.md'
RELEASE_GUIDE_REL_PATH = RELEASE_DOCS_ROOT / 'gitlab-release-guide.md'
RELEASE_NOTES_FILENAME = 'release-notes-v{version}.md'
SEMVER_RE = re.compile(r'^v?(\d+\.\d+\.\d+)$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Prepare one local release flow from the central changelog.',
    add_completion=False,
)

VERSION_ARGUMENT = typer.Argument(..., help='Semantic version, for example 0.3.1 or v0.3.1.')


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    version: str = VERSION_ARGUMENT,
    release_date: str | None = typer.Option(
        None, '--release-date', help='Pass through release date in YYYY-MM-DD format to scaffold.'
    ),
    last_updated: str | None = typer.Option(
        None, '--last-updated', help='Pass through last-updated date in YYYY-MM-DD format.'
    ),
    status: str = typer.Option('Draft', '--status', help='Pass through status label to scaffold.'),
    merge_commit: str = typer.Option(
        'TBD', '--merge-commit', help='Pass through merge commit SHA or placeholder to scaffold.'
    ),
    *,
    force: bool = false_option(
        '--force', help='Overwrite an existing release notes file during scaffolding.'
    ),
    refresh_docos: bool = true_option(
        '--refresh-docos/--no-refresh-docos',
        help='Refresh registry, catalog, and docs toctree during scaffolding.',
    ),
    scaffold: bool = true_option(
        '--scaffold/--no-scaffold', help='Seed release notes from the central changelog.'
    ),
    build: bool = true_option(
        '--build/--no-build', help='Build canonical package wheel and sdist artifacts.'
    ),
    contract: bool = true_option(
        '--contract/--no-contract', help='Run the release deployment contract check.'
    ),
    markdown_lint: bool = true_option(
        '--markdown-lint/--no-markdown-lint',
        help='Lint release-specific Markdown surfaces after preparation.',
    ),
    dry_run: bool = dry_run_option(
        help_text='Print the planned release-preparation commands without running.'
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the release preparation workflow."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _ReleasePrepareStep(TypedDict):
    label: str
    command: list[str]


def _run(args: DynamicValue) -> int:
    version = _normalize_version(args.version)
    steps = _build_steps(args, version=version)
    if not steps:
        raise CLIError(
            'select at least one release preparation step',
            exit_code=2,
            hint='leave at least one of scaffold, build, contract, or markdown-lint enabled',
        )

    release_notes_rel_path = _release_notes_rel_path(version)
    if bool(args.dry_run):
        root = repo_root()
        preflight_failure = _validate_dry_run_preconditions(root, args=args, version=version)
        if preflight_failure is not None:
            exit_code, message = preflight_failure
            emit_line(message, file=sys.stderr)
            return exit_code
        emit_line(f'DRY RUN: release preparation plan for v{version}')
        for step in steps:
            emit_line(
                '- {}: {}'.format(
                    step['label'],
                    _format_display_command(step['command']),
                )
            )
        emit_line(f'Draft release notes: {release_notes_rel_path.as_posix()}')
        return 0

    root = repo_root()
    emit_line(f'Preparing local release surfaces for v{version}.')
    exit_code = run_labeled_steps_serial(steps, cwd=root)
    if exit_code != 0:
        return exit_code

    emit_line(f'Release preparation complete for v{version}.')
    emit_line(f'Draft release notes: {release_notes_rel_path.as_posix()}')
    emit_line(
        f'Next: complete the placeholders, create/push tag v{version}, and follow {RELEASE_GUIDE_REL_PATH.as_posix()}.'
    )
    return 0


def _normalize_version(raw: str) -> str:
    match = SEMVER_RE.fullmatch(str(raw).strip())
    if match is None:
        raise CLIError('version must be semantic version X.Y.Z or vX.Y.Z', exit_code=2)
    return match.group(1)


def _release_notes_rel_path(version: str) -> Path:
    return RELEASE_DOCS_ROOT / RELEASE_NOTES_FILENAME.format(version=version)


def _validate_dry_run_preconditions(
    root: Path,
    *,
    args: DynamicValue,
    version: str,
) -> tuple[int, str] | None:
    if bool(args.scaffold):
        failure = _validate_scaffold_preconditions(root, version=version, force=bool(args.force))
        if failure is not None:
            return failure
    if bool(args.markdown_lint) and not bool(args.scaffold):
        rel_path = _release_notes_rel_path(version)
        if not (root / rel_path).is_file():
            return (
                2,
                f'release notes file is missing for markdown lint: {rel_path.as_posix()}',
            )
    if bool(args.contract):
        failure = _validate_contract_preconditions(root, version=version)
        if failure is not None:
            return failure
    return None


def _validate_scaffold_preconditions(
    root: Path,
    *,
    version: str,
    force: bool,
) -> tuple[int, str] | None:
    changelog_path = root / CHANGELOG_REL_PATH
    if not changelog_path.is_file():
        return (2, f'missing changelog: {CHANGELOG_REL_PATH.as_posix()}')

    changelog_text = read_text(changelog_path, encoding='utf-8')
    if extract_changelog_release_section(changelog_text, version) is None:
        return (
            2,
            f'changelog release section is missing for version {version}: {CHANGELOG_REL_PATH.as_posix()}',
        )

    readme_path = root / RELEASE_HUB_README_REL_PATH
    if not readme_path.is_file():
        return (2, f'missing release hub README: {RELEASE_HUB_README_REL_PATH.as_posix()}')

    readme_text = read_text(readme_path, encoding='utf-8')
    if RELEASE_HUB_CURRENT_EXAMPLE_RE.search(readme_text) is None:
        return (
            2,
            f'release hub README current example link missing or malformed: {RELEASE_HUB_README_REL_PATH.as_posix()}',
        )

    rel_path = _release_notes_rel_path(version)
    if (root / rel_path).exists() and not force:
        return (1, f'File already exists: {rel_path.as_posix()}')
    return None


def _validate_contract_preconditions(root: Path, *, version: str) -> tuple[int, str] | None:
    try:
        issues = collect_release_prepare_preflight_issues(root, version=version)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        return (2, f'release prepare preflight failed: {exc}')
    if not issues:
        return None
    return (1, issues[0])


def _build_steps(args: DynamicValue, *, version: str) -> list[_ReleasePrepareStep]:
    steps: list[_ReleasePrepareStep] = []
    if bool(args.scaffold):
        steps.append(
            {
                'label': 'Scaffold release notes',
                'command': _build_scaffold_command(args, version=version),
            }
        )
    if bool(args.build):
        steps.append(
            {
                'label': 'Build canonical package artifacts',
                'command': _require_tool_command('repo.package.build'),
            }
        )
    if bool(args.contract):
        steps.append(
            {
                'label': 'Check release deployment contract',
                'command': _require_tool_command('repo.package.deployment-contract'),
            }
        )
    if bool(args.markdown_lint):
        steps.append(
            {
                'label': 'Lint release markdown surfaces',
                'command': _build_markdown_lint_command(version=version),
            }
        )
    return steps


def _build_scaffold_command(args: DynamicValue, *, version: str) -> list[str]:
    command = build_required_command_plane_module_command(
        'di_effect_tooling.docs.release.scaffold',
        version,
        python_executable=sys.executable,
        bootstrap_safe=True,
    )
    if args.release_date:
        command.extend(['--release-date', str(args.release_date)])
    if args.last_updated:
        command.extend(['--last-updated', str(args.last_updated)])
    command.extend(['--status', str(args.status)])
    command.extend(['--merge-commit', str(args.merge_commit)])
    if bool(args.force):
        command.append('--force')
    if not bool(args.refresh_docos):
        command.append('--no-refresh-docos')
    return command


def _build_markdown_lint_command(*, version: str) -> list[str]:
    return _require_tool_command(
        'docs.check.quality',
        'markdown-lint',
        '--cache',
        CHANGELOG_REL_PATH.as_posix(),
        RELEASE_HUB_README_REL_PATH.as_posix(),
        _release_notes_rel_path(version).as_posix(),
    )


def _require_tool_command(tool_id: str, *args: str) -> list[str]:
    return build_required_command_plane_tool_command(
        tool_id,
        *args,
        python_executable=sys.executable,
    )


def _format_display_command(command: list[str]) -> str:
    return format_command(canonicalize_command_plane_tokens(command))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
