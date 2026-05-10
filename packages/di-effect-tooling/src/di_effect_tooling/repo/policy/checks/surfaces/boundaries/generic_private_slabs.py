"""Generic private-slab issue collection.

Responsibility: detect placeholder private modules that are not truly shared across production
consumers.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection only; no CLI bootstrap or terminal report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections import defaultdict
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.paths import existing_files
from di_effect_stdlib.io.paths import stable_paths
from di_effect_tooling.repo.policy.contracts.fingerprint import compute_path_fingerprint
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from di_effect_tooling.repo.python_ast.files import parse_python_module

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Generic private slabs'
CHECK_HINT = (
    'merge placeholder private slabs such as _shared.py and _support.py into semantic owner '
    'modules; true shared kernels must use semantic domain names rather than generic private names'
)
CACHE_ENV = 'DI_EFFECT_GENERIC_PRIVATE_SLABS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_GENERIC_PRIVATE_SLABS_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'generic_private_slabs.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/generic_private_slabs.json')
_SCAN_ROOTS = (
    Path('packages'),
    Path('tools'),
    Path('examples'),
    Path('.githooks'),
)
_GENERIC_PRIVATE_STEMS = frozenset(
    {
        '_common',
        '_helper',
        '_helpers',
        '_runtime',
        '_shared',
        '_support',
        '_utility',
        '_utils',
    }
)
_GITHOOK_MODULE_ROOT = '_githooks'

# ============================================================================
# Public API
# ============================================================================


def collect_generic_private_slab_issues(root: Path) -> List[str]:
    """Collect placeholder private modules that are not truly shared."""
    records = _index_modules(root)
    candidates = {
        record.module: record
        for record in records.values()
        if _is_generic_private_candidate(record.rel_path_text)
    }
    candidate_modules_by_head = _index_candidate_modules_by_head(candidates)
    consumers = {module: set() for module in candidates}
    issues: List[str] = []
    for record in records.values():
        try:
            parsed = parse_python_module(root, record.path)
        except (FileNotFoundError, OSError, SyntaxError) as exc:
            issues.append(f'{record.rel_path_text}: parse error: {exc}')
            continue
        for candidate_module in _iter_imported_candidate_modules(
            parsed.tree,
            record=record,
            candidates_by_head=candidate_modules_by_head,
        ):
            if candidate_module == record.module:
                continue
            consumers[candidate_module].add(record.rel_path_text)
    for module_name, record in sorted(candidates.items(), key=lambda item: item[1].rel_path_text):
        production_consumers = tuple(sorted(consumers.get(module_name, ())))
        issues.append(
            _issue_for_candidate(
                record.rel_path_text,
                production_consumers=production_consumers,
            )
        )
    return issues


def compute_generic_private_slab_fingerprint(root: Path) -> Optional[str]:
    """Return a fingerprint for full-scope generic private-slab inputs."""
    paths = _generic_private_slab_fingerprint_paths(root)
    scope_fingerprint = compute_path_fingerprint(paths)
    if not scope_fingerprint:
        return None
    return digest_tokens(('generic_private_slabs', str(CACHE_VERSION), scope_fingerprint))


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _IndexedModule:
    """One indexed Python module for generic private-slab inspection."""

    path: Path
    rel_path_text: str
    module: str
    is_package_boundary: bool


def _index_modules(root: Path) -> Dict[str, _IndexedModule]:
    records: Dict[str, _IndexedModule] = {}
    for rel_root in _SCAN_ROOTS:
        for path in iter_repo_python_paths(root, [rel_root]):
            rel_path_text = path.relative_to(root).as_posix()
            module_token = _module_token_for_rel_path(rel_path_text)
            if module_token is None:
                continue
            records[rel_path_text] = _IndexedModule(
                path=path,
                rel_path_text=rel_path_text,
                module=module_token,
                is_package_boundary=path.name == '__init__.py',
            )
    return dict(sorted(records.items(), key=lambda item: item[0]))


def _generic_private_slab_fingerprint_paths(root: Path) -> Tuple[Path, ...]:
    return existing_files(
        (
            *stable_paths(iter_repo_python_paths(root, _SCAN_ROOTS)),
            Path(__file__),
        )
    )


def _module_token_for_rel_path(rel_path_text: str) -> Optional[str]:
    if rel_path_text.startswith('packages/') and '/src/' not in rel_path_text:
        return None
    token = rel_path_text
    if rel_path_text.startswith('packages/'):
        token = rel_path_text.split('/src/', 1)[1]
    elif rel_path_text.startswith('.githooks/'):
        token = '{}/{}'.format(_GITHOOK_MODULE_ROOT, rel_path_text[len('.githooks/') :])
    if token.endswith('/__init__.py'):
        token = token[: -len('/__init__.py')]
    elif token.endswith('.py'):
        token = token[:-3]
    token = token.replace('/', '.')
    return token or None


def _is_generic_private_candidate(rel_path_text: str) -> bool:
    if rel_path_text.startswith('tests/'):
        return False
    path = Path(rel_path_text)
    if path.name == '__init__.py':
        return False
    return path.stem in _GENERIC_PRIVATE_STEMS


def _index_candidate_modules_by_head(
    candidates: Dict[str, _IndexedModule],
) -> Dict[str, Tuple[str, ...]]:
    grouped: Dict[str, List[str]] = defaultdict(list)
    for module_name in candidates:
        head = module_name.split('.', 1)[0]
        grouped[head].append(module_name)
    return {
        head: tuple(sorted(names, key=lambda item: (len(item), item), reverse=True))
        for head, names in grouped.items()
    }


def _iter_imported_candidate_modules(
    tree: ast.AST,
    *,
    record: _IndexedModule,
    candidates_by_head: Dict[str, Tuple[str, ...]],
) -> Iterable[str]:
    seen: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield from _match_candidate_modules(
                    alias.name,
                    candidates_by_head=candidates_by_head,
                    seen=seen,
                )
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        base_module = _resolve_import_from_base(record=record, node=node)
        if not base_module:
            continue
        yield from _match_candidate_modules(
            base_module,
            candidates_by_head=candidates_by_head,
            seen=seen,
        )
        for alias in node.names:
            if alias.name == '*':
                continue
            yield from _match_candidate_modules(
                f'{base_module}.{alias.name}',
                candidates_by_head=candidates_by_head,
                seen=seen,
            )


def _match_candidate_modules(
    token: str,
    *,
    candidates_by_head: Dict[str, Tuple[str, ...]],
    seen: Set[str],
) -> Iterable[str]:
    if not token:
        return ()
    head = token.split('.', 1)[0]
    for candidate in candidates_by_head.get(head, ()):
        if candidate in seen:
            continue
        if token == candidate or token.startswith(candidate + '.'):
            seen.add(candidate)
            yield candidate


def _resolve_import_from_base(
    *,
    record: _IndexedModule,
    node: ast.ImportFrom,
) -> Optional[str]:
    if node.level:
        source_parts = record.module.split('.')
        drop = node.level - 1 if record.is_package_boundary else node.level
        parent_size = len(source_parts) - drop
        if parent_size <= 0:
            return None
        base_parts = source_parts[:parent_size]
        if node.module:
            base_parts.extend(str(node.module).split('.'))
        return '.'.join(base_parts) or None
    if node.module:
        return str(node.module)
    return None


def _issue_for_candidate(
    rel_path_text: str,
    *,
    production_consumers: Sequence[str],
) -> str:
    slab_name = Path(rel_path_text).name
    if not production_consumers:
        return (
            f'{rel_path_text}: generic private slab `{slab_name}` has no production consumers; delete it or merge it '
            'into the semantic owner module'
        )
    if len(production_consumers) > 1:
        preview = ', '.join(f'`{consumer}`' for consumer in production_consumers[:3])
        if len(production_consumers) > 3:  # noqa: PLR2004
            preview = f'{preview}, ...'
        return (
            f'{rel_path_text}: generic private slab `{slab_name}` has {len(production_consumers)} '
            f'production consumers ({preview}); rename it to a semantic shared owner or split helpers '
            'into concrete owners'
        )
    consumer = production_consumers[0]
    return (
        f'{rel_path_text}: generic private slab `{slab_name}` has 1 production consumer (`{consumer}`); merge it into that '
        'owner or promote a real shared kernel under a semantic domain name'
    )
