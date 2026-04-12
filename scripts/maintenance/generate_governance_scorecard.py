"""Generate governance scorecard artifacts."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.artifact_io import load_artifact_mapping
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_METRICS_JSON
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_MAPPING_OUTPUT_JSON_PATH
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS,
)
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS,
)
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_QUALITY_INVENTORY_JSON_PATH,
)
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_SCORECARD_MINIMUM_SCORE
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_SCORECARD_OUTPUT_MD_PATH
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_SCORECARD_WEIGHT_DOC
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_SCORECARD_WEIGHT_MAPPING
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_SCORECARD_WEIGHT_SECTION
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_ATLAS_PATH
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DOC_METRICS_PATH = Path(DOCS_METRICS_JSON)
_DOC_HEALTH_SCORES = {
    'excellent': 100.0,
    'good': 90.0,
    'needs_improvement': 80.0,
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate governance scorecard.', add_completion=False)

SECTION_ATLAS_OPTION = typer.Option(
    Path(SECTION_GOVERNANCE_ATLAS_PATH),
    '--section-atlas',
    help='Section-governance atlas path.',
)
DOC_METRICS_OPTION = typer.Option(
    _DOC_METRICS_PATH,
    '--doc-metrics',
    help='Documentation metrics JSON path.',
)
MAPPING_OPTION = typer.Option(
    Path(GOVERNANCE_MAPPING_OUTPUT_JSON_PATH),
    '--mapping',
    help='Governance mapping JSON path.',
)
QUALITY_INVENTORY_OPTION = typer.Option(
    Path(GOVERNANCE_QUALITY_INVENTORY_JSON_PATH),
    '--quality-inventory',
    help='Quality tooling inventory JSON path.',
)
OUTPUT_OPTION = typer.Option(
    Path(GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH),
    '--output',
    help='Governance scorecard JSON path.',
)
OUTPUT_MD_OPTION = typer.Option(
    Path(GOVERNANCE_SCORECARD_OUTPUT_MD_PATH),
    '--output-md',
    help='Governance scorecard Markdown path.',
)
MINIMUM_SCORE_OPTION = typer.Option(
    GOVERNANCE_SCORECARD_MINIMUM_SCORE,
    '--minimum-score',
    help='Minimum passing governance score.',
)
WEIGHT_SECTION_OPTION = typer.Option(
    GOVERNANCE_SCORECARD_WEIGHT_SECTION,
    '--weight-section',
    help='Section-governance weight.',
)
WEIGHT_DOC_OPTION = typer.Option(
    GOVERNANCE_SCORECARD_WEIGHT_DOC,
    '--weight-doc',
    help='Documentation quality weight.',
)
WEIGHT_MAPPING_OPTION = typer.Option(
    GOVERNANCE_SCORECARD_WEIGHT_MAPPING,
    '--weight-mapping',
    help='Mapping coverage weight.',
)
QUALITY_MAX_UNCOVERED_CHECKS_OPTION = typer.Option(
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS,
    '--quality-max-uncovered-checks',
    help='Expected max uncovered check scripts.',
)
QUALITY_MAX_UNCOVERED_RUNS_OPTION = typer.Option(
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS,
    '--quality-max-uncovered-runs',
    help='Expected max uncovered run scripts.',
)


@app.command()
def run(
    ctx: typer.Context,
    section_atlas: Path = SECTION_ATLAS_OPTION,
    doc_metrics: Path = DOC_METRICS_OPTION,
    mapping: Path = MAPPING_OPTION,
    quality_inventory: Path = QUALITY_INVENTORY_OPTION,
    output: Path = OUTPUT_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    minimum_score: int = MINIMUM_SCORE_OPTION,
    weight_section: int = WEIGHT_SECTION_OPTION,
    weight_doc: int = WEIGHT_DOC_OPTION,
    weight_mapping: int = WEIGHT_MAPPING_OPTION,
    quality_max_uncovered_checks: int = QUALITY_MAX_UNCOVERED_CHECKS_OPTION,
    quality_max_uncovered_runs: int = QUALITY_MAX_UNCOVERED_RUNS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate governance scorecard JSON/Markdown artifacts."""
    args = prepare_cli_args(
        ctx,
        section_atlas=section_atlas,
        doc_metrics=doc_metrics,
        mapping=mapping,
        quality_inventory=quality_inventory,
        output=output,
        output_md=output_md,
        minimum_score=minimum_score,
        weight_section=weight_section,
        weight_doc=weight_doc,
        weight_mapping=weight_mapping,
        quality_max_uncovered_checks=quality_max_uncovered_checks,
        quality_max_uncovered_runs=quality_max_uncovered_runs,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _abs_path(root: Path, path: Path) -> Path:
    """Resolve path against repo root."""
    return path if path.is_absolute() else (root / path)


def _string_items(value: object) -> List[str]:
    """Return non-empty string items."""
    if not isinstance(value, list):
        return []
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            items.append(token)
    return items


def _ensure_section_atlas(root: Path, path: Path) -> Dict[str, object]:
    """Ensure section atlas exists, generating it when missing."""
    payload = load_artifact_mapping(path, encoding='utf-8')
    if payload:
        return payload
    command = [
        sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--warn-only',
        '--atlas-out',
        path.as_posix(),
    ]
    run_command(command, cwd=root)
    return load_artifact_mapping(path, encoding='utf-8')


def _ensure_mapping_payload(root: Path, path: Path) -> Dict[str, object]:
    """Ensure governance mapping payload exists."""
    payload = load_artifact_mapping(path, encoding='utf-8')
    if payload:
        return payload
    command = [
        sys.executable,
        '-m',
        'scripts.generate.generate_governance_mapping',
        '--output',
        path.as_posix(),
    ]
    run_command(command, cwd=root)
    return load_artifact_mapping(path, encoding='utf-8')


def _ensure_doc_metrics_payload(root: Path, path: Path) -> Dict[str, object]:
    """Ensure documentation metrics payload exists when using the canonical path."""
    payload = load_artifact_mapping(path, encoding='utf-8')
    if payload:
        return payload
    default_path = _abs_path(root, _DOC_METRICS_PATH)
    if path != default_path:
        return {}
    command = [
        sys.executable,
        'scripts/checks/check_doc_metrics.py',
        '--json',
    ]
    run_command(command, cwd=root)
    return load_artifact_mapping(path, encoding='utf-8')


def _ensure_quality_inventory_payload(root: Path, path: Path) -> Dict[str, object]:
    """Ensure quality tooling inventory payload exists."""
    payload = load_artifact_mapping(path, encoding='utf-8')
    if payload:
        return payload
    command = [
        sys.executable,
        '-m',
        'scripts.generate.generate_quality_tool_inventory',
        '--output',
        path.as_posix(),
    ]
    run_command(command, cwd=root)
    return load_artifact_mapping(path, encoding='utf-8')


def _quality_inventory_signal(
    quality_inventory_payload: Dict[str, object],
    *,
    quality_max_uncovered_checks: int,
    quality_max_uncovered_runs: int,
) -> Dict[str, object]:
    """Build quality inventory gate signal."""
    summary = (
        quality_inventory_payload.get('summary')
        if isinstance(quality_inventory_payload.get('summary'), dict)
        else {}
    )
    tool_stacks = (
        quality_inventory_payload.get('tool_stacks')
        if isinstance(quality_inventory_payload.get('tool_stacks'), dict)
        else {}
    )
    tier_counts = (
        tool_stacks.get('tier_counts') if isinstance(tool_stacks.get('tier_counts'), dict) else {}
    )
    proof_lane_counts = (
        tool_stacks.get('proof_lane_counts')
        if isinstance(tool_stacks.get('proof_lane_counts'), dict)
        else {}
    )
    principle_backends = (
        quality_inventory_payload.get('principle_tool_backends')
        if isinstance(quality_inventory_payload.get('principle_tool_backends'), dict)
        else {}
    )
    principle_backend_summary = (
        principle_backends.get('summary')
        if isinstance(principle_backends.get('summary'), dict)
        else {}
    )
    launcher_counts = (
        tool_stacks.get('launcher_counts')
        if isinstance(tool_stacks.get('launcher_counts'), dict)
        else {}
    )
    uncovered_checks = int(summary.get('uncovered_check_script_count', 0))
    uncovered_runs = int(summary.get('uncovered_run_script_count', 0))
    tool_stack_count = int(tool_stacks.get('stack_count', 0))
    launchable_tool_stack_count = int(
        summary.get('launchable_tool_stack_count', tool_stacks.get('launchable_count', 0))
    )
    runtime_surface_complete = (
        tool_stack_count == launchable_tool_stack_count
        and int(launcher_counts.get('readme-only', 0)) == 0
    )
    principle_backend_inventory_present = bool(principle_backend_summary)
    missing_principle_backend_ids = _string_items(
        principle_backend_summary.get('missing_backend_ids')
    )
    principle_backend_complete = (
        principle_backend_inventory_present
        and int(principle_backend_summary.get('missing_backend_count', 0)) == 0
        and not missing_principle_backend_ids
    )
    within_threshold = uncovered_checks <= int(
        quality_max_uncovered_checks
    ) and uncovered_runs <= int(quality_max_uncovered_runs)
    return {
        'uncovered_check_script_count': uncovered_checks,
        'uncovered_run_script_count': uncovered_runs,
        'max_uncovered_checks': int(quality_max_uncovered_checks),
        'max_uncovered_runs': int(quality_max_uncovered_runs),
        'within_threshold': within_threshold,
        'tool_stack_count': tool_stack_count,
        'default_enabled_tool_stack_count': int(tool_stacks.get('default_enabled_count', 0)),
        'launchable_tool_stack_count': launchable_tool_stack_count,
        'launcher_coverage_pct': float(
            summary.get('launcher_coverage_pct', tool_stacks.get('launcher_coverage_pct', 0.0))
        ),
        'compose_launcher_tool_stack_count': int(
            summary.get(
                'compose_launcher_tool_stack_count',
                tool_stacks.get('compose_launcher_count', 0),
            )
        ),
        'delegated_launcher_tool_stack_count': int(
            summary.get(
                'delegated_launcher_tool_stack_count',
                tool_stacks.get('delegated_launcher_count', 0),
            )
        ),
        'multi_variant_tool_stack_count': int(
            summary.get('multi_variant_tool_stack_count', tool_stacks.get('multi_variant_count', 0))
        ),
        'readme_only_tool_stack_count': int(launcher_counts.get('readme-only', 0)),
        'runtime_surface_complete': runtime_surface_complete,
        'primary_tool_stack_count': int(tier_counts.get('primary', 0)),
        'exploratory_tool_stack_count': int(tier_counts.get('exploratory', 0)),
        'default_proof_tool_stack_count': int(proof_lane_counts.get('default', 0)),
        'manual_proof_tool_stack_count': int(proof_lane_counts.get('manual', 0)),
        'principle_backend_inventory_present': principle_backend_inventory_present,
        'principle_backend_count': int(principle_backend_summary.get('declared_backend_count', 0)),
        'active_principle_backend_count': int(
            principle_backend_summary.get('active_backend_count', 0)
        ),
        'adapted_principle_backend_count': int(
            principle_backend_summary.get('adapted_backend_count', 0)
        ),
        'excepted_principle_backend_count': int(
            principle_backend_summary.get('excepted_backend_count', 0)
        ),
        'missing_principle_backend_count': int(
            principle_backend_summary.get('missing_backend_count', 0)
        ),
        'principle_backend_coverage_pct': float(
            principle_backend_summary.get('backend_coverage_pct', 0.0)
        ),
        'fully_covered_principle_count': int(
            principle_backend_summary.get('fully_covered_principle_count', 0)
        ),
        'excepted_principle_count': int(
            principle_backend_summary.get('excepted_principle_count', 0)
        ),
        'partially_covered_principle_count': int(
            principle_backend_summary.get('partially_covered_principle_count', 0)
        ),
        'uncovered_principle_count': int(
            principle_backend_summary.get('uncovered_principle_count', 0)
        ),
        'missing_principle_backend_ids': missing_principle_backend_ids,
        'principle_backend_complete': principle_backend_complete,
    }


def _bounded_score(raw: float) -> float:
    """Clamp score into [0, 100]."""
    if raw < 0:
        return 0.0
    if raw > 100:
        return 100.0
    return round(raw, 2)


def _section_score(section_atlas: Dict[str, object]) -> float:
    """Compute section-governance sub-score."""
    summary = section_atlas.get('summary') if isinstance(section_atlas.get('summary'), dict) else {}
    violations = float(summary.get('violations', 0))
    violating_files = float(summary.get('violating_files', 0))
    would_update_files = float(summary.get('would_update_files', 0))
    penalty = (violations * 5.0) + (violating_files * 2.0) + (would_update_files * 1.0)
    return _bounded_score(100.0 - penalty)


def _doc_score(doc_metrics: Dict[str, object]) -> float:
    """Compute documentation sub-score."""
    quality = doc_metrics.get('quality_indicators')
    if not isinstance(quality, dict):
        return 80.0
    raw = quality.get('documentation_health', 80)
    if isinstance(raw, (int, float)):
        return _bounded_score(float(raw))
    if isinstance(raw, str):
        return _DOC_HEALTH_SCORES.get(raw.strip().lower(), 80.0)
    return 80.0


def _mapping_score(mapping_payload: Dict[str, object]) -> float:
    """Compute mapping completeness sub-score."""
    summary = (
        mapping_payload.get('summary') if isinstance(mapping_payload.get('summary'), dict) else {}
    )
    total = float(summary.get('total_policies', 0))
    coverage = float(summary.get('mapping_coverage_pct', 0))
    policies_with_checks = float(summary.get('policies_with_checks', 0))
    policies_with_enforcement = float(
        summary.get(
            'policies_with_enforcement_surfaces',
            max(policies_with_checks, float(summary.get('policies_with_policy_modules', 0))),
        )
    )
    enforcement_ratio = (policies_with_enforcement / total) * 100.0 if total > 0 else 0.0
    check_ratio = (policies_with_checks / total) * 100.0 if total > 0 else 0.0
    return _bounded_score((coverage * 0.5) + (enforcement_ratio * 0.3) + (check_ratio * 0.2))


def _weighted_average(
    *, section: float, doc: float, mapping: float, weights: Dict[str, int]
) -> float:
    """Compute weighted governance score."""
    total_weight = float(weights['section'] + weights['doc'] + weights['mapping'])
    if total_weight <= 0:
        return _bounded_score((section + doc + mapping) / 3.0)
    score = (
        (section * float(weights['section']))
        + (doc * float(weights['doc']))
        + (mapping * float(weights['mapping']))
    ) / total_weight
    return _bounded_score(score)


def _build_payload(
    *,
    section_atlas: Dict[str, object],
    doc_metrics: Dict[str, object],
    mapping_payload: Dict[str, object],
    quality_inventory_payload: Dict[str, object],
    quality_max_uncovered_checks: int,
    quality_max_uncovered_runs: int,
    minimum_score: int,
    weights: Dict[str, int],
) -> Dict[str, object]:
    """Build governance scorecard payload."""
    section = _section_score(section_atlas)
    doc = _doc_score(doc_metrics)
    mapping = _mapping_score(mapping_payload)
    overall = _weighted_average(section=section, doc=doc, mapping=mapping, weights=weights)
    trend = section_atlas.get('trend') if isinstance(section_atlas.get('trend'), dict) else {}
    has_regression = bool(trend.get('has_regression', False))
    quality_inventory = _quality_inventory_signal(
        quality_inventory_payload,
        quality_max_uncovered_checks=quality_max_uncovered_checks,
        quality_max_uncovered_runs=quality_max_uncovered_runs,
    )
    status = (
        'pass'
        if overall >= float(minimum_score)
        and not has_regression
        and bool(quality_inventory.get('within_threshold'))
        and bool(quality_inventory.get('runtime_surface_complete'))
        and bool(quality_inventory.get('principle_backend_complete'))
        else 'review'
    )
    return {
        'generated_at_utc': utc_now(),
        'scores': {
            'section_governance': section,
            'documentation': doc,
            'mapping': mapping,
            'overall': overall,
            'minimum_score': int(minimum_score),
            'status': status,
        },
        'weights': weights,
        'signals': {
            'section_summary': section_atlas.get('summary', {}),
            'section_trend': trend,
            'mapping_summary': mapping_payload.get('summary', {}),
            'doc_quality': doc_metrics.get('quality_indicators', {}),
            'quality_inventory': quality_inventory,
        },
    }


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render governance scorecard Markdown."""
    scores = payload.get('scores', {})
    weights = payload.get('weights', {})
    signals = payload.get('signals', {}) if isinstance(payload.get('signals'), dict) else {}
    quality_inventory = (
        signals.get('quality_inventory')
        if isinstance(signals.get('quality_inventory'), dict)
        else {}
    )
    mapping_summary = (
        signals.get('mapping_summary') if isinstance(signals.get('mapping_summary'), dict) else {}
    )
    doc_quality = signals.get('doc_quality') if isinstance(signals.get('doc_quality'), dict) else {}
    lines = [
        '# Governance Scorecard',
        '',
        '- Generated at (UTC): {0}'.format(payload.get('generated_at_utc', 'unknown')),
        '- Status: {0}'.format(scores.get('status', 'review')),
        '',
        '---',
        '',
        '## Scores',
        '',
        '| Dimension | Score | Weight |',
        '| --- | ---: | ---: |',
        '| Section Governance | {0} | {1} |'.format(
            scores.get('section_governance', 0),
            int(weights.get('section', 0)),
        ),
        '| Documentation | {0} | {1} |'.format(
            scores.get('documentation', 0),
            int(weights.get('doc', 0)),
        ),
        '| Mapping | {0} | {1} |'.format(
            scores.get('mapping', 0),
            int(weights.get('mapping', 0)),
        ),
        '| Overall | {0} | 100 |'.format(scores.get('overall', 0)),
        '',
        '---',
        '',
        '## Acceptance',
        '',
        '- Minimum score: {0}'.format(int(scores.get('minimum_score', 0))),
        '- Current overall score: {0}'.format(scores.get('overall', 0)),
        '- Gate status: {0}'.format(scores.get('status', 'review')),
        '- Documentation health: {0}'.format(doc_quality.get('documentation_health', 'unknown')),
        '- Documentation metadata completeness: {0:.1f}%'.format(
            float(doc_quality.get('metadata_completeness', 0.0))
        ),
        '- Policies with enforcement surfaces: {0}'.format(
            int(mapping_summary.get('policies_with_enforcement_surfaces', 0))
        ),
        '- Policies with direct checks: {0}'.format(
            int(mapping_summary.get('policies_with_checks', 0))
        ),
        '- Policies with policy modules: {0}'.format(
            int(mapping_summary.get('policies_with_policy_modules', 0))
        ),
        '- Uncovered checks: {0} (max {1})'.format(
            int(quality_inventory.get('uncovered_check_script_count', 0)),
            int(quality_inventory.get('max_uncovered_checks', 0)),
        ),
        '- Uncovered run scripts: {0} (max {1})'.format(
            int(quality_inventory.get('uncovered_run_script_count', 0)),
            int(quality_inventory.get('max_uncovered_runs', 0)),
        ),
        '- Quality inventory within threshold: {0}'.format(
            'yes' if bool(quality_inventory.get('within_threshold')) else 'no'
        ),
        '- Tool stacks tracked: {0}'.format(int(quality_inventory.get('tool_stack_count', 0))),
        '- Primary tool stacks: {0}'.format(
            int(quality_inventory.get('primary_tool_stack_count', 0))
        ),
        '- Exploratory tool stacks: {0}'.format(
            int(quality_inventory.get('exploratory_tool_stack_count', 0))
        ),
        '- Default-enabled tool stacks: {0}'.format(
            int(quality_inventory.get('default_enabled_tool_stack_count', 0))
        ),
        '- Launchable tool stacks: {0}'.format(
            int(quality_inventory.get('launchable_tool_stack_count', 0))
        ),
        '- Launcher coverage: {0}%'.format(quality_inventory.get('launcher_coverage_pct', 0.0)),
        '- Compose-launcher stacks: {0}'.format(
            int(quality_inventory.get('compose_launcher_tool_stack_count', 0))
        ),
        '- Delegated-launcher stacks: {0}'.format(
            int(quality_inventory.get('delegated_launcher_tool_stack_count', 0))
        ),
        '- Multi-variant tool stacks: {0}'.format(
            int(quality_inventory.get('multi_variant_tool_stack_count', 0))
        ),
        '- Readme-only tool stacks: {0}'.format(
            int(quality_inventory.get('readme_only_tool_stack_count', 0))
        ),
        '- Runtime surface complete: {0}'.format(
            'yes' if bool(quality_inventory.get('runtime_surface_complete')) else 'no'
        ),
        '- Default-proof tool stacks: {0}'.format(
            int(quality_inventory.get('default_proof_tool_stack_count', 0))
        ),
        '- Manual-proof tool stacks: {0}'.format(
            int(quality_inventory.get('manual_proof_tool_stack_count', 0))
        ),
        '- Principle backend inventory present: {0}'.format(
            'yes' if bool(quality_inventory.get('principle_backend_inventory_present')) else 'no'
        ),
        '- Principle-declared backends: {0}'.format(
            int(quality_inventory.get('principle_backend_count', 0))
        ),
        '- Active principle backends: {0}'.format(
            int(quality_inventory.get('active_principle_backend_count', 0))
        ),
        '- Adapter-only principle backends: {0}'.format(
            int(quality_inventory.get('adapted_principle_backend_count', 0))
        ),
        '- Excepted principle backends: {0}'.format(
            int(quality_inventory.get('excepted_principle_backend_count', 0))
        ),
        '- Missing principle backends: {0}'.format(
            int(quality_inventory.get('missing_principle_backend_count', 0))
        ),
        '- Principle backend coverage: {0}%'.format(
            quality_inventory.get('principle_backend_coverage_pct', 0.0)
        ),
        '- Fully covered principles: {0}'.format(
            int(quality_inventory.get('fully_covered_principle_count', 0))
        ),
        '- Excepted principles: {0}'.format(
            int(quality_inventory.get('excepted_principle_count', 0))
        ),
        '- Partially covered principles: {0}'.format(
            int(quality_inventory.get('partially_covered_principle_count', 0))
        ),
        '- Uncovered principles: {0}'.format(
            int(quality_inventory.get('uncovered_principle_count', 0))
        ),
        '- Principle backend complete: {0}'.format(
            'yes' if bool(quality_inventory.get('principle_backend_complete')) else 'no'
        ),
        '- Missing principle backend ids: {0}'.format(
            ', '.join(_string_items(quality_inventory.get('missing_principle_backend_ids')))
            or 'none'
        ),
        '',
    ]
    return '\n'.join(lines)


def _run(args: SimpleNamespace) -> int:
    """Execute governance scorecard generation."""
    root = repo_root()
    section_atlas_path = _abs_path(root, args.section_atlas)
    doc_metrics_path = _abs_path(root, args.doc_metrics)
    mapping_path = _abs_path(root, args.mapping)
    quality_inventory_path = _abs_path(root, args.quality_inventory)
    output_path = _abs_path(root, args.output)
    output_md_path = _abs_path(root, args.output_md)

    section_atlas = _ensure_section_atlas(root, section_atlas_path)
    if not section_atlas:
        emit_line(
            'Section-governance atlas unavailable: {0}'.format(section_atlas_path), file=sys.stderr
        )
        return 1
    doc_metrics = _ensure_doc_metrics_payload(root, doc_metrics_path)
    mapping_payload = _ensure_mapping_payload(root, mapping_path)
    if not mapping_payload:
        emit_line(
            'Governance mapping payload unavailable: {0}'.format(mapping_path), file=sys.stderr
        )
        return 1
    quality_inventory_payload = _ensure_quality_inventory_payload(root, quality_inventory_path)
    if not quality_inventory_payload:
        emit_line(
            'Quality inventory payload unavailable: {0}'.format(quality_inventory_path),
            file=sys.stderr,
        )
        return 1

    weights = {
        'section': int(args.weight_section),
        'doc': int(args.weight_doc),
        'mapping': int(args.weight_mapping),
    }
    payload = _build_payload(
        section_atlas=section_atlas,
        doc_metrics=doc_metrics,
        mapping_payload=mapping_payload,
        quality_inventory_payload=quality_inventory_payload,
        quality_max_uncovered_checks=int(args.quality_max_uncovered_checks),
        quality_max_uncovered_runs=int(args.quality_max_uncovered_runs),
        minimum_score=int(args.minimum_score),
        weights=weights,
    )
    write_json_document(
        ensure_output_file(output_path),
        payload,
        indent=2,
        sort_keys=True,
    )
    write_text(ensure_output_file(output_md_path), _render_markdown(payload))
    emit_line('Governance scorecard generated: {0} and {1}'.format(output_path, output_md_path))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
