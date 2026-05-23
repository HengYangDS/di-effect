"""CLI inventory docstring helpers.

Responsibility: Extract and fingerprint CLI module docstrings.
Usage: Import from inventory build, sync, and check workflows.
Boundary: Docstring parsing only; discovery and cache persistence live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_core.runtime.fingerprints.filesystem_paths import fingerprint_path_label
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.metadata.inventory.cache import _docstring_cache_get
from di_effect_tooling.cli.metadata.inventory.cache import _docstring_cache_set
from di_effect_tooling.cli.metadata.inventory.cache import _finalize_docstring_cache
from di_effect_tooling.cli.metadata.inventory.cache import _resolve_docstring_cache
from di_effect_tooling.cli.metadata.inventory.discovery import canonical_cli_command_module
from di_effect_tooling.cli.metadata.inventory.discovery import canonical_cli_docstring_source
from di_effect_tooling.cli.metadata.inventory.discovery import is_noncanonical_cli_surface
from di_effect_tooling.cli.metadata.inventory.discovery import iter_cli_command_sources
from di_effect_tooling.cli.metadata.inventory.modules import iter_cli_module_specs
from di_effect_tooling.cli.metadata.inventory.modules import resolve_cli_module_path

# ============================================================================
# Public API
# ============================================================================


def collect_cli_docstring_fingerprints(root: Path) -> list[str] | None:
    """Return docstring fingerprint tokens for CLI sources when cache is enabled."""
    cache_ctx = _resolve_docstring_cache(root)
    if cache_ctx is None:
        return None
    tokens: list[str] = []
    seen_modules = set()
    seen_doc_paths = set()
    for path in iter_cli_command_sources(root):
        if is_noncanonical_cli_surface(path):
            continue
        command_module = canonical_cli_command_module(root, path)
        if command_module in seen_modules:
            continue
        seen_modules.add(command_module)
        doc_path = canonical_cli_docstring_source(path)
        tokens.append(
            _docstring_fingerprint(
                prefix=command_module,
                root=root,
                path=doc_path,
                cache_ctx=cache_ctx,
            )
        )
        seen_doc_paths.add(doc_path)
    for spec in iter_cli_module_specs():
        doc_module = spec.get('doc_module') or spec.get('module', '')
        if not doc_module:
            continue
        doc_path = resolve_cli_module_path(root, doc_module)
        if doc_path is None or doc_path in seen_doc_paths:
            continue
        seen_doc_paths.add(doc_path)
        tokens.append(_docstring_fingerprint(root=root, path=doc_path, cache_ctx=cache_ctx))
    _finalize_docstring_cache(cache_ctx)
    return tokens


def module_docstring(
    path: Path,
    *,
    cache_ctx: dict | None = None,
) -> str:
    """Return the first sentence of one module docstring, using cache when available."""
    cached = _docstring_cache_get(path, cache_ctx)
    if cached is not None:
        return cached
    doc = _read_module_docstring(path)
    _docstring_cache_set(path, doc, cache_ctx)
    return doc


# ============================================================================
# Private Helpers
# ============================================================================


def _first_sentence(text: str) -> str:
    text = text.strip()
    if not text:
        return ''
    length = len(text)
    for idx, ch in enumerate(text):
        if ch not in {'.', '!', '?'}:
            continue
        if (
            ch == '.'
            and 0 < idx < length - 1
            and text[idx - 1].isdigit()
            and text[idx + 1].isdigit()
        ):
            continue
        if not _is_sentence_boundary(text, idx, length):
            continue
        return text[: idx + 1]
    return text


def _docstring_fingerprint(
    *,
    root: Path,
    path: Path,
    cache_ctx: dict | None,
    prefix: str | None = None,
) -> str:
    digest = digest_text(module_docstring(path, cache_ctx=cache_ctx))
    path_token = fingerprint_path_label(path, root=root)
    if prefix is not None:
        return f'{prefix}:{path_token}:{digest}'
    return f'{path_token}:{digest}'


def _is_sentence_boundary(text: str, idx: int, length: int) -> bool:
    if idx >= length - 1:
        return True
    next_char = text[idx + 1]
    if next_char.isspace():
        return True
    if next_char in {'"', "'", ')', ']', '}'}:
        if idx + 2 >= length:
            return True
        return text[idx + 2].isspace()
    return False


def _read_module_docstring(path: Path) -> str:
    try:
        text = read_text(path, encoding='utf-8')
    except OSError:
        return ''
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ''
    doc = ast.get_docstring(tree) or ''
    return _first_sentence(doc)
