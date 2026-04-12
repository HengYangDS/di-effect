"""Collect public API inventory from `__all__` exports."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_TARGETS = [
    SCRIPT_ROOT / 'packages' / 'di-effect-core' / 'src',
    SCRIPT_ROOT / 'packages' / 'di-effect-compat' / 'src',
    SCRIPT_ROOT / 'packages' / 'di-effect-stdlib' / 'src',
]
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'architecture' / 'api-inventory.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Collect public API inventory from __all__.', add_completion=False)

_TARGETS_OPTION = typer.Option(
    None,
    '--targets',
    help='Target directories to scan (repeatable).',
)
_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output JSON report path.',
)
_CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Skip when no relevant Python files changed.',
)
_BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Base git ref for diff when using --changed-only.',
)
_HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Head git ref for diff when using --changed-only.',
)


@app.command()
def run(
    ctx: typer.Context,
    targets: Optional[List[Path]] = _TARGETS_OPTION,
    output: Path = _OUTPUT_OPTION,
    changed_only: bool = _CHANGED_ONLY_OPTION,
    base: Optional[str] = _BASE_OPTION,
    head: Optional[str] = _HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the public API inventory scan."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        targets=targets,
        output=output,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _iter_targets(targets: Optional[Sequence[Path]]) -> List[Path]:
    """Resolve target directories for scanning."""
    if targets:
        return [Path(path).resolve() for path in targets]
    return [path.resolve() for path in DEFAULT_TARGETS]


def _iter_py_files(root: Path) -> List[Path]:
    """Collect Python files under a root."""
    paths: List[Path] = []
    for path in iter_repo_paths_by_suffix(root, suffixes=['.py']):
        if path.is_file():
            paths.append(path)
    return paths


def _is_under(path: Path, root: Path) -> bool:
    """Return True when path is under root."""
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _should_skip_changed_only(
    targets: Sequence[Path],
    *,
    base: Optional[str],
    head: Optional[str],
) -> bool:
    """Return True when changed-only mode can skip the scan."""
    changed = git_changed_files(SCRIPT_ROOT, base, head)
    if changed is None:
        emit_line('Unable to resolve git diff; running full public API scan.')
        return False
    if not changed:
        return True
    target_roots = [path.resolve() for path in targets]
    for rel in changed:
        if not rel.endswith('.py'):
            continue
        path = (SCRIPT_ROOT / rel).resolve()
        if any(_is_under(path, root) for root in target_roots):
            return False
    return True


def _module_name(path: Path, root: Path) -> Optional[str]:
    """Return the module name for a path under root."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return None
    if rel.suffix != '.py':
        return None
    parts = list(rel.with_suffix('').parts)
    if not parts:
        return None
    if parts[-1] == '__init__':
        parts = parts[:-1]
    if not parts:
        return None
    return '.'.join(parts)


def _extract_str_sequence(node: ast.AST) -> Optional[List[str]]:
    """Extract a sequence of strings from an AST node."""
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        values = []
        for item in node.elts:
            if not isinstance(item, ast.Constant) or not isinstance(item.value, str):
                return None
            values.append(item.value)
        return values
    return None


def _collect_exports(tree: ast.AST) -> Tuple[List[str], bool]:
    """Collect __all__ exports and whether they are dynamic."""
    exports: List[str] = []
    dynamic = False
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if not any(
                isinstance(target, ast.Name) and target.id == '__all__' for target in node.targets
            ):
                continue
            values = _extract_str_sequence(node.value)
            if values is None:
                dynamic = True
                continue
            exports.extend(values)
        elif isinstance(node, ast.AugAssign):
            if not (isinstance(node.target, ast.Name) and node.target.id == '__all__'):
                continue
            values = _extract_str_sequence(node.value)
            if values is None:
                dynamic = True
                continue
            exports.extend(values)
    unique = []
    seen = set()
    for item in exports:
        if item in seen:
            continue
        seen.add(item)
        unique.append(item)
    return unique, dynamic


def _scan_target(root: Path) -> Tuple[Dict[str, List[str]], List[str], List[str]]:
    """Scan a target root for __all__ exports."""
    modules: Dict[str, List[str]] = {}
    dynamic_modules: List[str] = []
    errors: List[str] = []
    for path in _iter_py_files(root):
        module = _module_name(path, root)
        if not module:
            continue
        try:
            tree = ast.parse(read_text(path, encoding='utf-8'))
        except (SyntaxError, UnicodeDecodeError) as exc:
            errors.append(f'{path}: {exc}')
            continue
        exports, dynamic = _collect_exports(tree)
        if exports:
            modules[module] = exports
        elif dynamic:
            dynamic_modules.append(module)
    return modules, dynamic_modules, errors


def _run(args) -> int:
    """Execute the public API inventory run."""
    targets = _iter_targets(args.targets)
    if args.changed_only:
        base = resolve_diff_base(SCRIPT_ROOT, args.base)
        if _should_skip_changed_only(targets, base=base, head=args.head):
            emit_line('No relevant API changes detected; skipping public API inventory.')
            return 0
    modules: Dict[str, List[str]] = {}
    dynamic: List[str] = []
    errors: List[str] = []

    for root in targets:
        if not root.exists():
            emit_line(f'Skip missing target: {format_path(root, SCRIPT_ROOT)}')
            continue
        collected, dynamic_modules, failures = _scan_target(root)
        modules.update(collected)
        dynamic.extend(dynamic_modules)
        errors.extend(failures)

    export_count = sum(len(values) for values in modules.values())
    payload = {
        'generated_at': utc_now(),
        'targets': [str(path) for path in targets],
        'module_count': len(modules),
        'export_count': export_count,
        'modules': dict(sorted(modules.items())),
        'dynamic_modules': sorted(set(dynamic)),
        'errors': errors,
    }

    output_path = ensure_output_file(args.output)
    write_json_document(
        output_path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )
    emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    emit_line(f'Modules: {payload["module_count"]}  Exports: {payload["export_count"]}')
    if payload['dynamic_modules']:
        emit_line(f'Dynamic modules: {len(payload["dynamic_modules"])}')
    if payload['errors']:
        emit_line(f'Parse errors: {len(payload["errors"])}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
