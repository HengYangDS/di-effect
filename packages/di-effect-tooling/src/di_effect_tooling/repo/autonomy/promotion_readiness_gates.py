"""Promotion-readiness gate graph.

Responsibility: declare the strict-promotion generated-artifact and local proof gate commands.
Usage: consumed by promotion-readiness payload construction and focused tests.
Boundary: command metadata only; no command execution, filesystem mutation, branch mutation, or
OpenSpec mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import NamedTuple
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Public API
# ============================================================================


class ArtifactGraphEntry(NamedTuple):
    """Machine-readable generated-artifact readiness edge."""

    artifact_id: str
    phase: str
    source_refs: Tuple[str, ...]
    artifact_refs: Tuple[str, ...]
    generator_command: str
    check_command: str
    strict_push_risk: str


class CheckCommand(NamedTuple):
    """One read-only command gate for promotion readiness."""

    gate_id: str
    command: Tuple[str, ...]
    remediation_command: str
    description: str
    failure_class: str


def artifact_graph_entries() -> Tuple[ArtifactGraphEntry, ...]:
    """Return the strict-push generated-artifact graph used by readiness checks."""
    return (
        ArtifactGraphEntry(
            artifact_id='docos-control',
            phase='post-archive-artifact-sync',
            source_refs=(
                'docs/_meta/registry.toml',
                'docs/_meta/collections.toml',
                'openspec/changes/archive',
                'rules',
                'skills',
            ),
            artifact_refs=('docs/_meta/catalog.json', 'docs/_meta/agent_manifest.json'),
            generator_command=build_command_plane_tool_text('docs.artifacts.control'),
            check_command=build_command_plane_tool_text('docs.artifacts.control', '--check'),
            strict_push_risk='catalog or agent manifest drift after OpenSpec archive or closeout',
        ),
        ArtifactGraphEntry(
            artifact_id='runbook-inventory',
            phase='post-command-surface-change',
            source_refs=(
                'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry',
                'packages/di-effect-tooling/src',
            ),
            artifact_refs=('docs/guides/reference/runbook-registry.md',),
            generator_command=build_command_plane_tool_text('docs.inventory.sync'),
            check_command=build_command_plane_tool_text('docs.inventory.check'),
            strict_push_risk='runbook CLI inventory drift after command registration changes',
        ),
        ArtifactGraphEntry(
            artifact_id='hosted-ci-templates',
            phase='pre-publication-template-sync',
            source_refs=(
                '.config/ci/github-actions.yml.template',
                '.config/ci/gitlab-ci.yml.template',
            ),
            artifact_refs=('.github/workflows/ci.yml', '.gitlab-ci.yml'),
            generator_command=build_command_plane_tool_text(
                'ci.templates.sync',
                '--target',
                'github,gitlab',
                '--force',
            ),
            check_command=build_command_plane_tool_text(
                'ci.templates.sync',
                '--target',
                'github,gitlab',
                '--check',
                '--require-present',
            ),
            strict_push_risk='hosted CI projection drift at strict pre-push integration stage',
        ),
        ArtifactGraphEntry(
            artifact_id='cli-completions',
            phase='post-command-surface-change',
            source_refs=(
                'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry',
                'packages/di-effect-tooling/src',
            ),
            artifact_refs=('var/artifacts/completions',),
            generator_command=build_command_plane_tool_text('repo.workspace.completions'),
            check_command=build_command_plane_tool_text('repo.workspace.completions', '--check'),
            strict_push_risk='tracked completion drift after public command changes',
        ),
        ArtifactGraphEntry(
            artifact_id='repo-ontology',
            phase='post-governance-surface-change',
            source_refs=('.config/tooling/repo/meta', 'docs', 'openspec', 'packages'),
            artifact_refs=('docs/_generated/repo_ontology_summary.md',),
            generator_command=build_command_plane_tool_text('repo.ontology.generate'),
            check_command=build_command_plane_tool_text('repo.ontology.generate', '--check'),
            strict_push_risk='compiled RepoOS ontology drift after governance surface edits',
        ),
        ArtifactGraphEntry(
            artifact_id='quality-tool-inventory',
            phase='post-command-or-policy-change',
            source_refs=('.config/tooling/repo/lint_gates.toml', 'packages', 'docs'),
            artifact_refs=(
                'docs/_generated/quality_tooling_inventory.md',
                'var/artifacts/repo/quality_tooling_inventory.json',
            ),
            generator_command=build_command_plane_tool_text('repo.quality-inventory.generate'),
            check_command=build_command_plane_tool_text('repo.quality-inventory.check'),
            strict_push_risk='quality-tool inventory drift after gate or command changes',
        ),
        ArtifactGraphEntry(
            artifact_id='openspec-archive-layout',
            phase='post-openspec-archive',
            source_refs=('openspec/changes/archive',),
            artifact_refs=('openspec/changes/archive',),
            generator_command=build_command_plane_tool_text('repo.openspec.official', 'archive'),
            check_command=build_command_plane_tool_text('repo.openspec.archive-layout', '--check'),
            strict_push_risk='archived OpenSpec layout drift after official archive',
        ),
    )


def check_commands(
    graph: Sequence[ArtifactGraphEntry],
    *,
    markdown_targets: Sequence[str] = (),
) -> Tuple[CheckCommand, ...]:
    """Return read-only command gates for one promotion-readiness graph."""
    artifact_commands = tuple(
        CheckCommand(
            gate_id=entry.artifact_id,
            command=repo_local_command_from_text(entry.check_command),
            remediation_command=entry.generator_command,
            description=entry.strict_push_risk,
            failure_class=_artifact_failure_class(entry),
        )
        for entry in graph
    )
    markdown_commands = (
        (
            CheckCommand(
                gate_id='strict-mdformat',
                command=repo_local_command_from_text(
                    build_command_plane_tool_text(
                        'docs.check.quality',
                        'markdown-format',
                        '--cache',
                        *markdown_targets,
                    )
                ),
                remediation_command=build_command_plane_tool_text(
                    'docs.format.markdown',
                    '--include-ssot',
                    *markdown_targets,
                ),
                description='strict push rejects Markdown formatting drift in changed files',
                failure_class='markdown-format',
            ),
        )
        if markdown_targets
        else ()
    )
    return (
        *artifact_commands,
        CheckCommand(
            gate_id='openspec-official-list',
            command=repo_local_command_from_text(
                build_command_plane_tool_text('repo.openspec.official', 'list')
            ),
            remediation_command=build_command_plane_tool_text('repo.openspec.official', 'archive'),
            description='active OpenSpec changes must be archived before publication',
            failure_class='openspec-lifecycle',
        ),
        CheckCommand(
            gate_id='openspec-live-spec-diff',
            command=repo_local_command_from_text(
                build_command_plane_tool_text('repo.openspec.check.live-spec-diff')
            ),
            remediation_command=(
                'restore accidentally removed scenarios or add explicit OpenSpec REMOVED/RENAMED '
                'delta'
            ),
            description='strict push rejects accidental live spec scenario deletion after archive',
            failure_class='openspec-lifecycle',
        ),
        *markdown_commands,
        CheckCommand(
            gate_id='module-dependency-contracts',
            command=repo_local_command_from_text(
                build_command_plane_tool_text(
                    'repo.check.dependencies.module-contracts',
                    '--changed-only',
                )
            ),
            remediation_command=build_command_plane_tool_text(
                'repo.check.dependencies.module-contracts'
            ),
            description='strict push rejects module dependency contract violations',
            failure_class='dependency-contract',
        ),
        CheckCommand(
            gate_id='git-diff-check',
            command=('git', 'diff', '--check'),
            remediation_command='fix whitespace errors in the changed diff',
            description='strict push rejects whitespace errors',
            failure_class='whitespace',
        ),
        CheckCommand(
            gate_id='strict-quality-audits',
            command=repo_local_command_from_text(
                build_command_plane_tool_text(
                    'repo.check.quality.strict-audits',
                    '--cache',
                )
            ),
            remediation_command=build_command_plane_tool_text(
                'repo.check.quality.strict-audits',
                '--no-cache',
                '--continue-on-failure',
            ),
            description='strict push rejects full-profile Ruff, Markdown, mdformat, or Vale drift',
            failure_class='strict-quality-profile',
        ),
        CheckCommand(
            gate_id='policy-full',
            command=repo_local_command_from_text(
                build_command_plane_tool_text('policy.run', '--mode', 'full')
            ),
            remediation_command=build_command_plane_tool_text('policy.run', '--mode', 'full'),
            description='strict push rejects full policy failures before remote publication',
            failure_class='full-policy-profile',
        ),
        CheckCommand(
            gate_id='changed-tests',
            command=repo_local_command(build_required_command_plane_tool_command('test.changed')),
            remediation_command=build_command_plane_tool_text('test.changed'),
            description='strict push runs changed tests after policy gates',
            failure_class='changed-tests',
        ),
    )


def repo_local_command_from_text(value: str) -> Tuple[str, ...]:
    """Return one repo-local command tuple from command-plane display text."""
    return repo_local_command(tuple(value.split()))


def repo_local_command(command: Sequence[str]) -> Tuple[str, ...]:
    """Route command-plane invocations through the local checkout entry surface."""
    row = tuple(command)
    if row and row[0] == 'di-effect':
        return ('./di-effect', *row[1:])
    return row


# ============================================================================
# Private Helpers
# ============================================================================


def _artifact_failure_class(entry: ArtifactGraphEntry) -> str:
    if entry.artifact_id.startswith('openspec-'):
        return 'openspec-lifecycle'
    return 'generated-artifact'
