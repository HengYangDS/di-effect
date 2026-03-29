"""Update auto-generated documentation blocks."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import json
import os
import re
import subprocess
import sys
from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast
from xml.etree import ElementTree

from di_effect_compat.attrs import frozen
from di_effect_compat.datetime import date_fromisoformat
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_GOVERNANCE = Path('.config/tooling/docs/governance.toml')
DATE_PREFIX_LEN = 10
MAX_AUDIT_ROWS = 50
DEFAULT_CHECK = False

AUTO_BLOCK_START = '<!-- DOC-AUTO: {0} -->'
AUTO_BLOCK_END = '<!-- /DOC-AUTO -->'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Update auto-generated documentation blocks.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    governance_config: str = typer.Option(
        str(DEFAULT_GOVERNANCE),
        '--governance-config',
        help='Governance config path.',
    ),
    *,
    check: bool = typer.Option(DEFAULT_CHECK, '--check', help='Check only; do not write.'),
    block_id: Optional[str] = typer.Option(
        None,
        '--block',
        help='Limit to a single auto block id.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Update auto-generated documentation blocks.

    Args:
        ctx (typer.Context): Typer context.
        governance_config (str): Governance config path.
        check (bool): Whether to run in check-only mode.
        block_id (Optional[str]): Optional auto block id filter.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(config=governance_config, check=check, block_id=block_id)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    config_path = _resolve_governance_path(root, args.config)
    if config_path is None:
        return 2
    payload = _load_toml(config_path)
    auto_blocks = _select_auto_blocks(payload, args.block_id)
    return _process_auto_blocks(root, payload, auto_blocks, check=args.check)


# ============================================================================
# Helpers
# ============================================================================


def _load_toml(path: Path) -> dict:
    """Load a TOML file as a mapping."""
    content = read_text(path, encoding='utf-8')
    return cast(dict, tomllib.loads(content))


def _resolve_governance_path(root: Path, config_value: str) -> Optional[Path]:
    """Resolve and validate the governance config path."""
    config_path = normalize_path(Path(config_value), root)
    if not config_path.exists():
        emit_line(f'Governance config not found: {config_path}', file=sys.stderr)
        return None
    return config_path


def _select_auto_blocks(payload: dict, block_id: Optional[str]) -> List[Tuple[str, Path]]:
    """Select auto blocks from payload with optional filtering."""
    auto_blocks = _resolve_auto_blocks(payload)
    if block_id:
        auto_blocks = [block for block in auto_blocks if block[0] == block_id]
    return auto_blocks


def _process_auto_blocks(  # noqa: C901
    root: Path, policy: dict, auto_blocks: List[Tuple[str, Path]], *, check: bool
) -> int:
    """Process all configured auto blocks."""
    if not auto_blocks:
        emit_line('No auto blocks configured.')
        return 0
    updated: List[str] = []
    drift_candidates: List[Path] = []
    for block, doc_path in auto_blocks:
        result = _update_doc_block(root, policy, block, doc_path, check=check)
        if result is None:
            continue
        updated.append(result)
        drift_candidates.append(doc_path)
    if check:
        verified = _verify_outdated_paths(root, policy, drift_candidates)
        if verified:
            emit_line('Auto blocks out of date:')
            for path in verified:
                emit_line(f'- {path}')
            return 1
        emit_line('Auto blocks up to date.')
        return 0
    if updated:
        for path in updated:
            emit_line(f'Updated {path}')
    return 0


def _resolve_auto_blocks(payload: dict) -> List[Tuple[str, Path]]:
    """Resolve auto block configuration entries."""
    blocks = payload.get('auto_blocks', {})
    if not isinstance(blocks, dict):
        return []
    resolved: List[Tuple[str, Path]] = []
    for block_id, entry in blocks.items():
        if not isinstance(entry, dict):
            continue
        doc_path = entry.get('doc_path')
        if not doc_path:
            continue
        resolved.append((str(block_id), Path(str(doc_path))))
    return resolved


def _update_doc_block(
    root: Path, policy: dict, block_id: str, doc_path: Path, *, check: bool
) -> Optional[str]:
    """Update a single auto block in a document."""
    target = (root / doc_path).resolve()
    if not target.exists():
        emit_line(f'Auto block target missing: {doc_path}')
        return None
    content = read_text(target, encoding='utf-8')
    start = AUTO_BLOCK_START.format(block_id)
    end = AUTO_BLOCK_END
    block = _render_block(block_id, root, policy, doc_path=doc_path)
    updated = _replace_block(content, start, end, block)
    if updated == content:
        return None
    if not check:
        write_text(target, updated, encoding='utf-8', newline='\n')
    return target.relative_to(root).as_posix()


def _verify_outdated_paths(root: Path, policy: dict, candidates: Iterable[Path]) -> List[str]:
    """Return doc paths that still drift after a final verification pass."""
    verified: List[str] = []
    seen: Set[Path] = set()
    for doc_path in candidates:
        normalized = doc_path.resolve()
        if normalized in seen:
            continue
        seen.add(normalized)
        if _doc_has_auto_block_drift(root, policy, doc_path):
            verified.append(doc_path.as_posix())
    return verified


def _doc_has_auto_block_drift(root: Path, policy: dict, doc_path: Path) -> bool:
    """Return True when any configured block for doc_path still differs."""
    target = (root / doc_path).resolve()
    if not target.exists():
        return False
    content = read_text(target, encoding='utf-8')
    for block_id, configured_path in _resolve_auto_blocks(policy):
        if configured_path != doc_path:
            continue
        start = AUTO_BLOCK_START.format(block_id)
        block = _render_block(block_id, root, policy, doc_path=doc_path)
        if _replace_block(content, start, AUTO_BLOCK_END, block) != content:
            return True
    return False


def _replace_block(content: str, start: str, end: str, block: str) -> str:
    """Replace or insert an auto block in content."""
    lines = content.splitlines()
    cleaned: List[str] = []
    first_idx: Optional[int] = None
    in_block = False
    for line in lines:
        if not in_block and start in line:
            if first_idx is None:
                first_idx = len(cleaned)
            if end in line:
                continue
            in_block = True
            continue
        if in_block:
            if end in line:
                in_block = False
            continue
        cleaned.append(line)
    if first_idx is None:
        cleaned.append('')
        first_idx = len(cleaned)
    block_lines = [start, '', *block.splitlines(), '', end]
    merged = cleaned[:first_idx] + block_lines + cleaned[first_idx:]
    return '\n'.join(merged) + '\n'


def _render_block(block_id: str, root: Path, policy: dict, *, doc_path: Path) -> str:
    """Render the requested auto block content."""
    if block_id == 'status_metrics':
        return _render_status_metrics(root)
    if block_id == 'doc_freshness_audit':
        return _render_doc_freshness_audit(root, policy)
    if block_id == 'package_inventory':
        return _render_package_inventory(root, doc_path=doc_path)
    if block_id == 'core_module_tree':
        return _render_core_module_tree(root)
    if block_id == 'test_layout_tree':
        return _render_test_layout_tree(root)
    return '- Unsupported auto block: {0}'.format(block_id)


@frozen
class _DocClass:
    """Document class definition for freshness policies.

    Attributes:
        name (str): Class name label.
        patterns (Tuple[str, ...]): Glob patterns for matching docs.
        max_age_days (int): Maximum allowed age in days.
        metadata_field (str): Metadata field name to read.
        metadata_required (bool): Whether metadata is required.
    """

    name: str
    patterns: Tuple[str, ...]
    max_age_days: int
    metadata_field: str
    metadata_required: bool


def _render_status_metrics(root: Path) -> str:
    """Render status metrics summary."""
    junit = _read_junit(root / 'var/reports/tests/junit.xml')
    coverage = _read_coverage(root / 'var/reports/tests/coverage.xml')
    coverage_fail_under = _read_coverage_fail_under(root / 'pyproject.toml')
    adr_counts = _read_adr_counts(root / 'docs/adr/adr-index.md')
    packages = _count_packages(root / 'packages')
    python_policy = _read_python_policy(root / 'pyproject.toml')
    summary = _read_summary(root / 'var/reports/tests/summary.json')
    current_head = _read_git_head(root)

    lines = [
        '- Tests (latest junit): {0} total, {1} failed, {2} errors, {3} skipped'.format(
            junit['tests'],
            junit['failures'],
            junit['errors'],
            junit['skipped'],
        ),
        '- Test collection: {0}'.format(_format_test_collection(summary, junit)),
        '- Coverage (line-rate): {0} vs fail-under {1} ({2})'.format(
            _format_pct(coverage),
            _format_pct(coverage_fail_under),
            _coverage_status(coverage, coverage_fail_under),
        ),
        '- ADRs: {0} total ({1} Accepted, {2} Draft, {3} Superseded)'.format(
            adr_counts['total'],
            adr_counts['Accepted'],
            adr_counts['Draft'],
            adr_counts['Superseded'],
        ),
        '- Packages: {0} under packages/'.format(packages),
        '- Python support: {0} - {1} (default {2})'.format(
            python_policy.get('min', 'unknown'),
            python_policy.get('max', 'unknown'),
            python_policy.get('default', 'unknown'),
        ),
        '- Test evidence: {0}'.format(
            _format_test_evidence(summary, current_head, junit['timestamp'])
        ),
    ]
    return '\n'.join(lines)


def _render_package_inventory(root: Path, *, doc_path: Optional[Path] = None) -> str:
    """Render a package inventory table."""
    packages_dir = root / 'packages'
    if not packages_dir.exists():
        return '- packages/ directory not found.'
    packages = _list_packages(packages_dir)
    if not packages:
        return '- No packages found under packages/.'
    rows = []
    for name in packages:
        rel_label = 'packages/{0}'.format(name)
        target_dir = packages_dir / name
        target = target_dir / 'README.md' if (target_dir / 'README.md').exists() else target_dir
        if doc_path is None:
            rendered_path = rel_label
        else:
            rendered_path = _render_repo_markdown_link(
                root,
                doc_path=doc_path,
                target=target,
                label=rel_label,
            )
        rows.append(['`{0}`'.format(name), rendered_path])
    return _render_table(['Package', 'Path'], rows)


def _render_repo_markdown_link(root: Path, *, doc_path: Path, target: Path, label: str) -> str:
    """Render a repo-relative Markdown link from one doc to another repo target."""
    source_dir = (root / doc_path).parent if not doc_path.is_absolute() else doc_path.parent
    destination = os.path.relpath(target, start=source_dir).replace('\\', '/')
    if target.is_dir() and not destination.endswith('/'):
        destination += '/'
    return '[`{0}`]({1})'.format(label, destination)


def _list_packages(packages_dir: Path) -> List[str]:
    """List package directories that contain metadata."""
    names: List[str] = []
    for entry in packages_dir.iterdir():
        if not entry.is_dir():
            continue
        if (entry / 'pyproject.toml').exists() or (entry / 'README.md').exists():
            names.append(entry.name)
    return sorted(names)


def _render_core_module_tree(root: Path) -> str:
    """Render the core module tree block."""
    core_dir = root / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    return _render_tree_block(core_dir, root_label='di_effect_core')


def _render_test_layout_tree(root: Path) -> str:
    """Render the tests layout tree block."""
    tests_dir = root / 'tests'
    return _render_tree_block(tests_dir, root_label='tests')


def _render_tree_block(target: Path, *, root_label: Optional[str] = None) -> str:
    """Render a shallow tree block for a target directory."""
    if not target.exists():
        return '- Missing path: {0}'.format(target.as_posix())
    label = root_label or target.name
    lines = ['{0}/'.format(label)]
    for entry in _sorted_children(target):
        suffix = '/' if entry.is_dir() else ''
        lines.append('  {0}{1}'.format(entry.name, suffix))
    return '\n'.join(['```text', *lines, '```'])


def _sorted_children(target: Path) -> List[Path]:
    """Return sorted child entries for tree rendering."""
    entries: List[Path] = []
    for entry in target.iterdir():
        if entry.name in {'__pycache__', '.gitkeep', '.DS_Store'}:
            continue
        entries.append(entry)
    entries.sort(key=lambda item: (0 if item.is_dir() else 1, item.name.lower()))
    return entries


def _render_table(headers: List[str], rows: List[List[str]]) -> str:
    """Render a Markdown table from headers and rows."""
    if not headers:
        return ''
    widths = [len(header) for header in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            if idx >= len(widths):
                continue
            widths[idx] = max(widths[idx], len(cell))
    lines = [_format_table_row(headers, widths), _format_table_sep(widths)]
    for row in rows:
        lines.append(_format_table_row(row, widths))
    return '\n'.join(lines)


def _format_table_row(cells: List[str], widths: List[int]) -> str:
    """Format a Markdown table row."""
    padded = []
    for idx, width in enumerate(widths):
        value = cells[idx] if idx < len(cells) else ''
        padded.append(value.ljust(width))
    return '| {0} |'.format(' | '.join(padded))


def _format_table_sep(widths: List[int]) -> str:
    """Format a Markdown table separator row."""
    return '| {0} |'.format(' | '.join('-' * width for width in widths))


def _read_junit(path: Path) -> Dict[str, str]:
    """Read JUnit summary attributes from XML."""
    defaults = {
        'tests': 'unknown',
        'failures': 'unknown',
        'errors': 'unknown',
        'skipped': 'unknown',
        'timestamp': '',
    }
    if not path.exists():
        return defaults
    try:
        tree = ElementTree.parse(path)
    except ElementTree.ParseError:
        return defaults
    root = tree.getroot()
    suite = root.find('testsuite')
    node = suite if suite is not None else root
    return {
        'tests': node.attrib.get('tests', 'unknown'),
        'failures': node.attrib.get('failures', 'unknown'),
        'errors': node.attrib.get('errors', 'unknown'),
        'skipped': node.attrib.get('skipped', 'unknown'),
        'timestamp': node.attrib.get('timestamp', ''),
    }


def _read_coverage(path: Path) -> Optional[float]:
    """Read coverage line-rate from XML."""
    if not path.exists():
        return None
    try:
        tree = ElementTree.parse(path)
    except ElementTree.ParseError:
        return None
    root = tree.getroot()
    value = root.attrib.get('line-rate')
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _read_coverage_fail_under(path: Path) -> Optional[float]:
    """Read the configured coverage fail-under threshold."""
    if not path.exists():
        return None
    payload = _load_toml(path)
    tool = payload.get('tool', {})
    coverage = tool.get('coverage', {}) if isinstance(tool, dict) else {}
    report = coverage.get('report', {}) if isinstance(coverage, dict) else {}
    if not isinstance(report, dict):
        return None
    value = report.get('fail_under')
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) / 100.0 if float(value) > 1.0 else float(value)
    try:
        parsed = float(str(value).strip())
    except ValueError:
        return None
    return parsed / 100.0 if parsed > 1.0 else parsed


def _read_adr_counts(path: Path) -> Dict[str, int]:
    """Count ADR status values from the index."""
    counts = {'Accepted': 0, 'Draft': 0, 'Superseded': 0}
    if not path.exists():
        return {'total': 0, **counts}
    content = read_text(path, encoding='utf-8')
    pattern = re.compile(r'^-\s+ADR-\d{3}.*\((Accepted|Draft|Superseded)\)', re.IGNORECASE)
    for line in content.splitlines():
        match = pattern.search(line)
        if not match:
            continue
        status = match.group(1)
        status = status.capitalize()
        if status in counts:
            counts[status] += 1
    total = sum(counts.values())
    return {'total': total, **counts}


def _count_packages(packages_dir: Path) -> int:
    """Count packages under the packages directory."""
    if not packages_dir.exists():
        return 0
    count = 0
    for entry in packages_dir.iterdir():
        if not entry.is_dir():
            continue
        if (entry / 'pyproject.toml').exists() or (entry / 'README.md').exists():
            count += 1
    return count


def _read_python_policy(path: Path) -> Dict[str, str]:
    """Read Python policy values from pyproject.toml."""
    if not path.exists():
        return {}
    payload = _load_toml(path)
    tool = payload.get('tool', {})
    di_effect = tool.get('di_effect', {}) if isinstance(tool, dict) else {}
    policy = di_effect.get('python', {}) if isinstance(di_effect, dict) else {}
    if not isinstance(policy, dict):
        return {}
    return {
        'min': str(policy.get('min', 'unknown')),
        'max': str(policy.get('max', 'unknown')),
        'default': str(policy.get('default', 'unknown')),
    }


def _read_summary(path: Path) -> Dict[str, str]:
    """Read test run summary metadata."""
    defaults = {
        'status': 'unknown',
        'start': '',
        'end': '',
        'report_commit': '',
        'report_dirty': '',
        'selected': '',
        'deselected': '',
        'total': '',
    }
    if not path.exists():
        return defaults
    try:
        payload = json.loads(read_text(path, encoding='utf-8'))
    except json.JSONDecodeError:
        return defaults
    result = dict(defaults)
    status = payload.get('status')
    if status:
        result['status'] = str(status)
    run = payload.get('run', {})
    if not isinstance(run, dict):
        return result
    result['start'] = str(run.get('start', '') or '')
    result['end'] = str(run.get('end', '') or '')
    git = run.get('git', {})
    if isinstance(git, dict):
        result['report_commit'] = str(git.get('commit', '') or '')
        result['report_dirty'] = str(git.get('dirty', '') or '')
    collection = payload.get('collection', {})
    if isinstance(collection, dict):
        for key in ('selected', 'deselected', 'total'):
            value = collection.get(key)
            if value is not None:
                result[key] = str(value)
    return result


def _read_git_head(root: Path) -> Optional[str]:
    """Return the current Git HEAD short hash when available."""
    try:
        result = subprocess.run(
            ['git', 'rev-parse', '--short=8', 'HEAD'],
            check=False,
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    head = result.stdout.strip()
    return head or None


def _coverage_status(
    coverage: Optional[float],
    fail_under: Optional[float],
) -> str:
    """Return coverage status against the configured threshold."""
    if coverage is None or fail_under is None:
        return 'threshold unknown'
    if coverage >= fail_under:
        return 'meets threshold'
    return 'below threshold'


def _format_test_evidence(
    summary: Dict[str, str],
    current_head: Optional[str],
    junit_timestamp: str,
) -> str:
    """Render test evidence status from retained report metadata."""
    status = summary.get('status') or 'unknown'
    ended = summary.get('end') or summary.get('start') or junit_timestamp or 'unknown'
    report_commit = summary.get('report_commit') or 'unknown'
    report_dirty = summary.get('report_dirty') or 'unknown'
    current = current_head or 'unknown'
    freshness = _format_test_evidence_freshness(report_commit, current_head)
    return '{0}, end {1}, report commit {2}, current head {3}, report dirty {4}, {5}'.format(
        status,
        ended,
        report_commit,
        current,
        report_dirty,
        freshness,
    )


def _format_test_collection(summary: Dict[str, str], junit: Dict[str, str]) -> str:
    """Render retained collection scope details when available."""
    selected = summary.get('selected', '')
    deselected = summary.get('deselected', '')
    total = summary.get('total', '')
    if selected == '' and deselected == '' and total == '':
        return 'collection summary unavailable'
    if total == '0' and junit.get('tests', 'unknown') not in ('0', 'unknown'):
        return 'collection summary unavailable'
    return 'selected {0}, deselected {1}, collection total {2}'.format(
        selected or 'unknown',
        deselected or 'unknown',
        total or 'unknown',
    )


def _format_test_evidence_freshness(report_commit: str, current_head: Optional[str]) -> str:
    """Render whether retained evidence matches the current Git head."""
    normalized_report = str(report_commit or '').strip()
    normalized_head = str(current_head or '').strip()
    if not normalized_report or not normalized_head or normalized_report == 'unknown':
        return 'freshness unknown'
    if normalized_report == normalized_head:
        return 'matches current HEAD'
    return 'stale vs current HEAD'


def _format_pct(value: Optional[float]) -> str:
    """Format a ratio as a percentage string."""
    if value is None:
        return 'unknown'
    return '{0:.2f}%'.format(value * 100)


def _render_doc_freshness_audit(root: Path, policy: dict) -> str:
    """Render the doc freshness audit block."""
    classes = _load_doc_classes(policy)
    if not classes:
        return '- No doc classes configured.'
    docs = _collect_class_docs(root, classes)
    if not docs:
        return '- No governed docs found.'

    today = datetime.now(tz=timezone.utc).date()
    entries, missing, stale = _collect_freshness_issues(root, docs, classes, today)
    lines = _render_freshness_summary(len(docs), stale, missing)
    if not entries:
        lines.append('- All governed docs are within freshness windows.')
        return '\n'.join(lines)

    lines.extend(_render_freshness_table(entries))
    return '\n'.join(lines)


def _collect_freshness_issues(
    root: Path,
    docs: Iterable[Path],
    classes: Iterable[_DocClass],
    today: date,
) -> Tuple[List[dict], int, int]:
    """Collect freshness issues for governed docs."""
    entries: List[dict] = []
    missing = 0
    stale = 0
    for path in docs:
        doc_class = _match_doc_class(path, classes, root)
        if doc_class is None:
            continue
        metadata = _read_metadata(path, doc_class.metadata_field)
        rel_path = path.relative_to(root).as_posix()
        if metadata is None:
            if doc_class.metadata_required:
                missing += 1
                entries.append(
                    {
                        'path': rel_path,
                        'class': doc_class.name,
                        'last_updated': 'missing',
                        'age': None,
                        'issue': 'missing metadata',
                    }
                )
            continue
        age = (today - metadata).days
        if doc_class.max_age_days and age > doc_class.max_age_days:
            stale += 1
            entries.append(
                {
                    'path': rel_path,
                    'class': doc_class.name,
                    'last_updated': metadata.isoformat(),
                    'age': age,
                    'issue': 'stale',
                }
            )
    return entries, missing, stale


def _render_freshness_summary(total: int, stale: int, missing: int) -> List[str]:
    """Render freshness summary lines."""
    return [
        '- Governed docs: {0}'.format(total),
        '- Stale (age): {0}'.format(stale),
        '- Missing metadata: {0}'.format(missing),
    ]


def _render_freshness_table(entries: List[dict]) -> List[str]:
    """Render a Markdown table for freshness issues."""
    entries.sort(
        key=lambda item: (
            0 if item['issue'] == 'missing metadata' else 1,
            -(item['age'] or 0),
            item['path'],
        )
    )
    headers = ['Path', 'Class', 'Last Updated', 'Age (days)', 'Issue']
    rows = [
        [
            str(item['path']),
            str(item['class']),
            str(item['last_updated']),
            '' if item['age'] is None else str(item['age']),
            str(item['issue']),
        ]
        for item in entries[:MAX_AUDIT_ROWS]
    ]
    widths = [
        max(len(headers[idx]), *(len(row[idx]) for row in rows)) for idx in range(len(headers))
    ]
    lines = [
        '',
        _format_markdown_row(headers, widths),
        _format_markdown_row(['-' * width for width in widths], widths),
    ]
    for row in rows:
        lines.append(_format_markdown_row(row, widths))
    if len(entries) > MAX_AUDIT_ROWS:
        lines.append('')
        lines.append(
            '- Truncated {0} additional entries; run `python -m scripts.checks.check_doc_freshness --all` for full list.'.format(
                len(entries) - MAX_AUDIT_ROWS
            )
        )
    return lines


def _format_markdown_row(cells: List[str], widths: List[int]) -> str:
    """Render a Markdown table row with fixed-width cells."""
    padded = [cell.ljust(widths[idx]) for idx, cell in enumerate(cells)]
    return '| {0} |'.format(' | '.join(padded))


def _load_doc_classes(policy: dict) -> List[_DocClass]:
    """Load document class definitions from policy payload."""
    classes: List[_DocClass] = []
    raw = policy.get('doc_classes', {})
    if not isinstance(raw, dict):
        return classes
    for name, entry in raw.items():
        if not isinstance(entry, dict):
            continue
        patterns = tuple(str(p) for p in entry.get('patterns', []) if p)
        if not patterns:
            continue
        max_age = int(entry.get('max_age_days', 0) or 0)
        field = str(entry.get('metadata_field', 'Last Updated'))
        required = bool(entry.get('metadata_required', True))
        classes.append(
            _DocClass(
                name=str(name),
                patterns=patterns,
                max_age_days=max_age,
                metadata_field=field,
                metadata_required=required,
            )
        )
    return classes


def _collect_class_docs(root: Path, classes: Iterable[_DocClass]) -> List[Path]:
    """Collect docs that match configured class patterns."""
    patterns: List[str] = []
    for doc_class in classes:
        patterns.extend(doc_class.patterns)
    return list(_expand_patterns(root, patterns))


def _expand_patterns(root: Path, patterns: Iterable[str]) -> Iterable[Path]:
    """Expand document glob patterns into file paths."""
    seen: Set[Path] = set()
    for pattern in patterns:
        if not pattern:
            continue
        glob_pattern = pattern + '**/*.md' if pattern.endswith('/') else pattern
        for path in root.glob(glob_pattern):
            if path.is_dir():
                continue
            if path.suffix != '.md' and path.name != 'README.md':
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            yield resolved


def _match_doc_class(path: Path, classes: Iterable[_DocClass], root: Path) -> Optional[_DocClass]:
    """Match a document path to a doc class."""
    posix_path = path.relative_to(root).as_posix()
    for doc_class in classes:
        for pattern in doc_class.patterns:
            if fnmatch.fnmatch(posix_path, pattern):
                return doc_class
    return None


def _read_metadata(path: Path, field: str) -> Optional[date]:
    """Read a metadata date field from a document."""
    marker = '- **{0}**:'.format(field)
    content = read_text(path, encoding='utf-8')
    for line in content.splitlines():
        if not line.startswith(marker):
            continue
        value = line.split(marker, 1)[1].strip()
        if not value:
            return None
        return _parse_date(value)
    return None


def _parse_date(value: str) -> Optional[date]:
    """Parse a date from a metadata string."""
    token = value.strip()
    if len(token) >= DATE_PREFIX_LEN:
        token = token[:DATE_PREFIX_LEN]
    try:
        return date_fromisoformat(token)
    except ValueError:
        return None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the auto-block updater CLI.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
