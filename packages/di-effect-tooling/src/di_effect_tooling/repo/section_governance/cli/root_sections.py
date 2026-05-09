"""Root-critical section-governance entrypoint."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_parsed_check_cli
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_compact_cli_args
from di_effect_tooling.cli.runtime_support.parsing.compact import CompactCliArgs
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.section_governance.policy.loading import (
    SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH,
)
from di_effect_tooling.repo.section_governance.policy.loading import (
    SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE,
)
from di_effect_tooling.repo.section_governance.policy.loading import resolve_env_policy_defaults
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Config
# ============================================================================

_USAGE = build_command_plane_tool_text(
    'repo.check.governance.root-sections',
    '[--check|--fix]',
    '[PATH ...]',
)
_DESCRIPTION = 'Root config section governance check (root-critical profile).'

# ============================================================================
# Private Helpers
# ============================================================================


def _build_governance_args(root: Path, *, fix: bool, paths: Sequence[str]) -> List[str]:
    _env_exceptions_default, _env_trend_baseline_default, env_root_profile = (
        resolve_env_policy_defaults()
    )
    args = [
        '--fix' if fix else '--check',
        '--policy-config',
        (root / SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH).as_posix(),
        '--profile',
        env_root_profile or SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE,
    ]
    args.extend(paths)
    return args


def _parse_root_section_tokens(tokens: Sequence[str]) -> CompactCliArgs:
    return parse_compact_cli_args(
        tokens,
        flag_options={'--fix': ('fix', True), '--check': ('fix', False)},
        defaults={'fix': False},
        allow_positionals=True,
        unsupported_option_message='unsupported option(s): {option}',
    )


def _run(parsed: CompactCliArgs) -> int:
    import di_effect_tooling.repo.section_governance.cli.sections as check_section_governance

    root = repo_root()
    delegated_args = _build_governance_args(
        root,
        fix=bool(parsed.values.get('fix')),
        paths=parsed.positionals,
    )
    return check_section_governance.main(delegated_args)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run root-critical governance check by delegating to section governance checker."""
    return run_parsed_check_cli(
        'Section headers',
        argv,
        usage=_USAGE,
        description=_DESCRIPTION,
        parse_args=_parse_root_section_tokens,
        run_check=_run,
    )
