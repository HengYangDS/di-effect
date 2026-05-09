"""Agentic Mermaid workflow candidate scoring."""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.runtime.shape import float_value

# ============================================================================
# Types and Constants
# ============================================================================

_NODE_RE = re.compile(r'^\s*([A-Za-z0-9_]+)@\{')
_EDGE_RE = re.compile(r'^\s*([A-Za-z0-9_]+)\s*-[.\-]*>\s*([A-Za-z0-9_]+)')
_LABEL_RE = re.compile(r'label:\s*"([^"]+)"')
_CANDIDATE_TIE_PREFERENCE = {'likec4-dot': 2, 'likec4-wasm': 1}
_LONG_LABEL_LENGTH = 24
_HUB_DEGREE_THRESHOLD = 6

# ============================================================================
# Public API
# ============================================================================


def score_mermaid_text(text: str) -> Dict[str, int]:
    """Extract graph quality metrics from Mermaid text."""
    order: Dict[str, int] = {}
    degree: Dict[str, int] = {}
    edges: List[Tuple[str, str]] = []
    long_labels = 0
    for line in text.splitlines():
        node_match = _NODE_RE.match(line)
        if node_match:
            node_id = node_match.group(1)
            if node_id not in order:
                order[node_id] = len(order)
            degree.setdefault(node_id, 0)
        edge_match = _EDGE_RE.match(line)
        if edge_match:
            src, dst = edge_match.group(1), edge_match.group(2)
            edges.append((src, dst))
            degree[src] = degree.get(src, 0) + 1
            degree[dst] = degree.get(dst, 0) + 1
        for label in _LABEL_RE.findall(line):
            if len(label.strip()) > _LONG_LABEL_LENGTH:
                long_labels += 1
    back_edges = sum(
        1 for src, dst in edges if src in order and dst in order and order[dst] < order[src]
    )
    hubs = sum(1 for value in degree.values() if value > _HUB_DEGREE_THRESHOLD)
    return {
        'nodes': len(order),
        'edges': len(edges),
        'back_edges': back_edges,
        'long_labels': long_labels,
        'hubs': hubs,
    }


def select_candidate(scored: Dict[str, Dict[str, object]]) -> Tuple[str, bool]:
    """Select candidate by score, then deterministic preference for ties."""
    selected = max(
        scored,
        key=lambda name: (
            float_value(scored[name].get('score')),
            _CANDIDATE_TIE_PREFERENCE.get(name, 0),
            name,
        ),
    )
    selected_score = float_value(scored[selected].get('score'))
    tie_break_applied = (
        sum(1 for metrics in scored.values() if float_value(metrics.get('score')) == selected_score)
        > 1
    )
    return selected, tie_break_applied
