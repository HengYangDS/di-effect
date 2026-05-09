"""Changed-scope reader access issue collection helpers.

Responsibility: collect direct low-level changed-scope reader references outside sanctioned owner
surfaces.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import lru_cache
from pathlib import Path
from typing import AbstractSet
from typing import Dict
from typing import FrozenSet
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_existing_allowlist_entries
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_stale_allowlist_issues

from ._access.policy import load_changed_scope_access_policy

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Changed-scope reader access'

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def get_check_hint() -> str:
    """Return the cached check hint derived from the canonical policy."""
    return _load_module_state().check_hint


def collect_changed_scope_access_issues(root: Path) -> List[str]:
    """Collect low-level changed-scope reader references outside sanctioned paths."""
    state = _load_module_state()
    existing_allowed_paths, issues = collect_existing_allowlist_entries(
        root,
        state.allowed_paths,
        resolve_entry_path=_entry_path,
        missing_issue=_render_missing_allowlist_issue,
    )
    allowlist_hits: Set[str] = set()
    for path in _collect_scope_paths(
        root,
        scope_roots=state.scope_roots,
        supported_suffixes=state.supported_suffixes,
    ):
        rel = relative_posix_path_or_empty(root, path)
        if not rel:
            continue
        text = read_text(path, encoding='utf-8')
        if not _may_contain_scannable_token(text, tokens=state.scannable_hint_tokens):
            continue
        references, parse_issue = _collect_references(
            text,
            rel,
            git_reader_tokens=state.git_reader_tokens,
            control_plane_reader_tokens=state.control_plane_reader_tokens,
        )
        if parse_issue is not None:
            issues.append(parse_issue)
            continue
        if not references:
            continue
        _collect_reference_issues_for_path(
            rel,
            references=references,
            git_reader_allowed_paths=state.git_reader_allowed_paths,
            control_plane_reader_allowed_paths=state.control_plane_reader_allowed_paths,
            allowlist_hits=allowlist_hits,
            issues=issues,
        )
    issues.extend(
        collect_stale_allowlist_issues(
            existing_allowed_paths,
            allowlist_hits,
            fail_on_stale_allowlist=state.fail_on_stale_allowlist,
            resolve_entry_path=_entry_path,
            stale_issue=_render_stale_allowlist_issue,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ChangedScopeAccessModuleState:
    """One immutable changed-scope access module-state snapshot."""

    check_hint: str
    scope_roots: Tuple[Path, ...]
    supported_suffixes: Tuple[str, ...]
    git_reader_allowed_paths: FrozenSet[str]
    control_plane_reader_allowed_paths: FrozenSet[str]
    allowed_paths: FrozenSet[str]
    git_reader_tokens: FrozenSet[str]
    control_plane_reader_tokens: FrozenSet[str]
    fail_on_stale_allowlist: bool
    scannable_hint_tokens: Tuple[str, ...]


@lru_cache(maxsize=1)
def _load_module_state() -> _ChangedScopeAccessModuleState:
    policy = load_changed_scope_access_policy()
    git_reader_allowed_paths = frozenset(
        path.as_posix() for path in policy.git_reader_allowed_paths
    )
    control_plane_reader_allowed_paths = frozenset(
        path.as_posix() for path in policy.control_plane_reader_allowed_paths
    )
    git_reader_tokens = frozenset(policy.git_reader_tokens)
    control_plane_reader_tokens = frozenset(policy.control_plane_reader_tokens)
    return _ChangedScopeAccessModuleState(
        check_hint=policy.guidance_hint,
        scope_roots=policy.scan_roots,
        supported_suffixes=policy.scan_suffixes,
        git_reader_allowed_paths=git_reader_allowed_paths,
        control_plane_reader_allowed_paths=control_plane_reader_allowed_paths,
        allowed_paths=frozenset((*git_reader_allowed_paths, *control_plane_reader_allowed_paths)),
        git_reader_tokens=git_reader_tokens,
        control_plane_reader_tokens=control_plane_reader_tokens,
        fail_on_stale_allowlist=policy.fail_on_stale_allowlist,
        scannable_hint_tokens=tuple(sorted(git_reader_tokens | control_plane_reader_tokens)),
    )


@frozen
class _Reference:
    line: int
    token: str
    kind: str


def _entry_path(entry: str) -> str:
    return entry


def _collect_scope_paths(
    root: Path,
    *,
    scope_roots: Tuple[Path, ...],
    supported_suffixes: Tuple[str, ...],
) -> List[Path]:
    found: Dict[str, Path] = {}
    for rel_root in scope_roots:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=supported_suffixes):
            rel = relative_posix_path_or_empty(root, path)
            if not rel:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _may_contain_scannable_token(text: str, *, tokens: Tuple[str, ...]) -> bool:
    return any(token in text for token in tokens)


def _collect_reference_issues_for_path(
    rel: str,
    *,
    references: Tuple[_Reference, ...],
    git_reader_allowed_paths: FrozenSet[str],
    control_plane_reader_allowed_paths: FrozenSet[str],
    allowlist_hits: Set[str],
    issues: List[str],
) -> None:
    git_references = tuple(
        reference for reference in references if reference.kind.startswith('git scope reader ')
    )
    control_plane_references = tuple(
        reference
        for reference in references
        if reference.kind.startswith('control-plane scope reader ')
    )
    _append_reference_issues(
        rel,
        references=git_references,
        allowed_paths=git_reader_allowed_paths,
        allowlist_hits=allowlist_hits,
        issues=issues,
    )
    _append_reference_issues(
        rel,
        references=control_plane_references,
        allowed_paths=control_plane_reader_allowed_paths,
        allowlist_hits=allowlist_hits,
        issues=issues,
    )


def _append_reference_issues(
    rel: str,
    *,
    references: Tuple[_Reference, ...],
    allowed_paths: AbstractSet[str],
    allowlist_hits: Set[str],
    issues: List[str],
) -> None:
    if not references:
        return
    if rel in allowed_paths:
        allowlist_hits.add(rel)
        return
    issues.extend(_render_reference_issue(rel, reference) for reference in references)


def _collect_references(
    text: str,
    rel: str,
    *,
    git_reader_tokens: FrozenSet[str],
    control_plane_reader_tokens: FrozenSet[str],
) -> Tuple[Tuple[_Reference, ...], Optional[str]]:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return (), '{}:{} could not be parsed while scanning changed-scope access: {}'.format(
            rel,
            int(exc.lineno or 1),
            str(exc.msg or 'syntax error'),
        )
    visitor = _ReferenceVisitor(
        git_reader_tokens=git_reader_tokens,
        control_plane_reader_tokens=control_plane_reader_tokens,
    )
    visitor.visit(tree)
    return tuple(visitor.references), None


class _ReferenceVisitor(ast.NodeVisitor):
    def __init__(
        self,
        *,
        git_reader_tokens: FrozenSet[str],
        control_plane_reader_tokens: FrozenSet[str],
    ) -> None:
        self.references: List[_Reference] = []
        self._seen: Set[Tuple[int, str, str]] = set()
        self._git_reader_tokens = git_reader_tokens
        self._control_plane_reader_tokens = control_plane_reader_tokens

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            self._record(node, token=alias.name, kind='symbol import')
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self._record(node, token=alias.name.rsplit('.', 1)[-1], kind='symbol import')
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        self._record(node, token=node.id, kind='symbol reference')
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self._record(node, token=node.attr, kind='symbol reference')
        self.generic_visit(node)

    def _record(self, node: ast.AST, *, token: str, kind: str) -> None:
        token_text = str(token or '').strip()
        if token_text in self._git_reader_tokens:
            self._append(node, token=token_text, kind=f'git scope reader {kind}')
            return
        if token_text in self._control_plane_reader_tokens:
            self._append(
                node,
                token=token_text,
                kind=f'control-plane scope reader {kind}',
            )

    def _append(self, node: ast.AST, *, token: str, kind: str) -> None:
        line = int(getattr(node, 'lineno', 1) or 1)
        key = (line, token, kind)
        if key in self._seen:
            return
        self._seen.add(key)
        self.references.append(_Reference(line=line, token=token, kind=kind))


def _render_reference_issue(rel: str, reference: _Reference) -> str:
    return f'{rel}:{reference.line} touches changed-scope {reference.kind} `{reference.token}`'


def _render_missing_allowlist_issue(rel: str) -> str:
    return f'allowlisted path not found: {rel}'


def _render_stale_allowlist_issue(rel: str) -> str:
    return f'allowlisted path no longer references changed-scope reader tokens: {rel}'
