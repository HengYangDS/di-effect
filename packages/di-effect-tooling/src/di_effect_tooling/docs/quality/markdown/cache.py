"""Markdown check cache primitives.

Responsibility: fingerprint selected Markdown check inputs for success-only caches.
Usage: import from documentation check runtimes and policy preflight probes.
Boundary: cache metadata and fingerprints only; check-specific validation stays in callers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from attrs import frozen

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import append_path_content_tokens
from di_effect_tooling.repo.paths.resolution import resolve_repo_path

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_VERSION = 1
KEY_MARKDOWN_LINE_BREAKS = 'markdown-line-breaks'
KEY_MARKDOWN_MDFORMAT = 'markdown-mdformat'
KEY_MARKDOWN_FORMAT = 'markdown-format'
KEY_MARKDOWN_MATH_FORMULAS = 'markdown-math-formulas'
KEY_MARKDOWN_REFERENCE_LABELS = 'markdown-reference-labels'
KEY_MARKDOWN_STRUCTURE = 'markdown-structure'
KEY_MARKDOWN_LINT = 'markdown-lint'
KEY_MERMAID_RENDER = 'mermaid-render'
KEY_SSOT_METADATA = 'ssot-metadata'
KEY_VERSION_HISTORY = 'version-history'


@frozen
class _MarkdownCheckCacheSpec:
    key: str
    cache_env: str
    cache_path_env: str
    default_path: Path
    version: int = CACHE_VERSION


# ============================================================================
# Public API
# ============================================================================


def cache_spec_for_key(key: str) -> _MarkdownCheckCacheSpec | None:
    """Return the declared cache binding for one Markdown check key."""
    return _CACHE_SPECS.get(str(key))


def cache_key_for_simple_scan(title: str, args: object) -> str | None:
    """Return the Markdown cache key for a simple-scan check."""
    if title == 'Markdown conventions':
        return (
            KEY_MARKDOWN_MDFORMAT
            if bool(getattr(args, 'include_ssot', False))
            else KEY_MARKDOWN_FORMAT
        )
    return _TITLE_KEYS.get(str(title))


def compute_markdown_check_fingerprint(
    root: Path,
    *,
    key: str,
    selected_paths: Sequence[Path],
    raw_paths: Sequence[object] = (),
    option_tokens: Sequence[str] = (),
    extra_input_paths: Sequence[Path] = (),
) -> str | None:
    """Return a content fingerprint for one Markdown check input scope."""
    tokens = [
        f'key:{key}',
        f'version:{CACHE_VERSION}',
        'raw:' + '\0'.join(_normalize_raw_path(path) for path in raw_paths),
    ]
    tokens.extend(f'option:{token}' for token in option_tokens)
    input_paths = [
        _resolve_input_path(root, path)
        for path in (*_COMMON_INPUT_PATHS, *tuple(extra_input_paths))
    ]
    if not append_path_content_tokens(tokens, input_paths, root=root):
        return None
    if selected_paths and not append_path_content_tokens(
        tokens,
        sorted(path.resolve() for path in selected_paths),
        root=root,
    ):
        return None
    if not selected_paths:
        tokens.append('selected:none')
    return fingerprint_tokens(tokens)


def option_tokens_for_args(args: object) -> tuple[str, ...]:
    """Return stable cache option tokens for a prepared Markdown check namespace."""
    tokens = [
        f'{name}={getattr(args, name)}'
        for name in (
            'check',
            'include_ssot',
            'include_archive',
            'scan_all',
            'warn_only',
            'root',
            'lint_config',
            'config',
        )
        if hasattr(args, name)
    ]
    return tuple(tokens)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_raw_path(path: object) -> str:
    return Path(str(path)).as_posix()


def _resolve_input_path(root: Path, path: Path) -> Path:
    return resolve_repo_path(root, path.as_posix())


# ============================================================================
# Module State
# ============================================================================

_CACHE_SPECS: Mapping[str, _MarkdownCheckCacheSpec] = {
    KEY_MARKDOWN_LINE_BREAKS: _MarkdownCheckCacheSpec(
        KEY_MARKDOWN_LINE_BREAKS,
        'DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE',
        'DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE_PATH',
        Path('var/cache/docs/markdown_line_breaks.json'),
    ),
    KEY_MARKDOWN_MDFORMAT: _MarkdownCheckCacheSpec(
        KEY_MARKDOWN_MDFORMAT,
        'DI_EFFECT_MDFORMAT_CACHE',
        'DI_EFFECT_MDFORMAT_CACHE_PATH',
        Path('var/cache/docs/markdown_mdformat.json'),
    ),
    KEY_MARKDOWN_FORMAT: _MarkdownCheckCacheSpec(
        KEY_MARKDOWN_FORMAT,
        'DI_EFFECT_MARKDOWN_FORMAT_CACHE',
        'DI_EFFECT_MARKDOWN_FORMAT_CACHE_PATH',
        Path('var/cache/docs/markdown_format.json'),
    ),
    KEY_MARKDOWN_MATH_FORMULAS: _MarkdownCheckCacheSpec(
        KEY_MARKDOWN_MATH_FORMULAS,
        'DI_EFFECT_MARKDOWN_MATH_FORMULAS_CACHE',
        'DI_EFFECT_MARKDOWN_MATH_FORMULAS_CACHE_PATH',
        Path('var/cache/docs/markdown_math_formulas.json'),
    ),
    KEY_MARKDOWN_REFERENCE_LABELS: _MarkdownCheckCacheSpec(
        KEY_MARKDOWN_REFERENCE_LABELS,
        'DI_EFFECT_MARKDOWN_REFERENCE_LABELS_CACHE',
        'DI_EFFECT_MARKDOWN_REFERENCE_LABELS_CACHE_PATH',
        Path('var/cache/docs/markdown_reference_labels.json'),
    ),
    KEY_MARKDOWN_STRUCTURE: _MarkdownCheckCacheSpec(
        KEY_MARKDOWN_STRUCTURE,
        'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE',
        'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE_PATH',
        Path('var/cache/docs/markdown_structure.json'),
    ),
    KEY_MARKDOWN_LINT: _MarkdownCheckCacheSpec(
        KEY_MARKDOWN_LINT,
        'DI_EFFECT_MARKDOWN_LINT_CACHE',
        'DI_EFFECT_MARKDOWN_LINT_CACHE_PATH',
        Path('var/cache/docs/markdown_lint.json'),
    ),
    KEY_MERMAID_RENDER: _MarkdownCheckCacheSpec(
        KEY_MERMAID_RENDER,
        'DI_EFFECT_MERMAID_RENDER_CACHE',
        'DI_EFFECT_MERMAID_RENDER_CACHE_PATH',
        Path('var/cache/docs/mermaid_render.json'),
    ),
    KEY_SSOT_METADATA: _MarkdownCheckCacheSpec(
        KEY_SSOT_METADATA,
        'DI_EFFECT_SSOT_METADATA_CACHE',
        'DI_EFFECT_SSOT_METADATA_CACHE_PATH',
        Path('var/cache/docs/ssot_metadata.json'),
    ),
    KEY_VERSION_HISTORY: _MarkdownCheckCacheSpec(
        KEY_VERSION_HISTORY,
        'DI_EFFECT_VERSION_HISTORY_CACHE',
        'DI_EFFECT_VERSION_HISTORY_CACHE_PATH',
        Path('var/cache/docs/version_history.json'),
    ),
}
_TITLE_KEYS: Mapping[str, str] = {
    'Markdown lint': KEY_MARKDOWN_LINT,
    'Markdown math-formula validation': KEY_MARKDOWN_MATH_FORMULAS,
    'Markdown reference-label validation': KEY_MARKDOWN_REFERENCE_LABELS,
    'Markdown structure validation': KEY_MARKDOWN_STRUCTURE,
    'Mermaid render': KEY_MERMAID_RENDER,
    'SSOT metadata': KEY_SSOT_METADATA,
    'Version history': KEY_VERSION_HISTORY,
}
_CACHE_MODULE_PATH = Path(__file__).resolve()
_DOCS_QUALITY_DIR = _CACHE_MODULE_PATH.parents[1]
_DOCS_PACKAGE_DIR = _CACHE_MODULE_PATH.parents[2]
_COMMON_INPUT_PATHS = (
    _DOCS_QUALITY_DIR / 'scan_runtime.py',
    _DOCS_PACKAGE_DIR / 'runtime/paths.py',
    _CACHE_MODULE_PATH,
)
