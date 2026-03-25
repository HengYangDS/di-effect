"""Validate Markdown import examples against repository-owned Python surfaces."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.lint.gate_policy import DOC_MODULES_DEFAULT_PATHS
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SUPPORTED_FENCE_LANGUAGES = frozenset(('python', 'pycon'))
ALLOW_CONTEXT_TOKENS = (
    'wrong',
    'incorrect',
    'invalid',
    'missing',
    'legacy',
    'deprecated',
    'do not use',
    '# before',
    '# old',
)
IMPORT_RE = re.compile(r'^\s*(?:>>> ?)?from\s+(di_effect_[A-Za-z0-9_.]+)\s+import\s+(.+)$')

_SOURCE_ROOTS_CACHE: Dict[str, Tuple[Path, ...]] = {}
_MODULE_FILE_CACHE: Dict[Tuple[str, str], Optional[Path]] = {}
_MODULE_EXPORT_CACHE: Dict[str, Tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate Markdown imports against real repository modules and symbols.',
    add_completion=False,
)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan (defaults to docs/examples/README).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[str]] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate doc import examples.

    Args:
        ctx: Typer context.
        paths: Optional markdown files or directories to scan.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    raw_paths = [Path(item) for item in (args.paths or [])]
    md_paths = resolve_doc_paths(
        root,
        paths=raw_paths or _default_paths(root),
        repo_root=root,
    )
    if not md_paths:
        emit_line('No markdown files to check.')
        return 0
    issues = _collect_issues(root, md_paths)
    if not issues:
        emit_line('Doc import examples look valid.')
        return 0
    emit_line('Doc import examples are stale:')
    for issue in issues:
        emit_line('- {0}'.format(issue))
    emit_line('Use real owning modules and symbols; do not document alias or non-existent imports.')
    return 1


# ============================================================================
# Helpers
# ============================================================================


def _default_paths(root: Path) -> List[Path]:
    """Return the default doc paths to scan."""
    return [root / rel_path for rel_path in DOC_MODULES_DEFAULT_PATHS]


def _collect_issues(root: Path, md_paths: Sequence[Path]) -> List[str]:
    """Collect doc import issues across markdown files."""
    issues: List[str] = []
    for md_path in md_paths:
        rel = md_path.relative_to(root).as_posix()
        text = read_text(md_path, encoding='utf-8-sig', errors='replace')
        issues.extend(_scan_markdown(rel, text, root))
    return issues


def _scan_markdown(rel_path: str, text: str, root: Optional[Path] = None) -> List[str]:
    """Return import issues from supported markdown code fences."""
    resolved_root = root or repo_root()
    issues: List[str] = []
    in_fence = False
    active_language = ''
    block: List[Tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.startswith('```'):
            if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES:
                issues.extend(_scan_numbered_lines(rel_path, block, resolved_root))
            if in_fence:
                in_fence = False
                active_language = ''
                block = []
                continue
            in_fence = True
            active_language = line[3:].strip().lower()
            block = []
            continue
        if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES:
            block.append((line_no, line))
    if in_fence and active_language in SUPPORTED_FENCE_LANGUAGES and block:
        issues.extend(_scan_numbered_lines(rel_path, block, resolved_root))
    return issues


def _scan_numbered_lines(
    rel_path: str,
    numbered_lines: Sequence[Tuple[int, str]],
    root: Path,
) -> List[str]:
    """Return import issues from one numbered line sequence."""
    issues: List[str] = []
    previous_line = ''
    for line_no, raw_line in numbered_lines:
        line = str(raw_line or '')
        lower = line.lower()
        match = IMPORT_RE.match(line)
        if match is None or _allows_context(lower, previous_line):
            previous_line = lower.strip() if line.strip() else ''
            continue
        module = str(match.group(1)).strip()
        module_file = _resolve_module_file(root, module)
        if module_file is None:
            issues.append(
                '{0}:{1}: import module `{2}` does not exist in repository sources'.format(
                    rel_path,
                    line_no,
                    module,
                )
            )
            previous_line = lower.strip() if line.strip() else ''
            continue
        for symbol in _split_imported_symbols(str(match.group(2) or '')):
            if _symbol_exists(module_file, symbol):
                continue
            issues.append(
                (
                    '{0}:{1}: import target `from {2} import {3}` does not exist in '
                    'repository sources'
                ).format(rel_path, line_no, module, symbol)
            )
        previous_line = lower.strip() if line.strip() else ''
    return issues


def _allows_context(current_line: str, previous_line: str) -> bool:
    """Return whether surrounding text marks one import as intentionally invalid."""
    haystack = '\n'.join(part for part in (previous_line, current_line) if part)
    return any(token in haystack for token in ALLOW_CONTEXT_TOKENS)


def _split_imported_symbols(raw: str) -> Tuple[str, ...]:
    """Return normalized imported symbol names from one import tail."""
    commentless = raw.split('#', 1)[0].replace('(', ' ').replace(')', ' ').strip()
    if not commentless:
        return ()
    symbols = []
    for chunk in commentless.split(','):
        token = chunk.strip()
        if not token:
            continue
        base = token.split(' as ', 1)[0].strip()
        if base:
            symbols.append(base)
    return tuple(symbols)


def _source_roots(root: Path) -> Tuple[Path, ...]:
    """Return package source roots for the repository."""
    key = root.resolve().as_posix()
    cached = _SOURCE_ROOTS_CACHE.get(key)
    if cached is not None:
        return cached
    packages_root = root / 'packages'
    roots = tuple(sorted(path for path in packages_root.glob('*/src') if path.is_dir()))
    _SOURCE_ROOTS_CACHE[key] = roots
    return roots


def _resolve_module_file(root: Path, module: str) -> Optional[Path]:
    """Resolve one import module to a repository file."""
    cache_key = (root.resolve().as_posix(), module)
    if cache_key in _MODULE_FILE_CACHE:
        return _MODULE_FILE_CACHE[cache_key]
    rel_path = Path(*module.split('.'))
    for src_root in _source_roots(root):
        package_init = src_root / rel_path / '__init__.py'
        if package_init.is_file():
            _MODULE_FILE_CACHE[cache_key] = package_init
            return package_init
        module_file = (src_root / rel_path).with_suffix('.py')
        if module_file.is_file():
            _MODULE_FILE_CACHE[cache_key] = module_file
            return module_file
    _MODULE_FILE_CACHE[cache_key] = None
    return None


def _symbol_exists(module_file: Path, symbol: str) -> bool:
    """Return True when one imported symbol exists in the owning module or package."""
    if module_file.name == '__init__.py' and _child_module_exists(module_file.parent, symbol):
        return True
    return symbol in _module_exports(module_file)


def _child_module_exists(package_dir: Path, symbol: str) -> bool:
    """Return True when a package exposes a real child module matching the symbol."""
    return (package_dir / f'{symbol}.py').is_file() or (
        package_dir / symbol / '__init__.py'
    ).is_file()


def _module_exports(module_file: Path) -> Tuple[str, ...]:
    """Return top-level names bound by one module."""
    key = module_file.resolve().as_posix()
    cached = _MODULE_EXPORT_CACHE.get(key)
    if cached is not None:
        return cached
    source = read_text(module_file, encoding='utf-8-sig', errors='replace')
    try:
        tree = ast.parse(source, filename=str(module_file))
    except SyntaxError:
        _MODULE_EXPORT_CACHE[key] = ()
        return ()
    exports = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            exports.add(node.name)
            continue
        if isinstance(node, ast.Import):
            for alias in node.names:
                exports.add(alias.asname or alias.name.split('.', 1)[0])
            continue
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                exports.add(alias.asname or alias.name)
            continue
        if isinstance(node, ast.Assign):
            exports.update(_assigned_names(node.targets))
            continue
        if isinstance(node, ast.AnnAssign):
            exports.update(_assigned_name(node.target))
    result = tuple(sorted(exports))
    _MODULE_EXPORT_CACHE[key] = result
    return result


def _assigned_names(targets: Iterable[ast.expr]) -> Tuple[str, ...]:
    """Return assigned names from one assignment target list."""
    names = []
    for target in targets:
        names.extend(_assigned_name(target))
    return tuple(names)


def _assigned_name(target: ast.expr) -> Tuple[str, ...]:
    """Return assigned names from one assignment target."""
    if isinstance(target, ast.Name):
        return (target.id,)
    if isinstance(target, (ast.Tuple, ast.List)):
        names = []
        for element in target.elts:
            names.extend(_assigned_name(element))
        return tuple(names)
    return ()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
