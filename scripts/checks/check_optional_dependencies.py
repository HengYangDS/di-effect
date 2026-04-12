"""Validate optional() usage against package optional-dependencies."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.package_metadata_runtime import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.package_metadata_runtime import (
    collect_package_records_or_emit_check_error,
)
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.optional_dependencies_policy import OPTIONAL_DEPENDENCIES_IGNORE_UNUSED
from di_effect_tooling.repo.optional_dependencies_policy import OPTIONAL_DEPENDENCIES_USAGE_PATTERN
from di_effect_tooling.repo.package_catalog import PackageRecord
from di_effect_tooling.repo.package_catalog import extract_package_optional_dependencies
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Optional dependency usage'


OPTIONAL_PATTERN = OPTIONAL_DEPENDENCIES_USAGE_PATTERN
IGNORE_UNUSED = {
    package_name: set(entries)
    for package_name, entries in OPTIONAL_DEPENDENCIES_IGNORE_UNUSED.items()
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check optional() usage matches optional-dependencies.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, '--verbose', help='Emit blank lines between packages.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        verbose=verbose,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _extract_optional_dependencies(package: PackageRecord) -> Set[str]:
    """Extract optional dependencies."""
    names: Set[str] = set()
    for dependencies in extract_package_optional_dependencies(package).values():
        for dependency in dependencies:
            if _is_self_extra(dependency, package.name):
                continue
            name = parse_requirement_name(dependency)
            if name:
                names.add(name)
    return names


def _scan_optional_usage(src_dir: Path) -> Set[str]:
    """Scan optional usage."""
    names: Set[str] = set()
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8')
        names.update(match.lower() for match in OPTIONAL_PATTERN.findall(text))
    return names


def _is_self_extra(requirement: str, project_name: str) -> bool:
    """Return whether self extra."""
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _render_mismatch_issue(
    package_name: str,
    missing: Set[str],
    unused: Set[str],
    *,
    verbose: bool,
) -> str:
    """Render one stable package mismatch issue block."""
    details: List[str] = []
    if missing:
        details.append('missing in optional-dependencies: {0}'.format(', '.join(sorted(missing))))
    if unused:
        details.append('unused optional-dependencies: {0}'.format(', '.join(sorted(unused))))
    if verbose:
        return '\n'.join([package_name, *details])
    return '{0}: {1}'.format(package_name, '; '.join(details))


def _run(args) -> int:
    """Run."""
    root = repo_root()
    mismatches: List[Tuple[str, Set[str], Set[str]]] = []
    package_records = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if package_records is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    for package in package_records:
        src_dir = package.directory / 'src'
        if not src_dir.exists():
            continue
        try:
            optional_deps = _extract_optional_dependencies(package)
        except TypeError as exc:
            emit_check_error(CHECK_TITLE, reason=str(exc))
            return PACKAGE_METADATA_ERROR_EXIT_CODE
        optional_usage = _scan_optional_usage(src_dir)
        missing = optional_usage - optional_deps
        ignore_unused = IGNORE_UNUSED.get(package.directory_name, set())
        unused = {name for name in optional_deps - optional_usage if name not in ignore_unused}
        if missing or unused:
            mismatches.append((package.directory_name, missing, unused))

    if not mismatches:
        emit_check_success(
            CHECK_TITLE,
            detail='all optional() usages match package optional-dependencies',
        )
        return 0

    mismatches.sort(key=lambda item: item[0])
    emit_check_failure_report(
        CHECK_TITLE,
        rows=[('Packages', len(mismatches))],
        issues=[
            _render_mismatch_issue(
                package_name,
                missing,
                unused,
                verbose=bool(args.verbose),
            )
            for package_name, missing, unused in mismatches
        ],
        hint=(
            'align optional() usage with project.optional-dependencies and remove stale '
            'dependency declarations or update the ignore policy'
        ),
        issue_title='Package mismatches',
    )

    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
