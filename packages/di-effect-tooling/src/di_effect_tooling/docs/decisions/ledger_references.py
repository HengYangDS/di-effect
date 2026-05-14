"""Decision-record ledger evidence reference validation.

Responsibility: validate repository-local evidence references used by ADR/DEC ledgers.
Usage: shared by decision-update authoring and decision-record quality gates.
Boundary: reference parsing and resolution only; ledger table parsing stays with callers.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple
from urllib.parse import unquote

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

_MARKDOWN_LINK_RE = re.compile(r'\[[^\]]+\]\((?P<target>[^)\s]+)(?:\s+[^)]*)?\)')
_BARE_REPO_PATH_RE = re.compile(
    r'(?P<target>(?:\.\.?/)?(?:\.config|docs|openspec|packages|rules|scripts|skills|tests|tools|var)/'
    r'[^\s|,)`]+)'
)
_HEADING_RE = re.compile(r'^(?P<level>#{1,6})\s+(?P<title>.+?)\s*#*\s*$', re.MULTILINE)
_INLINE_LINK_RE = re.compile(r'\[([^\]]+)\]\([^)]+\)')
_CODE_SPAN_RE = re.compile(r'`([^`]*)`')
_SCHEME_RE = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*:')
_MARKDOWN_SUFFIXES = {'.md', '.markdown'}
_EvidenceReference = NamedTuple(
    '_EvidenceReference',
    [
        ('raw', str),
        ('target', str),
    ],
)

# ============================================================================
# Public API
# ============================================================================


def ledger_evidence_reference_findings(
    *,
    root: Path,
    record_path: Path,
    record_text: str,
    evidence: str,
    label: str,
) -> List[str]:
    """Return findings for unresolved ledger evidence references."""
    references = _evidence_references(evidence)
    if not references:
        return [
            '{} must include a repository-local body anchor or path reference'.format(label),
        ]
    findings: List[str] = []
    root_path = root.resolve()
    record_file = record_path.resolve()
    anchor_cache: Dict[Path, List[str]] = {}
    for reference in references:
        findings.extend(
            _reference_findings(
                root=root_path,
                record_path=record_file,
                record_text=record_text,
                reference=reference,
                label=label,
                anchor_cache=anchor_cache,
            )
        )
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


def _evidence_references(evidence: str) -> List[_EvidenceReference]:
    text = str(evidence or '')
    references: List[_EvidenceReference] = []
    for match in _MARKDOWN_LINK_RE.finditer(text):
        references.append(
            _EvidenceReference(raw=match.group(0), target=_clean_target(match.group('target')))
        )
    without_links = _MARKDOWN_LINK_RE.sub(' ', text)
    for match in _BARE_REPO_PATH_RE.finditer(without_links):
        target = _clean_target(match.group('target'))
        references.append(_EvidenceReference(raw=target, target=target))
    return _dedupe_references(references)


def _dedupe_references(references: List[_EvidenceReference]) -> List[_EvidenceReference]:
    seen = set()
    deduped: List[_EvidenceReference] = []
    for reference in references:
        if reference.target in seen:
            continue
        seen.add(reference.target)
        deduped.append(reference)
    return deduped


def _reference_findings(
    *,
    root: Path,
    record_path: Path,
    record_text: str,
    reference: _EvidenceReference,
    label: str,
    anchor_cache: Dict[Path, List[str]],
) -> List[str]:
    if _is_external_reference(reference.target):
        return ['{} reference {} must be repository-local'.format(label, reference.raw)]
    resolved = _resolve_reference(root, record_path, reference.target)
    if resolved is None:
        return ['{} reference {} must stay inside the repository'.format(label, reference.raw)]
    target_path, anchor = resolved
    if not target_path.exists():
        return ['{} reference {} does not exist'.format(label, reference.raw)]
    if anchor:
        return _anchor_findings(
            target_path=target_path,
            record_path=record_path,
            record_text=record_text,
            anchor=anchor,
            raw=reference.raw,
            label=label,
            anchor_cache=anchor_cache,
        )
    return []


def _anchor_findings(
    *,
    target_path: Path,
    record_path: Path,
    record_text: str,
    anchor: str,
    raw: str,
    label: str,
    anchor_cache: Dict[Path, List[str]],
) -> List[str]:
    if target_path.is_dir():
        return ['{} reference {} cannot use an anchor on a directory'.format(label, raw)]
    if target_path.suffix.lower() not in _MARKDOWN_SUFFIXES:
        return ['{} reference {} anchor target must be Markdown'.format(label, raw)]
    anchors = anchor_cache.get(target_path)
    if anchors is None:
        text = (
            record_text if target_path == record_path else read_text(target_path, encoding='utf-8')
        )
        anchors = _markdown_anchors(text)
        anchor_cache[target_path] = anchors
    normalized_anchor = _normalize_anchor(anchor)
    if normalized_anchor in anchors:
        return []
    return ['{} reference {} anchor #{} does not exist'.format(label, raw, normalized_anchor)]


def _resolve_reference(
    root: Path,
    record_path: Path,
    target: str,
) -> Optional[Tuple[Path, str]]:
    path_part, anchor = _split_anchor(target)
    path_part = _strip_test_selector(path_part)
    if not path_part:
        candidate = record_path
    elif path_part.startswith(('./', '../')):
        candidate = (record_path.parent / path_part).resolve()
    elif path_part.startswith('/'):
        candidate = Path(path_part).resolve()
    else:
        candidate = (root / path_part).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate, anchor


def _split_anchor(target: str) -> Tuple[str, str]:
    if '#' not in target:
        return target, ''
    path_part, anchor = target.split('#', 1)
    return path_part, anchor


def _strip_test_selector(path_part: str) -> str:
    if '::' not in path_part:
        return path_part
    file_part, _selector = path_part.split('::', 1)
    return file_part


def _is_external_reference(target: str) -> bool:
    return bool(_SCHEME_RE.match(target))


def _clean_target(target: str) -> str:
    return target.strip().strip('<>').rstrip('.,;')


def _markdown_anchors(text: str) -> List[str]:
    anchors: List[str] = []
    counts: Dict[str, int] = {}
    for match in _HEADING_RE.finditer(text):
        slug = _slug(match.group('title'))
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        anchors.append(slug if count == 0 else '{}-{}'.format(slug, count))
    return anchors


def _normalize_anchor(anchor: str) -> str:
    token = unquote(anchor).strip().lstrip('#')
    return _slug(token)


def _slug(value: str) -> str:
    text = _INLINE_LINK_RE.sub(r'\1', value)
    text = _CODE_SPAN_RE.sub(r'\1', text)
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    return re.sub(r'\s+', '-', text.strip())
