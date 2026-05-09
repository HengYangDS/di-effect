"""Portability-import inspection helpers.

Responsibility: inspect repository Python sources for disallowed portability or backport imports.
Usage: import from runtime orchestration or focused inspection tests.
Boundary: AST inspection and package dependency inspection only; no CLI or cache I/O.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

import di_effect_tooling.repo.python_portability.imports.policy as portability_imports_policy
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import safe_resolve
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.packaging.project_dependencies import extract_project_dependencies
from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.python_ast.inspection import iter_inline_python_commands
from di_effect_tooling.repo.python_ast.inspection import map_inline_script_lineno
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_REQUIREMENT_NAME_RE = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)')
_INLINE_PYTHON_COMMAND_HINTS = ('"-c"', "'-c'")

# ============================================================================
# Public API
# ============================================================================


def iter_python_files(root: Path, target: Path) -> Iterable[Path]:
    """Yield Python files under one target directory."""
    return iter_repo_paths_by_suffix(root, paths=[target], suffixes=['.py'])


def package_declares_dependency(package_dir: Path, requirement_name: str) -> bool:
    """Return whether package runtime dependencies include the given requirement."""
    pyproject_path = package_dir / 'pyproject.toml'
    try:
        project = load_project_table(pyproject_path)
        if project is None:
            return False
        dependencies = extract_project_dependencies(
            project,
            source_label=str(pyproject_path),
        )
    except (TypeError, ValueError):
        return False
    required = _normalize_requirement_name(requirement_name)
    if not required:
        return False
    declared = {_normalize_requirement_name(item) for item in dependencies if isinstance(item, str)}
    return required in declared


def scan_file(path: Path, *, is_script: bool) -> Tuple[List[Tuple[int, str]], bool]:
    """Scan one file for disallowed portability or backport imports."""
    hits: List[Tuple[int, str]] = []
    if 'di_effect_compat' in path.parts:
        return hits, False
    content = _read_source_text(path)
    if not _may_need_portability_scan(content):
        return hits, False
    try:
        tree = ast.parse(content, filename=str(path))
    except SyntaxError:
        return hits, bool(
            PORTABILITY_IMPORT_DEFAULTS.typing_backport_canonical_module
            and PORTABILITY_IMPORT_DEFAULTS.typing_backport_canonical_module in content
        )
    return _scan_ast(tree, content, is_script=is_script)


def find_disallowed_portability_modules(root: Path) -> List[Path]:
    """Return forbidden python portability module definitions present in the repository."""
    matches: List[Path] = []
    seen: Set[Path] = set()
    for src in package_src_paths(root):
        portability_package_dir = src / 'di_effect_compat'
        if not portability_package_dir.is_dir():
            continue
        for name in PORTABILITY_IMPORT_DEFAULTS.disallowed_modules:
            candidates = (
                portability_package_dir / f'{name}.py',
                portability_package_dir / name / '__init__.py',
            )
            for candidate in candidates:
                if not candidate.is_file():
                    continue
                resolved = safe_resolve(candidate)
                if resolved in seen:
                    continue
                seen.add(resolved)
                matches.append(candidate)
    return sorted(matches)


def collect_scan_violations(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
) -> Tuple[List[Tuple[Path, int, str]], Set[Path]]:
    """Collect import violations plus packages using typing-extensions."""
    violations: List[Tuple[Path, int, str]] = []
    packages_using_typing_extensions: Set[Path] = set()
    for base in targets:
        base_is_script = _is_script_path(base, root)
        for path in _iter_scan_targets(root, base):
            file_hits, uses_typing_extensions = scan_file(path, is_script=base_is_script)
            if uses_typing_extensions:
                package_dir = _package_dir_for_path(path, package_targets)
                if package_dir is not None:
                    packages_using_typing_extensions.add(package_dir)
            for line_no, line in file_hits:
                violations.append((path, line_no, line))
    return violations, packages_using_typing_extensions


# ============================================================================
# Private Helpers
# ============================================================================


def _defaults() -> RuntimeNamespace:
    defaults = portability_imports_policy.DEFAULTS
    if defaults is None:
        raise RuntimeError('Portability import defaults failed to load.')
    return defaults


@lru_cache(maxsize=None)
def _module_matches(module: str, candidates: Tuple[str, ...]) -> bool:
    return any(
        module == candidate or module.startswith(candidate + '.') for candidate in candidates
    )


@lru_cache(maxsize=None)
def _module_disallowed_symbols(module: str) -> Tuple[str, ...]:
    return PORTABILITY_IMPORT_DEFAULTS.disallowed_stdlib_symbol_map.get(module, ())


@lru_cache(maxsize=None)
def _is_disallowed_portability_path(module: str) -> bool:
    if not module.startswith('di_effect_compat.'):
        return False
    suffix = module[len('di_effect_compat.') :]
    head = suffix.split('.', 1)[0]
    return head in PORTABILITY_IMPORT_DEFAULTS.disallowed_modules


class _PortabilityImportVisitor(ast.NodeVisitor):
    """Collect portability-import violations from one parsed Python tree."""

    def __init__(self, text: str, *, is_script: bool) -> None:
        self.text = text
        self.is_script = is_script
        self.hits: List[Tuple[int, str]] = []
        self.seen: Set[Tuple[int, str]] = set()
        self.typing_aliases: Set[str] = set()
        self.stdlib_symbol_aliases: Dict[str, Tuple[str, ...]] = {}
        self.uses_typing_extensions = False
        self.has_inline_python_command = False

    def _record_hit(self, *, lineno: int) -> None:
        """Record one violation line for the current source file."""
        _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)

    def _record_if_module_disallowed(self, module: str, *, lineno: int) -> bool:
        """Record one hit when a direct module import violates policy."""
        if _is_disallowed_portability_path(module):
            self._record_hit(lineno=lineno)
            return True
        if _module_matches(module, PORTABILITY_IMPORT_DEFAULTS.disallowed_backports):
            self._record_hit(lineno=lineno)
            return True
        if _module_matches(module, PORTABILITY_IMPORT_DEFAULTS.disallowed_runtime_modules):
            self._record_hit(lineno=lineno)
            return True
        if _module_matches(module, PORTABILITY_IMPORT_DEFAULTS.disallowed_stdlib):
            self._record_hit(lineno=lineno)
            return True
        if self.is_script and _module_matches(
            module, PORTABILITY_IMPORT_DEFAULTS.script_toml_modules
        ):
            self._record_hit(lineno=lineno)
            return True
        return False

    def _record_if_module_or_targets_match(
        self,
        module: str,
        combined_targets: Tuple[str, ...],
        candidates: Tuple[str, ...],
        *,
        lineno: int,
    ) -> bool:
        """Record one hit when the module or any import target matches candidates."""
        if any(_module_matches(target, candidates) for target in combined_targets):
            self._record_hit(lineno=lineno)
            return True
        if _module_matches(module, candidates):
            self._record_hit(lineno=lineno)
            return True
        return False

    def _record_if_typing_import_from(
        self,
        node: ast.ImportFrom,
        module: str,
        *,
        lineno: int,
    ) -> bool:
        """Record one hit or short-circuit for typing import-from statements."""
        if module != 'typing':
            return False
        if any(
            alias.name == '*' or alias.name in PORTABILITY_IMPORT_DEFAULTS.disallowed_typing_symbols
            for alias in node.names
        ):
            self._record_hit(lineno=lineno)
        return True

    def _record_if_symbol_guarded_import_from(
        self,
        node: ast.ImportFrom,
        module: str,
        *,
        lineno: int,
    ) -> bool:
        """Record one hit or short-circuit for symbol-restricted import-from statements."""
        disallowed_symbols = _module_disallowed_symbols(module)
        if disallowed_symbols:
            if any(alias.name in disallowed_symbols for alias in node.names):
                self._record_hit(lineno=lineno)
            return True
        if module != 'di_effect_compat':
            return False
        if any(
            alias.name in PORTABILITY_IMPORT_DEFAULTS.disallowed_modules for alias in node.names
        ):
            self._record_hit(lineno=lineno)
        return True

    def _record_if_portability_path_import_from(
        self,
        module: str,
        combined_targets: Tuple[str, ...],
        *,
        lineno: int,
    ) -> bool:
        """Record one hit when direct portability-path imports violate policy."""
        if any(_is_disallowed_portability_path(target) for target in combined_targets):
            self._record_hit(lineno=lineno)
            return True
        if _is_disallowed_portability_path(module):
            self._record_hit(lineno=lineno)
            return True
        return False

    def _record_if_script_toml_import_from(
        self,
        module: str,
        combined_targets: Tuple[str, ...],
        *,
        lineno: int,
    ) -> bool:
        """Record one hit when script-only TOML imports are present."""
        if not self.is_script:
            return False
        return self._record_if_module_or_targets_match(
            module,
            combined_targets,
            PORTABILITY_IMPORT_DEFAULTS.script_toml_modules,
            lineno=lineno,
        )

    def visit_Constant(self, node: ast.Constant) -> None:
        """Track whether the source tree contains a literal ``-c`` token."""
        if node.value == '-c':
            self.has_inline_python_command = True

    def visit_Import(self, node: ast.Import) -> None:
        """Scan one ``import ...`` statement for direct portability violations."""
        lineno = _node_lineno(node)
        for alias in node.names:
            module = alias.name
            if module == 'typing':
                self.typing_aliases.add(alias.asname or 'typing')
            if module == PORTABILITY_IMPORT_DEFAULTS.typing_backport_canonical_module:
                self.uses_typing_extensions = True
            disallowed_symbols = _module_disallowed_symbols(module)
            if disallowed_symbols:
                self.stdlib_symbol_aliases[alias.asname or module] = disallowed_symbols
            self._record_if_module_disallowed(module, lineno=lineno)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """Scan one ``from ... import ...`` statement for direct violations."""
        lineno = _node_lineno(node)
        if node.level and node.level > 0:
            return
        module = str(node.module or '')
        if not module:
            return
        combined_targets = _combined_import_targets(module, node)
        if module == PORTABILITY_IMPORT_DEFAULTS.typing_backport_canonical_module:
            self.uses_typing_extensions = True
        if self._record_if_typing_import_from(node, module, lineno=lineno):
            return
        if self._record_if_symbol_guarded_import_from(node, module, lineno=lineno):
            return
        if self._record_if_portability_path_import_from(module, combined_targets, lineno=lineno):
            return
        if self._record_if_module_or_targets_match(
            module,
            combined_targets,
            PORTABILITY_IMPORT_DEFAULTS.disallowed_backports,
            lineno=lineno,
        ):
            return
        if self._record_if_module_or_targets_match(
            module,
            combined_targets,
            PORTABILITY_IMPORT_DEFAULTS.disallowed_runtime_modules,
            lineno=lineno,
        ):
            return
        if self._record_if_module_or_targets_match(
            module,
            combined_targets,
            PORTABILITY_IMPORT_DEFAULTS.disallowed_stdlib,
            lineno=lineno,
        ):
            return
        self._record_if_script_toml_import_from(module, combined_targets, lineno=lineno)

    def finish(self) -> Tuple[List[Tuple[int, str]], bool]:
        """Return collected direct-import scan results."""
        return self.hits, self.uses_typing_extensions


def _iter_scan_targets(root: Path, target: Path) -> Iterable[Path]:
    if target.is_file():
        if target.suffix == '.py':
            yield target
        return
    yield from iter_python_files(root, target)


def _combined_import_targets(module: str, node: ast.ImportFrom) -> Tuple[str, ...]:
    targets = []
    for alias in node.names:
        name = str(alias.name or '').strip()
        if not name or name == '*':
            continue
        targets.append(f'{module}.{name}')
    return tuple(targets)


def _read_source_text(path: Path) -> str:
    try:
        return read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        return read_text(path, encoding='utf-8', errors='ignore')


def _may_need_portability_scan(text: str) -> bool:
    if _may_contain_inline_python_command(text):
        return True
    if 'import ' not in text and 'from ' not in text:
        return False
    if any(hint in text for hint in PORTABILITY_IMPORT_DEFAULTS.import_text_scan_hints):
        return True
    if any(
        hint in text
        for hint in PORTABILITY_IMPORT_DEFAULTS.typing_extensions_import_text_scan_hints
    ):
        return True
    if not any(hint in text for hint in PORTABILITY_IMPORT_DEFAULTS.typing_import_text_scan_hints):
        return False
    return any(
        hint in text for hint in PORTABILITY_IMPORT_DEFAULTS.disallowed_typing_symbol_text_hints
    )


@lru_cache(maxsize=None)
def _may_contain_inline_python_command(text: str) -> bool:
    return any(hint in text for hint in _INLINE_PYTHON_COMMAND_HINTS)


def _source_line(text: str, lineno: int) -> str:
    lines = text.splitlines()
    if lineno <= 0 or lineno > len(lines):
        return ''
    return lines[lineno - 1].rstrip()


def _record_hit(
    hits: List[Tuple[int, str]],
    seen: Set[Tuple[int, str]],
    *,
    lineno: int,
    text: str,
) -> None:
    line = _source_line(text, lineno)
    key = (lineno, line)
    if key in seen:
        return
    seen.add(key)
    hits.append(key)


def _node_lineno(node: ast.AST) -> int:
    return int(getattr(node, 'lineno', 1))


def _scan_inline_python_commands(tree: ast.AST, *, is_script: bool) -> Tuple[int, ...]:
    violations: List[int] = []
    seen: Set[int] = set()
    for command in iter_inline_python_commands(tree):
        try:
            inline_tree = ast.parse(command.script_text, filename='<inline-python>')
        except SyntaxError:
            continue
        inline_hits, _ = _scan_ast(
            inline_tree,
            command.script_text,
            is_script=is_script,
            scan_inline_scripts=False,
        )
        for inner_lineno, _line in inline_hits:
            outer_lineno = map_inline_script_lineno(
                inner_lineno,
                command.line_map,
                command.call_lineno,
            )
            if outer_lineno in seen:
                continue
            seen.add(outer_lineno)
            violations.append(outer_lineno)
    return tuple(violations)


def _scan_alias_attribute_violations(
    tree: ast.AST,
    *,
    text: str,
    typing_aliases: Set[str],
    stdlib_symbol_aliases: Dict[str, Tuple[str, ...]],
    hits: List[Tuple[int, str]],
    seen: Set[Tuple[int, str]],
) -> None:
    if not typing_aliases and not stdlib_symbol_aliases:
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute):
            continue
        if not isinstance(node.value, ast.Name):
            continue
        alias_name = node.value.id
        lineno = _node_lineno(node)
        if (
            alias_name in typing_aliases
            and node.attr in PORTABILITY_IMPORT_DEFAULTS.disallowed_typing_symbols
        ):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        disallowed_symbols = stdlib_symbol_aliases.get(alias_name)
        if disallowed_symbols is None or node.attr not in disallowed_symbols:
            continue
        _record_hit(hits, seen, lineno=lineno, text=text)


def _scan_ast(
    tree: ast.AST,
    text: str,
    *,
    is_script: bool,
    scan_inline_scripts: bool = True,
) -> Tuple[List[Tuple[int, str]], bool]:
    visitor = _PortabilityImportVisitor(text, is_script=is_script)
    visitor.visit(tree)
    hits, uses_typing_extensions = visitor.finish()
    _scan_alias_attribute_violations(
        tree,
        text=text,
        typing_aliases=visitor.typing_aliases,
        stdlib_symbol_aliases=visitor.stdlib_symbol_aliases,
        hits=hits,
        seen=visitor.seen,
    )
    if scan_inline_scripts and visitor.has_inline_python_command:
        for lineno in _scan_inline_python_commands(tree, is_script=is_script):
            _record_hit(hits, visitor.seen, lineno=lineno, text=text)
    return hits, uses_typing_extensions


def _normalize_requirement_name(requirement: str) -> str:
    match = _REQUIREMENT_NAME_RE.match(str(requirement).strip())
    if match is None:
        return ''
    return match.group(1).lower().replace('_', '-')


def _package_dir_for_path(
    path: Path,
    package_targets: Sequence[Tuple[Path, Path]],
) -> Optional[Path]:
    resolved = safe_resolve(path)
    for candidate_src, candidate_package_dir in package_targets:
        try:
            resolved.relative_to(candidate_src)
            return candidate_package_dir
        except ValueError:
            continue
    return None


def _is_script_path(_path: Path, _root: Path) -> bool:
    return False


# ============================================================================
# Module State
# ============================================================================

PORTABILITY_IMPORT_DEFAULTS = _defaults()
