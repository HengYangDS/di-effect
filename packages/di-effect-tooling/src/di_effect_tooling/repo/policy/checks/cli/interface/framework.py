"""Validate tracked CLI framework rules.

Responsibility: expose CLI framework validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check cli framework`` or focused package CLI tests.
Boundary: CLI option binding and report emission only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_DEFAULT_PATHS,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_ENV
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_KEY
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_PATH_ENV
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_VERSION
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import DEFAULT_CACHE_PATH
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import (
    collect_cli_framework_violations,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import (
    compute_cli_framework_fingerprint,
)
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Ensure CLI modules avoid argparse and direct click/typer imports.',
    add_completion=False,
)

ROOT_OPT = typer.Option(None, '--root', help='Repo root to inspect (default: auto-detect).')

PATHS_OPT = typer.Option(
    None,
    '--path',
    help='Paths to inspect (defaults to {}).'.format(', '.join(CLI_FRAMEWORK_DEFAULT_PATHS)),
)


@app.command()
def run(
    ctx: typer.Context,
    root: Optional[str] = ROOT_OPT,
    paths: Optional[List[str]] = PATHS_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the CLI framework check."""
    return run_local_prepared_command(locals(), runner=_run_cli_framework_import_check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_cli_framework_import_check(args: RuntimeNamespace) -> int:
    root_arg = namespace_optional_str(args, 'root')
    root = repo_root() if root_arg is None else Path(root_arg).resolve()
    paths = namespace_str_list(args, 'paths')
    pathspecs = tuple(paths) if paths else CLI_FRAMEWORK_DEFAULT_PATHS
    return run_fingerprint_issue_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_cli_framework_fingerprint(root, pathspecs),
        collect_issues=lambda: _framework_issues(root, pathspecs),
        hint=CHECK_HINT,
    )


def _framework_issues(root: Path, pathspecs: Sequence[str]) -> Tuple[str, ...]:
    return tuple(
        f'{rel_path}:{lineno}: {line}'
        for rel_path, lineno, line in collect_cli_framework_violations(root, pathspecs)
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
