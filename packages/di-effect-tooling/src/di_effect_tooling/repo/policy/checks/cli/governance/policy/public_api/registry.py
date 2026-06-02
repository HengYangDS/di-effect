"""Public API registry coverage check.

Responsibility: ensure public API registry metadata does not drift into ``__all__`` export shells.
Usage: invoke through ``di-effect repo check governance public-api-registry``.
Boundary: registry coverage only; symbol-level import contracts stay in public import checks.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated
from typing import cast

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.metadata.package import package_module_roots
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Public API registry'
DEFAULT_POLICY_PATH = Path('.config/tooling/repo/public_api_registry.toml')
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.governance.public-api-registry')
_EXPLICIT_OPTIONS = {
    'policy': ('--policy',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check public API registry coverage.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    policy: Annotated[
        str,
        cyclopts.Parameter(
            name='--policy',
            help='Public API registry policy path.',
            show_default=False,
        ),
    ] = str(DEFAULT_POLICY_PATH),
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the public API registry coverage check."""
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the public API registry coverage check from a prepared namespace."""
    return _run_public_api_registry_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_public_api_registry_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    policy_path = _resolve_policy_path(root, cli_args.policy)
    try:
        policy = load_toml_mapping(policy_path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        return emit_issue_check_outcome(CHECK_TITLE, issues=[str(exc)])
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE
    issues = _collect_registry_issues(root, policy, packages)
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=issues,
        hint='Remove legacy __all__ export shells and keep public API ownership in registry metadata.',
    )


def _resolve_policy_path(root: Path, raw_path: str) -> Path:
    path = Path(str(raw_path or DEFAULT_POLICY_PATH)).expanduser()
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _collect_registry_issues(
    root: Path, policy: Mapping[str, object], packages: Sequence[PackageRecord]
) -> list[str]:
    issues = []
    package_modules = _string_tuple(_mapping(policy, 'registry').get('package_modules'))
    package_roots = package_module_roots(packages)
    for module_name in package_modules:
        if module_name not in package_roots:
            issues.append(f'registry package is not present in package metadata: {module_name}')
    for path in _exporting_python_files(root):
        rel_path = path.relative_to(root).as_posix()
        issues.append(f'{rel_path}: legacy __all__ export surface is not allowed')
    return issues


def _mapping(payload: Mapping[str, object], key: str) -> Mapping[str, object]:
    value = payload.get(key)
    if not isinstance(value, MappingABC):
        return {}
    return cast(Mapping[str, object], value)


def _string_tuple(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    output = []
    for item in value:
        token = str(item or '').strip()
        if token and token not in output:
            output.append(token)
    return tuple(output)


def _exporting_python_files(root: Path) -> list[Path]:
    files = []
    for path in iter_repo_paths_by_suffix(root / 'packages', suffixes=['.py']):
        if _has_all_assignment(path):
            files.append(path.resolve())
    githooks = root / '.githooks'
    if githooks.exists():
        for path in iter_repo_paths_by_suffix(githooks, suffixes=['.py']):
            if _has_all_assignment(path):
                files.append(path.resolve())
    return sorted(set(files), key=lambda path: path.as_posix())


def _has_all_assignment(path: Path) -> bool:
    try:
        tree = ast.parse(read_text(path, encoding='utf-8'))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return False
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == '__all__' for target in node.targets
        ):
            return True
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == '__all__'
        ):
            return True
    return False


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
