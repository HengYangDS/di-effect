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

from di_effect_stdlib.config.loaders.formats.jsonl.load import tail_jsonl_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.repo.opportunity.evidence.hook_timing import HOOK_TIMING_EVIDENCE_FILES
from di_effect_tooling.repo.opportunity.evidence.hook_timing import (
    hook_timing_unresolved_budget_overrun_detail,
)
from di_effect_tooling.repo.opportunity.evidence.hook_timing import is_hook_timing_evidence_file
from di_effect_tooling.repo.opportunity.evidence.remote_ci import CI_RUNTIME_PARITY_SKILL
from di_effect_tooling.repo.opportunity.evidence.remote_ci import (
    is_remote_ci_pipeline_evidence_file,
)
from di_effect_tooling.repo.opportunity.evidence.remote_ci import (
    remote_ci_unresolved_runtime_residual_detail,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import SKILLS_HISTORY_DIR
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
_META_SKILL_MARKER_RE = re.compile(
    r'\b(?:missing|needed|candidate|new)?\s*meta[-\s]?skill(?:\s+opportunity)?\s*[:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_CJK_META_SKILL_MARKER_RE = re.compile(
    r'(?:缺少|需要|候选|新增|新的?)?\s*(?:meta[-\s]?skill|元技能|元\s*skill)'
    r'(?:机会|缺口)?\s*[\uFF1A:=]\s*([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_META_SKILL_SIGNAL_GROUPS = {
    'compose': (
        'compose skills',
        'skill composition',
        'skill orchestration',
        'chain skills',
        'skill conflict',
        'multi-skill',
        'skill handoff',
        'skill ordering',
        '技能组合',
        '技能编排',
        '多技能',
        '技能冲突',
        '技能交接',
        '技能排序',
    ),
    'evaluate': (
        'activation miss',
        'false negative skill',
        'false positive skill',
        'skill proof',
        'skill evaluation',
        'skill near miss',
        'skill routing miss',
        'wrong skill triggered',
        'routing correction',
        'forward-test',
        'negative control',
        'trigger accuracy',
        'fresh-agent',
        'overfit audit',
        'new skill discovery',
        'new-skill discovery',
        'skill discovery gap',
        'skill opportunity discovery',
        'skill self-discovery',
        'self-discovery',
        'self discovery',
        'timing budget exceeded',
        'feedback loop latency',
        '技能触发错误',
        '技能触发误判',
        '技能路由错误',
        '路由错了',
        '触发错误',
        '漏触发',
        '误触发',
        '负控',
        '负面控制',
        '前向测试',
        '新技能发现',
        '新 skill 发现',
        '新skills发现',
        '技能发现缺口',
        '技能机会发现',
        '发现新技能',
        '发现新 skill',
        '发现新skill',
        '自我发现',
    ),
    'lifecycle': (
        'split skill',
        'retire skill',
        'merge skill',
        'skill migration',
        'skill version',
        'skill lifecycle',
        'stale skill',
        'skill decay',
        'reference drift',
        'command drift',
        '拆分技能',
        '退休技能',
        '合并技能',
        '技能迁移',
        '技能版本',
        '技能生命周期',
        '技能过时',
        '技能衰减',
        '引用漂移',
        '命令漂移',
        '陈旧技能',
    ),
    'represent': (
        'skill schema',
        'structured skill',
        'machine-readable skill',
        'skill representation',
        'skill inventory',
        '技能schema',
        '技能 schema',
        '结构化技能',
        '机器可读技能',
        '技能表示',
        '技能清单',
        '技能元数据',
    ),
    'safety': (
        'skill security',
        'skill supply-chain',
        'malicious skill',
        'skill trust',
        'skill injection',
        '技能安全',
        '技能供应链',
        '恶意技能',
        '技能信任',
        '技能注入',
        '提示注入',
        '外部技能',
    ),
}
_REPO_PATH_RE = re.compile(
    r'(?<![\w./$-])'
    r'(?:AGENTS\.md|README\.md|di-effect|\.config|\.github|\.gitlab|\.githooks|docs|examples|'
    r'openspec|packages|resources|rules|skills|system|tests|tools|var)'
    r'(?:/[A-Za-z0-9][A-Za-z0-9_./@{}+=,:~-]*)?'
)
_EVIDENCE_FILE_SUFFIXES = frozenset(('.json', '.jsonl', '.log', '.md', '.txt'))
_EVIDENCE_ROOTS = (
    Path('var/evidence'),
    Path(SKILLS_HISTORY_DIR),
)
_EVIDENCE_FILES = (Path('var/tools/control_plane/events.log'),)
_GENERATED_POLICY_EVIDENCE_NAMES = frozenset(('manifest.json', 'policy-gates.log'))
_GENERATED_POLICY_GOVERNANCE_FACT_PREFIX = 'governance-facts-'
_MAX_EVIDENCE_FILE_BYTES = 200_000
_MAX_EVIDENCE_JSONL_TAIL_LINES = 2000
_MAX_EVIDENCE_SOURCES_PER_ROW = 5
_MIN_UNCOVERED_PATH_SOURCES = 2
_IGNORED_EVIDENCE_PATH_PREFIXES = ('var/',)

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
    for evidence_file in evidence_files:
        rel_source = _repo_rel(root, evidence_file)
        if is_hook_timing_evidence_file(rel_source):
            hook_timing_detail = hook_timing_unresolved_budget_overrun_detail(
                _read_limited_text(evidence_file)
            )
            if hook_timing_detail is not None:
                meta_skill_sources['evaluate'].add(rel_source)
                if hook_timing_detail:
                    meta_skill_source_details['evaluate'][rel_source] = hook_timing_detail
            continue
        if is_remote_ci_pipeline_evidence_file(rel_source):
            remote_ci_detail = remote_ci_unresolved_runtime_residual_detail(
                _read_limited_text(evidence_file)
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
        )
    return (
        unknown_skill_sources,
        uncovered_path_sources,
        meta_skill_sources,
        meta_skill_source_details,
        existing_skill_sources,
        existing_skill_source_details,
    )


def _collect_text_evidence_source(
    *,
    text: str,
    rel_source: str,
    contract_rows: Sequence[Mapping[str, object]],
    known_skill_names: frozenset[str],
    unknown_skill_sources: dict[str, set[str]],
    uncovered_path_sources: dict[str, set[str]],
    meta_skill_sources: dict[str, set[str]],
) -> None:
    for meta_skill_key in _evidence_meta_skill_keys(text):
        meta_skill_sources[meta_skill_key].add(rel_source)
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
                f'candidate:meta:{meta_skill_key}',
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
            )
        )
    return rows


def _existing_skill_rows(
    existing_skill_sources: Mapping[str, set[str]],
    existing_skill_source_details: Mapping[str, Mapping[str, str]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for skill_name, sources in sorted(existing_skill_sources.items()):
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
                'ci_runtime_residual_evidence',
                40,
                _evidence_summary(
                    'ci-runtime-parity residual',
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
) -> dict[str, object]:
    row: dict[str, object] = {
        'id': re.sub(r'[^A-Za-z0-9_.:-]+', '-', f'{skill}:{issue}').strip('-'),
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
    for relative_file in _EVIDENCE_FILES:
        path = root / relative_file
        if path.is_file():
            files.append(path)
    for relative_file in HOOK_TIMING_EVIDENCE_FILES:
        path = root / relative_file
        if path.is_file():
            files.append(path)
    return tuple(sorted(set(files)))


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
            errors=EXTERNAL_TEXT_ERRORS,
        )
        if not lines:
            return ''
        return '{}\n'.format('\n'.join(lines))
    return ''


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
    names.difference_update(
        match.group(1).lower() for match in _META_SKILL_MARKER_RE.finditer(text)
    )
    names.difference_update(
        match.group(1).lower() for match in _CJK_META_SKILL_MARKER_RE.finditer(text)
    )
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


def _evidence_meta_skill_keys(text: str) -> tuple[str, ...]:
    lowered_text = text.lower()
    keys = {match.group(1).lower() for match in _META_SKILL_MARKER_RE.finditer(text)}
    keys.update(match.group(1).lower() for match in _CJK_META_SKILL_MARKER_RE.finditer(text))
    for key, tokens in _META_SKILL_SIGNAL_GROUPS.items():
        if any(token in lowered_text for token in tokens):
            keys.add(key)
    return tuple(sorted(keys))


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
    if not detail_parts:
        return ''
    if len(source_details) > _MAX_EVIDENCE_SOURCES_PER_ROW:
        detail_parts.append('...')
    return '; '.join(detail_parts)


def _repo_rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()
