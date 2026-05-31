"""Tests for autonomous convergence directive governance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.autonomous_convergence import (
    build_required_autonomous_convergence_protocol,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.autonomous_convergence import (
    collect_autonomous_convergence_protocol_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.autonomous_convergence import (
    required_autonomous_convergence_rules_projection,
)

# ============================================================================
# Test Data
# ============================================================================

_DIRECTIVE_PATH = Path('docs/_meta/agent_directives/command_plane_convergence.json')
_DIRECTIVE_ID = 'repo.command_plane_convergence'

# ============================================================================
# Tests
# ============================================================================


def test_collect_autonomous_convergence_protocol_issues_flags_missing_protocol() -> None:
    """Missing active command-plane protocol is governance debt."""
    assert collect_autonomous_convergence_protocol_issues(
        _DIRECTIVE_PATH,
        directive_id=_DIRECTIVE_ID,
        protocol=None,
    ) == [
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'missing runtime_projection.autonomous_convergence_protocol'
        )
    ]


def test_collect_autonomous_convergence_protocol_issues_accepts_required_projection() -> None:
    """The shared required protocol and rules projection are the passing contract."""
    assert (
        collect_autonomous_convergence_protocol_issues(
            _DIRECTIVE_PATH,
            directive_id=_DIRECTIVE_ID,
            protocol=build_required_autonomous_convergence_protocol(),
            rules_text=required_autonomous_convergence_rules_projection(),
        )
        == []
    )


def test_collect_autonomous_convergence_protocol_issues_flags_incomplete_protocol() -> None:
    """The contract is invariant-based rather than tied to fixed phase names."""
    protocol = build_required_autonomous_convergence_protocol()
    protocol.update(
        {
            'mode': 'fixed-stage-loop',
            'state_inputs': ['strict convergence-volume output'],
            'priority_rules': ['derive next batch from current proof failure'],
            'rewrite_rules': ['collapse repeated protocol families'],
            'continue_when': ['strict gates are failing'],
            'ask_user_only_when': ['acceptance would overwrite peer or user work'],
            'hardening_required': ['convergence-shape strict counter or owner boundary'],
            'recursion_rules': ['after each proof run, read residuals'],
            'iteration_report_required': False,
        }
    )

    assert collect_autonomous_convergence_protocol_issues(
        _DIRECTIVE_PATH,
        directive_id=_DIRECTIVE_ID,
        protocol=protocol,
        rules_text=required_autonomous_convergence_rules_projection(),
    ) == [
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.mode must be '
            'residual-driven-fixpoint'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.iteration_report_required '
            'must be true'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.state_inputs missing '
            'convergence-shape, largest positive semantic owners, repeated protocol families, '
            'existing semantic owner'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.priority_rules missing '
            'largest repeatable protocol family, nonsemantic wrappers, existing semantic owner, '
            'new owner only for a stable'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.rewrite_rules missing '
            'keep callsites declarative, compress tests, delete stale, invariant'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.continue_when missing '
            'repeatable protocol family, owner net-line budget, same-family callsites, '
            'tests duplicate'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.ask_user_only_when missing '
            'mutually exclusive, insufficient evidence, security'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.hardening_required missing '
            'agent-directives, fixed phase-name'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.recursion_rules missing '
            'next candidate, same-family, stop predicate'
        ),
    ]


def test_collect_autonomous_convergence_protocol_issues_requires_canonical_proof() -> None:
    """The generic protocol still uses the directive-owned closure proof."""
    protocol = build_required_autonomous_convergence_protocol()
    protocol['proof_profile'] = 'local-wrapper'
    protocol['proof_command'] = 'python -m local_wrapper'

    assert collect_autonomous_convergence_protocol_issues(
        _DIRECTIVE_PATH,
        directive_id=_DIRECTIVE_ID,
        protocol=protocol,
        rules_text=required_autonomous_convergence_rules_projection(),
    ) == [
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.proof_profile must be '
            'kernel-convergence-closure'
        ),
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'runtime_projection.autonomous_convergence_protocol.proof_command must be '
            'di-effect policy run --profile kernel-convergence-closure'
        ),
    ]


def test_collect_autonomous_convergence_protocol_issues_ignores_other_directives() -> None:
    """The command-plane convergence contract does not leak to unrelated directives."""
    assert (
        collect_autonomous_convergence_protocol_issues(
            _DIRECTIVE_PATH,
            directive_id='repo.other',
            protocol=None,
        )
        == []
    )


def test_collect_autonomous_convergence_protocol_issues_flags_missing_rules_projection() -> None:
    """The human rules projection must stay coupled to the machine protocol."""
    assert collect_autonomous_convergence_protocol_issues(
        _DIRECTIVE_PATH,
        directive_id=_DIRECTIVE_ID,
        protocol=build_required_autonomous_convergence_protocol(),
        rules_text='',
    ) == [
        (
            'docs/_meta/agent_directives/command_plane_convergence.json: '
            'rules/agents/directives/active.md is missing autonomous convergence projection'
        )
    ]
