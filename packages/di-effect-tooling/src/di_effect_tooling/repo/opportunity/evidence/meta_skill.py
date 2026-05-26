"""Meta-skill evidence signal parsing.

Responsibility: classify bounded text evidence into stable meta-skill families.
Usage: called by skill opportunity evidence mining.
Boundary: text token classification only; no filesystem or contract access.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Types and Constants
# ============================================================================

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
_META_SKILL_DETAIL_TOKENS = {
    'evaluate': (
        'new skill discovery',
        'new-skill discovery',
        'skill discovery gap',
        'skill opportunity discovery',
        'skill self-discovery',
        'self-discovery',
        'self discovery',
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
}

# ============================================================================
# Public API
# ============================================================================


def evidence_meta_skill_keys(text: str) -> tuple[str, ...]:
    """Return stable meta-skill family keys mentioned by text evidence."""
    lowered_text = text.lower()
    keys = set(evidence_explicit_meta_skill_names(text))
    for key, tokens in _META_SKILL_SIGNAL_GROUPS.items():
        if any(token in lowered_text for token in tokens):
            keys.add(key)
    return tuple(sorted(keys))


def evidence_explicit_meta_skill_names(text: str) -> tuple[str, ...]:
    """Return explicit meta-skill candidate names from text evidence."""
    names = {match.group(1).lower() for match in _META_SKILL_MARKER_RE.finditer(text)}
    names.update(match.group(1).lower() for match in _CJK_META_SKILL_MARKER_RE.finditer(text))
    return tuple(sorted(names))


def evidence_meta_skill_source_details(text: str) -> dict[str, str]:
    """Return compact source detail for actionable meta-skill evidence phrases."""
    lowered_text = text.lower()
    details: dict[str, str] = {}
    for key, tokens in _META_SKILL_DETAIL_TOKENS.items():
        for token in tokens:
            if token.lower() in lowered_text:
                details[key] = f'matched={_compact_evidence_detail(token)}'
                break
    return details


# ============================================================================
# Private Helpers
# ============================================================================


def _compact_evidence_detail(value: str, *, limit: int = 80) -> str:
    text = ' '.join(str(value).split())
    if len(text) <= limit:
        return text
    return f'{text[: limit - 3]}...'
