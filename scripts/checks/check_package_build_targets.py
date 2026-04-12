"""Check Hatch build targets in package pyproject.toml files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.package_metadata_runtime import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.package_metadata_runtime import (
    collect_package_records_or_emit_check_error,
)
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.package_build_targets_policy import (
    PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE,
)
from di_effect_tooling.repo.package_build_targets_policy import (
    PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX,
)
from di_effect_tooling.repo.package_build_targets_policy import (
    PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Package build targets'


EXPECTED_SOURCES = list(PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES)
EXPECTED_FORCE_INCLUDE = dict(PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE)


# ============================================================================
def _as_list(value: object) -> Optional[List[str]]:
    """Return as list."""
    if value is None:
        return None
    if not isinstance(value, list):
        return None
    if not all(isinstance(item, str) for item in value):
        return None
    return value


def _as_string_mapping(value: object) -> Optional[Dict[str, str]]:
    """Return as string mapping."""
    if value is None:
        return None
    if not isinstance(value, dict):
        return None
    if not all(isinstance(key, str) and isinstance(item, str) for key, item in value.items()):
        return None
    return dict(value)


def _expected_include(module: str) -> List[str]:
    """Expected include."""
    return [f'{PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX}{module}']


def _validate_targets(
    data: Dict[str, object], *, project_name: str, rel_path: str, errors: List[str]
) -> None:
    """Validate targets."""
    module = project_name.replace('-', '_')
    tool = data.get('tool', {})
    if not isinstance(tool, dict):
        errors.append(f'{rel_path}: missing [tool] table')
        return
    hatch = tool.get('hatch', {})
    if not isinstance(hatch, dict):
        errors.append(f'{rel_path}: missing [tool.hatch] table')
        return
    build = hatch.get('build', {})
    if not isinstance(build, dict):
        errors.append(f'{rel_path}: missing [tool.hatch.build] table')
        return
    targets = build.get('targets', {})
    if not isinstance(targets, dict):
        errors.append(f'{rel_path}: missing [tool.hatch.build.targets] table')
        return
    wheel = targets.get('wheel')
    if not isinstance(wheel, dict):
        errors.append(f'{rel_path}: missing [tool.hatch.build.targets.wheel] table')
        return

    include = _as_list(wheel.get('include'))
    sources = _as_list(wheel.get('sources'))
    wheel_force_include = _as_string_mapping(wheel.get('force-include'))
    expected = _expected_include(module)

    if include is None:
        errors.append(f'{rel_path}: wheel.include must be a list of strings')
    elif include != expected:
        errors.append(f'{rel_path}: wheel.include {include!r} != {expected!r}')

    if sources is None:
        errors.append(f'{rel_path}: wheel.sources must be a list of strings')
    elif sources != EXPECTED_SOURCES:
        errors.append(f'{rel_path}: wheel.sources {sources!r} != {EXPECTED_SOURCES!r}')

    if wheel_force_include is None:
        errors.append(f'{rel_path}: wheel.force-include must be a string mapping')
    elif wheel_force_include != EXPECTED_FORCE_INCLUDE:
        errors.append(
            f'{rel_path}: wheel.force-include {wheel_force_include!r} != {EXPECTED_FORCE_INCLUDE!r}'
        )

    sdist = targets.get('sdist')
    if not isinstance(sdist, dict):
        errors.append(f'{rel_path}: missing [tool.hatch.build.targets.sdist] table')
        return
    sdist_force_include = _as_string_mapping(sdist.get('force-include'))
    if sdist_force_include is None:
        errors.append(f'{rel_path}: sdist.force-include must be a string mapping')
    elif sdist_force_include != EXPECTED_FORCE_INCLUDE:
        errors.append(
            f'{rel_path}: sdist.force-include {sdist_force_include!r} != {EXPECTED_FORCE_INCLUDE!r}'
        )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    errors: List[str] = []
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    for package in packages:
        rel_path = package.pyproject_path.relative_to(root).as_posix()
        _validate_targets(
            package.data,
            project_name=package.name,
            rel_path=rel_path,
            errors=errors,
        )

    if errors:
        emit_check_failure_report(CHECK_TITLE, issues=errors)
        return 1

    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
