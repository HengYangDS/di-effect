"""Control-plane transport access issue collection helpers.

Responsibility: collect direct control-plane transport references outside sanctioned owner/projection modules.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from functools import lru_cache
from pathlib import Path
from typing import AbstractSet
from typing import Dict
from typing import FrozenSet
from typing import List
from typing import Optional
from typing import Pattern
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_existing_allowlist_entries
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_stale_allowlist_issues
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

from ._facts.policy import load_governance_fact_access_policy

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Control-plane transport access'

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def get_check_hint() -> str:
    """Return the cached check hint derived from the canonical policy."""
    return _load_module_state().check_hint


def collect_governance_fact_access_issues(root: Path) -> List[str]:
    """Collect control-plane transport references outside sanctioned paths."""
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
        has_scannable_tokens = _may_contain_scannable_token(
            text,
            tokens=state.scannable_hint_tokens,
        )
        retired_transport_references = _collect_retired_transport_references(
            text,
            patterns=state.retired_transport_patterns,
        )
        if not has_scannable_tokens and not retired_transport_references:
            continue
        if has_scannable_tokens:
            references, parse_issue = _collect_references(text, rel, state=state)
            if parse_issue is not None:
                issues.append(parse_issue)
            elif references:
                _collect_reference_issues_for_path(
                    rel,
                    references=references,
                    state=state,
                    existing_allowed_paths=existing_allowed_paths,
                    allowlist_hits=allowlist_hits,
                    issues=issues,
                )
        if retired_transport_references:
            issues.extend(
                _render_retired_transport_issue(rel, reference)
                for reference in retired_transport_references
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
class _GovernanceFactAccessModuleState:
    check_hint: str
    scope_roots: Tuple[Path, ...]
    supported_suffixes: Tuple[str, ...]
    allowed_paths: FrozenSet[str]
    reader_allowed_paths: FrozenSet[str]
    writer_allowed_paths: FrozenSet[str]
    materializer_allowed_paths: FrozenSet[str]
    manifest_env_names: FrozenSet[str]
    manifest_env_identifiers: FrozenSet[str]
    raw_reader_tokens: FrozenSet[str]
    transport_writer_tokens: FrozenSet[str]
    raw_materializer_tokens: FrozenSet[str]
    weak_field_tokens: FrozenSet[str]
    fail_on_stale_allowlist: bool
    scannable_hint_tokens: Tuple[str, ...]
    retired_transport_patterns: Tuple[Tuple[str, Pattern[str]], ...]


@lru_cache(maxsize=1)
def _load_module_state() -> _GovernanceFactAccessModuleState:
    policy = load_governance_fact_access_policy()
    reader_allowed_paths = frozenset(path.as_posix() for path in policy.reader_allowed_paths)
    writer_allowed_paths = frozenset(path.as_posix() for path in policy.writer_allowed_paths)
    materializer_allowed_paths = frozenset(
        path.as_posix() for path in policy.materializer_allowed_paths
    )
    allowed_paths = frozenset(
        path.as_posix()
        for path in (
            policy.allowed_paths
            + policy.reader_allowed_paths
            + policy.writer_allowed_paths
            + policy.materializer_allowed_paths
            + policy.weak_field_allowed_paths
        )
    )
    manifest_env_names = frozenset(policy.manifest_env_names)
    manifest_env_identifiers = frozenset(policy.manifest_env_identifiers)
    raw_reader_tokens = frozenset(policy.raw_reader_tokens)
    transport_writer_tokens = frozenset(policy.transport_writer_tokens)
    raw_materializer_tokens = frozenset(policy.raw_materializer_tokens)
    weak_field_tokens = frozenset(policy.weak_field_tokens)
    retired_transport_tokens = frozenset(policy.retired_alias_tokens)
    return _GovernanceFactAccessModuleState(
        check_hint=policy.guidance_hint,
        scope_roots=policy.scan_roots,
        supported_suffixes=policy.scan_suffixes,
        allowed_paths=allowed_paths,
        reader_allowed_paths=reader_allowed_paths,
        writer_allowed_paths=writer_allowed_paths,
        materializer_allowed_paths=materializer_allowed_paths,
        manifest_env_names=manifest_env_names,
        manifest_env_identifiers=manifest_env_identifiers,
        raw_reader_tokens=raw_reader_tokens,
        transport_writer_tokens=transport_writer_tokens,
        raw_materializer_tokens=raw_materializer_tokens,
        weak_field_tokens=weak_field_tokens,
        fail_on_stale_allowlist=policy.fail_on_stale_allowlist,
        scannable_hint_tokens=tuple(
            sorted(
                manifest_env_names
                | manifest_env_identifiers
                | raw_reader_tokens
                | transport_writer_tokens
                | raw_materializer_tokens
                | weak_field_tokens
            )
        ),
        retired_transport_patterns=tuple(
            (
                token,
                re.compile(rf'(?<![A-Za-z0-9_-]){re.escape(token)}(?![A-Za-z0-9_-])'),
            )
            for token in sorted(retired_transport_tokens)
        ),
    )


def _entry_path(entry: str) -> str:
    return entry


def _collect_reference_issues_for_path(
    rel: str,
    *,
    references: Tuple['_Reference', ...],
    state: _GovernanceFactAccessModuleState,
    existing_allowed_paths: AbstractSet[str],
    allowlist_hits: Set[str],
    issues: List[str],
) -> None:
    access_references = tuple(
        reference for reference in references if not _is_owner_only_reference_kind(reference.kind)
    )
    reader_references = tuple(
        reference for reference in references if reference.kind.startswith('raw payload reader ')
    )
    writer_references = tuple(
        reference for reference in references if reference.kind.startswith('transport writer ')
    )
    materializer_references = tuple(
        reference for reference in references if reference.kind.startswith('raw materializer ')
    )
    _append_reference_issues(
        rel,
        references=access_references,
        allowed_paths=existing_allowed_paths,
        allowlist_hits=allowlist_hits,
        issues=issues,
    )
    _append_reference_issues(
        rel,
        references=reader_references,
        allowed_paths=state.reader_allowed_paths,
        allowlist_hits=allowlist_hits,
        issues=issues,
    )
    _append_reference_issues(
        rel,
        references=writer_references,
        allowed_paths=state.writer_allowed_paths,
        allowlist_hits=allowlist_hits,
        issues=issues,
    )
    _append_reference_issues(
        rel,
        references=materializer_references,
        allowed_paths=state.materializer_allowed_paths,
        allowlist_hits=allowlist_hits,
        issues=issues,
    )


def _append_reference_issues(
    rel: str,
    *,
    references: Tuple['_Reference', ...],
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


def _render_missing_allowlist_issue(rel: str) -> str:
    return f'allowlisted path not found: {rel}'


def _render_stale_allowlist_issue(rel: str) -> str:
    return f'allowlisted path no longer references governance-fact transport or weak-field tokens: {rel}'


def _may_contain_scannable_token(text: str, *, tokens: Tuple[str, ...]) -> bool:
    return any(token in text for token in tokens)


def _is_owner_only_reference_kind(kind: str) -> bool:
    return kind.startswith(('raw payload reader ', 'transport writer ', 'raw materializer '))


@frozen
class _Reference:
    line: int
    token: str
    kind: str


def _collect_references(
    text: str,
    rel: str,
    *,
    state: _GovernanceFactAccessModuleState,
) -> Tuple[Tuple[_Reference, ...], Optional[str]]:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return (), '{}:{} could not be parsed while scanning governance-fact access: {}'.format(
            rel,
            int(exc.lineno or 1),
            str(exc.msg or 'syntax error'),
        )
    visitor = _ReferenceVisitor(state=state)
    visitor.visit(tree)
    return tuple(visitor.references), None


class _ReferenceVisitor(ast.NodeVisitor):
    def __init__(self, *, state: _GovernanceFactAccessModuleState) -> None:
        self.references: List[_Reference] = []
        self._seen: Set[Tuple[int, str, str]] = set()
        self._state = state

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

    def visit_Constant(self, node: ast.Constant) -> None:
        self._record_literal(node)
        self.generic_visit(node)

    def visit_Str(self, node: ast.AST) -> None:
        self._record_literal(node)
        self.generic_visit(node)

    def _record_literal(self, node: ast.AST) -> None:
        value = string_literal_value(node)
        if value is not None:
            self._record(node, token=value, kind='literal reference')

    def _record(self, node: ast.AST, *, token: str, kind: str) -> None:
        token_text = str(token or '').strip()
        if token_text in self._state.raw_reader_tokens:
            self._append(node, token=token_text, kind=f'raw payload reader {kind}')
            return
        if token_text in self._state.transport_writer_tokens:
            self._append(node, token=token_text, kind=f'transport writer {kind}')
            return
        if token_text in self._state.raw_materializer_tokens:
            self._append(node, token=token_text, kind=f'raw materializer {kind}')
            return
        if token_text in self._state.manifest_env_identifiers:
            self._append(node, token=token_text, kind=kind)
            return
        if token_text in self._state.manifest_env_names:
            self._append(node, token=token_text, kind=kind)
            return
        if kind == 'literal reference' and token_text in self._state.weak_field_tokens:
            self._append(node, token=token_text, kind='weak-field literal reference')

    def _append(self, node: ast.AST, *, token: str, kind: str) -> None:
        line = int(getattr(node, 'lineno', 1) or 1)
        key = (line, token, kind)
        if key in self._seen:
            return
        self._seen.add(key)
        self.references.append(_Reference(line=line, token=token, kind=kind))


def _collect_retired_transport_references(
    text: str,
    *,
    patterns: Tuple[Tuple[str, Pattern[str]], ...],
) -> Tuple[_Reference, ...]:
    references: List[_Reference] = []
    seen: Set[Tuple[int, str, str]] = set()
    if not patterns:
        return ()
    for line_number, line in enumerate(text.splitlines(), start=1):
        for token, pattern in patterns:
            if pattern.search(line) is None:
                continue
            key = (line_number, token, 'retired transport token')
            if key in seen:
                continue
            seen.add(key)
            references.append(
                _Reference(
                    line=line_number,
                    token=token,
                    kind='retired transport token',
                )
            )
    return tuple(references)


def _render_reference_issue(rel: str, reference: _Reference) -> str:
    if reference.kind == 'weak-field literal reference':
        return (
            f'{rel}:{reference.line} touches governance-fact {reference.kind} `{reference.token}`'
        )
    if reference.kind.startswith('transport writer '):
        return (
            f'{rel}:{reference.line} touches governance-fact {reference.kind} `{reference.token}`'
        )
    if reference.kind.startswith('raw payload reader '):
        return (
            f'{rel}:{reference.line} touches governance-fact {reference.kind} `{reference.token}`'
        )
    if reference.kind.startswith('raw materializer '):
        return (
            f'{rel}:{reference.line} touches governance-fact {reference.kind} `{reference.token}`'
        )
    return f'{rel}:{reference.line} touches governance-fact transport {reference.kind} `{reference.token}`'


def _render_retired_transport_issue(rel: str, reference: _Reference) -> str:
    return f'{rel}:{reference.line} touches retired governance-fact transport token `{reference.token}`'
