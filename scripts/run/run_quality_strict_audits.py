"""Run strict quality profile audits with tracked debt baselines.

Responsibility: execute strict repo-wide audits while failing only on findings that are not recorded
in tracked baseline artifacts.
Usage: python -m scripts.run.run_quality_strict_audits
Boundary: baseline refresh is explicit and writes only tracked files under rules/lint/baselines.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWN_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_SCOPE
from di_effect_tooling.lint.ruff_strict_baseline import ruff_baseline_items
from di_effect_tooling.lint.ruff_strict_baseline import ruff_new_findings
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.markdown_lint_policy import MARKDOWN_LINT_NPX_PACKAGE
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_RUFF_BASELINE = Path('rules/lint/baselines/ruff-strict-baseline.json')
DEFAULT_MARKDOWNLINT_BASELINE = Path('rules/lint/baselines/markdownlint-strict-baseline.json')
DEFAULT_MDFORMAT_BASELINE = Path('rules/lint/baselines/mdformat-strict-baseline.json')
DEFAULT_VALE_BASELINE = Path('rules/lint/baselines/vale-strict-baseline.json')
_MARKDOWNLINT_CONFIG_NAME = '.markdownlint-cli2.yaml'
_MARKDOWNLINT_VERSION_PREFIX = 'markdownlint-cli2 v'
_MARKDOWNLINT_FILE_RETRY_THRESHOLD = 24
_MARKDOWNLINT_CRASH_PREFIXES = ('TypeError:', 'Error:')
_MARKDOWNLINT_FINDING_RE = re.compile(
    r'^(?P<path>.+?):(?P<line>\d+)(?::(?P<column>\d+))?\s+'
    r'(?P<rule>[A-Z0-9-]+(?:/[A-Za-z0-9_-]+)?)\s+(?P<message>.+)$'
)
_MARKDOWNLINT_COUNT_PREFIX = 'COUNT\t'
_MARKDOWNLINT_CANONICAL_CRASH_PREFIX = 'CRASH\t'
_MARKDOWNLINT_LEGACY_CRASH_RE = re.compile(r'^CRASH (?P<path>.+?): (?P<signature>.+)$')
_MDFORMAT_FINDING_RE = re.compile(r'^File "(?P<path>.+)" is not formatted\.$')
_MAX_NEW_FINDINGS = 200
_DEFAULTS = SimpleNamespace(
    ruff_config=QUALITY_STRICT_RUFF_CONFIG,
    markdownlint_config=QUALITY_STRICT_MARKDOWNLINT_CONFIG,
    mdformat_config=QUALITY_STRICT_MDFORMAT_CONFIG,
    vale_config=QUALITY_STRICT_VALE_CONFIG,
    ruff_baseline=DEFAULT_RUFF_BASELINE,
    markdownlint_baseline=DEFAULT_MARKDOWNLINT_BASELINE,
    mdformat_baseline=DEFAULT_MDFORMAT_BASELINE,
    vale_baseline=DEFAULT_VALE_BASELINE,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run strict quality profile audits.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    ruff_config: str = typer.Option(
        str(_DEFAULTS.ruff_config),
        '--ruff-config',
        help='Ruff strict profile config path.',
    ),
    markdownlint_config: str = typer.Option(
        str(_DEFAULTS.markdownlint_config),
        '--markdownlint-config',
        help='markdownlint strict profile config path.',
    ),
    mdformat_config: str = typer.Option(
        str(_DEFAULTS.mdformat_config),
        '--mdformat-config',
        help='mdformat strict profile config path.',
    ),
    vale_config: str = typer.Option(
        str(_DEFAULTS.vale_config),
        '--vale-config',
        help='Vale strict profile config path.',
    ),
    ruff_baseline: str = typer.Option(
        str(_DEFAULTS.ruff_baseline),
        '--ruff-baseline',
        help='Tracked baseline JSON path for strict Ruff findings.',
    ),
    markdownlint_baseline: str = typer.Option(
        str(_DEFAULTS.markdownlint_baseline),
        '--markdownlint-baseline',
        help='Tracked baseline JSON path for strict markdownlint findings.',
    ),
    mdformat_baseline: str = typer.Option(
        str(_DEFAULTS.mdformat_baseline),
        '--mdformat-baseline',
        help='Tracked baseline JSON path for strict mdformat findings.',
    ),
    vale_baseline: str = typer.Option(
        str(_DEFAULTS.vale_baseline),
        '--vale-baseline',
        help='Tracked baseline JSON path for strict Vale findings.',
    ),
    refresh_baselines: bool = typer.Option(
        False,
        '--refresh-baselines',
        help='Rewrite all strict audit baselines from current findings.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run strict-quality audits."""
    args = SimpleNamespace(
        ruff_config=ruff_config,
        markdownlint_config=markdownlint_config,
        mdformat_config=mdformat_config,
        vale_config=vale_config,
        ruff_baseline=ruff_baseline,
        markdownlint_baseline=markdownlint_baseline,
        mdformat_baseline=mdformat_baseline,
        vale_baseline=vale_baseline,
        refresh_baselines=refresh_baselines,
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


def _normalize_path(path: Path, root: Path) -> Path:
    """Resolve a path relative to the repo root."""
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _uses_default_baseline(path: Path, default_path: Path, root: Path) -> bool:
    """Return True when the resolved baseline path matches the tracked default."""
    return path == _normalize_path(default_path, root)


def _normalize_repo_path(raw_path: str, root: Path) -> str:
    """Normalize one absolute or relative repo path into repo-relative POSIX form."""
    candidate = Path(raw_path)
    root_resolved = root.resolve()
    try:
        probe = candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()
        return probe.relative_to(root_resolved).as_posix()
    except (OSError, ValueError):
        return raw_path.replace('\\', '/').lstrip('./')


def _normalize_repo_text(line: str, root: Path) -> str:
    """Normalize path-bearing output lines to repo-relative POSIX text."""
    normalized = line.strip().replace('\\', '/')
    prefixes = [root.resolve().as_posix(), str(root.resolve()).replace('\\', '/')]
    for prefix in prefixes:
        normalized = normalized.replace(prefix + '/', '')
    return normalized


def _existing_scope_paths(root: Path, paths: Sequence[str]) -> List[str]:
    """Return existing repo-relative paths from one configured scope."""
    existing: List[str] = []
    for item in paths:
        rel = str(item).strip()
        if not rel:
            continue
        if (root / rel).exists():
            existing.append(rel)
    return existing


def _baseline_payload(tool: str, items: Set[str], *, format_name: str = 'keys-v1') -> str:
    """Serialize one baseline payload."""
    payload = {
        'version': 1,
        'tool': tool,
        'format': format_name,
        'items': sorted(items),
    }
    return json.dumps(payload, indent=2, sort_keys=True) + '\n'


def _write_baseline(
    path: Path,
    *,
    tool: str,
    items: Set[str],
    format_name: str = 'keys-v1',
) -> None:
    """Write one tracked baseline file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, _baseline_payload(tool, items, format_name=format_name), encoding='utf-8')


def _load_baseline(path: Path, *, label: str) -> Optional[Set[str]]:
    """Load one baseline payload into a normalized key set."""
    try:
        payload = json.loads(read_text(path, encoding='utf-8', errors='replace'))
    except json.JSONDecodeError:
        emit_line(f'{label} baseline {path.as_posix()} is not valid JSON.')
        return None
    items = payload.get('items') if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        emit_line(f'{label} baseline {path.as_posix()} must contain an item list.')
        return None
    values: Set[str] = set()
    for item in items:
        if not isinstance(item, str):
            emit_line(f'{label} baseline {path.as_posix()} contains a non-string item.')
            return None
        token = item.strip()
        if token:
            values.add(token)
    return values


def _resolve_baseline_keys(
    *,
    path: Path,
    default_path: Path,
    root: Path,
    label: str,
) -> Optional[Set[str]]:
    """Load a baseline or treat a missing tracked default as zero debt."""
    if path.exists():
        return _load_baseline(path, label=label)
    if _uses_default_baseline(path, default_path, root):
        return set()
    emit_line(f'{label} baseline {path.as_posix()} not found.')
    return None


def _emit_new_findings(label: str, findings: List[str]) -> None:
    """Emit a bounded list of new findings."""
    emit_line(f'{label} findings not in baseline:')
    for finding in findings[:_MAX_NEW_FINDINGS]:
        emit_line(f'- {finding}')
    if len(findings) > _MAX_NEW_FINDINGS:
        emit_line(f'... {len(findings) - _MAX_NEW_FINDINGS} additional finding(s) omitted.')


def _emit_process_output(*, stdout: str, stderr: str) -> None:
    """Emit captured subprocess output without losing ordering by stream."""
    if stdout.strip():
        sys.stdout.write(stdout)
    if stderr.strip():
        sys.stderr.write(stderr)


def _ruff_command(args: SimpleNamespace) -> List[str]:
    """Build the strict Ruff command."""
    return [
        sys.executable,
        '-m',
        'ruff',
        'check',
        '--config',
        args.ruff_config,
        '--output-format',
        'json',
        *list(QUALITY_STRICT_RUFF_SCOPE),
    ]


def _parse_ruff_diagnostics(output: str, root: Path) -> List[Dict[str, Any]]:
    """Parse Ruff JSON diagnostics into normalized entries."""
    stripped = output.strip()
    if not stripped:
        return []
    payload = json.loads(stripped)
    if not isinstance(payload, list):
        raise TypeError('Ruff strict output must be a JSON list.')
    diagnostics: List[Dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        location = item.get('location')
        if not isinstance(location, dict):
            location = {}
        diagnostics.append(
            {
                'path': _normalize_repo_path(str(item.get('filename', '')), root),
                'line': int(location.get('row') or 0),
                'column': int(location.get('column') or 0),
                'code': str(item.get('code', 'ruff')).strip() or 'ruff',
                'message': str(item.get('message', '')).strip(),
            }
        )
    return diagnostics


def _ruff_display(diagnostic: Dict[str, Any]) -> str:
    """Render one Ruff diagnostic for CLI output."""
    return '{path}:{line}:{column} {code}: {message}'.format(**diagnostic)


def _ruff_new_findings(diagnostics: Sequence[Dict[str, Any]], baseline: Set[str]) -> List[str]:
    """Backward-compatible wrapper for strict Ruff baseline diffing."""
    return ruff_new_findings(diagnostics, baseline)


def _ruff_baseline_items(diagnostics: Sequence[Dict[str, Any]]) -> Set[str]:
    """Backward-compatible wrapper for strict Ruff baseline aggregation."""
    return ruff_baseline_items(diagnostics)


def _run_ruff_audit(args: SimpleNamespace, root: Path) -> int:
    """Run strict Ruff and diff against the tracked baseline."""
    emit_line('Strict profile: ruff...')
    baseline_path = _normalize_path(Path(args.ruff_baseline), root)
    result = run_command(_ruff_command(args), cwd=root, check=False, capture_output=True)
    stdout = result.stdout or ''
    stderr = result.stderr or ''
    try:
        diagnostics = _parse_ruff_diagnostics(stdout, root)
    except (json.JSONDecodeError, ValueError) as exc:
        _emit_process_output(stdout=stdout, stderr=stderr)
        emit_line(f'Strict Ruff output could not be parsed: {exc}')
        return 1
    baseline_items = _ruff_baseline_items(diagnostics)
    if bool(args.refresh_baselines):
        _write_baseline(
            baseline_path,
            tool='ruff-strict',
            items=baseline_items,
            format_name='counts-v1',
        )
        emit_line(
            f'Strict Ruff baseline written to {baseline_path.as_posix()} '
            f'({len(baseline_items)} entries).'
        )
        return 0
    if result.returncode == 0:
        return 0
    if not diagnostics:
        _emit_process_output(stdout=stdout, stderr=stderr)
        emit_line('Strict Ruff failed without JSON diagnostics; treating this as a hard error.')
        return 1
    baseline_keys = _resolve_baseline_keys(
        path=baseline_path,
        default_path=DEFAULT_RUFF_BASELINE,
        root=root,
        label='Strict Ruff',
    )
    if baseline_keys is None:
        return 1
    new_findings = _ruff_new_findings(diagnostics, baseline_keys)
    if not new_findings:
        emit_line('Strict Ruff diagnostics matched baseline; no new findings.')
        return 0
    _emit_new_findings('Strict Ruff', new_findings)
    return 1


def _wrap_command(parts: Sequence[str]) -> List[str]:
    """Wrap Windows batch launchers for direct subprocess execution."""
    command = list(parts)
    if command and sys.platform.startswith('win') and command[0].lower().endswith(('.cmd', '.bat')):
        return ['cmd', '/c', *command]
    return command


def _resolve_markdownlint_command() -> List[str]:
    """Resolve the markdownlint-cli2 launcher command."""
    command = resolve_npx_command(
        MARKDOWN_LINT_NPX_PACKAGE,
        exec_name='markdownlint-cli2',
        install_hint=(
            'Install markdownlint-cli2 globally or ensure npx can fetch '
            f'{MARKDOWN_LINT_NPX_PACKAGE}.'
        ),
    )
    return _wrap_command(command)


def _parse_markdownlint_findings(output: str, root: Path) -> List[str]:
    """Extract normalized markdownlint finding lines."""
    findings: List[str] = []
    for raw_line in output.splitlines():
        line = _normalize_repo_text(raw_line, root)
        if not line or line.startswith(_MARKDOWNLINT_VERSION_PREFIX):
            continue
        if line.startswith('Finding:'):
            continue
        if '.md:' not in line.lower():
            continue
        findings.append(line)
    return findings


def _parse_markdownlint_group_key(item: str) -> Optional[Tuple[str, str]]:
    """Return one `(path, rule)` grouping key for a markdownlint finding line."""
    match = _MARKDOWNLINT_FINDING_RE.match(item.strip())
    if match is None:
        return None
    return (match.group('path').replace('\\', '/'), match.group('rule'))


def _markdownlint_count_key(path: str, rule: str, count: int) -> str:
    """Serialize one canonical markdownlint count-baseline entry."""
    return '{0}{1}\t{2}\t{3}'.format(
        _MARKDOWNLINT_COUNT_PREFIX,
        path.replace('\\', '/'),
        rule,
        count,
    )


def _normalize_markdownlint_crash_key(item: str) -> Optional[str]:
    """Normalize legacy and canonical crash entries to one stable string key."""
    stripped = item.strip().replace('\\', '/')
    if not stripped:
        return None
    if stripped.startswith(_MARKDOWNLINT_CANONICAL_CRASH_PREFIX):
        return stripped
    match = _MARKDOWNLINT_LEGACY_CRASH_RE.match(stripped)
    if match is None:
        return None
    return '{0}{1}\t{2}'.format(
        _MARKDOWNLINT_CANONICAL_CRASH_PREFIX,
        match.group('path').strip(),
        match.group('signature').strip(),
    )


def _markdownlint_baseline_state(items: Set[str]) -> SimpleNamespace:
    """Return normalized markdownlint baseline state from raw or canonical items."""
    counts: Dict[Tuple[str, str], int] = {}
    crashes: Set[str] = set()
    for item in items:
        crash_key = _normalize_markdownlint_crash_key(item)
        if crash_key is not None:
            crashes.add(crash_key)
            continue
        if item.startswith(_MARKDOWNLINT_COUNT_PREFIX):
            parts = item.split('\t', 3)
            if len(parts) != 4:
                continue
            _prefix, path, rule, count_text = parts
            try:
                count = int(count_text)
            except ValueError:
                continue
            key = (path.replace('\\', '/'), rule)
            counts[key] = max(counts.get(key, 0), count)
            continue
        group_key = _parse_markdownlint_group_key(item)
        if group_key is None:
            continue
        counts[group_key] = counts.get(group_key, 0) + 1
    return SimpleNamespace(counts=counts, crashes=crashes)


def _markdownlint_baseline_items(*, findings: Set[str], crash_keys: Set[str]) -> Set[str]:
    """Return canonical baseline items for markdownlint findings and crash debt."""
    state = _markdownlint_baseline_state(findings | crash_keys)
    items = set(state.crashes)
    for (path, rule), count in sorted(state.counts.items()):
        items.add(_markdownlint_count_key(path, rule, count))
    return items


def _markdownlint_new_findings(
    *,
    findings: Set[str],
    crash_keys: Set[str],
    baseline_items: Set[str],
) -> List[str]:
    """Return markdownlint regressions compared with the tracked baseline."""
    current = _markdownlint_baseline_state(findings | crash_keys)
    baseline = _markdownlint_baseline_state(baseline_items)
    regressions: List[str] = []
    for crash_key in sorted(current.crashes):
        if crash_key not in baseline.crashes:
            _prefix, path, signature = crash_key.split('\t', 2)
            regressions.append('CRASH {0}: {1}'.format(path, signature))
    for (path, rule), count in sorted(current.counts.items()):
        baseline_count = baseline.counts.get((path, rule), 0)
        if count > baseline_count:
            regressions.append(
                '{0} {1}: count {2} > baseline {3}'.format(path, rule, count, baseline_count)
            )
    return regressions


def _replace_markdownlint_globs(config_text: str, globs: Sequence[str]) -> str:
    """Replace the markdownlint globs section with one explicit file list."""
    lines = config_text.splitlines()
    new_lines: List[str] = []
    in_globs = False
    found = False
    for line in lines:
        stripped = line.strip()
        if not in_globs and stripped == 'globs:':
            found = True
            in_globs = True
            new_lines.append('globs:')
            for glob in globs:
                new_lines.append(f'  - "{glob}"')
            continue
        if in_globs:
            if stripped.startswith('-'):
                continue
            if stripped == '':
                continue
            if line == line.lstrip():
                in_globs = False
                new_lines.append(line)
            continue
        new_lines.append(line)
    if not found:
        if new_lines and new_lines[-1].strip():
            new_lines.append('')
        new_lines.append('globs:')
        for glob in globs:
            new_lines.append(f'  - "{glob}"')
    return '\n'.join(new_lines).rstrip() + '\n'


def _collect_markdownlint_scope_groups(root: Path) -> List[Tuple[str, List[Path]]]:
    """Resolve strict markdownlint scope entries into markdown-only file groups."""
    groups: List[Tuple[str, List[Path]]] = []
    for raw_scope in QUALITY_STRICT_MARKDOWN_SCOPE:
        rel_scope = str(raw_scope).strip()
        if not rel_scope:
            continue
        scope_path = root / rel_scope
        if not scope_path.exists():
            continue
        if scope_path.is_dir():
            md_paths = resolve_doc_paths(root, paths=[Path(rel_scope)], repo_root=root)
        elif scope_path.suffix.lower() == '.md':
            md_paths = [scope_path.resolve()]
        else:
            md_paths = []
        if not md_paths:
            continue
        groups.append((rel_scope, sorted(md_paths, key=lambda path: path.as_posix().lower())))
    return groups


def _write_markdownlint_batch_config(
    *,
    config_path: Path,
    rel_paths: Sequence[str],
    temp_dir: Path,
) -> Path:
    """Write one canonical-name markdownlint config for an explicit file batch."""
    temp_config = temp_dir / _MARKDOWNLINT_CONFIG_NAME
    config_text = read_text(config_path, encoding='utf-8', errors='replace')
    scoped_text = _replace_markdownlint_globs(config_text, rel_paths)
    write_text(temp_config, scoped_text, encoding='utf-8')
    return temp_config


def _extract_markdownlint_crash_signature(output: str) -> Optional[str]:
    """Return the first normalized markdownlint tool-crash signature, if any."""
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if line.startswith(_MARKDOWNLINT_CRASH_PREFIXES):
            return line
    return None


def _markdownlint_crash_key(paths: Sequence[str], signature: str) -> str:
    """Return one stable baseline key for a markdownlint crash batch."""
    return 'CRASH {0}: {1}'.format(','.join(paths), signature)


def _run_markdownlint_batch(
    *,
    config_path: Path,
    rel_paths: Sequence[str],
    root: Path,
    temp_dir: Path,
) -> SimpleNamespace:
    """Run markdownlint for one explicit markdown batch."""
    temp_config = _write_markdownlint_batch_config(
        config_path=config_path,
        rel_paths=rel_paths,
        temp_dir=temp_dir,
    )
    command = _resolve_markdownlint_command()
    command.extend(['--config', str(temp_config)])
    result = run_command(command, cwd=root, check=False, capture_output=True)
    output = '\n'.join(part for part in ((result.stdout or ''), (result.stderr or '')) if part)
    return SimpleNamespace(
        returncode=result.returncode,
        output=output,
        findings=_parse_markdownlint_findings(output, root),
        crash_signature=_extract_markdownlint_crash_signature(output),
    )


def _collect_markdownlint_batch_items(
    *,
    config_path: Path,
    rel_paths: Sequence[str],
    root: Path,
    temp_dir: Path,
) -> Tuple[Set[str], Set[str], Optional[str]]:
    """Collect findings and crash debt for one markdownlint batch with crash fallback."""
    batch = _run_markdownlint_batch(
        config_path=config_path,
        rel_paths=rel_paths,
        root=root,
        temp_dir=temp_dir,
    )
    if batch.returncode == 0:
        return set(), set(), None
    if batch.crash_signature is None:
        if batch.findings:
            return set(batch.findings), set(), None
        return set(), set(), batch.output
    if len(rel_paths) == 1:
        return set(), {_markdownlint_crash_key(rel_paths, batch.crash_signature)}, None
    if len(rel_paths) <= _MARKDOWNLINT_FILE_RETRY_THRESHOLD:
        findings: Set[str] = set()
        crash_keys: Set[str] = set()
        for rel_path in rel_paths:
            child_findings, child_crashes, child_error = _collect_markdownlint_batch_items(
                config_path=config_path,
                rel_paths=[rel_path],
                root=root,
                temp_dir=temp_dir,
            )
            if child_error is not None:
                return set(), set(), child_error
            findings.update(child_findings)
            crash_keys.update(child_crashes)
        return findings, crash_keys, None
    midpoint = len(rel_paths) // 2
    left_findings, left_crashes, left_error = _collect_markdownlint_batch_items(
        config_path=config_path,
        rel_paths=rel_paths[:midpoint],
        root=root,
        temp_dir=temp_dir,
    )
    if left_error is not None:
        return set(), set(), left_error
    right_findings, right_crashes, right_error = _collect_markdownlint_batch_items(
        config_path=config_path,
        rel_paths=rel_paths[midpoint:],
        root=root,
        temp_dir=temp_dir,
    )
    if right_error is not None:
        return set(), set(), right_error
    return left_findings | right_findings, left_crashes | right_crashes, None


def _run_markdownlint_audit(args: SimpleNamespace, root: Path) -> int:
    """Run strict markdownlint on explicit markdown batches with crash fallback."""
    emit_line('Strict profile: markdownlint...')
    config_path = _normalize_path(Path(args.markdownlint_config), root)
    baseline_path = _normalize_path(Path(args.markdownlint_baseline), root)
    findings: Set[str] = set()
    crash_keys: Set[str] = set()
    with tempfile.TemporaryDirectory(prefix='di-effect-markdownlint-strict-') as temp_dir_raw:
        temp_dir = Path(temp_dir_raw)
        for _label, md_paths in _collect_markdownlint_scope_groups(root):
            rel_paths = [path.relative_to(root).as_posix() for path in md_paths]
            batch_findings, batch_crashes, batch_error = _collect_markdownlint_batch_items(
                config_path=config_path,
                rel_paths=rel_paths,
                root=root,
                temp_dir=temp_dir,
            )
            if batch_error is not None:
                _emit_process_output(stdout=batch_error, stderr='')
                return 1
            findings.update(batch_findings)
            crash_keys.update(batch_crashes)
    baseline_items = _markdownlint_baseline_items(findings=findings, crash_keys=crash_keys)
    if bool(args.refresh_baselines):
        _write_baseline(
            baseline_path,
            tool='markdownlint-strict',
            items=baseline_items,
        )
        emit_line(
            f'Strict markdownlint baseline written to {baseline_path.as_posix()} '
            f'({len(baseline_items)} entries).'
        )
        return 0
    if not baseline_items:
        return 0
    baseline_keys = _resolve_baseline_keys(
        path=baseline_path,
        default_path=DEFAULT_MARKDOWNLINT_BASELINE,
        root=root,
        label='Strict markdownlint',
    )
    if baseline_keys is None:
        return 1
    new_findings = _markdownlint_new_findings(
        findings=findings,
        crash_keys=crash_keys,
        baseline_items=baseline_keys,
    )
    if not new_findings:
        emit_line('Strict markdownlint findings matched baseline; no new findings.')
        return 0
    _emit_new_findings('Strict markdownlint', new_findings)
    return 1


def _parse_mdformat_findings(output: str, root: Path) -> List[str]:
    """Extract repo-relative mdformat finding paths."""
    findings: List[str] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        match = _MDFORMAT_FINDING_RE.match(line)
        if match is None:
            continue
        findings.append(_normalize_repo_path(match.group('path'), root))
    return findings


def _run_mdformat_audit(args: SimpleNamespace, root: Path) -> int:
    """Run strict mdformat and diff the unformatted file set against baseline."""
    emit_line('Strict profile: mdformat...')
    baseline_path = _normalize_path(Path(args.mdformat_baseline), root)
    scope = _existing_scope_paths(root, QUALITY_STRICT_MARKDOWN_SCOPE)
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_markdown_format',
        '--check',
        '--include-ssot',
        '--mdformat-config',
        args.mdformat_config,
        *scope,
    ]
    result = run_command(command, cwd=root, check=False, capture_output=True)
    stdout = result.stdout or ''
    stderr = result.stderr or ''
    findings = _parse_mdformat_findings('\n'.join(part for part in (stdout, stderr) if part), root)
    if bool(args.refresh_baselines):
        _write_baseline(
            baseline_path,
            tool='mdformat-strict',
            items=set(findings),
        )
        emit_line(
            f'Strict mdformat baseline written to {baseline_path.as_posix()} '
            f'({len(findings)} entries).'
        )
        return 0
    if result.returncode == 0:
        return 0
    if not findings:
        _emit_process_output(stdout=stdout, stderr=stderr)
        return 1
    baseline_keys = _resolve_baseline_keys(
        path=baseline_path,
        default_path=DEFAULT_MDFORMAT_BASELINE,
        root=root,
        label='Strict mdformat',
    )
    if baseline_keys is None:
        return 1
    new_findings = [path for path in findings if path not in baseline_keys]
    if not new_findings:
        emit_line('Strict mdformat findings matched baseline; no new findings.')
        return 0
    _emit_new_findings('Strict mdformat', new_findings)
    return 1


def _run_vale_audit(args: SimpleNamespace, root: Path) -> int:
    """Run strict Vale using the existing baseline-aware wrapper."""
    emit_line('Strict profile: vale...')
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_vale',
        '--vale-config',
        args.vale_config,
        '--baseline',
        str(_normalize_path(Path(args.vale_baseline), root)),
        '--include-ssot',
        *_existing_scope_paths(root, QUALITY_STRICT_VALE_SCOPE),
    ]
    if bool(args.refresh_baselines):
        command.insert(8, '--refresh-baseline')
    result = run_command(command, cwd=root, check=False, capture_output=True)
    _emit_process_output(stdout=result.stdout or '', stderr=result.stderr or '')
    return result.returncode


def _run(args: SimpleNamespace) -> int:
    """Execute strict-quality audits."""
    root = repo_root()
    steps = [
        ('Strict profile: ruff', _run_ruff_audit),
        ('Strict profile: markdownlint', _run_markdownlint_audit),
        ('Strict profile: mdformat', _run_mdformat_audit),
        ('Strict profile: vale', _run_vale_audit),
    ]
    failures = []
    for label, runner in steps:
        exit_code = runner(args, root)
        if exit_code != 0:
            failures.append((label, exit_code))
    if not failures:
        emit_line('Strict quality audits passed.')
        return 0
    emit_line('Strict quality audits reported findings:')
    for label, exit_code in failures:
        emit_line('- {0}: exit={1}'.format(label, exit_code))
    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
