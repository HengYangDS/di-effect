"""Agentic Mermaid optimization pipeline."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import time
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from typing_extensions import TypedDict

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_values
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_VALID_RENDERERS = {'dagre', 'elk'}
_LAYOUT_HOTSPOT_METRICS = ('overlaps', 'edge_node_hits')
_LAYOUT_HOTSPOT_SPACING = {'nodeSpacing': 72, 'rankSpacing': 88, 'padding': 14}
_FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
_FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')
_INIT_RE = re.compile(r'^\s*%%\{init:\s*(\{.*\})\s*}%%\s*$')

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(None, help='Markdown files/directories in workflow scope.')

app = typer.Typer(
    help='Run agentic Mermaid optimization and optional auto-apply.', add_completion=False
)


@app.command(name='run')
def command(  # noqa: PLR0913
    ctx: typer.Context,
    compare_root: str = typer.Option('.', '--compare-root'),
    manifest_path: str = typer.Option(
        DOCS_ARTIFACTS.diagram_design_replacement_manifest_json, '--manifest-path'
    ),
    workflow_report_path: str = typer.Option(
        DOCS_ARTIFACTS.diagram_design_report_json, '--workflow-report-path'
    ),
    pipeline_report_path: str = typer.Option(
        DOCS_ARTIFACTS.diagram_design_agentic_pipeline_report_json, '--pipeline-report-path'
    ),
    mermaid_config: str = typer.Option('.config/lint/markdown/mermaid.json', '--mermaid-config'),
    run_workflow: bool = typer.Option(True, '--run-workflow/--skip-workflow'),
    workflow_skip_likec4: bool = typer.Option(
        True, '--workflow-skip-likec4/--workflow-with-likec4'
    ),
    apply: bool = typer.Option(False, '--apply/--dry-run'),
    checks: bool = typer.Option(True, '--checks/--no-checks'),
    fail_on_pending: bool = typer.Option(False, '--fail-on-pending/--allow-pending'),
    max_warnings: int = typer.Option(0, '--max-warnings', min=0),
    max_workflow_seconds: Optional[float] = typer.Option(None, '--max-workflow-seconds', min=0.0),
    compare_cache: Optional[bool] = typer.Option(None, '--compare-cache/--no-compare-cache'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run agentic Mermaid optimization pipeline."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the pipeline."""
    started_at = time.perf_counter()
    root = repo_root()
    compare_root = _repo_path(root, args.compare_root)
    manifest_path = _repo_path(root, args.manifest_path)
    workflow_report_path = _repo_path(root, args.workflow_report_path)
    pipeline_report_path = _repo_path(root, args.pipeline_report_path)
    mermaid_config = _repo_path(root, args.mermaid_config)
    scope = list(args.paths or [Path('docs'), Path('examples'), Path('README.md')])
    normalized_scope = _normalize_scope(scope=scope, repo=root)
    workflow_seconds = 0.0
    if args.run_workflow:
        workflow_started = time.perf_counter()
        code = run_labeled_command(
            'Agent stage: build Mermaid layout evidence',
            _build_workflow_command(
                compare_root=compare_root,
                manifest_path=manifest_path,
                workflow_report_path=workflow_report_path,
                compare_cache=args.compare_cache,
                workflow_skip_likec4=args.workflow_skip_likec4,
                scope=scope,
            ),
            cwd=root,
        )
        workflow_seconds = _round_seconds(time.perf_counter() - workflow_started)
        if code != 0:
            return code
    if not manifest_path.is_file() or not mermaid_config.is_file():
        return 1
    global_renderer = _read_global_renderer(mermaid_config)
    if global_renderer not in _VALID_RENDERERS:
        return 1
    manifest = _read_json(manifest_path)
    plan, plan_summary = _build_override_plan(
        manifest=manifest, global_renderer=global_renderer, repo=root, scope=normalized_scope
    )
    boost_plan, boost_summary = _build_layout_boost_plan(
        manifest=manifest, repo=root, scope=normalized_scope
    )
    apply_result = _apply_plan(
        repo=root,
        plan=plan,
        layout_boost_plan=boost_plan,
        apply=bool(args.apply),
        global_renderer=global_renderer,
    )
    exit_code, gate = _evaluate_quality_gate(
        apply=bool(args.apply),
        fail_on_pending=bool(args.fail_on_pending),
        max_warnings=int(args.max_warnings),
        max_workflow_seconds=args.max_workflow_seconds,
        workflow_seconds=workflow_seconds,
        apply_result=apply_result,
    )
    payload = {
        'summary': {
            'exit_code': exit_code,
            'durations': {
                'workflow_seconds': workflow_seconds,
                'total_seconds': _round_seconds(time.perf_counter() - started_at),
            },
            'gate': gate,
        },
        'plan': plan_summary,
        'layout_boost_plan': boost_summary,
        'apply': apply_result,
    }
    write_json_document(
        pipeline_report_path,
        payload,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )
    if args.checks:
        emit_line(f'Agentic Mermaid pipeline report: {pipeline_report_path}')
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


class _MermaidBlock(TypedDict):
    index: int
    start_line: int
    end_line: int
    content_lines: List[str]


class _ApplyFileResult(TypedDict):
    file: str
    changed: bool
    blocks_changed: int
    warnings: List[str]


class _ApplyPlanResult(TypedDict):
    changed_files: List[str]
    blocks_changed: int
    warnings: List[str]


def _build_override_plan(
    *, manifest: Dict[str, object], global_renderer: str, repo: Path, scope: Sequence[Path]
) -> Tuple[Dict[str, Dict[int, str]], Dict[str, int]]:
    plan: Dict[str, Dict[int, str]] = {}
    summary = {
        'entries_total': 0,
        'entries_skipped': 0,
        'entries_out_of_scope': 0,
        'files_targeted': 0,
    }
    for entry in _manifest_entries(manifest):
        if not entry.get('source_file'):
            summary['entries_skipped'] += 1
            continue
        source_file = str(entry['source_file'])
        source_path = repo / source_file
        if not _in_scope(source_path, repo=repo, scope=scope):
            summary['entries_out_of_scope'] += 1
            continue
        selected = str(entry.get('selected_renderer', ''))
        if selected not in _VALID_RENDERERS:
            summary['entries_skipped'] += 1
            continue
        block_index = int_value(entry.get('block_index'), default=0)
        if block_index <= 0:
            summary['entries_skipped'] += 1
            continue
        summary['entries_total'] += 1
        desired = '' if selected == global_renderer else selected
        plan.setdefault(source_file, {})[block_index] = desired
    summary['files_targeted'] = len(plan)
    return plan, summary


def _build_layout_boost_plan(
    *, manifest: Dict[str, object], repo: Path, scope: Sequence[Path]
) -> Tuple[Dict[str, Set[int]], Dict[str, int]]:
    plan: Dict[str, Set[int]] = {}
    summary = {
        'entries_hotspots': 0,
        'entries_skipped': 0,
        'entries_out_of_scope': 0,
        'blocks_targeted': 0,
        'files_targeted': 0,
    }
    for entry in _manifest_entries(manifest):
        if not entry.get('source_file'):
            summary['entries_skipped'] += 1
            continue
        source_file = str(entry['source_file'])
        if not _in_scope(repo / source_file, repo=repo, scope=scope):
            summary['entries_out_of_scope'] += 1
            continue
        renderer = str(entry.get('selected_renderer', ''))
        metrics = mapping_or_empty(entry.get(renderer)) if renderer else {}
        if not metrics or not any(
            int_value(metrics.get(key), default=0) > 0 for key in _LAYOUT_HOTSPOT_METRICS
        ):
            continue
        block_index = int_value(entry.get('block_index'), default=0)
        if block_index <= 0:
            summary['entries_skipped'] += 1
            continue
        summary['entries_hotspots'] += 1
        plan.setdefault(source_file, set()).add(block_index)
    summary['blocks_targeted'] = sum(len(blocks) for blocks in plan.values())
    summary['files_targeted'] = len(plan)
    return plan, summary


def _extract_mermaid_blocks(lines: List[str]) -> List[_MermaidBlock]:
    blocks: List[_MermaidBlock] = []
    in_mermaid = False
    fence_char = ''
    fence_len = 0
    start_line = 0
    current: List[str] = []
    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        if not in_mermaid:
            start = _FENCE_START_RE.match(stripped)
            if start:
                in_mermaid = True
                fence_char = start.group(1)[0]
                fence_len = len(start.group(1))
                start_line = line_no + 1
                current = []
            continue
        end = _FENCE_END_RE.match(stripped)
        if end and end.group(1)[0] == fence_char and len(end.group(1)) >= fence_len:
            blocks.append(
                {
                    'index': len(blocks) + 1,
                    'start_line': start_line,
                    'end_line': line_no - 1,
                    'content_lines': current,
                }
            )
            in_mermaid = False
            fence_char = ''
            fence_len = 0
            current = []
            continue
        current.append(line)
    return blocks


def _update_block_renderer(
    *,
    content_lines: List[str],
    desired_override: str,
    global_renderer: str,
    apply_layout_boost: bool = False,
) -> Tuple[List[str], bool, str]:
    _ = global_renderer
    lines = list(content_lines)
    init_index = next((idx for idx, line in enumerate(lines) if _INIT_RE.match(line.strip())), None)
    payload: Dict[str, object] = {}
    if init_index is not None:
        match = _INIT_RE.match(lines[init_index].strip())
        try:
            raw_payload = json.loads(match.group(1)) if match else {}
        except json.JSONDecodeError:
            return lines, False, 'invalid Mermaid init JSON'
        if not isinstance(raw_payload, MappingABC):
            return lines, False, 'invalid Mermaid init JSON'
        payload = mapping_or_empty(raw_payload)
    flowchart = mapping_or_empty(payload.get('flowchart'))
    payload['flowchart'] = flowchart
    if desired_override:
        flowchart['defaultRenderer'] = desired_override
    else:
        flowchart.pop('defaultRenderer', None)
    if apply_layout_boost:
        flowchart.update(_LAYOUT_HOTSPOT_SPACING)
    if not flowchart:
        payload.pop('flowchart', None)
    new_lines = list(lines)
    if payload:
        init_line = _format_init_line(payload)
        if init_index is None:
            new_lines.insert(0, init_line)
        else:
            new_lines[init_index] = init_line
    elif init_index is not None:
        new_lines.pop(init_index)
    changed = new_lines != lines
    return new_lines, changed, ''


def _apply_file_overrides(
    *,
    path: Path,
    rel_path: str,
    block_plan: Dict[int, str],
    apply: bool,
    global_renderer: str,
    layout_boost_blocks: Optional[Set[int]] = None,
) -> _ApplyFileResult:
    lines = read_lines(path, encoding='utf-8')
    blocks = _extract_mermaid_blocks(lines)
    replacements: Dict[int, List[str]] = {}
    warnings: List[str] = []
    blocks_changed = 0
    layout_boost_blocks = layout_boost_blocks or set()
    for block in blocks:
        index = int(block['index'])
        if index not in block_plan and index not in layout_boost_blocks:
            continue
        updated, changed, warning = _update_block_renderer(
            content_lines=list(block['content_lines']),
            desired_override=block_plan.get(index, ''),
            global_renderer=global_renderer,
            apply_layout_boost=index in layout_boost_blocks,
        )
        if warning:
            warnings.append(f'{rel_path}:{index}: {warning}')
        if changed:
            replacements[index] = updated
            blocks_changed += 1
    if not replacements:
        return {'file': rel_path, 'changed': False, 'blocks_changed': 0, 'warnings': warnings}
    output = list(lines)
    for block in sorted(blocks, key=lambda item: int(item['index']), reverse=True):
        index = int(block['index'])
        if index not in replacements:
            continue
        start = int(block['start_line']) - 1
        end = int(block['end_line'])
        output[start:end] = replacements[index]
    if apply:
        write_text_path(path, '\n'.join(output).rstrip('\n') + '\n', encoding='utf-8')
    return {
        'file': rel_path,
        'changed': True,
        'blocks_changed': blocks_changed,
        'warnings': warnings,
    }


def _read_global_renderer(path: Path) -> str:
    payload = _read_json(path)
    flowchart = mapping_or_empty(payload.get('flowchart'))
    renderer = flowchart.get('defaultRenderer', '')
    return str(renderer)


def _evaluate_quality_gate(
    *,
    apply: bool,
    fail_on_pending: bool,
    max_warnings: int,
    max_workflow_seconds: Optional[float],
    workflow_seconds: float,
    apply_result: _ApplyPlanResult,
) -> Tuple[int, Dict[str, object]]:
    failed_rules: List[str] = []
    warnings = len(apply_result['warnings'])
    pending_blocks = 0 if apply else apply_result['blocks_changed']
    pending_files = 0 if apply else len(apply_result['changed_files'])
    if fail_on_pending and pending_blocks > 0:
        failed_rules.append('pending_blocks')
    if warnings > max_warnings:
        failed_rules.append('warnings')
    if max_workflow_seconds is not None and workflow_seconds > max_workflow_seconds:
        failed_rules.append('workflow_seconds')
    return (1 if failed_rules else 0), {
        'passed': not failed_rules,
        'failed_rules': failed_rules,
        'pending_blocks': pending_blocks,
        'pending_files': pending_files,
        'warnings': warnings,
        'workflow_seconds': workflow_seconds,
        'max_workflow_seconds': max_workflow_seconds,
    }


def _build_workflow_command(
    *,
    compare_root: Path,
    manifest_path: Path,
    workflow_report_path: Path,
    compare_cache: Optional[bool],
    workflow_skip_likec4: bool,
    scope: Sequence[Path],
) -> List[str]:
    command = [
        'di-effect',
        'docs',
        'mermaid',
        'workflow',
        '--compare-root',
        str(compare_root),
        '--manifest-path',
        str(manifest_path),
        '--report-path',
        str(workflow_report_path),
    ]
    command.append('--skip-likec4' if workflow_skip_likec4 else '--no-skip-likec4')
    if compare_cache is not None:
        command.append('--compare-cache' if compare_cache else '--no-compare-cache')
    command.extend(str(path) for path in scope)
    return command


def _round_seconds(value: float) -> float:
    return round(max(0.0, float(value)), 3)


def _apply_plan(
    *,
    repo: Path,
    plan: Dict[str, Dict[int, str]],
    layout_boost_plan: Dict[str, Set[int]],
    apply: bool,
    global_renderer: str,
) -> _ApplyPlanResult:
    changed_files: List[str] = []
    warnings: List[str] = []
    blocks_changed = 0
    for rel_path in sorted(set(plan) | set(layout_boost_plan)):
        result = _apply_file_overrides(
            path=repo / rel_path,
            rel_path=rel_path,
            block_plan=plan.get(rel_path, {}),
            layout_boost_blocks=layout_boost_plan.get(rel_path, set()),
            apply=apply,
            global_renderer=global_renderer,
        )
        warnings.extend(result['warnings'])
        if result['changed']:
            changed_files.append(rel_path)
            blocks_changed += result['blocks_changed']
    return {'changed_files': changed_files, 'blocks_changed': blocks_changed, 'warnings': warnings}


def _normalize_scope(*, scope: Sequence[Path], repo: Path) -> List[Path]:
    return [path if path.is_absolute() else repo / path for path in scope]


def _in_scope(path: Path, *, repo: Path, scope: Sequence[Path]) -> bool:
    resolved = path if path.is_absolute() else repo / path
    for item in scope:
        candidate = item if item.is_absolute() else repo / item
        if resolved == candidate:
            return True
        try:
            resolved.relative_to(candidate)
            return True
        except ValueError:
            continue
    return False


def _read_json(path: Path) -> Dict[str, object]:
    return load_json_mapping(path, encoding='utf-8')


def _manifest_entries(manifest: Dict[str, object]) -> List[Dict[str, object]]:
    return mapping_values(manifest.get('entries'))


def _format_init_line(payload: Dict[str, object]) -> str:
    return '%%{init: ' + json.dumps(payload, ensure_ascii=True, sort_keys=True) + '}%%'


def _repo_path(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
