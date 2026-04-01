"""Reject disallowed ``di_effect_compat`` import paths."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.compat_capability_authority_policy import COMPAT_CAPABILITY_AUTHORITIES
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_DISALLOWED_BACKPORTS
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_DISALLOWED_MODULES
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_DISALLOWED_RUNTIME_MODULES
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_DISALLOWED_STDLIB
from di_effect_tooling.repo.compat_imports_policy import (
    COMPAT_IMPORTS_DISALLOWED_STDLIB_MODULE_SYMBOLS,
)
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_DISALLOWED_TYPING_SYMBOLS
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_EXTRA_PATHS
from di_effect_tooling.repo.compat_imports_policy import (
    COMPAT_IMPORTS_REQUIRED_TYPING_EXTENSIONS_DEPENDENCY,
)
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_SCRIPT_TOML_MODULES
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.python_ast_scan import iter_inline_python_commands
from di_effect_tooling.repo.python_ast_scan import map_inline_script_lineno
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DISALLOWED_MODULES = set(COMPAT_IMPORTS_DISALLOWED_MODULES)
DISALLOWED_RUNTIME_MODULES = tuple(COMPAT_IMPORTS_DISALLOWED_RUNTIME_MODULES)
DISALLOWED_STDLIB_MODULE_SYMBOLS = tuple(COMPAT_IMPORTS_DISALLOWED_STDLIB_MODULE_SYMBOLS)
DISALLOWED_TYPING_SYMBOLS = set(COMPAT_IMPORTS_DISALLOWED_TYPING_SYMBOLS)
DISALLOWED_BACKPORTS = tuple(COMPAT_IMPORTS_DISALLOWED_BACKPORTS)
DISALLOWED_STDLIB = tuple(COMPAT_IMPORTS_DISALLOWED_STDLIB)
REQUIRED_TYPING_EXTENSIONS_DEPENDENCY = str(
    COMPAT_IMPORTS_REQUIRED_TYPING_EXTENSIONS_DEPENDENCY
).strip()
SCRIPT_TOML_MODULES = tuple(COMPAT_IMPORTS_SCRIPT_TOML_MODULES)
EXTRA_PATHS = COMPAT_IMPORTS_EXTRA_PATHS
_REQUIREMENT_NAME_RE = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)')


def _build_stdlib_symbol_map() -> Dict[str, Tuple[str, ...]]:
    """Return disallowed stdlib symbols keyed by module name."""
    grouped: Dict[str, List[str]] = {}
    for module, symbol in DISALLOWED_STDLIB_MODULE_SYMBOLS:
        grouped.setdefault(module, []).append(symbol)
    return {module: tuple(symbols) for module, symbols in grouped.items()}


def _build_text_scan_hints() -> Tuple[str, ...]:
    """Return source-text tokens that imply compat scanning may be needed."""
    hints: Set[str] = {'-c', 'di_effect_compat', 'typing', 'typing_extensions'}

    for module in DISALLOWED_MODULES:
        hints.add(module)
    for module in DISALLOWED_RUNTIME_MODULES + DISALLOWED_BACKPORTS + DISALLOWED_STDLIB:
        hints.add(module)
        hints.update(part for part in module.split('.') if part)
    for module in SCRIPT_TOML_MODULES:
        hints.add(module)
    for module, symbol in DISALLOWED_STDLIB_MODULE_SYMBOLS:
        hints.add(module)
        hints.add(symbol)
        hints.update(part for part in module.split('.') if part)
    for symbol in DISALLOWED_TYPING_SYMBOLS:
        hints.add(symbol)
    return tuple(sorted(hints))


DISALLOWED_STDLIB_SYMBOL_MAP = _build_stdlib_symbol_map()
TEXT_SCAN_HINTS = _build_text_scan_hints()

# ============================================================================
# Helpers
# ============================================================================


def _iter_python_files(root: Path) -> Iterable[Path]:
    """Yield Python files under the provided root."""
    base = repo_root()
    return iter_repo_paths_by_suffix(base, paths=[root], suffixes=['.py'])


def _module_matches(module: str, candidates: Tuple[str, ...]) -> bool:
    """Return whether module matches a candidate exactly or by submodule path."""
    return any(
        module == candidate or module.startswith(candidate + '.') for candidate in candidates
    )


def _is_disallowed_compat_path(module: str) -> bool:
    """Return whether module is a disallowed ``di_effect_compat`` dotted import path."""
    if not module.startswith('di_effect_compat.'):
        return False
    suffix = module[len('di_effect_compat.') :]
    head = suffix.split('.', 1)[0]
    return head in DISALLOWED_MODULES


def _module_disallowed_symbols(module: str) -> Tuple[str, ...]:
    """Return disallowed symbol names for one stdlib module."""
    return DISALLOWED_STDLIB_SYMBOL_MAP.get(module, ())


def _combined_import_targets(module: str, node: ast.ImportFrom) -> Tuple[str, ...]:
    """Return import targets formed by ``from module import name`` clauses."""
    targets = []
    for alias in node.names:
        name = str(alias.name or '').strip()
        if not name or name == '*':
            continue
        targets.append('{0}.{1}'.format(module, name))
    return tuple(targets)


def _read_source_text(path: Path) -> str:
    """Read Python source as UTF-8 with a permissive fallback."""
    try:
        return read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        return read_text(path, encoding='utf-8', errors='ignore')


def _may_need_compat_scan(text: str) -> bool:
    """Return whether file text contains any compat-policy signal."""
    return any(hint in text for hint in TEXT_SCAN_HINTS)


def _may_contain_inline_python_command(text: str) -> bool:
    """Return whether file text can contain a static ``-c`` payload."""
    return '-c' in text


def _source_line(text: str, lineno: int) -> str:
    """Return a 1-based source line from text."""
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
    """Record one source hit without duplicates."""
    line = _source_line(text, lineno)
    key = (lineno, line)
    if key in seen:
        return
    seen.add(key)
    hits.append(key)


def _node_lineno(node: ast.AST) -> int:
    """Return a stable 1-based line number for one AST node."""
    return int(getattr(node, 'lineno', 1))


def _scan_inline_python_commands(tree: ast.AST, *, is_script: bool) -> Tuple[int, ...]:
    """Return outer-source lines for violations inside static ``python -c`` snippets."""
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
        for inner_lineno, _ in inline_hits:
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


def _scan_ast(
    tree: ast.AST,
    text: str,
    *,
    is_script: bool,
    scan_inline_scripts: bool = True,
) -> Tuple[List[Tuple[int, str]], bool]:
    """Scan parsed Python source for compat and typing import violations."""
    hits: List[Tuple[int, str]] = []
    seen: Set[Tuple[int, str]] = set()
    typing_aliases: Set[str] = set()
    stdlib_symbol_aliases: Dict[str, Tuple[str, ...]] = {}
    attribute_nodes: List[ast.Attribute] = []
    uses_typing_extensions = False

    for node in ast.walk(tree):
        lineno = int(getattr(node, 'lineno', 1))

        if isinstance(node, ast.Attribute):
            attribute_nodes.append(node)
            continue

        if isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name
                if module == 'typing':
                    typing_aliases.add(alias.asname or 'typing')
                if module == 'typing_extensions':
                    uses_typing_extensions = True
                disallowed_symbols = _module_disallowed_symbols(module)
                if disallowed_symbols:
                    stdlib_symbol_aliases[alias.asname or module] = disallowed_symbols
                if _is_disallowed_compat_path(module):
                    _record_hit(hits, seen, lineno=lineno, text=text)
                    continue
                if _module_matches(module, DISALLOWED_BACKPORTS):
                    _record_hit(hits, seen, lineno=lineno, text=text)
                    continue
                if _module_matches(module, DISALLOWED_RUNTIME_MODULES):
                    _record_hit(hits, seen, lineno=lineno, text=text)
                    continue
                if _module_matches(module, DISALLOWED_STDLIB):
                    _record_hit(hits, seen, lineno=lineno, text=text)
                    continue
                if is_script and _module_matches(module, SCRIPT_TOML_MODULES):
                    _record_hit(hits, seen, lineno=lineno, text=text)
            continue

        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level and node.level > 0:
            continue
        module = str(node.module or '')
        if not module:
            continue
        combined_targets = _combined_import_targets(module, node)
        if module == 'typing_extensions':
            uses_typing_extensions = True
        if module == 'typing':
            if any(
                alias.name == '*' or alias.name in DISALLOWED_TYPING_SYMBOLS for alias in node.names
            ):
                _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        disallowed_symbols = _module_disallowed_symbols(module)
        if disallowed_symbols:
            if any(alias.name in disallowed_symbols for alias in node.names):
                _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if module == 'di_effect_compat':
            if any(alias.name in DISALLOWED_MODULES for alias in node.names):
                _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if any(_is_disallowed_compat_path(target) for target in combined_targets):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if _is_disallowed_compat_path(module):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if any(_module_matches(target, DISALLOWED_BACKPORTS) for target in combined_targets):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if _module_matches(module, DISALLOWED_BACKPORTS):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if any(_module_matches(target, DISALLOWED_RUNTIME_MODULES) for target in combined_targets):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if _module_matches(module, DISALLOWED_RUNTIME_MODULES):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if any(_module_matches(target, DISALLOWED_STDLIB) for target in combined_targets):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if _module_matches(module, DISALLOWED_STDLIB):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if is_script and any(
            _module_matches(target, SCRIPT_TOML_MODULES) for target in combined_targets
        ):
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        if is_script and _module_matches(module, SCRIPT_TOML_MODULES):
            _record_hit(hits, seen, lineno=lineno, text=text)

    if typing_aliases or stdlib_symbol_aliases:
        for node in attribute_nodes:
            if not isinstance(node.value, ast.Name):
                continue
            alias_name = node.value.id
            lineno = int(getattr(node, 'lineno', 1))
            if alias_name in typing_aliases and node.attr in DISALLOWED_TYPING_SYMBOLS:
                _record_hit(hits, seen, lineno=lineno, text=text)
                continue
            disallowed_symbols = stdlib_symbol_aliases.get(alias_name)
            if disallowed_symbols is None:
                continue
            if node.attr not in disallowed_symbols:
                continue
            _record_hit(hits, seen, lineno=lineno, text=text)

    if scan_inline_scripts and _may_contain_inline_python_command(text):
        for lineno in _scan_inline_python_commands(tree, is_script=is_script):
            _record_hit(hits, seen, lineno=lineno, text=text)

    return hits, uses_typing_extensions


def _normalize_requirement_name(requirement: str) -> str:
    """Return normalized requirement distribution name."""
    match = _REQUIREMENT_NAME_RE.match(str(requirement).strip())
    if match is None:
        return ''
    return match.group(1).lower().replace('_', '-')


def _package_declares_dependency(package_dir: Path, requirement_name: str) -> bool:
    """Return whether package runtime dependencies include requirement_name."""
    pyproject_path = package_dir / 'pyproject.toml'
    try:
        project = load_project_table(pyproject_path)
    except ValueError:
        return False
    if project is None:
        return False
    dependencies = project.get('dependencies')
    if not isinstance(dependencies, list):
        return False
    required = _normalize_requirement_name(requirement_name)
    if not required:
        return False
    declared = {_normalize_requirement_name(item) for item in dependencies if isinstance(item, str)}
    return required in declared


def _scan_file(path: Path, *, is_script: bool) -> Tuple[List[Tuple[int, str]], bool]:
    """Scan a file for disallowed compat/backport imports."""
    hits: List[Tuple[int, str]] = []
    if 'di_effect_compat' in path.parts:
        return hits, False
    content = _read_source_text(path)
    if not _may_need_compat_scan(content):
        return hits, False
    try:
        tree = ast.parse(content, filename=str(path))
    except SyntaxError:
        return hits, 'typing_extensions' in content
    return _scan_ast(tree, content, is_script=is_script)


def _find_disallowed_compat_modules(root: Path) -> List[Path]:
    """Return forbidden compat module definitions present in the repo."""
    matches: List[Path] = []
    seen: Set[Path] = set()
    for src in package_src_paths(root):
        compat_dir = src / 'di_effect_compat'
        if not compat_dir.is_dir():
            continue
        for name in DISALLOWED_MODULES:
            candidates = (
                compat_dir / '{0}.py'.format(name),
                compat_dir / name / '__init__.py',
            )
            for candidate in candidates:
                if not candidate.is_file():
                    continue
                resolved = candidate.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                matches.append(candidate)
    return sorted(matches)


def _render_violation_bullets(
    root: Path,
    violations: Iterable[Tuple[Path, int, str]],
) -> List[str]:
    """Render source import violations as repo-relative bullets."""
    return [
        '{0}:{1}: {2}'.format(format_path(path, root), line_no, line)
        for path, line_no, line in violations
    ]


def _render_module_bullets(root: Path, paths: Iterable[Path]) -> List[str]:
    """Render disallowed compat module definitions."""
    return [
        '{0}: disallowed compat module definition'.format(format_path(path, root)) for path in paths
    ]


def _render_dependency_bullets(root: Path, paths: Iterable[Path]) -> List[str]:
    """Render package dependency violations."""
    return [
        (
            '{0}: package imports typing_extensions but does not declare runtime dependency `{1}`'
        ).format(
            format_path(path, root),
            REQUIRED_TYPING_EXTENSIONS_DEPENDENCY,
        )
        for path in paths
    ]


def _render_failure_report(
    root: Path,
    *,
    violations: List[Tuple[Path, int, str]],
    disallowed_compat_module_paths: List[Path],
    dependency_violations: List[Path],
    policy_drift_issues: List[str],
) -> str:
    """Render one structured compat-import failure report."""
    total_issues = (
        len(violations)
        + len(disallowed_compat_module_paths)
        + len(dependency_violations)
        + len(policy_drift_issues)
    )
    summary_rows = [
        ('Status', 'failed'),
        ('Import violations', len(violations)),
        ('Disallowed compat modules', len(disallowed_compat_module_paths)),
        ('Missing runtime dependencies', len(dependency_violations)),
    ]
    if policy_drift_issues:
        summary_rows.append(('Policy drift issues', len(policy_drift_issues)))
    summary_rows.append(('Issues', total_issues))
    sections = [render_section('Summary', rows=summary_rows)]
    if violations:
        sections.append(
            render_section(
                'Import violations',
                bullets=_render_violation_bullets(root, violations),
            )
        )
    if disallowed_compat_module_paths:
        sections.append(
            render_section(
                'Disallowed compat modules',
                bullets=_render_module_bullets(root, disallowed_compat_module_paths),
            )
        )
    if dependency_violations:
        sections.append(
            render_section(
                'Missing runtime dependencies',
                bullets=_render_dependency_bullets(root, dependency_violations),
            )
        )
    if policy_drift_issues:
        sections.append(render_section('Policy drift', bullets=policy_drift_issues))
    guidance = [
        'use di_effect_compat.<capability> wrappers instead of direct stdlib or backport imports',
        'use typing_extensions instead of typing backports from typing',
        'use di_effect_compat.attrs instead of attrs or dataclasses',
        'declare runtime dependency `{0}` when importing typing_extensions'.format(
            REQUIRED_TYPING_EXTENSIONS_DEPENDENCY
        ),
        'scripts must use di_effect_stdlib.config.loaders.files.load_toml_file for TOML parsing',
    ]
    if policy_drift_issues:
        guidance.append(
            'keep compat capability authority import coverage aligned with compat import policy'
        )
    sections.append(
        render_section(
            'Guidance',
            bullets=guidance,
        )
    )
    return render_report('Compat import check', sections)


def _append_policy_drift_issue(
    issues: List[str],
    seen: Set[str],
    *,
    authority_name: str,
    field: str,
    entry: str,
) -> None:
    """Append one unique authority/import-policy drift diagnostic."""
    issue = 'compat_import_policy_drift:{0}: missing {1} entry {2}'.format(
        authority_name,
        field,
        entry,
    )
    if issue in seen:
        return
    seen.add(issue)
    issues.append(issue)


def _collect_policy_drift_issues() -> List[str]:
    """Return authority/import-policy convergence issues."""
    issues: List[str] = []
    seen: Set[str] = set()
    disallowed_modules = set(DISALLOWED_MODULES)
    runtime_modules = set(DISALLOWED_RUNTIME_MODULES)
    stdlib_modules = set(DISALLOWED_STDLIB)
    stdlib_module_symbols = set(DISALLOWED_STDLIB_MODULE_SYMBOLS)
    backports = set(DISALLOWED_BACKPORTS)
    script_toml_modules = set(SCRIPT_TOML_MODULES)

    for authority in COMPAT_CAPABILITY_AUTHORITIES:
        if authority.authority_kind == 'compat':
            import_policy = authority.import_policy
            for module in import_policy.disallowed_runtime_modules:
                if module not in runtime_modules:
                    _append_policy_drift_issue(
                        issues,
                        seen,
                        authority_name=authority.name,
                        field='disallowed_runtime_modules',
                        entry=module,
                    )
            for module, symbol in import_policy.disallowed_stdlib_module_symbols:
                pair = '{0}:{1}'.format(module, symbol)
                if (module, symbol) not in stdlib_module_symbols:
                    _append_policy_drift_issue(
                        issues,
                        seen,
                        authority_name=authority.name,
                        field='disallowed_stdlib_module_symbols',
                        entry=pair,
                    )
            for module in import_policy.disallowed_backports:
                if module not in backports:
                    _append_policy_drift_issue(
                        issues,
                        seen,
                        authority_name=authority.name,
                        field='disallowed_backports',
                        entry=module,
                    )
            for module in import_policy.disallowed_stdlib:
                if module not in stdlib_modules:
                    _append_policy_drift_issue(
                        issues,
                        seen,
                        authority_name=authority.name,
                        field='disallowed_stdlib',
                        entry=module,
                    )
            for module in import_policy.script_toml_modules:
                if module not in script_toml_modules:
                    _append_policy_drift_issue(
                        issues,
                        seen,
                        authority_name=authority.name,
                        field='script_toml_modules',
                        entry=module,
                    )
            continue

        if authority.authority_kind != 'stdlib_same_name':
            continue
        module = str(authority.canonical_module or '').strip()
        if not module or module in disallowed_modules:
            continue
        _append_policy_drift_issue(
            issues,
            seen,
            authority_name=authority.name,
            field='disallowed_modules',
            entry=module,
        )

    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the compat import policy check."""
    root = repo_root()
    targets: List[Path] = []
    package_targets: List[Tuple[Path, Path]] = []
    for src in package_src_paths(root):
        targets.append(src)
        package_targets.append((src.resolve(), src.parent.resolve()))
    for extra in EXTRA_PATHS:
        extra_path = root / extra
        if extra_path.exists():
            targets.append(extra_path)

    violations: List[Tuple[Path, int, str]] = []
    packages_using_typing_extensions: Set[Path] = set()
    for base in targets:
        is_script = base.name == 'scripts'
        package_dir = None
        resolved_base = base.resolve()
        for candidate_src, candidate_package_dir in package_targets:
            if resolved_base == candidate_src:
                package_dir = candidate_package_dir
                break
        for path in _iter_python_files(base):
            file_hits, uses_typing_extensions = _scan_file(path, is_script=is_script)
            if uses_typing_extensions and package_dir is not None:
                packages_using_typing_extensions.add(package_dir)
            for line_no, line in file_hits:
                violations.append((path, line_no, line))

    disallowed_compat_module_paths = _find_disallowed_compat_modules(root)
    dependency_violations: List[Path] = []
    policy_drift_issues = _collect_policy_drift_issues()
    if REQUIRED_TYPING_EXTENSIONS_DEPENDENCY:
        for package_dir in sorted(packages_using_typing_extensions):
            if _package_declares_dependency(package_dir, REQUIRED_TYPING_EXTENSIONS_DEPENDENCY):
                continue
            dependency_violations.append(package_dir / 'pyproject.toml')

    if violations or dependency_violations or disallowed_compat_module_paths or policy_drift_issues:
        emit_report(
            _render_failure_report(
                root,
                violations=violations,
                disallowed_compat_module_paths=disallowed_compat_module_paths,
                dependency_violations=dependency_violations,
                policy_drift_issues=policy_drift_issues,
            ),
            level='error',
        )
        return 1

    emit_check_success('Compat import check')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
