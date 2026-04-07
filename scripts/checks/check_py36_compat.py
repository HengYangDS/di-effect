"""Check Python 3.6 compatibility for repository Python files."""

# ============================================================================
# Imports
# ============================================================================

import ast
import fnmatch
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_DEFAULT_BASE
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXCLUDE_GLOBS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.python_ast_scan import iter_annotation_nodes
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PEP585_BUILTIN_GENERICS = {
    'list',
    'dict',
    'set',
    'tuple',
    'frozenset',
    'type',
}
_DISALLOWED_ANNOTATION_GENERIC_TARGETS = set(PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS)
_DISALLOWED_BARE_ANNOTATION_TARGETS = {'re.Match', 're.Pattern'}
_POLICY_DIFF_BASE_FALLBACK = (PY36_COMPAT_DEFAULT_BASE,) if PY36_COMPAT_DEFAULT_BASE else None

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check Python 3.6 compatibility.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Python files or directories to scan.',
)
CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Scan only changed Python files under py36-compatible roots.',
)
BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Base git ref for --changed-only (defaults to resolved upstream).',
)
HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Head git ref for --changed-only (defaults to working tree when omitted).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Check Python 3.6 compatibility for selected files.

    Args:
        ctx: Typer context.
        paths: Python files or directories to scan.
        changed_only: When True, scan only changed files within policy roots.
        base: Optional base git ref for changed-only diff resolution.
        head: Optional head git ref for changed-only diff resolution.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(paths=paths)
    args.changed_only = changed_only
    args.base = base
    args.head = head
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


def _annotation_import_context(tree: ast.AST) -> Tuple[bool, Dict[str, str], Dict[str, str]]:
    """Return future-import flag plus aliases usable for annotation resolution."""
    has_future_annotations = False
    module_aliases: Dict[str, str] = {}
    imported_names: Dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                alias_name = alias.asname or alias.name
                module_aliases[alias_name] = alias.name
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module == '__future__':
            for alias in node.names:
                if alias.name == 'annotations':
                    has_future_annotations = True
            continue
        if node.level and node.level > 0:
            continue
        if not node.module:
            continue
        for alias in node.names:
            if alias.name == '*':
                continue
            alias_name = alias.asname or alias.name
            imported_names[alias_name] = '{0}.{1}'.format(node.module, alias.name)
    return has_future_annotations, module_aliases, imported_names


def _qualified_annotation_target(
    node: ast.AST,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
) -> Optional[str]:
    """Resolve one annotation target to a qualified import path when possible."""
    if isinstance(node, ast.Name):
        return imported_names.get(node.id)
    if not isinstance(node, ast.Attribute):
        return None
    value = node.value
    if not isinstance(value, ast.Name):
        return None
    module_name = module_aliases.get(value.id)
    if module_name is None:
        return None
    return '{0}.{1}'.format(module_name, node.attr)


def _annotation_compat_issue(tree: ast.AST) -> Optional[str]:
    """Return first annotation or import issue incompatible with Python 3.6."""
    has_future_annotations, module_aliases, imported_names = _annotation_import_context(tree)
    if has_future_annotations:
        return 'from __future__ import annotations requires Python 3.7+'
    if not _DISALLOWED_ANNOTATION_GENERIC_TARGETS and not _PEP585_BUILTIN_GENERICS:
        return None
    for annotation in iter_annotation_nodes(tree):
        subscript_targets = {
            id(token.value) for token in ast.walk(annotation) if isinstance(token, ast.Subscript)
        }
        for token in ast.walk(annotation):
            if isinstance(token, ast.BinOp) and isinstance(token.op, ast.BitOr):
                line = int(getattr(token, 'lineno', getattr(annotation, 'lineno', 1)))
                return f'PEP 604 union annotations (X | Y) require Python 3.10+ (line {line})'
            if isinstance(token, ast.Subscript):
                line = int(getattr(token, 'lineno', getattr(annotation, 'lineno', 1)))
                if isinstance(token.value, ast.Name) and token.value.id in _PEP585_BUILTIN_GENERICS:
                    return (
                        f'PEP 585 built-in generic annotation {token.value.id}[...] '
                        f'requires Python 3.9+ (line {line})'
                    )
                target = _qualified_annotation_target(token.value, module_aliases, imported_names)
                if target in _DISALLOWED_ANNOTATION_GENERIC_TARGETS:
                    return '{0}[...] is unavailable on Python 3.6 runtime annotations (line {1})'.format(
                        target, line
                    )
                continue
            if not isinstance(token, (ast.Name, ast.Attribute)):
                continue
            if id(token) in subscript_targets:
                continue
            target = _qualified_annotation_target(token, module_aliases, imported_names)
            if target not in _DISALLOWED_BARE_ANNOTATION_TARGETS:
                continue
            line = int(getattr(token, 'lineno', getattr(annotation, 'lineno', 1)))
            return '{0} is unavailable on Python 3.6 runtime annotations (line {1})'.format(
                target, line
            )
    return None


def _check_syntax_py36(path: Path) -> Optional[str]:
    """Validate that a file parses as Python 3.6 syntax."""
    try:
        text = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        text = read_text(path, encoding='utf-8', errors='ignore')

    try:
        tree = _parse_py36_tree(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)

    return _annotation_compat_issue(tree)


def _parse_py36_tree(text: str, *, filename: str) -> ast.AST:
    """Parse one source text with Python 3.6 syntax rules when available."""
    if sys.version_info >= (3, 8):
        return ast.parse(text, filename=filename, feature_version=6)
    return ast.parse(text, filename=filename)


def _collect_targets(root: Path) -> List[Path]:
    """Collect default target directories for scanning."""
    targets: List[Path] = []
    seen = set()
    for path in package_src_paths(root):
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        targets.append(path)
    for extra in PY36_COMPAT_EXTRA_ROOTS:
        path = root / extra
        if not path.exists():
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        targets.append(path)
    return targets


def _normalize_changed_paths(changed: Iterable[str]) -> List[str]:
    """Normalize changed path tokens for filtering."""
    normalized: List[str] = []
    seen = set()
    for item in changed:
        token = item.replace('\\', '/').lstrip('./').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _is_excluded(rel_path: str) -> bool:
    """Return True when path matches py36 exclusion globs."""
    return any(fnmatch.fnmatch(rel_path, pattern) for pattern in PY36_COMPAT_EXCLUDE_GLOBS)


def _path_under_roots(path: Path, roots: List[Path]) -> bool:
    """Return whether path is under any of the configured roots."""
    for root in roots:
        try:
            path.relative_to(root.resolve())
            return True
        except ValueError:
            continue
    return False


def _resolve_changed_paths(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    """Resolve changed paths for changed-only scans."""
    clean_base = (base or '').strip() or None
    clean_head = (head or '').strip() or None
    if clean_base is None and clean_head is None:
        return git_changed_files(root, base=None, head=None)
    kwargs = {'use_upstream': True}
    if _POLICY_DIFF_BASE_FALLBACK:
        kwargs['fallback'] = _POLICY_DIFF_BASE_FALLBACK
    resolved_base = resolve_diff_base(root, clean_base, **kwargs)
    return git_changed_files(root, base=resolved_base, head=clean_head)


def _iter_full_python_files(root: Path, targets: List[Path]) -> List[Path]:
    """Resolve full-scan Python files."""
    candidates = []
    seen = set()
    for target in targets:
        for path in iter_repo_paths_by_suffix(target, suffixes=['.py']):
            rel = _format_violation_path(path.resolve(), root)
            if _is_excluded(rel):
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            candidates.append(path)
    return candidates


def _iter_python_files(
    root: Path,
    paths: Optional[List[Path]] = None,
    *,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> List[Path]:
    """Resolve Python files to scan."""
    if paths:
        return iter_repo_paths_by_suffix(root, paths=paths, suffixes=['.py'])

    targets = _collect_targets(root)
    if changed_only:
        changed = _resolve_changed_paths(root, base=base, head=head)
        if changed is None:
            return []
        allowed_roots = [path.resolve() for path in targets]
        selected: List[Path] = []
        seen_selected = set()
        for rel in _normalize_changed_paths(changed):
            if not rel.endswith('.py'):
                continue
            if _is_excluded(rel):
                continue
            path = (root / rel).resolve()
            if not path.is_file():
                continue
            if not _path_under_roots(path, allowed_roots):
                continue
            if path in seen_selected:
                continue
            seen_selected.add(path)
            selected.append(path)
        return selected

    return _iter_full_python_files(root, targets)


def _format_violation_path(path: Path, root: Path) -> str:
    """Format a path for output."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _run(args: SimpleNamespace) -> int:
    """Execute the Python 3.6 compatibility check."""
    root = repo_root()
    if args.paths and args.changed_only:
        emit_check_error(
            'Python 3.6 compatibility',
            reason='--changed-only cannot be combined with explicit paths',
        )
        return 2

    candidates = _iter_python_files(
        root,
        args.paths,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
    )
    if not candidates:
        emit_check_skip('Python 3.6 compatibility', reason='no Python files to check')
        return 0

    violations: List[Tuple[Path, str]] = []
    for path in candidates:
        message = _check_syntax_py36(path)
        if message:
            violations.append((path, message))

    if violations:
        emit_check_failure_report(
            'Python 3.6 compatibility',
            issues=[
                '{0}: {1}'.format(_format_violation_path(path, root), message)
                for path, message in violations
            ],
            hint='use Python 3.6-compatible syntax and typing-based annotations in governed paths',
        )
        return 1

    emit_check_success('Python 3.6 compatibility')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
