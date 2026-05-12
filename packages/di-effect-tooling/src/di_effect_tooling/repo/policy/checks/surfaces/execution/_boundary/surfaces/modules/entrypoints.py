"""Module-executed entrypoint issue collection helpers.

Responsibility: reject repo-owned ``python -m`` targets referenced by governed Python and
operational surfaces when they resolve to import-only file modules or non-executable packages.
Usage: import from execution-boundary orchestration or focused contract tests.
Boundary: repository inspection only; no command execution or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast
from xml.etree import ElementTree as StdlibElementTree

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading as boundary_policy
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.python_ast.resolution.literals import is_literal_value
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

# ============================================================================
# Types and Constants
# ============================================================================

try:
    from defusedxml import ElementTree as _DefusedElementTree
except ModuleNotFoundError:
    _SafeElementTree = cast(Any, StdlibElementTree)
else:
    _SafeElementTree = cast(Any, _DefusedElementTree)
_ENTRYPOINT_GUARD_TOKEN = "if __name__ == '__main__':"  # noqa: S105
_MODULE_COMMAND_BUILDERS = frozenset({'build_module_command'})
_DIRECT_PYTHON_MODULE_CONTEXTS = frozenset(
    {
        'command array',
        'guidance string',
        'justfile',
        'tooling toml',
        'pkgdata toml',
        'run configuration',
    }
)
_GUIDANCE_MODULE_RE = re.compile(
    r'python -m ((?:[A-Za-z_][A-Za-z0-9_]*\.)*[A-Za-z_][A-Za-z0-9_]*)(?![A-Za-z0-9_.<])'
)
_CALLSITE_PREVIEW_LIMIT = 2
_Callsite = Tuple[str, int, str]
_ModuleReference = Tuple[str, _Callsite]

# ============================================================================
# Public API
# ============================================================================


def collect_module_execution_entrypoint_issues(root: Path) -> List[str]:
    """Collect repo-owned module targets that are invoked via ``python -m`` but not executable."""
    issues: List[str] = []
    for module_name, callsites in _collect_module_references(root).items():
        if _is_repo_owned_module_name(module_name) and _has_command_builder_callsite(callsites):
            issues.append(_format_command_builder_issue(module_name, callsites))
            continue
        if _is_repo_owned_module_name(module_name) and _has_direct_python_module_callsite(
            callsites
        ):
            issues.append(_format_canonical_command_plane_issue(module_name, callsites))
            continue
        target = _resolve_repo_module_path(root, module_name)
        if target is None:
            continue
        if target.name == '__main__.py':
            continue
        if target.name == '__init__.py':
            issues.append(_format_package_issue(root, module_name, target, callsites))
            continue
        tree = _parse_python(target)
        if tree is not None and _has_main_guard(tree):
            continue
        issues.append(_format_file_issue(root, module_name, target, callsites))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_python_scan_paths(root: Path) -> Sequence[Path]:
    return _collect_globbed_paths(
        root,
        patterns=boundary_policy.MODULE_EXECUTION_PACKAGE_SRC_GLOBS,
        suffix='*.py',
    )


def _has_main_guard(tree: ast.Module) -> bool:
    return any(_is_main_guard(node) for node in tree.body)


def _is_main_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if not isinstance(test, ast.Compare):
        return False
    if len(test.ops) != 1 or len(test.comparators) != 1:
        return False
    left = test.left
    right = test.comparators[0]

    def _is_name(expr: ast.AST) -> bool:
        return isinstance(expr, ast.Name) and expr.id == '__name__'

    def _is_main(expr: ast.AST) -> bool:
        return is_literal_value(expr, '__main__')

    return (_is_name(left) and _is_main(right)) or (_is_name(right) and _is_main(left))


def _collect_module_references(root: Path) -> Dict[str, Tuple[_Callsite, ...]]:
    findings: Dict[str, List[_Callsite]] = {}
    for module_name, callsite in _iter_python_surface_module_references(root):
        _record_module_reference(findings, module_name, callsite)
    for module_name, callsite in _iter_operational_surface_module_references(root):
        _record_module_reference(findings, module_name, callsite)
    return {
        module_name: tuple(dict.fromkeys(callsites))
        for module_name, callsites in sorted(findings.items())
    }


def _record_module_reference(
    findings: Dict[str, List[_Callsite]],
    module_name: str,
    callsite: _Callsite,
) -> None:
    findings.setdefault(module_name, []).append(callsite)


def _has_direct_python_module_callsite(callsites: Sequence[_Callsite]) -> bool:
    return any(context in _DIRECT_PYTHON_MODULE_CONTEXTS for _path, _line_no, context in callsites)


def _has_command_builder_callsite(callsites: Sequence[_Callsite]) -> bool:
    return any(context == 'command builder' for _path, _line_no, context in callsites)


def _is_repo_owned_module_name(module_name: str) -> bool:
    token = str(module_name or '').strip()
    return token.startswith(('di_effect_', 'examples.'))


def _iter_python_surface_module_references(root: Path) -> Iterable[_ModuleReference]:
    for path in _iter_python_scan_paths(root):
        rel_path = path.relative_to(root).as_posix()
        tree = _parse_python(path)
        if tree is None:
            continue
        for line_no, module_name, context in _iter_module_references(tree):
            yield module_name, (rel_path, line_no, context)


def _iter_operational_surface_module_references(root: Path) -> Iterable[_ModuleReference]:
    for path in _iter_text_surface_paths(root):
        context = 'justfile' if path.name == 'justfile' else _text_surface_context(path)
        yield from _iter_text_surface_module_references(
            root,
            path=path,
            context=context,
        )
    for path in _iter_run_configuration_paths(root):
        yield from _iter_run_configuration_module_references(root, path)


def _parse_python(path: Path) -> Optional[ast.Module]:
    try:
        return ast.parse(read_text(path, encoding='utf-8'), filename=path.as_posix())
    except (FileNotFoundError, SyntaxError):
        return None


def _iter_module_references(tree: ast.AST) -> Iterable[Tuple[int, str, str]]:
    findings: List[Tuple[int, str, str]] = []
    findings.extend(_iter_builder_module_references(tree))
    findings.extend(_iter_command_array_module_references(tree))
    findings.extend(_iter_guidance_module_references(tree))
    return tuple(dict.fromkeys(findings))


def _iter_builder_module_references(tree: ast.AST) -> Iterable[Tuple[int, str, str]]:
    findings: List[Tuple[int, str, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _call_name(node.func) not in _MODULE_COMMAND_BUILDERS or not node.args:
            continue
        module_name = _literal_string(node.args[0])
        if module_name is None:
            continue
        findings.append(
            (int(getattr(node.args[0], 'lineno', 1) or 1), module_name, 'command builder')
        )
    return tuple(findings)


def _iter_command_array_module_references(tree: ast.AST) -> Iterable[Tuple[int, str, str]]:
    findings: List[Tuple[int, str, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.List, ast.Tuple)):
            continue
        elements = list(node.elts)
        for index, element in enumerate(elements[:-1]):
            if _literal_string(element) != '-m' or index == 0:
                continue
            if not _looks_like_python_token(elements[index - 1]):
                continue
            module_name = _literal_string(elements[index + 1])
            if module_name is None:
                continue
            findings.append(
                (
                    int(getattr(elements[index + 1], 'lineno', 1) or 1),
                    module_name,
                    'command array',
                )
            )
    return tuple(findings)


def _iter_guidance_module_references(tree: ast.AST) -> Iterable[Tuple[int, str, str]]:
    findings: List[Tuple[int, str, str]] = []
    for node in ast.walk(tree):
        text = string_literal_value(node)
        if text is None:
            continue
        for module_name in _GUIDANCE_MODULE_RE.findall(text.strip()):
            findings.append((int(getattr(node, 'lineno', 1) or 1), module_name, 'guidance string'))
    return tuple(findings)


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ''


def _literal_string(node: ast.AST) -> Optional[str]:
    value = string_literal_value(node)
    if value is None:
        return None
    text = value.strip()
    return text or None


def _looks_like_python_token(node: ast.AST) -> bool:
    literal = _literal_string(node)
    if literal is not None:
        basename = Path(literal).name.lower()
        return basename.startswith('python')
    if isinstance(node, ast.Name):
        name = node.id.strip().lower()
        return 'python' in name
    if isinstance(node, ast.Attribute):
        parts: List[str] = []
        current: ast.AST = node
        while isinstance(current, ast.Attribute):
            parts.append(current.attr.strip().lower())
            current = current.value
        if isinstance(current, ast.Name):
            parts.append(current.id.strip().lower())
        dotted = '.'.join(reversed([part for part in parts if part]))
        return dotted == 'sys.executable' or 'python' in dotted
    return False


def _collect_globbed_paths(
    root: Path,
    *,
    patterns: Sequence[str],
    suffix: Optional[str] = None,
    include_directories: bool = False,
) -> Sequence[Path]:
    found: List[Path] = []
    seen = set()
    for pattern in patterns:
        for path in root.glob(pattern):
            candidates = _expand_glob_candidate(
                path,
                suffix=suffix,
                include_directories=include_directories,
            )
            for candidate in candidates:
                if not _glob_candidate_is_expected_kind(
                    candidate,
                    include_directories=include_directories,
                ):
                    continue
                resolved = candidate.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                found.append(candidate)
    return tuple(sorted(found))


def _expand_glob_candidate(
    path: Path,
    *,
    suffix: Optional[str],
    include_directories: bool,
) -> Sequence[Path]:
    if suffix is None:
        return (path,) if include_directories or path.is_file() else ()
    if path.is_dir():
        return tuple(path.rglob(suffix))
    return (path,) if path.match(suffix) else ()


def _glob_candidate_is_expected_kind(
    path: Path,
    *,
    include_directories: bool,
) -> bool:
    if not path.exists():
        return False
    if include_directories:
        return path.is_dir()
    return path.is_file()


def _iter_text_surface_paths(root: Path) -> Sequence[Path]:
    return _collect_globbed_paths(
        root,
        patterns=boundary_policy.MODULE_EXECUTION_TEXT_SURFACE_GLOBS,
    )


def _iter_run_configuration_paths(root: Path) -> Sequence[Path]:
    return _collect_globbed_paths(
        root,
        patterns=boundary_policy.MODULE_EXECUTION_RUN_CONFIGURATION_GLOBS,
    )


def _text_surface_context(path: Path) -> str:
    parts = set(path.parts)
    if 'pkgdata' in parts:
        return 'pkgdata toml'
    return 'tooling toml'


def _iter_text_surface_module_references(
    root: Path,
    *,
    path: Path,
    context: str,
) -> Iterable[_ModuleReference]:
    if not path.is_file():
        return ()
    rel_path = path.relative_to(root).as_posix()
    findings: List[_ModuleReference] = []
    for line_no, raw_line in enumerate(read_lines(path, encoding='utf-8'), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        for module_name in _GUIDANCE_MODULE_RE.findall(stripped):
            findings.append((module_name, (rel_path, line_no, context)))
    return tuple(dict.fromkeys(findings))


def _iter_run_configuration_module_references(root: Path, path: Path) -> Iterable[_ModuleReference]:
    text = read_text(path, encoding='utf-8')
    try:
        root_element = _SafeElementTree.fromstring(text)
    except StdlibElementTree.ParseError:
        return ()

    rel_path = path.relative_to(root).as_posix()
    findings: List[_ModuleReference] = []
    for configuration in root_element.iter('configuration'):
        module_name = _extract_run_configuration_module_name(configuration)
        if module_name is None:
            continue
        line_no = _find_text_line_number(
            text,
            f'name="SCRIPT_NAME" value="{module_name}"',
        )
        findings.append((module_name, (rel_path, line_no, 'run configuration')))
    return tuple(dict.fromkeys(findings))


def _extract_run_configuration_module_name(
    configuration: StdlibElementTree.Element,
) -> Optional[str]:
    options = {
        str(option.get('name') or '').strip(): str(option.get('value') or '').strip()
        for option in configuration.findall('option')
        if str(option.get('name') or '').strip()
    }
    if options.get('MODULE_MODE', '').lower() != 'true':
        return None
    module_name = options.get('SCRIPT_NAME', '').strip()
    return module_name or None


def _find_text_line_number(text: str, token: str) -> int:
    index = text.find(token)
    if index < 0:
        return 1
    return text.count('\n', 0, index) + 1


def _resolve_repo_module_path(root: Path, module_name: str) -> Optional[Path]:
    module_parts = Path(*module_name.split('.'))
    packages_root = root / 'packages'
    if not packages_root.is_dir():
        return None
    for src_root in _collect_globbed_paths(
        root,
        patterns=boundary_policy.MODULE_EXECUTION_PACKAGE_SRC_GLOBS,
        include_directories=True,
    ):
        file_path = src_root / module_parts.with_suffix('.py')
        if file_path.is_file():
            return file_path
        package_main = src_root / module_parts / '__main__.py'
        if package_main.is_file():
            return package_main
        package_init = src_root / module_parts / '__init__.py'
        if package_init.is_file():
            return package_init
    return None


def _format_file_issue(
    root: Path,
    module_name: str,
    target: Path,
    callsites: Sequence[_Callsite],
) -> str:
    return (
        f'{target.relative_to(root).as_posix()}: repo-owned module "{module_name}" is invoked via python -m callsites but the file '
        f'entrypoint has no explicit __main__ guard; add "{_ENTRYPOINT_GUARD_TOKEN}" or route callers to a package '
        f'__main__.py surface; callsites: {_format_callsite_preview(callsites)}'
    )


def _format_package_issue(
    root: Path,
    module_name: str,
    target: Path,
    callsites: Sequence[_Callsite],
) -> str:
    rel_target = target.relative_to(root).as_posix()
    return (
        '{}: repo-owned package module "{}" is invoked via python -m callsites but the package '
        'has no __main__.py surface; add "{}" or route callers to an executable file module; '
        'callsites: {}'
    ).format(
        rel_target,
        module_name,
        target.with_name('__main__.py').relative_to(root).as_posix(),
        _format_callsite_preview(callsites),
    )


def _format_canonical_command_plane_issue(
    module_name: str,
    callsites: Sequence[_Callsite],
) -> str:
    return (
        f'repo-owned module "{module_name}" is invoked via python -m callsites; use the canonical '
        f'di-effect command-plane surface instead; callsites: {_format_callsite_preview(callsites)}'
    )


def _format_command_builder_issue(
    module_name: str,
    callsites: Sequence[_Callsite],
) -> str:
    return (
        f'repo-owned module "{module_name}" is used as a command-builder target; use the '
        'canonical di-effect command-plane tool id or public command surface instead; '
        f'callsites: {_format_callsite_preview(callsites)}'
    )


def _format_callsite_preview(callsites: Sequence[_Callsite]) -> str:
    callsite_preview = ', '.join(
        f'{path}:{line_no} [{context}]'
        for path, line_no, context in callsites[:_CALLSITE_PREVIEW_LIMIT]
    )
    if len(callsites) > _CALLSITE_PREVIEW_LIMIT:
        callsite_preview = f'{callsite_preview}, +{len(callsites) - _CALLSITE_PREVIEW_LIMIT} more'
    return callsite_preview
