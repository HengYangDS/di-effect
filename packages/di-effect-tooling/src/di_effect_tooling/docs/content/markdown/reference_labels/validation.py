"""Markdown reference-label validation runtime.

Responsibility: keep visible Markdown link text semantic instead of placeholder-based.
Usage: imported by ``di_effect_tooling.docs.checks.commands.content`` command bindings.
Boundary: check-specific validation only; shared scan and cache helpers live in docs quality runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.docs.content.runtime as content_runtime
import di_effect_tooling.docs.quality.markdown.cache as markdown_check_cache
import di_effect_tooling.docs.quality.scan_runtime as scan_runtime
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.repo.docs.content.native_markdown import (
    DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.docs.content.native_markdown import ReferenceLabelPolicy
from di_effect_tooling.repo.docs.content.native_markdown import load_reference_label_policy
from di_effect_tooling.repo.runtime.markdown.fences import update_fence_state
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
_LINK_RE = re.compile(r'(?<!!)\[(?P<label>[^\]\n]+)\](?:\[[^\]\n]*\]|\([^\n)]*\))')

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run this content validation scan."""
    root = repo_root()
    policy = load_reference_label_policy(root)
    paths = _selected_reference_label_paths(getattr(args, 'paths', None), root=root)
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
            collect_issues=lambda: _collect_reference_label_findings(paths, policy=policy),
            hint=_fix_hint(policy),
            value=getattr(args, 'cache', None),
            path_value=getattr(args, 'cache_path', None),
        )
    return scan_runtime.emit_findings(
        _CHECK_TITLE,
        _collect_reference_label_findings(paths, policy=policy),
        hint=_fix_hint(policy),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_reference_label_findings(
    paths: Sequence[Path],
    *,
    policy: ReferenceLabelPolicy | None = None,
) -> list[str]:
    active_policy = _default_reference_label_policy() if policy is None else policy
    findings: list[str] = []
    for path in paths:
        if _is_archived_path(path, policy=active_policy):
            continue
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        findings.extend(_collect_line_findings(path, lines, policy=active_policy))
    return findings


def _selected_reference_label_paths(
    paths: Sequence[Path | str] | None,
    *,
    root: Path | None = None,
) -> list[Path]:
    return scan_runtime.selected_markdown_paths(paths, default_root=DEFAULT_ROOT, root=root)


def _collect_line_findings(
    path: Path,
    lines: Sequence[str],
    *,
    policy: ReferenceLabelPolicy | None = None,
) -> list[str]:
    active_policy = _default_reference_label_policy() if policy is None else policy
    findings: list[str] = []
    fence = None
    fence_len = 0
    for line_no, line in enumerate(lines, start=1):
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            continue
        code_spans = _inline_code_spans(line)
        for match in _LINK_RE.finditer(line):
            if _inside_spans(match.start(), code_spans):
                continue
            label = _normalize_label(match.group('label'))
            if label in active_policy.generic_labels:
                findings.append(f'{path}:{line_no}: replace generic link label "{label}"')
    return findings


def _normalize_label(label: str) -> str:
    normalized = label.strip().strip('`*_').strip()
    return re.sub(r'\s+', ' ', normalized).casefold()


def _is_archived_path(path: Path, *, policy: ReferenceLabelPolicy | None = None) -> bool:
    active_policy = _default_reference_label_policy() if policy is None else policy
    return any(part in active_policy.archive_path_segments for part in path.parts)


def _inline_code_spans(line: str) -> tuple[tuple[int, int], ...]:
    spans: list[tuple[int, int]] = []
    index = 0
    while index < len(line):
        if line[index] != '`':
            index += 1
            continue
        marker_end = index
        while marker_end < len(line) and line[marker_end] == '`':
            marker_end += 1
        marker = line[index:marker_end]
        closing = line.find(marker, marker_end)
        if closing == -1:
            break
        spans.append((index, closing + len(marker)))
        index = closing + len(marker)
    return tuple(spans)


def _inside_spans(index: int, spans: Sequence[tuple[int, int]]) -> bool:
    return any(start <= index < end for start, end in spans)


def _default_reference_label_policy() -> ReferenceLabelPolicy:
    return load_reference_label_policy(repo_root())


def _fix_hint(policy: ReferenceLabelPolicy) -> str:
    roles = ', '.join(policy.suggested_role_labels)
    return (
        'Replace generic link text with a semantic role such as '
        f'{roles}, or the concrete target name.'
    )
