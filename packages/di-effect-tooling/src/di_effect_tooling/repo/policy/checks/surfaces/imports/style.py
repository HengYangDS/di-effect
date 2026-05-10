"""Import style scan helpers.

Responsibility: enforce canonical symbol-vs-module import sentence forms across governed surfaces.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository scan logic only; no script bootstrap or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import doctest
import multiprocessing
import os
import re
import textwrap
from concurrent.futures import ProcessPoolExecutor
from importlib.machinery import PathFinder
from multiprocessing.context import BaseContext
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.contracts.imports.public.loading.contracts as public_import_contracts
import di_effect_tooling.repo.policy.contracts.imports.public.loading.style as public_import_style
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.repo.layout.githooks import githook_private_namespace_path
from di_effect_tooling.repo.module.import_surface import resolve_module_file
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import comment_fragment
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import (
    compute_supported_targets_fingerprint,
)
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import (
    iter_supported_markdown_blocks,
)
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import iter_supported_targets
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH,
)

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_IMPORT_STYLE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_IMPORT_STYLE_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'import-style'
DEFAULT_CACHE_PATH = Path('var/cache/repo/import_style.json')

# ============================================================================
# Public API
# ============================================================================


def get_check_title() -> str:
    """Return the canonical import-style check title."""
    return str(public_import_style.PUBLIC_IMPORT_STYLE_CHECK_TITLE)


def get_check_hint() -> str:
    """Return the canonical import-style remediation hint."""
    return str(public_import_style.PUBLIC_IMPORT_STYLE_CHECK_HINT)


def collect_import_style_issues(
    root: Path,
    paths: Optional[Sequence[str]] = None,
) -> List[str]:
    """Collect import-style drift issues."""
    target_paths = _import_style_target_paths(root, paths or ())
    workers = _import_style_workers(len(target_paths))
    context = _fork_process_context()
    if workers > 1 and context is not None:
        return _collect_import_style_issues_parallel(
            root=root,
            paths=target_paths,
            workers=workers,
            context=context,
        )
    return _collect_import_style_issues_serial(root=root, paths=target_paths)


def compute_import_style_fingerprint(
    root: Path,
    paths: Optional[Sequence[str]] = None,
) -> Optional[str]:
    """Return a fingerprint for import-style scan inputs."""
    return compute_supported_targets_fingerprint(
        root,
        paths or (),
        cache_key=CACHE_KEY,
        cache_version=CACHE_VERSION,
        extra_paths=(Path(__file__).resolve(), PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_import_style_issues_serial(
    *,
    root: Path,
    paths: Sequence[Path],
) -> List[str]:
    """Collect import-style issues in the current process."""
    issues: List[str] = []
    for path in paths:
        issues.extend(_collect_path_import_style_issues(root, path))
    return issues


def _collect_import_style_issues_parallel(
    *,
    root: Path,
    paths: Sequence[Path],
    workers: int,
    context: BaseContext,
) -> List[str]:
    """Collect import-style issues with process-level file chunking."""
    chunks = _chunk_paths(paths, chunk_count=workers * _IMPORT_STYLE_CHUNKS_PER_WORKER)
    task_args = [(root.as_posix(), tuple(path.as_posix() for path in chunk)) for chunk in chunks]
    issues: List[str] = []
    with _open_process_pool(workers=workers, context=context) as executor:
        for chunk_issues in executor.map(_collect_import_style_issue_chunk, task_args):
            issues.extend(chunk_issues)
    return issues


def _collect_import_style_issue_chunk(args: Tuple[str, Tuple[str, ...]]) -> List[str]:
    """Return import-style issues for one process-owned path chunk."""
    root_text, path_texts = args
    root = Path(root_text)
    issues: List[str] = []
    for path_text in path_texts:
        issues.extend(_collect_path_import_style_issues(root, Path(path_text)))
    return issues


def _collect_path_import_style_issues(root: Path, path: Path) -> List[str]:
    """Collect import-style issues for one governed path."""
    if not path.is_file():
        return []
    rel = path.relative_to(root).as_posix()
    try:
        text, lines = read_text_lines(path, encoding='utf-8')
    except OSError:
        return []
    if 'from ' not in text and 'from\t' not in text:
        return []
    if path.suffix == '.md':
        return _scan_markdown(root, rel, text)
    numbered_lines = [(idx, line) for idx, line in enumerate(lines, 1)]
    return _scan_numbered_python_source(root, rel, text, numbered_lines)


def _import_style_target_paths(root: Path, paths: Sequence[str]) -> List[Path]:
    """Return existing import-style target paths in stable scan order."""
    return [path for path in iter_supported_targets(root, paths) if path.is_file()]


def _import_style_workers(file_count: int) -> int:
    """Return dynamic process worker count for import-style full scans."""
    count = max(0, int(file_count or 0))
    if count <= _IMPORT_STYLE_PARALLEL_THRESHOLD:
        return 1
    override = _env_int('DI_EFFECT_IMPORT_STYLE_JOBS')
    if override is not None:
        return min(count, max(1, override))
    cpu_count = max(1, os.cpu_count() or 1)
    return min(count, max(1, cpu_count // 3))


def _env_int(name: str) -> Optional[int]:
    raw = os.environ.get(name)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _chunk_paths(paths: Sequence[Path], *, chunk_count: int) -> List[List[Path]]:
    if not paths:
        return []
    size = max(1, (len(paths) + max(1, chunk_count) - 1) // max(1, chunk_count))
    return [list(paths[index : index + size]) for index in range(0, len(paths), size)]


def _open_process_pool(*, workers: int, context: BaseContext) -> ProcessPoolExecutor:
    """Return a process pool using fork context on runtimes that support it."""
    return ProcessPoolExecutor(max_workers=workers, mp_context=context)


def _fork_process_context() -> Optional[BaseContext]:
    if 'fork' not in multiprocessing.get_all_start_methods():
        return None
    return multiprocessing.get_context('fork')


def _scan_markdown(root: Path, rel_path: str, text: str) -> List[str]:
    issues: List[str] = []
    for language, block in iter_supported_markdown_blocks(text):
        block_text = textwrap.dedent('\n'.join(line for _line_no, line in block))
        if language == 'pycon':
            issues.extend(_scan_pycon_block(root, rel_path, block_text, block))
            continue
        issues.extend(_scan_numbered_python_source(root, rel_path, block_text, block))
    return issues


def _scan_pycon_block(
    root: Path,
    rel_path: str,
    block_text: str,
    numbered_lines: Sequence[Tuple[int, str]],
) -> List[str]:
    parser = doctest.DocTestParser()
    issues: List[str] = []
    examples = parser.get_examples(block_text)
    if not examples:
        return _scan_simple_numbered_lines(root, rel_path, numbered_lines)
    for example in examples:
        example_lines = example.source.splitlines()
        if not example_lines:
            continue
        example_numbered_lines = numbered_lines[
            example.lineno : example.lineno + len(example_lines)
        ]
        source_text = '\n'.join(example_lines)
        issues.extend(
            _scan_numbered_python_source(root, rel_path, source_text, example_numbered_lines)
        )
    return issues


def _scan_numbered_python_source(
    root: Path,
    rel_path: str,
    source_text: str,
    numbered_lines: Sequence[Tuple[int, str]],
) -> List[str]:
    if 'from ' not in source_text and 'from\t' not in source_text:
        return []
    try:
        tree = ast.parse(source_text, filename=rel_path)
    except SyntaxError:
        return _scan_simple_numbered_lines(root, rel_path, numbered_lines)
    issues: List[str] = []
    scope_ids, attribute_usage = _scope_attribute_usage(tree)
    allow_context_tokens = _allow_context_tokens()
    nodes = sorted(
        (node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)),
        key=lambda node: (int(getattr(node, 'lineno', 0)), int(getattr(node, 'col_offset', 0))),
    )
    for node in nodes:
        if int(getattr(node, 'level', 0)) != 0:
            continue
        module = getattr(node, 'module', None)
        if not isinstance(module, str) or not module.strip():
            continue
        source_line_no = int(getattr(node, 'lineno', 0) or 0)
        if source_line_no <= 0 or source_line_no > len(numbered_lines):
            continue
        actual_line_no, actual_line = numbered_lines[source_line_no - 1]
        if _allows_context(
            comment_fragment(str(actual_line or '').lower()),
            _previous_nonempty_line(numbered_lines, source_line_no),
            allow_context_tokens,
        ):
            continue
        issues.extend(
            _node_import_style_issues(
                root=root,
                rel_path=rel_path,
                line_no=actual_line_no,
                source_line_no=source_line_no,
                module=module.strip(),
                aliases=node.names,
                scope_id=scope_ids.get(id(node), id(tree)),
                attribute_usage=attribute_usage,
            )
        )
    return issues


def _scan_simple_numbered_lines(
    root: Path,
    rel_path: str,
    numbered_lines: Sequence[Tuple[int, str]],
) -> List[str]:
    issues: List[str] = []
    previous_line = ''
    allow_context_tokens = _allow_context_tokens()
    for line_no, raw_line in numbered_lines:
        line = str(raw_line or '')
        lower = line.lower()
        if _allows_context(comment_fragment(lower), previous_line, allow_context_tokens):
            previous_line = lower.strip() if line.strip() else ''
            continue
        match = FROM_IMPORT_RE.match(line)
        if match is None:
            previous_line = lower.strip() if line.strip() else ''
            continue
        module = str(match.group(1) or '').strip()
        if not module:
            previous_line = lower.strip() if line.strip() else ''
            continue
        for imported_name, local_name in _split_imported_bindings(str(match.group(2) or '')):
            if _module_origin(root, f'{module}.{imported_name}') is None:
                continue
            issues.append(
                _render_issue(
                    rel_path=rel_path,
                    line_no=line_no,
                    module=module,
                    imported_name=imported_name,
                    local_name=local_name,
                )
            )
        previous_line = lower.strip() if line.strip() else ''
    return issues


def _node_import_style_issues(
    *,
    root: Path,
    rel_path: str,
    line_no: int,
    source_line_no: int,
    module: str,
    aliases: Sequence[ast.alias],
    scope_id: int,
    attribute_usage: Dict[Tuple[int, str], Tuple[int, ...]],
) -> List[str]:
    issues: List[str] = []
    for alias in aliases:
        imported_name = str(getattr(alias, 'name', '') or '').strip()
        if not imported_name or imported_name == '*':
            continue
        local_name = str(getattr(alias, 'asname', '') or '').strip() or imported_name
        candidate_module = f'{module}.{imported_name}'
        module_origin = _repo_module_origin(root, candidate_module)
        if module_origin is None and not _binding_used_as_module(
            scope_id=scope_id,
            local_name=local_name,
            source_line_no=source_line_no,
            attribute_usage=attribute_usage,
        ):
            continue
        if module_origin is None:
            module_origin = _installed_module_origin(candidate_module)
        if module_origin is None:
            continue
        issues.append(
            _render_issue(
                rel_path=rel_path,
                line_no=line_no,
                module=module,
                imported_name=imported_name,
                local_name=local_name,
            )
        )
    return issues


def _render_issue(
    *,
    rel_path: str,
    line_no: int,
    module: str,
    imported_name: str,
    local_name: str,
) -> str:
    original = f'from {module} import {imported_name}'
    if local_name != imported_name:
        original = f'{original} as {local_name}'
    canonical = f'import {module}.{imported_name} as {local_name}'
    return f'{rel_path}:{line_no}: module namespace imports must use `{canonical}` instead of `{original}`'


def _split_imported_bindings(raw: str) -> Tuple[Tuple[str, str], ...]:
    commentless = raw.split('#', 1)[0].replace('(', ' ').replace(')', ' ').strip()
    if not commentless:
        return ()
    bindings = []
    for chunk in commentless.split(','):
        token = chunk.strip()
        if not token:
            continue
        parts = token.split(' as ', 1)
        imported_name = parts[0].strip()
        if not imported_name:
            continue
        local_name = parts[1].strip() if len(parts) > 1 and parts[1].strip() else imported_name
        bindings.append((imported_name, local_name))
    return tuple(bindings)


def _allow_context_tokens() -> Tuple[str, ...]:
    """Return normalized allow-context tokens once per scanned source."""
    return tuple(
        str(token).strip().lower()
        for token in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS
    )


def _allows_context(
    comment_fragment_text: str,
    previous_line: str,
    allow_context_tokens: Tuple[str, ...],
) -> bool:
    """Return whether surrounding text marks one import as intentionally invalid."""
    haystack = '\n'.join(part for part in (previous_line, comment_fragment_text) if part)
    return any(token in haystack for token in allow_context_tokens)


def _previous_nonempty_line(
    numbered_lines: Sequence[Tuple[int, str]],
    source_line_no: int,
) -> str:
    index = source_line_no - 2
    while index >= 0:
        line = str(numbered_lines[index][1] or '').strip().lower()
        if line:
            return line
        index -= 1
    return ''


def _scope_attribute_usage(
    tree: ast.AST,
) -> Tuple[Dict[int, int], Dict[Tuple[int, str], Tuple[int, ...]]]:
    scope_ids: Dict[int, int] = {}
    usage_rows: Dict[Tuple[int, str], List[int]] = {}

    class _ScopeVisitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self._scope_stack = [tree]

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._visit_nested_scope(node)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._visit_nested_scope(node)

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            self._visit_nested_scope(node)

        def visit_Lambda(self, node: ast.Lambda) -> None:
            self._visit_nested_scope(node)

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            scope_ids[id(node)] = id(self._scope_stack[-1])
            self.generic_visit(node)

        def visit_Attribute(self, node: ast.Attribute) -> None:
            if isinstance(node.value, ast.Name):
                key = (id(self._scope_stack[-1]), node.value.id)
                usage_rows.setdefault(key, []).append(int(getattr(node, 'lineno', 0) or 0))
            self.generic_visit(node)

        def _visit_nested_scope(self, node: ast.AST) -> None:
            self._scope_stack.append(node)
            self.generic_visit(node)
            self._scope_stack.pop()

    _ScopeVisitor().visit(tree)
    return scope_ids, {key: tuple(sorted(lines)) for key, lines in usage_rows.items()}


def _binding_used_as_module(
    *,
    scope_id: int,
    local_name: str,
    source_line_no: int,
    attribute_usage: Dict[Tuple[int, str], Tuple[int, ...]],
) -> bool:
    return any(
        usage_line > source_line_no
        for usage_line in attribute_usage.get((scope_id, local_name), ())
    )


def _repo_module_origin(root: Path, module: str) -> Optional[str]:
    if not _could_be_repo_module(module):
        return None
    cache_key = (root.resolve().as_posix(), module)
    cached = _MODULE_ORIGIN_CACHE.get(cache_key)
    if cached == _MODULE_ORIGIN_REPO:
        return cached
    if resolve_module_file(root, module) is not None or _repo_local_module_exists(root, module):
        _MODULE_ORIGIN_CACHE[cache_key] = _MODULE_ORIGIN_REPO
        return _MODULE_ORIGIN_REPO
    return None


def _could_be_repo_module(module: str) -> bool:
    top_level = module.split('.', 1)[0]
    return (
        top_level.startswith('di_effect_')
        or top_level in _REPO_LOCAL_MODULE_ROOTS
        or githook_private_namespace_path(top_level) is not None
    )


def _installed_module_origin(module: str) -> Optional[str]:
    cache_key = ('', module)
    cached = _MODULE_ORIGIN_CACHE.get(cache_key)
    if cached is not None:
        return cached
    if _installed_module_exists(module):
        _MODULE_ORIGIN_CACHE[cache_key] = _MODULE_ORIGIN_INSTALLED
        return _MODULE_ORIGIN_INSTALLED
    _MODULE_ORIGIN_CACHE[cache_key] = None
    return None


def _module_origin(root: Path, module: str) -> Optional[str]:
    cache_key = (root.resolve().as_posix(), module)
    cached = _MODULE_ORIGIN_CACHE.get(cache_key)
    if cached is not None:
        return cached
    if resolve_module_file(root, module) is not None or _repo_local_module_exists(root, module):
        _MODULE_ORIGIN_CACHE[cache_key] = _MODULE_ORIGIN_REPO
        return _MODULE_ORIGIN_REPO
    if _installed_module_exists(module):
        _MODULE_ORIGIN_CACHE[cache_key] = _MODULE_ORIGIN_INSTALLED
        return _MODULE_ORIGIN_INSTALLED
    _MODULE_ORIGIN_CACHE[cache_key] = None
    return None


def _repo_local_module_exists(root: Path, module: str) -> bool:
    parts = tuple(part for part in module.split('.') if part)
    if not parts:
        return False
    top_level = parts[0]
    relative_root = _REPO_LOCAL_MODULE_ROOTS.get(top_level)
    if relative_root is not None:
        return _path_module_exists(root / relative_root, parts[1:])
    githook_namespace = githook_private_namespace_path(top_level)
    if githook_namespace is not None:
        return _path_module_exists(root / githook_namespace, parts[1:])
    return False


def _path_module_exists(base_path: Path, relative_parts: Sequence[str]) -> bool:
    target = base_path.joinpath(*relative_parts) if relative_parts else base_path
    for suffix in _PYTHON_SUFFIXES:
        if target.with_suffix(suffix).is_file():
            return True
    if not target.is_dir():
        return False
    for suffix in _PYTHON_SUFFIXES:
        if (target / '__init__').with_suffix(suffix).is_file():
            return True
    return _directory_exposes_python_surface(target)


def _directory_exposes_python_surface(path: Path) -> bool:
    for child in sorted(path.iterdir()):
        if child.name in {'.DS_Store', '__pycache__'}:
            continue
        if child.is_dir():
            return True
        if child.suffix in _PYTHON_SUFFIXES:
            return True
    return False


def _installed_module_exists(module: str) -> bool:
    parts = tuple(part for part in module.split('.') if part)
    if not parts:
        return False
    search_path = None
    spec = None
    for index, part in enumerate(parts):
        spec = PathFinder.find_spec(part, search_path)
        if spec is None:
            return False
        search_locations = getattr(spec, 'submodule_search_locations', None)
        if index < len(parts) - 1 and search_locations is None:
            return False
        search_path = list(search_locations) if search_locations is not None else None
    return spec is not None


# ============================================================================
# Module State
# ============================================================================

FROM_IMPORT_RE = re.compile(r'^\s*(?:>>> ?)?from\s+([A-Za-z_][A-Za-z0-9_.]*)\s+import\s+(.+)$')
_REPO_LOCAL_MODULE_ROOTS = {
    'examples': 'examples',
    'tests': 'tests',
    'tools': 'tools',
}
_MODULE_ORIGIN_REPO = 'repo'
_MODULE_ORIGIN_INSTALLED = 'installed'
_PYTHON_SUFFIXES = ('.py', '.pyi')
_MODULE_ORIGIN_CACHE: Dict[Tuple[str, str], Optional[str]] = {}
_IMPORT_STYLE_CHUNKS_PER_WORKER = 4
_IMPORT_STYLE_PARALLEL_THRESHOLD = 128
