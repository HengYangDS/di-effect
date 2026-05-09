"""Block retired kernel terms in active canonical surfaces."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple
from typing import cast
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.policy.metadata import load_retired_term_policy
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Active-scope retired term'
CHECK_USAGE = build_command_plane_tool_text('repo.check.governance.retired-terms')
CHECK_DESCRIPTION = 'Block retired kernel terms in active canonical surfaces.'

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_findings(
    root: Path,
    *,
    targets: Optional[Sequence[str]] = None,
    retired_term_policy: Optional[Dict[str, object]] = None,
) -> Tuple[List[str], List[str]]:
    policy = retired_term_policy or load_retired_term_policy(root)
    selected_targets = tuple(targets or _select_target_paths(policy))
    resolved, missing = _resolve_targets(root, selected_targets)
    issues: List[str] = list(missing)
    observations: List[str] = []
    for rel in resolved:
        path = root / rel
        for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
            if _allows_historical_context(line, policy=policy):
                continue
            if _is_exempt_line(rel, line, policy=policy):
                continue
            match = _match_retired_term(line, rel=rel, policy=policy)
            if match is None:
                continue
            finding = _format_finding(rel, line_no, match)
            if match['enforcement'] == 'observe':
                observations.append(finding)
                continue
            issues.append(finding)
    return issues, observations


def _collect_issues(
    root: Path,
    *,
    targets: Optional[Sequence[str]] = None,
    retired_term_policy: Optional[Dict[str, object]] = None,
) -> List[str]:
    issues, _observations = _collect_findings(
        root,
        targets=targets,
        retired_term_policy=retired_term_policy,
    )
    return issues


def _resolve_targets(root: Path, targets: Sequence[str]) -> Tuple[List[str], List[str]]:
    resolved: List[str] = []
    missing: List[str] = []
    for rel in targets:
        path = root / rel
        if not path.is_file():
            missing.append(f'missing target file: {rel}')
            continue
        resolved.append(path.relative_to(root).as_posix())
    return sorted(set(resolved)), missing


def _select_target_paths(policy: Dict[str, object]) -> Tuple[str, ...]:
    selected = set(_string_tuple(policy.get('target_paths')))
    for item in _retired_term_rows(policy):
        selected.update(_string_tuple(item.get('target_paths')))
    return tuple(sorted(selected))


def _allows_historical_context(line: str, *, policy: Dict[str, object]) -> bool:
    lower_line = line.lower()
    if any(
        pattern.search(lower_line)
        for pattern in _pattern_tuple(policy.get('allowed_context_patterns'))
    ):
        return True
    return any(token in line for token in _string_tuple(policy.get('allowed_context_tokens_cjk')))


def _is_exempt_line(rel: str, line: str, *, policy: Dict[str, object]) -> bool:
    if any(token in line for token in _string_tuple(policy.get('exempt_global_line_tokens'))):
        return True
    exemptions = _line_exemptions_by_path(policy.get('line_exemptions_by_path'))
    token_set = exemptions.get(rel)
    if not token_set:
        return False
    lower_line = line.lower()
    return any(token in lower_line for token in token_set)


def _match_retired_term(
    line: str,
    *,
    rel: str,
    policy: Dict[str, object],
) -> Optional[Dict[str, object]]:
    for item in _retired_term_rows(policy):
        target_paths = _string_tuple(item.get('target_paths'))
        if target_paths and rel not in target_paths:
            continue
        for pattern in _pattern_tuple(item.get('patterns')):
            if pattern.search(line):
                return item
    return None


def _format_finding(rel: str, line_no: int, match: Dict[str, object]) -> str:
    replacement = str(match.get('replacement') or '').strip()
    prefix = 'observe-only retired term'
    if match['enforcement'] != 'observe':
        prefix = 'forbidden retired term'
    detail = '{} "{}" in active scope'.format(prefix, match['label'])
    if replacement:
        detail = f'{detail}; use "{replacement}"'
    return f'{rel}:{line_no}: {detail}'


def _retired_term_rows(policy: Dict[str, object]) -> Tuple[Dict[str, object], ...]:
    value = policy.get('retired_terms', ())
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(cast(Dict[str, object], item) for item in value if isinstance(item, dict))


def _line_exemptions_by_path(value: object) -> Dict[str, Tuple[str, ...]]:
    if not isinstance(value, dict):
        return {}
    return {str(path): _string_tuple(tokens) for path, tokens in value.items()}


def _string_tuple(value: object) -> Tuple[str, ...]:
    if isinstance(value, str):
        values = (value,)
    elif isinstance(value, (list, tuple, set, frozenset)):
        values = value
    else:
        values = ()
    return tuple(str(item).strip() for item in values if str(item or '').strip())


def _pattern_tuple(value: object) -> Tuple[Pattern[str], ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return cast(Tuple[Pattern[str], ...], tuple(value))


def _run() -> int:
    root = repo_root()
    issues, observations = _collect_findings(root)
    detail = None
    if observations:
        finding_label = 'finding'
        verb = 'remains'
        if len(observations) != 1:
            finding_label = 'findings'
            verb = 'remain'
        detail = f'{len(observations)} observe-only retired-term {finding_label} {verb}'
    return emit_issue_check_outcome(CHECK_TITLE, issues=issues, success_detail=detail)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    return run_no_arg_check_cli(
        CHECK_TITLE,
        argv=argv,
        usage=CHECK_USAGE,
        description=CHECK_DESCRIPTION,
        run_check=_run,
    )
