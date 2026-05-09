"""Validate format-selection policy.

Responsibility: expose format-selection validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check quality format-selection`` or focused package CLI tests.
Boundary: CLI option binding and report emission only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import BASE_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import CHANGED_ONLY_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import HEAD_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.format.policy.state import EXT_ALLOWLIST
from di_effect_tooling.format.policy.state import ROOT_ALLOWED_FILES
from di_effect_tooling.repo.policy.checks.surfaces.format.selection import (
    FormatSelectionCheckResult,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.selection import (
    collect_format_selection_check_result,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.selection import (
    has_format_selection_issues,
)
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Format selection'
_CHECK_HINT = 'see docs/guides/reference/format-selection-guide.md for policy'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check format selection policy.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the format-selection policy check."""
    return run_local_prepared_command(locals(), runner=_run_format_selection_check)


# ============================================================================
# Public API
# ============================================================================


def render_failure_report(
    result: FormatSelectionCheckResult,
    *,
    changed_only: bool,
) -> str:
    """Render one human-facing format-selection failure report."""
    return render_report_payload(
        CHECK_TITLE,
        _failure_report_sections(result, changed_only=changed_only),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_format_selection_check(args: RuntimeNamespace) -> int:
    changed_only = namespace_bool(args, 'changed_only')
    result = collect_format_selection_check_result(
        repo_root(),
        changed_only=changed_only,
        base=namespace_optional_str(args, 'base'),
        head=namespace_optional_str(args, 'head'),
    )
    if result.scope_error:
        emit_check_error(CHECK_TITLE, reason=result.scope_error)
        return 2
    return _emit_result(result, changed_only=changed_only)


def _render_allowed_prefix_bullets() -> List[str]:
    bullets = []
    for ext, prefixes in sorted(EXT_ALLOWLIST.items()):
        prefix_list = ', '.join(sorted(prefixes)) if prefixes else '(none)'
        bullets.append(f'{ext}: {prefix_list}')
    return bullets


def _render_allowed_root_file_bullets() -> List[str]:
    return [str(name) for name in sorted(ROOT_ALLOWED_FILES)]


def _render_scope_label(*, changed_only: bool, scope_paths: Optional[Tuple[str, ...]]) -> str:
    if not changed_only:
        return 'full'
    return f'changed ({len(scope_paths or ())} file(s))'


def _failure_report_sections(
    result: FormatSelectionCheckResult,
    *,
    changed_only: bool,
) -> List[dict]:
    issue_total = (
        len(result.violations)
        + len(result.json_violations)
        + len(result.json_allowlist_violations)
        + len(result.exception_issues)
    )
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                (
                    'Scope',
                    _render_scope_label(
                        changed_only=changed_only,
                        scope_paths=result.scope_paths,
                    ),
                ),
                ('Issues', issue_total),
                ('Extension violations', len(result.violations)),
                ('JSON violations', len(result.json_violations)),
                ('JSON allowlist violations', len(result.json_allowlist_violations)),
                ('Format exception issues', len(result.exception_issues)),
            ],
        )
    ]
    if result.violations:
        sections.append(
            section_payload(
                'Extension violations',
                bullets=[f'{rel} ({ext})' for rel, ext in sorted(result.violations)],
            )
        )
    if result.json_violations:
        sections.append(
            section_payload(
                'JSON violations',
                bullets=[f'{rel}: {reason}' for rel, reason in sorted(result.json_violations)],
            )
        )
    if result.json_allowlist_violations:
        sections.append(
            section_payload(
                'JSON allowlist violations',
                bullets=sorted(result.json_allowlist_violations),
            )
        )
    if result.exception_issues:
        sections.append(
            section_payload(
                'Format exception registry issues',
                bullets=sorted(result.exception_issues),
            )
        )
    sections.append(
        section_payload(
            'Allowed prefixes by extension',
            bullets=_render_allowed_prefix_bullets(),
        )
    )
    sections.append(
        section_payload(
            'Allowed root files',
            bullets=_render_allowed_root_file_bullets(),
        )
    )
    sections.append(section_payload('Hint', bullets=[_CHECK_HINT]))
    return sections


def _emit_result(
    result: FormatSelectionCheckResult,
    *,
    changed_only: bool,
) -> int:
    failed = has_format_selection_issues(result)
    success_detail = (
        f'changed scope: {len(result.scope_paths or ())} file(s)' if changed_only else None
    )
    return emit_structured_check_outcome(
        CHECK_TITLE,
        failed=failed,
        sections=_failure_report_sections(result, changed_only=changed_only) if failed else (),
        report_type='format_selection',
        success_detail=success_detail,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
