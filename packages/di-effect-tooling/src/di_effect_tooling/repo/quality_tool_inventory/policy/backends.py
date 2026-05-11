"""Principle backend normalization and evidence rules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.quality_tool_inventory.surface_paths import residue_path_to_module_token
from di_effect_tooling.repo.quality_tool_inventory.text import safe_string
from di_effect_tooling.repo.runtime.surface_registry.projection import (
    canonical_surface_module_source_path,
)
from di_effect_tooling.repo.runtime.surface_registry.projection import canonical_surface_source_path

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_SOURCE_ROOTS = ('packages/di-effect-cli/src/', 'packages/di-effect-tooling/src/')
_PYTHON_MAIN_BASENAMES = {'__main__.py', 'main.py'}
_BACKEND_RULE_SPECS = {
    'diff-coverage': (
        '',
        '',
        '.config/tooling/repo/diff_coverage.toml|packages/di-effect-tooling/src/di_effect_tooling/repo/ci/quality/cli/advisory.py',
    ),
    'deptry': (
        '',
        'packages/di-effect-tooling/src/di_effect_tooling/lint/cli/deptry.py',
        '.config/tooling/repo/deptry.toml',
    ),
    'docs-generator': (
        'docs.build|docs.inventory.sync|docs.inventory.check|repo.quality-inventory.generate|repo.quality-inventory.check',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory.py|packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory_check.py',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/cli/build.py|packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory.py|packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory_check.py|packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/generate.py|packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/coverage.py',
    ),
    'governance-policy': (
        'repo.check.governance.principle-coverage|repo.check.governance.principle-registry|repo.check.governance.retired-terms|policy.run',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/authority/principles.py|packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/retired_terms.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py|packages/di-effect-tooling/src/di_effect_tooling/repo/policy/metadata.py|.config/tooling/repo/meta/principles.toml|.config/tooling/repo/meta/vocabulary.toml',
    ),
    'import-linter': (
        '',
        'packages/di-effect-tooling/src/di_effect_tooling/lint/cli/import_linter.py',
        '.config/lint/python/import-linter.ini',
    ),
    'mypy': (
        '',
        'packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py',
        'packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__init__.py',
    ),
    'pip-audit': (
        '',
        'packages/di-effect-tooling/src/di_effect_tooling/lint/cli/pip_audit.py',
        '',
    ),
    'pytest': (
        'test.changed|test.matrix|test.run|tests',
        '',
        'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py|packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py|packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/cli/run.py',
    ),
    'pytest-benchmark': (
        'benchmarks|test.benchmarks|test.benchmark.baseline|test.benchmark.compare',
        '',
        'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmarks.py|packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py|packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py|tests/benchmarks/conftest.py',
    ),
    'vale': (
        '',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/prose/vale.py',
        '.config/lint/prose/vale-strict.ini',
    ),
}
_PRINCIPLE_BACKEND_ROWS = {
    backend_id: tuple(tuple(token for token in column.split('|') if token) for column in spec)
    for backend_id, spec in _BACKEND_RULE_SPECS.items()
}
PRINCIPLE_BACKEND_DEFINITIONS = {
    backend_id: {'aliases': aliases, 'surface_paths': surface_paths}
    for backend_id, (aliases, surface_paths, _evidence_paths) in _PRINCIPLE_BACKEND_ROWS.items()
}
PRINCIPLE_BACKEND_PATH_EVIDENCE = {
    backend_id: tuple(dict.fromkeys((*surface_paths, *evidence_paths)))
    for backend_id, (_aliases, surface_paths, evidence_paths) in _PRINCIPLE_BACKEND_ROWS.items()
}

# ============================================================================
# Public API
# ============================================================================


def canonical_principle_backend(token: str) -> str:
    """Normalize one repo-specific tool token to a canonical backend id."""
    cleaned = _clean_token(token)
    if not cleaned:
        return ''
    for candidate in _backend_lookup_candidates(cleaned):
        alias = _PRINCIPLE_BACKEND_ALIAS_MAP.get(candidate)
        if alias:
            return alias
    return cleaned.replace('_', '-')


def backend_path_hits(root: Path, backend_id: str) -> List[str]:
    """Resolve configured repo path evidence for one backend id."""
    return sorted(
        rel_path
        for rel_path in PRINCIPLE_BACKEND_PATH_EVIDENCE.get(backend_id, ())
        if (root / rel_path).exists()
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _clean_token(value: object) -> str:
    return safe_string(value).lower().replace('\\', '/')


def _repo_source_path_module_aliases(surface_path: str) -> Set[str]:
    cleaned = canonical_surface_source_path(_clean_token(surface_path))
    if not cleaned or not cleaned.endswith('.py'):
        return set()
    module_token = residue_path_to_module_token(cleaned)
    if module_token:
        return {module_token}
    for prefix in _PACKAGE_SOURCE_ROOTS:
        if cleaned.startswith(prefix):
            module_path = cleaned[len(prefix) : -len('.py')]
            return (
                {module_path.replace('/', '.'), module_path[: -len('/__main__')].replace('/', '.')}
                if module_path.endswith('/__main__')
                else {module_path.replace('/', '.')}
            )
    return set()


def _surface_path_aliases(surface_path: str, *, basename_counts: Dict[str, int]) -> Set[str]:
    cleaned = _clean_token(surface_path)
    aliases = {
        alias
        for candidate in (cleaned, canonical_surface_source_path(cleaned))
        if candidate
        for alias in (candidate, *_repo_source_path_module_aliases(candidate))
    }
    basename = Path(cleaned).name
    if basename not in _PYTHON_MAIN_BASENAMES and basename_counts.get(basename, 0) == 1:
        aliases.add(basename)
    return aliases


def _backend_lookup_candidates(token: str) -> Tuple[str, ...]:
    canonical = canonical_surface_module_source_path(token) or canonical_surface_source_path(token)
    return tuple(
        dict.fromkeys(
            cleaned
            for candidate in (
                token,
                token.replace('_', '-'),
                Path(token).name,
                canonical,
                Path(canonical).name if canonical else '',
                *_repo_source_path_module_aliases(canonical or ''),
            )
            for cleaned in (_clean_token(candidate),)
            if cleaned
        )
    )


def _build_principle_backend_alias_map() -> Dict[str, str]:
    basename_counts: Dict[str, int] = {}
    for _backend_id, (_aliases, surface_paths, _evidence_paths) in _PRINCIPLE_BACKEND_ROWS.items():
        for surface_path in surface_paths:
            basename = Path(_clean_token(surface_path)).name
            if basename and basename not in _PYTHON_MAIN_BASENAMES:
                basename_counts[basename] = basename_counts.get(basename, 0) + 1

    rows: Dict[str, str] = {}
    for backend_id, (aliases, surface_paths, _evidence_paths) in sorted(
        _PRINCIPLE_BACKEND_ROWS.items()
    ):
        backend_aliases = {
            alias
            for token in (backend_id, *aliases)
            for cleaned in (_clean_token(token),)
            if cleaned
            for alias in (cleaned, cleaned.replace('-', '_'), cleaned.replace('_', '-'))
        }
        for surface_path in surface_paths:
            backend_aliases.update(
                _surface_path_aliases(surface_path, basename_counts=basename_counts)
            )
        for alias in sorted(backend_aliases):
            existing = rows.get(alias)
            if existing and existing != backend_id:
                msg = f'principle backend alias collision: {alias} -> {existing} / {backend_id}'
                raise ValueError(msg)
            rows[alias] = backend_id
    return rows


# ============================================================================
# Module State
# ============================================================================

_PRINCIPLE_BACKEND_ALIAS_MAP = _build_principle_backend_alias_map()
