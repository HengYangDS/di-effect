#!/usr/bin/env python
"""
Scan Markdown files for Mermaid labels longer than a threshold.

Usage:
  python scripts/checks/check_mermaid_label_len.py --root docs/ssot --max-len 18
"""

from __future__ import print_function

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
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

FENCE_START = re.compile(r'^```mermaid\s*$')
FENCE_END = re.compile(r'^```\s*$')

LABEL_PATTERNS = [
    re.compile(r'\["([^"]+)"\]'),
    re.compile(r'\[([^\]\"]+)\]'),
    re.compile(r'\("([^"]+)"\)'),
    re.compile(r'\(([^)]+)\)'),
    re.compile(r'\{"([^"]+)"\}'),
    re.compile(r'\{([^}]+)\}'),
]


app = typer.Typer(help='Mermaid label length lint', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('.', '--root', help='Root directory to scan.'),
    max_len: int = typer.Option(18, '--max-len', help='Max label length.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(root=root, max_len=max_len)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


def iter_md_files(root: Path):
    for path in root.rglob('*.md'):
        if path.is_file():
            yield path


def scan_file(path: Path, max_len: int):  # noqa: C901
    hits = []
    in_mermaid = False
    try:
        lines = path.read_text(encoding='utf-8-sig', errors='ignore').splitlines()
    except OSError:
        return hits
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if FENCE_START.match(stripped):
            in_mermaid = True
            continue
        if in_mermaid and FENCE_END.match(stripped):
            in_mermaid = False
            continue
        if not in_mermaid:
            continue
        if stripped.startswith(('%%', 'classDef')):
            continue
        for pat in LABEL_PATTERNS:
            for match in pat.finditer(line):
                label = match.group(1).strip()
                if not label or label.startswith('http'):
                    continue
                if len(label) > max_len:
                    hits.append((idx, label))
    return hits


def _run(args) -> int:
    root = Path(args.root)
    total = 0
    for md in iter_md_files(root):
        hits = scan_file(md, args.max_len)
        if not hits:
            continue
        rel = md.relative_to(root) if md.is_absolute() or str(md).startswith(str(root)) else md
        for line_no, label in hits:
            total += 1
            print(f'{rel}:{line_no}: {len(label)} :: {label}')

    if total:
        print(f'\nFound {total} label(s) over {args.max_len} chars.')
        return 1
    print('No Mermaid label length issues found.')
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
