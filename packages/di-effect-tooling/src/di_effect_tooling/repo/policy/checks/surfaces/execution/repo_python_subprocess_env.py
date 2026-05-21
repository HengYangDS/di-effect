"""Repo Python subprocess env issue collection helpers.

Responsibility: require explicit repo-bootstrap env wiring when tracked repo surfaces execute
repo-owned Python modules in subprocesses.
Usage: import from execution-boundary orchestration or focused contract tests.
Boundary: repository inspection only; no command execution or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_SCAN_ROOTS
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from di_effect_tooling.repo.python_ast.resolution.literals import is_literal_value
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

# ============================================================================
# Types and Constants
# ============================================================================

_SCAN_ROOTS = (
    Path('packages'),
    Path('.githooks'),
)
_REPO_MODULE_PREFIXES = (
    'di_effect_',
    'di_effect_tooling.repo.commands.',
)
_MODULE_COMMAND_BUILDERS = frozenset(
    {
        'build_command_plane_module_command',
        'build_module_command',
    }
)
_LOCAL_PREFIX_WRAPPERS = frozenset({'env', 'gtimeout', 'nice', 'nohup', 'stdbuf', 'timeout'})
_REMOTE_EXEC_PREFIXES = frozenset({'docker', 'kubectl', 'podman', 'ssh'})
_SUBPROCESS_RUN_ATTRS = frozenset({'run', 'Popen', 'call'})
_EXECUTION_TEXT_TOKENS = ('run_command', 'subprocess.')
_AssignmentMap = dict[ast.AST, dict[str, list[tuple[int, ast.AST]]]]

# ============================================================================
# Public API
# ============================================================================


def collect_repo_python_subprocess_env_issues(root: Path) -> list[str]:
    """Collect repo-module subprocess callsites that omit or fake env bootstrap."""
    issues: list[str] = []
    for path in _iter_scan_paths(root):
        issues.extend(_collect_path_repo_python_subprocess_env_issues(root, path))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    yield from iter_repo_python_paths(
        root,
        _SCAN_ROOTS,
        include_extensionless_roots=GITHOOK_EXTENSIONLESS_SCAN_ROOTS,
    )


def _collect_path_repo_python_subprocess_env_issues(root: Path, path: Path) -> list[str]:
    text = _read_python(path)
    if text is None or not _may_contain_repo_python_subprocess(text):
        return []
    tree = _parse_python(path, text)
    if tree is None:
        return []
    parent_map = _build_parent_map(tree)
    assignments = _collect_scope_assignments(tree, parent_map)
    rel_path = path.relative_to(root).as_posix()
    issues: list[str] = []
    for call in ast.walk(tree):
        if isinstance(call, ast.Call):
            issue = _repo_python_subprocess_env_issue(
                call,
                parent_map=parent_map,
                assignments=assignments,
                module_scope=tree,
                rel_path=rel_path,
            )
            if issue is not None:
                issues.append(issue)
    return issues


def _repo_python_subprocess_env_issue(
    call: ast.Call,
    *,
    parent_map: dict[ast.AST, ast.AST],
    assignments: _AssignmentMap,
    module_scope: ast.Module,
    rel_path: str,
) -> str | None:
    call_kind = _execution_call_kind(call)
    if not call_kind:
        return None
    command_expr = _resolve_command_argument(call)
    if command_expr is None:
        return None
    scope = _resolve_scope_node(call, parent_map)
    line_no = int(getattr(call, 'lineno', 1) or 1)
    module_name = _resolve_repo_module_name(
        command_expr,
        scope,
        module_scope,
        assignments,
        line_no=line_no,
    )
    if module_name is None:
        return None
    env_expr = _resolve_env_argument(call)
    suspicious_env = _suspicious_env_label(
        env_expr,
        scope,
        module_scope,
        assignments,
        line_no=line_no,
    )
    if env_expr is None or _is_explicit_none(env_expr):
        return (
            f'{rel_path}:{line_no}: repo Python module subprocess "{module_name}" via {call_kind} has no explicit '
            'env=...; pass env=apply_pythonpath(root=...) or an explicit equivalent'
        )
    if suspicious_env is None:
        return None
    return (
        f'{rel_path}:{line_no}: repo Python module subprocess "{module_name}" via {call_kind} uses non-bootstrapped '
        f'env={suspicious_env}; pass env=apply_pythonpath(root=...) or an explicit equivalent'
    )


def _read_python(path: Path) -> str | None:
    try:
        return read_text(path, encoding='utf-8')
    except FileNotFoundError:
        return None


def _may_contain_repo_python_subprocess(text: str) -> bool:
    if not any(token in text for token in _EXECUTION_TEXT_TOKENS):
        return False
    return any(prefix in text for prefix in _REPO_MODULE_PREFIXES) or any(
        builder in text for builder in _MODULE_COMMAND_BUILDERS
    )


def _parse_python(path: Path, text: str) -> ast.Module | None:
    try:
        return ast.parse(text, filename=path.as_posix())
    except (FileNotFoundError, SyntaxError):
        return None


def _build_parent_map(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    parent_map: dict[ast.AST, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent_map[child] = node
    return parent_map


def _collect_scope_assignments(
    tree: ast.Module, parent_map: dict[ast.AST, ast.AST]
) -> _AssignmentMap:
    assignments: _AssignmentMap = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            value = node.value
            line_no = int(getattr(node, 'lineno', 1) or 1)
            for target in node.targets:
                _record_assignments(assignments, parent_map, target, value, line_no=line_no)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            _record_assignments(
                assignments,
                parent_map,
                node.target,
                node.value,
                line_no=int(getattr(node, 'lineno', 1) or 1),
            )
    for scope_assignments in assignments.values():
        for entries in scope_assignments.values():
            entries.sort(key=lambda item: item[0])
    return assignments


def _record_assignments(
    assignments: _AssignmentMap,
    parent_map: dict[ast.AST, ast.AST],
    target: ast.AST,
    value: ast.AST,
    *,
    line_no: int,
) -> None:
    scope = _resolve_scope_node(target, parent_map)
    for name in _assigned_names(target):
        assignments.setdefault(scope, {}).setdefault(name, []).append((line_no, value))


def _assigned_names(target: ast.AST) -> Iterable[str]:
    if isinstance(target, ast.Name):
        yield target.id
        return
    if isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            yield from _assigned_names(element)


def _resolve_scope_node(node: ast.AST, parent_map: dict[ast.AST, ast.AST]) -> ast.AST:
    current: ast.AST | None = node
    while current is not None:
        if isinstance(current, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef)):
            return current
        current = parent_map.get(current)
    raise RuntimeError('AST parent map lost module scope')


def _execution_call_kind(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name) and node.func.id == 'run_command':
        return 'run_command'
    if isinstance(node.func, ast.Attribute) and node.func.attr == 'run_command':
        return 'run_command'
    if (
        isinstance(node.func, ast.Attribute)
        and node.func.attr in _SUBPROCESS_RUN_ATTRS
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == 'subprocess'
    ):
        return f'subprocess.{node.func.attr}'
    return None


def _resolve_command_argument(node: ast.Call) -> ast.AST | None:
    if node.args:
        return node.args[0]
    for keyword in node.keywords:
        if keyword.arg in {'args', 'command'}:
            return keyword.value
    return None


def _resolve_env_argument(node: ast.Call) -> ast.AST | None:
    for keyword in node.keywords:
        if keyword.arg == 'env':
            return keyword.value
    return None


def _is_explicit_none(node: ast.AST) -> bool:
    return is_literal_value(node, None)


def _resolve_repo_module_name(
    node: ast.AST,
    scope: ast.AST,
    module_scope: ast.AST,
    assignments: _AssignmentMap,
    *,
    line_no: int,
    seen_names: tuple[str, ...] = (),
) -> str | None:
    if isinstance(node, ast.Name):
        name = node.id
        if name in seen_names:
            return None
        value = _resolve_assigned_value(name, scope, assignments, line_no=line_no)
        if value is None:
            value = _resolve_assigned_value(name, module_scope, assignments, line_no=line_no)
        if value is None:
            return None
        return _resolve_repo_module_name(
            value,
            scope,
            module_scope,
            assignments,
            line_no=line_no,
            seen_names=(*seen_names, name),
        )

    if isinstance(node, ast.Call):
        return _resolve_builder_module_name(node)

    elements = _flatten_sequence(
        node,
        scope,
        module_scope,
        assignments,
        line_no=line_no,
        seen_names=seen_names,
    )
    if elements is None:
        return None
    return _module_name_from_command_elements(
        elements,
        scope,
        module_scope,
        assignments,
        line_no=line_no,
    )


def _resolve_assigned_value(
    name: str,
    scope: ast.AST,
    assignments: _AssignmentMap,
    *,
    line_no: int,
) -> ast.AST | None:
    candidates = assignments.get(scope, {}).get(name, [])
    match: ast.AST | None = None
    for assignment_line, value in candidates:
        if assignment_line > line_no:
            break
        match = value
    return match


def _resolve_builder_module_name(node: ast.Call) -> str | None:
    if _call_name(node.func) not in _MODULE_COMMAND_BUILDERS or not node.args:
        return None
    module_name = _literal_string(node.args[0])
    if module_name is None or not _is_repo_module(module_name):
        return None
    return module_name


def _flatten_sequence(
    node: ast.AST,
    scope: ast.AST,
    module_scope: ast.AST,
    assignments: _AssignmentMap,
    *,
    line_no: int,
    seen_names: tuple[str, ...],
) -> list[ast.AST] | None:
    if isinstance(node, ast.Name):
        name = node.id
        if name in seen_names:
            return None
        value = _resolve_assigned_value(name, scope, assignments, line_no=line_no)
        if value is None:
            value = _resolve_assigned_value(name, module_scope, assignments, line_no=line_no)
        if value is None:
            return None
        return _flatten_sequence(
            value,
            scope,
            module_scope,
            assignments,
            line_no=line_no,
            seen_names=(*seen_names, name),
        )

    if not isinstance(node, (ast.List, ast.Tuple)):
        return None

    elements: list[ast.AST] = []
    for element in node.elts:
        if not isinstance(element, ast.Starred):
            elements.append(element)
            continue
        starred_elements = _flatten_sequence(
            element.value,
            scope,
            module_scope,
            assignments,
            line_no=line_no,
            seen_names=seen_names,
        )
        if starred_elements is None:
            # Unresolved starred suffixes should not hide a fixed `python -m module`
            # prefix that already proves this subprocess executes repo Python.
            continue
        elements.extend(starred_elements)
    return elements


def _module_name_from_command_elements(
    elements: Sequence[ast.AST],
    scope: ast.AST,
    module_scope: ast.AST,
    assignments: _AssignmentMap,
    *,
    line_no: int,
) -> str | None:
    for index, element in enumerate(elements[:-1]):
        if (
            _resolve_string_token(
                element,
                scope,
                module_scope,
                assignments,
                line_no=line_no,
            )
            != '-m'
        ):
            continue
        if index == 0 or not _looks_like_python_token(elements[index - 1]):
            continue
        module_name = _resolve_string_token(
            elements[index + 1],
            scope,
            module_scope,
            assignments,
            line_no=line_no,
        )
        if module_name is None or not _is_repo_module(module_name):
            continue
        if _is_remote_exec_python_invocation(
            elements,
            python_index=index - 1,
            scope=scope,
            module_scope=module_scope,
            assignments=assignments,
            line_no=line_no,
        ):
            continue
        return module_name
    return None


def _resolve_string_token(
    node: ast.AST,
    scope: ast.AST,
    module_scope: ast.AST,
    assignments: _AssignmentMap,
    *,
    line_no: int,
    seen_names: tuple[str, ...] = (),
) -> str | None:
    literal = _literal_string(node)
    if literal is not None:
        return literal
    if not isinstance(node, ast.Name):
        return None
    name = node.id
    if name in seen_names:
        return None
    value = _resolve_assigned_value(name, scope, assignments, line_no=line_no)
    if value is None:
        value = _resolve_assigned_value(name, module_scope, assignments, line_no=line_no)
    if value is None:
        return None
    return _resolve_string_token(
        value,
        scope,
        module_scope,
        assignments,
        line_no=line_no,
        seen_names=(*seen_names, name),
    )


def _suspicious_env_label(
    node: ast.AST | None,
    scope: ast.AST,
    module_scope: ast.AST,
    assignments: _AssignmentMap,
    *,
    line_no: int,
    seen_names: tuple[str, ...] = (),
) -> str | None:
    label: str | None = None
    if node is None:
        return label
    if _is_os_environ(node):
        label = 'os.environ'
    elif _is_dict_os_environ(node):
        label = 'dict(os.environ)'
    elif _is_os_environ_copy(node):
        label = 'os.environ.copy()'
    elif isinstance(node, ast.Name):
        name = node.id
        if name in seen_names:
            return None
        value = _resolve_assigned_value(name, scope, assignments, line_no=line_no)
        if value is None:
            value = _resolve_assigned_value(name, module_scope, assignments, line_no=line_no)
        if value is None:
            return None
        inner_label = _suspicious_env_label(
            value,
            scope,
            module_scope,
            assignments,
            line_no=line_no,
            seen_names=(*seen_names, name),
        )
        if inner_label is not None:
            label = f'{name}={inner_label}'
    return label


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ''


def _literal_string(node: ast.AST) -> str | None:
    value = string_literal_value(node)
    if value is None:
        return None
    token = value.strip()
    return token or None


def _looks_like_python_token(node: ast.AST) -> bool:
    literal = _literal_string(node)
    if literal is not None:
        return Path(literal).name.lower().startswith('python')
    if isinstance(node, ast.Name):
        return 'python' in node.id.strip().lower()
    if not isinstance(node, ast.Attribute):
        return False
    parts: list[str] = []
    current: ast.AST = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr.strip().lower())
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id.strip().lower())
    dotted = '.'.join(reversed([part for part in parts if part]))
    return dotted == 'sys.executable' or 'python' in dotted


def _is_remote_exec_python_invocation(
    elements: Sequence[ast.AST],
    *,
    python_index: int,
    scope: ast.AST,
    module_scope: ast.AST,
    assignments: _AssignmentMap,
    line_no: int,
) -> bool:
    if python_index <= 0:
        return False
    prefix_tokens: list[str] = []
    for element in elements[:python_index]:
        token = _resolve_string_token(
            element,
            scope,
            module_scope,
            assignments,
            line_no=line_no,
        )
        if token is not None:
            prefix_tokens.append(Path(token).name.lower())
    if not prefix_tokens:
        return False
    leader = prefix_tokens[0]
    if leader not in _REMOTE_EXEC_PREFIXES:
        return leader not in _LOCAL_PREFIX_WRAPPERS and (
            'exec' in prefix_tokens or 'run' in prefix_tokens
        )
    if leader == 'ssh':
        return True
    return 'exec' in prefix_tokens[1:] or 'run' in prefix_tokens[1:]


def _is_repo_module(module_name: str) -> bool:
    return any(module_name.startswith(prefix) for prefix in _REPO_MODULE_PREFIXES)


def _is_os_environ(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == 'os'
        and node.attr == 'environ'
    )


def _is_dict_os_environ(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == 'dict'
        and len(node.args) == 1
        and not node.keywords
        and _is_os_environ(node.args[0])
    )


def _is_os_environ_copy(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == 'copy'
        and not node.args
        and not node.keywords
        and _is_os_environ(node.func.value)
    )
