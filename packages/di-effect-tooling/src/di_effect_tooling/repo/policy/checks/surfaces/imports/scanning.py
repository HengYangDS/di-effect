"""Import-surface scanning mechanics.

Responsibility: provide governed target iteration, markdown fence extraction, and allow-context matching for import policy scans.
Usage: import from concrete import-policy scan modules such as `public` and `style`.
Boundary: shared scan mechanics only; module-specific policy decisions live in the callers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

import di_effect_tooling.repo.policy.contracts.imports.public.loading.contracts as public_import_contracts
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import append_path_stat_tokens
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from di_effect_tooling.repo.python_ast.files import has_python_shebang
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes

# ============================================================================
# Types and Constants
# ============================================================================

_INLINE_COMMENT_SPLIT_PARTS = 2
GITHOOK_PYTHON_ENTRYPOINTS = frozenset(GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS)
TARGET_PATTERNS: object
SUPPORTED_FENCE_LANGUAGES: object
ALLOW_CONTEXT_TOKENS: object
_LAZY_ATTRIBUTE_NAMES = (
    'TARGET_PATTERNS',
    'SUPPORTED_FENCE_LANGUAGES',
    'ALLOW_CONTEXT_TOKENS',
)

# ============================================================================
# Public API
# ============================================================================


def comment_fragment(line: str) -> str:
    """Return the normalized inline comment fragment for one source line."""
    parts = line.split('#', 1)
    if len(parts) < _INLINE_COMMENT_SPLIT_PARTS:
        return ''
    return f'# {parts[1].strip()}'


def allows_context(comment_fragment_text: str, previous_line: str) -> bool:
    """Return whether surrounding text marks one import as intentionally invalid."""
    haystack = '\n'.join(part for part in (previous_line, comment_fragment_text) if part)
    return any(token in haystack for token in _allow_context_tokens())


def iter_supported_targets(root: Path, paths: Sequence[str] = ()) -> Iterable[Path]:
    """Yield unique supported target files in deterministic order."""
    candidates: List[Path] = []
    seen: Set[str] = set()
    for raw_path in _raw_target_paths(root, paths):
        path = raw_path if raw_path.is_absolute() else root / raw_path
        if path.is_dir():
            for nested in _iter_supported_directory_targets(root, path):
                _append_unique_target(
                    root=root,
                    candidate=nested,
                    seen_rel_paths=seen,
                    resolved_targets=candidates,
                )
            continue
        if not path.is_file():
            continue
        _append_unique_target(
            root=root,
            candidate=path,
            seen_rel_paths=seen,
            resolved_targets=candidates,
        )
    return sorted(candidates)


def iter_supported_markdown_blocks(text: str) -> Iterable[Tuple[str, List[Tuple[int, str]]]]:
    """Yield supported markdown code-fence blocks with original line numbers."""
    supported_fence_languages = _supported_fence_languages()
    in_fence = False
    active_language = ''
    block: List[Tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.startswith('```'):
            if in_fence and active_language in supported_fence_languages:
                yield active_language, list(block)
            if in_fence:
                in_fence = False
                active_language = ''
                block = []
                continue
            in_fence = True
            active_language = line[3:].strip().lower()
            block = []
            continue
        if in_fence and active_language in supported_fence_languages:
            block.append((line_no, line))
    if in_fence and active_language in supported_fence_languages and block:
        yield active_language, block


def compute_supported_targets_fingerprint(
    root: Path,
    paths: Sequence[str] = (),
    *,
    cache_key: str,
    cache_version: int,
    extra_paths: Sequence[Path] = (),
) -> Optional[str]:
    """Return a stat fingerprint for supported import-scan inputs."""
    targets = tuple(iter_supported_targets(root, paths))
    tokens = [f'{cache_key}:v{cache_version}']
    tokens.append('scope:' + '\0'.join(str(path) for path in paths))
    fingerprint_inputs = [Path(__file__).resolve()]
    fingerprint_inputs.extend(_resolve_fingerprint_path(root, path) for path in extra_paths)
    if not append_path_stat_tokens(tokens, fingerprint_inputs):
        return None
    if not targets:
        tokens.append('targets:none')
        return fingerprint_tokens(tokens)
    if not append_path_stat_tokens(tokens, sorted(path.resolve() for path in targets)):
        return None
    return fingerprint_tokens(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


def _target_patterns() -> Tuple[str, ...]:
    return tuple(
        str(pattern) for pattern in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_TARGETS
    )


def _supported_fence_languages() -> frozenset:
    return frozenset(
        str(lang).strip().lower()
        for lang in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES
    )


def _allow_context_tokens() -> Tuple[str, ...]:
    return tuple(
        str(token).strip().lower()
        for token in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS
    )


def _is_supported_target(path: Path, rel_path: str) -> bool:
    if path.suffix in {'.md', '.py'}:
        return True
    return rel_path in GITHOOK_PYTHON_ENTRYPOINTS and has_python_shebang(path)


def _raw_target_paths(root: Path, paths: Sequence[str]) -> List[Path]:
    if paths:
        return [Path(item) for item in paths if str(item).strip()]
    raw_paths: List[Path] = []
    for pattern in _target_patterns():
        raw_paths.extend(root.glob(pattern))
    return raw_paths


def _iter_supported_directory_targets(root: Path, directory: Path) -> Iterable[Path]:
    for nested in sorted(directory.rglob('*')):
        if not nested.is_file():
            continue
        rel = nested.relative_to(root).as_posix()
        if _is_supported_target(nested, rel):
            yield nested


def _append_unique_target(
    *,
    root: Path,
    candidate: Path,
    seen_rel_paths: Set[str],
    resolved_targets: List[Path],
) -> None:
    rel = candidate.relative_to(root).as_posix()
    if rel in seen_rel_paths or not _is_supported_target(candidate, rel):
        return
    seen_rel_paths.add(rel)
    resolved_targets.append(candidate)


def _resolve_fingerprint_path(root: Path, path: Path) -> Path:
    return path if path.is_absolute() else root / path


# ============================================================================
# Module State
# ============================================================================

_default_scan_values = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_ATTRIBUTE_NAMES,
    values_loader=lambda: {
        'TARGET_PATTERNS': _target_patterns(),
        'SUPPORTED_FENCE_LANGUAGES': _supported_fence_languages(),
        'ALLOW_CONTEXT_TOKENS': _allow_context_tokens(),
    },
)
