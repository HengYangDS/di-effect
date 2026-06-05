"""Tests for implementation style audit contract records."""

from di_effect_contracts.repo.style.audits import IMPLEMENTATION_STYLE_AUDIT_SCHEMA_VERSION
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_CLI
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_DATA_PIPELINE
from di_effect_contracts.repo.style.audits import build_implementation_style_audit
from di_effect_contracts.repo.style.audits import validate_implementation_style_audit
from di_effect_contracts.repo.style.audits import validate_implementation_style_audits


def test_implementation_style_audit_projects_schema_and_normalized_fields() -> None:
    audit = build_implementation_style_audit(
        audit_id=' style.cli.command-surfaces ',
        rail=' System ',
        surface_kind=' CLI ',
        owner_package='di-effect-cli',
        owner_ref='di_effect_cli.pkgdata.command_plane.registry.catalog',
        current_risk=' parser callbacks own behavior ',
        terminal_rewrite=' CLI parses declarations ',
        pure_core_candidates=[' argument-normalization '],
        effect_program_candidates=[' command-execution '],
        provider_handler_candidates=[' terminal-io '],
        generated_projection_candidates=[' help-contract '],
        local_mechanism_deletion_candidates=[' parser-local-branching '],
        proof_closure=' help and smoke tests ',
        forbidden_coupling=[' parser-shell-owns-domain-semantics '],
    )

    assert validate_implementation_style_audit(audit) == ()
    assert audit.to_dict() == {
        'schema_version': IMPLEMENTATION_STYLE_AUDIT_SCHEMA_VERSION,
        'audit_id': 'style.cli.command-surfaces',
        'rail': 'system',
        'surface_kind': 'cli',
        'owner_package': 'di-effect-cli',
        'owner_ref': 'di_effect_cli.pkgdata.command_plane.registry.catalog',
        'current_risk': 'parser callbacks own behavior',
        'terminal_rewrite': 'CLI parses declarations',
        'pure_core_candidates': ['argument-normalization'],
        'effect_program_candidates': ['command-execution'],
        'provider_handler_candidates': ['terminal-io'],
        'generated_projection_candidates': ['help-contract'],
        'local_mechanism_deletion_candidates': ['parser-local-branching'],
        'proof_closure': 'help and smoke tests',
        'forbidden_coupling': ['parser-shell-owns-domain-semantics'],
    }


def test_implementation_style_audit_validation_rejects_empty_and_unsupported_fields() -> None:
    audit = build_implementation_style_audit(
        audit_id='style.bad',
        rail='vendor',
        surface_kind='notebook',
        owner_package='',
        owner_ref='',
        current_risk='',
        terminal_rewrite='',
        proof_closure='',
    )

    assert validate_implementation_style_audit(audit) == (
        'style.bad missing owner_package',
        'style.bad missing owner_ref',
        'style.bad missing current_risk',
        'style.bad missing terminal_rewrite',
        'style.bad missing proof_closure',
        'style.bad missing pure_core_candidates',
        'style.bad missing effect_program_candidates',
        'style.bad missing provider_handler_candidates',
        'style.bad missing generated_projection_candidates',
        'style.bad missing local_mechanism_deletion_candidates',
        'style.bad missing forbidden_coupling',
        'style.bad uses unsupported rail: vendor',
        'style.bad uses unsupported surface kind: notebook',
    )


def test_implementation_style_audits_validation_reports_missing_surfaces_and_ids() -> None:
    audit = build_implementation_style_audit(
        audit_id='style.cli.command-surfaces',
        rail='system',
        surface_kind=STYLE_SURFACE_CLI,
        owner_package='di-effect-cli',
        owner_ref='di_effect_cli.pkgdata.command_plane.registry.catalog',
        current_risk='parser callbacks own behavior',
        terminal_rewrite='CLI parses declarations',
        pure_core_candidates=('argument-normalization',),
        effect_program_candidates=('command-execution',),
        provider_handler_candidates=('terminal-io',),
        generated_projection_candidates=('help-contract',),
        local_mechanism_deletion_candidates=('parser-local-branching',),
        proof_closure='help and smoke tests',
        forbidden_coupling=('parser-shell-owns-domain-semantics',),
    )

    assert validate_implementation_style_audits(
        (audit,),
        required_audit_ids=('style.cli.command-surfaces', 'style.data-pipelines.ir-lowering'),
        required_surface_kinds=(STYLE_SURFACE_CLI, STYLE_SURFACE_DATA_PIPELINE),
        missing_label='terminal implementation style audits',
    ) == (
        'missing terminal implementation style audits: style.data-pipelines.ir-lowering',
        'terminal implementation style audits must include the data_pipeline surface',
    )


def test_implementation_style_audits_validation_reports_duplicate_ids() -> None:
    audit = build_implementation_style_audit(
        audit_id='style.policy.rule-evaluation',
        rail='system',
        surface_kind='policy',
        owner_package='di-effect-tooling',
        owner_ref='di_effect_tooling.repo.policy',
        current_risk='split policy authority',
        terminal_rewrite='config declares and rule engine evaluates',
        pure_core_candidates=('policy-normalization',),
        effect_program_candidates=('policy-check',),
        provider_handler_candidates=('repo-reader',),
        generated_projection_candidates=('policy-catalog',),
        local_mechanism_deletion_candidates=('parallel-parser',),
        proof_closure='policy fixture tests',
        forbidden_coupling=('config-file-owns-runtime-semantics',),
    )

    assert validate_implementation_style_audits((audit, audit)) == (
        'duplicate implementation style audit: style.policy.rule-evaluation',
    )
