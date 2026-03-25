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
from typing import NamedTuple
from typing import Optional
from typing import Tuple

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
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_DEFAULT_BASE
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_DISALLOWED_METHOD_CALLS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXCLUDE_GLOBS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.python_ast_scan import iter_annotation_nodes
from di_effect_tooling.repo.python_ast_scan import iter_inline_python_commands
from di_effect_tooling.repo.python_ast_scan import map_inline_script_lineno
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
_DIFF_BASE_FALLBACK = tuple(
    candidate
    for candidate in (
        PY36_COMPAT_DEFAULT_BASE,
        'origin/main',
        'origin/master',
        'main',
        'master',
        'HEAD~1',
        'HEAD',
    )
    if candidate
)
_DISALLOWED_FUNCTION_KEYWORD_CALLS = dict(PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS)
_DISALLOWED_METHOD_CALLS = dict(PY36_COMPAT_DISALLOWED_METHOD_CALLS)
_DISALLOWED_METHOD_KEYWORD_CALLS = dict(PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS)


class Py36Issue(NamedTuple):
    """Structured Python 3.6 compatibility issue."""

    message: str
    lineno: Optional[int] = None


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


def _future_annotations_issue(tree: ast.AST) -> Optional[Py36Issue]:
    """Return the future-annotations violation when present."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != '__future__':
            continue
        for alias in node.names:
            if alias.name != 'annotations':
                continue
            return Py36Issue(
                'from __future__ import annotations requires Python 3.7+',
                int(getattr(node, 'lineno', 1)),
            )
    return None


def _annotation_pep604_issue(tree: ast.AST) -> Optional[Py36Issue]:
    """Return first PEP 604 `X | Y` annotation syntax issue."""
    for annotation in iter_annotation_nodes(tree):
        for token in ast.walk(annotation):
            if not isinstance(token, ast.BinOp) or not isinstance(token.op, ast.BitOr):
                continue
            return Py36Issue(
                'PEP 604 union annotations (X | Y) require Python 3.10+',
                int(getattr(token, 'lineno', getattr(annotation, 'lineno', 1))),
            )
    return None


def _annotation_pep585_builtin_generic_issue(tree: ast.AST) -> Optional[Py36Issue]:
    """Return first built-in generic annotation requiring Python 3.9+."""
    for annotation in iter_annotation_nodes(tree):
        for token in ast.walk(annotation):
            if not isinstance(token, ast.Subscript):
                continue
            value = token.value
            if not isinstance(value, ast.Name):
                continue
            name = value.id
            if name not in _PEP585_BUILTIN_GENERICS:
                continue
            return Py36Issue(
                'PEP 585 built-in generic annotation {0}[...] requires Python 3.9+'.format(name),
                int(getattr(token, 'lineno', getattr(annotation, 'lineno', 1))),
            )
    return None


def _runtime_method_call_issue(tree: ast.AST) -> Optional[Py36Issue]:
    """Return the first disallowed runtime method call issue."""
    if not _DISALLOWED_METHOD_CALLS:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        message = _DISALLOWED_METHOD_CALLS.get(func.attr)
        if message is None:
            continue
        return Py36Issue(message, int(getattr(func, 'lineno', getattr(node, 'lineno', 1))))
    return None


def _runtime_method_keyword_call_issue(tree: ast.AST) -> Optional[Py36Issue]:
    """Return the first disallowed runtime method+keyword call issue."""
    if not _DISALLOWED_METHOD_KEYWORD_CALLS:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        for keyword in node.keywords:
            if keyword.arg is None:
                continue
            message = _DISALLOWED_METHOD_KEYWORD_CALLS.get('{0}:{1}'.format(func.attr, keyword.arg))
            if message is None:
                continue
            return Py36Issue(message, int(getattr(func, 'lineno', getattr(node, 'lineno', 1))))
    return None


def _call_import_aliases(tree: ast.AST) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return module and imported-name aliases usable for call resolution."""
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
        if node.level and node.level > 0:
            continue
        if not node.module:
            continue
        for alias in node.names:
            if alias.name == '*':
                continue
            alias_name = alias.asname or alias.name
            imported_names[alias_name] = '{0}.{1}'.format(node.module, alias.name)
    return module_aliases, imported_names


def _qualified_call_target(
    func: ast.AST,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
) -> Optional[str]:
    """Resolve one call target to a simple qualified name when possible."""
    if isinstance(func, ast.Name):
        return imported_names.get(func.id)
    if not isinstance(func, ast.Attribute):
        return None
    value = func.value
    if not isinstance(value, ast.Name):
        return None
    module_name = module_aliases.get(value.id)
    if module_name is None:
        return None
    return '{0}.{1}'.format(module_name, func.attr)


def _runtime_function_keyword_call_issue(tree: ast.AST) -> Optional[Py36Issue]:
    """Return the first disallowed function+keyword call issue."""
    if not _DISALLOWED_FUNCTION_KEYWORD_CALLS:
        return None
    module_aliases, imported_names = _call_import_aliases(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        target = _qualified_call_target(node.func, module_aliases, imported_names)
        if target is None:
            continue
        for keyword in node.keywords:
            if keyword.arg is None:
                continue
            message = _DISALLOWED_FUNCTION_KEYWORD_CALLS.get('{0}:{1}'.format(target, keyword.arg))
            if message is None:
                continue
            return Py36Issue(message, int(getattr(node.func, 'lineno', getattr(node, 'lineno', 1))))
    return None


def _syntax_error_issue(exc: SyntaxError) -> Py36Issue:
    """Return a structured syntax issue from a SyntaxError."""
    message = str(getattr(exc, 'msg', '') or str(exc))
    return Py36Issue(message, getattr(exc, 'lineno', None))


def _render_issue(issue: Py36Issue) -> str:
    """Render a structured issue for CLI output."""
    if issue.lineno is None or issue.lineno <= 0:
        return issue.message
    return '{0} (line {1})'.format(issue.message, issue.lineno)


def _inline_python_issue(tree: ast.AST) -> Optional[Py36Issue]:
    """Return the first Python 3.6 issue found in static inline ``python -c`` commands."""
    for command in iter_inline_python_commands(tree):
        issue = _check_text_py36(
            command.script_text,
            filename='<inline-python>',
            scan_inline_scripts=False,
        )
        if issue is None:
            continue
        return Py36Issue(
            'inline python -c: {0}'.format(issue.message),
            map_inline_script_lineno(issue.lineno, command.line_map, command.call_lineno),
        )
    return None


def _check_tree_py36(
    tree: ast.AST,
    *,
    scan_inline_scripts: bool = True,
) -> Optional[Py36Issue]:
    """Validate a parsed tree against Python 3.6 compatibility rules."""
    future_issue = _future_annotations_issue(tree)
    if future_issue is not None:
        return future_issue

    pep604_issue = _annotation_pep604_issue(tree)
    if pep604_issue is not None:
        return pep604_issue

    pep585_issue = _annotation_pep585_builtin_generic_issue(tree)
    if pep585_issue is not None:
        return pep585_issue

    runtime_issue = _runtime_method_call_issue(tree)
    if runtime_issue is not None:
        return runtime_issue

    runtime_keyword_issue = _runtime_method_keyword_call_issue(tree)
    if runtime_keyword_issue is not None:
        return runtime_keyword_issue

    runtime_function_keyword_issue = _runtime_function_keyword_call_issue(tree)
    if runtime_function_keyword_issue is not None:
        return runtime_function_keyword_issue

    if scan_inline_scripts:
        inline_issue = _inline_python_issue(tree)
        if inline_issue is not None:
            return inline_issue

    return None


def _check_text_py36(
    text: str,
    *,
    filename: str,
    scan_inline_scripts: bool = True,
) -> Optional[Py36Issue]:
    """Validate Python source text against Python 3.6 compatibility rules."""
    try:
        tree = ast.parse(text, filename=filename)
    except SyntaxError as exc:
        return _syntax_error_issue(exc)

    issue = _check_tree_py36(tree, scan_inline_scripts=scan_inline_scripts)
    if issue is not None:
        return issue

    try:
        if sys.version_info >= (3, 8):
            ast.parse(text, filename=filename, feature_version=6)
        else:
            ast.parse(text, filename=filename)
    except SyntaxError as exc:
        return _syntax_error_issue(exc)
    return None


def _check_syntax_py36(path: Path) -> Optional[str]:
    """Validate that a file parses as Python 3.6 syntax."""
    try:
        text = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        text = read_text(path, encoding='utf-8', errors='ignore')

    issue = _check_text_py36(text, filename=str(path))
    if issue is None:
        return None
    return _render_issue(issue)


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
    resolved_base = resolve_diff_base(
        root,
        clean_base,
        use_upstream=True,
        fallback=_DIFF_BASE_FALLBACK,
    )
    return git_changed_files(root, base=resolved_base, head=clean_head)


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

    candidates: List[Path] = []
    seen = set()
    for target in targets:
        for path in iter_repo_paths_by_suffix(root, paths=[target], suffixes=['.py']):
            rel = _format_violation_path(path.resolve(), root)
            if _is_excluded(rel):
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            candidates.append(path)
    return candidates


def _format_violation_path(path: Path, root: Path) -> str:
    """Format a path for output."""
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _run(args: SimpleNamespace) -> int:
    """Execute the Python 3.6 compatibility check."""
    root = repo_root()
    if args.paths and args.changed_only:
        emit_line('--changed-only cannot be combined with explicit paths.', file=sys.stderr)
        return 2

    candidates = _iter_python_files(
        root,
        args.paths,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
    )
    if not candidates:
        emit_line('No Python files to check.')
        return 0

    violations: List[Tuple[Path, str]] = []
    for path in candidates:
        message = _check_syntax_py36(path)
        if message:
            violations.append((path, message))

    if violations:
        emit_line('Python 3.6 compatibility issues found:')
        for path, message in violations:
            rel = _format_violation_path(path, root)
            emit_line(f'- {rel}: {message}')
        return 1

    emit_line('Python 3.6 compatibility check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
