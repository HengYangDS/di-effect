"""Package-owned compliance-report CLI and runtime.

Responsibility: expose the canonical compliance-report CLI
and execute evidence-backed report generation.
Usage: invoke via `di-effect repo governance report compliance`
or call `run(args)` from package workflows/tests.
Boundary: CLI binding plus evidence lifecycle and package dispatch only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintCacheState
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.compliance.reporting.sources import CACHE_ENV
from di_effect_tooling.repo.compliance.reporting.sources import CACHE_KEY
from di_effect_tooling.repo.compliance.reporting.sources import CACHE_PATH_ENV
from di_effect_tooling.repo.compliance.reporting.sources import CACHE_VERSION
from di_effect_tooling.repo.compliance.reporting.sources import DEFAULT_CACHE_PATH
from di_effect_tooling.repo.compliance.reporting.sources import DEFAULT_OUTPUT_REL
from di_effect_tooling.repo.compliance.reporting.sources import build_compliance_report
from di_effect_tooling.repo.compliance.reporting.sources import (
    compute_compliance_report_fingerprint,
)
from di_effect_tooling.repo.compliance.reporting.sources import (
    compute_compliance_report_output_fingerprint,
)
from di_effect_tooling.repo.compliance.reporting.sources import compute_compliance_report_repo_state
from di_effect_tooling.repo.compliance.reporting.sources import write_compliance_report
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import optional_text

if TYPE_CHECKING:
    from collections.abc import Mapping

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = DEFAULT_OUTPUT_REL

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate a compliance report for SSOT format policies.',
    add_completion=False,
)

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output JSON report path.',
)

CHECK_OPTION = check_option(
    help_text='Check without writing output.',
)


@app.command('run')
def command(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    check: bool = CHECK_OPTION,
    evidence_dir: str | None = evidence_dir_option(help_text='Evidence directory override.'),
    evidence_tag: str | None = evidence_tag_option(help_text='Evidence tag override.'),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate or verify the compliance report."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue, *, root: Path | None = None) -> int:
    """Execute the compliance report workflow for one prepared argument object."""
    validate_evidence_options(optional_text(args.evidence_dir), optional_text(args.evidence_tag))
    base_root = root or repo_root()
    evidence = EvidenceSession.from_args(
        root=base_root,
        args=args,
        log_name='compliance-report.log',
        metadata={
            'tool': 'run_compliance_report',
            'output': str(args.output),
            'check': args.check,
        },
    )
    exit_code = 0
    try:

        def _run_report(_cache_state: FingerprintCacheState) -> int:
            report = build_compliance_report(base_root)
            return write_compliance_report(
                report,
                Path(args.output),
                check=bool(args.check),
                root=base_root,
                emit=evidence.emit,
            )

        result = run_fingerprint_check(
            title='Compliance report',
            root=base_root,
            cache_env=CACHE_ENV,
            cache_path_env=CACHE_PATH_ENV,
            default_path=DEFAULT_CACHE_PATH,
            cache_version=CACHE_VERSION,
            cache_key=CACHE_KEY,
            fingerprint_provider=lambda: compute_compliance_report_fingerprint(base_root),
            run_check=_run_report,
            cache_hit_predicate=lambda cache_state: _cache_outputs_match(
                cache_state.entries,
                base_root,
                Path(args.output),
            ),
            emit_skip=lambda *_args, **_kwargs: evidence.emit(
                'Compliance report skipped: cache hit.'
            ),
            save_extra_provider=lambda _cache_state: {
                'outputs': compute_compliance_report_output_fingerprint(
                    base_root,
                    Path(args.output),
                ),
                'repo_state': compute_compliance_report_repo_state(base_root),
            },
        )
        exit_code = result
        return result
    finally:
        finalize_evidence_run(
            evidence,
            'compliance_report',
            exit_code=exit_code,
            extra={'output': format_path(Path(args.output), base_root)},
        )


def _cache_outputs_match(entries: object, root: Path, output: Path) -> bool:
    if not isinstance(entries, dict):
        return False
    typed_entries = cast('Mapping[str, object]', entries)
    cached = typed_entries.get(CACHE_KEY)
    if not isinstance(cached, dict):
        return False
    typed_cached = cast('Mapping[str, object]', cached)
    return typed_cached.get('outputs') == compute_compliance_report_output_fingerprint(
        root,
        output,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
