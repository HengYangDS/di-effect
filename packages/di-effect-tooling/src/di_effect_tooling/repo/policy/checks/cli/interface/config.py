"""Validate CLI config wiring.

Responsibility: expose CLI config wiring validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check cli config`` or focused
package CLI tests.
Boundary: CLI/config bootstrap and report emission only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.cli._config.policy import CLI_CONFIG_DOC_PATH
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import CACHE_ENV
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import CACHE_KEY
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import CACHE_PATH_ENV
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import CACHE_VERSION
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import DEFAULT_CACHE_PATH
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import collect_cli_config_failures
from di_effect_tooling.repo.policy.checks.surfaces.cli.config import compute_cli_config_fingerprint
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.cli.config')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check CLI config option wiring.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Check CLI config option wiring."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_cli_config_wiring_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_cli_config_wiring_check(_args: object = None) -> int:
    root = repo_root()
    return run_fingerprint_issue_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_cli_config_fingerprint(root),
        rows=[('Documentation', Path(CLI_CONFIG_DOC_PATH).as_posix())],
        collect_issues=lambda: collect_cli_config_failures(root),
        hint=CHECK_HINT,
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
