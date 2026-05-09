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
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.runtime_support.command import build_prepared_command_entrypoint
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
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

app, run, _run_app = build_prepared_command_entrypoint(
    app_help='Check CLI config option wiring.',
    runner_attr='_run_cli_config_wiring_check',
    namespace=globals(),
)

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


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    return _run_app(argv)
