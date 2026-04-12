"""Check that OpenSpec changes with affected_doc_ids have updated docs.

When an OpenSpec change declares ``affected_doc_ids`` in its front-matter or
YAML metadata, this checker verifies that the referenced documents were
modified more recently than (or at the same time as) the change itself.

Usage::

    python scripts/docs/check_doc_impact.py
    python scripts/docs/check_doc_impact.py --changes-dir openspec/changes
"""

# ============================================================================
# Imports
# ============================================================================

import re
import subprocess
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_compat.datetime import date_fromisoformat
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_CHANGES_DIR = Path('openspec/changes')
_AFFECTED_RE = re.compile(
    r'affected_doc_ids:\s*\[([^\]]*)\]',
    re.MULTILINE,
)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check that OpenSpec changes with affected_doc_ids have updated docs.',
    add_completion=False,
)

CHANGES_DIR_OPTION = typer.Option(
    _DEFAULT_CHANGES_DIR.as_posix(),
    '--changes-dir',
    help='Path to OpenSpec changes directory',
)


@app.command()
def run(
    ctx: typer.Context,
    changes_dir: str = CHANGES_DIR_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the OpenSpec affected-doc impact check."""
    args = prepare_cli_args(
        ctx,
        changes_dir=changes_dir,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Public API
# ============================================================================


def _check_doc_impact(
    root: Path = Path('.'),
    changes_dir: Path = _DEFAULT_CHANGES_DIR,
) -> List[str]:
    """Return list of violation messages (empty == pass)."""
    violations: List[str] = []
    checked = 0

    changes_path = root / changes_dir
    if not changes_path.is_dir():
        return violations

    for md_file in sorted(changes_path.rglob('*.md')):
        text = read_text(md_file, encoding='utf-8')[:5000]
        affected = _extract_affected_ids(text)
        if not affected:
            continue

        rel_change = md_file.relative_to(root).as_posix()
        change_date = _git_last_modified(rel_change, root)
        if change_date is None:
            continue

        checked += 1
        for doc_id in affected:
            doc_path = root / doc_id
            if not doc_path.is_file():
                doc_path = root / 'docs' / doc_id
            if not doc_path.is_file():
                violations.append(
                    f'{rel_change}: affected doc "{doc_id}" not found',
                )
                continue

            rel_doc = doc_path.relative_to(root).as_posix()
            doc_date = _git_last_modified(rel_doc, root)
            if doc_date is None:
                continue
            if doc_date < change_date:
                violations.append(
                    f'{rel_change}: affected doc "{doc_id}" last modified '
                    f'{doc_date} < change date {change_date}',
                )

    if not violations:
        emit_line(f'Doc impact check: {checked} changes checked, all passed.')
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _git_last_modified(path: str, root: Path) -> Optional[date]:
    """Get last commit date for a file via git log."""
    try:
        result = subprocess.run(
            ['git', 'log', '-1', '--format=%aI', '--', path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            universal_newlines=True,
            cwd=str(root),
            timeout=10,
        )
        if result.returncode == 0 and result.stdout.strip():
            return date_fromisoformat(result.stdout.strip()[:10])
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError):
        pass
    return None


def _extract_affected_ids(text: str) -> List[str]:
    """Extract affected_doc_ids from front-matter text."""
    m = _AFFECTED_RE.search(text)
    if not m:
        return []
    raw = m.group(1)
    ids = [s.strip().strip('"').strip("'") for s in raw.split(',')]
    return [i for i in ids if i]


def _run(args: SimpleNamespace) -> int:
    """Execute the OpenSpec affected-doc impact check."""
    violations = _check_doc_impact(
        root=Path('.'),
        changes_dir=Path(args.changes_dir),
    )
    if violations:
        emit_line(f'Doc impact check: {len(violations)} violations')
        for violation in violations[:20]:
            emit_line(f'  {violation}')
        return 1
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
