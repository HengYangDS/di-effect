"""Require explicit semantic review for vague module, symbol, and structured-key names."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import sys
from collections import Counter
from datetime import date
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.check_reporting import emit_check_usage
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_MODULE_ENTRIES,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_MODULE_TOKENS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_SCAN_PYTHON_ROOTS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_SKIP_PREFIXES,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_SKIP_SEGMENTS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_ENTRIES,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_KEYS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SCAN_PYTHON_ROOTS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SUFFIXES,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_ENTRIES,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_SCAN_PYTHON_ROOTS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_TOKENS,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import SemanticIdentifierModuleReview
from di_effect_tooling.repo.semantic_identifier_review_policy import (
    SemanticIdentifierStructuredKeyReview,
)
from di_effect_tooling.repo.semantic_identifier_review_policy import SemanticIdentifierSymbolReview

# ============================================================================
# Types and Constants
# ============================================================================


class ModuleCandidate(NamedTuple):
    """One Python module path that hit a reviewed naming bucket."""

    path: str
    tokens: Tuple[str, ...]


class SymbolCandidate(NamedTuple):
    """One public Python symbol that hit a reviewed naming bucket."""

    path: str
    symbol: str
    line: int
    tokens: Tuple[str, ...]


class StructuredKeyCandidate(NamedTuple):
    """One structured key literal that hit a reviewed exact-key or suffix bucket."""

    path: str
    key: str
    line: int
    suffixes: Tuple[str, ...]
    exact_keys: Tuple[str, ...]


# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
POLICY_REL_PATH = SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH
SCAN_PYTHON_ROOTS = SEMANTIC_IDENTIFIER_REVIEW_SCAN_PYTHON_ROOTS
MODULE_SCAN_PYTHON_ROOTS = SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS
STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS = (
    SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS
)
STRUCTURED_KEY_SCAN_PYTHON_ROOTS = SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SCAN_PYTHON_ROOTS
SYMBOL_SCAN_PYTHON_ROOTS = SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_SCAN_PYTHON_ROOTS
ALL_SCAN_PYTHON_ROOTS = tuple(
    dict.fromkeys(
        MODULE_SCAN_PYTHON_ROOTS
        + STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS
        + STRUCTURED_KEY_SCAN_PYTHON_ROOTS
        + SYMBOL_SCAN_PYTHON_ROOTS
    )
)
SKIP_PREFIXES = SEMANTIC_IDENTIFIER_REVIEW_SKIP_PREFIXES
SKIP_SEGMENTS = SEMANTIC_IDENTIFIER_REVIEW_SKIP_SEGMENTS
MODULE_REVIEW_TOKENS = SEMANTIC_IDENTIFIER_REVIEW_MODULE_TOKENS
STRUCTURED_KEY_REVIEW_EXACT_KEYS = SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_EXACT_KEYS
STRUCTURED_KEY_REVIEW_SUFFIXES = SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_SUFFIXES
SYMBOL_REVIEW_TOKENS = SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_TOKENS
MODULE_REVIEW_ENTRIES = SEMANTIC_IDENTIFIER_REVIEW_MODULE_ENTRIES
STRUCTURED_KEY_REVIEW_ENTRIES = SEMANTIC_IDENTIFIER_REVIEW_STRUCTURED_KEY_ENTRIES
SYMBOL_REVIEW_ENTRIES = SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_ENTRIES
COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS = (
    SEMANTIC_IDENTIFIER_REVIEW_COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS
)
IDENTIFIER_PART_RE = re.compile(r'[A-Z]+(?=[A-Z][a-z]|[0-9]|$)|[A-Z]?[a-z]+|[0-9]+')
IDENTIFIER_LITERAL_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
STRUCTURED_KEY_SELECTOR_ATTRIBUTE_NAMES = ('get', 'pop', 'setdefault')
STRUCTURED_KEY_SELECTOR_FUNCTION_ARG_INDEX = {
    '_event_field': 1,
    '_event_has': 1,
}

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Optional[Sequence[str]] = None) -> Tuple[SimpleNamespace, int]:
    """Parse CLI arguments."""
    tokens = list(argv or [])
    args = SimpleNamespace(
        changed_only=False,
        base=None,
        head=None,
        paths=[],
    )
    if any(token in {'-h', '--help'} for token in tokens):
        emit_check_usage(
            'Semantic identifier review',
            usage=(
                'python -m scripts.checks.check_semantic_identifier_review '
                '[--changed-only] [--base REF] [--head REF] [PATH ...]'
            ),
            description=(
                'Require reviewed semantics for vague module buckets, structured-key suffixes, '
                'and public identifier tokens.'
            ),
        )
        return args, 0

    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token in {'--base', '--head'}:
            if index + 1 >= len(tokens):
                emit_check_error(
                    'Semantic identifier review',
                    reason='missing value for option: {0}'.format(token),
                )
                return args, 2
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            else:
                args.head = value
            index += 2
            continue
        if token.startswith('-'):
            emit_check_error(
                'Semantic identifier review',
                reason='unsupported option: {0}'.format(token),
            )
            return args, 2
        args.paths.append(token)
        index += 1
    return args, 0


def _normalize_path(path: str) -> str:
    """Normalize one repo-relative path token."""
    rel = path.replace('\\', '/').strip()
    if rel.startswith('./'):
        return rel[2:]
    return rel


def _path_in_roots(path: str, roots: Sequence[str]) -> bool:
    """Return whether one repo-relative path is under configured scan roots."""
    normalized = _normalize_path(path)
    return any(normalized == root or normalized.startswith(f'{root}/') for root in roots)


def _should_skip_path(path: str) -> bool:
    """Return whether one repo-relative path is outside identifier review scope."""
    normalized = _normalize_path(path)
    if any(normalized == prefix or normalized.startswith(f'{prefix}/') for prefix in SKIP_PREFIXES):
        return True
    return any(part in SKIP_SEGMENTS for part in normalized.split('/'))


def _is_scannable_python_path(root: Path, rel: str) -> bool:
    """Return whether one path belongs to identifier review scope."""
    normalized = _normalize_path(rel)
    path = root / normalized
    return (
        path.is_file()
        and path.suffix.lower() == '.py'
        and _path_in_roots(normalized, ALL_SCAN_PYTHON_ROOTS)
        and not _should_skip_path(normalized)
    )


def _iter_default_targets(root: Path) -> Tuple[str, ...]:
    """Return default Python file targets for full-scan review."""
    collected: List[str] = []
    for rel_root in ALL_SCAN_PYTHON_ROOTS:
        scan_root = root / rel_root
        if not scan_root.exists():
            continue
        for path in scan_root.rglob('*.py'):
            rel = path.relative_to(root).as_posix()
            if _should_skip_path(rel):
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
) -> Tuple[Tuple[str, ...], bool]:
    """Resolve target files and whether the scope should validate the full review inventory."""
    if paths:
        normalized = []
        for path in paths:
            rel = _normalize_path(path)
            if not rel:
                continue
            if rel == POLICY_REL_PATH or _is_scannable_python_path(root, rel):
                normalized.append(rel)
        scoped = tuple(sorted(set(normalized)))
        if POLICY_REL_PATH in scoped:
            return _iter_default_targets(root), True
        return scoped, False

    if changed_only:
        base_ref = resolve_diff_base(root, base)
        changed = git_changed_files(root, base_ref, head)
        if changed is None:
            emit_check_notice(
                'Semantic identifier review',
                notice='unable to resolve git diff; falling back to full scan',
            )
            return _iter_default_targets(root), True
        normalized_changed = {_normalize_path(path) for path in changed if path}
        if POLICY_REL_PATH in normalized_changed:
            return _iter_default_targets(root), True
        targets = tuple(
            sorted(rel for rel in normalized_changed if _is_scannable_python_path(root, rel))
        )
        return targets, False

    return _iter_default_targets(root), True


def _identifier_parts(name: str) -> Tuple[str, ...]:
    """Split one identifier into normalized semantic parts."""
    parts: List[str] = []
    for segment in name.replace('-', '_').split('_'):
        if not segment:
            continue
        parts.extend(part.lower() for part in IDENTIFIER_PART_RE.findall(segment) if part)
    return tuple(parts)


def _module_candidate(path: str) -> Optional[ModuleCandidate]:
    """Return one module candidate when its stem hits reviewed bucket tokens."""
    stem = Path(path).stem.lstrip('_')
    parts = _identifier_parts(stem)
    tokens = tuple(token for token in MODULE_REVIEW_TOKENS if token in parts)
    if not tokens:
        return None
    return ModuleCandidate(path=_normalize_path(path), tokens=tokens)


def _collect_module_candidates(targets: Sequence[str]) -> Dict[str, ModuleCandidate]:
    """Collect reviewed module-bucket candidates from target files."""
    candidates: Dict[str, ModuleCandidate] = {}
    for rel in targets:
        if not _path_in_roots(rel, MODULE_SCAN_PYTHON_ROOTS):
            continue
        candidate = _module_candidate(rel)
        if candidate is not None:
            candidates[candidate.path] = candidate
    return candidates


def _collect_symbol_candidates(
    root: Path,
    targets: Sequence[str],
) -> Tuple[Dict[Tuple[str, str], SymbolCandidate], List[str]]:
    """Collect reviewed public symbol candidates from target files."""
    candidates: Dict[Tuple[str, str], SymbolCandidate] = {}
    issues: List[str] = []
    for rel in targets:
        if not _path_in_roots(rel, SYMBOL_SCAN_PYTHON_ROOTS):
            continue
        path = root / rel
        try:
            tree = ast.parse(path.read_text(encoding='utf-8-sig'))
        except SyntaxError as exc:
            issues.append(f'{rel}:{exc.lineno or 1}: unable to parse Python for identifier review')
            continue
        for node in tree.body:
            symbol_names: List[str] = []
            line_no = getattr(node, 'lineno', 1)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name.startswith('_'):
                    continue
                symbol_names.append(node.name)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets_to_scan = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets_to_scan:
                    if isinstance(target, ast.Name) and not target.id.startswith('_'):
                        symbol_names.append(target.id)
            for symbol in symbol_names:
                parts = _identifier_parts(symbol)
                tokens = tuple(token for token in SYMBOL_REVIEW_TOKENS if token in parts)
                if not tokens:
                    continue
                key = (rel, symbol)
                candidates[key] = SymbolCandidate(
                    path=rel,
                    symbol=symbol,
                    line=line_no,
                    tokens=tokens,
                )
    return candidates, issues


def _string_literal(node: ast.AST) -> Optional[str]:
    """Return one string literal value from an AST node."""
    value = getattr(node, 'value', None)
    if isinstance(value, str):
        return value
    legacy_value = getattr(node, '__dict__', {}).get('s')
    if isinstance(legacy_value, str):
        return legacy_value
    return None


def _collect_structured_key_candidates(
    root: Path,
    targets: Sequence[str],
) -> Tuple[Dict[Tuple[str, str], StructuredKeyCandidate], List[str]]:
    """Collect reviewed structured key suffix and exact-key candidates from target files."""
    candidates: Dict[Tuple[str, str], StructuredKeyCandidate] = {}
    issues: List[str] = []
    for rel in targets:
        if not (
            _path_in_roots(rel, STRUCTURED_KEY_SCAN_PYTHON_ROOTS)
            or _path_in_roots(rel, STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS)
        ):
            continue
        path = root / rel
        try:
            tree = ast.parse(path.read_text(encoding='utf-8-sig'))
        except SyntaxError as exc:
            issues.append(
                f'{rel}:{exc.lineno or 1}: unable to parse Python for structured key review'
            )
            continue
        if _path_in_roots(rel, STRUCTURED_KEY_SCAN_PYTHON_ROOTS):
            for node in ast.walk(tree):
                key_literal = _string_literal(node)
                if key_literal is None or not IDENTIFIER_LITERAL_RE.fullmatch(key_literal):
                    continue
                suffixes = tuple(
                    suffix
                    for suffix in STRUCTURED_KEY_REVIEW_SUFFIXES
                    if key_literal.endswith(suffix)
                )
                if not suffixes:
                    continue
                _merge_structured_key_candidate(
                    candidates,
                    path=rel,
                    key=key_literal,
                    line=getattr(node, 'lineno', 1),
                    suffixes=suffixes,
                    exact_keys=(),
                )
        if _path_in_roots(rel, STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS):
            for key_literal, line in _iter_structured_key_exact_literals(tree):
                exact_keys = tuple(
                    token for token in STRUCTURED_KEY_REVIEW_EXACT_KEYS if key_literal == token
                )
                if not exact_keys:
                    continue
                _merge_structured_key_candidate(
                    candidates,
                    path=rel,
                    key=key_literal,
                    line=line,
                    suffixes=(),
                    exact_keys=exact_keys,
                )
    return candidates, issues


def _merge_structured_key_candidate(
    candidates: Dict[Tuple[str, str], StructuredKeyCandidate],
    *,
    path: str,
    key: str,
    line: int,
    suffixes: Tuple[str, ...],
    exact_keys: Tuple[str, ...],
) -> None:
    """Merge one structured-key candidate into the path/key accumulator."""
    candidate_key = (path, key)
    existing = candidates.get(candidate_key)
    if existing is None:
        candidates[candidate_key] = StructuredKeyCandidate(
            path=path,
            key=key,
            line=line,
            suffixes=suffixes,
            exact_keys=exact_keys,
        )
        return
    candidates[candidate_key] = StructuredKeyCandidate(
        path=path,
        key=key,
        line=min(existing.line, line),
        suffixes=tuple(dict.fromkeys(existing.suffixes + suffixes)),
        exact_keys=tuple(dict.fromkeys(existing.exact_keys + exact_keys)),
    )


def _iter_structured_key_exact_literals(tree: ast.AST) -> List[Tuple[str, int]]:
    """Return exact-key candidates from dict keys, selectors, and literal collections."""
    literals: List[Tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key_node in node.keys:
                key_literal = _string_literal(key_node)
                if key_literal is None or not IDENTIFIER_LITERAL_RE.fullmatch(key_literal):
                    continue
                literals.append((key_literal, getattr(key_node, 'lineno', 1)))
            continue
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            for element in node.elts:
                key_literal = _string_literal(element)
                if key_literal is None or not IDENTIFIER_LITERAL_RE.fullmatch(key_literal):
                    continue
                literals.append((key_literal, getattr(element, 'lineno', 1)))
            continue
        if isinstance(node, ast.Subscript):
            key_literal = _subscript_string_literal(node)
            if key_literal is None or not IDENTIFIER_LITERAL_RE.fullmatch(key_literal):
                continue
            literals.append((key_literal, getattr(node, 'lineno', 1)))
            continue
        if not isinstance(node, ast.Call):
            continue
        key_literal = _structured_key_selector_literal(node)
        if key_literal is None or not IDENTIFIER_LITERAL_RE.fullmatch(key_literal):
            continue
        literals.append((key_literal, getattr(node, 'lineno', 1)))
    return literals


def _subscript_string_literal(node: ast.Subscript) -> Optional[str]:
    """Return one string literal value from a subscript selector."""
    slice_node = node.slice
    if hasattr(ast, 'Index') and isinstance(slice_node, ast.Index):  # pragma: no cover
        slice_node = slice_node.value
    return _string_literal(slice_node)


def _structured_key_selector_literal(node: ast.Call) -> Optional[str]:
    """Return one exact-key literal used by common mapping selector calls."""
    if isinstance(node.func, ast.Attribute):
        if node.func.attr not in STRUCTURED_KEY_SELECTOR_ATTRIBUTE_NAMES or not node.args:
            return None
        return _string_literal(node.args[0])
    if not isinstance(node.func, ast.Name):
        return None
    arg_index = STRUCTURED_KEY_SELECTOR_FUNCTION_ARG_INDEX.get(node.func.id)
    if arg_index is None or len(node.args) <= arg_index:
        return None
    return _string_literal(node.args[arg_index])


def _module_entry_map(
    entries: Sequence[SemanticIdentifierModuleReview],
) -> Dict[str, SemanticIdentifierModuleReview]:
    """Return module review entries keyed by path."""
    return {entry.path: entry for entry in entries}


def _today() -> date:
    """Return the current local date for compatibility sunset checks."""
    return datetime.now(tz=timezone.utc).astimezone().date()


def _module_import_path(path: str) -> str:
    """Convert one repo-relative module path into a dotted import path."""
    rel = Path(path).with_suffix('').as_posix()
    parts = rel.split('/')
    if 'src' in parts:
        return '.'.join(parts[parts.index('src') + 1 :])
    if parts and parts[0] == 'packages':
        return '.'.join(parts[1:])
    return '.'.join(parts)


def _active_change_path(root: Path, change_slug: str) -> Path:
    """Return the active OpenSpec change directory for one change slug."""
    return root / 'openspec' / 'changes' / change_slug


def _symbol_entry_map(
    entries: Sequence[SemanticIdentifierSymbolReview],
) -> Dict[Tuple[str, str], SemanticIdentifierSymbolReview]:
    """Return symbol review entries keyed by path and symbol."""
    return {(entry.path, entry.symbol): entry for entry in entries}


def _structured_key_entry_map(
    entries: Sequence[SemanticIdentifierStructuredKeyReview],
) -> Dict[Tuple[str, str], SemanticIdentifierStructuredKeyReview]:
    """Return structured-key review entries keyed by path and key literal."""
    return {(entry.path, entry.key): entry for entry in entries}


def _structured_key_issue_detail(candidate: StructuredKeyCandidate) -> str:
    """Return the review-hit detail text for one structured-key candidate."""
    if candidate.suffixes and not candidate.exact_keys:
        return 'unreviewed structured key suffix(es): {0}'.format(', '.join(candidate.suffixes))
    if candidate.exact_keys and not candidate.suffixes:
        return 'unreviewed structured key exact key(s): {0}'.format(', '.join(candidate.exact_keys))
    buckets = ['suffix:{0}'.format(suffix) for suffix in candidate.suffixes]
    buckets.extend('exact:{0}'.format(key) for key in candidate.exact_keys)
    return 'unreviewed structured key review bucket(s): {0}'.format(', '.join(buckets))


def _validate_module_reviews(
    root: Path,
    candidates: Dict[str, ModuleCandidate],
    *,
    target_paths: Sequence[str],
    full_scan: bool,
) -> List[str]:
    """Return module review coverage and staleness issues."""
    entry_map = _module_entry_map(MODULE_REVIEW_ENTRIES)
    issues: List[str] = []
    for path, candidate in sorted(candidates.items()):
        if path not in entry_map:
            issues.append(
                '{0}: unreviewed module naming bucket token(s): {1}'.format(
                    path,
                    ', '.join(candidate.tokens),
                )
            )
    scoped_paths = (
        set(entry_map) if full_scan else {path for path in target_paths if path in entry_map}
    )
    for path in sorted(scoped_paths):
        entry = entry_map[path]
        if not (root / path).is_file():
            issues.append(f'{path}: stale module review entry path not found')
            continue
        if path not in candidates:
            issues.append(f'{path}: stale module review entry no longer matches review tokens')
            continue
        if entry.decision != 'compatibility_surface':
            continue
        candidate_path = Path(path).with_name(entry.candidate).as_posix()
        if not (root / candidate_path).is_file():
            issues.append(
                f'{path}: compatibility surface candidate path not found: {candidate_path}'
            )
        today = _today()
        if entry.sunset and entry.sunset < today.isoformat():
            issues.append(f'{path}: compatibility surface sunset expired on {entry.sunset}')
            continue
        max_sunset = today + timedelta(days=COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS)
        if entry.sunset and entry.sunset > max_sunset.isoformat():
            issues.append(
                '{0}: compatibility surface sunset exceeds max window of {1} days: {2}'.format(
                    path,
                    COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS,
                    entry.sunset,
                )
            )
        if not _active_change_path(root, entry.change_slug).is_dir():
            issues.append(
                '{0}: compatibility surface change slug not found under openspec/changes: {1}'.format(
                    path,
                    entry.change_slug,
                )
            )
        for allowed_path in entry.allowed_legacy_import_paths:
            if not (root / allowed_path).is_file():
                issues.append(
                    '{0}: compatibility surface allowed legacy import path not found: {1}'.format(
                        path,
                        allowed_path,
                    )
                )
        notice_path = root / entry.notice_path
        if not notice_path.is_file():
            issues.append(
                f'{path}: compatibility surface notice path not found: {entry.notice_path}'
            )
            continue
        notice_text = notice_path.read_text(encoding='utf-8-sig')
        legacy_import = _module_import_path(path)
        missing_fragments = [
            fragment
            for fragment in (legacy_import, entry.canonical_import, entry.sunset)
            if fragment not in notice_text
        ]
        if missing_fragments:
            issues.append(
                '{0}: compatibility surface notice missing fragment(s) in {1}: {2}'.format(
                    path,
                    entry.notice_path,
                    ', '.join(missing_fragments),
                )
            )
    return issues


def _validate_symbol_reviews(
    root: Path,
    candidates: Dict[Tuple[str, str], SymbolCandidate],
    *,
    target_paths: Sequence[str],
    full_scan: bool,
) -> List[str]:
    """Return symbol review coverage and staleness issues."""
    entry_map = _symbol_entry_map(SYMBOL_REVIEW_ENTRIES)
    issues: List[str] = []
    for key, candidate in sorted(candidates.items()):
        if key not in entry_map:
            issues.append(
                '{0}:{1}:{2}: unreviewed symbol review token(s): {3}'.format(
                    candidate.path,
                    candidate.line,
                    candidate.symbol,
                    ', '.join(candidate.tokens),
                )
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
                f'{path}:{symbol}: stale symbol review entry no longer matches review tokens or symbol disappeared'
            )
    return issues


def _validate_structured_key_reviews(
    root: Path,
    candidates: Dict[Tuple[str, str], StructuredKeyCandidate],
    *,
    target_paths: Sequence[str],
    full_scan: bool,
) -> List[str]:
    """Return structured-key review coverage and staleness issues."""
    entry_map = _structured_key_entry_map(STRUCTURED_KEY_REVIEW_ENTRIES)
    issues: List[str] = []
    for key, candidate in sorted(candidates.items()):
        if key not in entry_map:
            issues.append(
                '{0}:{1}:{2}: {3}'.format(
                    candidate.path,
                    candidate.line,
                    candidate.key,
                    _structured_key_issue_detail(candidate),
                )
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
    """Collect identifier review issues for one scope."""
    issues: List[str] = []
    module_candidates = _collect_module_candidates(targets)
    structured_key_candidates, structured_key_parse_issues = _collect_structured_key_candidates(
        root,
        targets,
    )
    symbol_candidates, parse_issues = _collect_symbol_candidates(root, targets)
    issues.extend(structured_key_parse_issues)
    issues.extend(parse_issues)
    issues.extend(
        _validate_module_reviews(
            root,
            module_candidates,
            target_paths=targets,
            full_scan=full_scan,
        )
    )
    issues.extend(
        _validate_structured_key_reviews(
            root,
            structured_key_candidates,
            target_paths=targets,
            full_scan=full_scan,
        )
    )
    issues.extend(
        _validate_symbol_reviews(
            root,
            symbol_candidates,
            target_paths=targets,
            full_scan=full_scan,
        )
    )
    return issues


def _render_summary() -> str:
    """Render one compact review inventory summary detail."""
    module_decisions = Counter(entry.decision for entry in MODULE_REVIEW_ENTRIES)
    structured_key_decisions = Counter(entry.decision for entry in STRUCTURED_KEY_REVIEW_ENTRIES)
    symbol_decisions = Counter(entry.decision for entry in SYMBOL_REVIEW_ENTRIES)
    module_tail = ', '.join(
        f'{decision}={module_decisions[decision]}' for decision in sorted(module_decisions)
    )
    structured_key_tail = ', '.join(
        '{0}={1}'.format(decision, structured_key_decisions[decision])
        for decision in sorted(structured_key_decisions)
    )
    symbol_tail = ', '.join(
        f'{decision}={symbol_decisions[decision]}' for decision in sorted(symbol_decisions)
    )
    return 'modules={0} ({1}); structured_keys={2} ({3}); symbols={4} ({5})'.format(
        len(MODULE_REVIEW_ENTRIES),
        module_tail or 'none',
        len(STRUCTURED_KEY_REVIEW_ENTRIES),
        structured_key_tail or 'none',
        len(SYMBOL_REVIEW_ENTRIES),
        symbol_tail or 'none',
    )


def _run(args: SimpleNamespace) -> int:
    """Execute identifier semantic review."""
    root = repo_root()
    targets, full_scan = _resolve_targets(
        root,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
        paths=tuple(args.paths),
    )
    if bool(args.changed_only) and not full_scan and not targets:
        emit_check_skip('Semantic identifier review', reason='no relevant files changed')
        return 0
    issues = _collect_issues(root, targets=targets, full_scan=full_scan)
    if issues:
        emit_check_failure_report('Semantic identifier review', issues=issues)
        return 1
    emit_check_success('Semantic identifier review', detail=_render_summary())
    return 0


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code
    return _run(args)


if __name__ == '__main__':
    raise SystemExit(main())
