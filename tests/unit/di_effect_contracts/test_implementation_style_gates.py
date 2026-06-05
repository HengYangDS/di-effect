"""Tests for implementation style gate contract records."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.style.audits import STYLE_SURFACE_CLI
from di_effect_contracts.repo.style.gates import IMPLEMENTATION_STYLE_GATE_SCHEMA_VERSION
from di_effect_contracts.repo.style.gates import STYLE_GATE_MODE_POLICY
from di_effect_contracts.repo.style.gates import STYLE_GATE_SUPPORT_CLAIM
from di_effect_contracts.repo.style.gates import build_implementation_style_gate
from di_effect_contracts.repo.style.gates import validate_implementation_style_gate
from di_effect_contracts.repo.style.gates import validate_implementation_style_gates

# ============================================================================
# Tests
# ============================================================================


def test_implementation_style_gate_projects_schema_and_normalized_fields() -> None:
    gate = build_implementation_style_gate(
        gate_id=' style-gate.cli.parser-shell-semantics ',
        rail=' System ',
        surface_kind=' CLI ',
        gate_mode=' Policy ',
        owner_package='di-effect-cli',
        owner_ref='di_effect_cli.command_plane',
        example_refs=[' style-example.cli.declaration-shell '],
        allowed_edge_refs=[' argument parsing '],
        forbidden_pattern_refs=[' parser callback owns domain semantics '],
        enforcement_refs=[' di-effect repo check cli framework '],
        proof_tool_refs=[' help-contract tests '],
        negative_fixture_refs=[' tests/unit/cli_negative.py '],
        deletion_test=' CLI framework can change behind the gate. ',
        support_claim=' Target-Policy-Gate-Only ',
    )

    assert validate_implementation_style_gate(gate) == ()
    assert gate.to_dict() == {
        'schema_version': IMPLEMENTATION_STYLE_GATE_SCHEMA_VERSION,
        'gate_id': 'style-gate.cli.parser-shell-semantics',
        'rail': 'system',
        'surface_kind': 'cli',
        'gate_mode': STYLE_GATE_MODE_POLICY,
        'owner_package': 'di-effect-cli',
        'owner_ref': 'di_effect_cli.command_plane',
        'example_refs': ['style-example.cli.declaration-shell'],
        'allowed_edge_refs': ['argument parsing'],
        'forbidden_pattern_refs': ['parser callback owns domain semantics'],
        'enforcement_refs': ['di-effect repo check cli framework'],
        'proof_tool_refs': ['help-contract tests'],
        'negative_fixture_refs': ['tests/unit/cli_negative.py'],
        'deletion_test': 'CLI framework can change behind the gate.',
        'support_claim': STYLE_GATE_SUPPORT_CLAIM,
    }


def test_implementation_style_gate_validation_rejects_empty_and_unsupported_fields() -> None:
    gate = build_implementation_style_gate(
        gate_id='style-gate.bad',
        rail='vendor',
        surface_kind='notebook',
        gate_mode='runtime',
        owner_package='',
        owner_ref='',
        deletion_test='',
        support_claim='current-support',
    )

    assert validate_implementation_style_gate(gate) == (
        'style-gate.bad missing owner_package',
        'style-gate.bad missing owner_ref',
        'style-gate.bad missing deletion_test',
        'style-gate.bad missing example_refs',
        'style-gate.bad missing allowed_edge_refs',
        'style-gate.bad missing forbidden_pattern_refs',
        'style-gate.bad missing enforcement_refs',
        'style-gate.bad missing proof_tool_refs',
        'style-gate.bad missing negative_fixture_refs',
        'style-gate.bad uses unsupported rail: vendor',
        'style-gate.bad uses unsupported surface kind: notebook',
        'style-gate.bad uses unsupported gate mode: runtime',
        'style-gate.bad support claim must be target-policy-gate-only',
    )


def test_implementation_style_gates_validation_reports_missing_surfaces_and_ids() -> None:
    gate = build_implementation_style_gate(
        gate_id='style-gate.cli.parser-shell-semantics',
        rail='system',
        surface_kind=STYLE_SURFACE_CLI,
        gate_mode=STYLE_GATE_MODE_POLICY,
        owner_package='di-effect-cli',
        owner_ref='di_effect_cli.command_plane',
        example_refs=('style-example.cli.declaration-shell',),
        allowed_edge_refs=('argument parsing',),
        forbidden_pattern_refs=('parser callback owns domain semantics',),
        enforcement_refs=('di-effect repo check cli framework',),
        proof_tool_refs=('help-contract tests',),
        negative_fixture_refs=('tests/unit/cli_negative.py',),
        deletion_test='CLI framework can change behind the gate.',
    )

    assert validate_implementation_style_gates(
        (gate,),
        required_gate_ids=(
            'style-gate.cli.parser-shell-semantics',
            'style-gate.adapter.provider-membrane-semantics',
        ),
        required_surface_kinds=('cli', 'adapter'),
        missing_label='terminal implementation style gates',
    ) == (
        'missing terminal implementation style gates: '
        'style-gate.adapter.provider-membrane-semantics',
        'terminal implementation style gates must include the adapter surface',
    )


def test_implementation_style_gates_validation_reports_duplicate_ids() -> None:
    gate = build_implementation_style_gate(
        gate_id='style-gate.adapter.provider-membrane-semantics',
        rail='shared',
        surface_kind='adapter',
        gate_mode='policy',
        owner_package='di-effect-adapters',
        owner_ref='di_effect_adapters',
        example_refs=('style-example.adapter.provider-membrane',),
        allowed_edge_refs=('SDK payload mapping',),
        forbidden_pattern_refs=('provider object crosses neutral port',),
        enforcement_refs=('di-effect repo check boundaries execution',),
        proof_tool_refs=('provider boundary tests',),
        negative_fixture_refs=('openspec/specs/provider-boundaries/spec.md',),
        deletion_test='SDK adapter can change behind the neutral port.',
    )

    assert validate_implementation_style_gates((gate, gate)) == (
        'duplicate implementation style gate: style-gate.adapter.provider-membrane-semantics',
    )
