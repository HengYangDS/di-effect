"""JSON-rendering inspection helpers.

Responsibility: resolve JSON-rendering policy scope and collect governed AST violations.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection logic only; no script bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import relative_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.paths.resolution import resolve_repo_input_path
from di_effect_tooling.repo.policy.checks.results import ScopedIssueResult
from di_effect_tooling.repo.python_ast.resolution.literals import is_literal_value
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope

from ._json.policy import JSON_RENDERING_ALLOWED_PATHS
from ._json.policy import JSON_RENDERING_FORBIDDEN_BOOL
from ._json.policy import JSON_RENDERING_FORBIDDEN_KEYWORD
from ._json.policy import JSON_RENDERING_POLICY_DEFAULT_PATH
from ._json.policy import JSON_RENDERING_SCAN_ROOTS
from ._json.policy import JSON_RENDERING_SCAN_SUFFIXES

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'JSON rendering'
CHECK_HINT = (
    'use canonical JSON escaping and canonical JSON serializers for repo Python sources; '
    'do not pass ensure_ascii=False or hand-roll json.dumps(...)+ newline'
)
SCOPE_ROOTS = frozenset(JSON_RENDERING_SCAN_ROOTS)
SUPPORTED_SUFFIXES = JSON_RENDERING_SCAN_SUFFIXES
SUPPORTED_SUFFIX_SET = frozenset(suffix.lower() for suffix in SUPPORTED_SUFFIXES)
ALLOWED_PATHS = frozenset(JSON_RENDERING_ALLOWED_PATHS)
FORBIDDEN_KEYWORD = JSON_RENDERING_FORBIDDEN_KEYWORD
FORBIDDEN_BOOL = JSON_RENDERING_FORBIDDEN_BOOL
RAW_RENDER_ISSUE = 'raw newline-terminated json.dumps render bypasses canonical JSON serializer'
CACHE_ENV = 'DI_EFFECT_JSON_RENDERING_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_JSON_RENDERING_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/quality/json_rendering.json')
CACHE_KEY = 'json-rendering'

# ============================================================================
# Public API
# ============================================================================


def resolve_json_rendering_scope_paths(
    root: Path,
    *,
    explicit_paths: Optional[Sequence[str]],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Tuple[Tuple[Path, ...], Optional[str]]:
    """Resolve governed paths from explicit inputs, diff scope, or full policy roots."""
    scope_notice: Optional[str] = None
    if explicit_paths:
        candidates = tuple(resolve_repo_input_path(root, raw) for raw in explicit_paths)
    elif changed_only:
        changed = git_changed_files(root, base, head, include_untracked=False)
        if changed is None:
            scope_notice = 'unable to resolve git changed files; falling back to full policy scope'
            candidates = tuple(_iter_scope_paths(root))
        else:
            candidates = tuple(resolve_repo_input_path(root, rel) for rel in changed)
    else:
        candidates = tuple(_iter_scope_paths(root))

    resolved: List[Path] = []
    seen = set()
    for candidate in candidates:
        if candidate is None or candidate in seen:
            continue
        seen.add(candidate)
        if not candidate.is_file():
            continue
        if not _has_supported_suffix(candidate):
            continue
        if not _is_under_scope_roots(candidate, root):
            continue
        resolved.append(candidate)
    return tuple(resolved), scope_notice


def collect_json_rendering_check_result(
    root: Path,
    *,
    explicit_paths: Optional[Sequence[str]],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> ScopedIssueResult:
    """Collect one full JSON-rendering check result."""
    scope_paths, scope_notice = resolve_json_rendering_scope_paths(
        root,
        explicit_paths=explicit_paths,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    issues: List[str] = []
    for path in scope_paths:
        if _is_allowed(path, root):
            continue
        issues.extend(_collect_path_issues(path, root))
    return ScopedIssueResult(
        scope_paths=scope_paths,
        issues=tuple(issues),
        scope_notice=scope_notice,
    )


def compute_json_rendering_fingerprint(
    root: Path,
    *,
    explicit_paths: Optional[Sequence[str]] = None,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> Optional[str]:
    """Return a stat fingerprint for JSON-rendering policy inputs."""
    scope_paths, scope_notice = resolve_json_rendering_scope_paths(
        root,
        explicit_paths=explicit_paths,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    tokens = [
        f'{CACHE_KEY}:v{CACHE_VERSION}',
        'paths:' + '\0'.join(str(path) for path in explicit_paths or ()),
        f'changed_only:{int(changed_only)}',
        f'base:{base or ""}',
        f'head:{head or ""}',
        f'scope_notice:{scope_notice or ""}',
        'scan_roots:' + '\0'.join(sorted(SCOPE_ROOTS)),
        'scan_suffixes:' + '\0'.join(SUPPORTED_SUFFIXES),
        'allowed:' + '\0'.join(sorted(ALLOWED_PATHS)),
        f'rule:{FORBIDDEN_KEYWORD}:{FORBIDDEN_BOOL}',
    ]
    inputs = [root / JSON_RENDERING_POLICY_DEFAULT_PATH, Path(__file__).resolve()]
    inputs.extend(sorted(path.resolve() for path in scope_paths))
    if not append_path_stat_tokens(tokens, inputs):
        return None
    return fingerprint_tokens(tokens)


def compute_json_rendering_repo_state(
    root: Path,
    *,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[dict]:
    """Return a cheap repo-state summary for full JSON-rendering cache hits."""
    return json_rendering_repo_state_scope(root).compute(root, env=env)


def json_rendering_repo_state_scope(root: Path) -> RepoStateScope:
    """Return the JSON-rendering repo-state scope."""
    return RepoStateScope(
        path_globs=_json_rendering_repo_state_globs(),
        static_paths=(root / JSON_RENDERING_POLICY_DEFAULT_PATH, Path(__file__).resolve()),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _json_rendering_repo_state_globs() -> Tuple[str, ...]:
    return tuple(
        f'{str(rel_root).strip().strip("/")}/**/*{suffix}'
        for rel_root in sorted(SCOPE_ROOTS)
        for suffix in SUPPORTED_SUFFIXES
    )


def _iter_scope_paths(root: Path) -> Iterable[Path]:
    found = {}
    for rel_root in SCOPE_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SUPPORTED_SUFFIXES):
            rel = relative_path(path, root, resolve=True) or ''
            if not rel:
                continue
            found.setdefault(rel, path.resolve())
    for rel in sorted(found):
        yield found[rel]


def _has_supported_suffix(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_SUFFIX_SET


def _is_under_scope_roots(path: Path, root: Path) -> bool:
    rel = relative_path(path, root, resolve=True) or ''
    return any(rel == scope_root or rel.startswith(scope_root + '/') for scope_root in SCOPE_ROOTS)


def _is_allowed(path: Path, root: Path) -> bool:
    return (relative_path(path, root, resolve=True) or '') in ALLOWED_PATHS


def _is_forbidden_bool_constant(node: ast.AST) -> bool:
    return is_literal_value(node, FORBIDDEN_BOOL)


def _is_json_dumps_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and str(node.func.value.id or '').strip() == 'json'
        and str(node.func.attr or '').strip() == 'dumps'
    )


def _is_json_render_expr(node: ast.AST) -> bool:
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
    return is_literal_value(node, '\n')


def _is_raw_newline_json_render(node: ast.AST) -> bool:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return (_is_newline_constant(node.right) and _is_json_render_expr(node.left)) or (
            _is_newline_constant(node.left) and _is_json_render_expr(node.right)
        )
    if not isinstance(node, ast.JoinedStr):
        return False
    has_newline = any(
        '\n' in text
        for value in node.values
        for text in (string_literal_value(value),)
        if text is not None
    )
    return has_newline and _is_json_render_expr(node)


def _collect_path_issues(path: Path, root: Path) -> List[str]:
    rel = relative_path(path, root, resolve=True) or ''
    if not rel or rel in ALLOWED_PATHS:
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
                        f'{rel}:{_node_lineno(node)}: explicit {FORBIDDEN_KEYWORD}=False disables canonical JSON escaping'
                    )
        if _is_raw_newline_json_render(node):
            issues.append(f'{rel}:{_node_lineno(node)}: {RAW_RENDER_ISSUE}')
    return issues


def _node_lineno(node: ast.AST) -> int:
    lineno = getattr(node, 'lineno', 1)
    return lineno if isinstance(lineno, int) else 1
