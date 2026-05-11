"""Sync hosted CI files from tracked templates.

Responsibility: manage generated GitHub and GitLab CI projections from tracked templates.
Usage: invoke via ``di-effect ci templates sync``.
Boundary: template comparison and file writes only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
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
    check: bool = check_option(default=DEFAULT_CHECK),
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
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize(content: str) -> str:
    return content.replace('\r\n', '\n')


def _parse_targets(raw: str) -> List[str]:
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


def _read_normalized_content(path: Path) -> str:
    return _normalize_artifact_content(read_text(path, encoding='utf-8'))


def _normalize_artifact_content(content: str) -> str:
    content = _normalize(content)
    if not content.endswith('\n'):
        content += '\n'
    return content


def _load_template_content(*, source_path: Path, source_rel: Path) -> Optional[str]:
    if not source_path.exists():
        emit_line(f'Missing template: {source_rel.as_posix()}', file=sys.stderr)
        return None
    return _read_normalized_content(source_path)


def _check_target_content(
    *,
    source_content: str,
    target_path: Path,
    target_rel: Path,
    require_present: bool,
) -> int:
    if not target_path.exists():
        message = f'Missing optional target (skipped): {target_rel.as_posix()}'
        if require_present:
            emit_line(message.replace(' (skipped)', ''), file=sys.stderr)
            return 1
        emit_line(message)
        return 0
    projection = text_artifact_projection(
        Path(),
        target_path,
        source_content,
        normalize=_normalize_artifact_content,
    )
    if projection.is_mismatched():
        emit_line(f'Out of sync: {target_rel.as_posix()}', file=sys.stderr)
        return 1
    emit_line(f'Up to date: {target_rel.as_posix()}')
    return 0


def _write_target_content(
    *,
    source_content: str,
    source_rel: Path,
    target_path: Path,
    target_rel: Path,
    force: bool,
) -> int:
    projection = text_artifact_projection(
        Path(),
        target_path,
        source_content,
        normalize=_normalize_artifact_content,
    )
    if target_path.exists():
        if not projection.is_mismatched():
            emit_line(f'No change: {target_rel.as_posix()}')
            return 0
        if not force:
            emit_line(
                f'Target differs and --force was not set: {target_rel.as_posix()}',
                file=sys.stderr,
            )
            return 1
    projection.write()
    emit_line(f'Synced {target_rel.as_posix()} <- {source_rel.as_posix()}')
    return 0


def _sync_target(
    root: Path,
    name: str,
    *,
    check: bool,
    force: bool,
    require_present: bool,
) -> int:
    source_rel, target_rel = TARGETS[name]
    source_path = root / source_rel
    target_path = root / target_rel

    source_content = _load_template_content(
        source_path=source_path,
        source_rel=source_rel,
    )
    if source_content is None:
        return 2

    if check:
        return _check_target_content(
            source_content=source_content,
            target_path=target_path,
            target_rel=target_rel,
            require_present=require_present,
        )
    return _write_target_content(
        source_content=source_content,
        source_rel=source_rel,
        target_path=target_path,
        target_rel=target_rel,
        force=force,
    )


def _run(args: object) -> int:
    root = repo_root()
    targets = _parse_targets(str(getattr(args, 'target', DEFAULT_TARGET) or DEFAULT_TARGET))
    exit_code = 0
    for name in targets:
        code = _sync_target(
            root,
            name,
            check=bool(getattr(args, 'check', DEFAULT_CHECK)),
            force=bool(getattr(args, 'force', DEFAULT_FORCE)),
            require_present=bool(getattr(args, 'require_present', DEFAULT_REQUIRE_PRESENT)),
        )
        if code != 0 and exit_code == 0:
            exit_code = code
    return exit_code


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
