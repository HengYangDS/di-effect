"""Experiment-lane comparison reports.

Responsibility: build a bounded comparison matrix from experiment candidate status facts.
Usage: import from task-branch CLI surfaces after candidate proof evidence has been retained.
Boundary: read-only matrix projection only; no branch, worktree, OpenSpec, or evidence mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_tooling.process.commands.execution.timed import run_timed_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.task_branch.experiment.plan import load_experiment_lane_plan_state
from di_effect_tooling.repo.task_branch.experiment.status import build_experiment_lane_status
from di_effect_tooling.repo.task_branch.experiment.status import experiment_comparison_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import experiment_status_report_ref
from di_effect_tooling.repo.task_branch.experiment.status import normalize_experiment_slug

# ============================================================================
# Types and Constants
# ============================================================================

EXPERIMENT_LANE_COMPARISON_SCHEMA_VERSION = 'di-effect.experiment-lane-comparison.v1'
_MIN_COMPARABLE_CANDIDATES = 2
_NUMSTAT_MIN_COLUMNS = 3
_HIGH_RISK_CHANGED_PATH_COUNT = 25
_HIGH_RISK_LABEL_COUNT = 4
_MEDIUM_RISK_CHANGED_PATH_COUNT = 8
_MEDIUM_RISK_LABEL_COUNT = 2

# ============================================================================
# Public API
# ============================================================================


def build_experiment_lane_comparison(
    primary_root: Path,
    *,
    experiment_slug: str = '',
    winner_candidate: str = '',
    max_candidates: int = -1,
    max_evidence_refs_per_candidate: int = 12,
) -> Mapping[str, object]:
    """Build a read-only comparison matrix for one experiment lane."""
    status = build_experiment_lane_status(
        primary_root,
        experiment_slug=experiment_slug,
        max_candidates=max_candidates,
        max_evidence_refs_per_candidate=max_evidence_refs_per_candidate,
    )
    slug = normalize_experiment_slug(str(status.get('experiment_slug') or experiment_slug))
    winner = str(winner_candidate or '').strip()
    root = Path(str(status.get('primary_root') or primary_root)).resolve()
    plan_state = load_experiment_lane_plan_state(root, experiment_slug=slug)
    candidates = tuple(_mapping(item) for item in _sequence(status.get('candidates')))
    rows = tuple(_matrix_row(root, candidate, winner_candidate=winner) for candidate in candidates)
    gates = _comparison_gates(rows, winner_candidate=winner, plan_state=plan_state)
    return {
        'schema_version': EXPERIMENT_LANE_COMPARISON_SCHEMA_VERSION,
        'experiment_slug': slug,
        'primary_root': root.as_posix(),
        'status_schema_version': status.get('schema_version') or '',
        'status_report_ref': experiment_status_report_ref(slug),
        'comparison_report_ref': experiment_comparison_report_ref(slug),
        'plan': plan_state,
        'winner_candidate': winner,
        'candidate_count': len(rows),
        'matrix': {
            'columns': (
                'candidate',
                'branch',
                'head',
                'worktree_state',
                'evidence_state',
                'policy_state',
                'selection_state',
                'changed_path_count',
                'test_path_count',
                'docs_path_count',
                'openspec_path_count',
                'additions',
                'deletions',
                'absorption_risk',
                'recommended_action',
            ),
            'rows': rows,
        },
        'summary': {
            'status_counts': _counts(str(row.get('status') or '') for row in rows),
            'evidence_state_counts': _counts(str(row.get('evidence_state') or '') for row in rows),
            'policy_gap_count': sum(1 for row in rows if _sequence(row.get('policy_gaps'))),
            'ready_count': sum(1 for row in rows if row.get('status') == 'ready'),
            'candidate_count': len(rows),
            'max_changed_path_count': max(
                (
                    _int_token(_mapping(row.get('diff_metrics')).get('changed_path_count'))
                    for row in rows
                ),
                default=0,
            ),
            'total_evidence_ref_count': sum(
                _int_token(row.get('evidence_ref_count')) for row in rows
            ),
        },
        'gates': gates,
        'overall_status': _overall_status(gates),
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_control_plane': False,
            'chooses_winner': False,
            'requires_retained_evidence': True,
            'chat_only_summary_sufficient': False,
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _matrix_row(
    root: Path,
    candidate: Mapping[str, object],
    *,
    winner_candidate: str,
) -> Mapping[str, object]:
    candidate_name = str(candidate.get('candidate') or '')
    policy_gaps = tuple(str(item) for item in _sequence(candidate.get('policy_gaps')))
    evidence_refs = tuple(str(item) for item in _sequence(candidate.get('evidence_refs')))
    selection_state = _selection_state(candidate_name, winner_candidate=winner_candidate)
    diff_metrics = _diff_metrics(root, branch=str(candidate.get('branch') or ''))
    return {
        'candidate': candidate_name,
        'branch': candidate.get('branch') or '',
        'head': candidate.get('head') or '',
        'worktree_state': candidate.get('worktree_state') or 'missing',
        'evidence_state': candidate.get('evidence_state') or 'missing',
        'evidence_refs': evidence_refs,
        'evidence_ref_count': len(evidence_refs),
        'policy_state': 'gap' if policy_gaps else 'clear',
        'policy_gaps': policy_gaps,
        'status': candidate.get('status') or 'unknown',
        'selection_state': selection_state,
        'diff_metrics': diff_metrics,
        'changed_path_count': diff_metrics.get('changed_path_count') or 0,
        'test_path_count': diff_metrics.get('test_path_count') or 0,
        'docs_path_count': diff_metrics.get('docs_path_count') or 0,
        'openspec_path_count': diff_metrics.get('openspec_path_count') or 0,
        'additions': diff_metrics.get('additions') or 0,
        'deletions': diff_metrics.get('deletions') or 0,
        'risk_labels': diff_metrics.get('risk_labels') or (),
        'absorption_risk': diff_metrics.get('absorption_risk') or 'unknown',
        'recommended_action': candidate.get('recommended_action') or '',
    }


def _selection_state(candidate_name: str, *, winner_candidate: str) -> str:
    if not winner_candidate:
        return 'undecided'
    if candidate_name == winner_candidate:
        return 'selected'
    return 'not_selected_needs_disposition'


def _comparison_gates(
    rows: Sequence[Mapping[str, object]],
    *,
    winner_candidate: str,
    plan_state: Mapping[str, object],
) -> Mapping[str, object]:
    candidate_names = tuple(str(row.get('candidate') or '') for row in rows)
    selected_rows = tuple(
        row for row in rows if str(row.get('candidate') or '') == winner_candidate
    )
    evidence_complete = (
        all(row.get('evidence_state') == 'present' for row in rows) if rows else False
    )
    remote_policy_clear = all(not _sequence(row.get('policy_gaps')) for row in rows)
    winner_selected = bool(winner_candidate)
    winner_found = bool(selected_rows) if winner_candidate else False
    winner_has_evidence = bool(
        selected_rows and selected_rows[0].get('evidence_state') == 'present'
    )
    losing_dispositions_needed = tuple(
        str(row.get('candidate') or '')
        for row in rows
        if winner_candidate and str(row.get('candidate') or '') != winner_candidate
    )
    plan_valid = bool(plan_state.get('valid'))
    single_candidate_justified = bool(plan_state.get('single_candidate_justification_present'))
    comparable_candidate_count = len(rows) >= _MIN_COMPARABLE_CANDIDATES or (
        len(rows) == 1 and single_candidate_justified
    )
    return {
        'plan_valid': plan_valid,
        'plan_ref': plan_state.get('ref') or '',
        'single_candidate_justified': single_candidate_justified,
        'candidate_count_at_least_two': len(rows) >= _MIN_COMPARABLE_CANDIDATES,
        'candidate_count_comparable_or_justified': comparable_candidate_count,
        'candidate_names': candidate_names,
        'evidence_complete': evidence_complete,
        'remote_policy_clear': remote_policy_clear,
        'winner_selected': winner_selected,
        'winner_found': winner_found,
        'winner_has_evidence': winner_has_evidence,
        'losing_dispositions_needed': losing_dispositions_needed,
        'ready_for_decision_record': bool(
            plan_valid
            and comparable_candidate_count
            and evidence_complete
            and remote_policy_clear
            and (not winner_selected or (winner_found and winner_has_evidence))
        ),
    }


def _overall_status(gates: Mapping[str, object]) -> str:
    if not gates.get('remote_policy_clear'):
        return 'policy_gap'
    if not gates.get('plan_valid'):
        return 'needs_plan'
    if not gates.get('candidate_count_comparable_or_justified'):
        return 'needs_candidates'
    if not gates.get('evidence_complete'):
        return 'needs_evidence'
    if gates.get('winner_selected') and not gates.get('winner_found'):
        return 'winner_not_found'
    if gates.get('winner_selected') and not gates.get('winner_has_evidence'):
        return 'winner_missing_evidence'
    return 'ready_for_decision'


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = value or 'unknown'
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _diff_metrics(root: Path, *, branch: str) -> Mapping[str, object]:
    if not branch:
        return _empty_diff_metrics(valid=False)
    output = _git_command(root, ('diff', '--numstat', f'dev...{branch}'))
    if not output.strip():
        return _empty_diff_metrics(valid=True)
    changed_paths = []
    additions = 0
    deletions = 0
    for line in output.splitlines():
        parts = line.split('\t')
        if len(parts) < _NUMSTAT_MIN_COLUMNS:
            continue
        additions += _numstat_token(parts[0])
        deletions += _numstat_token(parts[1])
        changed_paths.append(parts[2])
    risk_labels = _risk_labels(changed_paths)
    return {
        'valid': True,
        'changed_path_count': len(changed_paths),
        'additions': additions,
        'deletions': deletions,
        'docs_path_count': _prefix_count(changed_paths, ('docs/', 'rules/', 'skills/')),
        'test_path_count': _prefix_count(changed_paths, ('tests/',)),
        'openspec_path_count': _prefix_count(changed_paths, ('openspec/',)),
        'package_path_count': _prefix_count(changed_paths, ('packages/',)),
        'artifact_path_count': _prefix_count(changed_paths, ('var/artifacts/', 'var/evidence/')),
        'risk_labels': risk_labels,
        'absorption_risk': _absorption_risk(len(changed_paths), risk_labels),
        'changed_path_preview': tuple(changed_paths[:12]),
    }


def _empty_diff_metrics(*, valid: bool) -> Mapping[str, object]:
    return {
        'valid': valid,
        'changed_path_count': 0,
        'additions': 0,
        'deletions': 0,
        'docs_path_count': 0,
        'test_path_count': 0,
        'openspec_path_count': 0,
        'package_path_count': 0,
        'artifact_path_count': 0,
        'risk_labels': (),
        'absorption_risk': 'low' if valid else 'unknown',
        'changed_path_preview': (),
    }


def _risk_labels(paths: Sequence[str]) -> tuple[str, ...]:
    labels = []
    if _prefix_count(paths, ('packages/',)):
        labels.append('implementation_surface')
    if _prefix_count(paths, ('openspec/',)):
        labels.append('spec_surface')
    if _prefix_count(paths, ('docs/', 'rules/', 'skills/')):
        labels.append('knowledge_surface')
    if _prefix_count(paths, ('tests/',)):
        labels.append('proof_surface')
    if _prefix_count(paths, ('packages/di-effect-cli/',)):
        labels.append('cli_surface')
    return tuple(labels)


def _absorption_risk(changed_path_count: int, risk_labels: Sequence[str]) -> str:
    if (
        changed_path_count >= _HIGH_RISK_CHANGED_PATH_COUNT
        or len(risk_labels) >= _HIGH_RISK_LABEL_COUNT
    ):
        return 'high'
    if (
        changed_path_count >= _MEDIUM_RISK_CHANGED_PATH_COUNT
        or len(risk_labels) >= _MEDIUM_RISK_LABEL_COUNT
    ):
        return 'medium'
    return 'low'


def _prefix_count(paths: Sequence[str], prefixes: Sequence[str]) -> int:
    return sum(1 for path in paths if any(str(path).startswith(prefix) for prefix in prefixes))


def _git_command(root: Path, args: Sequence[str]) -> str:
    command = ['git', '-C', root.as_posix()]
    command.extend(args)
    result = run_timed_command(command, timeout=10, encoding='utf-8')
    if command_exit_code(result) != 0 or result.timed_out:
        return ''
    return command_stdout(result)


def _numstat_token(value: str) -> int:
    if value == '-':
        return 0
    return _int_token(value)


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


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
