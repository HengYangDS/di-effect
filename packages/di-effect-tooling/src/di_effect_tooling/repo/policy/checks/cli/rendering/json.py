"""Validate canonical JSON rendering rules.

Responsibility: expose JSON-rendering validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check quality json-rendering`` or focused
package CLI tests.
Boundary: CLI declaration only; AST inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as json_rendering
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.result.cache import scoped_fingerprint_issue_check_cache
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import (
    collect_json_rendering_check_result,
)
from di_effect_tooling.repo.python.target_files import apply_scoped_target_strings
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.quality.json-rendering')
_EXPLICIT_OPTIONS = {
    'changed_only': ('--changed-only',),
    'base': ('--base',),
    'head': ('--head',),
    'targets_file': ('--targets-file',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check canonical JSON rendering policy.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    paths: Annotated[
        tuple[str, ...],
        cyclopts.Parameter(
            name='*',
            help='Optional files to scan.',
            show_default=False,
        ),
    ] = (),
    *,
    changed_only: Annotated[
        bool,
        cyclopts.Parameter(
            name='--changed-only',
            negative=False,
            help='Check only changed files.',
            show_default=False,
        ),
    ] = False,
    base: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--base',
            help='Base ref for changed-scope resolution.',
            show_default=False,
        ),
    ] = None,
    head: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--head',
            help='Head ref for changed-scope resolution.',
            show_default=False,
        ),
    ] = None,
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='Read additional scoped targets from a newline-delimited file.',
            show_default=False,
        ),
    ] = None,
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
    """Check canonical JSON rendering policy."""
    raw_paths = tuple(paths)
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    if raw_paths:
        args.paths = raw_paths
    return run(apply_scoped_target_strings(args))


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the JSON-rendering check from a prepared runtime namespace."""
    return _SCOPED_CHECK.run(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _cache_for_args(args: object) -> FingerprintIssueCheckCache:
    return scoped_fingerprint_issue_check_cache(
        args,
        json_rendering,
        fingerprint_provider=json_rendering.compute_json_rendering_fingerprint,
        repo_state_provider=json_rendering.compute_json_rendering_repo_state,
    )


_SCOPED_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=collect_json_rendering_check_result,
    hint=CHECK_HINT,
    cache_provider=_cache_for_args,
)

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
