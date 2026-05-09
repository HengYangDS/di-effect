"""Refactor opportunity discovery.

Responsibility: discover repository-wide semantic compression opportunities.
Usage: import from opportunity CLI commands and governance tests.
Boundary: read-only source scanning and deterministic report projection only.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections import Counter
from collections import defaultdict
from pathlib import Path
from typing import DefaultDict
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_SCAN_ROOTS = ('packages', 'tests', 'examples', '.githooks')
_LONG_FILE_THRESHOLD = 500
_DUPLICATE_HELPER_THRESHOLD = 4
_PROTOCOL_MATCH_THRESHOLD = 3
_TOP_LIMIT = 80
_PREVIEW_LIMIT = 8
_DEFAULT_WEIGHTS = {
    'large_file': 30,
    'repeated_private_helper': 45,
    'repeated_private_helper_shape': 55,
    'test_protocol_surface': 40,
    'policy_cli_lifecycle': 45,
    'control_plane_projection': 35,
    'mcp_projection': 35,
    'hook_runtime_protocol': 35,
    'example_entrypoint_protocol': 25,
    'core_semantic_density': 30,
}
_DEFAULT_SYNC_POLICY = {
    'provider': 'control_plane',
    'mode': 'local-artifact-first',
    'task_state': 'planned',
    'max_tasks': 40,
}
_LANE_ORDER = (
    'self_discovery',
    'tests',
    'policy',
    'control_plane',
    'mcp',
    'hooks_examples',
    'core',
    'governance',
)
_PROTOCOL_PATTERNS = (
    (
        'test_protocol_surface',
        'tests',
        ('capture', 'assert', 'monkeypatch'),
        'compress repeated test capture/assertion protocol into shared fixtures',
    ),
    (
        'policy_cli_lifecycle',
        'policy',
        ('run_local_prepared_command', 'emit_structured_check_failure', 'cache'),
        'move bespoke policy CLI lifecycle into declared check runners',
    ),
    (
        'control_plane_projection',
        'control_plane',
        ('render', 'projection', 'state'),
        'replace hand-written control-plane projections with declarative view specs',
    ),
    (
        'mcp_projection',
        'mcp',
        ('projection', 'payload', 'server'),
        'reuse MCP projection and payload kernels instead of local server wiring',
    ),
    (
        'hook_runtime_protocol',
        'hooks_examples',
        ('subprocess', 'env', 'Path'),
        'thin hook runtime modules behind package-owned process/env kernels',
    ),
    (
        'example_entrypoint_protocol',
        'hooks_examples',
        ("if __name__ == '__main__'", 'ConsoleOutput'),
        'move example entrypoint/output boilerplate into example runtime helpers',
    ),
    (
        'core_semantic_density',
        'core',
        ('__init__', 'return', 'object'),
        'audit core long-form logic for attrs/table-driven semantic compression',
    ),
)

# ============================================================================
# Public API
# ============================================================================


def build_refactor_opportunity_report(root: Path) -> Dict[str, object]:
    """Build a deterministic whole-repository refactor opportunity report."""
    files = _source_files(root)
    opportunities = []
    opportunities.extend(_large_file_opportunities(root, files))
    opportunities.extend(_duplicate_helper_opportunities(root, files))
    opportunities.extend(_duplicate_helper_shape_opportunities(root, files))
    opportunities.extend(_protocol_opportunities(root, files))
    rows = sorted(
        opportunities,
        key=lambda row: (-int(row['score']), str(row['lane']), str(row['id'])),
    )[:_TOP_LIMIT]
    return {
        'version': 1,
        'scan_roots': list(_SCAN_ROOTS),
        'scanned_files': len(files),
        'opportunity_count': len(rows),
        'opportunities': rows,
        'lane_counts': _lane_counts(rows),
        'kind_counts': _kind_counts(rows),
    }


def render_refactor_opportunity_markdown(payload: Mapping[str, object]) -> str:
    """Render refactor opportunities as a compact Markdown table."""
    rows = mapping_sequence(payload.get('opportunities'))
    lines = [
        '# Refactor Opportunities',
        '',
        f'- Scanned files: {payload.get("scanned_files", 0)}',
        f'- Opportunities: {len(rows)}',
        '',
        '| Lane | Kind | Score | Evidence | Recommendation |',
        '| --- | --- | ---: | --- | --- |',
    ]
    if not rows:
        lines.append('| _none_ | _none_ | 0 | _portfolio clean_ | _none_ |')
    for row in rows:
        lines.append(
            '| `{}` | `{}` | {} | {} | {} |'.format(
                _escape_cell(row.get('lane')),
                _escape_cell(row.get('kind')),
                _escape_cell(row.get('score')),
                _escape_cell(row.get('evidence')),
                _escape_cell(row.get('recommendation')),
            )
        )
    return '\n'.join(lines) + '\n'


def build_refactor_recommendation_report(
    opportunities: Mapping[str, object],
) -> Dict[str, object]:
    """Build ranked recommendations from a refactor opportunity report."""
    rows = list(mapping_sequence(opportunities.get('opportunities')))
    recommendations = [
        {
            'id': row.get('id'),
            'lane': row.get('lane'),
            'title': _recommendation_title(row),
            'score': row.get('score'),
            'evidence': row.get('evidence'),
            'next_action': row.get('recommendation'),
        }
        for row in rows[:20]
    ]
    return {
        'version': 1,
        'source_opportunities': opportunities.get('opportunity_count', len(rows)),
        'recommendation_count': len(recommendations),
        'recommendations': recommendations,
    }


def build_refactor_destructive_lane(
    opportunities: Mapping[str, object],
) -> Dict[str, object]:
    """Build an ordered destructive-refactor lane plan from discovered opportunities."""
    rows = list(mapping_sequence(opportunities.get('opportunities')))
    grouped: DefaultDict[str, List[Mapping[str, object]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get('lane') or 'governance')].append(row)
    stages = []
    for lane in _LANE_ORDER:
        lane_rows = grouped.get(lane, [])[:5]
        if not lane_rows:
            continue
        stages.append(
            {
                'lane': lane,
                'item_count': len(lane_rows),
                'focus': _lane_focus(lane),
                'items': [_lane_item(row) for row in lane_rows],
            }
        )
    return {
        'version': 1,
        'stage_count': len(stages),
        'stages': stages,
    }


def build_refactor_graph_index(opportunities: Mapping[str, object]) -> Dict[str, object]:
    """Build a small graph index for opportunity families and affected paths."""
    rows = list(mapping_sequence(opportunities.get('opportunities')))
    nodes = []
    edges = []
    for row in rows:
        opportunity_id = str(row.get('id') or '')
        if not opportunity_id:
            continue
        lane_id = 'lane:' + str(row.get('lane') or 'governance')
        kind_id = 'kind:' + str(row.get('kind') or 'unknown')
        nodes.extend((lane_id, kind_id, opportunity_id))
        edges.extend(
            (
                {'from': lane_id, 'to': opportunity_id, 'relation': 'contains'},
                {'from': kind_id, 'to': opportunity_id, 'relation': 'classifies'},
            )
        )
    return {
        'version': 1,
        'node_count': len(set(nodes)),
        'edge_count': len(edges),
        'nodes': sorted(set(nodes)),
        'edges': edges,
    }


def build_refactor_task_projection(
    opportunities: Mapping[str, object],
    *,
    provider: str,
) -> Dict[str, object]:
    """Build local task rows for refactor opportunities."""
    tasks = []
    for row in mapping_sequence(opportunities.get('opportunities')):
        tasks.append(
            {
                'id': 'refactor-opportunity:{}'.format(row.get('id')),
                'title': _recommendation_title(row),
                'provider': provider,
                'state': _DEFAULT_SYNC_POLICY['task_state'],
                'source_opportunity': row.get('id'),
                'lane': row.get('lane'),
                'score': row.get('score'),
            }
        )
    return {'version': 1, 'provider': provider, 'task_count': len(tasks), 'tasks': tasks}


def refactor_opportunity_weights() -> Dict[str, object]:
    """Return deterministic refactor opportunity scoring weights."""
    return {'version': 1, 'weights': dict(_DEFAULT_WEIGHTS)}


def refactor_sync_policy() -> Dict[str, object]:
    """Return deterministic refactor opportunity sync policy."""
    return {'version': 1, 'policy': dict(_DEFAULT_SYNC_POLICY)}


# ============================================================================
# Private Helpers
# ============================================================================


def _source_files(root: Path) -> Tuple[Tuple[Path, str, Tuple[str, ...]], ...]:
    files = []
    for rel_root in _SCAN_ROOTS:
        start = root / rel_root
        if not start.exists():
            continue
        for path in sorted(start.rglob('*.py') if start.is_dir() else [start]):
            if _skip_python_file(path):
                continue
            try:
                text, lines = read_text_lines(path, encoding='utf-8')
            except (OSError, UnicodeError):
                continue
            files.append((path, text, tuple(lines)))
    return tuple(files)


def _skip_python_file(path: Path) -> bool:
    if path.suffix != '.py':
        return True
    return bool(set(path.parts) & {'__pycache__', '.mypy_cache', '.pytest_cache', '.ruff_cache'})


def _large_file_opportunities(
    root: Path,
    files: Sequence[Tuple[Path, str, Tuple[str, ...]]],
) -> List[Dict[str, object]]:
    rows = []
    for path, _text, lines in files:
        line_count = len(lines)
        if line_count < _LONG_FILE_THRESHOLD:
            continue
        rel = _repo_rel(root, path)
        lane = _lane_for_path(rel)
        rows.append(
            _row(
                kind='large_file',
                lane=lane,
                path=rel,
                score=_score('large_file', line_count // 25),
                evidence=f'{rel}: {line_count} lines',
                recommendation=_large_file_recommendation(lane),
            )
        )
    return rows


def _duplicate_helper_opportunities(
    root: Path,
    files: Sequence[Tuple[Path, str, Tuple[str, ...]]],
) -> List[Dict[str, object]]:
    helper_paths: DefaultDict[str, List[str]] = defaultdict(list)
    for path, text, _lines in files:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        rel = _repo_rel(root, path)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_helper(node.name):
                helper_paths[node.name].append(rel)
    rows = []
    for name, paths in sorted(helper_paths.items()):
        unique_paths = sorted(set(paths))
        if len(unique_paths) < _DUPLICATE_HELPER_THRESHOLD:
            continue
        lane = _shared_lane(unique_paths)
        rows.append(
            _row(
                kind='repeated_private_helper',
                lane=lane,
                path=';'.join(unique_paths[:_PREVIEW_LIMIT]),
                score=_score('repeated_private_helper', len(unique_paths) * 3),
                evidence=f'{name} appears in {len(unique_paths)} files: {_preview(unique_paths)}',
                recommendation='promote the repeated helper contract into the nearest existing semantic authority',
            )
        )
    return rows


def _duplicate_helper_shape_opportunities(
    root: Path,
    files: Sequence[Tuple[Path, str, Tuple[str, ...]]],
) -> List[Dict[str, object]]:
    shape_members: DefaultDict[str, List[Tuple[str, str]]] = defaultdict(list)
    for path, text, _lines in files:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        rel = _repo_rel(root, path)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_helper(node.name):
                shape_members[_helper_shape_key(node)].append((rel, node.name))
    rows = []
    for members in shape_members.values():
        unique_paths = sorted({path for path, _name in members})
        if len(unique_paths) < _DUPLICATE_HELPER_THRESHOLD:
            continue
        names = sorted({name for _path, name in members})
        lane = _shared_lane(unique_paths)
        rows.append(
            _row(
                kind='repeated_private_helper_shape',
                lane=lane,
                path=';'.join(unique_paths[:_PREVIEW_LIMIT]),
                score=_score('repeated_private_helper_shape', len(unique_paths) * 3),
                evidence=(
                    f'helper body shape appears in {len(unique_paths)} files '
                    f'via {_preview(names)}: {_preview(unique_paths)}'
                ),
                recommendation='promote identical helper behavior into the nearest existing semantic authority',
            )
        )
    return rows


def _protocol_opportunities(
    root: Path,
    files: Sequence[Tuple[Path, str, Tuple[str, ...]]],
) -> List[Dict[str, object]]:
    rows = []
    for kind, lane, tokens, recommendation in _PROTOCOL_PATTERNS:
        matches = [
            _repo_rel(root, path)
            for path, text, _lines in files
            if _path_in_lane(_repo_rel(root, path), lane) and _contains_protocol(text, tokens)
        ]
        if len(matches) < _PROTOCOL_MATCH_THRESHOLD:
            continue
        rows.append(
            _row(
                kind=kind,
                lane=lane,
                path=';'.join(matches[:_PREVIEW_LIMIT]),
                score=_score(kind, len(matches) * 2),
                evidence=f'{len(matches)} matching files: {_preview(sorted(matches))}',
                recommendation=recommendation,
            )
        )
    return rows


def _row(
    *,
    kind: str,
    lane: str,
    path: str,
    score: int,
    evidence: str,
    recommendation: str,
) -> Dict[str, object]:
    return {
        'id': _row_id(kind, lane, evidence),
        'kind': kind,
        'lane': lane,
        'path': path,
        'score': score,
        'evidence': evidence,
        'recommendation': recommendation,
    }


def _row_id(kind: str, lane: str, evidence: str) -> str:
    token = ''.join(char if char.isalnum() else '-' for char in evidence.lower())
    compact = '-'.join(part for part in token.split('-') if part)
    return f'{lane}:{kind}:{compact[:80]}'


def _score(kind: str, bonus: int) -> int:
    return min(100, int(_DEFAULT_WEIGHTS.get(kind, 20)) + bonus)


def _is_helper(name: str) -> bool:
    return name.startswith('_') and not name.startswith('__') and name not in {'_run', '_main'}


def _helper_shape_key(node: ast.AST) -> str:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return ast.dump(node, annotate_fields=True, include_attributes=False)
    function_kind = 'async' if isinstance(node, ast.AsyncFunctionDef) else 'sync'
    signature = ast.dump(node.args, annotate_fields=True, include_attributes=False)
    body = ast.dump(ast.Module(body=list(node.body), type_ignores=[]), include_attributes=False)
    return f'{function_kind}:{signature}:{body}'


def _contains_protocol(text: str, tokens: Sequence[str]) -> bool:
    return sum(1 for token in tokens if token in text) >= min(2, len(tokens))


def _repo_rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _lane_for_path(rel: str) -> str:
    if rel.startswith('tests/'):
        return 'tests'
    if '/repo/policy/' in rel or rel.startswith(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/'
    ):
        return 'policy'
    if 'control_plane' in rel:
        return 'control_plane'
    if '/mcp/' in rel or rel.startswith('tools/mcp/'):
        return 'mcp'
    if rel.startswith(('.githooks/', 'examples/')):
        return 'hooks_examples'
    if rel.startswith(('packages/di-effect-core/', 'packages/di-effect-cli/')):
        return 'core'
    if '/opportunity/' in rel:
        return 'self_discovery'
    return 'governance'


def _path_in_lane(rel: str, lane: str) -> bool:
    return _lane_for_path(rel) == lane


def _shared_lane(paths: Sequence[str]) -> str:
    counts = Counter(_lane_for_path(path) for path in paths)
    lane, _count = counts.most_common(1)[0]
    return lane


def _large_file_recommendation(lane: str) -> str:
    recommendations = {
        'tests': 'move repeated setup and assertions into existing test support fixtures',
        'policy': 'split scanner semantics from CLI lifecycle through existing check runners',
        'control_plane': 'turn repeated state/view branches into declarative projection specs',
        'mcp': 'reuse MCP payload/projection kernels and keep server modules thin',
        'hooks_examples': 'delegate hook/example runtime boilerplate to package-owned kernels',
        'core': 'prefer attrs/table-driven semantic authorities where logic repeats',
    }
    return recommendations.get(
        lane, 'extract only stable repeated semantics into an existing authority'
    )


def _lane_focus(lane: str) -> str:
    focus = {
        'self_discovery': 'keep opportunity detection active and machine-readable',
        'tests': 'compress repeated assertions and fixtures first',
        'policy': 'collapse bespoke CLI/cache/report lifecycle',
        'control_plane': 'declaratively project state and views',
        'mcp': 'reuse projection payload kernels',
        'hooks_examples': 'thin wrappers over package-owned runtime kernels',
        'core': 'raise semantic density without hiding core behavior',
        'governance': 'convert discovered drift into front-door gates',
    }
    return focus.get(lane, 'semantic convergence')


def _lane_item(row: Mapping[str, object]) -> Dict[str, object]:
    return {
        'id': row.get('id'),
        'kind': row.get('kind'),
        'score': row.get('score'),
        'evidence': row.get('evidence'),
        'action': row.get('recommendation'),
    }


def _recommendation_title(row: Mapping[str, object]) -> str:
    return '{} {}: {}'.format(row.get('lane'), row.get('kind'), row.get('evidence'))


def _lane_counts(rows: Sequence[Mapping[str, object]]) -> Dict[str, int]:
    return dict(sorted(Counter(str(row.get('lane')) for row in rows).items()))


def _kind_counts(rows: Sequence[Mapping[str, object]]) -> Dict[str, int]:
    return dict(sorted(Counter(str(row.get('kind')) for row in rows).items()))


def _preview(values: Sequence[str]) -> str:
    shown = list(values[:_PREVIEW_LIMIT])
    suffix = '' if len(values) <= _PREVIEW_LIMIT else f', ... +{len(values) - _PREVIEW_LIMIT} more'
    return ', '.join(shown) + suffix


def _escape_cell(value: object) -> str:
    return str(value or '').replace('|', '\\|')
