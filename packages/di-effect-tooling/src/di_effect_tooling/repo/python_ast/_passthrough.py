"""Python AST pass-through function inspection helpers.

Responsibility: identify high-confidence functions that only forward their signature.
Usage: import from convergence and portability policy checks that reject no-op wrapper functions.
Boundary: pure AST inspection only; no filesystem, CLI, or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple
from typing import Union

# ============================================================================
# Types and Constants
# ============================================================================

_FunctionNode = Union[ast.FunctionDef, ast.AsyncFunctionDef]

# ============================================================================
# Public API
# ============================================================================


def import_aliases(
    node: ast.AST,
    *,
    include_relative: bool = True,
) -> Dict[str, str]:
    """Return local import bindings introduced by one import statement."""
    if isinstance(node, ast.Import):
        return _plain_import_aliases(node)
    if not isinstance(node, ast.ImportFrom):
        return {}
    return _from_import_aliases(node, include_relative=include_relative)


def module_import_aliases(
    tree: ast.AST,
    *,
    include_relative: bool = True,
) -> Dict[str, str]:
    """Return module-level import bindings by local name."""
    aliases: Dict[str, str] = {}
    for node in getattr(tree, 'body', ()):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            aliases.update(import_aliases(node, include_relative=include_relative))
    return aliases


def module_function_names(tree: ast.AST) -> Set[str]:
    """Return module-level function names."""
    names: Set[str] = set()
    for node in getattr(tree, 'body', ()):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(node.name)
    return names


def resolve_dotted_name(node: ast.AST, aliases: Mapping[str, str]) -> str:
    """Resolve a Name or Attribute node through import aliases."""
    if isinstance(node, ast.Name):
        return aliases.get(node.id, node.id)
    if not isinstance(node, ast.Attribute):
        return ''
    parent = resolve_dotted_name(node.value, aliases)
    if not parent:
        return ''
    return f'{parent}.{node.attr}'


def function_body_without_docstring(node: ast.AST) -> List[ast.stmt]:
    """Return a function body without one leading docstring statement."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return []
    body = list(node.body)
    if not body:
        return body
    first = body[0]
    if (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        return body[1:]
    return body


def function_passthrough_target(
    node: ast.AST,
    *,
    module_aliases: Mapping[str, str],
    module_functions: Set[str],
    allow_local_imports: bool = False,
    allow_expression_call: bool = False,
    require_private: bool = False,
    reject_decorated: bool = False,
    skip_type_targets: bool = False,
) -> str:
    """Return the target for a function that only forwards its parameters."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return ''
    if require_private and (not node.name.startswith('_') or node.name.startswith('__')):
        return ''
    if reject_decorated and node.decorator_list:
        return ''
    aliases = dict(module_aliases)
    call = _function_passthrough_call(
        node,
        aliases=aliases,
        allow_local_imports=allow_local_imports,
        allow_expression_call=allow_expression_call,
    )
    if call is None or not _call_forwards_signature(node, call):
        return ''
    if isinstance(call.func, ast.Name) and call.func.id in module_functions:
        return call.func.id
    target = resolve_dotted_name(call.func, aliases)
    if skip_type_targets and _looks_like_type_target(target):
        return ''
    return target


# ============================================================================
# Private Helpers
# ============================================================================


def _plain_import_aliases(node: ast.Import) -> Dict[str, str]:
    aliases: Dict[str, str] = {}
    for alias in node.names:
        target = str(alias.name or '').strip()
        if not target:
            continue
        local = str(alias.asname or target.split('.', 1)[0]).strip()
        if local:
            aliases[local] = target if alias.asname else local
    return aliases


def _from_import_aliases(
    node: ast.ImportFrom,
    *,
    include_relative: bool,
) -> Dict[str, str]:
    level = int(node.level or 0)
    if level and not include_relative:
        return {}
    module = str(node.module or '').strip()
    if not module and not level:
        return {}
    prefix = '.' * level
    aliases: Dict[str, str] = {}
    for alias in node.names:
        symbol = str(alias.name or '').strip()
        if not symbol or symbol == '*':
            continue
        local = str(alias.asname or symbol).strip()
        if not local:
            continue
        aliases[local] = f'{prefix}{module}.{symbol}' if module else f'{prefix}{symbol}'
    return aliases


def _function_passthrough_call(
    node: _FunctionNode,
    *,
    aliases: Dict[str, str],
    allow_local_imports: bool,
    allow_expression_call: bool,
) -> Optional[ast.Call]:
    body = function_body_without_docstring(node)
    if not body:
        return None
    for statement in body[:-1]:
        if not allow_local_imports or not isinstance(statement, (ast.Import, ast.ImportFrom)):
            return None
        aliases.update(import_aliases(statement, include_relative=False))
    last = body[-1]
    if isinstance(last, ast.Return) or (allow_expression_call and isinstance(last, ast.Expr)):
        value = last.value
    else:
        return None
    if isinstance(value, ast.Await):
        value = value.value
    return value if isinstance(value, ast.Call) else None


def _call_forwards_signature(node: _FunctionNode, call: ast.Call) -> bool:
    positional, posonly_count, kwonly, vararg, kwarg = _forward_signature(node)
    used: Set[str] = set()
    if not _consume_positional_forwarding(call.args, positional, vararg, used):
        return False
    if not _consume_keyword_forwarding(
        call.keywords,
        positional=positional,
        posonly_count=posonly_count,
        kwonly=kwonly,
        kwarg=kwarg,
        used=used,
    ):
        return False
    return used == _expected_forward_names(positional, kwonly, vararg, kwarg)


def _consume_positional_forwarding(
    arguments: List[ast.expr],
    positional: Tuple[str, ...],
    vararg: str,
    used: Set[str],
) -> bool:
    positional_index = 0
    saw_vararg = False
    for value in arguments:
        if isinstance(value, ast.Starred):
            if not _consume_starred_forward(
                value,
                vararg=vararg,
                expected_index=positional_index,
                positional_count=len(positional),
                saw_vararg=saw_vararg,
                used=used,
            ):
                return False
            saw_vararg = True
            continue
        if positional_index >= len(positional):
            return False
        expected_param = positional[positional_index]
        if _forwarded_name(value) != expected_param:
            return False
        used.add(expected_param)
        positional_index += 1
    return True


def _consume_starred_forward(
    value: ast.Starred,
    *,
    vararg: str,
    expected_index: int,
    positional_count: int,
    saw_vararg: bool,
    used: Set[str],
) -> bool:
    if not vararg or saw_vararg or expected_index != positional_count:
        return False
    if _forwarded_name(value.value) != vararg:
        return False
    used.add(vararg)
    return True


def _consume_keyword_forwarding(
    keywords: List[ast.keyword],
    *,
    positional: Tuple[str, ...],
    posonly_count: int,
    kwonly: Tuple[str, ...],
    kwarg: str,
    used: Set[str],
) -> bool:
    saw_kwarg = False
    for keyword in keywords:
        if keyword.arg is None:
            if not _consume_kwargs_forward(keyword, kwarg=kwarg, saw_kwarg=saw_kwarg, used=used):
                return False
            saw_kwarg = True
            continue
        if not _consume_named_keyword_forward(
            keyword,
            positional=positional,
            posonly_count=posonly_count,
            kwonly=kwonly,
            used=used,
        ):
            return False
    return True


def _consume_kwargs_forward(
    keyword: ast.keyword,
    *,
    kwarg: str,
    saw_kwarg: bool,
    used: Set[str],
) -> bool:
    if not kwarg or saw_kwarg or _forwarded_name(keyword.value) != kwarg:
        return False
    used.add(kwarg)
    return True


def _consume_named_keyword_forward(
    keyword: ast.keyword,
    *,
    positional: Tuple[str, ...],
    posonly_count: int,
    kwonly: Tuple[str, ...],
    used: Set[str],
) -> bool:
    if keyword.arg in used or keyword.arg in positional[:posonly_count]:
        return False
    if keyword.arg not in set(positional) and keyword.arg not in set(kwonly):
        return False
    if _forwarded_name(keyword.value) != keyword.arg:
        return False
    used.add(keyword.arg)
    return True


def _expected_forward_names(
    positional: Tuple[str, ...],
    kwonly: Tuple[str, ...],
    vararg: str,
    kwarg: str,
) -> Set[str]:
    expected_names = set(positional) | set(kwonly)
    if vararg:
        expected_names.add(vararg)
    if kwarg:
        expected_names.add(kwarg)
    return expected_names


def _forwarded_name(value: ast.AST) -> str:
    return value.id if isinstance(value, ast.Name) else ''


def _forward_signature(
    node: _FunctionNode,
) -> Tuple[Tuple[str, ...], int, Tuple[str, ...], str, str]:
    args = node.args
    posonly = tuple(arg.arg for arg in getattr(args, 'posonlyargs', ()))
    pos_or_kw = tuple(arg.arg for arg in args.args)
    kwonly = tuple(arg.arg for arg in args.kwonlyargs)
    vararg = args.vararg.arg if args.vararg is not None else ''
    kwarg = args.kwarg.arg if args.kwarg is not None else ''
    return posonly + pos_or_kw, len(posonly), kwonly, vararg, kwarg


def _looks_like_type_target(target: str) -> bool:
    if not target:
        return False
    leaf = target.rsplit('.', 1)[-1]
    return bool(leaf[:1].isupper())
