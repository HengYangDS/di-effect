"""Reject disallowed ``di_effect_compat`` import paths."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.packaging.project_dependencies import extract_project_dependencies
from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.compat_import_cache_state import (
    compute_repo_state as compute_compat_import_repo_state,
)
from di_effect_tooling.repo.compat_import_policy_state import COMPAT_IMPORT_CACHE_INPUT_PATHS
from di_effect_tooling.repo.compat_import_policy_state import DISALLOWED_BACKPORTS
from di_effect_tooling.repo.compat_import_policy_state import DISALLOWED_MODULES
from di_effect_tooling.repo.compat_import_policy_state import DISALLOWED_RUNTIME_MODULES
from di_effect_tooling.repo.compat_import_policy_state import DISALLOWED_STDLIB
from di_effect_tooling.repo.compat_import_policy_state import DISALLOWED_STDLIB_SYMBOL_MAP
from di_effect_tooling.repo.compat_import_policy_state import DISALLOWED_TYPING_SYMBOL_TEXT_HINTS
from di_effect_tooling.repo.compat_import_policy_state import DISALLOWED_TYPING_SYMBOLS
from di_effect_tooling.repo.compat_import_policy_state import EXTRA_PATHS
from di_effect_tooling.repo.compat_import_policy_state import IMPORT_TEXT_SCAN_HINTS
from di_effect_tooling.repo.compat_import_policy_state import REQUIRED_TYPING_EXTENSIONS_DEPENDENCY
from di_effect_tooling.repo.compat_import_policy_state import SCRIPT_TOML_MODULES
from di_effect_tooling.repo.compat_import_policy_state import TYPING_BACKPORT_CANONICAL_MODULE
from di_effect_tooling.repo.compat_import_policy_state import (
    TYPING_EXTENSIONS_IMPORT_TEXT_SCAN_HINTS,
)
from di_effect_tooling.repo.compat_import_policy_state import TYPING_IMPORT_TEXT_SCAN_HINTS
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.python_ast_scan import iter_inline_python_commands
from di_effect_tooling.repo.python_ast_scan import map_inline_script_lineno
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled as workflow_resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path as workflow_resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_REQUIREMENT_NAME_RE = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)')
_INLINE_PYTHON_COMMAND_HINTS = ('"-c"', "'-c'")
CACHE_ENV = 'DI_EFFECT_COMPAT_IMPORTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_COMPAT_IMPORTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/compat_imports.json')
DISALLOWED_STDLIB_MODULE_SYMBOLS = tuple(
    (module, symbol)
    for module, symbols in DISALLOWED_STDLIB_SYMBOL_MAP.items()
    for symbol in symbols
)
REQUIRED_TYPING_BACKPORT_DEPENDENCY = REQUIRED_TYPING_EXTENSIONS_DEPENDENCY


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw value when resolution fails."""
    try:
        return path.resolve()
    except OSError:
        return path


def _resolve_cache_enabled() -> bool:
    """Return whether compat-import cache is enabled."""
    return workflow_resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Return the compat-import cache path."""
    return workflow_resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key(targets: Sequence[Path]) -> str:
    """Return a stable cache key for one compat-import target set."""
    normalized = sorted(_safe_resolve(path).as_posix() for path in targets)
    return hashlib.sha256('\n'.join(normalized).encode('utf-8')).hexdigest()


def _compute_repo_state(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    env=None,
) -> Optional[dict]:
    """Return a cheap repo-state summary for cache-hit preflight checks."""
    return compute_compat_import_repo_state(
        root=root,
        targets=targets,
        package_targets=package_targets,
        cache_input_paths=COMPAT_IMPORT_CACHE_INPUT_PATHS,
        script_path=Path(__file__),
        env=env,
    )


def _iter_cache_input_paths(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
) -> List[Path]:
    """Return cache inputs for one compat-import scan."""
    inputs: List[Path] = []
    seen: Set[Path] = set()
    package_dirs: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = _safe_resolve(path)
        if resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for target in targets:
        if target.is_file():
            if target.suffix == '.py':
                _add(target)
                package_dir = _package_dir_for_path(target, package_targets)
                if package_dir is not None:
                    package_dirs.add(_safe_resolve(package_dir))
            continue
        for path in _iter_scan_targets(target):
            _add(path)
            package_dir = _package_dir_for_path(path, package_targets)
            if package_dir is not None:
                package_dirs.add(_safe_resolve(package_dir))

    for package_dir in sorted(package_dirs):
        pyproject_path = package_dir / 'pyproject.toml'
        if pyproject_path.is_file():
            _add(pyproject_path)

    for rel_path in COMPAT_IMPORT_CACHE_INPUT_PATHS:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)

    _add(Path(__file__))
    return sorted(inputs)


def _compute_fingerprint(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
) -> Optional[str]:
    """Return a fingerprint for one compat-import scan."""
    tokens: List[str] = []
    for path in _iter_cache_input_paths(root, targets, package_targets):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    if not tokens:
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Path,
    cache_entries: dict,
    targets: Sequence[Path],
    fingerprint: str,
    repo_state: Optional[dict] = None,
) -> None:
    """Persist one successful compat-import cache entry."""
    entry = {'fingerprint': fingerprint}
    if repo_state is not None:
        entry['repo_state'] = repo_state
    cache_entries[_cache_key(targets)] = entry
    save_cache_entries(path=cache_path, entries=cache_entries, version=CACHE_VERSION)


# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional files or directories to scan instead of the default repo scope.',
)

app = typer.Typer(help='Reject disallowed di_effect_compat import paths.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
) -> int:
    """Run the compat import policy check."""
    args = prepare_cli_args(
        ctx,
        paths=paths,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    package_targets: List[Tuple[Path, Path]] = []
    for src in package_src_paths(root):
        package_targets.append((src.resolve(), src.parent.resolve()))
    targets = _resolve_scan_targets(root, args.paths)
    cache_path: Optional[Path] = None
    cache_entries = None
    fingerprint: Optional[str] = None
    repo_state: Optional[dict] = None
    if _resolve_cache_enabled():
        cache_path = _resolve_cache_path(root)
        cache_entries = load_cache_entries(cache_path, expected_version=CACHE_VERSION)
        cached = cache_entries.get(_cache_key(targets), {})
        if isinstance(cached, dict) and cached:
            repo_state = _compute_repo_state(root, targets, package_targets)
            if repo_state is not None and cached.get('repo_state') == repo_state:
                emit_check_skip('Compat import check', reason='cache hit')
                return 0
        fingerprint = _compute_fingerprint(root, targets, package_targets)
        if fingerprint and isinstance(cached, dict) and cached.get('fingerprint') == fingerprint:
            if (
                cache_path is not None
                and cache_entries is not None
                and repo_state is not None
                and cached.get('repo_state') != repo_state
            ):
                _update_cache(
                    cache_path,
                    cache_entries,
                    targets,
                    fingerprint,
                    repo_state=repo_state,
                )
            emit_check_skip('Compat import check', reason='cache hit')
            return 0

    violations: List[Tuple[Path, int, str]] = []
    packages_using_typing_extensions: Set[Path] = set()
    for base in targets:
        base_is_script = _is_script_path(base, root)
        for path in _iter_scan_targets(base):
            file_hits, uses_typing_extensions = _scan_file(
                path,
                is_script=base_is_script,
            )
            if uses_typing_extensions:
                package_dir = _package_dir_for_path(path, package_targets)
                if package_dir is not None:
                    packages_using_typing_extensions.add(package_dir)
            for line_no, line in file_hits:
                violations.append((path, line_no, line))

    disallowed_compat_module_paths = _find_disallowed_compat_modules(root)
    dependency_violations: List[Path] = []
    if REQUIRED_TYPING_EXTENSIONS_DEPENDENCY:
        for package_dir in sorted(packages_using_typing_extensions):
            if _package_declares_dependency(package_dir, REQUIRED_TYPING_EXTENSIONS_DEPENDENCY):
                continue
            dependency_violations.append(package_dir / 'pyproject.toml')

    if violations or dependency_violations or disallowed_compat_module_paths:
        emit_report(
            _render_failure_report(
                root,
                violations=violations,
                disallowed_compat_module_paths=disallowed_compat_module_paths,
                dependency_violations=dependency_violations,
            ),
            level='error',
        )
        return 1

    if cache_path is not None and cache_entries is not None and fingerprint:
        _update_cache(
            cache_path,
            cache_entries,
            targets,
            fingerprint,
            repo_state=repo_state or _compute_repo_state(root, targets, package_targets),
        )
    emit_check_success('Compat import check')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _iter_python_files(root: Path) -> Iterable[Path]:
    """Yield Python files under the provided root."""
    base = repo_root()
    return iter_repo_paths_by_suffix(base, paths=[root], suffixes=['.py'])


def _iter_scan_targets(target: Path) -> Iterable[Path]:
    """Yield one file or a directory tree of Python scan targets."""
    if target.is_file():
        if target.suffix == '.py':
            yield target
        return
    yield from _iter_python_files(target)


@lru_cache(maxsize=None)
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
    if _may_contain_inline_python_command(text):
        return True
    if 'import ' not in text and 'from ' not in text:
        return False
    if any(hint in text for hint in IMPORT_TEXT_SCAN_HINTS):
        return True
    if any(hint in text for hint in TYPING_EXTENSIONS_IMPORT_TEXT_SCAN_HINTS):
        return True
    if not any(hint in text for hint in TYPING_IMPORT_TEXT_SCAN_HINTS):
        return False
    return any(hint in text for hint in DISALLOWED_TYPING_SYMBOL_TEXT_HINTS)


def _may_contain_inline_python_command(text: str) -> bool:
    """Return whether file text can contain a static ``-c`` payload."""
    return any(hint in text for hint in _INLINE_PYTHON_COMMAND_HINTS)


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


class _CompatImportVisitor(ast.NodeVisitor):
    """Collect compat-import violations from one parsed Python tree."""

    def __init__(self, text: str, *, is_script: bool) -> None:
        self.text = text
        self.is_script = is_script
        self.hits: List[Tuple[int, str]] = []
        self.seen: Set[Tuple[int, str]] = set()
        self.typing_aliases: Set[str] = set()
        self.stdlib_symbol_aliases: Dict[str, Tuple[str, ...]] = {}
        self.uses_typing_extensions = False
        self.has_inline_python_command = False

    def visit_Constant(self, node: ast.Constant) -> None:  # noqa: N802
        """Track whether the source tree contains a literal ``-c`` token."""
        if node.value == '-c':
            self.has_inline_python_command = True

    def visit_Str(self, node: ast.Str) -> None:  # noqa: N802
        """Track whether the source tree contains a literal ``-c`` token."""
        if node.s == '-c':
            self.has_inline_python_command = True

    def visit_Import(self, node: ast.Import) -> None:  # noqa: N802
        """Scan one ``import ...`` statement for direct compat violations."""
        lineno = _node_lineno(node)
        for alias in node.names:
            module = alias.name
            if module == 'typing':
                self.typing_aliases.add(alias.asname or 'typing')
            if module == TYPING_BACKPORT_CANONICAL_MODULE:
                self.uses_typing_extensions = True
            disallowed_symbols = _module_disallowed_symbols(module)
            if disallowed_symbols:
                self.stdlib_symbol_aliases[alias.asname or module] = disallowed_symbols
            if _is_disallowed_compat_path(module):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
                continue
            if _module_matches(module, DISALLOWED_BACKPORTS):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
                continue
            if _module_matches(module, DISALLOWED_RUNTIME_MODULES):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
                continue
            if _module_matches(module, DISALLOWED_STDLIB):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
                continue
            if self.is_script and _module_matches(module, SCRIPT_TOML_MODULES):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:  # noqa: N802
        """Scan one ``from ...

        import ...`` statement for direct violations.
        """
        lineno = _node_lineno(node)
        if node.level and node.level > 0:
            return
        module = str(node.module or '')
        if not module:
            return
        combined_targets = _combined_import_targets(module, node)
        if module == TYPING_BACKPORT_CANONICAL_MODULE:
            self.uses_typing_extensions = True
        if module == 'typing':
            if any(
                alias.name == '*' or alias.name in DISALLOWED_TYPING_SYMBOLS for alias in node.names
            ):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        disallowed_symbols = _module_disallowed_symbols(module)
        if disallowed_symbols:
            if any(alias.name in disallowed_symbols for alias in node.names):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if module == 'di_effect_compat':
            if any(alias.name in DISALLOWED_MODULES for alias in node.names):
                _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if any(_is_disallowed_compat_path(target) for target in combined_targets):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if _is_disallowed_compat_path(module):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if any(_module_matches(target, DISALLOWED_BACKPORTS) for target in combined_targets):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if _module_matches(module, DISALLOWED_BACKPORTS):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if any(_module_matches(target, DISALLOWED_RUNTIME_MODULES) for target in combined_targets):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if _module_matches(module, DISALLOWED_RUNTIME_MODULES):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if any(_module_matches(target, DISALLOWED_STDLIB) for target in combined_targets):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if _module_matches(module, DISALLOWED_STDLIB):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if self.is_script and any(
            _module_matches(target, SCRIPT_TOML_MODULES) for target in combined_targets
        ):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)
            return
        if self.is_script and _module_matches(module, SCRIPT_TOML_MODULES):
            _record_hit(self.hits, self.seen, lineno=lineno, text=self.text)

    def finish(self) -> Tuple[List[Tuple[int, str]], bool]:
        """Return collected direct-import scan results."""
        return self.hits, self.uses_typing_extensions


def _scan_alias_attribute_violations(
    tree: ast.AST,
    *,
    text: str,
    typing_aliases: Set[str],
    stdlib_symbol_aliases: Dict[str, Tuple[str, ...]],
    hits: List[Tuple[int, str]],
    seen: Set[Tuple[int, str]],
) -> None:
    """Record alias-attribute violations only when import aliases require it."""
    if not typing_aliases and not stdlib_symbol_aliases:
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute):
            continue
        if not isinstance(node.value, ast.Name):
            continue
        alias_name = node.value.id
        lineno = _node_lineno(node)
        if alias_name in typing_aliases and node.attr in DISALLOWED_TYPING_SYMBOLS:
            _record_hit(hits, seen, lineno=lineno, text=text)
            continue
        disallowed_symbols = stdlib_symbol_aliases.get(alias_name)
        if disallowed_symbols is None:
            continue
        if node.attr not in disallowed_symbols:
            continue
        _record_hit(hits, seen, lineno=lineno, text=text)


def _scan_ast(
    tree: ast.AST,
    text: str,
    *,
    is_script: bool,
    scan_inline_scripts: bool = True,
) -> Tuple[List[Tuple[int, str]], bool]:
    """Scan parsed Python source for compat and typing import violations."""
    visitor = _CompatImportVisitor(text, is_script=is_script)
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
        return hits, bool(
            TYPING_BACKPORT_CANONICAL_MODULE and TYPING_BACKPORT_CANONICAL_MODULE in content
        )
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


def _resolve_scan_targets(root: Path, requested_paths: Optional[Sequence[Path]]) -> List[Path]:
    """Resolve optional file or directory targets for scoped scans."""
    if not requested_paths:
        targets: List[Path] = list(package_src_paths(root))
        for extra in EXTRA_PATHS:
            extra_path = root / extra
            if extra_path.exists():
                targets.append(extra_path)
        return targets
    targets = []
    seen: Set[Path] = set()
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        resolved = candidate.resolve()
        if not resolved.exists():
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        targets.append(resolved)
    return targets


def _package_dir_for_path(
    path: Path,
    package_targets: Sequence[Tuple[Path, Path]],
) -> Optional[Path]:
    """Return the owning package directory for one scanned path."""
    resolved = path.resolve()
    for candidate_src, candidate_package_dir in package_targets:
        try:
            resolved.relative_to(candidate_src)
            return candidate_package_dir
        except ValueError:
            continue
    return None


def _is_script_path(path: Path, root: Path) -> bool:
    """Return whether one path belongs to the repo scripts tree."""
    path_text = path.as_posix()
    root_prefix = root.as_posix().rstrip('/') + '/scripts/'
    if path_text.startswith(root_prefix):
        return True
    if not path.is_absolute():
        return path_text.startswith('scripts/')
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel.startswith('scripts/')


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
        ('{0}: package imports {1} but does not declare runtime dependency `{2}`').format(
            format_path(path, root),
            TYPING_BACKPORT_CANONICAL_MODULE,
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
) -> str:
    """Render one structured compat-import failure report."""
    total_issues = (
        len(violations) + len(disallowed_compat_module_paths) + len(dependency_violations)
    )
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Import violations', len(violations)),
                ('Disallowed compat modules', len(disallowed_compat_module_paths)),
                ('Missing runtime dependencies', len(dependency_violations)),
                ('Issues', total_issues),
            ],
        )
    ]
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
    sections.append(
        render_section(
            'Guidance',
            bullets=[
                'use di_effect_compat.<capability> wrappers instead of direct stdlib or backport imports',
                'use {0} instead of typing backports from typing'.format(
                    TYPING_BACKPORT_CANONICAL_MODULE
                ),
                'use di_effect_compat.attrs instead of attrs or dataclasses',
                'declare runtime dependency `{0}` when importing {1}'.format(
                    REQUIRED_TYPING_EXTENSIONS_DEPENDENCY,
                    TYPING_BACKPORT_CANONICAL_MODULE,
                ),
                'fixed config readers must use di_effect_stdlib.config.loaders.files.load_toml_mapping, di_effect_stdlib.config.loaders.files.load_optional_toml_mapping, or di_effect_stdlib.config.loaders.files.load_json_mapping',
            ],
        )
    )
    return render_report('Compat import check', sections)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
