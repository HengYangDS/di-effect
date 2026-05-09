"""Private-import boundary CLI.

Responsibility: fail when one package imports another package's private modules.
Usage: invoke via `di-effect repo check boundaries private-imports`.
Boundary: scans tracked package Python files and emits check reports only; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.paths import stable_paths
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.metadata.package import package_module_roots
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import BASE_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import HEAD_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.python_ast.inspection import iter_import_targets
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

TARGET_DIRNAME = 'packages'
CHECK_TITLE = 'Private import boundary'
CACHE_ENV = 'DI_EFFECT_PRIVATE_IMPORT_BOUNDARY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PRIVATE_IMPORT_BOUNDARY_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/private_import_boundary.json')
CACHE_KEY = 'private-import-boundary'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check for private module imports across packages.', add_completion=False)

CHANGED_ONLY_OPT = changed_only_option('Check only changed files.')

BASE_OPT = BASE_SCAN_OPTION

HEAD_OPT = HEAD_SCAN_OPTION


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = CHANGED_ONLY_OPT,
    base: Optional[str] = BASE_OPT,
    head: Optional[str] = HEAD_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the private import boundary check."""
    return run_local_prepared_command(locals(), runner=_run_private_import_boundary_check)


# ============================================================================
# Public API
# ============================================================================


def _run_private_import_boundary_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    package_roots = _resolve_package_roots(root)
    if package_roots is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE
    targets = None
    if cli_args.changed_only:
        targets = _resolve_target_files(root, base=cli_args.base, head=cli_args.head)
        if targets == []:
            emit_check_skip(
                CHECK_TITLE,
                reason='no changed Python files under packages/',
            )
            return 0
    return run_fingerprint_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_private_import_boundary_fingerprint(
            root,
            module_roots=package_roots,
            target_files=targets,
        ),
        run_check=lambda _cache_state: _run_private_import_boundary_scan(
            root,
            package_roots,
            targets,
        ),
    )


def compute_private_import_boundary_fingerprint(
    root: Path,
    *,
    module_roots: Dict[str, Path],
    target_files: Optional[List[Path]],
) -> Optional[str]:
    """Return a stat fingerprint for private-import boundary inputs."""
    target_paths = _iter_targets(module_roots, target_files)
    tokens = [
        f'{CACHE_KEY}:v{CACHE_VERSION}',
        'targets:'
        + (
            'full'
            if target_files is None
            else '\0'.join(
                sorted(
                    format_path(path, root, resolve=True, fallback_unresolved=True)
                    for path in target_paths
                )
            )
        ),
        'modules:'
        + '\0'.join(
            f'{name}:{format_path(path, root, resolve=True, fallback_unresolved=True)}'
            for name, path in sorted(module_roots.items())
        ),
    ]
    inputs = [Path(__file__).resolve()]
    inputs.extend(_package_pyproject_paths(module_roots.values()))
    inputs.extend(target_paths)
    if not append_path_stat_tokens(tokens, stable_paths(inputs)):
        return None
    return fingerprint_tokens(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_private_import_boundary_scan(
    root: Path,
    package_roots: Dict[str, Path],
    targets: Optional[List[Path]],
) -> int:
    violations = _collect_violations(package_roots, targets)
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=[
            f'{path.relative_to(root).as_posix()}: {message}'
            for path, messages in violations
            for message in messages
        ],
    )


def _resolve_package_roots(root: Path) -> Optional[Dict[str, Path]]:
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return None
    return dict(package_module_roots(packages))


def _resolve_target_files(
    root: Path, *, base: Optional[str], head: Optional[str]
) -> Optional[List[Path]]:
    changed = git_changed_files(root, base, head)
    if changed is None:
        emit_check_notice(
            CHECK_TITLE,
            notice='unable to resolve git diff; falling back to full scan',
        )
        return None
    changed_paths = [root / path for path in changed if path.endswith('.py')]
    target_files = [
        path
        for path in changed_paths
        if path.exists()
        and path.relative_to(root).parts[:1]
        and path.relative_to(root).parts[0] == TARGET_DIRNAME
    ]
    return target_files or []


def _has_private_segment(module: str) -> bool:
    parts = module.split('.')
    if len(parts) <= 1:
        return False
    return any(part.startswith('_') and not part.startswith('__') for part in parts[1:])


def _import_target_root(module: str, module_roots: Dict[str, Path]) -> Optional[str]:
    head = module.split('.', 1)[0]
    return head if head in module_roots else None


def _resolve_importer_root(path: Path, module_roots: Dict[str, Path]) -> Optional[str]:
    for module_root, module_path in module_roots.items():
        try:
            path.relative_to(module_path)
        except ValueError:
            continue
        return module_root
    return None


def _iter_targets(module_roots: Dict[str, Path], target_files: Optional[List[Path]]) -> List[Path]:
    if target_files is not None:
        return target_files
    targets: List[Path] = []
    for module_path in module_roots.values():
        for path in iter_repo_paths_by_suffix(module_path, suffixes=['.py']):
            if path.is_file():
                targets.append(path)
    return targets


def _package_pyproject_paths(module_paths: Iterable[Path]) -> List[Path]:
    paths: List[Path] = []
    for module_path in module_paths:
        package_dir = module_path.parent.parent
        pyproject_path = package_dir / 'pyproject.toml'
        if pyproject_path.is_file():
            paths.append(pyproject_path)
    return paths


def _collect_violations(
    module_roots: Dict[str, Path], target_files: Optional[List[Path]]
) -> List[tuple]:
    offenders: List[tuple] = []
    for path in _iter_targets(module_roots, target_files):
        importer_root = _resolve_importer_root(path, module_roots)
        if not importer_root:
            continue
        text = read_text(path, encoding='utf-8')
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            offenders.append((path, [f'Parse error: {exc.msg} (line {exc.lineno})']))
            continue
        issues: List[str] = []
        for target in iter_import_targets(tree, include_private_from_aliases=True):
            if not _has_private_segment(target.module):
                continue
            target_root = _import_target_root(target.module, module_roots)
            if not target_root:
                continue
            if target_root == importer_root:
                continue
            issues.append(
                f'line {target.lineno}: private import from {target_root}: {target.module}'
            )
        if issues:
            offenders.append((path, issues))
    return offenders


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
