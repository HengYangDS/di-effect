"""Skill opportunity evidence mining.

Responsibility: derive skill-opportunity rows from bounded runtime evidence.
Usage: called by the opportunity CLI after portfolio-structure scanning.
Boundary: reads local evidence files and the canonical skill-activation contract only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections import defaultdict
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.jsonl.load import load_jsonl_mappings
from di_effect_stdlib.config.loaders.formats.jsonl.load import tail_jsonl_lines
from di_effect_stdlib.config.loaders.formats.jsonl.load import tail_jsonl_mappings
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.repo.opportunity.evidence.chronicle import CHRONICLE_SKILL_EVIDENCE_FILE
from di_effect_tooling.repo.opportunity.evidence.chronicle import (
    CHRONICLE_SKILL_EVIDENCE_TAIL_BYTES,
)
from di_effect_tooling.repo.opportunity.evidence.chronicle import CHRONICLE_SKILL_EVIDENCE_TAIL_ROWS
from di_effect_tooling.repo.opportunity.evidence.chronicle import (
    chronicle_skill_evidence_text_from_rows,
)
from di_effect_tooling.repo.opportunity.evidence.chronicle import is_chronicle_skill_evidence_file
from di_effect_tooling.repo.opportunity.evidence.hook_timing import HOOK_TIMING_EVIDENCE_FILES
from di_effect_tooling.repo.opportunity.evidence.hook_timing import POLICY_TIMING_EVIDENCE_FILE
from di_effect_tooling.repo.opportunity.evidence.hook_timing import (
    hook_timing_unresolved_budget_overrun_detail,
)
from di_effect_tooling.repo.opportunity.evidence.hook_timing import is_hook_timing_evidence_file
from di_effect_tooling.repo.opportunity.evidence.meta_skill import (
    evidence_explicit_meta_skill_names,
)
from di_effect_tooling.repo.opportunity.evidence.meta_skill import evidence_meta_skill_keys
from di_effect_tooling.repo.opportunity.evidence.meta_skill import (
    evidence_meta_skill_source_details,
)
from di_effect_tooling.repo.opportunity.evidence.remote_ci import CI_RUNTIME_PARITY_SKILL
from di_effect_tooling.repo.opportunity.evidence.remote_ci import (
    is_remote_ci_pipeline_evidence_file,
)
from di_effect_tooling.repo.opportunity.evidence.remote_ci import (
    remote_ci_unresolved_runtime_residual_detail_from_rows,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_HISTORY_MAX_SNAPSHOTS,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_HISTORY_OPPORTUNITIES_GLOB,
)
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import load_contract_payload
from di_effect_tooling.repo.runtime.skill_activation.model.scope import match_skill_names
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_SKILL_INVOCATION_TOKEN_RE = re.compile(r'\$[a-z0-9][a-z0-9-]*')
_SKILL_INVOCATION_NAMESPACES = ('di-effect-', 'openspec-')
_SKILL_GAP_MARKER_RE = re.compile(
    r'\b(?:missing|needed|candidate|new)\s+skill(?:\s+opportunity)?\s*[:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_SKILL_SUBJECT_FIRST_GAP_MARKER_RE = re.compile(
    r'\bskill\s+(?:gap|needed|missing|candidate|opportunity)\s*[:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_CJK_SKILL_GAP_MARKER_RE = re.compile(
    r'(?:缺少|需要|候选|新增|新的?)\s*(?:skill|技能)(?:机会|缺口)?\s*[\uFF1A:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_CJK_SKILL_SUBJECT_FIRST_GAP_MARKER_RE = re.compile(
    r'(?:skill|技能)\s*(?:机会|缺口|需要|缺少|候选)\s*[\uFF1A:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_REPO_PATH_RE = re.compile(
    r'(?<![\w./$-])'
    r'(?:AGENTS\.md|README\.md|di-effect|\.config|\.github|\.gitlab|\.githooks|docs|examples|'
    r'openspec|packages|resources|rules|skills|system|tests|tools|var)'
    r'(?:/[A-Za-z0-9][A-Za-z0-9_./@{}+=,:~-]*)?'
)
_EVIDENCE_FILE_SUFFIXES = frozenset(('.json', '.jsonl', '.log', '.md', '.txt'))
_EVIDENCE_ROOTS = (Path('var/evidence'),)
_EVIDENCE_FILES = (Path('var/tools/control_plane/events.log'), CHRONICLE_SKILL_EVIDENCE_FILE)
_GENERATED_POLICY_EVIDENCE_NAMES = frozenset(('manifest.json', 'policy-gates.log'))
_GENERATED_POLICY_GOVERNANCE_FACT_PREFIX = 'governance-facts-'
_MAX_EVIDENCE_FILE_BYTES = 200_000
_MAX_EVIDENCE_JSONL_TAIL_BYTES = 200_000
_MAX_EVIDENCE_JSONL_TAIL_LINES = 2000
_MAX_EVIDENCE_SOURCES_PER_ROW = 5
_MIN_UNCOVERED_PATH_SOURCES = 2
_IGNORED_EVIDENCE_PATH_PREFIXES = ('var/',)
_SKILL_PORTFOLIO_OWNER = 'di-effect-skill-portfolio-governance'
_EXISTING_SKILL_EVIDENCE_SHAPES = {
    CI_RUNTIME_PARITY_SKILL: ('ci_runtime_residual_evidence', 40, 'ci-runtime-parity residual'),
    'di-effect-quality-gate-triage': (
        'quality_gate_timing_residual_evidence',
        40,
        'quality-gate timing residual',
    ),
}

# ============================================================================
# Public API
# ============================================================================


def collect_skill_evidence_opportunities(
    *,
    root: Path,
    skills_root: Path,
) -> list[dict[str, object]]:
    """Collect skill opportunities from runtime evidence and historical scan artifacts."""
    evidence_files = _iter_evidence_files(root)
    if not evidence_files:
        return []
    contract_rows = _load_contract_rows(root)
    known_skill_names = _known_skill_names(root=root, skills_root=skills_root, rows=contract_rows)
    (
        unknown_skill_sources,
        uncovered_path_sources,
        meta_skill_sources,
        meta_skill_source_details,
        existing_skill_sources,
        existing_skill_source_details,
    ) = _collect_evidence_sources(
        root=root,
        evidence_files=evidence_files,
        contract_rows=contract_rows,
        known_skill_names=known_skill_names,
    )
    return [
        *_unknown_skill_rows(unknown_skill_sources),
        *_uncovered_path_rows(uncovered_path_sources),
        *_meta_skill_rows(meta_skill_sources, meta_skill_source_details),
        *_existing_skill_rows(existing_skill_sources, existing_skill_source_details),
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_evidence_sources(
    *,
    root: Path,
    evidence_files: Sequence[Path],
    contract_rows: Sequence[Mapping[str, object]],
    known_skill_names: frozenset[str],
) -> tuple[
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, dict[str, str]],
    dict[str, set[str]],
    dict[str, dict[str, str]],
]:
    unknown_skill_sources: dict[str, set[str]] = defaultdict(set)
    uncovered_path_sources: dict[str, set[str]] = defaultdict(set)
    meta_skill_sources: dict[str, set[str]] = defaultdict(set)
    meta_skill_source_details: dict[str, dict[str, str]] = defaultdict(dict)
    existing_skill_sources: dict[str, set[str]] = defaultdict(set)
    existing_skill_source_details: dict[str, dict[str, str]] = defaultdict(dict)
    policy_timing_rows: list[dict[str, object]] | None = None
    for evidence_file in evidence_files:
        rel_source = _repo_rel(root, evidence_file)
        if is_chronicle_skill_evidence_file(rel_source):
            _collect_chronicle_evidence_source(
                evidence_file=evidence_file,
                rel_source=rel_source,
                contract_rows=contract_rows,
                known_skill_names=known_skill_names,
                unknown_skill_sources=unknown_skill_sources,
                uncovered_path_sources=uncovered_path_sources,
                meta_skill_sources=meta_skill_sources,
                meta_skill_source_details=meta_skill_source_details,
            )
            continue
        if is_hook_timing_evidence_file(rel_source):
            policy_timing_rows = _collect_hook_timing_evidence_source(
                root=root,
                evidence_file=evidence_file,
                rel_source=rel_source,
                policy_timing_rows=policy_timing_rows,
                existing_skill_sources=existing_skill_sources,
                existing_skill_source_details=existing_skill_source_details,
            )
            continue
        if is_remote_ci_pipeline_evidence_file(rel_source):
            remote_ci_rows = _read_limited_jsonl_mappings(evidence_file)
            remote_ci_detail = remote_ci_unresolved_runtime_residual_detail_from_rows(
                remote_ci_rows
            )
            if remote_ci_detail is not None:
                existing_skill_sources[CI_RUNTIME_PARITY_SKILL].add(rel_source)
                if remote_ci_detail:
                    existing_skill_source_details[CI_RUNTIME_PARITY_SKILL][rel_source] = (
                        remote_ci_detail
                    )
            continue
        text = _read_limited_text(evidence_file)
        if not text:
            continue
        _collect_text_evidence_source(
            text=text,
            rel_source=rel_source,
            contract_rows=contract_rows,
            known_skill_names=known_skill_names,
            unknown_skill_sources=unknown_skill_sources,
            uncovered_path_sources=uncovered_path_sources,
            meta_skill_sources=meta_skill_sources,
            meta_skill_source_details=meta_skill_source_details,
        )
    return (
        unknown_skill_sources,
        uncovered_path_sources,
        meta_skill_sources,
        meta_skill_source_details,
        existing_skill_sources,
        existing_skill_source_details,
    )


def _collect_chronicle_evidence_source(
    *,
    evidence_file: Path,
    rel_source: str,
    contract_rows: Sequence[Mapping[str, object]],
    known_skill_names: frozenset[str],
    unknown_skill_sources: dict[str, set[str]],
    uncovered_path_sources: dict[str, set[str]],
    meta_skill_sources: dict[str, set[str]],
    meta_skill_source_details: dict[str, dict[str, str]],
) -> None:
    text = chronicle_skill_evidence_text_from_rows(
        tail_jsonl_mappings(
            evidence_file,
            max_rows=CHRONICLE_SKILL_EVIDENCE_TAIL_ROWS,
            max_bytes=CHRONICLE_SKILL_EVIDENCE_TAIL_BYTES,
            skip_invalid=True,
        )
    )
    if not text:
        return
    _collect_text_evidence_source(
        text=text,
        rel_source=rel_source,
        contract_rows=contract_rows,
        known_skill_names=known_skill_names,
        unknown_skill_sources=unknown_skill_sources,
        uncovered_path_sources=uncovered_path_sources,
        meta_skill_sources=meta_skill_sources,
        meta_skill_source_details=meta_skill_source_details,
    )


def _collect_hook_timing_evidence_source(
    *,
    root: Path,
    evidence_file: Path,
    rel_source: str,
    policy_timing_rows: list[dict[str, object]] | None,
    existing_skill_sources: dict[str, set[str]],
    existing_skill_source_details: dict[str, dict[str, str]],
) -> list[dict[str, object]]:
    """Collect one hook timing source and return the loaded policy timing row cache."""
    resolved_policy_timing_rows = (
        _read_policy_timing_rows(root) if policy_timing_rows is None else policy_timing_rows
    )
    hook_timing_detail = hook_timing_unresolved_budget_overrun_detail(
        _read_limited_text(evidence_file),
        policy_timing_rows=resolved_policy_timing_rows,
    )
    if hook_timing_detail is not None:
        existing_skill_sources['di-effect-quality-gate-triage'].add(rel_source)
        if hook_timing_detail:
            existing_skill_source_details['di-effect-quality-gate-triage'][rel_source] = (
                hook_timing_detail
            )
    return resolved_policy_timing_rows


def _collect_text_evidence_source(
    *,
    text: str,
    rel_source: str,
    contract_rows: Sequence[Mapping[str, object]],
    known_skill_names: frozenset[str],
    unknown_skill_sources: dict[str, set[str]],
    uncovered_path_sources: dict[str, set[str]],
    meta_skill_sources: dict[str, set[str]],
    meta_skill_source_details: dict[str, dict[str, str]],
) -> None:
    meta_skill_details = evidence_meta_skill_source_details(text)
    for meta_skill_key in evidence_meta_skill_keys(text):
        meta_skill_sources[meta_skill_key].add(rel_source)
        detail = meta_skill_details.get(meta_skill_key)
        if detail:
            meta_skill_source_details[meta_skill_key][rel_source] = detail
    for skill_name in _evidence_skill_names(text):
        normalized_skill_name = _normalize_evidence_skill_name(skill_name, known_skill_names)
        if normalized_skill_name not in known_skill_names:
            unknown_skill_sources[normalized_skill_name].add(rel_source)
    for rel_path in _evidence_repo_paths(text):
        if _is_ignored_evidence_path(rel_path):
            continue
        if contract_rows and match_skill_names(contract_rows, rel_path):
            continue
        uncovered_path_sources[rel_path].add(rel_source)


def _unknown_skill_rows(
    unknown_skill_sources: Mapping[str, set[str]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for skill_name, sources in sorted(unknown_skill_sources.items()):
        rows.append(
            _row(
                f'candidate:{skill_name}',
                'unmapped_skill_invocation',
                45,
                _evidence_summary(f'unknown skill ${skill_name}', sources),
                category='evidence_new_skill',
                source_count=len(sources),
                sources=tuple(sorted(sources)),
            )
        )
    return rows


def _uncovered_path_rows(
    uncovered_path_sources: Mapping[str, set[str]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for rel_path, sources in sorted(uncovered_path_sources.items()):
        if len(sources) < _MIN_UNCOVERED_PATH_SOURCES:
            continue
        rows.append(
            _row(
                f'candidate:path:{rel_path}',
                'uncovered_path_evidence',
                30,
                _evidence_summary(f'uncovered path {rel_path}', sources),
                category='evidence_contract_gap',
                source_count=len(sources),
                sources=tuple(sorted(sources)),
            )
        )
    return rows


def _meta_skill_rows(
    meta_skill_sources: Mapping[str, set[str]],
    meta_skill_source_details: Mapping[str, Mapping[str, str]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for meta_skill_key, sources in sorted(meta_skill_sources.items()):
        source_details = {
            source: detail
            for source, detail in sorted(meta_skill_source_details.get(meta_skill_key, {}).items())
            if source in sources and detail
        }
        extra: dict[str, object] = {'meta_skill_kind': meta_skill_key}
        if source_details:
            extra['source_details'] = source_details
        rows.append(
            _row(
                _SKILL_PORTFOLIO_OWNER,
                'meta_skill_evidence',
                50,
                _evidence_summary(
                    f'meta-skill signal {meta_skill_key}',
                    sources,
                    source_details=source_details,
                ),
                category='evidence_meta_skill',
                source_count=len(sources),
                sources=tuple(sorted(sources)),
                extra=extra,
                row_id=f'{_SKILL_PORTFOLIO_OWNER}:meta_skill_evidence:{meta_skill_key}',
            )
        )
    return rows


def _existing_skill_rows(
    existing_skill_sources: Mapping[str, set[str]],
    existing_skill_source_details: Mapping[str, Mapping[str, str]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for skill_name, sources in sorted(existing_skill_sources.items()):
        issue, severity, evidence_subject = _EXISTING_SKILL_EVIDENCE_SHAPES.get(
            skill_name,
            ('existing_skill_residual_evidence', 40, 'existing-skill residual'),
        )
        source_details = {
            source: detail
            for source, detail in sorted(existing_skill_source_details.get(skill_name, {}).items())
            if source in sources and detail
        }
        extra: dict[str, object] = {}
        if source_details:
            extra['source_details'] = source_details
        rows.append(
            _row(
                skill_name,
                issue,
                severity,
                _evidence_summary(
                    evidence_subject,
                    sources,
                    source_details=source_details,
                ),
                category='evidence_existing_skill',
                source_count=len(sources),
                sources=tuple(sorted(sources)),
                extra=extra,
            )
        )
    return rows


def _row(
    skill: str,
    issue: str,
    severity: int,
    evidence: str,
    *,
    category: str,
    source_count: int,
    sources: Sequence[str],
    extra: Mapping[str, object] | None = None,
    row_id: str | None = None,
) -> dict[str, object]:
    row: dict[str, object] = {
        'id': re.sub(r'[^A-Za-z0-9_.:-]+', '-', row_id or f'{skill}:{issue}').strip('-'),
        'skill': skill,
        'issue': issue,
        'severity': severity,
        'evidence': evidence,
        'category': category,
        'source_count': source_count,
        'sources': list(sources),
    }
    if extra:
        row.update(extra)
    return row


def _iter_evidence_files(root: Path) -> tuple[Path, ...]:
    files: list[Path] = []
    for relative_root in _EVIDENCE_ROOTS:
        evidence_root = root / relative_root
        if not evidence_root.is_dir():
            continue
        for path in evidence_root.rglob('*'):
            if not path.is_file() or path.suffix.lower() not in _EVIDENCE_FILE_SUFFIXES:
                continue
            if _is_generated_policy_evidence_file(root, path):
                continue
            files.append(path)
    files.extend(_iter_recent_skill_history_files(root))
    for relative_file in _EVIDENCE_FILES:
        path = root / relative_file
        if path.is_file():
            files.append(path)
    for relative_file in HOOK_TIMING_EVIDENCE_FILES:
        path = root / relative_file
        if path.is_file():
            files.append(path)
    return tuple(sorted(set(files)))


def _iter_recent_skill_history_files(root: Path) -> tuple[Path, ...]:
    history_files = [
        path
        for path in root.glob(SKILLS_HISTORY_OPPORTUNITIES_GLOB)
        if path.is_file() and path.suffix.lower() in _EVIDENCE_FILE_SUFFIXES
    ]
    return tuple(sorted(history_files, key=lambda path: path.name)[-SKILLS_HISTORY_MAX_SNAPSHOTS:])


def _is_generated_policy_evidence_file(root: Path, path: Path) -> bool:
    rel_path = _repo_rel(root, path)
    if not rel_path.startswith('var/evidence/'):
        return False
    if path.name in _GENERATED_POLICY_EVIDENCE_NAMES:
        return True
    return (
        path.name.startswith(_GENERATED_POLICY_GOVERNANCE_FACT_PREFIX)
        and path.suffix.lower() == '.json'
    )


def _read_limited_text(path: Path) -> str:
    if path.stat().st_size <= _MAX_EVIDENCE_FILE_BYTES:
        return read_text(path, encoding='utf-8', errors=EXTERNAL_TEXT_ERRORS)
    if path.suffix.lower() == '.jsonl':
        lines = tail_jsonl_lines(
            path,
            max_lines=_MAX_EVIDENCE_JSONL_TAIL_LINES,
            max_bytes=_MAX_EVIDENCE_JSONL_TAIL_BYTES,
            errors=EXTERNAL_TEXT_ERRORS,
        )
        if not lines:
            return ''
        return '{}\n'.format('\n'.join(lines))
    return ''


def _read_limited_jsonl_mappings(path: Path) -> list[dict[str, object]]:
    if path.stat().st_size <= _MAX_EVIDENCE_FILE_BYTES:
        try:
            return load_jsonl_mappings(path, skip_invalid=True)
        except OSError:
            return []
    return tail_jsonl_mappings(
        path,
        max_rows=_MAX_EVIDENCE_JSONL_TAIL_LINES,
        max_bytes=_MAX_EVIDENCE_JSONL_TAIL_BYTES,
        skip_invalid=True,
    )


def _read_policy_timing_rows(root: Path) -> list[dict[str, object]]:
    path = root / POLICY_TIMING_EVIDENCE_FILE
    if not path.is_file():
        return []
    return _read_limited_jsonl_mappings(path)


def _load_contract_rows(root: Path) -> tuple[Mapping[str, object], ...]:
    try:
        payload = load_contract_payload(root)
    except (OSError, TypeError, ValueError):
        return ()
    return tuple(mapping_sequence(payload.get('skills')))


def _known_skill_names(
    *,
    root: Path,
    skills_root: Path,
    rows: Sequence[Mapping[str, object]],
) -> frozenset[str]:
    resolved_skills_root = root / skills_root
    names = {str(row['name']) for row in rows if isinstance(row.get('name'), str)}
    if resolved_skills_root.is_dir():
        for skill_dir in resolved_skills_root.iterdir():
            if skill_dir.is_dir() and (skill_dir / 'SKILL.md').is_file():
                names.add(skill_dir.name)
    return frozenset(names)


def _evidence_skill_names(text: str) -> tuple[str, ...]:
    names = _namespaced_skill_invocation_names(text)
    names.update(match.group(1).lower() for match in _SKILL_GAP_MARKER_RE.finditer(text))
    names.update(
        match.group(1).lower() for match in _SKILL_SUBJECT_FIRST_GAP_MARKER_RE.finditer(text)
    )
    names.update(match.group(1).lower() for match in _CJK_SKILL_GAP_MARKER_RE.finditer(text))
    names.update(
        match.group(1).lower() for match in _CJK_SKILL_SUBJECT_FIRST_GAP_MARKER_RE.finditer(text)
    )
    names.difference_update(evidence_explicit_meta_skill_names(text))
    normalized_names = {
        name for name in names if name.startswith('di-effect-') or f'di-effect-{name}' not in names
    }
    return tuple(sorted(normalized_names))


def _namespaced_skill_invocation_names(text: str) -> set[str]:
    names = set()
    for token in _SKILL_INVOCATION_TOKEN_RE.findall(text):
        name = token[1:]
        if name.startswith(_SKILL_INVOCATION_NAMESPACES):
            names.add(name)
    return names


def _normalize_evidence_skill_name(name: str, known_skill_names: frozenset[str]) -> str:
    if name in known_skill_names or name.startswith(_SKILL_INVOCATION_NAMESPACES):
        return name
    for namespace in _SKILL_INVOCATION_NAMESPACES:
        namespaced_name = f'{namespace}{name}'
        if namespaced_name in known_skill_names:
            return namespaced_name
    default_namespace = _default_candidate_namespace(known_skill_names)
    if default_namespace:
        return f'{default_namespace}{name}'
    return name


def _default_candidate_namespace(known_skill_names: frozenset[str]) -> str:
    if any(not name.startswith(_SKILL_INVOCATION_NAMESPACES) for name in known_skill_names):
        return ''
    if any(name.startswith('di-effect-') for name in known_skill_names):
        return 'di-effect-'
    return ''


def _evidence_repo_paths(text: str) -> tuple[str, ...]:
    paths = set()
    for match in _REPO_PATH_RE.finditer(text):
        rel_path = match.group(0).rstrip('.,;:)]}"\'')
        if '/' not in rel_path and rel_path not in {'AGENTS.md', 'README.md', 'di-effect'}:
            continue
        paths.add(rel_path)
    return tuple(sorted(paths))


def _is_ignored_evidence_path(rel_path: str) -> bool:
    return rel_path == 'var' or any(
        rel_path.startswith(prefix) for prefix in _IGNORED_EVIDENCE_PATH_PREFIXES
    )


def _evidence_summary(
    subject: str,
    sources: set[str],
    *,
    source_details: Mapping[str, str] | None = None,
) -> str:
    ordered_sources = sorted(sources)
    preview = ', '.join(ordered_sources[:_MAX_EVIDENCE_SOURCES_PER_ROW])
    if len(ordered_sources) > _MAX_EVIDENCE_SOURCES_PER_ROW:
        preview = f'{preview}, ...'
    summary = f'{len(ordered_sources)} evidence source(s) mention {subject}: {preview}'
    details = _evidence_source_detail_summary(ordered_sources, source_details or {})
    if details:
        summary = f'{summary}; source details: {details}'
    return summary


def _evidence_source_detail_summary(
    ordered_sources: Sequence[str],
    source_details: Mapping[str, str],
) -> str:
    detail_parts = [
        f'{source} => {source_details[source]}'
        for source in ordered_sources[:_MAX_EVIDENCE_SOURCES_PER_ROW]
        if source_details.get(source)
    ]
    if detail_parts and len(source_details) > _MAX_EVIDENCE_SOURCES_PER_ROW:
        detail_parts.append('...')
    return '; '.join(detail_parts)


def _repo_rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()
