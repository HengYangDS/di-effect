"""Tests for implementation style example contract records."""

from di_effect_contracts.repo.style.audits import STYLE_SURFACE_CLI
from di_effect_contracts.repo.style.examples import DI_EFFECT_IMPLEMENTATION_FLOW
from di_effect_contracts.repo.style.examples import IMPLEMENTATION_STYLE_EXAMPLE_SCHEMA_VERSION
from di_effect_contracts.repo.style.examples import STYLE_EXAMPLE_SUPPORT_CLAIM
from di_effect_contracts.repo.style.examples import build_implementation_style_example
from di_effect_contracts.repo.style.examples import validate_implementation_style_example
from di_effect_contracts.repo.style.examples import validate_implementation_style_examples


def test_implementation_style_example_projects_schema_and_normalized_fields() -> None:
    example = build_implementation_style_example(
        example_id=' style-example.cli.declaration-shell ',
        rail=' System ',
        surface_kind=' CLI ',
        owner_package='di-effect-cli',
        owner_ref='di_effect_cli.command_plane',
        declaration_ref=' command declaration ',
        artifact_envelope_ref=' command catalog envelope ',
        typed_ir_ref=' ProofGraphIR ',
        effect_program_ref=' command effect program ',
        injected_handler_env_ref=' repo handlers ',
        result_ref=' command result ',
        evidence_bundle_ref=' help evidence ',
        chronicle_fact_ref=' ChronicleFactIR.command-proof ',
        allowed_edge_refs=[' parsing '],
        forbidden_patterns=[' parser owns semantics '],
        proof_refs=[' help-contract tests '],
        deletion_test=' CLI framework can change behind the declaration. ',
        support_claim=' Style-Guide-Example-Only ',
    )

    assert validate_implementation_style_example(example) == ()
    assert example.to_dict() == {
        'schema_version': IMPLEMENTATION_STYLE_EXAMPLE_SCHEMA_VERSION,
        'example_id': 'style-example.cli.declaration-shell',
        'rail': 'system',
        'surface_kind': 'cli',
        'owner_package': 'di-effect-cli',
        'owner_ref': 'di_effect_cli.command_plane',
        'implementation_flow': list(DI_EFFECT_IMPLEMENTATION_FLOW),
        'declaration_ref': 'command declaration',
        'artifact_envelope_ref': 'command catalog envelope',
        'typed_ir_ref': 'ProofGraphIR',
        'effect_program_ref': 'command effect program',
        'injected_handler_env_ref': 'repo handlers',
        'result_ref': 'command result',
        'evidence_bundle_ref': 'help evidence',
        'chronicle_fact_ref': 'ChronicleFactIR.command-proof',
        'allowed_edge_refs': ['parsing'],
        'forbidden_patterns': ['parser owns semantics'],
        'proof_refs': ['help-contract tests'],
        'deletion_test': 'CLI framework can change behind the declaration.',
        'support_claim': STYLE_EXAMPLE_SUPPORT_CLAIM,
    }


def test_implementation_style_example_validation_rejects_empty_and_unsupported_fields() -> None:
    example = build_implementation_style_example(
        example_id='style-example.bad',
        rail='vendor',
        surface_kind='notebook',
        owner_package='',
        owner_ref='',
        declaration_ref='',
        artifact_envelope_ref='',
        typed_ir_ref='',
        effect_program_ref='',
        injected_handler_env_ref='',
        result_ref='',
        evidence_bundle_ref='',
        chronicle_fact_ref='',
        deletion_test='',
        support_claim='current-support',
        implementation_flow=('Declaration', 'Result'),
    )

    assert validate_implementation_style_example(example) == (
        'style-example.bad missing owner_package',
        'style-example.bad missing owner_ref',
        'style-example.bad missing declaration_ref',
        'style-example.bad missing artifact_envelope_ref',
        'style-example.bad missing typed_ir_ref',
        'style-example.bad missing effect_program_ref',
        'style-example.bad missing injected_handler_env_ref',
        'style-example.bad missing result_ref',
        'style-example.bad missing evidence_bundle_ref',
        'style-example.bad missing chronicle_fact_ref',
        'style-example.bad missing deletion_test',
        'style-example.bad missing allowed_edge_refs',
        'style-example.bad missing forbidden_patterns',
        'style-example.bad missing proof_refs',
        'style-example.bad must preserve the DI-Effect implementation flow',
        'style-example.bad uses unsupported rail: vendor',
        'style-example.bad uses unsupported surface kind: notebook',
        'style-example.bad support claim must be style-guide-example-only',
    )


def test_implementation_style_examples_validation_reports_missing_surfaces_rails_and_ids() -> None:
    example = build_implementation_style_example(
        example_id='style-example.cli.declaration-shell',
        rail='system',
        surface_kind=STYLE_SURFACE_CLI,
        owner_package='di-effect-cli',
        owner_ref='di_effect_cli.command_plane',
        declaration_ref='command declaration',
        artifact_envelope_ref='command catalog envelope',
        typed_ir_ref='ProofGraphIR',
        effect_program_ref='command effect program',
        injected_handler_env_ref='repo handlers',
        result_ref='command result',
        evidence_bundle_ref='help evidence',
        chronicle_fact_ref='ChronicleFactIR.command-proof',
        allowed_edge_refs=('parsing',),
        forbidden_patterns=('parser owns semantics',),
        proof_refs=('help-contract tests',),
        deletion_test='CLI framework can change behind the declaration.',
    )

    assert validate_implementation_style_examples(
        (example,),
        required_example_ids=(
            'style-example.cli.declaration-shell',
            'style-example.adapter.provider-membrane',
        ),
        required_surface_kinds=('cli', 'adapter'),
        required_rails=('system', 'shared'),
        missing_label='terminal implementation style examples',
    ) == (
        'missing terminal implementation style examples: style-example.adapter.provider-membrane',
        'terminal implementation style examples must include the shared rail',
        'terminal implementation style examples must include the adapter surface',
    )


def test_implementation_style_examples_validation_reports_duplicate_ids() -> None:
    example = build_implementation_style_example(
        example_id='style-example.adapter.provider-membrane',
        rail='shared',
        surface_kind='adapter',
        owner_package='di-effect-adapters',
        owner_ref='di_effect_adapters',
        declaration_ref='neutral port contract',
        artifact_envelope_ref='provider payload envelope',
        typed_ir_ref='ProviderMembraneIR',
        effect_program_ref='adapter call effect',
        injected_handler_env_ref='SDK client handler',
        result_ref='neutral adapter result',
        evidence_bundle_ref='adapter proof evidence',
        chronicle_fact_ref='ChronicleFactIR.provider-membrane-proof',
        allowed_edge_refs=('SDK payload mapping',),
        forbidden_patterns=('provider object crosses neutral port',),
        proof_refs=('provider boundary tests',),
        deletion_test='SDK adapter can change behind the neutral port.',
    )

    assert validate_implementation_style_examples((example, example)) == (
        'duplicate implementation style example: style-example.adapter.provider-membrane',
    )
