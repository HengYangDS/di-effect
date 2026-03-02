#!/usr/bin/env python
"""Fast-forward master from dev with guardrails.

Responsibility: Enforce fast-forward-only sync from a source ref to target ref.
Usage: python -m scripts.git.fast_forward_master --source origin/dev --target origin/master
Boundary: Performs git fetch and optional push; no merge commits.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_SOURCE = 'origin/dev'
DEFAULT_TARGET = 'origin/master'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Fast-forward a target branch from a source ref.', add_completion=False)

_SOURCE_OPTION = typer.Option(DEFAULT_SOURCE, '--source', help='Source ref to fast-forward from.')
_TARGET_OPTION = typer.Option(DEFAULT_TARGET, '--target', help='Target ref to fast-forward.')
_PUSH_OPTION = typer.Option(True, '--push/--no-push', help='Push target update to remote.')


@app.command()
def run(
    ctx: typer.Context,
    source: str = _SOURCE_OPTION,
    target: str = _TARGET_OPTION,
    push: bool = _PUSH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the fast-forward sync CLI.

    Args:
        ctx (typer.Context): Typer context.
        source (str): Source ref to fast-forward from.
        target (str): Target ref to fast-forward.
        push (bool): Whether to push the update.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(source=source, target=target, push=push)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    return _run(args, root=root)


# ============================================================================
# Helpers
# ============================================================================


def _run_git(args: list, *, root: Path, capture_output: bool = False):
    """Run git."""
    return run_command(
        ['git', *args],
        cwd=root,
        capture_output=capture_output,
        encoding='utf-8',
        errors='replace',
    )


def _rev_parse(root: Path, ref: str) -> Optional[str]:
    """Rev parse."""
    result = _run_git(['rev-parse', ref], root=root, capture_output=True)
    if result.returncode != 0:
        return None
    value = (result.stdout or '').strip()
    return value or None


def _is_ancestor(root: Path, base_ref: str, head_ref: str) -> bool:
    """Return whether ancestor."""
    result = _run_git(['merge-base', '--is-ancestor', base_ref, head_ref], root=root)
    return result.returncode == 0


def _strip_remote(ref: str) -> str:
    """Strip remote."""
    if ref.startswith('refs/heads/'):
        return ref[len('refs/heads/') :]
    if '/' in ref:
        return ref.split('/', 1)[1]
    return ref


def _resolve_push_url() -> Optional[str]:
    """Resolve push url."""
    repo_url = os.getenv('CI_REPOSITORY_URL')
    if repo_url:
        return repo_url
    push_token = os.getenv('CI_PUSH_TOKEN')
    if push_token:
        host = os.getenv('CI_SERVER_HOST')
        project = os.getenv('CI_PROJECT_PATH')
        if host and project:
            return f'https://oauth2:{push_token}@{host}/{project}.git'
    job_token = os.getenv('CI_JOB_TOKEN')
    if job_token:
        host = os.getenv('CI_SERVER_HOST')
        project = os.getenv('CI_PROJECT_PATH')
        if host and project:
            return f'https://gitlab-ci-token:{job_token}@{host}/{project}.git'
    return None


def _run(args: SimpleNamespace, *, root: Path) -> int:
    """Run."""
    emit_line(f'Fetching refs to sync {args.source} -> {args.target}...')
    result = _run_git(['fetch', '--prune', 'origin'], root=root)
    if result.returncode != 0:
        emit_line('git fetch failed; cannot sync branches.', file=sys.stderr)
        return 1

    source_sha = _rev_parse(root, args.source)
    target_sha = _rev_parse(root, args.target)
    if not source_sha or not target_sha:
        emit_line('Unable to resolve source/target refs.', file=sys.stderr)
        return 1
    if source_sha == target_sha:
        emit_line('Target already aligned with source; no update needed.')
        return 0
    if not _is_ancestor(root, args.target, args.source):
        emit_line('Target is not an ancestor of source; fast-forward blocked.', file=sys.stderr)
        return 1

    if not args.push:
        emit_line('Fast-forward validated (push disabled).')
        return 0

    push_url = _resolve_push_url()
    if not push_url:
        emit_line(
            'Missing CI_REPOSITORY_URL/CI_PUSH_TOKEN/CI_JOB_TOKEN; cannot push updates.',
            file=sys.stderr,
        )
        return 2

    target_branch = _strip_remote(args.target)
    push_ref = f'{args.source}:refs/heads/{target_branch}'
    emit_line(f'Pushing {args.source} -> {target_branch}...')
    result = _run_git(['push', push_url, push_ref], root=root)
    if result.returncode != 0:
        emit_line('git push failed; branch sync incomplete.', file=sys.stderr)
        return 1
    emit_line('Fast-forward push complete.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI application.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
