"""Fail when package imports reach into other packages' private modules."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import iter_package_dirs
from di_effect_tooling.repo.packages import package_module_name
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TARGET_DIRNAME = 'packages'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check for private module imports across packages.', add_completion=False)

CHANGED_ONLY_OPT = typer.Option(
    False,
    '--changed-only',
    help='Check only changed files.',
)
BASE_OPT = typer.Option(None, '--base', help='Git base ref for changed-only scans.')
HEAD_OPT = typer.Option(None, '--head', help='Git head ref for changed-only scans.')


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
    args = SimpleNamespace(
        changed_only=changed_only,
        base=base,
        head=head,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    package_roots = _resolve_package_roots(root)
    targets = None
    if args.changed_only:
        targets = _resolve_target_files(root, base=args.base, head=args.head)
        if targets == []:
            emit_line('No changed Python files under packages/.')
            return 0
    violations = _collect_violations(package_roots, targets)
    if not violations:
        emit_line('Private import boundary check passed.')
        return 0
    emit_line('Private import boundary violations detected:', file=sys.stderr)
    for path, messages in violations:
        rel = path.relative_to(root)
        for message in messages:
            emit_line(f'- {rel}: {message}', file=sys.stderr)
    return 1


# ============================================================================
# Helpers
# ============================================================================


def _resolve_package_roots(root: Path) -> Dict[str, Path]:
    """Return module root paths keyed by module name."""
    roots: Dict[str, Path] = {}
    for package_dir in iter_package_dirs(root):
        module_root = package_module_name(package_dir.name)
        module_path = package_module_path(package_dir.name, root)
        if module_path.exists():
            roots[module_root] = module_path
    return roots


def _resolve_target_files(
    root: Path, *, base: Optional[str], head: Optional[str]
) -> Optional[List[Path]]:
    """Resolve changed Python files under packages/."""
    changed = git_changed_files(root, base, head)
    if changed is None:
        emit_line('Unable to resolve git diff; falling back to full scan.')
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


def _iter_import_targets(node: ast.AST) -> Iterable[str]:
    """Yield module targets for an import node."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield alias.name
    elif isinstance(node, ast.ImportFrom):
        if node.level and node.level > 0:
            return
        if not node.module:
            return
        module = node.module
        yield module
        for alias in node.names:
            if alias.name.startswith('_'):
                yield f'{module}.{alias.name}'


def _has_private_segment(module: str) -> bool:
    """Return whether module path includes a private segment."""
    parts = module.split('.')
    if len(parts) <= 1:
        return False
    return any(part.startswith('_') and not part.startswith('__') for part in parts[1:])


def _import_target_root(module: str, module_roots: Dict[str, Path]) -> Optional[str]:
    """Return the module root for a target import."""
    head = module.split('.', 1)[0]
    return head if head in module_roots else None


def _resolve_importer_root(path: Path, module_roots: Dict[str, Path]) -> Optional[str]:
    """Return the module root that owns the file."""
    for module_root, module_path in module_roots.items():
        try:
            path.relative_to(module_path)
        except ValueError:
            continue
        return module_root
    return None


def _iter_targets(module_roots: Dict[str, Path], target_files: Optional[List[Path]]) -> List[Path]:
    """Return target files to scan."""
    if target_files is not None:
        return target_files
    targets: List[Path] = []
    for module_path in module_roots.values():
        for path in iter_repo_paths_by_suffix(module_path, suffixes=['.py']):
            if path.is_file():
                targets.append(path)
    return targets


def _collect_violations(
    module_roots: Dict[str, Path], target_files: Optional[List[Path]]
) -> List[tuple]:
    """Collect private import boundary violations."""
    offenders: List[tuple] = []
    for path in _iter_targets(module_roots, target_files):
        importer_root = _resolve_importer_root(path, module_roots)
        if not importer_root:
            continue
        text = read_text(path, encoding='utf-8', errors='ignore')
        if text.startswith('\ufeff'):
            text = text.lstrip('\ufeff')
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            offenders.append((path, [f'Parse error: {exc.msg} (line {exc.lineno})']))
            continue
        issues: List[str] = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            for target in _iter_import_targets(node):
                if not _has_private_segment(target):
                    continue
                target_root = _import_target_root(target, module_roots)
                if not target_root:
                    continue
                if target_root == importer_root:
                    continue
                line = getattr(node, 'lineno', None)
                prefix = f'line {line}: ' if line else ''
                issues.append(f'{prefix}private import from {target_root}: {target}')
        if issues:
            offenders.append((path, issues))
    return offenders


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
