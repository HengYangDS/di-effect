"""Automatically discover and apply Markdown/Mermaid optimization opportunities."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_AUTO_OPTIMIZE_REPORT_JSON
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance.opportunity_engine import CommandSpec
from scripts.maintenance.opportunity_engine import execute_opportunity_cycle

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    apply=True,
    checks=True,
    lint_checks=True,
    optimize_markdown=True,
    optimize_mermaid=True,
    run_workflow=True,
    workflow_skip_likec4=True,
    compare_cache=True,
    max_warnings=0,
    max_workflow_seconds=None,
    fallback_full_scope=False,
    fail_on_unfixed=False,
    report_path=DOCS_AUTO_OPTIMIZE_REPORT_JSON,
)

_DEFAULT_SCOPE = ['docs', 'examples', 'README.md']

_FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
_FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')
_COMPACT_BOLD_LABEL_RE = re.compile(r'\*\*[^*]+\*\*:\s+\S')
_LIST_ITEM_RE = re.compile(r'^(?:[-*+]\s+|\d+\.\s+)')
_LONG_LABEL_RE = re.compile(r'"([^"\n]{1,})"')
_BR_TAG_RE = re.compile(r'<br\s*/?>', re.IGNORECASE)
_INLINE_RENDERER_RE = re.compile(r'"defaultRenderer"\s*:\s*"(dagre|elk)"')
_LEGACY_NEUTRAL_RE = re.compile(
    r'%%\{init:\s*\{.*?"theme"\s*:\s*"neutral".*?}%%',
    re.IGNORECASE | re.DOTALL,
)
_MIN_COMPACT_BOLD_LABELS = 3
_DEFAULT_LONG_LABEL_LIMIT = 18
_DEFAULT_MERMAID_CONFIG_PATH = '.config/lint/markdown/mermaid.json'
_VALID_MERMAID_RENDERERS = {'dagre', 'elk'}
_MAX_SCOPE_ITEMS_PER_COMMAND = 120
_DEFAULT_SPACING_BASELINE = {
    'nodeSpacing': 36.0,
    'rankSpacing': 44.0,
    'padding': 8.0,
}

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files/directories to optimize (defaults to git diff).',
)

app = typer.Typer(
    help='Discover and auto-apply Markdown/Mermaid optimization opportunities.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    apply: bool = typer.Option(
        _DEFAULTS.apply,
        '--apply/--detect-only',
        help='Apply fixes (default) or only detect opportunities.',
    ),
    checks: bool = typer.Option(
        _DEFAULTS.checks,
        '--checks/--no-checks',
        help='Run post-apply checks.',
    ),
    lint_checks: bool = typer.Option(
        _DEFAULTS.lint_checks,
        '--lint-checks/--no-lint-checks',
        help='Include markdownlint in post-apply checks.',
    ),
    optimize_markdown: bool = typer.Option(
        _DEFAULTS.optimize_markdown,
        '--optimize-markdown/--skip-markdown',
        help='Run Markdown normalization actions.',
    ),
    optimize_mermaid: bool = typer.Option(
        _DEFAULTS.optimize_mermaid,
        '--optimize-mermaid/--skip-mermaid',
        help='Run Mermaid agentic optimization.',
    ),
    run_workflow: bool = typer.Option(
        _DEFAULTS.run_workflow,
        '--run-workflow/--skip-workflow',
        help='Run diagram workflow during Mermaid optimization.',
    ),
    workflow_skip_likec4: bool = typer.Option(
        _DEFAULTS.workflow_skip_likec4,
        '--workflow-skip-likec4/--workflow-with-likec4',
        help='Skip LikeC4 generation in workflow stage for faster optimization.',
    ),
    compare_cache: bool = typer.Option(
        _DEFAULTS.compare_cache,
        '--compare-cache/--no-compare-cache',
        help='Enable/disable Mermaid comparison cache.',
    ),
    max_warnings: int = typer.Option(
        _DEFAULTS.max_warnings,
        '--max-warnings',
        min=0,
        help='Maximum warnings allowed in Mermaid pipeline stage.',
    ),
    max_workflow_seconds: Optional[float] = typer.Option(
        _DEFAULTS.max_workflow_seconds,
        '--max-workflow-seconds',
        min=0.0,
        help='Optional workflow performance gate in Mermaid stage.',
    ),
    base: Optional[str] = typer.Option(
        None,
        '--base',
        help='Git base ref for changed-file discovery.',
    ),
    head: Optional[str] = typer.Option(
        None,
        '--head',
        help='Git head ref for changed-file discovery.',
    ),
    fallback_full_scope: bool = typer.Option(
        _DEFAULTS.fallback_full_scope,
        '--fallback-full-scope/--no-fallback-full-scope',
        help='Fallback to docs/examples/README when git diff scope is empty.',
    ),
    fail_on_unfixed: bool = typer.Option(
        _DEFAULTS.fail_on_unfixed,
        '--fail-on-unfixed/--allow-unfixed',
        help='Fail if opportunities still remain after actions/checks.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='JSON report output path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run docs auto optimization cycle."""
    args = SimpleNamespace(
        apply=apply,
        checks=checks,
        lint_checks=lint_checks,
        optimize_markdown=optimize_markdown,
        optimize_mermaid=optimize_mermaid,
        run_workflow=run_workflow,
        workflow_skip_likec4=workflow_skip_likec4,
        compare_cache=compare_cache,
        max_warnings=max_warnings,
        max_workflow_seconds=max_workflow_seconds,
        base=base,
        head=head,
        fallback_full_scope=fallback_full_scope,
        fail_on_unfixed=fail_on_unfixed,
        report_path=report_path,
        paths=paths,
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
    """Execute opportunity detection and optional auto-fix stages."""
    root = repo_root()
    scope = _resolve_scope(
        root=root,
        explicit_paths=args.paths or [],
        base=args.base,
        head=args.head,
        fallback_full_scope=args.fallback_full_scope,
    )
    if scope is None:
        emit_line('Unable to resolve markdown scope from git diff.')
        return 1
    if not scope:
        emit_line('No markdown files selected for auto optimization.')
        _write_report(
            root=root,
            report_path=Path(args.report_path),
            payload={
                'generated_at': _utc_now(),
                'scope_files': [],
                'summary': {'status': 'skipped', 'reason': 'empty_scope'},
            },
        )
        return 0

    rel_scope = [path.relative_to(root).as_posix() for path in scope]
    emit_line('Docs auto optimization scope: {0} file(s).'.format(len(rel_scope)))

    payload = execute_opportunity_cycle(
        root=root,
        scope=scope,
        detector=_analyze_scope,
        build_actions=lambda detected: _build_action_specs(
            detected=detected,
            args=args,
            rel_scope=rel_scope,
        ),
        build_checks=lambda detected: _build_check_specs(
            detected=detected,
            args=args,
            rel_scope=rel_scope,
        ),
        count_remaining=_remaining_opportunities,
        apply=bool(args.apply),
        checks=bool(args.checks),
        fail_on_unfixed=bool(args.fail_on_unfixed),
    )
    payload = {
        'generated_at': _utc_now(),
        'scope_files': rel_scope,
        'options': {
            'apply': bool(args.apply),
            'checks': bool(args.checks),
            'lint_checks': bool(args.lint_checks),
            'optimize_markdown': bool(args.optimize_markdown),
            'optimize_mermaid': bool(args.optimize_mermaid),
            'run_workflow': bool(args.run_workflow),
            'workflow_skip_likec4': bool(args.workflow_skip_likec4),
            'compare_cache': bool(args.compare_cache),
            'max_warnings': int(args.max_warnings),
            'max_workflow_seconds': args.max_workflow_seconds,
            'fail_on_unfixed': bool(args.fail_on_unfixed),
        },
        'detected_before': payload['detected_before'],
        'detected_after': payload['detected_after'],
        'actions': payload['actions'],
        'checks_run': payload['checks_run'],
        'summary': payload['summary'],
    }
    _write_report(root=root, report_path=Path(args.report_path), payload=payload)
    emit_line(
        'Docs auto optimization report: {0}'.format(
            normalize_path(Path(args.report_path), root),
        )
    )
    remaining = int(payload['summary']['remaining_opportunities'])
    if remaining > 0:
        emit_line('Remaining opportunities: {0}'.format(remaining))
    return int(payload['summary']['exit_code'])


def _resolve_scope(
    *,
    root: Path,
    explicit_paths: List[Path],
    base: Optional[str],
    head: Optional[str],
    fallback_full_scope: bool,
) -> Optional[List[Path]]:
    """Resolve markdown scope from explicit paths or git diff."""
    if explicit_paths:
        return sorted(
            resolve_doc_paths(
                root,
                paths=[normalize_path(path, root) for path in explicit_paths],
                repo_root=root,
                skip_roots=DEFAULT_SKIP_ROOTS,
                skip_parts=DEFAULT_SKIP_PARTS,
            )
        )
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    scope: List[Path] = []
    seen = set()
    for rel in changed:
        if not rel.lower().endswith('.md'):
            continue
        candidate = normalize_path(Path(rel), root)
        if not candidate.is_file():
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        scope.append(candidate)
    if scope:
        return sorted(scope)
    if not fallback_full_scope:
        return []
    fallback = [normalize_path(Path(item), root) for item in _DEFAULT_SCOPE]
    return sorted(
        resolve_doc_paths(
            root,
            paths=fallback,
            repo_root=root,
            skip_roots=DEFAULT_SKIP_ROOTS,
            skip_parts=DEFAULT_SKIP_PARTS,
        )
    )


def _extract_mermaid_blocks(text: str) -> List[str]:
    """Extract Mermaid blocks from markdown text."""
    blocks: List[str] = []
    lines = text.splitlines()
    in_mermaid = False
    fence_char = ''
    fence_len = 0
    current: List[str] = []
    for line in lines:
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
    """Count compact multi-metric lines likely needing normalization."""
    count = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(('#', '>', '|')):
            continue
        if _LIST_ITEM_RE.match(stripped):
            continue
        if '|' in stripped:
            continue
        matches = list(_COMPACT_BOLD_LABEL_RE.finditer(stripped))
        if len(matches) >= _MIN_COMPACT_BOLD_LABELS:
            count += 1
    return count


def _count_long_mermaid_labels(block: str, *, limit: int = _DEFAULT_LONG_LABEL_LIMIT) -> int:
    """Count Mermaid quoted labels longer than a threshold."""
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


def _read_global_mermaid_renderer(*, root: Path) -> Optional[str]:
    """Read global Mermaid flowchart renderer from repository config."""
    config_path = normalize_path(Path(_DEFAULT_MERMAID_CONFIG_PATH), root)
    if not config_path.is_file():
        return None
    try:
        payload = json.loads(config_path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(payload, dict):
        return None
    flowchart = payload.get('flowchart')
    if not isinstance(flowchart, dict):
        return None
    renderer = flowchart.get('defaultRenderer')
    if isinstance(renderer, str) and renderer in _VALID_MERMAID_RENDERERS:
        return renderer
    return None


def _read_mermaid_spacing_baseline(*, root: Path) -> Dict[str, float]:
    """Read Mermaid flowchart spacing baseline from repository config."""
    baseline = dict(_DEFAULT_SPACING_BASELINE)
    config_path = normalize_path(Path(_DEFAULT_MERMAID_CONFIG_PATH), root)
    if not config_path.is_file():
        return baseline
    try:
        payload = json.loads(config_path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return baseline
    if not isinstance(payload, dict):
        return baseline
    flowchart = payload.get('flowchart')
    if not isinstance(flowchart, dict):
        return baseline
    for key in baseline:
        value = flowchart.get(key)
        if isinstance(value, (int, float)):
            baseline[key] = float(value)
    return baseline


def _count_inline_renderer_signals(
    block: str,
    *,
    global_renderer: Optional[str],
) -> Tuple[int, int, int]:
    """Count Mermaid inline renderer signals as total/redundant/override."""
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
    """Count Mermaid blocks with compact spacing below baseline."""
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        init_match = re.match(r'^\s*%%\{init:\s*(\{.*\})\s*}%%\s*$', stripped)
        if not init_match:
            continue
        try:
            payload = json.loads(init_match.group(1))
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        flowchart = payload.get('flowchart')
        if not isinstance(flowchart, dict):
            continue
        for key, threshold in spacing_baseline.items():
            value = flowchart.get(key)
            if isinstance(value, (int, float)) and float(value) < float(threshold):
                return 1
        return 0
    return 0


def _analyze_scope(*, scope: List[Path], root: Path) -> Dict[str, object]:
    """Analyze selected markdown files and return opportunity signals."""
    files: List[Dict[str, object]] = []
    global_renderer = _read_global_mermaid_renderer(root=root)
    spacing_baseline = _read_mermaid_spacing_baseline(root=root)
    totals = {
        'mermaid_blocks': 0,
        'mermaid_inline_default_renderer': 0,
        'mermaid_inline_default_renderer_redundant': 0,
        'mermaid_inline_default_renderer_override': 0,
        'mermaid_legacy_neutral_theme': 0,
        'mermaid_compact_spacing_overrides': 0,
        'mermaid_long_labels': 0,
        'markdown_compact_metric_lines': 0,
    }
    for path in scope:
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        lines = text.splitlines()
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
        legacy_neutral = sum(1 for block in blocks if _LEGACY_NEUTRAL_RE.search(block))
        compact_spacing = sum(
            _count_compact_spacing_overrides(block, spacing_baseline=spacing_baseline)
            for block in blocks
        )
        long_labels = sum(_count_long_mermaid_labels(block) for block in blocks)
        record = {
            'path': path.relative_to(root).as_posix(),
            'mermaid_blocks': len(blocks),
            'mermaid_inline_default_renderer': inline_renderer_total,
            'mermaid_inline_default_renderer_redundant': inline_renderer_redundant,
            'mermaid_inline_default_renderer_override': inline_renderer_override,
            'mermaid_legacy_neutral_theme': legacy_neutral,
            'mermaid_compact_spacing_overrides': compact_spacing,
            'mermaid_long_labels': long_labels,
            'markdown_compact_metric_lines': compact_metric_lines,
        }
        files.append(record)
        for key in totals:
            totals[key] += int(record[key])
    return {'totals': totals, 'files': files}


def _build_markdown_normalization_commands(*, rel_scope: List[str]) -> List[CommandSpec]:
    """Build markdown normalization commands."""
    commands: List[CommandSpec] = []
    normalizers = [
        (
            'Normalize compact markdown metrics',
            'scripts.maintenance.normalize_markdown_compact_metrics',
        ),
        (
            'Normalize markdown reference breaks',
            'scripts.maintenance.normalize_markdown_reference_breaks',
        ),
        (
            'Normalize markdown thematic breaks',
            'scripts.maintenance.normalize_markdown_thematic_breaks',
        ),
        (
            'Normalize markdown EOF',
            'scripts.maintenance.normalize_markdown_eof',
        ),
    ]
    for label, module in normalizers:
        for scope_chunk in _iter_scope_chunks(rel_scope):
            command = build_module_command(module)
            command.extend(scope_chunk)
            commands.append(CommandSpec(label=label, command=command))
    return commands


def _build_mermaid_pipeline_command(*, args: SimpleNamespace, rel_scope: List[str]) -> List[str]:
    """Build Mermaid auto-optimization pipeline command."""
    command = build_module_command(
        'scripts.run.run_agentic_mermaid_pipeline',
        '--apply',
        '--checks',
        '--max-warnings',
        str(args.max_warnings),
        '--compare-root',
        '.',
    )
    command.append('--run-workflow' if args.run_workflow else '--skip-workflow')
    command.append(
        '--workflow-skip-likec4' if args.workflow_skip_likec4 else '--workflow-with-likec4'
    )
    command.append('--compare-cache' if args.compare_cache else '--no-compare-cache')
    if args.max_workflow_seconds is not None:
        command.extend(['--max-workflow-seconds', str(args.max_workflow_seconds)])
    command.extend(rel_scope)
    return command


def _build_mermaid_label_normalization_commands(
    *,
    rel_scope: List[str],
    max_segment_len: int,
) -> List[CommandSpec]:
    """Build Mermaid label normalization commands."""
    commands: List[CommandSpec] = []
    for scope_chunk in _iter_scope_chunks(rel_scope):
        command = build_module_command(
            'scripts.maintenance.normalize_mermaid_long_labels',
            '--max-segment-len',
            str(max_segment_len),
        )
        command.extend(scope_chunk)
        commands.append(
            CommandSpec(
                label='Normalize Mermaid long labels',
                command=command,
            )
        )
    return commands


def _build_mermaid_inline_renderer_normalization_commands(
    *,
    rel_scope: List[str],
) -> List[CommandSpec]:
    """Build Mermaid inline renderer normalization commands."""
    commands: List[CommandSpec] = []
    for scope_chunk in _iter_scope_chunks(rel_scope):
        command = build_module_command('scripts.maintenance.normalize_mermaid_inline_renderer')
        command.extend(scope_chunk)
        commands.append(
            CommandSpec(
                label='Normalize Mermaid redundant inline renderer',
                command=command,
            )
        )
    return commands


def _build_mermaid_spacing_normalization_commands(
    *,
    rel_scope: List[str],
) -> List[CommandSpec]:
    """Build Mermaid spacing normalization commands."""
    commands: List[CommandSpec] = []
    for scope_chunk in _iter_scope_chunks(rel_scope):
        command = build_module_command('scripts.maintenance.normalize_mermaid_spacing')
        command.extend(scope_chunk)
        commands.append(
            CommandSpec(
                label='Normalize Mermaid compact spacing overrides',
                command=command,
            )
        )
    return commands


def _iter_scope_chunks(rel_scope: List[str]) -> List[List[str]]:
    """Split scope paths into deterministic chunks for command-line safety."""
    if not rel_scope:
        return [[]]
    chunks: List[List[str]] = []
    for start in range(0, len(rel_scope), _MAX_SCOPE_ITEMS_PER_COMMAND):
        chunks.append(rel_scope[start : start + _MAX_SCOPE_ITEMS_PER_COMMAND])
    return chunks


def _build_post_check_commands(
    *,
    rel_scope: List[str],
    include_lint: bool,
    include_mermaid: bool,
    include_mermaid_label_len: bool,
    max_label_len: int,
) -> List[CommandSpec]:
    """Build post-action check commands."""
    checks: List[CommandSpec] = []
    for scope_chunk in _iter_scope_chunks(rel_scope):
        checks.append(
            CommandSpec(
                label='Check markdown line breaks',
                command=build_module_command(
                    'scripts.checks.check_markdown_line_breaks',
                    *scope_chunk,
                ),
            )
        )
    if include_lint:
        for scope_chunk in _iter_scope_chunks(rel_scope):
            checks.append(
                CommandSpec(
                    label='Check markdown lint',
                    command=build_module_command(
                        'scripts.checks.check_markdown_lint',
                        *scope_chunk,
                    ),
                )
            )
    if include_mermaid:
        for scope_chunk in _iter_scope_chunks(rel_scope):
            checks.append(
                CommandSpec(
                    label='Check Mermaid render',
                    command=build_module_command(
                        'scripts.checks.check_mermaid_render',
                        '--root',
                        '.',
                        *scope_chunk,
                    ),
                )
            )
    if include_mermaid_label_len:
        for scope_chunk in _iter_scope_chunks(rel_scope):
            checks.append(
                CommandSpec(
                    label='Check Mermaid label length',
                    command=build_module_command(
                        'scripts.checks.check_mermaid_label_len',
                        '--root',
                        '.',
                        '--max-len',
                        str(max_label_len),
                        *scope_chunk,
                    ),
                )
            )
    return checks


def _build_action_specs(
    *,
    detected: Dict[str, object],
    args: SimpleNamespace,
    rel_scope: List[str],
) -> List[CommandSpec]:
    """Build action specs from detected opportunities and options."""
    specs: List[CommandSpec] = []
    totals = detected.get('totals') if isinstance(detected, dict) else {}
    mermaid_renderer_actionable = 0
    mermaid_pipeline_actionable = 0
    mermaid_spacing_actionable = 0
    mermaid_label_actionable = 0
    if isinstance(totals, dict):
        mermaid_renderer_actionable = int(
            totals.get('mermaid_inline_default_renderer_redundant', 0)
        )
        mermaid_pipeline_actionable = int(totals.get('mermaid_legacy_neutral_theme', 0))
        mermaid_spacing_actionable = int(totals.get('mermaid_compact_spacing_overrides', 0))
        mermaid_label_actionable = int(totals.get('mermaid_long_labels', 0))
    if args.optimize_markdown:
        specs.extend(_build_markdown_normalization_commands(rel_scope=rel_scope))
    if args.optimize_mermaid and mermaid_renderer_actionable > 0:
        specs.extend(
            _build_mermaid_inline_renderer_normalization_commands(
                rel_scope=rel_scope,
            )
        )
    if args.optimize_mermaid and mermaid_spacing_actionable > 0:
        specs.extend(_build_mermaid_spacing_normalization_commands(rel_scope=rel_scope))
    if args.optimize_mermaid and mermaid_label_actionable > 0:
        specs.extend(
            _build_mermaid_label_normalization_commands(
                rel_scope=rel_scope,
                max_segment_len=_DEFAULT_LONG_LABEL_LIMIT,
            )
        )
    if args.optimize_mermaid and mermaid_pipeline_actionable > 0:
        for scope_chunk in _iter_scope_chunks(rel_scope):
            specs.append(
                CommandSpec(
                    label='Mermaid auto optimization',
                    command=_build_mermaid_pipeline_command(args=args, rel_scope=scope_chunk),
                )
            )
    return specs


def _build_check_specs(
    *,
    detected: Dict[str, object],
    args: SimpleNamespace,
    rel_scope: List[str],
) -> List[CommandSpec]:
    """Build post-check specs from detected opportunities and options."""
    totals = detected.get('totals') if isinstance(detected, dict) else {}
    mermaid_renderer_actionable = 0
    mermaid_spacing_actionable = 0
    mermaid_label_actionable = 0
    if isinstance(totals, dict):
        mermaid_renderer_actionable = int(
            totals.get('mermaid_inline_default_renderer_redundant', 0)
        ) + int(totals.get('mermaid_legacy_neutral_theme', 0))
        mermaid_spacing_actionable = int(totals.get('mermaid_compact_spacing_overrides', 0))
        mermaid_label_actionable = int(totals.get('mermaid_long_labels', 0))
    return _build_post_check_commands(
        rel_scope=rel_scope,
        include_lint=bool(args.lint_checks),
        include_mermaid=bool(
            args.optimize_mermaid
            and (mermaid_renderer_actionable > 0 or mermaid_spacing_actionable > 0)
        ),
        include_mermaid_label_len=bool(args.optimize_mermaid and mermaid_label_actionable > 0),
        max_label_len=_DEFAULT_LONG_LABEL_LIMIT,
    )


def _remaining_opportunities(payload: Dict[str, object]) -> int:
    """Count actionable opportunities from analysis payload totals."""
    totals = payload.get('totals')
    if not isinstance(totals, dict):
        return 0
    return int(
        int(totals.get('mermaid_inline_default_renderer_redundant', 0))
        + int(totals.get('mermaid_legacy_neutral_theme', 0))
        + int(totals.get('mermaid_compact_spacing_overrides', 0))
        + int(totals.get('mermaid_long_labels', 0))
        + int(totals.get('markdown_compact_metric_lines', 0))
    )


def _utc_now() -> str:
    """Return UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _write_report(*, root: Path, report_path: Path, payload: Dict[str, object]) -> None:
    """Write JSON report to disk."""
    target = normalize_path(report_path, root)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
