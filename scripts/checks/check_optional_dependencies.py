"""Validate optional() usage against package optional-dependencies."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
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
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.optional_dependencies_policy import OPTIONAL_DEPENDENCIES_IGNORE_UNUSED
from di_effect_tooling.repo.optional_dependencies_policy import OPTIONAL_DEPENDENCIES_USAGE_PATTERN
from di_effect_tooling.repo.packages import iter_package_dirs
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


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
    args = SimpleNamespace(verbose=verbose)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _project_name(pyproject: Dict[str, object]) -> str:
    """Return project name."""
    project = pyproject.get('project')
    if not isinstance(project, dict):
        return ''
    name = project.get('name')
    return name if isinstance(name, str) else ''


def _optional_dep_table(pyproject: Dict[str, object], source_label: str) -> Dict[str, object]:
    """Return optional dep table."""
    project = pyproject.get('project')
    if not isinstance(project, dict):
        return {}
    optional_deps = project.get('optional-dependencies') or {}
    if not isinstance(optional_deps, dict):
        raise TypeError(f'Invalid optional-dependencies in {source_label}')
    return optional_deps


def _iter_optional_deps(optional_deps: Dict[str, object], source_label: str) -> Iterable[str]:
    """Return iter optional deps."""
    for deps in optional_deps.values():
        if deps is None:
            continue
        if not isinstance(deps, list):
            raise TypeError(f'Invalid optional dependency list in {source_label}')
        for dep in deps:
            if not isinstance(dep, str):
                raise TypeError(f'Invalid dependency entry in {source_label}: {dep!r}')
            yield dep


def _extract_optional_dependencies(
    pyproject: Dict[str, object],
    source_label: str,
) -> Set[str]:
    """Extract optional dependencies."""
    project_name = _project_name(pyproject)
    optional_deps = _optional_dep_table(pyproject, source_label)
    names: Set[str] = set()
    for dep in _iter_optional_deps(optional_deps, source_label):
        if _is_self_extra(dep, project_name):
            continue
        name = parse_requirement_name(dep)
        if name:
            names.add(name)
    return names


def _is_self_extra(requirement: str, project_name: str) -> bool:
    """Return whether self extra."""
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _scan_optional_usage(src_dir: Path) -> Set[str]:
    """Scan optional usage."""
    names: Set[str] = set()
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8')
        names.update(match.lower() for match in OPTIONAL_PATTERN.findall(text))
    return names


def _iter_package_dirs(root: Path):  # noqa: ANN202
    """Yield package directories under the repository root."""
    return iter_package_dirs(root)


def _format_pyproject_error(rel_path: str, exc: ValueError) -> str:
    """Return one stable repo-relative pyproject error message."""
    message = str(exc).strip()
    prefix = 'pyproject.toml: '
    if message.startswith(prefix):
        message = message[len(prefix) :]
    return '{0}: {1}'.format(rel_path, message)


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

    for package_dir in _iter_package_dirs(root):
        pyproject = package_dir / 'pyproject.toml'
        src_dir = package_dir / 'src'
        if not pyproject.exists() or not src_dir.exists():
            continue
        rel_path = pyproject.relative_to(root).as_posix()
        try:
            optional_deps = _extract_optional_dependencies(load_pyproject(pyproject), rel_path)
        except ValueError as exc:
            emit_check_error(
                'Optional dependency usage', reason=_format_pyproject_error(rel_path, exc)
            )
            return 2
        except TypeError as exc:
            emit_check_error('Optional dependency usage', reason=str(exc))
            return 2
        optional_usage = _scan_optional_usage(src_dir)
        missing = optional_usage - optional_deps
        ignore_unused = IGNORE_UNUSED.get(package_dir.name, set())
        unused = {name for name in optional_deps - optional_usage if name not in ignore_unused}
        if missing or unused:
            mismatches.append((package_dir.name, missing, unused))

    if not mismatches:
        emit_check_success(
            'Optional dependency usage',
            detail='all optional() usages match package optional-dependencies',
        )
        return 0

    mismatches.sort(key=lambda item: item[0])
    emit_check_failure_report(
        'Optional dependency usage',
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
