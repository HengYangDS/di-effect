"""Fail when repo Python sources disable canonical JSON ASCII escaping."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.json_rendering_policy import JSON_RENDERING_ALLOWED_PATHS
from di_effect_tooling.repo.json_rendering_policy import JSON_RENDERING_FORBIDDEN_BOOL
from di_effect_tooling.repo.json_rendering_policy import JSON_RENDERING_FORBIDDEN_KEYWORD
from di_effect_tooling.repo.json_rendering_policy import JSON_RENDERING_SCAN_ROOTS
from di_effect_tooling.repo.json_rendering_policy import JSON_RENDERING_SCAN_SUFFIXES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_ROOTS = frozenset(JSON_RENDERING_SCAN_ROOTS)
SCAN_SUFFIXES = JSON_RENDERING_SCAN_SUFFIXES
SCAN_SUFFIX_SET = frozenset(suffix.lower() for suffix in SCAN_SUFFIXES)
ALLOWED_PATHS = frozenset(JSON_RENDERING_ALLOWED_PATHS)
FORBIDDEN_KEYWORD = JSON_RENDERING_FORBIDDEN_KEYWORD
FORBIDDEN_BOOL = JSON_RENDERING_FORBIDDEN_BOOL
RAW_RENDER_ISSUE = 'raw newline-terminated json.dumps render bypasses canonical JSON serializer'

# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Iterate scan paths from configured roots."""
    return iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES)


def _parse_args(argv: Sequence[str]) -> SimpleNamespace:
    """Parse CLI args."""
    args = SimpleNamespace(changed_only=False, base=None, head=None, paths=[])
    index = 0
    tokens = [token for token in argv if token]
    while index < len(tokens):
        token = tokens[index]
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token in {'--base', '--head'}:
            if index + 1 >= len(tokens):
                raise SystemExit(f'Missing value for option: {token}')
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            else:
                args.head = value
            index += 2
            continue
        if token.startswith('-'):
            raise SystemExit(f'Unsupported argument: {token}')
        args.paths.append(token)
        index += 1
    return args


def _resolve_input_path(root: Path, raw: str) -> Optional[Path]:
    """Resolve one user-provided path to an absolute path."""
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        return candidate.resolve()
    except OSError:
        return None


def _is_scan_suffix(path: Path) -> bool:
    """Return whether path suffix is in scan scope."""
    return path.suffix.lower() in SCAN_SUFFIX_SET


def _is_under_scan_roots(path: Path, root: Path) -> bool:
    """Return whether one absolute path is under configured scan roots."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return any(rel == scan_root or rel.startswith(scan_root + '/') for scan_root in SCAN_ROOTS)


def _resolve_scan_paths(root: Path, args: SimpleNamespace) -> List[Path]:
    """Resolve scan paths from explicit args, changed-only scope, or full scan."""
    if args.paths:
        candidates = [_resolve_input_path(root, raw) for raw in args.paths]
    elif args.changed_only:
        changed = git_changed_files(
            root,
            args.base,
            args.head,
            include_untracked=False,
        )
        if changed is None:
            emit_check_notice(
                'JSON rendering',
                notice='unable to resolve git changed files; falling back to full scan',
            )
            candidates = list(_iter_scan_paths(root))
        else:
            candidates = [_resolve_input_path(root, rel) for rel in changed]
    else:
        candidates = list(_iter_scan_paths(root))

    resolved: List[Path] = []
    seen = set()
    for candidate in candidates:
        if candidate is None:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        if not candidate.is_file():
            continue
        if not _is_scan_suffix(candidate):
            continue
        if not _is_under_scan_roots(candidate, root):
            continue
        resolved.append(candidate)
    return resolved


def _is_allowed(path: Path, root: Path) -> bool:
    """Return whether path is explicitly allowed by policy."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel in ALLOWED_PATHS


def _constant_value(node: ast.AST):
    """Return the literal value for legacy and modern constant nodes."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.NameConstant):
        return node.value
    if isinstance(node, ast.Str):
        return node.s
    return None


def _is_forbidden_bool_constant(node: ast.AST) -> bool:
    """Return whether AST node is the forbidden boolean literal."""
    return _constant_value(node) is FORBIDDEN_BOOL


def _is_json_dumps_call(node: ast.AST) -> bool:
    """Return whether one AST node resolves to json.dumps(...)."""
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and str(node.func.value.id or '').strip() == 'json'
        and str(node.func.attr or '').strip() == 'dumps'
    )


def _is_json_render_expr(node: ast.AST) -> bool:
    """Return whether one expression directly renders JSON text via json.dumps."""
    if _is_json_dumps_call(node):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _is_json_render_expr(node.left) or _is_json_render_expr(node.right)
    if not isinstance(node, ast.JoinedStr):
        return False
    return any(
        isinstance(value, ast.FormattedValue) and _is_json_render_expr(value.value)
        for value in node.values
    )


def _is_newline_constant(node: ast.AST) -> bool:
    """Return whether one node is the explicit newline string literal."""
    return _constant_value(node) == '\n'


def _is_raw_newline_json_render(node: ast.AST) -> bool:
    """Return whether one expression hand-rolls newline-terminated JSON text."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return (_is_newline_constant(node.right) and _is_json_render_expr(node.left)) or (
            _is_newline_constant(node.left) and _is_json_render_expr(node.right)
        )
    if not isinstance(node, ast.JoinedStr):
        return False
    has_newline = any(
        isinstance(constant, str) and '\n' in constant
        for constant in (_constant_value(value) for value in node.values)
    )
    return has_newline and _is_json_render_expr(node)


def _collect_path_issues(path: Path, root: Path) -> List[str]:
    """Collect JSON rendering issues for one Python source file."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    if rel in ALLOWED_PATHS:
        return []
    try:
        source = read_text(path, encoding='utf-8')
    except OSError:
        return []
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError as exc:
        lineno = exc.lineno or 1
        return [f'{rel}:{lineno}: unable to parse while checking canonical JSON rendering']
    issues: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                if keyword.arg != FORBIDDEN_KEYWORD:
                    continue
                if _is_forbidden_bool_constant(keyword.value):
                    issues.append(
                        f'{rel}:{node.lineno}: explicit {FORBIDDEN_KEYWORD}=False disables canonical JSON escaping'
                    )
        if _is_raw_newline_json_render(node):
            issues.append(f'{rel}:{node.lineno}: {RAW_RENDER_ISSUE}')
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] = ()) -> int:
    """CLI entrypoint."""
    args = _parse_args(list(argv) if argv else list(sys.argv[1:]))
    root = repo_root()
    offenders: List[str] = []
    for path in _resolve_scan_paths(root, args):
        if _is_allowed(path, root):
            continue
        offenders.extend(_collect_path_issues(path, root))

    if offenders:
        emit_check_failure_report(
            'JSON rendering',
            issues=offenders,
            hint=(
                'use canonical JSON escaping and canonical JSON serializers for repo Python '
                'sources; do not pass ensure_ascii=False or hand-roll json.dumps(...)+ newline'
            ),
        )
        return 1

    emit_check_success('JSON rendering')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
