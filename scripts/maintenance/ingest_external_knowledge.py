"""Ingest allowlisted web knowledge sources into local autonomy memory artifacts."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import re
import sqlite3
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request
from urllib.request import urlopen

from di_effect_compat.toml import tomllib
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_INGEST_EVENTS_JSONL
from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_INGEST_REPORT_JSON
from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_SNAPSHOTS_DIR
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    sources_path='.config/tooling/automation/learning.toml',
    allowlist_path='.config/tooling/automation/learning.toml',
    output_dir=LEARNING_SNAPSHOTS_DIR,
    report_path=LEARNING_INGEST_REPORT_JSON,
    events_path=LEARNING_INGEST_EVENTS_JSONL,
    memory_db_path='var/tools/autonomy/memory/learning_memory.sqlite',
    max_sources=20,
    timeout_seconds=15,
)
_TAG_RE = re.compile(r'<[^>]+>')
_SPACE_RE = re.compile(r'\s+')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Ingest allowlisted web sources into local memory.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    sources_path: str = typer.Option(
        _DEFAULTS.sources_path,
        '--sources-path',
        help='Source config path (preferred TOML [learning].sources, legacy text/JSON also accepted).',
    ),
    allowlist_path: str = typer.Option(
        _DEFAULTS.allowlist_path,
        '--allowlist-path',
        help='Allowlist config path (preferred TOML [learning].allowlist, legacy text also accepted).',
    ),
    output_dir: str = typer.Option(
        _DEFAULTS.output_dir,
        '--output-dir',
        help='Directory for fetched snapshot files.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output report JSON path.',
    ),
    events_path: str = typer.Option(
        _DEFAULTS.events_path,
        '--events-path',
        help='Output JSONL events path.',
    ),
    memory_db_path: str = typer.Option(
        _DEFAULTS.memory_db_path,
        '--memory-db-path',
        help='SQLite memory database path.',
    ),
    max_sources: int = typer.Option(
        _DEFAULTS.max_sources,
        '--max-sources',
        min=1,
        help='Maximum URLs to ingest per run.',
    ),
    timeout_seconds: int = typer.Option(
        _DEFAULTS.timeout_seconds,
        '--timeout-seconds',
        min=1,
        help='HTTP timeout per URL in seconds.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Ingest configured URLs and persist snapshots + memory rows."""
    args = SimpleNamespace(
        sources_path=sources_path,
        allowlist_path=allowlist_path,
        output_dir=output_dir,
        report_path=report_path,
        events_path=events_path,
        memory_db_path=memory_db_path,
        max_sources=max_sources,
        timeout_seconds=timeout_seconds,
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
    """Execute ingestion flow."""
    root = repo_root()
    sources_path = resolve_repo_path(root, args.sources_path)
    allowlist_path = resolve_repo_path(root, args.allowlist_path)
    output_dir = resolve_repo_path(root, args.output_dir)
    report_path = resolve_repo_path(root, args.report_path)
    events_path = resolve_repo_path(root, args.events_path)
    memory_db_path = resolve_repo_path(root, args.memory_db_path)

    urls = _load_sources(sources_path)[: int(args.max_sources)]
    allowlist = _load_allowlist(allowlist_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, object]] = []
    for url in urls:
        record = _ingest_one(
            url=url,
            allowlist=allowlist,
            output_dir=output_dir,
            timeout_seconds=int(args.timeout_seconds),
        )
        records.append(record)
        _append_jsonl(events_path, record)
    _write_learning_memory(memory_db_path=memory_db_path, records=records)
    payload = {
        'generated_at': _utc_now(),
        'sources_path': str(sources_path),
        'allowlist_path': str(allowlist_path),
        'output_dir': str(output_dir),
        'memory_db_path': str(memory_db_path),
        'total': len(records),
        'ok': len([item for item in records if str(item.get('status')) == 'ok']),
        'skipped': len([item for item in records if str(item.get('status')) == 'skipped']),
        'failed': len([item for item in records if str(item.get('status')) == 'failed']),
        'records': records,
    }
    _write_json(report_path, payload)
    emit_line(
        'Knowledge ingest done: total={0} ok={1} skipped={2} failed={3} report={4}'.format(
            payload['total'],
            payload['ok'],
            payload['skipped'],
            payload['failed'],
            report_path,
        )
    )
    return 0 if int(payload['failed']) == 0 else 1


def _ingest_one(
    *,
    url: str,
    allowlist: Sequence[str],
    output_dir: Path,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Ingest a single URL when allowlisted."""
    host = _host_from_url(url)
    if not _is_allowlisted(host, allowlist):
        return {
            'ts': _utc_now(),
            'url': url,
            'host': host,
            'status': 'skipped',
            'reason': 'host_not_allowlisted',
        }
    try:
        html = _fetch_url(url, timeout_seconds=timeout_seconds)
    except URLError as exc:
        return {
            'ts': _utc_now(),
            'url': url,
            'host': host,
            'status': 'failed',
            'reason': str(exc),
        }
    text = _extract_text(html)
    digest = hashlib.sha1(text.encode('utf-8')).hexdigest()
    title = _extract_title(html)
    file_name = '{0}_{1}.txt'.format(_safe_name(host), digest[:12])
    snapshot_path = output_dir / file_name
    snapshot_path.write_text(text + '\n', encoding='utf-8')
    return {
        'ts': _utc_now(),
        'url': url,
        'host': host,
        'status': 'ok',
        'title': title,
        'digest': digest,
        'chars': len(text),
        'snapshot_path': str(snapshot_path),
    }


def _fetch_url(url: str, *, timeout_seconds: int) -> str:
    """Fetch one URL and decode as UTF-8 best-effort."""
    request = Request(
        url,
        headers={
            'User-Agent': 'di-effect-autonomy/1.0 (+https://github.com/)',
        },
    )
    with urlopen(request, timeout=timeout_seconds) as response:
        payload = response.read()
    return payload.decode('utf-8', errors='replace')


def _extract_title(html: str) -> str:
    """Extract simple HTML title."""
    lower = html.lower()
    start = lower.find('<title>')
    end = lower.find('</title>')
    if start == -1 or end == -1 or end <= start + 7:
        return ''
    raw = html[start + 7 : end]
    return _SPACE_RE.sub(' ', raw).strip()


def _extract_text(html: str) -> str:
    """Convert HTML into compact plain text."""
    stripped = _TAG_RE.sub(' ', html)
    compact = _SPACE_RE.sub(' ', stripped).strip()
    if len(compact) > 60000:
        return compact[:60000]
    return compact


def _load_sources(path: Path) -> List[str]:
    """Load URL list from TOML, or legacy text/JSON payload."""
    if not path.exists():
        return []
    if path.suffix.lower() == '.toml':
        payload = _load_learning_toml(path)
        urls = payload.get('sources', [])
        if not isinstance(urls, list):
            return []
        return _normalize_urls(urls)
    if path.suffix.lower() == '.json':
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except ValueError:
            return []
        urls = payload.get('sources') if isinstance(payload, dict) else None
        if not isinstance(urls, list):
            return []
        return _normalize_urls(urls)

    rows = path.read_text(encoding='utf-8').splitlines()
    normalized: List[str] = []
    for row in rows:
        raw = row.strip()
        if not raw or raw.startswith('#'):
            continue
        if raw.startswith(('http://', 'https://')):
            normalized.append(raw)
    return normalized


def _load_allowlist(path: Path) -> List[str]:
    """Load allowlist domain entries from TOML or legacy text."""
    if not path.exists():
        return []
    if path.suffix.lower() == '.toml':
        payload = _load_learning_toml(path)
        rows = payload.get('allowlist', [])
        if not isinstance(rows, list):
            return []
    else:
        rows = path.read_text(encoding='utf-8').splitlines()
    values: List[str] = []
    for row in rows:
        raw = str(row).strip().lower()
        if not raw or raw.startswith('#'):
            continue
        values.append(raw)
    return sorted(set(values))


def _normalize_urls(values: Sequence[object]) -> List[str]:
    """Normalize URL list and keep http(s) items only."""
    normalized: List[str] = []
    for item in values:
        if not isinstance(item, str):
            continue
        raw = item.strip()
        if raw.startswith(('http://', 'https://')):
            normalized.append(raw)
    return normalized


def _load_learning_toml(path: Path) -> Dict[str, object]:
    """Load [learning] table from TOML config."""
    try:
        payload = tomllib.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return {}
    if not isinstance(payload, dict):
        return {}
    learning = payload.get('learning')
    return learning if isinstance(learning, dict) else {}


def _host_from_url(url: str) -> str:
    """Return normalized host from URL."""
    parsed = urlparse(url)
    return (parsed.netloc or '').lower().split(':', 1)[0]


def _is_allowlisted(host: str, allowlist: Sequence[str]) -> bool:
    """Return true when host matches an allowlist suffix."""
    if not host:
        return False
    for entry in allowlist:
        token = str(entry).strip().lower()
        if not token:
            continue
        if host == token or host.endswith('.' + token):
            return True
    return False


def _write_learning_memory(*, memory_db_path: Path, records: Sequence[Dict[str, object]]) -> None:
    """Persist ingest records into SQLite memory table."""
    memory_db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(memory_db_path) as conn:
        conn.execute(
            'CREATE TABLE IF NOT EXISTS learning_memory ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'ts TEXT NOT NULL, '
            'url TEXT NOT NULL, '
            'host TEXT NOT NULL, '
            'status TEXT NOT NULL, '
            'digest TEXT, '
            'snapshot_path TEXT, '
            'payload_json TEXT NOT NULL'
            ')'
        )
        for record in records:
            conn.execute(
                'INSERT INTO learning_memory (ts, url, host, status, digest, snapshot_path, payload_json) '
                'VALUES (?, ?, ?, ?, ?, ?, ?)',
                (
                    str(record.get('ts') or _utc_now()),
                    str(record.get('url') or ''),
                    str(record.get('host') or ''),
                    str(record.get('status') or ''),
                    str(record.get('digest') or ''),
                    str(record.get('snapshot_path') or ''),
                    json.dumps(record, ensure_ascii=True),
                ),
            )
        conn.commit()


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _append_jsonl(path: Path, payload: Dict[str, object]) -> None:
    """Append one JSONL row."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + '\n')


def _safe_name(value: str) -> str:
    """Normalize string for filesystem-safe filename segment."""
    out = []
    for ch in value.lower():
        if ch.isalnum() or ch in {'-', '_'}:
            out.append(ch)
        else:
            out.append('_')
    return ''.join(out).strip('_') or 'source'


def _utc_now() -> str:
    """Return ISO UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
