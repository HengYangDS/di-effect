"""Generate a read-only visual dashboard for OpenSpec, runtime tasks, and feature workspaces.

This script only reads repository artifacts and writes derived dashboard outputs. It does not mutate
OpenSpec documents, work-tracking state, or feature-workspace state.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from html import escape
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.collaboration_artifact_defaults import AGENTIC_VISUALIZER_DASHBOARD_JSON
from di_effect_tooling.repo.collaboration_artifact_defaults import AGENTIC_VISUALIZER_INDEX_HTML
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

OPEN_SPEC_ROOTS = (
    'openspec/specs',
    'openspec/changes',
)
OPEN_SPEC_CONTROL_NAMES = {'README.md', 'template.md'}

_FRONT_MATTER_KEY_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$')

_DEFAULTS = SimpleNamespace(
    output_json=Path(AGENTIC_VISUALIZER_DASHBOARD_JSON),
    output_html=Path(AGENTIC_VISUALIZER_INDEX_HTML),
    agents_events=Path('var/tools/agents/events.log'),
    evidence_root=Path('var/evidence'),
    workflow_summary_name='agentic-workflow-summary.json',
    feature_workspace=Path('var/tools/feature-workspace-dashboard'),
    max_docs=200,
    max_tasks=200,
    max_features=200,
    max_recent_events=50,
    max_workflow_summaries=20,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate read-only agentic visual dashboard artifacts.', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    output_json: Path = typer.Option(  # noqa: B008
        _DEFAULTS.output_json,
        '--output-json',
        help='Dashboard JSON output path.',
    ),
    output_html: Path = typer.Option(  # noqa: B008
        _DEFAULTS.output_html,
        '--output-html',
        help='Dashboard HTML output path.',
    ),
    agents_events: Path = typer.Option(  # noqa: B008
        _DEFAULTS.agents_events,
        '--agents-events',
        help='Runtime events JSONL path (legacy control-plane events supported).',
    ),
    evidence_root: Path = typer.Option(  # noqa: B008
        _DEFAULTS.evidence_root,
        '--evidence-root',
        help='Evidence root used for workflow summary discovery.',
    ),
    workflow_summary_name: str = typer.Option(  # noqa: B008
        _DEFAULTS.workflow_summary_name,
        '--workflow-summary-name',
        help='Workflow summary filename to discover under evidence root.',
    ),
    feature_workspace: Path = typer.Option(  # noqa: B008
        _DEFAULTS.feature_workspace,
        '--feature-workspace',
        help='Feature-workspace root (legacy feature-workspace layout compatible).',
    ),
    max_docs: int = typer.Option(  # noqa: B008
        _DEFAULTS.max_docs,
        '--max-docs',
        min=1,
        help='Maximum OpenSpec docs to include.',
    ),
    max_tasks: int = typer.Option(  # noqa: B008
        _DEFAULTS.max_tasks,
        '--max-tasks',
        min=1,
        help='Maximum runtime-projected tasks to include.',
    ),
    max_features: int = typer.Option(  # noqa: B008
        _DEFAULTS.max_features,
        '--max-features',
        min=1,
        help='Maximum feature-workspace entries to include.',
    ),
    max_recent_events: int = typer.Option(  # noqa: B008
        _DEFAULTS.max_recent_events,
        '--max-recent-events',
        min=1,
        help='Maximum recent runtime events to include.',
    ),
    max_workflow_summaries: int = typer.Option(  # noqa: B008
        _DEFAULTS.max_workflow_summaries,
        '--max-workflow-summaries',
        min=1,
        help='Maximum workflow summaries to include.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run dashboard generation."""
    args = SimpleNamespace(
        output_json=output_json,
        output_html=output_html,
        agents_events=agents_events,
        evidence_root=evidence_root,
        workflow_summary_name=workflow_summary_name,
        feature_workspace=feature_workspace,
        max_docs=max_docs,
        max_tasks=max_tasks,
        max_features=max_features,
        max_recent_events=max_recent_events,
        max_workflow_summaries=max_workflow_summaries,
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


def _abs_path(root: Path, path: Path) -> Path:
    """Resolve a path against repository root."""
    return path if path.is_absolute() else (root / path)


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON object payload safely."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(read_text(path, encoding='utf-8', errors='replace'))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _load_events(path: Path) -> List[Dict[str, object]]:
    """Load runtime events JSONL payload."""
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    for raw_line in read_text(path, encoding='utf-8', errors='replace').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _event_field(event: Dict[str, object], key: str, default: str = '') -> str:
    """Return event field from top-level or payload map."""
    value = event.get(key)
    if value is None:
        payload = event.get('payload')
        if isinstance(payload, dict):
            value = payload.get(key)
    if value is None:
        return default
    return str(value)


def _event_int(event: Dict[str, object], key: str, default: int = 0) -> int:
    """Return integer-like event field with fallback."""
    token = _event_field(event, key, default=str(default)).strip()
    try:
        return int(token)
    except ValueError:
        return default


def _parse_front_matter(text: str) -> Dict[str, str]:
    """Parse YAML-like front matter into a flat string map."""
    source = text.lstrip('\ufeff')
    lines = source.splitlines()
    if not lines or lines[0].strip() != '---':
        return {}
    parsed: Dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == '---':
            break
        if not line or line.startswith((' ', '\t')):
            continue
        match = _FRONT_MATTER_KEY_RE.match(line)
        if match is None:
            continue
        key, value = match.group(1), match.group(2).strip()
        parsed[key] = value
    return parsed


def _discover_open_spec_docs(root: Path) -> List[Path]:
    """Return deterministic OpenSpec document list."""
    docs: List[Path] = []
    for domain in OPEN_SPEC_ROOTS:
        domain_dir = root / domain
        if not domain_dir.is_dir():
            continue
        for path in sorted(domain_dir.rglob('*.md')):
            if path.name in OPEN_SPEC_CONTROL_NAMES:
                continue
            docs.append(path)
    return docs


def _build_open_spec_payload(root: Path, *, max_docs: int) -> Dict[str, object]:
    """Build OpenSpec read-only dashboard payload."""
    docs = _discover_open_spec_docs(root)
    rows: List[Dict[str, str]] = []
    status_counts: Dict[str, int] = {}
    bucket_counts: Dict[str, int] = {}

    for path in docs:
        rel = path.relative_to(root).as_posix()
        parts = rel.split('/')
        if len(parts) >= 4 and parts[0] == 'openspec':
            domain = parts[1]
            bucket = parts[2]
        else:
            domain = parts[0] if parts else 'unknown'
            bucket = parts[1] if len(parts) > 1 else 'unknown'
        bucket_key = '{0}/{1}'.format(domain, bucket)
        bucket_counts[bucket_key] = bucket_counts.get(bucket_key, 0) + 1

        front_matter = _parse_front_matter(read_text(path, encoding='utf-8', errors='replace'))
        status = front_matter.get('status', 'unknown').strip().lower() or 'unknown'
        status_counts[status] = status_counts.get(status, 0) + 1

        if len(rows) >= max_docs:
            continue
        rows.append(
            {
                'path': rel,
                'kind': domain,
                'bucket': bucket,
                'id': front_matter.get('id', ''),
                'status': status,
                'owner': front_matter.get('owner', ''),
                'date': front_matter.get('date', ''),
                'summary': front_matter.get('summary', ''),
            }
        )

    return {
        'totals': {
            'documents': len(docs),
            'status_counts': dict(sorted(status_counts.items())),
            'bucket_counts': dict(sorted(bucket_counts.items())),
        },
        'documents': rows,
    }


def _build_task_state(events: Sequence[Dict[str, object]]) -> Dict[str, Dict[str, object]]:
    """Project task state from runtime event history."""
    tasks: Dict[str, Dict[str, object]] = {}
    for event in events:
        event_type = _event_field(event, 'type')
        task_id = _event_field(event, 'task_id')
        if not task_id:
            continue
        if event_type not in ('task.add', 'task.update', 'task.move', 'claim', 'release'):
            continue

        task = tasks.get(task_id)
        if task is None:
            task = {
                'id': task_id,
                'title': 'UNDEFINED',
                'status': 'next',
                'responsible_agent_id': '',
                'priority': 0,
                'scope': '',
                'goal': '',
                'updated': '',
                'last_agent': '',
            }

        title = _event_field(event, 'title')
        if title:
            task['title'] = title
        status = _event_field(event, 'status')
        if event_type == 'claim':
            status = 'now'
        if status:
            task['status'] = status
        responsible_agent_id = _event_field(event, 'responsible_agent_id') or _event_field(
            event, 'owner'
        )
        if responsible_agent_id:
            task['responsible_agent_id'] = responsible_agent_id
        scope = _event_field(event, 'scope')
        if scope:
            task['scope'] = scope
        goal = _event_field(event, 'goal')
        if goal:
            task['goal'] = goal
        task['priority'] = _event_int(event, 'priority', default=int(task.get('priority') or 0))
        task['updated'] = _event_field(event, 'ts') or str(task.get('updated') or '')
        task['last_agent'] = _event_field(event, 'agent') or str(task.get('last_agent') or '')
        tasks[task_id] = task
    return tasks


def _status_counts(tasks: Iterable[Dict[str, object]]) -> Dict[str, int]:
    """Build task status counts."""
    counts: Dict[str, int] = {}
    for task in tasks:
        status = str(task.get('status') or 'unknown').strip().lower() or 'unknown'
        counts[status] = counts.get(status, 0) + 1
    return dict(sorted(counts.items()))


def _discover_workflow_summaries(
    evidence_root: Path,
    *,
    workflow_summary_name: str,
    max_summaries: int,
) -> List[Dict[str, object]]:
    """Discover recent workflow summary artifacts."""
    if not evidence_root.is_dir():
        return []
    paths = sorted(
        evidence_root.rglob(workflow_summary_name),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    rows: List[Dict[str, object]] = []
    for path in paths[:max_summaries]:
        payload = _load_json(path)
        if not payload:
            continue
        rows.append(
            {
                'path': path.as_posix(),
                'started_at': str(payload.get('started_at') or ''),
                'finished_at': str(payload.get('finished_at') or ''),
                'profile': str(payload.get('profile') or ''),
                'work_provider': str(payload.get('work_provider') or ''),
                'enforce_mcp_gates': bool(payload.get('enforce_mcp_gates')),
                'steps': len(payload.get('steps') or [])
                if isinstance(payload.get('steps'), list)
                else 0,
            }
        )
    return rows


def _build_runtime_tasks_payload(
    *,
    events_path: Path,
    evidence_root: Path,
    workflow_summary_name: str,
    max_tasks: int,
    max_recent_events: int,
    max_workflow_summaries: int,
) -> Dict[str, object]:
    """Build runtime task read-only dashboard payload."""
    events = _load_events(events_path)
    task_map = _build_task_state(events)
    tasks = list(task_map.values())
    tasks.sort(
        key=lambda row: (
            str(row.get('status') or ''),
            -int(row.get('priority') or 0),
            str(row.get('id') or ''),
        )
    )

    recent_events: List[Dict[str, object]] = []
    for event in events[-max_recent_events:]:
        recent_events.append(
            {
                'ts': _event_field(event, 'ts'),
                'type': _event_field(event, 'type'),
                'task_id': _event_field(event, 'task_id'),
                'status': _event_field(event, 'status'),
                'agent': _event_field(event, 'agent'),
            }
        )

    summaries = _discover_workflow_summaries(
        evidence_root,
        workflow_summary_name=workflow_summary_name,
        max_summaries=max_workflow_summaries,
    )
    return {
        'events_path': events_path.as_posix(),
        'totals': {
            'events': len(events),
            'tasks': len(tasks),
            'status_counts': _status_counts(tasks),
            'workflow_summaries': len(summaries),
        },
        'tasks': tasks[:max_tasks],
        'recent_events': recent_events,
        'workflow_summaries': summaries,
    }


def _discover_feature_workspace_roots(root: Path, workspace: Path) -> List[Path]:
    """Discover feature roots from planning and workspace trees."""
    roots: List[Path] = []
    candidates = [
        root / 'kitty-specs',
        workspace / 'kitty-specs',
    ]
    for candidate in candidates:
        if candidate.is_dir():
            roots.append(candidate)

    for worktrees_dir in (root / '.worktrees', workspace / '.worktrees'):
        if not worktrees_dir.is_dir():
            continue
        for entry in sorted(worktrees_dir.iterdir()):
            if not entry.is_dir():
                continue
            nested = entry / 'kitty-specs'
            if nested.is_dir():
                roots.append(nested)
    unique = []
    seen = set()
    for path in roots:
        key = path.resolve().as_posix()
        if key in seen:
            continue
        seen.add(key)
        unique.append(path)
    return unique


def _feature_stage(spec_path: Path, plan_path: Path, tasks_path: Path) -> str:
    """Infer a lightweight feature stage from artifact presence."""
    if tasks_path.is_file():
        return 'tasks'
    if plan_path.is_file():
        return 'plan'
    if spec_path.is_file():
        return 'spec'
    return 'unknown'


def _build_feature_workspaces_payload(
    root: Path, *, workspace: Path, max_features: int
) -> Dict[str, object]:
    """Build feature-workspace payload from repo/workspace roots."""
    feature_roots = _discover_feature_workspace_roots(root, workspace)
    rows: List[Dict[str, object]] = []
    stage_counts: Dict[str, int] = {}
    scanned_paths = [path.as_posix() for path in feature_roots]

    for feature_root in feature_roots:
        for feature_dir in sorted(feature_root.iterdir()):
            if not feature_dir.is_dir():
                continue
            spec_path = feature_dir / 'spec.md'
            plan_path = feature_dir / 'plan.md'
            tasks_path = feature_dir / 'tasks.md'
            stage = _feature_stage(spec_path, plan_path, tasks_path)
            stage_counts[stage] = stage_counts.get(stage, 0) + 1
            if len(rows) >= max_features:
                continue
            rows.append(
                {
                    'feature_id': feature_dir.name,
                    'path': feature_dir.as_posix(),
                    'workspace_root': feature_root.parent.as_posix(),
                    'has_spec': spec_path.is_file(),
                    'has_plan': plan_path.is_file(),
                    'has_tasks': tasks_path.is_file(),
                    'stage': stage,
                }
            )

    return {
        'roots_scanned': scanned_paths,
        'totals': {
            'features': sum(stage_counts.values()),
            'stage_counts': dict(sorted(stage_counts.items())),
        },
        'features': rows,
    }


def _render_key_value_rows(mapping: Dict[str, object]) -> str:
    """Render a key/value table body."""
    lines = []
    for key, value in mapping.items():
        lines.append(
            '<tr><td>{0}</td><td>{1}</td></tr>'.format(
                escape(str(key)),
                escape(str(value)),
            )
        )
    return '\n'.join(lines)


def _render_open_spec_rows(rows: Sequence[Dict[str, str]]) -> str:
    """Render OpenSpec document rows."""
    rendered = []
    for row in rows:
        rendered.append(
            '<tr><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td></tr>'.format(
                escape(row.get('path', '')),
                escape(row.get('status', '')),
                escape(row.get('owner', '')),
                escape(row.get('date', '')),
                escape(row.get('summary', '')),
            )
        )
    return '\n'.join(rendered)


def _render_task_rows(rows: Sequence[Dict[str, object]]) -> str:
    """Render task rows."""
    rendered = []
    for row in rows:
        rendered.append(
            '<tr><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td><td>{5}</td></tr>'.format(
                escape(str(row.get('id') or '')),
                escape(str(row.get('status') or '')),
                escape(str(row.get('priority') or '')),
                escape(str(row.get('responsible_agent_id') or '')),
                escape(str(row.get('last_agent') or '')),
                escape(str(row.get('title') or '')),
            )
        )
    return '\n'.join(rendered)


def _render_feature_rows(rows: Sequence[Dict[str, object]]) -> str:
    """Render feature-workspace rows."""
    rendered = []
    for row in rows:
        rendered.append(
            '<tr><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td><td>{5}</td></tr>'.format(
                escape(str(row.get('feature_id') or '')),
                escape(str(row.get('stage') or '')),
                'yes' if bool(row.get('has_spec')) else 'no',
                'yes' if bool(row.get('has_plan')) else 'no',
                'yes' if bool(row.get('has_tasks')) else 'no',
                escape(str(row.get('path') or '')),
            )
        )
    return '\n'.join(rendered)


def _render_html(payload: Dict[str, object]) -> str:
    """Render dashboard HTML."""
    open_spec = payload.get('open_spec') if isinstance(payload.get('open_spec'), dict) else {}
    runtime_tasks = (
        payload.get('runtime_tasks') if isinstance(payload.get('runtime_tasks'), dict) else {}
    )
    feature_workspaces = (
        payload.get('feature_workspaces')
        if isinstance(payload.get('feature_workspaces'), dict)
        else {}
    )

    open_spec_totals = open_spec.get('totals') if isinstance(open_spec.get('totals'), dict) else {}
    runtime_tasks_totals = (
        runtime_tasks.get('totals') if isinstance(runtime_tasks.get('totals'), dict) else {}
    )
    feature_workspaces_totals = (
        feature_workspaces.get('totals')
        if isinstance(feature_workspaces.get('totals'), dict)
        else {}
    )

    status_counts = (
        open_spec_totals.get('status_counts')
        if isinstance(open_spec_totals.get('status_counts'), dict)
        else {}
    )
    task_status_counts = (
        runtime_tasks_totals.get('status_counts')
        if isinstance(runtime_tasks_totals.get('status_counts'), dict)
        else {}
    )
    feature_stage_counts = (
        feature_workspaces_totals.get('stage_counts')
        if isinstance(feature_workspaces_totals.get('stage_counts'), dict)
        else {}
    )

    open_spec_rows = _render_open_spec_rows(
        open_spec.get('documents') if isinstance(open_spec.get('documents'), list) else []
    )
    task_rows = _render_task_rows(
        runtime_tasks.get('tasks') if isinstance(runtime_tasks.get('tasks'), list) else []
    )
    feature_rows = _render_feature_rows(
        feature_workspaces.get('features')
        if isinstance(feature_workspaces.get('features'), list)
        else []
    )

    roots_scanned = (
        feature_workspaces.get('roots_scanned')
        if isinstance(feature_workspaces.get('roots_scanned'), list)
        else []
    )
    roots_html = ''.join('<li>{0}</li>'.format(escape(str(item))) for item in roots_scanned)

    return (
        '<!doctype html>\n'
        '<html lang="en">\n'
        '<head>\n'
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        '<title>Agentic Visual Dashboard</title>\n'
        '<style>\n'
        'body {{ font-family: "Segoe UI", Arial, sans-serif; margin: 24px; background: #f7fafc; color: #0f172a; }}\n'
        'h1, h2 {{ margin: 0 0 12px; }}\n'
        '.meta {{ margin: 0 0 20px; color: #334155; }}\n'
        '.grid {{ display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); margin-bottom: 20px; }}\n'
        '.card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; }}\n'
        'table {{ width: 100%; border-collapse: collapse; margin-top: 10px; background: #ffffff; }}\n'
        'th, td {{ border: 1px solid #e2e8f0; padding: 8px; text-align: left; vertical-align: top; font-size: 13px; }}\n'
        'th {{ background: #f1f5f9; }}\n'
        'section {{ margin-bottom: 26px; }}\n'
        '.muted {{ color: #475569; font-size: 13px; }}\n'
        'ul {{ margin: 8px 0 0 18px; }}\n'
        '</style>\n'
        '</head>\n'
        '<body>\n'
        '<h1>Agentic Visual Dashboard (Read-only)</h1>\n'
        '<p class="meta">generated_at_utc: {0}</p>\n'
        '<div class="grid">\n'
        '<div class="card"><h2>OpenSpec</h2><p>documents: {1}</p><table><tbody>{2}</tbody></table></div>\n'
        '<div class="card"><h2>Runtime Tasks</h2><p>tasks: {3} | events: {4}</p><table><tbody>{5}</tbody></table></div>\n'
        '<div class="card"><h2>Feature Workspaces</h2><p>features: {6}</p><table><tbody>{7}</tbody></table></div>\n'
        '</div>\n'
        '<section><h2>OpenSpec Documents</h2><p class="muted">This view is derived from openspec/specs and openspec/changes only.</p>'
        '<table><thead><tr><th>Path</th><th>Status</th><th>Owner</th><th>Date</th><th>Summary</th></tr></thead><tbody>{8}</tbody></table></section>\n'
        '<section><h2>Runtime Task State</h2><p class="muted">Projected from runtime events log (read-only; legacy control-plane format compatible).</p>'
        '<table><thead><tr><th>ID</th><th>Status</th><th>Priority</th><th>Responsible Agent</th><th>Last Agent</th><th>Title</th></tr></thead><tbody>{9}</tbody></table></section>\n'
        '<section><h2>Feature Workspaces</h2><p class="muted">Scanned roots:</p><ul>{10}</ul>'
        '<table><thead><tr><th>Feature</th><th>Stage</th><th>Spec</th><th>Plan</th><th>Tasks</th><th>Path</th></tr></thead><tbody>{11}</tbody></table></section>\n'
        '</body>\n'
        '</html>\n'
    ).format(
        escape(str(payload.get('generated_at_utc') or '')),
        escape(str(open_spec_totals.get('documents') or 0)),
        _render_key_value_rows(status_counts),
        escape(str(runtime_tasks_totals.get('tasks') or 0)),
        escape(str(runtime_tasks_totals.get('events') or 0)),
        _render_key_value_rows(task_status_counts),
        escape(str(feature_workspaces_totals.get('features') or 0)),
        _render_key_value_rows(feature_stage_counts),
        open_spec_rows,
        task_rows,
        roots_html,
        feature_rows,
    )


def _build_payload(root: Path, args: SimpleNamespace) -> Dict[str, object]:
    """Build full dashboard payload."""
    events_path = _abs_path(root, Path(args.agents_events))
    evidence_root = _abs_path(root, Path(args.evidence_root))
    workspace = _abs_path(root, Path(args.feature_workspace))

    runtime_tasks = _build_runtime_tasks_payload(
        events_path=events_path,
        evidence_root=evidence_root,
        workflow_summary_name=str(args.workflow_summary_name),
        max_tasks=int(args.max_tasks),
        max_recent_events=int(args.max_recent_events),
        max_workflow_summaries=int(args.max_workflow_summaries),
    )
    feature_workspaces = _build_feature_workspaces_payload(
        root,
        workspace=workspace,
        max_features=int(args.max_features),
    )

    return {
        'generated_at_utc': utc_now(),
        'open_spec': _build_open_spec_payload(root, max_docs=int(args.max_docs)),
        'runtime_tasks': runtime_tasks,
        'feature_workspaces': feature_workspaces,
    }


def _run(args: SimpleNamespace) -> int:
    """Execute dashboard generation."""
    root = repo_root()
    output_json = _abs_path(root, Path(args.output_json))
    output_html = _abs_path(root, Path(args.output_html))
    payload = _build_payload(root, args)

    write_text(
        output_json,
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )
    write_text(
        output_html,
        _render_html(payload),
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )

    emit_line('Agentic visual dashboard generated.')
    emit_line('JSON: {0}'.format(output_json.as_posix()))
    emit_line('HTML: {0}'.format(output_html.as_posix()))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
