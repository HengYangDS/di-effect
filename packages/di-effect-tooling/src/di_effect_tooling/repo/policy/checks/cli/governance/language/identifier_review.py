"""Require explicit semantic review for vague module, symbol, and structured-key names."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from collections import Counter
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union
from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.cache as review_cache
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.structured_keys import (
    StructuredKeyCandidate,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.structured_keys import (
    collect_structured_key_candidates,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.structured_keys import (
    structured_key_issue_detail,
)
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.loading as review_policy
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.policy import (
    SemanticIdentifierReviewPolicy,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.module import (
    SemanticIdentifierModuleReview,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.structured_key import (
    SemanticIdentifierStructuredKeyReview,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.symbol import (
    SemanticIdentifierSymbolReview,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

POLICY_REL_PATH = review_cache.POLICY_REL_PATH
IDENTIFIER_PART_RE = re.compile(r'[A-Z]+(?=[A-Z][a-z]|[0-9]|$)|[A-Z]?[a-z]+|[0-9]+')
CHECK_TITLE = 'Semantic identifier review'
CHECK_USAGE = build_command_plane_tool_text(
    'repo.check.governance.identifier-review',
    '[--changed-only]',
    '[--base REF]',
    '[--head REF]',
    '[PATH ...]',
)
CHECK_DESCRIPTION = (
    'Require reviewed semantics for vague module buckets, structured-key suffixes, '
    'and public identifier tokens.'
)
CACHE_ENV = review_cache.CACHE_ENV
CACHE_PATH_ENV = review_cache.CACHE_PATH_ENV
CACHE_VERSION = review_cache.CACHE_VERSION
CACHE_KEY = review_cache.CACHE_KEY
DEFAULT_CACHE_PATH = review_cache.DEFAULT_CACHE_PATH

# ============================================================================
# Public API
# ============================================================================


def compute_semantic_identifier_review_fingerprint(
    root: Path,
    *,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
    paths: Sequence[str] = (),
    policy_view: Optional[SemanticIdentifierReviewPolicy] = None,
) -> Optional[str]:
    """Compute the full-scope semantic identifier review cache fingerprint."""
    return review_cache.compute_semantic_identifier_review_fingerprint(
        root,
        changed_only=changed_only,
        base=base,
        head=head,
        paths=paths,
        policy_view=policy_view,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ModuleCandidate:
    """One Python module path that hit a reviewed naming bucket."""

    path: str
    tokens: Tuple[str, ...]
    name_length: int


@frozen
class _SymbolCandidate:
    """One public Python symbol that hit a reviewed naming bucket."""

    path: str
    symbol: str
    line: int
    tokens: Tuple[str, ...]
    name_length: int


def _normalize_path(path: str) -> str:
    rel = path.replace('\\', '/').strip()
    if rel.startswith('./'):
        return rel[2:]
    return rel


def _path_in_roots(path: str, roots: Sequence[str]) -> bool:
    normalized = _normalize_path(path)
    return any(normalized == root or normalized.startswith(f'{root}/') for root in roots)


def _should_skip_path(path: str, policy_view: SemanticIdentifierReviewPolicy) -> bool:
    normalized = _normalize_path(path)
    if any(
        normalized == prefix or normalized.startswith(f'{prefix}/')
        for prefix in policy_view.skip_prefixes
    ):
        return True
    return any(part in policy_view.skip_segments for part in normalized.split('/'))


def _is_scannable_python_path(
    root: Path,
    rel: str,
    policy_view: SemanticIdentifierReviewPolicy,
) -> bool:
    normalized = _normalize_path(rel)
    path = root / normalized
    return (
        path.is_file()
        and path.suffix.lower() == '.py'
        and _path_in_roots(normalized, policy_view.all_scan_python_roots)
        and not _should_skip_path(normalized, policy_view)
    )


def _iter_default_targets(
    root: Path,
    policy_view: SemanticIdentifierReviewPolicy,
) -> Tuple[str, ...]:
    collected: List[str] = []
    for rel_root in policy_view.all_scan_python_roots:
        scan_root = root / rel_root
        if not scan_root.exists():
            continue
        for path in scan_root.rglob('*.py'):
            rel = path.relative_to(root).as_posix()
            if _should_skip_path(rel, policy_view):
                continue
            collected.append(rel)
    return tuple(sorted(set(collected)))


def _resolve_targets(
    root: Path,
    *,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    paths: Sequence[str],
    policy_view: SemanticIdentifierReviewPolicy,
) -> Tuple[Tuple[str, ...], bool]:
    if paths:
        normalized = []
        for path in paths:
            rel = _normalize_path(path)
            if not rel:
                continue
            if rel == POLICY_REL_PATH or _is_scannable_python_path(root, rel, policy_view):
                normalized.append(rel)
        scoped = tuple(sorted(set(normalized)))
        if POLICY_REL_PATH in scoped:
            return _iter_default_targets(root, policy_view), True
        return scoped, False

    if changed_only:
        base_ref = resolve_diff_base(root, base)
        changed = git_changed_files(root, base_ref, head)
        if changed is None:
            emit_check_notice(
                'Semantic identifier review',
                notice='unable to resolve git diff; falling back to full scan',
            )
            return _iter_default_targets(root, policy_view), True
        normalized_changed = {_normalize_path(path) for path in changed if path}
        if POLICY_REL_PATH in normalized_changed:
            return _iter_default_targets(root, policy_view), True
        targets = tuple(
            sorted(
                rel
                for rel in normalized_changed
                if _is_scannable_python_path(root, rel, policy_view)
            )
        )
        return targets, False

    return _iter_default_targets(root, policy_view), True


def _identifier_parts(name: str) -> Tuple[str, ...]:
    parts: List[str] = []
    for segment in name.replace('-', '_').split('_'):
        if not segment:
            continue
        parts.extend(part.lower() for part in IDENTIFIER_PART_RE.findall(segment) if part)
    return tuple(parts)


def _module_candidate(
    path: str,
    policy_view: SemanticIdentifierReviewPolicy,
) -> Optional[_ModuleCandidate]:
    stem = Path(path).stem.lstrip('_')
    parts = _identifier_parts(stem)
    tokens = tuple(token for token in policy_view.module_tokens if token in parts)
    name_length = len(stem)
    if not tokens and not (
        policy_view.module_max_name_length
        and _path_in_roots(path, policy_view.module_max_name_length_python_roots)
        and name_length >= policy_view.module_max_name_length
    ):
        return None
    return _ModuleCandidate(
        path=_normalize_path(path),
        tokens=tokens,
        name_length=name_length,
    )


def _collect_module_candidates(
    targets: Sequence[str],
    policy_view: SemanticIdentifierReviewPolicy,
) -> Dict[str, _ModuleCandidate]:
    candidates: Dict[str, _ModuleCandidate] = {}
    for rel in targets:
        if not _path_in_roots(rel, policy_view.module_scan_python_roots):
            continue
        candidate = _module_candidate(rel, policy_view)
        if candidate is not None:
            candidates[candidate.path] = candidate
    return candidates


def _collect_symbol_candidates(
    root: Path,
    targets: Sequence[str],
    policy_view: SemanticIdentifierReviewPolicy,
) -> Tuple[Dict[Tuple[str, str], _SymbolCandidate], List[str]]:
    candidates: Dict[Tuple[str, str], _SymbolCandidate] = {}
    issues: List[str] = []
    for rel in targets:
        if not _path_in_roots(rel, policy_view.symbol_scan_python_roots):
            continue
        path = root / rel
        try:
            tree = ast.parse(read_text(path, encoding='utf-8'))
        except SyntaxError as exc:
            issues.append(f'{rel}:{exc.lineno or 1}: unable to parse Python for identifier review')
            continue
        for symbol, line_no in _iter_public_symbol_names(tree):
            candidate = _symbol_candidate(
                rel,
                symbol=symbol,
                line=line_no,
                policy_view=policy_view,
            )
            if candidate is not None:
                candidates[(rel, symbol)] = candidate
    return candidates, issues


def _iter_public_symbol_names(tree: ast.AST) -> List[Tuple[str, int]]:
    symbols: List[Tuple[str, int]] = []
    for node in getattr(tree, 'body', []):
        line_no = getattr(node, 'lineno', 1)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith('_'):
                symbols.append((node.name, line_no))
            continue
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target in _assignment_symbol_targets(node):
                symbols.append((target, line_no))
    return symbols


def _assignment_symbol_targets(node: Union[ast.Assign, ast.AnnAssign]) -> List[str]:
    targets_to_scan = node.targets if isinstance(node, ast.Assign) else [node.target]
    symbols: List[str] = []
    for target in targets_to_scan:
        if isinstance(target, ast.Name) and not target.id.startswith('_'):
            symbols.append(target.id)
    return symbols


def _symbol_candidate(
    path: str,
    *,
    symbol: str,
    line: int,
    policy_view: SemanticIdentifierReviewPolicy,
) -> Optional[_SymbolCandidate]:
    parts = _identifier_parts(symbol)
    tokens = tuple(token for token in policy_view.symbol_tokens if token in parts)
    name_length = len(symbol)
    if not tokens and not (
        policy_view.symbol_max_name_length and name_length >= policy_view.symbol_max_name_length
    ):
        return None
    return _SymbolCandidate(
        path=path,
        symbol=symbol,
        line=line,
        tokens=tokens,
        name_length=name_length,
    )


def _module_entry_map(
    entries: Sequence[SemanticIdentifierModuleReview],
) -> Dict[str, SemanticIdentifierModuleReview]:
    return {entry.path: entry for entry in entries}


def _symbol_entry_map(
    entries: Sequence[SemanticIdentifierSymbolReview],
) -> Dict[Tuple[str, str], SemanticIdentifierSymbolReview]:
    return {(entry.path, entry.symbol): entry for entry in entries}


def _structured_key_entry_map(
    entries: Sequence[SemanticIdentifierStructuredKeyReview],
) -> Dict[Tuple[str, str], SemanticIdentifierStructuredKeyReview]:
    return {(entry.path, entry.key): entry for entry in entries}


def _module_issue_detail(
    candidate: _ModuleCandidate,
    policy_view: SemanticIdentifierReviewPolicy,
) -> str:
    if candidate.tokens and not _is_overlong_module(candidate, policy_view):
        return 'unreviewed module naming bucket token(s): {}'.format(', '.join(candidate.tokens))
    if _is_overlong_module(candidate, policy_view) and not candidate.tokens:
        return f'unreviewed overlong module name: length {candidate.name_length} >= {policy_view.module_max_name_length}'
    return 'unreviewed module review trigger(s): token(s): {}; name length {} >= {}'.format(
        ', '.join(candidate.tokens),
        candidate.name_length,
        policy_view.module_max_name_length,
    )


def _symbol_issue_detail(
    candidate: _SymbolCandidate,
    policy_view: SemanticIdentifierReviewPolicy,
) -> str:
    if candidate.tokens and not _is_overlong_symbol(candidate, policy_view):
        return 'unreviewed symbol review token(s): {}'.format(', '.join(candidate.tokens))
    if _is_overlong_symbol(candidate, policy_view) and not candidate.tokens:
        return f'unreviewed overlong symbol name: length {candidate.name_length} >= {policy_view.symbol_max_name_length}'
    return 'unreviewed symbol review trigger(s): token(s): {}; name length {} >= {}'.format(
        ', '.join(candidate.tokens),
        candidate.name_length,
        policy_view.symbol_max_name_length,
    )


def _is_overlong_module(
    candidate: _ModuleCandidate,
    policy_view: SemanticIdentifierReviewPolicy,
) -> bool:
    return bool(
        policy_view.module_max_name_length
        and _path_in_roots(candidate.path, policy_view.module_max_name_length_python_roots)
        and candidate.name_length >= policy_view.module_max_name_length
    )


def _is_overlong_symbol(
    candidate: _SymbolCandidate,
    policy_view: SemanticIdentifierReviewPolicy,
) -> bool:
    return bool(
        policy_view.symbol_max_name_length
        and candidate.name_length >= policy_view.symbol_max_name_length
    )


def _validate_module_reviews(
    root: Path,
    candidates: Dict[str, _ModuleCandidate],
    *,
    target_paths: Sequence[str],
    full_scan: bool,
    policy_view: SemanticIdentifierReviewPolicy,
) -> List[str]:
    entry_map = _module_entry_map(policy_view.module_entries)
    issues: List[str] = []
    for path, candidate in sorted(candidates.items()):
        if path not in entry_map:
            issues.append(f'{path}: {_module_issue_detail(candidate, policy_view)}')
    scoped_paths = (
        set(entry_map) if full_scan else {path for path in target_paths if path in entry_map}
    )
    for path in sorted(scoped_paths):
        if not (root / path).is_file():
            issues.append(f'{path}: stale module review entry path not found')
            continue
        if path not in candidates:
            issues.append(f'{path}: stale module review entry no longer matches review triggers')
    return issues


def _validate_symbol_reviews(
    root: Path,
    candidates: Dict[Tuple[str, str], _SymbolCandidate],
    *,
    target_paths: Sequence[str],
    full_scan: bool,
    policy_view: SemanticIdentifierReviewPolicy,
) -> List[str]:
    entry_map = _symbol_entry_map(policy_view.symbol_entries)
    issues: List[str] = []
    for key, candidate in sorted(candidates.items()):
        if key not in entry_map:
            issues.append(
                f'{candidate.path}:{candidate.line}:{candidate.symbol}: '
                f'{_symbol_issue_detail(candidate, policy_view)}'
            )
    target_path_set = set(target_paths)
    scoped_keys = (
        set(entry_map) if full_scan else {key for key in entry_map if key[0] in target_path_set}
    )
    for key in sorted(scoped_keys):
        path, symbol = key
        if not (root / path).is_file():
            issues.append(f'{path}:{symbol}: stale symbol review entry path not found')
            continue
        if key not in candidates:
            issues.append(
                f'{path}:{symbol}: stale symbol review entry no longer matches review triggers or symbol disappeared'
            )
    return issues


def _validate_structured_key_reviews(
    root: Path,
    candidates: Dict[Tuple[str, str], StructuredKeyCandidate],
    *,
    target_paths: Sequence[str],
    full_scan: bool,
    policy_view: SemanticIdentifierReviewPolicy,
) -> List[str]:
    entry_map = _structured_key_entry_map(policy_view.structured_key_entries)
    issues: List[str] = []
    for key, candidate in sorted(candidates.items()):
        if key not in entry_map:
            issues.append(
                f'{candidate.path}:{candidate.line}:{candidate.key}: {structured_key_issue_detail(candidate)}'
            )
    target_path_set = set(target_paths)
    scoped_keys = (
        set(entry_map) if full_scan else {key for key in entry_map if key[0] in target_path_set}
    )
    for key in sorted(scoped_keys):
        path, structured_key = key
        if not (root / path).is_file():
            issues.append(
                f'{path}:{structured_key}: stale structured key review entry path not found'
            )
            continue
        if key not in candidates:
            issues.append(
                f'{path}:{structured_key}: stale structured key review entry no longer matches review buckets or key disappeared'
            )
            continue
        entry = entry_map[key]
        if entry.decision == 'rename_planned' and not entry.candidate:
            issues.append(
                f'{path}:{structured_key}: rename_planned structured key entry is missing candidate'
            )
    return issues


def _collect_issues(root: Path, *, targets: Sequence[str], full_scan: bool) -> List[str]:
    policy_view = review_policy.load_semantic_identifier_review_policy()
    issues: List[str] = []
    module_candidates = _collect_module_candidates(targets, policy_view)
    structured_key_candidates, structured_key_parse_issues = collect_structured_key_candidates(
        root,
        targets,
        policy_view,
        path_in_roots=_path_in_roots,
    )
    symbol_candidates, parse_issues = _collect_symbol_candidates(root, targets, policy_view)
    issues.extend(structured_key_parse_issues)
    issues.extend(parse_issues)
    issues.extend(
        _validate_module_reviews(
            root,
            module_candidates,
            target_paths=targets,
            full_scan=full_scan,
            policy_view=policy_view,
        )
    )
    issues.extend(
        _validate_structured_key_reviews(
            root,
            structured_key_candidates,
            target_paths=targets,
            full_scan=full_scan,
            policy_view=policy_view,
        )
    )
    issues.extend(
        _validate_symbol_reviews(
            root,
            symbol_candidates,
            target_paths=targets,
            full_scan=full_scan,
            policy_view=policy_view,
        )
    )
    return issues


def _render_summary() -> str:
    policy_view = review_policy.load_semantic_identifier_review_policy()
    module_decisions = Counter(entry.decision for entry in policy_view.module_entries)
    structured_key_decisions = Counter(
        entry.decision for entry in policy_view.structured_key_entries
    )
    symbol_decisions = Counter(entry.decision for entry in policy_view.symbol_entries)
    module_tail = ', '.join(
        f'{decision}={module_decisions[decision]}' for decision in sorted(module_decisions)
    )
    structured_key_tail = ', '.join(
        f'{decision}={structured_key_decisions[decision]}'
        for decision in sorted(structured_key_decisions)
    )
    symbol_tail = ', '.join(
        f'{decision}={symbol_decisions[decision]}' for decision in sorted(symbol_decisions)
    )
    return 'modules={} ({}); structured_keys={} ({}); symbols={} ({})'.format(
        len(policy_view.module_entries),
        module_tail or 'none',
        len(policy_view.structured_key_entries),
        structured_key_tail or 'none',
        len(policy_view.symbol_entries),
        symbol_tail or 'none',
    )


def _run(args: ChangedScopeCliArgs) -> int:
    root = repo_root()
    policy_view = review_policy.load_semantic_identifier_review_policy()
    targets, full_scan = _resolve_targets(
        root,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
        paths=tuple(args.paths),
        policy_view=policy_view,
    )
    if bool(args.changed_only) and not full_scan and not targets:
        emit_check_skip(CHECK_TITLE, reason='no relevant files changed')
        return 0

    def _run_check(_cache_state: object) -> int:
        issues = _collect_issues(root, targets=targets, full_scan=full_scan)
        return emit_issue_check_outcome(
            CHECK_TITLE,
            issues=issues,
            success_detail=_render_summary(),
        )

    return run_fingerprint_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_semantic_identifier_review_fingerprint(
            root,
            changed_only=bool(args.changed_only),
            base=args.base,
            head=args.head,
            paths=tuple(args.paths),
            policy_view=policy_view,
        ),
        run_check=_run_check,
    )


# ============================================================================
# Module State
# ============================================================================

main = changed_scope_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    run_check=_run,
)
