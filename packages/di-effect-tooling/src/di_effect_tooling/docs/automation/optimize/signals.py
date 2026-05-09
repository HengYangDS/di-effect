"""Docs auto-optimization signal extraction."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.text import read_text_lines

# ============================================================================
# Types and Constants
# ============================================================================

_FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
_FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')
_COMPACT_BOLD_LABEL_RE = re.compile(r'\*\*[^*]+\*\*:\s+\S')
_LIST_ITEM_RE = re.compile(r'^(?:[-*+]\s+|\d+\.\s+)')
_LONG_LABEL_RE = re.compile(r'"([^"\n]{1,})"')
_BR_TAG_RE = re.compile(r'<br\s*/?>', re.IGNORECASE)
_INLINE_RENDERER_RE = re.compile(r'"defaultRenderer"\s*:\s*"(dagre|elk)"')
_INLINE_NEUTRAL_RE = re.compile(
    r'%%\{init:\s*\{.*?"theme"\s*:\s*"neutral".*?}%%',
    re.IGNORECASE | re.DOTALL,
)
_INIT_RE = re.compile(r'^\s*%%\{init:\s*(\{.*\})\s*}%%\s*$')
_MIN_COMPACT_BOLD_LABELS = 3
_DEFAULT_LONG_LABEL_LIMIT = 18
_DEFAULT_MERMAID_CONFIG_PATH = Path('.config/lint/markdown/mermaid.json')
_VALID_RENDERERS = {'dagre', 'elk'}
_DEFAULT_SPACING_BASELINE = {
    'nodeSpacing': 36.0,
    'rankSpacing': 44.0,
    'padding': 8.0,
}

# ============================================================================
# Public API
# ============================================================================


def analyze_scope(*, scope: List[Path], root: Path) -> Dict[str, object]:
    """Analyze selected Markdown files and return optimization signals."""
    files: List[Dict[str, object]] = []
    global_renderer = _read_global_mermaid_renderer(root=root)
    spacing_baseline = _read_mermaid_spacing_baseline(root=root)
    totals: Dict[str, int] = {
        'mermaid_blocks': 0,
        'mermaid_inline_default_renderer': 0,
        'mermaid_inline_default_renderer_redundant': 0,
        'mermaid_inline_default_renderer_override': 0,
        'mermaid_inline_neutral_theme': 0,
        'mermaid_compact_spacing_overrides': 0,
        'mermaid_long_labels': 0,
        'markdown_compact_metric_lines': 0,
    }
    for path in scope:
        try:
            text, lines = read_text_lines(path, encoding='utf-8')
        except OSError:
            continue
        blocks = _extract_mermaid_blocks(text)
        compact_metric_lines = _count_compact_metric_lines(lines)
        inline_renderer_total = 0
        inline_renderer_redundant = 0
        inline_renderer_override = 0
        for block in blocks:
            total, redundant, override = _count_inline_renderer_signals(
                block,
                global_renderer=global_renderer,
            )
            inline_renderer_total += total
            inline_renderer_redundant += redundant
            inline_renderer_override += override
        record: Dict[str, object] = {
            'path': path.relative_to(root).as_posix(),
            'mermaid_blocks': len(blocks),
            'mermaid_inline_default_renderer': inline_renderer_total,
            'mermaid_inline_default_renderer_redundant': inline_renderer_redundant,
            'mermaid_inline_default_renderer_override': inline_renderer_override,
            'mermaid_inline_neutral_theme': sum(
                1 for block in blocks if _INLINE_NEUTRAL_RE.search(block)
            ),
            'mermaid_compact_spacing_overrides': sum(
                _count_compact_spacing_overrides(block, spacing_baseline=spacing_baseline)
                for block in blocks
            ),
            'mermaid_long_labels': sum(_count_long_mermaid_labels(block) for block in blocks),
            'markdown_compact_metric_lines': compact_metric_lines,
        }
        files.append(record)
        for key in totals:
            totals[key] += int(cast(int, record[key]))
    return {'totals': totals, 'files': files}


# ============================================================================
# Private Helpers
# ============================================================================


def _extract_mermaid_blocks(text: str) -> List[str]:
    blocks: List[str] = []
    in_mermaid = False
    fence_char = ''
    fence_len = 0
    current: List[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not in_mermaid:
            start = _FENCE_START_RE.match(stripped)
            if not start:
                continue
            marker = start.group(1)
            in_mermaid = True
            fence_char = marker[0]
            fence_len = len(marker)
            current = []
            continue
        end = _FENCE_END_RE.match(stripped)
        if end and end.group(1)[0] == fence_char and len(end.group(1)) >= fence_len:
            blocks.append('\n'.join(current))
            in_mermaid = False
            fence_char = ''
            fence_len = 0
            current = []
            continue
        current.append(line)
    return blocks


def _count_compact_metric_lines(lines: List[str]) -> int:
    count = 0
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith(('#', '>', '|')):
            continue
        if _LIST_ITEM_RE.match(stripped) or '|' in stripped:
            continue
        if len(list(_COMPACT_BOLD_LABEL_RE.finditer(stripped))) >= _MIN_COMPACT_BOLD_LABELS:
            count += 1
    return count


def _count_long_mermaid_labels(block: str, *, limit: int = _DEFAULT_LONG_LABEL_LIMIT) -> int:
    count = 0
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('%%'):
            continue
        for match in _LONG_LABEL_RE.finditer(line):
            label = match.group(1).strip()
            segments = [part.strip() for part in _BR_TAG_RE.split(label)]
            visible_len = max((len(part) for part in segments if part), default=0)
            if visible_len > limit:
                count += 1
    return count


def _count_inline_renderer_signals(
    block: str,
    *,
    global_renderer: Optional[str],
) -> Tuple[int, int, int]:
    total = 0
    redundant = 0
    override = 0
    for match in _INLINE_RENDERER_RE.finditer(block):
        total += 1
        renderer = match.group(1)
        if global_renderer is not None and renderer == global_renderer:
            redundant += 1
        else:
            override += 1
    return total, redundant, override


def _count_compact_spacing_overrides(
    block: str,
    *,
    spacing_baseline: Dict[str, float],
) -> int:
    for line in block.splitlines():
        init_match = _INIT_RE.match(line.strip())
        if not init_match:
            continue
        try:
            payload = json.loads(init_match.group(1))
        except json.JSONDecodeError:
            continue
        flowchart = payload.get('flowchart') if isinstance(payload, dict) else None
        if not isinstance(flowchart, dict):
            continue
        flowchart_mapping = cast(Dict[str, object], flowchart)
        for key, threshold in spacing_baseline.items():
            value = flowchart_mapping.get(key)
            if isinstance(value, (int, float)) and float(value) < float(threshold):
                return 1
        return 0
    return 0


def _read_global_mermaid_renderer(*, root: Path) -> Optional[str]:
    path = root / _DEFAULT_MERMAID_CONFIG_PATH
    if not path.is_file():
        return None
    try:
        payload = load_json_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return None
    flowchart = payload.get('flowchart') if isinstance(payload, dict) else None
    flowchart_mapping = cast(Dict[str, object], flowchart) if isinstance(flowchart, dict) else {}
    renderer = flowchart_mapping.get('defaultRenderer')
    return renderer if isinstance(renderer, str) and renderer in _VALID_RENDERERS else None


def _read_mermaid_spacing_baseline(*, root: Path) -> Dict[str, float]:
    baseline = dict(_DEFAULT_SPACING_BASELINE)
    path = root / _DEFAULT_MERMAID_CONFIG_PATH
    if not path.is_file():
        return baseline
    try:
        payload = load_json_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return baseline
    flowchart = payload.get('flowchart') if isinstance(payload, dict) else None
    if not isinstance(flowchart, dict):
        return baseline
    flowchart_mapping = cast(Dict[str, object], flowchart)
    for key in baseline:
        value = flowchart_mapping.get(key)
        if isinstance(value, (int, float)):
            baseline[key] = float(value)
    return baseline
