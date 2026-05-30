"""Markdown reference-label validation runtime.

Responsibility: keep visible Markdown link text semantic instead of placeholder-based.
Usage: imported by ``di_effect_tooling.docs.checks.commands.content`` command bindings.
Boundary: check-specific validation only; shared scan and cache helpers live in docs quality runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.docs.content.runtime as content_runtime
import di_effect_tooling.docs.quality.markdown.cache as markdown_check_cache
import di_effect_tooling.docs.quality.scan_runtime as scan_runtime
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.repo.runtime.markdown.reference_labels import (
    DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.runtime.markdown.reference_labels import ReferenceLabelPolicy
from di_effect_tooling.repo.runtime.markdown.reference_labels import (
    collect_reference_label_line_findings,
)
from di_effect_tooling.repo.runtime.markdown.reference_labels import load_reference_label_policy
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = Path()
DEFAULT_INCLUDE_ARCHIVE = content_runtime.DEFAULT_INCLUDE_ARCHIVE
DEFAULT_INCLUDE_TRANSLATION_BACKUP = content_runtime.DEFAULT_INCLUDE_TRANSLATION_BACKUP
DEFAULT_EXCLUDE_DIRS = content_runtime.DEFAULT_EXCLUDE_DIRS
DEFAULT_ONLY_READMES = content_runtime.DEFAULT_ONLY_READMES
DEFAULT_REDIRECTS = content_runtime.DEFAULT_REDIRECTS
DEFAULT_BASELINE = content_runtime.DEFAULT_BASELINE
DEFAULT_REGISTRY = content_runtime.DEFAULT_REGISTRY
REFERENCE_LABEL_POLICY_PATH = DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH
_CHECK_TITLE = 'Markdown reference-label validation'

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run this content validation scan."""
    root = repo_root()
    policy = load_reference_label_policy(root)
    paths = _selected_reference_label_paths(getattr(args, 'paths', None), root=root)
    include_archive = bool(getattr(args, 'include_archive', DEFAULT_INCLUDE_ARCHIVE))
    cache_spec = markdown_check_cache.cache_spec_for_key(
        markdown_check_cache.KEY_MARKDOWN_REFERENCE_LABELS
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
                extra_input_paths=(Path(__file__), REFERENCE_LABEL_POLICY_PATH),
            ),
            collect_issues=lambda: _collect_reference_label_findings(
                paths,
                policy=policy,
                include_archive=include_archive,
            ),
            hint=_fix_hint(policy),
            value=getattr(args, 'cache', None),
            path_value=getattr(args, 'cache_path', None),
        )
    return scan_runtime.emit_findings(
        _CHECK_TITLE,
        _collect_reference_label_findings(paths, policy=policy, include_archive=include_archive),
        hint=_fix_hint(policy),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_reference_label_findings(
    paths: Sequence[Path],
    *,
    policy: ReferenceLabelPolicy | None = None,
    root: Path | None = None,
    include_archive: bool = DEFAULT_INCLUDE_ARCHIVE,
) -> list[str]:
    active_policy = _default_reference_label_policy() if policy is None else policy
    active_root = repo_root() if root is None else root
    findings: list[str] = []
    for path in paths:
        if not include_archive and _is_archived_path(path, policy=active_policy):
            continue
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        findings.extend(
            collect_reference_label_line_findings(
                path,
                lines,
                policy=active_policy,
                root=active_root,
            )
        )
    return findings


def _selected_reference_label_paths(
    paths: Sequence[Path | str] | None,
    *,
    root: Path | None = None,
) -> list[Path]:
    return scan_runtime.selected_markdown_paths(paths, default_root=DEFAULT_ROOT, root=root)


def _is_archived_path(path: Path, *, policy: ReferenceLabelPolicy | None = None) -> bool:
    active_policy = _default_reference_label_policy() if policy is None else policy
    return any(part in active_policy.archive_path_segments for part in path.parts)


def _default_reference_label_policy() -> ReferenceLabelPolicy:
    return load_reference_label_policy(repo_root())


def _fix_hint(policy: ReferenceLabelPolicy) -> str:
    roles = ', '.join(policy.suggested_role_labels)
    prefixes = ', '.join(policy.semantic_definition_label_prefixes)
    return (
        'Replace generic link text with a semantic role such as '
        f'{roles}, and use prefix-qualified reference keys such as '
        f'{prefixes} when configured.'
    )
