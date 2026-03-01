"""Update auto-generated documentation blocks."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import json
import re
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

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_compat.attrs import frozen
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import normalize_path
from scripts._shared._script_utils import repo_root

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
    """Load a TOML file as a mapping.

    Args:
        path (Path): TOML file path.

    Returns:
        dict: Parsed payload.
    """
    content = read_text(path, encoding='utf-8')
    return cast(dict, tomllib.loads(content))


def _resolve_governance_path(root: Path, config_value: str) -> Optional[Path]:
    """Resolve and validate the governance config path.

    Args:
        root (Path): Repo root.
        config_value (str): Config path value.

    Returns:
        Optional[Path]: Resolved path or None when missing.
    """
    config_path = normalize_path(Path(config_value), root)
    if not config_path.exists():
        emit_line(f'Governance config not found: {config_path}', file=sys.stderr)
        return None
    return config_path


def _select_auto_blocks(payload: dict, block_id: Optional[str]) -> List[Tuple[str, Path]]:
    """Select auto blocks from payload with optional filtering.

    Args:
        payload (dict): Governance payload.
        block_id (Optional[str]): Optional block id filter.

    Returns:
        List[Tuple[str, Path]]: Selected block id/path tuples.
    """
    auto_blocks = _resolve_auto_blocks(payload)
    if block_id:
        auto_blocks = [block for block in auto_blocks if block[0] == block_id]
    return auto_blocks


def _process_auto_blocks(  # noqa: C901
    root: Path, policy: dict, auto_blocks: List[Tuple[str, Path]], *, check: bool
) -> int:
    """Process all configured auto blocks.

    Args:
        root (Path): Repo root.
        policy (dict): Governance policy payload.
        auto_blocks (List[Tuple[str, Path]]): Block id/path tuples.
        check (bool): Whether to run in check-only mode.

    Returns:
        int: Exit code.
    """
    if not auto_blocks:
        emit_line('No auto blocks configured.')
        return 0
    updated = []
    for block, doc_path in auto_blocks:
        result = _update_doc_block(root, policy, block, doc_path, check=check)
        if result is None:
            continue
        updated.append(result)
    if check:
        if updated:
            emit_line('Auto blocks out of date:')
            for path in updated:
                emit_line(f'- {path}')
            return 1
        emit_line('Auto blocks up to date.')
        return 0
    if updated:
        for path in updated:
            emit_line(f'Updated {path}')
    return 0


def _resolve_auto_blocks(payload: dict) -> List[Tuple[str, Path]]:
    """Resolve auto block configuration entries.

    Args:
        payload (dict): Governance payload.

    Returns:
        List[Tuple[str, Path]]: Block id/path tuples.
    """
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
    """Update a single auto block in a document.

    Args:
        root (Path): Repo root.
        policy (dict): Governance policy payload.
        block_id (str): Auto block id.
        doc_path (Path): Document path relative to repo root.
        check (bool): Whether to run in check-only mode.

    Returns:
        Optional[str]: Updated document path (relative) or None if unchanged.
    """
    target = (root / doc_path).resolve()
    if not target.exists():
        emit_line(f'Auto block target missing: {doc_path}')
        return None
    content = read_text(target, encoding='utf-8')
    start = AUTO_BLOCK_START.format(block_id)
    end = AUTO_BLOCK_END
    block = _render_block(block_id, root, policy)
    updated = _replace_block(content, start, end, block)
    if updated == content:
        return None
    if not check:
        write_text(target, updated, encoding='utf-8', newline='\n')
    return target.relative_to(root).as_posix()


def _replace_block(content: str, start: str, end: str, block: str) -> str:
    """Replace or insert an auto block in content.

    Args:
        content (str): Document content.
        start (str): Auto block start marker.
        end (str): Auto block end marker.
        block (str): Rendered block content.

    Returns:
        str: Updated document content.
    """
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


def _render_block(block_id: str, root: Path, policy: dict) -> str:
    """Render the requested auto block content.

    Args:
        block_id (str): Auto block identifier.
        root (Path): Repo root.
        policy (dict): Governance policy payload.

    Returns:
        str: Rendered block content.
    """
    if block_id == 'status_metrics':
        return _render_status_metrics(root)
    if block_id == 'doc_freshness_audit':
        return _render_doc_freshness_audit(root, policy)
    if block_id == 'package_inventory':
        return _render_package_inventory(root)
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
    """Render status metrics summary.

    Args:
        root (Path): Repo root.

    Returns:
        str: Rendered metrics block.
    """
    junit = _read_junit(root / 'var/reports/tests/junit.xml')
    coverage = _read_coverage(root / 'var/reports/tests/coverage.xml')
    adr_counts = _read_adr_counts(root / 'docs/ssot/adr/ADR_INDEX.md')
    packages = _count_packages(root / 'packages')
    python_policy = _read_python_policy(root / 'pyproject.toml')
    summary = _read_summary(root / 'var/reports/tests/summary.json')

    lines = [
        '- Tests (latest junit): {0} total, {1} failed, {2} skipped'.format(
            junit['tests'],
            junit['failures'],
            junit['skipped'],
        ),
        '- Coverage (line-rate): {0} (source: var/reports/tests/coverage.xml)'.format(
            _format_pct(coverage),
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
        '- Test run: {0}'.format(summary or junit['timestamp'] or 'unknown'),
    ]
    return '\n'.join(lines)


def _render_package_inventory(root: Path) -> str:
    """Render a package inventory table.

    Args:
        root (Path): Repo root.

    Returns:
        str: Rendered inventory block.
    """
    packages_dir = root / 'packages'
    if not packages_dir.exists():
        return '- packages/ directory not found.'
    packages = _list_packages(packages_dir)
    if not packages:
        return '- No packages found under packages/.'
    rows = [['`{0}`'.format(name), 'packages/{0}'.format(name)] for name in packages]
    return _render_table(['Package', 'Path'], rows)


def _list_packages(packages_dir: Path) -> List[str]:
    """List package directories that contain metadata.

    Args:
        packages_dir (Path): Packages directory.

    Returns:
        List[str]: Sorted package names.
    """
    names: List[str] = []
    for entry in packages_dir.iterdir():
        if not entry.is_dir():
            continue
        if (entry / 'pyproject.toml').exists() or (entry / 'README.md').exists():
            names.append(entry.name)
    return sorted(names)


def _render_core_module_tree(root: Path) -> str:
    """Render the core module tree block.

    Args:
        root (Path): Repo root.

    Returns:
        str: Rendered tree block.
    """
    core_dir = root / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    return _render_tree_block(core_dir, root_label='di_effect_core')


def _render_test_layout_tree(root: Path) -> str:
    """Render the tests layout tree block.

    Args:
        root (Path): Repo root.

    Returns:
        str: Rendered tree block.
    """
    tests_dir = root / 'tests'
    return _render_tree_block(tests_dir, root_label='tests')


def _render_tree_block(target: Path, *, root_label: Optional[str] = None) -> str:
    """Render a shallow tree block for a target directory.

    Args:
        target (Path): Directory to render.
        root_label (Optional[str]): Label override for the root line.

    Returns:
        str: Rendered tree block.
    """
    if not target.exists():
        return '- Missing path: {0}'.format(target.as_posix())
    label = root_label or target.name
    lines = ['{0}/'.format(label)]
    for entry in _sorted_children(target):
        suffix = '/' if entry.is_dir() else ''
        lines.append('  {0}{1}'.format(entry.name, suffix))
    return '\n'.join(['```text', *lines, '```'])


def _sorted_children(target: Path) -> List[Path]:
    """Return sorted child entries for tree rendering.

    Args:
        target (Path): Directory to list.

    Returns:
        List[Path]: Sorted child paths.
    """
    entries: List[Path] = []
    for entry in target.iterdir():
        if entry.name in {'__pycache__', '.gitkeep', '.DS_Store'}:
            continue
        entries.append(entry)
    entries.sort(key=lambda item: (0 if item.is_dir() else 1, item.name.lower()))
    return entries


def _render_table(headers: List[str], rows: List[List[str]]) -> str:
    """Render a Markdown table from headers and rows.

    Args:
        headers (List[str]): Header labels.
        rows (List[List[str]]): Table rows.

    Returns:
        str: Rendered Markdown table.
    """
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
    """Format a Markdown table row.

    Args:
        cells (List[str]): Row cell values.
        widths (List[int]): Column widths.

    Returns:
        str: Rendered row string.
    """
    padded = []
    for idx, width in enumerate(widths):
        value = cells[idx] if idx < len(cells) else ''
        padded.append(value.ljust(width))
    return '| {0} |'.format(' | '.join(padded))


def _format_table_sep(widths: List[int]) -> str:
    """Format a Markdown table separator row.

    Args:
        widths (List[int]): Column widths.

    Returns:
        str: Rendered separator row.
    """
    return '| {0} |'.format(' | '.join('-' * width for width in widths))


def _read_junit(path: Path) -> Dict[str, str]:
    """Read JUnit summary attributes from XML.

    Args:
        path (Path): JUnit XML path.

    Returns:
        Dict[str, str]: Summary fields.
    """
    defaults = {'tests': 'unknown', 'failures': 'unknown', 'skipped': 'unknown', 'timestamp': ''}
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
        'skipped': node.attrib.get('skipped', 'unknown'),
        'timestamp': node.attrib.get('timestamp', ''),
    }


def _read_coverage(path: Path) -> Optional[float]:
    """Read coverage line-rate from XML.

    Args:
        path (Path): Coverage XML path.

    Returns:
        Optional[float]: Line-rate ratio or None on error.
    """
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


def _read_adr_counts(path: Path) -> Dict[str, int]:
    """Count ADR status values from the index.

    Args:
        path (Path): ADR index path.

    Returns:
        Dict[str, int]: Status counts and total.
    """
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
    """Count packages under the packages directory.

    Args:
        packages_dir (Path): Packages directory.

    Returns:
        int: Package count.
    """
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
    """Read Python policy values from pyproject.toml.

    Args:
        path (Path): Pyproject path.

    Returns:
        Dict[str, str]: Policy values (min/max/default).
    """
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


def _read_summary(path: Path) -> Optional[str]:
    """Read test run summary timestamp.

    Args:
        path (Path): Summary JSON path.

    Returns:
        Optional[str]: End or start timestamp when available.
    """
    if not path.exists():
        return None
    try:
        payload = json.loads(read_text(path, encoding='utf-8'))
    except json.JSONDecodeError:
        return None
    run = payload.get('run', {})
    if isinstance(run, dict):
        return cast(Optional[str], run.get('end') or run.get('start'))
    return None


def _format_pct(value: Optional[float]) -> str:
    """Format a ratio as a percentage string.

    Args:
        value (Optional[float]): Ratio value.

    Returns:
        str: Formatted percentage.
    """
    if value is None:
        return 'unknown'
    return '{0:.2f}%'.format(value * 100)


def _render_doc_freshness_audit(root: Path, policy: dict) -> str:
    """Render the doc freshness audit block.

    Args:
        root (Path): Repo root.
        policy (dict): Governance policy payload.

    Returns:
        str: Rendered audit block.
    """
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
    """Collect freshness issues for governed docs.

    Args:
        root (Path): Repo root.
        docs (Iterable[Path]): Documents to scan.
        classes (Iterable[_DocClass]): Doc class definitions.
        today (date): Current date.

    Returns:
        Tuple[List[dict], int, int]: Entries, missing count, and stale count.
    """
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
    """Render freshness summary lines.

    Args:
        total (int): Total doc count.
        stale (int): Stale doc count.
        missing (int): Missing metadata count.

    Returns:
        List[str]: Summary lines.
    """
    return [
        '- Governed docs: {0}'.format(total),
        '- Stale (age): {0}'.format(stale),
        '- Missing metadata: {0}'.format(missing),
    ]


def _render_freshness_table(entries: List[dict]) -> List[str]:
    """Render a Markdown table for freshness issues.

    Args:
        entries (List[dict]): Issue entries.

    Returns:
        List[str]: Rendered table lines.
    """
    entries.sort(
        key=lambda item: (
            0 if item['issue'] == 'missing metadata' else 1,
            -(item['age'] or 0),
            item['path'],
        )
    )
    lines = [
        '',
        '| Path | Class | Last Updated | Age (days) | Issue |',
        '| ---- | ----- | ------------ | ---------- | ----- |',
    ]
    for item in entries[:MAX_AUDIT_ROWS]:
        age = '' if item['age'] is None else str(item['age'])
        lines.append(
            '| {0} | {1} | {2} | {3} | {4} |'.format(
                item['path'],
                item['class'],
                item['last_updated'],
                age,
                item['issue'],
            )
        )
    if len(entries) > MAX_AUDIT_ROWS:
        lines.append('')
        lines.append(
            '- Truncated {0} additional entries; run `python -m scripts.checks.check_doc_freshness --all` for full list.'.format(
                len(entries) - MAX_AUDIT_ROWS
            )
        )
    return lines


def _load_doc_classes(policy: dict) -> List[_DocClass]:
    """Load document class definitions from policy payload.

    Args:
        policy (dict): Governance policy payload.

    Returns:
        List[_DocClass]: Document class definitions.
    """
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
    """Collect docs that match configured class patterns.

    Args:
        root (Path): Repo root.
        classes (Iterable[_DocClass]): Doc class definitions.

    Returns:
        List[Path]: Matched document paths.
    """
    patterns: List[str] = []
    for doc_class in classes:
        patterns.extend(doc_class.patterns)
    return list(_expand_patterns(root, patterns))


def _expand_patterns(root: Path, patterns: Iterable[str]) -> Iterable[Path]:
    """Expand document glob patterns into file paths.

    Args:
        root (Path): Repo root.
        patterns (Iterable[str]): Glob patterns.

    Yields:
        Path: Matching document paths.
    """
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
    """Match a document path to a doc class.

    Args:
        path (Path): Document path.
        classes (Iterable[_DocClass]): Doc class definitions.
        root (Path): Repo root.

    Returns:
        Optional[_DocClass]: Matching class, if any.
    """
    posix_path = path.relative_to(root).as_posix()
    for doc_class in classes:
        for pattern in doc_class.patterns:
            if fnmatch.fnmatch(posix_path, pattern):
                return doc_class
    return None


def _read_metadata(path: Path, field: str) -> Optional[date]:
    """Read a metadata date field from a document.

    Args:
        path (Path): Document path.
        field (str): Metadata field label.

    Returns:
        Optional[date]: Parsed date or None if missing/invalid.
    """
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
    """Parse a date from a metadata string.

    Args:
        value (str): Date string value.

    Returns:
        Optional[date]: Parsed date or None when invalid.
    """
    token = value.strip()
    if len(token) >= DATE_PREFIX_LEN:
        token = token[:DATE_PREFIX_LEN]
    try:
        return datetime.fromisoformat(token).date()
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
