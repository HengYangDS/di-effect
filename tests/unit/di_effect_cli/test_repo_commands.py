"""Tests for public repo workflow commands on the unified di-effect CLI."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from typer.testing import CliRunner

import di_effect_cli.doctor.runtime.app as doctor_app
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output

# ============================================================================
# Test Data
# ============================================================================

runner = CliRunner()

# ============================================================================
# Tests
# ============================================================================


def test_build_app_registers_repo_group() -> None:
    app = doctor_app.build_app()

    result = invoke_with_stable_terminal(runner, app, ['--help'])

    assert result.exit_code == 0
    assert 'repo' in result.output


def test_workspace_mcp_smoke_public_command_preserves_ensure_venv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import di_effect_tooling.mcp.runtime.operations.smoke_command as smoke_command

    captured = {}

    def _fake_run(args: object) -> int:
        captured.update(vars(args))
        return 0

    monkeypatch.setattr(smoke_command, '_run_mcp_smoke', _fake_run)
    app = doctor_app.build_app()

    result = runner.invoke(
        app,
        [
            'workspace',
            'mcp',
            'smoke',
            '--mcp-config',
            '.ai/mcp/mcp.json',
            '--ensure-venv',
            '--servers',
            'openspec',
        ],
    )

    assert result.exit_code == 0, result.output
    assert captured['mcp_config'] == '.ai/mcp/mcp.json'
    assert captured['ensure_venv_flag'] is True
    assert captured['servers'] == ['openspec']


@pytest.mark.parametrize(
    ('argv', 'expected_tokens'),
    [
        (
            ['repo', 'branch', 'audit-forbidden-remote', '--help'],
            (
                'Audit local remote-tracking refs for published task/* and integration/* residue.',
                '--output-json-path',
            ),
        ),
        (
            ['repo', 'branch', 'commit-messages', '--help'],
            (
                'Validate commit subjects against Conventional Commit rules.',
                '--range',
            ),
        ),
        (
            ['repo', 'branch', 'fast-forward', '--help'],
            (
                'Run the fast-forward synchronization CLI.',
                '--source',
            ),
        ),
        (
            ['repo', 'task-branch', 'export-submit', '--help'],
            (
                'Replay one task branch locally and export one tracked submit branch.',
                '--submit-branch',
            ),
        ),
        (
            ['repo', 'branch', 'promotion-policy', '--help'],
            (
                'Validate the canonical branch promotion path.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'branch', 'gitlab-governance', '--help'],
            (
                'Validate the tracked GitLab branch governance contract.',
                '--project-json',
            ),
        ),
        (
            ['repo', 'task-branch', 'closeout', '--help'],
            (
                'Close out one task branch.',
                '--archive-root',
            ),
        ),
        (
            ['repo', 'task-branch', 'audit-closeout', '--help'],
            (
                'Run the local task-closeout audit.',
                '--strict',
            ),
        ),
        (
            ['repo', 'task-branch', 'probe-replay', '--help'],
            (
                'Probe one task branch replay without mutating refs or worktrees.',
                '--expected-primary-branch',
            ),
        ),
        (
            ['repo', 'task-branch', 'promote-preserved-worktree', '--help'],
            (
                'Promote one preserved task worktree back into productive task work.',
                '--branch',
            ),
        ),
        (
            ['repo', 'task-branch', 'reconcile-executions', '--help'],
            (
                'Reconcile one or more task-execution projections.',
                'TASK_BRANCH...',
            ),
        ),
        (
            ['repo', 'cleanup', 'worktree-residue', '--help'],
            (
                'Inspect or clean conservative local worktree residue.',
                '--apply',
            ),
        ),
        (
            ['repo', 'task-branch', 'preservation-gc', '--help'],
            (
                'Inspect or clean duplicate task-branch preservation entries.',
                '--apply',
            ),
        ),
        (
            ['repo', 'task-branch', 'design-prep-ledger', '--help'],
            (
                'Build a read-only design-prep extraction ledger.',
                '--design-prep-root',
            ),
        ),
        (
            ['repo', 'task-branch', 'design-prep-terminal', '--help'],
            (
                'Build a read-only design-prep terminal account.',
                '--resolution-policy-path',
            ),
        ),
        (
            ['repo', 'task-branch', 'design-prep-resolutions', '--help'],
            (
                'Build a read-only design-prep resolution ledger.',
                '--policy-path',
            ),
        ),
        (
            ['repo', 'task-branch', 'design-prep-slices', '--help'],
            (
                'Build a bounded design-prep terminal slice queue.',
                '--resolution-policy-path',
            ),
        ),
        (
            ['repo', 'task-branch', 'design-prep-triage', '--help'],
            (
                'Build a read-only design-prep semantic triage report.',
                '--max-paths-per-bucket',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-init', '--help'],
            (
                'Initialize one experiment lane.',
                '--success-criterion',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-create-candidate', '--help'],
            (
                'Create one experiment candidate task worktree.',
                'CANDIDATE',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-create-matrix', '--help'],
            (
                'Create experiment candidates from a design matrix.',
                '--axis',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-status', '--help'],
            (
                'Build a read-only experiment-lane status report.',
                '--experiment-slug',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-compare', '--help'],
            (
                'Build a read-only experiment-lane comparison matrix.',
                '--winner-candidate',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-audit', '--help'],
            (
                'Audit one experiment lane for closeout readiness.',
                '--strict',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-absorb-winner', '--help'],
            (
                'Absorb one selected experiment candidate.',
                'WINNER_CANDIDATE',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-dispose-candidate', '--help'],
            (
                'Dispose one non-winning experiment candidate.',
                '--evidence-ref',
            ),
        ),
        (
            ['repo', 'task-branch', 'experiment-retrospective', '--help'],
            (
                'Write one experiment retrospective.',
                '--decision-summary',
            ),
        ),
        (
            ['repo', 'task-worktree', 'create', '--help'],
            (
                'Create one task worktree.',
                '--ide-apply',
            ),
        ),
        (
            ['repo', 'task-worktree', 'handoff-primary', '--help'],
            (
                'Hand off dirty primary-worktree scope.',
                '--drop-source',
            ),
        ),
        (
            ['repo', 'task-worktree', 'handoff', '--help'],
            (
                'Hand off dirty task-worktree scope.',
                '--retire-source',
            ),
        ),
        (
            ['repo', 'task-worktree', 'retire', '--help'],
            (
                'Retire one task worktree.',
                '--archive-root',
            ),
        ),
        (
            ['repo', 'task-worktree', 'retire-landed', '--help'],
            (
                'Retire one or more landed task worktrees.',
                'TASK_BRANCH...',
            ),
        ),
        (
            ['repo', 'workspace', 'recover-ide-shelf', '--help'],
            (
                'Recover one hidden `.idea/shelf` tree.',
                '--drop-source',
            ),
        ),
        (
            ['repo', 'workspace', 'clean-branches', '--help'],
            (
                'Clean merged local branch residue from the current repository.',
                '--dry-run',
            ),
        ),
        (
            ['repo', 'workspace', 'setup-git', '--help'],
            (
                'Apply tracked git setup defaults for the current repo.',
                '--global-prune',
            ),
        ),
        (
            ['repo', 'governance', 'external-run', '--help'],
            (
                'Run external project governance observe/advise runtime.',
                '--profile',
            ),
        ),
        (
            ['repo', 'governance', 'external-template', '--help'],
            (
                'Render a starter external governance profile JSON payload.',
                '--profile-id',
            ),
        ),
        (
            ['repo', 'transition', 'packs', '--help'],
            (
                'List current governance and capability transition packs.',
                '--rail',
            ),
        ),
        (
            ['repo', 'transition', 'readiness', '--help'],
            (
                'Report current dual-rail transition runtime readiness without executing it.',
                '--rail',
            ),
        ),
        (
            ['repo', 'autonomy', 'promotion-readiness', '--help'],
            (
                'Emit fail-closed strict-promotion readiness before task closeout or push.',
                '--run-checks',
            ),
        ),
        (
            ['repo', 'transition', 'explain-profile', '--help'],
            (
                'Explain a governance or capability transition profile without running it.',
                '--profile',
            ),
        ),
        (
            ['repo', 'transition', 'profile-template', '--help'],
            (
                'Render a shared transition profile template from a current pack.',
                '--pack',
            ),
        ),
        (
            ['repo', 'transition', 'profile-check', '--help'],
            (
                'Check a transition profile without running it.',
                '--profile',
            ),
        ),
        (
            ['repo', 'transition', 'plan', '--help'],
            (
                'Build a provider-neutral transition plan without running it.',
                '--profile',
            ),
        ),
        (
            ['repo', 'transition', 'run', '--help'],
            (
                'Run a controlled transition transaction; apply requires explicit local filesystem',
                '--profile',
            ),
        ),
        (
            ['repo', 'transition', 'workcell', '--help'],
            (
                'Emit the compact transition workcell for agent and human handoff.',
                '--profile',
            ),
        ),
        (
            ['repo', 'transition', 'mutation-preflight', '--help'],
            (
                'Report fail-closed mutation readiness for one transition profile.',
                '--allow-blocked',
            ),
        ),
        (
            ['repo', 'changed-scope', 'materialize-governance-facts', '--help'],
            (
                '--path',
                '--working-tree-scope',
                '--output',
            ),
        ),
        (
            ['repo', 'changed-scope', 'paths', '--help'],
            (
                'Print bound changed-scope paths.',
                '--match-regex',
                '--require-bound',
            ),
        ),
        (
            ['repo', 'check', 'cli', 'config', '--help'],
            (
                'Check CLI config option wiring.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'dependencies', 'consistency', '--help'],
            (
                'Check dependency version consistency across tracked package metadata.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'dependencies', 'floor', '--help'],
            (
                'Check dependency floor coverage for tracked requirements files.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'dependencies', 'lock-markers', '--help'],
            (
                'Ensure platform-specific packages in lock files include platform markers.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'dependencies', 'optional-extras', '--help'],
            (
                'Validate optional dependency groups for SSOT/MECE.',
                '--root',
            ),
        ),
        (
            ['repo', 'check', 'dependencies', 'optional-usage', '--help'],
            (
                'Check optional() usage matches optional-dependencies.',
                '--verbose',
            ),
        ),
        (
            ['repo', 'check', 'artifacts', 'defaults', '--help'],
            (
                'Enforce shared artifact-path defaults',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'artifacts', 'noncanonical', '--help'],
            (
                'Fail when repository docs mention noncanonical artifact paths.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'paths', 'glob-selectors', '--help'],
            (
                'Enforce shared repo-relative path-glob selector runtime usage',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'paths', 'resolution-wrappers', '--help'],
            (
                'Validate path-resolution wrappers against canonical resolver helpers.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'policy', 'entrypoint-bootstrap', '--help'],
            (
                'Reject governed noncanonical direct-run entrypoints',
                '--log-json',
            ),
        ),
        (
            ['repo', 'check', 'policy', 'tool-shells', '--help'],
            (
                'Validate package-owned tool-shell surface classification.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'workflow', 'examples', '--help'],
            (
                'Run the repository examples sweep.',
                '--evidence-tag',
            ),
        ),
        (
            ['repo', 'workflow', 'data-platform', 'examples', '--help'],
            (
                'Run the data-platform examples workflow.',
                '--include-e2e',
            ),
        ),
        (
            ['repo', 'workflow', 'data-platform', 'golden-path', '--help'],
            (
                'Run the data-platform golden-path workflow.',
                '--run-id',
            ),
        ),
        (
            ['repo', 'architecture', 'terminal-capsule', '--help'],
            (
                'Write the bounded terminal architecture agent capsule.',
                '--check',
            ),
        ),
        (
            ['repo', 'check', 'governance', 'terminal-contract', '--help'],
            (
                'Validate the terminal architecture contract and bounded agent capsule.',
                '--log-json',
            ),
        ),
        (
            ['repo', 'workflow', 'agentic', '--help'],
            (
                'Run the agentic workflow automation lane.',
                '--profile',
            ),
        ),
        (
            ['repo', 'check', 'governance', 'work-tracking-convergence', '--help'],
            (
                'Block historical second-authority residue',
                'non-canonical MCP profile names',
            ),
        ),
    ],
)
def test_repo_command_help_delegates_to_package_cli(argv: object, expected_tokens: object) -> None:
    app = doctor_app.build_app()

    result = invoke_with_stable_terminal(runner, app, argv)

    assert result.exit_code == 0
    output = unwrapped_plain_output(result.output)
    for token in expected_tokens:
        assert token in output
