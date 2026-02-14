#!/usr/bin/env python
"""Fail if superseded ADRs are referenced without annotation."""

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

EXCLUDE_DIRS = {'adr', 'archives'}
SUPERSEDED_LINE_RE = re.compile(r'\|\s*(ADR-\d+)\s*\|.*\|\s*Superseded\s*\|', re.IGNORECASE)


app = typer.Typer(help='Check superseded ADR references.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('docs/ssot', '--root', help='Root directory to scan.'),
    index: str = typer.Option('docs/ssot/adr/ADR_INDEX.md', '--index', help='ADR index path.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(root=root, index=index)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def resolve_path(value: str, base: Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return (base / path).resolve()


def load_superseded_ids(index_path: Path) -> list:
    if not index_path.exists():
        raise FileNotFoundError(f'Missing ADR index at {index_path}')
    text = index_path.read_text(encoding='utf-8-sig')
    ids = []
    for line in text.splitlines():
        match = SUPERSEDED_LINE_RE.match(line.strip())
        if match:
            ids.append(match.group(1))
    return ids


def is_excluded(path: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in path.parts)


def _run(args) -> int:  # noqa: C901
    root = repo_root()
    scan_root = resolve_path(args.root, root)
    index_path = resolve_path(args.index, root)

    try:
        superseded_ids = load_superseded_ids(index_path)
    except FileNotFoundError as exc:
        print(f'[superseded-adr] ERROR: {exc}', file=sys.stderr)
        return 2

    if not superseded_ids:
        print('[superseded-adr] No superseded ADRs found; skip.')
        return 0

    issues = []
    for path in scan_root.rglob('*.md'):
        if is_excluded(path):
            continue
        try:
            text = path.read_text(encoding='utf-8-sig')
        except OSError:
            continue
        for idx, line in enumerate(text.splitlines(), start=1):
            lower_line = line.lower()
            for adr_id in superseded_ids:
                if adr_id in line and 'superseded' not in lower_line:
                    issues.append(f'{path}:{idx}: {line.strip()}')

    if issues:
        print('[superseded-adr] Superseded ADR references without annotation:')
        for issue in issues:
            print(f'  - {issue}')
        return 1

    print('[superseded-adr] PASS')
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
