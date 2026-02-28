"""Update auto-generated documentation blocks."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast
from xml.etree import ElementTree

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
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
    check: bool = typer.Option(False, '--check', help='Check only; do not write.'),
    block_id: Optional[str] = typer.Option(
        None,
        '--block',
        help='Limit to a single auto block id.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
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
    return _process_auto_blocks(root, auto_blocks, check=args.check)


# ============================================================================
# Helpers
# ============================================================================


def _load_toml(path: Path) -> dict:
    content = read_text(path, encoding='utf-8')
    return cast(dict, tomllib.loads(content))


def _resolve_governance_path(root: Path, config_value: str) -> Optional[Path]:
    config_path = normalize_path(Path(config_value), root)
    if not config_path.exists():
        emit_line(f'Governance config not found: {config_path}', file=sys.stderr)
        return None
    return config_path


def _select_auto_blocks(payload: dict, block_id: Optional[str]) -> List[Tuple[str, Path]]:
    auto_blocks = _resolve_auto_blocks(payload)
    if block_id:
        auto_blocks = [block for block in auto_blocks if block[0] == block_id]
    return auto_blocks


def _process_auto_blocks(root: Path, auto_blocks: List[Tuple[str, Path]], *, check: bool) -> int:
    if not auto_blocks:
        emit_line('No auto blocks configured.')
        return 0
    updated = []
    for block, doc_path in auto_blocks:
        result = _update_doc_block(root, block, doc_path, check=check)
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


def _update_doc_block(root: Path, block_id: str, doc_path: Path, *, check: bool) -> Optional[str]:
    target = (root / doc_path).resolve()
    if not target.exists():
        emit_line(f'Auto block target missing: {doc_path}')
        return None
    content = read_text(target, encoding='utf-8')
    start = AUTO_BLOCK_START.format(block_id)
    end = AUTO_BLOCK_END
    block = _render_block(block_id, root)
    updated = _replace_block(content, start, end, block)
    if updated == content:
        return None
    if not check:
        write_text(target, updated, encoding='utf-8', newline='\n')
    return target.relative_to(root).as_posix()


def _replace_block(content: str, start: str, end: str, block: str) -> str:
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


def _render_block(block_id: str, root: Path) -> str:
    if block_id == 'status_metrics':
        return _render_status_metrics(root)
    return '- Unsupported auto block: {0}'.format(block_id)


def _render_status_metrics(root: Path) -> str:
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


def _read_junit(path: Path) -> Dict[str, str]:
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
    if value is None:
        return 'unknown'
    return '{0:.2f}%'.format(value * 100)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
