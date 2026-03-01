"""Validate commit subjects against Conventional Commit rules.

Responsibility: Enforce Conventional Commit subject formatting in CI.
Usage: Run as a CI check or ad-hoc git validation script.
Boundary: Reads git history and env vars; does not modify repo state.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import os
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Tuple

from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options

# ============================================================================
# Config
# ============================================================================

DEFAULT_TYPES = (
    'feat',
    'fix',
    'docs',
    'style',
    'refactor',
    'perf',
    'test',
    'build',
    'ci',
    'chore',
    'revert',
)
DEFAULT_SUBJECT_MAX = 72

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate commit subjects against Conventional Commit rules.',
    add_completion=False,
)

RANGE_OPT = typer.Option('', '--range', help='Git rev range override (default: auto).')


@app.command()
def run(
    ctx: typer.Context,
    range_value: str = RANGE_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate commit subjects against Conventional Commit rules.

    Args:
        ctx (typer.Context): Typer context.
        range_value (str): Git rev range override.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(range_value=range_value)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    range_value = args.range_value
    root = _repo_root()
    types, subject_max = _load_config(root)
    pattern = _build_regex(types)
    env = os.environ
    is_ci = bool(env.get('CI') or env.get('CI_PIPELINE_SOURCE'))
    max_count = 0
    if range_value:
        rev_range = range_value
    elif is_ci:
        rev_range = _resolve_range('', env)
    else:
        rev_range = _resolve_local_range(root) or 'HEAD'
        if rev_range == 'HEAD':
            max_count = 1
    subjects = _collect_subjects(root, rev_range, max_count=max_count)
    mr_title = _normalize_mr_title(env.get('CI_MERGE_REQUEST_TITLE', ''))
    errors: List[str] = []
    for sha, subject in subjects:
        reason = _validate_subject(subject, pattern, subject_max)
        if reason:
            errors.append('{0}: {1} ({2})'.format(sha[:12], subject, reason))
    if mr_title:
        reason = _validate_subject(mr_title, pattern, subject_max)
        if reason:
            errors.append('MR title: {0} ({1})'.format(mr_title, reason))
    if errors:
        sys.stderr.write('ERROR: Commit subjects must follow Conventional Commits.\n')
        sys.stderr.write('Examples:\n')
        sys.stderr.write('  feat(scope): task_id | summary\n')
        sys.stderr.write('  fix: summary\n')
        sys.stderr.write('Allowed types: {0}\n'.format(', '.join(types)))
        sys.stderr.write('Invalid commits:\n')
        for error in errors:
            sys.stderr.write('  {0}\n'.format(error))
        return 1
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    """Resolve the repository root.

    Returns:
        Path: Repository root path.
    """
    result = subprocess.run(
        ['git', 'rev-parse', '--show-toplevel'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode == 0:
        return Path(result.stdout.strip())
    return Path(__file__).resolve().parents[2]


def _load_config(root: Path) -> Tuple[List[str], int]:
    """Load Conventional Commit config overrides.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[List[str], int]: Allowed commit types and subject max length.
    """
    types = list(DEFAULT_TYPES)
    subject_max = DEFAULT_SUBJECT_MAX
    config_path = root / '.config' / 'tooling' / 'agents' / 'git.toml'
    if not config_path.is_file():
        return types, subject_max
    try:
        data = load_toml_file(str(config_path))
    except (OSError, ValueError, ConfigError):
        return types, subject_max
    raw_types = data.get('commit_types')
    if isinstance(raw_types, list):
        normalized = [str(item).strip().lower() for item in raw_types if str(item).strip()]
        if normalized:
            types = normalized
    raw_max = data.get('commit_subject_max')
    if isinstance(raw_max, int):
        subject_max = raw_max
    else:
        with contextlib.suppress(TypeError, ValueError):
            subject_max = int(raw_max)
    return types, subject_max


def _build_regex(types: List[str]) -> Pattern:
    """Build the Conventional Commit subject regex.

    Args:
        types (List[str]): Allowed commit types.

    Returns:
        Pattern: Compiled regex.
    """
    types_pattern = '|'.join(re.escape(item) for item in types)
    scope = r'(?:\([A-Za-z0-9][A-Za-z0-9._/-]*\))?'
    bang = r'!?'
    task = r'(?:[A-Za-z0-9][A-Za-z0-9_-]*\s+\|\s+)?'
    return re.compile(rf'^(?:{types_pattern}){scope}{bang}:\s+{task}.+$')


def _is_zero_sha(value: str) -> bool:
    """Return True when the value is an all-zero SHA.

    Args:
        value (str): SHA value.

    Returns:
        bool: True when the SHA is all-zero.
    """
    return value and set(value) == {'0'}


def _resolve_range(range_value: str, env: Dict[str, str]) -> str:
    """Resolve the git revision range for validation.

    Args:
        range_value (str): Explicit git range override.
        env (Dict[str, str]): Environment variables.

    Returns:
        str: Git revision range.
    """
    if range_value:
        return range_value
    target = env.get('CI_MERGE_REQUEST_TARGET_BRANCH_SHA')
    source = env.get('CI_MERGE_REQUEST_SOURCE_BRANCH_SHA')
    if target and source:
        return '{0}..{1}'.format(target, source)
    before = env.get('CI_COMMIT_BEFORE_SHA')
    after = env.get('CI_COMMIT_SHA')
    if before and after and not _is_zero_sha(before):
        return '{0}..{1}'.format(before, after)
    if after:
        return after
    return 'HEAD'


def _resolve_local_range(root: Path) -> str:
    """Resolve the local git range when running outside CI."""
    result = subprocess.run(
        ['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}'],
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        return ''
    upstream = result.stdout.strip()
    if not upstream:
        return ''
    return '{0}..HEAD'.format(upstream)


def _collect_subjects(root: Path, rev_range: str, *, max_count: int = 0) -> List[Tuple[str, str]]:
    """Collect commit subjects for a given git range.

    Args:
        root (Path): Repository root.
        rev_range (str): Git revision range.
        max_count (int): Optional max commit count.

    Returns:
        List[Tuple[str, str]]: Commit SHAs and subjects.

    Raises:
        RuntimeError: When git log fails.
    """
    command = ['git', 'log', '--format=%H%x00%s']
    if max_count:
        command.append('--max-count={0}'.format(max_count))
    command.append(rev_range)
    result = subprocess.run(
        command,
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or 'Failed to read git history.'
        raise RuntimeError(message)
    subjects = []
    for line in result.stdout.splitlines():
        if not line:
            continue
        if '\x00' not in line:
            continue
        sha, subject = line.split('\x00', 1)
        subjects.append((sha.strip(), subject.strip()))
    return subjects


def _should_skip(subject: str) -> bool:
    """Return True when the subject should be skipped.

    Args:
        subject (str): Commit subject.

    Returns:
        bool: True when the subject should be skipped.
    """
    return subject.startswith(('Merge ', 'Revert "', 'fixup! ', 'squash! '))


def _normalize_mr_title(title: str) -> str:
    """Normalize merge request titles for validation.

    Args:
        title (str): Merge request title.

    Returns:
        str: Normalized title.
    """
    title = title.strip()
    if not title:
        return ''
    prefixes = ('draft:', 'wip:')
    lower = title.lower()
    for prefix in prefixes:
        if lower.startswith(prefix):
            return title[len(prefix) :].strip()
    return title


def _validate_subject(subject: str, pattern: Pattern, subject_max: int) -> Optional[str]:
    """Validate a commit subject and return an error reason.

    Args:
        subject (str): Commit subject.
        pattern (Pattern): Compiled regex for validation.
        subject_max (int): Maximum subject length.

    Returns:
        Optional[str]: Error reason or None when valid.
    """
    if not subject or _should_skip(subject):
        return None
    if subject_max and len(subject) > subject_max:
        return 'subject too long ({0} > {1})'.format(len(subject), subject_max)
    if not pattern.match(subject):
        return 'invalid format'
    return None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
