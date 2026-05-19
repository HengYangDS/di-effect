"""Markdown line-break validation runtime.

Responsibility: own one concrete documentation content check surface.
Usage: imported by ``di_effect_tooling.docs.checks.commands.content`` command bindings.
Boundary: check-specific defaults and scan dispatch only; shared scan helpers live in runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.docs.content.runtime as content_runtime
import di_effect_tooling.docs.quality.markdown.cache as markdown_check_cache
import di_effect_tooling.docs.quality.scan_runtime as scan_runtime
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.docs.normalize.markdown.line_breaks import LINE_LENGTH_LIMIT
from di_effect_tooling.docs.normalize.markdown.line_breaks import normalize_markdown_line_breaks
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = content_runtime.DEFAULT_ROOT
DEFAULT_INCLUDE_ARCHIVE = content_runtime.DEFAULT_INCLUDE_ARCHIVE
DEFAULT_INCLUDE_TRANSLATION_BACKUP = content_runtime.DEFAULT_INCLUDE_TRANSLATION_BACKUP
DEFAULT_EXCLUDE_DIRS = content_runtime.DEFAULT_EXCLUDE_DIRS
DEFAULT_ONLY_READMES = content_runtime.DEFAULT_ONLY_READMES
DEFAULT_REDIRECTS = content_runtime.DEFAULT_REDIRECTS
DEFAULT_BASELINE = content_runtime.DEFAULT_BASELINE
DEFAULT_REGISTRY = content_runtime.DEFAULT_REGISTRY
_CHECK_TITLE = 'Markdown line-break validation'
_FIX_HINT = 'Run di-effect docs normalize markdown line-breaks on the reported paths.'

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run this content validation scan."""
    root = repo_root()
    paths = scan_runtime.selected_markdown_paths(getattr(args, 'paths', None))
    cache_spec = markdown_check_cache.cache_spec_for_key(
        markdown_check_cache.KEY_MARKDOWN_LINE_BREAKS
    )
    if cache_spec is not None:
        return run_fingerprint_issue_check(
            title=_CHECK_TITLE,
            root=root,
            cache_env=cache_spec.cache_env,
            cache_path_env=cache_spec.cache_path_env,
            default_path=cache_spec.default_path,
            cache_version=cache_spec.version,
            cache_key=cache_spec.key,
            fingerprint_provider=lambda: markdown_check_cache.compute_markdown_check_fingerprint(
                root,
                key=cache_spec.key,
                selected_paths=paths,
                raw_paths=getattr(args, 'paths', None) or (),
                option_tokens=markdown_check_cache.option_tokens_for_args(args),
                extra_input_paths=(Path(__file__),),
            ),
            collect_issues=lambda: _collect_line_break_findings(paths),
            hint=_FIX_HINT,
            value=getattr(args, 'cache', None),
            path_value=getattr(args, 'cache_path', None),
        )
    return scan_runtime.emit_findings(
        _CHECK_TITLE,
        _collect_line_break_findings(paths),
        hint=_FIX_HINT,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_line_break_findings(paths: Sequence[Path]) -> list[str]:
    findings = []
    for path in paths:
        try:
            text = read_text(path, encoding='utf-8')
        except OSError:
            continue
        _normalized, changed = normalize_markdown_line_breaks(
            text,
            line_length=LINE_LENGTH_LIMIT,
        )
        if changed:
            findings.append(f'{path}: needs line-break normalization')
    return findings
