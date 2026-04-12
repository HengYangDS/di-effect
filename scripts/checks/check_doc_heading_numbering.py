"""Check that Markdown headings do not use bare sequential numbers.

Detects patterns like ``## 1 Foo`` or ``### 03. Bar`` that add no semantic
value.  Headings where the number carries meaning (time durations, counts,
versions) must be whitelisted per-directory.

Usage:
    python -m scripts.checks.check_doc_heading_numbering
    python -m scripts.checks.check_doc_heading_numbering --root .
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Types and Constants
# ============================================================================

_SKIP_DIRS = frozenset(
    {
        '.git',
        '.tox',
        'var',
        '__pycache__',
        '.idea',
        'node_modules',
    }
)

_EXEMPT_DIR_PARTS = frozenset(
    {
        'changes',
    }
)

_EXEMPT_FILE_SUFFIXES = ('-cn.md',)

_EXEMPT_FILES = frozenset(
    {
        'how-to-read.md',
        'coordination.md',
    }
)

_HEADING_NUM_RE = re.compile(r'^(#{1,6})\s+0?\d+\.?\s+\S', re.MULTILINE)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check Markdown headings for bare sequential numbers.',
    add_completion=False,
)

ROOT_OPTION = typer.Option(
    '.',
    '--root',
    help='Repository root directory',
)


@app.command()
def run(
    ctx: typer.Context,
    root: str = ROOT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the heading numbering check."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        root=root,
    )
    return _run(args)


# ============================================================================
# Public API
# ============================================================================


def _check_heading_numbering(
    root: Path = Path('.'),
) -> List[str]:
    """Return list of ``file:line: heading`` violation messages."""
    violations: List[str] = []
    for md in sorted(root.rglob('*.md')):
        if any(s in md.parts for s in _SKIP_DIRS):
            continue
        if any(s in md.parts for s in _EXEMPT_DIR_PARTS):
            continue
        if md.name in _EXEMPT_FILES:
            continue
        if any(md.name.endswith(s) for s in _EXEMPT_FILE_SUFFIXES):
            continue
        try:
            lines = read_lines(md, encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        in_fence = False
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith('```'):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if _HEADING_NUM_RE.match(line):
                rel = md.relative_to(root)
                violations.append(f'{rel}:{i}: {line.strip()[:80]}')
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _render_violation_bullets(violations: List[str], *, limit: int = 20) -> List[str]:
    """Return capped violation bullets with overflow summary when needed."""
    bullets = list(violations[:limit])
    if len(violations) > limit:
        bullets.append('... and {0} more'.format(len(violations) - limit))
    return bullets


def _run(args: SimpleNamespace) -> int:
    """Execute the heading numbering check."""
    violations = _check_heading_numbering(Path(args.root))
    if violations:
        emit_check_failure_report(
            'Heading numbering',
            rows=[('Root', Path(args.root).resolve().as_posix())],
            issues=_render_violation_bullets(violations),
            hint='replace bare sequential heading numbers with semantic headings',
        )
        return 1

    emit_check_success('Heading numbering', detail='no bare sequential numbers found')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
