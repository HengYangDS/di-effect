"""Sync hosted CI files from repo templates."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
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
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

TARGETS: Dict[str, Tuple[Path, Path]] = {
    'github': (
        Path('.config/ci/github-actions.yml.template'),
        Path('.github/workflows/ci.yml'),
    ),
    'gitlab': (
        Path('.config/ci/gitlab-ci.yml.template'),
        Path('.gitlab-ci.yml'),
    ),
}

DEFAULT_TARGET = 'github,gitlab'
DEFAULT_CHECK = False
DEFAULT_FORCE = False
DEFAULT_REQUIRE_PRESENT = False

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync hosted CI files from templates.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    *,
    target: str = typer.Option(
        DEFAULT_TARGET,
        '--target',
        help='Comma-separated sync targets: github, gitlab.',
    ),
    check: bool = typer.Option(
        DEFAULT_CHECK,
        '--check',
        help='Check without writing changes.',
    ),
    force: bool = typer.Option(
        DEFAULT_FORCE,
        '--force',
        help='Overwrite existing targets when content differs.',
    ),
    require_present: bool = typer.Option(
        DEFAULT_REQUIRE_PRESENT,
        '--require-present',
        help='In --check mode, fail when target files are missing.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync hosted CI files from templates."""
    args = SimpleNamespace(
        target=target,
        check=check,
        force=force,
        require_present=require_present,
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


def _normalize(content: str) -> str:
    """Normalize content for diff checks."""
    return content.replace('\r\n', '\n')


def _parse_targets(raw: str) -> List[str]:
    """Parse target names."""
    parsed: List[str] = []
    seen = set()
    for token in raw.split(','):
        name = token.strip().lower()
        if not name:
            continue
        if name not in TARGETS:
            available = ', '.join(sorted(TARGETS))
            message = f'Unknown target "{name}". Available: {available}'
            raise SystemExit(message)
        if name in seen:
            continue
        seen.add(name)
        parsed.append(name)
    if not parsed:
        available = ', '.join(sorted(TARGETS))
        message = f'No valid targets requested. Available: {available}'
        raise SystemExit(message)
    return parsed


def _sync_target(
    root: Path,
    name: str,
    *,
    check: bool,
    force: bool,
    require_present: bool,
) -> int:
    """Sync one target."""
    source_rel, target_rel = TARGETS[name]
    source_path = root / source_rel
    target_path = root / target_rel

    if not source_path.exists():
        emit_line('Missing template: {0}'.format(source_rel.as_posix()), file=sys.stderr)
        return 2

    source_content = _normalize(read_text(source_path, encoding='utf-8-sig'))
    if not source_content.endswith('\n'):
        source_content += '\n'

    if check:
        if not target_path.exists():
            message = 'Missing optional target (skipped): {0}'.format(target_rel.as_posix())
            if require_present:
                emit_line(message.replace(' (skipped)', ''), file=sys.stderr)
                return 1
            emit_line(message)
            return 0
        target_content = _normalize(read_text(target_path, encoding='utf-8-sig'))
        if not target_content.endswith('\n'):
            target_content += '\n'
        if target_content != source_content:
            emit_line('Out of sync: {0}'.format(target_rel.as_posix()), file=sys.stderr)
            return 1
        emit_line('Up to date: {0}'.format(target_rel.as_posix()))
        return 0

    if target_path.exists():
        target_content = _normalize(read_text(target_path, encoding='utf-8-sig'))
        if not target_content.endswith('\n'):
            target_content += '\n'
        if target_content == source_content:
            emit_line('No change: {0}'.format(target_rel.as_posix()))
            return 0
        if not force:
            emit_line(
                'Target differs and --force was not set: {0}'.format(target_rel.as_posix()),
                file=sys.stderr,
            )
            return 1

    write_text(
        target_path,
        source_content,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )
    emit_line('Synced {0} <- {1}'.format(target_rel.as_posix(), source_rel.as_posix()))
    return 0


def _run(args) -> int:
    """Execute sync operations."""
    root = repo_root()
    targets = _parse_targets(args.target)
    exit_code = 0
    for name in targets:
        code = _sync_target(
            root,
            name,
            check=args.check,
            force=args.force,
            require_present=args.require_present,
        )
        if code != 0 and exit_code == 0:
            exit_code = code
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
