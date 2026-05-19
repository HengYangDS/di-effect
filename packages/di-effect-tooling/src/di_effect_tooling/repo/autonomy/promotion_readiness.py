"""Promotion-readiness projection for strict publication.

Responsibility: front-load strict-push blockers into a bounded read-only readiness payload.
Usage: invoke through ``di-effect repo autonomy promotion-readiness`` before task closeout or
publication.
Boundary: read-only projection plus optional read-only check command execution; no artifact writes,
branch mutation, OpenSpec mutation, provider execution, or environment bootstrap.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import List
from typing import Mapping
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.autonomy.coordination_status import build_autonomy_coordination_status
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root

# ============================================================================
# Types and Constants
# ============================================================================

PROMOTION_READINESS_SCHEMA_VERSION = 'di-effect.autonomy-promotion-readiness.v1'
_DEFAULT_COMMAND_NAME = build_command_plane_tool_text('repo.autonomy.promotion-readiness')
_DEFAULT_MAX_OUTPUT_LINES = 3
_PUBLICATION_STAGE = 'publication'
_TASK_CLOSEOUT_STAGE = 'task-closeout'
_STAGES = (_PUBLICATION_STAGE, _TASK_CLOSEOUT_STAGE)
_GIT_STATUS_MIN_PATH_LINE_LENGTH = 4
_GIT_STATUS_PATH_OFFSET = 3
CommandRunner = Callable[[Sequence[str], Path], object]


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


# ============================================================================
# Public API
# ============================================================================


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
            artifact_refs=('var/artifacts/cli/completions',),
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


def build_promotion_readiness_payload(
    *,
    root: Optional[Path] = None,
    stage: str = _PUBLICATION_STAGE,
    run_checks: bool = False,
    max_output_lines: int = _DEFAULT_MAX_OUTPUT_LINES,
    generated_at: str = '',
    command_runner: Optional[CommandRunner] = None,
) -> Mapping[str, object]:
    """Return one fail-closed promotion-readiness payload."""
    effective_root = root or repo_root()
    primary_root = resolve_primary_checkout_root(effective_root)
    normalized_stage = _normalize_stage(stage)
    promotion_root = _promotion_root(
        effective_root=effective_root,
        primary_root=primary_root,
        stage=normalized_stage,
    )
    coordination = build_autonomy_coordination_status(root=primary_root)
    host_env = _host_env_ref(primary_root)
    workspace = _workspace_ref(promotion_root)
    graph = artifact_graph_entries()
    changed_markdown_targets = _changed_markdown_targets(promotion_root)
    should_run_gates = bool(run_checks and host_env.get('ready'))
    gate_results = _gate_results(
        promotion_root,
        graph=graph,
        markdown_targets=changed_markdown_targets,
        run_checks=should_run_gates,
        skipped_reason='' if should_run_gates else _skip_reason(run_checks, host_env=host_env),
        max_output_lines=max_output_lines,
        command_runner=command_runner,
    )
    blockers = _blockers(
        stage=normalized_stage,
        run_checks=run_checks,
        coordination=coordination,
        host_env=host_env,
        workspace=workspace,
        gate_results=gate_results,
    )
    promotion_ready = not blockers
    return {
        'schema_version': PROMOTION_READINESS_SCHEMA_VERSION,
        'scope': 'strict-promotion-readiness',
        'generated_at': generated_at or utc_now_iso(),
        'root': effective_root.resolve().as_posix(),
        'primary_root': primary_root.resolve().as_posix(),
        'promotion_root': promotion_root.resolve().as_posix(),
        'stage': normalized_stage,
        'status': 'ready' if promotion_ready else 'blocked',
        'promotion_ready': promotion_ready,
        'host_env': host_env,
        'workspace': workspace,
        'coordination': _coordination_ref(coordination),
        'artifact_graph': [_artifact_graph_row(entry) for entry in graph],
        'changed_markdown_targets': list(changed_markdown_targets),
        'gate_results': gate_results,
        'blocking_gates': blockers,
        'required_actions': _required_actions(
            run_checks=run_checks,
            blockers=blockers,
            gate_results=gate_results,
        ),
        'evidence_refs': _evidence_refs(gate_results),
        'deep_context_refs': {
            'strict_readiness_command': build_command_plane_tool_text(
                'repo.autonomy.promotion-readiness',
                '--stage',
                normalized_stage,
                '--run-checks',
                '--strict',
            ),
            'execution_capsule_command': build_command_plane_tool_text(
                'repo.autonomy.execution-capsule',
                '--output',
                'json',
            ),
            'coordination_status_command': build_command_plane_tool_text(
                'repo.autonomy.coordination-status',
                '--output',
                'json',
            ),
        },
        'policy': {
            'read_only': True,
            'writes_artifacts': False,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'executes_providers': False,
            'executes_mutations': False,
            'runs_read_only_checks': bool(run_checks),
            'fail_closed_without_checks': True,
        },
    }


def promotion_readiness_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable promotion-readiness summary lines."""
    host_env = _mapping(payload.get('host_env'))
    workspace = _mapping(payload.get('workspace'))
    coordination = _mapping(payload.get('coordination'))
    gate_results = _sequence(payload.get('gate_results'))
    blockers = _sequence(payload.get('blocking_gates'))
    failed = [
        _mapping(row).get('gate_id') or ''
        for row in gate_results
        if _mapping(row).get('status') == 'failed'
    ]
    return (
        'schema: {}'.format(payload.get('schema_version') or PROMOTION_READINESS_SCHEMA_VERSION),
        'scope: {}'.format(payload.get('scope') or 'strict-promotion-readiness'),
        'stage: {}'.format(payload.get('stage') or _PUBLICATION_STAGE),
        'status: {} ready={}'.format(
            payload.get('status') or 'blocked',
            str(bool(payload.get('promotion_ready'))).lower(),
        ),
        'host_env: ready={} command_ready={} requirements_synced={}'.format(
            str(bool(host_env.get('ready'))).lower(),
            str(bool(host_env.get('command_ready'))).lower(),
            str(bool(host_env.get('requirements_synced'))).lower(),
        ),
        'workspace: branch={} dirty={} upstream={}'.format(
            workspace.get('branch') or '-',
            str(bool(workspace.get('dirty'))).lower(),
            workspace.get('upstream') or '-',
        ),
        'coordination: attention={} active_openspec={}'.format(
            coordination.get('attention_state') or 'clear',
            coordination.get('active_openspec_change_count') or 0,
        ),
        'artifact_graph: entries={}'.format(len(_sequence(payload.get('artifact_graph')))),
        'gate_results: total={} failed={} skipped={}'.format(
            len(gate_results),
            len(failed),
            len([row for row in gate_results if _mapping(row).get('status') == 'skipped']),
        ),
        'blocking_gates: {}'.format(len(blockers)),
        'failed_gate_ids: {}'.format(','.join(str(item) for item in failed if item) or '-'),
        'next_action: {}'.format(
            (_sequence(payload.get('required_actions')) or ('promotion readiness satisfied',))[0]
        ),
    )


def main(
    args: Optional[Sequence[str]] = None,
    *,
    command_name: str = _DEFAULT_COMMAND_NAME,
) -> int:
    """Run the promotion-readiness command."""
    namespace = _parser(command_name).parse_args(list(args or ()))
    payload = build_promotion_readiness_payload(
        stage=namespace.stage,
        run_checks=namespace.run_checks,
        max_output_lines=namespace.max_output_lines,
    )
    if namespace.output == 'json':
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
        sys.stdout.write('\n')
    else:
        sys.stdout.write('\n'.join(promotion_readiness_summary_lines(payload)))
        sys.stdout.write('\n')
    if namespace.strict and not bool(payload.get('promotion_ready')):
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parser(command_name: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=command_name,
        description='Emit fail-closed strict-promotion readiness before task closeout or push.',
    )
    parser.add_argument(
        '--stage',
        default=_PUBLICATION_STAGE,
        choices=_STAGES,
        help='Readiness stage to evaluate.',
    )
    parser.add_argument(
        '--run-checks',
        action='store_true',
        help='Run read-only strict-push precursor checks.',
    )
    parser.add_argument(
        '--strict',
        action='store_true',
        help='Return non-zero when promotion readiness is blocked.',
    )
    parser.add_argument(
        '--max-output-lines',
        type=int,
        default=_DEFAULT_MAX_OUTPUT_LINES,
        help='Maximum command detail lines to retain per gate.',
    )
    parser.add_argument(
        '--output',
        default='summary',
        choices=('summary', 'json'),
        help='Output format.',
    )
    return parser


def _normalize_stage(value: str) -> str:
    token = str(value or '').strip()
    return token if token in _STAGES else _PUBLICATION_STAGE


def _promotion_root(*, effective_root: Path, primary_root: Path, stage: str) -> Path:
    if stage == _TASK_CLOSEOUT_STAGE:
        return effective_root
    return primary_root


def _host_env_ref(root: Path) -> Mapping[str, object]:
    try:
        result = run_command(
            _repo_local_command_from_text(build_command_plane_tool_text('env.doctor')),
            cwd=root,
            env=_command_env(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
        )
    except OSError as exc:
        return {
            'ready': False,
            'env_exists': False,
            'command_ready': False,
            'requirements_synced': False,
            'python_path': '',
            'sync_proof_path': '',
            'requirements_path': '',
            'issues': (str(exc),),
        }
    detail = command_detail(result)
    fields = _key_value_fields(detail)
    ready = bool(command_ok(result) and fields.get('status') == 'ready')
    issues = () if ready else tuple(_bounded_detail(detail, max_output_lines=3).splitlines())
    return {
        'ready': ready,
        'env_exists': bool(fields.get('python_path')),
        'command_ready': fields.get('command_status') == 'ready',
        'requirements_synced': fields.get('requirements_status') == 'ready',
        'python_path': fields.get('python_path') or '',
        'sync_proof_path': fields.get('requirements_proof') or '',
        'requirements_path': fields.get('requirements') or '',
        'issues': issues or (() if ready else ('env doctor failed',)),
    }


def _workspace_ref(root: Path) -> Mapping[str, object]:
    return {
        'branch': _git_text(root, ('git', 'branch', '--show-current')),
        'head': _git_text(root, ('git', 'rev-parse', '--short', 'HEAD')),
        'dirty': _git_dirty(root),
        'upstream': _git_text(
            root,
            ('git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'),
        ),
    }


def _coordination_ref(payload: Mapping[str, object]) -> Mapping[str, object]:
    attention = _mapping(payload.get('attention'))
    openspec = _mapping(payload.get('openspec'))
    worktrees = _mapping(payload.get('worktrees'))
    return {
        'attention_state': attention.get('state') or 'clear',
        'attention_reason': attention.get('reason') or '',
        'attention_next_action': attention.get('next_action') or '',
        'active_openspec_change_count': openspec.get('active_change_count') or 0,
        'dirty_peer_count': len(
            [
                row
                for row in _sequence(worktrees.get('rows'))
                if bool(_mapping(row).get('dirty'))
                and _mapping(row).get('role') not in ('primary-current', 'primary', 'design-prep')
            ]
        ),
    }


def _artifact_graph_row(entry: ArtifactGraphEntry) -> Mapping[str, object]:
    return {
        'artifact_id': entry.artifact_id,
        'phase': entry.phase,
        'source_refs': list(entry.source_refs),
        'artifact_refs': list(entry.artifact_refs),
        'generator_command': entry.generator_command,
        'check_command': entry.check_command,
        'strict_push_risk': entry.strict_push_risk,
    }


def _check_commands(
    graph: Sequence[ArtifactGraphEntry],
    *,
    markdown_targets: Sequence[str] = (),
) -> Tuple[CheckCommand, ...]:
    artifact_commands = tuple(
        CheckCommand(
            gate_id=entry.artifact_id,
            command=_repo_local_command_from_text(entry.check_command),
            remediation_command=entry.generator_command,
            description=entry.strict_push_risk,
        )
        for entry in graph
    )
    markdown_commands = (
        (
            CheckCommand(
                gate_id='strict-mdformat',
                command=_repo_local_command_from_text(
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
            ),
        )
        if markdown_targets
        else ()
    )
    return (
        *artifact_commands,
        CheckCommand(
            gate_id='openspec-official-list',
            command=_repo_local_command_from_text(
                build_command_plane_tool_text('repo.openspec.official', 'list')
            ),
            remediation_command=build_command_plane_tool_text('repo.openspec.official', 'archive'),
            description='active OpenSpec changes must be archived before publication',
        ),
        *markdown_commands,
        CheckCommand(
            gate_id='module-dependency-contracts',
            command=_repo_local_command_from_text(
                build_command_plane_tool_text(
                    'repo.check.dependencies.module-contracts',
                    '--changed-only',
                )
            ),
            remediation_command=build_command_plane_tool_text(
                'repo.check.dependencies.module-contracts'
            ),
            description='strict push rejects module dependency contract violations',
        ),
        CheckCommand(
            gate_id='git-diff-check',
            command=('git', 'diff', '--check'),
            remediation_command='fix whitespace errors in the changed diff',
            description='strict push rejects whitespace errors',
        ),
        CheckCommand(
            gate_id='changed-tests',
            command=_repo_local_command(build_required_command_plane_tool_command('test.changed')),
            remediation_command=build_command_plane_tool_text('test.changed'),
            description='strict push runs changed tests after policy gates',
        ),
    )


def _repo_local_command_from_text(value: str) -> Tuple[str, ...]:
    return _repo_local_command(tuple(value.split()))


def _repo_local_command(command: Sequence[str]) -> Tuple[str, ...]:
    row = tuple(command)
    if row and row[0] == 'di-effect':
        return ('./di-effect', *row[1:])
    return row


def _git_text(root: Path, command: Sequence[str]) -> str:
    try:
        result = run_command(
            command,
            cwd=root,
            env=_command_env(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
        )
    except OSError:
        return ''
    if not command_ok(result):
        return ''
    return command_stdout(result).strip()


def _git_lines(root: Path, command: Sequence[str]) -> Tuple[str, ...]:
    output = _git_text(root, command)
    return tuple(line.rstrip() for line in output.splitlines() if line.strip())


def _changed_markdown_targets(root: Path) -> Tuple[str, ...]:
    branch = _git_text(root, ('git', 'branch', '--show-current'))
    upstream = _git_text(
        root,
        ('git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'),
    )
    base_ref = upstream or ('dev' if branch.startswith('task/') else '')
    rows: List[str] = []
    if base_ref:
        rows.extend(
            _git_lines(
                root,
                ('git', 'diff', '--name-only', '--diff-filter=ACMRT', f'{base_ref}...HEAD', '--'),
            )
        )
    rows.extend(_git_lines(root, ('git', 'diff', '--name-only', '--diff-filter=ACMRT', '--')))
    rows.extend(
        _git_lines(
            root,
            ('git', 'diff', '--cached', '--name-only', '--diff-filter=ACMRT', '--'),
        )
    )
    rows.extend(_git_lines(root, ('git', 'ls-files', '--others', '--exclude-standard')))
    rows.extend(_status_paths(_git_lines(root, ('git', 'status', '--porcelain'))))
    existing_markdown = [row for row in rows if _is_markdown_path(row) and (root / row).is_file()]
    return tuple(_dedupe(existing_markdown))


def _status_paths(rows: Sequence[str]) -> Tuple[str, ...]:
    paths = []
    for row in rows:
        if len(row) < _GIT_STATUS_MIN_PATH_LINE_LENGTH:
            continue
        path = row[_GIT_STATUS_PATH_OFFSET:].strip()
        if ' -> ' in path:
            path = path.rsplit(' -> ', 1)[-1].strip()
        if path:
            paths.append(path)
    return tuple(paths)


def _is_markdown_path(path: str) -> bool:
    return path.endswith(('.md', '.markdown'))


def _git_dirty(root: Path) -> bool:
    try:
        result = run_command(
            ('git', 'status', '--porcelain'),
            cwd=root,
            env=_command_env(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
        )
    except OSError:
        return True
    if not command_ok(result):
        return True
    return bool(command_stdout(result).strip())


def _gate_results(
    root: Path,
    *,
    graph: Sequence[ArtifactGraphEntry],
    markdown_targets: Sequence[str],
    run_checks: bool,
    skipped_reason: str,
    max_output_lines: int,
    command_runner: Optional[CommandRunner],
) -> List[Mapping[str, object]]:
    rows = []
    for gate in _check_commands(graph, markdown_targets=markdown_targets):
        if not run_checks:
            rows.append(_skipped_gate(gate, reason=skipped_reason or 'checks-not-requested'))
            continue
        result = _run_gate(root, gate=gate, command_runner=command_runner)
        rows.append(
            {
                'gate_id': gate.gate_id,
                'status': 'passed' if command_ok(result) else 'failed',
                'exit_code': command_exit_code(result),
                'command': ' '.join(gate.command),
                'remediation_command': gate.remediation_command,
                'description': gate.description,
                'detail': _bounded_detail(
                    command_detail(result), max_output_lines=max_output_lines
                ),
            }
        )
    return rows


def _run_gate(
    root: Path,
    *,
    gate: CheckCommand,
    command_runner: Optional[CommandRunner],
) -> object:
    if command_runner is not None:
        return command_runner(gate.command, root)
    return run_command(
        gate.command,
        cwd=root,
        env=_command_env(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )


def _command_env(root: Path) -> Mapping[str, str]:
    env = dict(os.environ)
    env['DI_EFFECT_REPO_ROOT'] = root.resolve().as_posix()
    return env


def _skipped_gate(gate: CheckCommand, *, reason: str) -> Mapping[str, object]:
    return {
        'gate_id': gate.gate_id,
        'status': 'skipped',
        'exit_code': None,
        'command': ' '.join(gate.command),
        'remediation_command': gate.remediation_command,
        'description': gate.description,
        'detail': reason,
    }


def _skip_reason(run_checks: bool, *, host_env: Mapping[str, object]) -> str:
    if not run_checks:
        return 'checks-not-requested'
    if not bool(host_env.get('ready')):
        return 'host-env-not-ready'
    return ''


def _blockers(
    *,
    stage: str,
    run_checks: bool,
    coordination: Mapping[str, object],
    host_env: Mapping[str, object],
    workspace: Mapping[str, object],
    gate_results: Sequence[Mapping[str, object]],
) -> Tuple[str, ...]:
    blockers: List[str] = []
    coordination_ref = _coordination_ref(coordination)
    if bool(workspace.get('dirty')):
        blockers.append('dirty-promotion-worktree')
    if not bool(host_env.get('ready')):
        blockers.append('host-env-not-ready')
    if coordination_ref.get('attention_state') == 'attention-required':
        blockers.append('coordination-attention-required')
    if stage == _PUBLICATION_STAGE and _int_token(
        coordination_ref.get('active_openspec_change_count')
    ):
        blockers.append('active-openspec-change')
    if not run_checks:
        blockers.append('strict-readiness-checks-not-run')
    for row in gate_results:
        status = _mapping(row).get('status')
        if status == 'failed':
            blockers.append('gate:{}'.format(_mapping(row).get('gate_id') or 'unknown'))
    return tuple(blockers)


def _required_actions(
    *,
    run_checks: bool,
    blockers: Sequence[str],
    gate_results: Sequence[Mapping[str, object]],
) -> Tuple[str, ...]:
    actions: List[str] = []
    if not run_checks:
        actions.append(
            build_command_plane_tool_text(
                'repo.autonomy.promotion-readiness',
                '--run-checks',
                '--strict',
            )
        )
    for blocker in blockers:
        if blocker == 'host-env-not-ready':
            actions.append(build_command_plane_tool_text('env.apply'))
        elif blocker == 'active-openspec-change':
            actions.append(build_command_plane_tool_text('repo.openspec.official', 'archive'))
        elif blocker == 'dirty-promotion-worktree':
            actions.append('resolve promotion worktree changes before promotion')
        elif blocker == 'coordination-attention-required':
            actions.append(
                build_command_plane_tool_text(
                    'repo.autonomy.coordination-status', '--output', 'json'
                )
            )
    for row in gate_results:
        if _mapping(row).get('status') == 'failed':
            remediation = str(_mapping(row).get('remediation_command') or '').strip()
            if remediation:
                actions.append(remediation)
    return tuple(_dedupe(actions))


def _evidence_refs(gate_results: Sequence[Mapping[str, object]]) -> Tuple[str, ...]:
    return tuple(
        str(_mapping(row).get('command') or '')
        for row in gate_results
        if _mapping(row).get('status') == 'passed'
    )


def _bounded_detail(value: str, *, max_output_lines: int) -> str:
    lines = [line.strip() for line in str(value or '').splitlines() if line.strip()]
    if not lines:
        return ''
    return '\n'.join(lines[: max(0, int(max_output_lines))])


def _key_value_fields(value: str) -> Mapping[str, str]:
    fields = {}
    for line in str(value or '').splitlines():
        if '=' not in line:
            continue
        key, raw_value = line.split('=', 1)
        token = key.strip()
        if token:
            fields[token] = raw_value.strip()
    return fields


def _dedupe(values: Iterable[str]) -> List[str]:
    rows = []
    seen = set()
    for value in values:
        token = str(value or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        rows.append(token)
    return rows


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
