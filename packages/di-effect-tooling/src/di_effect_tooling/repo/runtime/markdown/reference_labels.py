"""Markdown semantic reference-label primitives.

Responsibility: load semantic reference-label policy and validate visible Markdown link labels.
Usage: imported by docs content checks and repo guidance checks that share link-label semantics.
Boundary: policy loading and line scanning only; no target discovery or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import posixpath
import re
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from attrs import frozen

from di_effect_tooling.repo.runtime.markdown.fences import update_fence_state
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import load_parsed_toml_policy

# ============================================================================
# Types and Constants
# ============================================================================

MARKDOWN_LINK_LABEL_RE = re.compile(r'(?<!!)\[(?P<label>[^\]\n]+)\](?:\[[^\]\n]*\]|\([^\n)]*\))')
MARKDOWN_INLINE_LINK_RE = re.compile(r'(?<!!)\[(?P<label>[^\]\n]+)\]\((?P<target>[^\n)]*)\)')
MARKDOWN_REFERENCE_LINK_RE = re.compile(r'(?<!!)\[(?P<label>[^\]\n]+)\]\[(?P<key>[^\]\n]*)\]')
MARKDOWN_REFERENCE_KEY_RE = re.compile(r'(?<!!)\[[^\]\n]+\]\[(?P<label>[^\]\n]*)\]')
MARKDOWN_REFERENCE_DEFINITION_RE = re.compile(r'^\s*\[(?P<label>[^\]\n]+)\]:')
MARKDOWN_REFERENCE_DEFINITION_TARGET_RE = re.compile(
    r'^\s*\[(?P<label>[^\]\n]+)\]:\s*(?P<target>\S+)'
)
MARKDOWN_PROVENANCE_PREFIX_RE = re.compile(
    r'\b(?P<label>[A-Za-z][A-Za-z0-9_-]*)\s*:', re.IGNORECASE
)
MARKDOWN_LINK_TARGET_RE = re.compile(r'(?<!!)\[[^\]\n]+\](?:\[[^\]\n]*\]|\([^\n)]*\))')
MARKDOWN_PATH_LIKE_TARGET_RE = re.compile(
    r'`[^`\n]*(?:/|\.(?:md|py|toml|ya?ml|json))[^`\n]*`'
    r'|(?:^|[\s(])(?:'
    r'\.config|\.github|\.gitlab|\.githooks|docs|openspec|packages|resources|rules|skills|'
    r'system|tests|tools|var|README\.md|CHANGELOG\.md|CONTRIBUTING\.md'
    r')(?:/|[)\s.,;:]|$)'
)
DOC_NATIVE_MARKDOWN_POLICY_ENV = 'DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH'
DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_native_markdown.toml')
DOC_NATIVE_MARKDOWN_POLICY_PATH = DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH.as_posix()
_REFERENCE_LABEL_GENERIC_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_LABELS', 'generic_labels'),
)
_REFERENCE_LABEL_GENERIC_DEFINITION_PATTERN_BINDINGS = (
    (
        'DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_DEFINITION_LABEL_PATTERNS',
        'generic_definition_label_patterns',
    ),
)
_REFERENCE_LABEL_SEMANTIC_DEFINITION_SCOPE_BINDINGS = (
    (
        'DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PATH_GLOBS',
        'semantic_definition_label_path_globs',
    ),
)
_REFERENCE_LABEL_SEMANTIC_DEFINITION_PREFIX_BINDINGS = (
    (
        'DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PREFIXES',
        'semantic_definition_label_prefixes',
    ),
)
_REFERENCE_LABEL_ROLE_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_REFERENCE_SUGGESTED_ROLE_LABELS', 'suggested_role_labels'),
)
_REFERENCE_LABEL_ARCHIVE_BINDINGS = (
    ('DOC_NATIVE_MARKDOWN_REFERENCE_ARCHIVE_PATH_SEGMENTS', 'archive_path_segments'),
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class CanonicalTargetLabel:
    """Accepted visible labels for one resolved Markdown target path."""

    target_path: str
    labels: tuple[str, ...]


@frozen
class ReferenceLabelPolicy:
    """Semantic reference-label policy loaded from the native Markdown policy."""

    generic_labels: frozenset[str]
    suggested_role_labels: tuple[str, ...]
    archive_path_segments: frozenset[str]
    generic_definition_label_patterns: tuple[re.Pattern[str], ...] = ()
    semantic_definition_label_path_globs: tuple[str, ...] = ()
    semantic_definition_label_prefixes: tuple[str, ...] = ()
    canonical_target_label_path_globs: tuple[str, ...] = ()
    canonical_target_labels: tuple[CanonicalTargetLabel, ...] = ()


def collect_reference_label_line_findings(
    path: Path,
    lines: Sequence[str],
    *,
    policy: ReferenceLabelPolicy,
    root: Path | None = None,
) -> list[str]:
    """Return semantic reference-label findings for preloaded Markdown lines."""
    findings: list[str] = []
    fence = None
    fence_len = 0
    require_semantic_keys = _requires_semantic_definition_labels(path, policy=policy, root=root)
    require_canonical_target_labels = _requires_canonical_target_labels(
        path,
        policy=policy,
        root=root,
    )
    reference_targets = _reference_definition_targets(path, lines, root=root)
    for index, line in enumerate(lines):
        line_no = index + 1
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            continue
        code_spans = _inline_code_spans(line)
        for match in MARKDOWN_LINK_LABEL_RE.finditer(line):
            if _inside_spans(match.start(), code_spans):
                continue
            label = _normalize_label(match.group('label'))
            if label in policy.generic_labels:
                findings.append(f'{path}:{line_no}: replace generic link label "{label}"')
        findings.extend(
            _generic_provenance_prefix_findings(
                path=path,
                lines=lines,
                index=index,
                code_spans=code_spans,
                policy=policy,
            )
        )
        if require_canonical_target_labels:
            findings.extend(
                _canonical_target_label_findings(
                    path=path,
                    line=line,
                    line_no=line_no,
                    code_spans=code_spans,
                    policy=policy,
                    reference_targets=reference_targets,
                    root=root,
                )
            )
        if require_semantic_keys:
            findings.extend(
                _reference_key_findings(
                    path=path,
                    line=line,
                    line_no=line_no,
                    code_spans=code_spans,
                    policy=policy,
                )
            )
    return findings


def load_reference_label_policy(root: Path | None = None) -> ReferenceLabelPolicy:
    """Load semantic reference-label policy from the native Markdown policy file."""
    return load_parsed_toml_policy(
        root=root,
        env_key=DOC_NATIVE_MARKDOWN_POLICY_ENV,
        default_rel=DOC_NATIVE_MARKDOWN_POLICY_DEFAULT_PATH,
        parse_policy=_parse_reference_label_policy,
        error_label='doc native markdown policy',
    )


def bind_reference_label_fields(namespace: dict[str, object], payload: dict) -> None:
    """Bind semantic reference-label fields from native Markdown policy payload."""
    table = payload['reference_labels']
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_GENERIC_BINDINGS,
        lower=True,
        dedupe=True,
    )
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_GENERIC_DEFINITION_PATTERN_BINDINGS,
        dedupe=True,
    )
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_SEMANTIC_DEFINITION_SCOPE_BINDINGS,
        dedupe=True,
    )
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_SEMANTIC_DEFINITION_PREFIX_BINDINGS,
        lower=True,
        dedupe=True,
    )
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_ROLE_BINDINGS,
        lower=True,
        dedupe=True,
    )
    bind_string_tuple_fields(
        namespace,
        table,
        section='reference_labels',
        bindings=_REFERENCE_LABEL_ARCHIVE_BINDINGS,
        lower=True,
        dedupe=True,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_reference_label_policy(payload: dict) -> ReferenceLabelPolicy:
    table = payload['reference_labels']
    values: dict[str, object] = {}
    bind_reference_label_fields(values, payload)
    generic_labels = cast('tuple[str, ...]', values['DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_LABELS'])
    generic_definition_label_patterns = cast(
        'tuple[str, ...]',
        values['DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_DEFINITION_LABEL_PATTERNS'],
    )
    semantic_definition_label_path_globs = cast(
        'tuple[str, ...]',
        values['DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PATH_GLOBS'],
    )
    semantic_definition_label_prefixes = cast(
        'tuple[str, ...]',
        values['DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PREFIXES'],
    )
    suggested_role_labels = cast(
        'tuple[str, ...]',
        values['DOC_NATIVE_MARKDOWN_REFERENCE_SUGGESTED_ROLE_LABELS'],
    )
    archive_path_segments = cast(
        'tuple[str, ...]',
        values['DOC_NATIVE_MARKDOWN_REFERENCE_ARCHIVE_PATH_SEGMENTS'],
    )
    canonical_target_label_path_globs = _parse_string_tuple(
        table.get('canonical_target_label_path_globs', ()),
        field='reference_labels.canonical_target_label_path_globs',
    )
    return ReferenceLabelPolicy(
        generic_labels=frozenset(generic_labels),
        generic_definition_label_patterns=_compile_patterns(
            generic_definition_label_patterns,
            field='reference_labels.generic_definition_label_patterns',
        ),
        semantic_definition_label_path_globs=semantic_definition_label_path_globs,
        semantic_definition_label_prefixes=semantic_definition_label_prefixes,
        canonical_target_label_path_globs=canonical_target_label_path_globs,
        canonical_target_labels=_parse_canonical_target_labels(
            table.get('canonical_target_labels', ())
        ),
        suggested_role_labels=suggested_role_labels,
        archive_path_segments=frozenset(archive_path_segments),
    )


def _normalize_label(label: str) -> str:
    normalized = label.strip().strip('`*_').strip()
    return re.sub(r'\s+', ' ', normalized).casefold()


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


def _requires_semantic_definition_labels(
    path: Path,
    *,
    policy: ReferenceLabelPolicy,
    root: Path | None,
) -> bool:
    if (
        not policy.generic_definition_label_patterns
        and not policy.semantic_definition_label_prefixes
    ):
        return False
    if not policy.semantic_definition_label_path_globs:
        return False
    rel_path = _reference_path(path, root=root)
    return matches_any_path_glob(rel_path, policy.semantic_definition_label_path_globs)


def _requires_canonical_target_labels(
    path: Path,
    *,
    policy: ReferenceLabelPolicy,
    root: Path | None,
) -> bool:
    if not policy.canonical_target_labels or not policy.canonical_target_label_path_globs:
        return False
    rel_path = _reference_path(path, root=root)
    return matches_any_path_glob(rel_path, policy.canonical_target_label_path_globs)


def _reference_path(path: Path, *, root: Path | None) -> str:
    if root is None:
        return path.as_posix()
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _reference_key_findings(
    *,
    path: Path,
    line: str,
    line_no: int,
    code_spans: Sequence[tuple[int, int]],
    policy: ReferenceLabelPolicy,
) -> list[str]:
    findings: list[str] = []
    for match in MARKDOWN_REFERENCE_KEY_RE.finditer(line):
        if _inside_spans(match.start(), code_spans):
            continue
        label = _normalize_label(match.group('label'))
        if not label:
            continue
        if _matches_generic_definition_label(label, policy):
            findings.append(f'{path}:{line_no}: replace generic reference key "{label}"')
        elif not _matches_semantic_definition_label(label, policy):
            findings.append(
                f'{path}:{line_no}: replace non-semantic reference key "{label}" '
                'with "<prefix>-<meaning>"'
            )
    definition = MARKDOWN_REFERENCE_DEFINITION_RE.match(line)
    if definition is not None:
        label = _normalize_label(definition.group('label'))
        if _matches_generic_definition_label(label, policy):
            findings.append(f'{path}:{line_no}: replace generic reference key "{label}"')
        elif not _matches_semantic_definition_label(label, policy):
            findings.append(
                f'{path}:{line_no}: replace non-semantic reference key "{label}" '
                'with "<prefix>-<meaning>"'
            )
    return findings


def _canonical_target_label_findings(
    *,
    path: Path,
    line: str,
    line_no: int,
    code_spans: Sequence[tuple[int, int]],
    policy: ReferenceLabelPolicy,
    reference_targets: dict[str, str],
    root: Path | None,
) -> list[str]:
    findings: list[str] = []
    canonical_targets = _canonical_target_label_map(policy)
    for match in MARKDOWN_INLINE_LINK_RE.finditer(line):
        if _inside_spans(match.start(), code_spans):
            continue
        target = _resolve_markdown_target(path, match.group('target'), root=root)
        findings.extend(
            _canonical_target_label_finding(
                path=path,
                line_no=line_no,
                raw_label=match.group('label'),
                target=target,
                canonical_targets=canonical_targets,
            )
        )
    for match in MARKDOWN_REFERENCE_LINK_RE.finditer(line):
        if _inside_spans(match.start(), code_spans):
            continue
        raw_key = match.group('key') or match.group('label')
        target = reference_targets.get(_normalize_label(raw_key), '')
        findings.extend(
            _canonical_target_label_finding(
                path=path,
                line_no=line_no,
                raw_label=match.group('label'),
                target=target,
                canonical_targets=canonical_targets,
            )
        )
    return findings


def _canonical_target_label_finding(
    *,
    path: Path,
    line_no: int,
    raw_label: str,
    target: str,
    canonical_targets: dict[str, tuple[str, ...]],
) -> list[str]:
    if not target:
        return []
    expected = canonical_targets.get(target)
    if expected is None:
        return []
    label = _normalize_label(raw_label)
    normalized_expected = {_normalize_label(value) for value in expected}
    if label in normalized_expected:
        return []
    preferred = expected[0]
    return [
        f'{path}:{line_no}: replace link label "{label}" for target "{target}" with "{preferred}"'
    ]


def _generic_provenance_prefix_findings(
    *,
    path: Path,
    lines: Sequence[str],
    index: int,
    code_spans: Sequence[tuple[int, int]],
    policy: ReferenceLabelPolicy,
) -> list[str]:
    line = lines[index]
    if _is_indented_code_line(line):
        return []
    findings: list[str] = []
    for match in MARKDOWN_PROVENANCE_PREFIX_RE.finditer(line):
        if _inside_spans(match.start(), code_spans):
            continue
        label = _normalize_label(match.group('label'))
        if label not in policy.generic_labels:
            continue
        if not _has_markdown_target_after_label(lines, index=index, start=match.end()):
            continue
        findings.append(
            f'{path}:{index + 1}: replace generic provenance label '
            f'"{label}:" with a semantic role label'
        )
    return findings


def _has_markdown_target_after_label(
    lines: Sequence[str],
    *,
    index: int,
    start: int,
) -> bool:
    current_remainder = lines[index][start:].strip()
    if current_remainder:
        return _contains_markdown_target(current_remainder)
    for line in lines[index + 1 : index + 3]:
        stripped = line.strip()
        if not stripped:
            continue
        return _contains_markdown_target(stripped)
    return False


def _contains_markdown_target(text: str) -> bool:
    return MARKDOWN_LINK_TARGET_RE.search(text) is not None or (
        MARKDOWN_PATH_LIKE_TARGET_RE.search(text) is not None
    )


def _is_indented_code_line(line: str) -> bool:
    return line.startswith(('    ', '\t'))


def _matches_generic_definition_label(label: str, policy: ReferenceLabelPolicy) -> bool:
    return any(
        pattern.match(label) is not None for pattern in policy.generic_definition_label_patterns
    )


def _matches_semantic_definition_label(label: str, policy: ReferenceLabelPolicy) -> bool:
    if not policy.semantic_definition_label_prefixes:
        return True
    return any(
        label.startswith(f'{prefix}-') for prefix in policy.semantic_definition_label_prefixes
    )


def _reference_definition_targets(
    path: Path,
    lines: Sequence[str],
    *,
    root: Path | None,
) -> dict[str, str]:
    targets: dict[str, str] = {}
    for line in lines:
        match = MARKDOWN_REFERENCE_DEFINITION_TARGET_RE.match(line)
        if match is None:
            continue
        label = _normalize_label(match.group('label'))
        target = _resolve_markdown_target(path, match.group('target'), root=root)
        if label and target:
            targets[label] = target
    return targets


def _resolve_markdown_target(path: Path, raw_target: str, *, root: Path | None) -> str:
    target = str(raw_target).strip()
    if not target or target.startswith('#'):
        return ''
    if target.startswith('<') and '>' in target:
        target = target[1 : target.index('>')]
    else:
        target = target.split(maxsplit=1)[0]
    target = target.strip().strip('<>')
    if not target or target.startswith('#'):
        return ''
    if '://' in target or target.startswith(('mailto:', 'tel:')):
        return ''
    if '#' in target:
        return ''
    if target.startswith('/'):
        return _normalize_target_path(target.lstrip('/'))
    source_rel = _reference_path(path, root=root)
    source_dir = posixpath.dirname(source_rel)
    return _normalize_target_path(posixpath.join(source_dir, target))


def _normalize_target_path(target: str) -> str:
    normalized = posixpath.normpath(str(target).replace('\\', '/'))
    if normalized == '.':
        return ''
    return normalized.removeprefix('./')


def _canonical_target_label_map(policy: ReferenceLabelPolicy) -> dict[str, tuple[str, ...]]:
    return {row.target_path: row.labels for row in policy.canonical_target_labels}


def _parse_canonical_target_labels(raw_rows: object) -> tuple[CanonicalTargetLabel, ...]:
    if raw_rows in (None, ''):
        return ()
    if not isinstance(raw_rows, list | tuple):
        msg = 'reference_labels.canonical_target_labels must be an array of tables'
        raise TypeError(msg)
    rows: list[CanonicalTargetLabel] = []
    seen: set[str] = set()
    for index, raw_row in enumerate(raw_rows):
        if not isinstance(raw_row, Mapping):
            msg = f'reference_labels.canonical_target_labels[{index}] must be a table'
            raise TypeError(msg)
        row = cast('Mapping[str, object]', raw_row)
        raw_target = row.get('target')
        if not isinstance(raw_target, str) or not raw_target.strip():
            msg = f'reference_labels.canonical_target_labels[{index}].target must be non-empty'
            raise ValueError(msg)
        target = _normalize_target_path(raw_target.strip())
        if not target:
            msg = f'reference_labels.canonical_target_labels[{index}].target must be a file path'
            raise ValueError(msg)
        if target in seen:
            msg = f'reference_labels.canonical_target_labels target {target!r} is duplicated'
            raise ValueError(msg)
        raw_labels = row.get('labels')
        if not isinstance(raw_labels, list | tuple):
            msg = f'reference_labels.canonical_target_labels[{index}].labels must be an array'
            raise TypeError(msg)
        labels = tuple(str(label).strip() for label in raw_labels if str(label).strip())
        if not labels:
            msg = f'reference_labels.canonical_target_labels[{index}].labels must be non-empty'
            raise ValueError(msg)
        seen.add(target)
        rows.append(CanonicalTargetLabel(target_path=target, labels=labels))
    return tuple(rows)


def _parse_string_tuple(raw: object, *, field: str) -> tuple[str, ...]:
    if raw in (None, ''):
        return ()
    if not isinstance(raw, list | tuple):
        msg = f'{field} must be an array'
        raise TypeError(msg)
    values = tuple(str(item).strip() for item in raw if str(item).strip())
    if len(values) != len(raw):
        msg = f'{field} must contain only non-empty strings'
        raise ValueError(msg)
    return values


def _compile_patterns(patterns: Sequence[str], *, field: str) -> tuple[re.Pattern[str], ...]:
    compiled: list[re.Pattern[str]] = []
    for index, pattern in enumerate(patterns):
        try:
            compiled.append(re.compile(pattern))
        except re.error as exc:
            msg = f'{field}[{index}] is invalid regex {pattern!r}: {exc}'
            raise ValueError(msg) from exc
    return tuple(compiled)
