"""Shared filesystem-backed Python AST helpers.

Responsibility: Provide reusable Python module iteration, parsing, and issue collection.
Usage: Import from proof checks that scan Python files and report parse errors.
Boundary: File IO plus AST parsing only; no policy loading or CLI reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Public API
# ============================================================================


@frozen
class ParsedPythonModule:
    """One parsed Python module with repo-relative metadata."""

    path: Path
    rel_path: Path
    rel_path_text: str
    source: str
    tree: ast.AST


class ParsedPythonModuleCache:
    """Per-run cache for parsed Python modules."""

    def __init__(self, root: Path) -> None:
        """Initialize an empty cache rooted at one repository path."""
        self._root = root
        self._modules: Dict[Path, ParsedPythonModule] = {}
        self._sources: Dict[Path, str] = {}
        self._source_token_hits: Dict[Path, Dict[str, bool]] = {}
        self._path_sets: Dict[Tuple[Tuple[str, ...], Tuple[str, ...]], Tuple[Path, ...]] = {}

    def parse(self, path: Path) -> ParsedPythonModule:
        """Return one parsed module, reusing earlier reads in this cache."""
        key = _cache_key_for_path(path)
        cached = self._modules.get(key)
        if cached is not None:
            return cached
        module = parse_python_module(self._root, path, source=self._sources.get(key))
        self._modules[key] = module
        self._sources[key] = module.source
        return module

    def source(self, path: Path) -> str:
        """Return one module source string, reusing earlier reads in this cache."""
        key = _cache_key_for_path(path)
        cached_module = self._modules.get(key)
        if cached_module is not None:
            return cached_module.source
        cached_source = self._sources.get(key)
        if cached_source is not None:
            return cached_source
        source = read_text(path, encoding='utf-8')
        self._sources[key] = source
        return source

    def source_matches_tokens(
        self,
        path: Path,
        *,
        contains_any: Iterable[str] = (),
        contains_all: Iterable[str] = (),
    ) -> bool:
        """Return whether one module source satisfies token containment constraints."""
        any_tokens = tuple(contains_any)
        all_tokens = tuple(contains_all)
        key = _cache_key_for_path(path)
        hits = self._source_token_hits.setdefault(key, {})
        unresolved_tokens = [
            token for token in dict.fromkeys(all_tokens + any_tokens) if token not in hits
        ]
        if unresolved_tokens:
            source = self.source(path)
            for token in unresolved_tokens:
                hits[token] = token in source
        if all_tokens and not all(hits[token] for token in all_tokens):
            return False
        return not any_tokens or any(hits[token] for token in any_tokens)

    def source_contains(self, path: Path, token: str) -> bool:
        """Return whether one module source contains a token, caching the answer."""
        return self.source_matches_tokens(path, contains_all=(token,))

    def source_contains_any(self, path: Path, tokens: Iterable[str]) -> bool:
        """Return whether one module source contains any token."""
        return self.source_matches_tokens(path, contains_any=tokens)

    def source_contains_all(self, path: Path, tokens: Iterable[str]) -> bool:
        """Return whether one module source contains every token."""
        return self.source_matches_tokens(path, contains_all=tokens)

    def repo_python_paths(
        self,
        rel_roots: Iterable[Path],
        *,
        include_extensionless_roots: Iterable[Path] = (),
    ) -> Tuple[Path, ...]:
        """Return cached repo Python paths for one governed root set."""
        root_tokens = tuple(str(Path(item)) for item in rel_roots)
        extensionless_tokens = tuple(str(Path(item)) for item in include_extensionless_roots)
        key = (root_tokens, extensionless_tokens)
        cached = self._path_sets.get(key)
        if cached is not None:
            return cached
        paths = tuple(
            iter_repo_python_paths(
                self._root,
                tuple(Path(item) for item in root_tokens),
                include_extensionless_roots=tuple(Path(item) for item in extensionless_tokens),
            )
        )
        self._path_sets[key] = paths
        return paths


def has_python_shebang(path: Path) -> bool:
    """Return whether one file starts with any Python shebang."""
    try:
        with open_text(path, encoding='utf-8') as handle:
            first_line = handle.readline()
    except OSError:
        return False
    shebang = str(first_line or '').strip().lower()
    return shebang.startswith('#!') and 'python' in shebang


def iter_python_module_paths(
    base: Path,
    *,
    include_extensionless_python: bool = False,
) -> Iterator[Path]:
    """Yield Python modules under one base directory."""
    yield from sorted(base.rglob('*.py'))
    if not include_extensionless_python:
        return
    for path in sorted(base.rglob('*')):
        if not path.is_file() or path.suffix:
            continue
        if has_python_shebang(path):
            yield path


def iter_repo_python_paths(
    root: Path,
    rel_roots: Iterable[Path],
    *,
    include_extensionless_roots: Iterable[Path] = (),
) -> Iterator[Path]:
    """Yield repo-rooted Python files under configured scan roots without duplicates."""
    extensionless_roots = tuple(dict.fromkeys(include_extensionless_roots))
    seen = set()
    for rel_root in rel_roots:
        yield from _iter_rel_root_python_paths(
            root,
            rel_root,
            include_extensionless_python=rel_root in extensionless_roots,
            seen=seen,
        )
    for rel_root in extensionless_roots:
        yield from _iter_rel_root_python_paths(
            root,
            rel_root,
            include_extensionless_python=True,
            seen=seen,
        )


def parse_python_module(
    root: Path, path: Path, *, source: Optional[str] = None
) -> ParsedPythonModule:
    """Parse one Python module and return its normalized metadata."""
    rel_path = path.relative_to(root)
    rel_path_text = rel_path.as_posix()
    module_source = read_text(path, encoding='utf-8') if source is None else source
    tree = ast.parse(module_source, filename=rel_path_text)
    return ParsedPythonModule(
        path=path,
        rel_path=rel_path,
        rel_path_text=rel_path_text,
        source=module_source,
        tree=tree,
    )


def collect_python_ast_issues(
    root: Path,
    *,
    target_paths: Iterable[Path],
    collector: Callable[[ParsedPythonModule], Iterable[str]],
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect issues from parsed Python modules with normalized parse-error handling."""
    issues: List[str] = []
    for path in sorted(target_paths, key=lambda item: item.as_posix()):
        rel_path = path.relative_to(root)
        rel_path_text = rel_path.as_posix()
        try:
            module = (
                module_cache.parse(path)
                if module_cache is not None
                else parse_python_module(root, path)
            )
            issues.extend(collector(module))
        except FileNotFoundError:
            continue
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _cache_key_for_path(path: Path) -> Path:
    """Return a stable cache key without resolving already absolute repo paths."""
    return path if path.is_absolute() else path.resolve()


def _iter_rel_root_python_paths(
    root: Path,
    rel_root: Path,
    *,
    include_extensionless_python: bool,
    seen: set,
) -> Iterator[Path]:
    base = root / rel_root
    if not base.is_dir():
        return
    for path in iter_python_module_paths(
        base,
        include_extensionless_python=include_extensionless_python,
    ):
        rel_path = path.relative_to(root)
        if rel_path in seen:
            continue
        seen.add(rel_path)
        yield path
