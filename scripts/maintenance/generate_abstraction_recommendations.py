"""Generate abstraction/unification recommendations from opportunities and graph index."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON
from di_effect_tooling.repo.opportunity_defaults import (
    REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN,
)
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_GRAPH_INDEX_JSON
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_JSON
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    opportunities_path=REFACTOR_OPPORTUNITIES_JSON,
    graph_index_path=REFACTOR_GRAPH_INDEX_JSON,
    output_json_path=REFACTOR_ABSTRACTION_RECOMMENDATIONS_JSON,
    output_markdown_path=REFACTOR_ABSTRACTION_RECOMMENDATIONS_MARKDOWN,
    top=20,
)

_UNIFY_ACTIONS = {'unify-shared-substrate', 'extract-shared-kernel', 'introduce-ir-substrate'}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate abstraction recommendations.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    opportunities_path: str = typer.Option(
        _DEFAULTS.opportunities_path,
        '--opportunities-path',
        help='Refactor opportunities JSON path.',
    ),
    graph_index_path: str = typer.Option(
        _DEFAULTS.graph_index_path,
        '--graph-index-path',
        help='Graph index JSON path.',
    ),
    output_json_path: str = typer.Option(
        _DEFAULTS.output_json_path,
        '--output-json-path',
        help='Output JSON path for abstraction recommendations.',
    ),
    output_markdown_path: str = typer.Option(
        _DEFAULTS.output_markdown_path,
        '--output-markdown-path',
        help='Output Markdown path for abstraction recommendations.',
    ),
    top: int = typer.Option(
        _DEFAULTS.top,
        '--top',
        min=1,
        help='Maximum number of recommendations.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate recommendations and emit JSON/Markdown artifacts."""
    args = SimpleNamespace(
        opportunities_path=opportunities_path,
        graph_index_path=graph_index_path,
        output_json_path=output_json_path,
        output_markdown_path=output_markdown_path,
        top=top,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute recommendation generation."""
    root = repo_root()
    opportunities = _load_json(resolve_repo_path(root, str(args.opportunities_path))).get(
        'opportunities'
    )
    graph = _load_json(resolve_repo_path(root, str(args.graph_index_path)))
    rows = _build_recommendations(
        opportunities=opportunities if isinstance(opportunities, list) else [],
        graph=graph,
        top=int(args.top),
    )
    payload = {
        'generated_at': _utc_now(),
        'inputs': {
            'opportunities_path': str(resolve_repo_path(root, str(args.opportunities_path))),
            'graph_index_path': str(resolve_repo_path(root, str(args.graph_index_path))),
        },
        'total': len(rows),
        'items': rows,
    }
    output_json = resolve_repo_path(root, str(args.output_json_path))
    output_markdown = resolve_repo_path(root, str(args.output_markdown_path))
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_markdown.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8'
    )
    output_markdown.write_text(_render_markdown(payload), encoding='utf-8')
    emit_line('Abstraction recommendations: total={0} output={1}'.format(len(rows), output_json))
    return 0


def _build_recommendations(
    *,
    opportunities: Sequence[Dict[str, object]],
    graph: Dict[str, object],
    top: int,
) -> List[Dict[str, object]]:
    """Build recommendation cards from opportunity and graph evidence."""
    out_degree = _graph_degree_map(graph=graph, key='top_out_degree')
    in_degree = _graph_degree_map(graph=graph, key='top_in_degree')
    rows: List[Dict[str, object]] = []
    for item in opportunities:
        if not isinstance(item, dict):
            continue
        action = str(item.get('action') or '')
        if action not in _UNIFY_ACTIONS:
            continue
        candidate_files = _candidate_files(item)
        if not candidate_files:
            continue
        substrate = _suggest_substrate(candidate_files, action=action)
        score = int(item.get('score') or 0)
        graph_bonus = max(
            out_degree.get(candidate_files[0], 0), in_degree.get(candidate_files[0], 0)
        )
        rec_score = score + min(10, graph_bonus)
        rows.append(
            {
                'opportunity_id': str(item.get('id') or ''),
                'action': action,
                'domain': str(item.get('domain') or ''),
                'recommendation_score': rec_score,
                'source_score': score,
                'substrate_target': substrate,
                'candidate_files': candidate_files[:12],
                'principles': list(item.get('principles') or []),
                'summary': str(item.get('summary') or ''),
                'execution_plan': _plan_steps(
                    action=action, substrate=substrate, files=candidate_files
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            -int(row.get('recommendation_score') or 0),
            str(row.get('substrate_target') or ''),
        )
    )
    return rows[:top]


def _graph_degree_map(*, graph: Dict[str, object], key: str) -> Dict[str, int]:
    """Build path->degree map from graph metrics entry."""
    metrics = graph.get('metrics')
    if not isinstance(metrics, dict):
        return {}
    rows = metrics.get(key)
    if not isinstance(rows, list):
        return {}
    mapped: Dict[str, int] = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        path = str(item.get('path') or '')
        if not path:
            continue
        mapped[path] = int(item.get('degree') or 0)
    return mapped


def _candidate_files(item: Dict[str, object]) -> List[str]:
    """Extract candidate files from opportunity evidence."""
    files = item.get('files')
    if isinstance(files, list):
        values = sorted({str(path).replace('\\', '/') for path in files if str(path).strip()})
        if values:
            return values
    details = item.get('details')
    if not isinstance(details, dict):
        return []
    collected: Set[str] = set()
    for value in details.values():
        if not isinstance(value, dict):
            continue
        sample = value.get('sample_paths') or value.get('sample_files')
        if not isinstance(sample, list):
            continue
        for path in sample:
            token = str(path).replace('\\', '/').strip()
            if token:
                collected.add(token)
    return sorted(collected)


def _suggest_substrate(files: Sequence[str], *, action: str) -> str:
    """Suggest target substrate path from candidate files."""
    if action == 'introduce-ir-substrate':
        return 'packages/di-effect-core/src/di_effect_core/ir/core.py'
    prefixes: Dict[str, int] = {}
    for path in files:
        parts = str(path).split('/')
        if len(parts) < 2:
            continue
        prefix = '/'.join(parts[:2])
        prefixes[prefix] = prefixes.get(prefix, 0) + 1
    if not prefixes:
        return 'packages/di-effect-core/src/di_effect_core/shared/substrate.py'
    dominant = sorted(prefixes.items(), key=lambda row: (-row[1], row[0]))[0][0]
    return '{0}/_shared/substrate.py'.format(dominant)


def _plan_steps(*, action: str, substrate: str, files: Sequence[str]) -> List[str]:
    """Build concise execution plan steps for one recommendation."""
    steps = [
        'Create substrate module: {0}'.format(substrate),
        'Extract shared logic from candidate files into substrate APIs.',
        'Migrate callers and remove duplicated implementations.',
    ]
    if action == 'introduce-ir-substrate':
        steps.insert(1, 'Introduce IR schema + adapter layer for cross-language execution.')
    steps.append('Run diff validation and remove deprecated/re-export/shim surfaces.')
    if files:
        steps.append('Touch priority files first: {0}'.format(', '.join(files[:5])))
    return steps


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render recommendation payload to Markdown."""
    items = payload.get('items')
    if not isinstance(items, list):
        items = []
    lines = [
        '# Abstraction Recommendations',
        '',
        '- Generated at: {0}'.format(payload.get('generated_at', '')),
        '- Total: {0}'.format(payload.get('total', 0)),
        '',
    ]
    if not items:
        lines.append('- No abstraction recommendations.')
        lines.append('')
        return '\n'.join(lines)
    for item in items:
        if not isinstance(item, dict):
            continue
        lines.append(
            '- `{0}` | score={1} | action={2}'.format(
                str(item.get('substrate_target') or ''),
                int(item.get('recommendation_score') or 0),
                str(item.get('action') or ''),
            )
        )
        lines.append('  - domain: {0}'.format(str(item.get('domain') or '')))
        lines.append('  - summary: {0}'.format(str(item.get('summary') or '')))
        files = item.get('candidate_files')
        if isinstance(files, list) and files:
            lines.append('  - files: {0}'.format(', '.join(str(path) for path in files[:8])))
        steps = item.get('execution_plan')
        if isinstance(steps, list):
            lines.append('  - plan: {0}'.format(' | '.join(str(step) for step in steps)))
    lines.append('')
    return '\n'.join(lines)


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON payload with fallback."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
