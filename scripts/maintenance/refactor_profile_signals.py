"""Profile and structural signal helpers for refactor opportunity discovery."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import re
from collections import defaultdict
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from scripts.maintenance import refactor_structural_signals as structural_signals

# ============================================================================
# Config
# ============================================================================

PYTHON_PROFILE_PREFIXES: Tuple[str, ...] = (
    'packages/',
    'scripts/',
    'tools/',
    'skills/',
    'examples/',
    'tests/',
)
NON_SNAKE_RE = re.compile(r'^[a-z][a-z0-9_]*$')
DEPRECATED_MARKER_RE = re.compile(
    r'\b(deprecated|legacy|compatibility\s+shim|compat\s+shim|shim\s+layer|re-?export)\b',
    flags=re.IGNORECASE,
)
GENERIC_FRAGMENTATION_STEMS = {
    '__init__',
    'adapters',
    'api',
    'app',
    'base',
    'cli',
    'common',
    'config',
    'constants',
    'core',
    'helpers',
    'index',
    'main',
    'models',
    'providers',
    'registry',
    'runtime',
    'types',
    'utils',
}
DRY_MIN_BODY_LINES = 5
DRY_MIN_BODY_CHARS = 120
SEMANTIC_MIN_FUNCTION_LINES = 6
GENERIC_SYMBOL_NAMES = {
    'build',
    'check',
    'cli',
    'execute',
    'main',
    'parse',
    'register',
    'run',
    'sync',
    'validate',
}
IR_STEM_HINTS = {
    'pipeline',
    'schema',
    'spec',
    'normalize',
    'planner',
    'plan',
    'graph',
    'ir',
}

# ============================================================================
# Helpers
# ============================================================================


def _collect_python_profiles(
    root: Path,
    *,
    classify_domain: Callable[[str], str],
    to_repo_relative: Callable[[Path, Path], str],
) -> List[Dict[str, object]]:
    """Collect structural profiles for Python modules."""
    profiles: List[Dict[str, object]] = []
    for path in iter_repo_paths_by_suffix(root, suffixes=('.py',)):
        rel = to_repo_relative(root, path)
        if not rel:
            continue
        if rel.startswith('var/'):
            continue
        if not rel.startswith(PYTHON_PROFILE_PREFIXES):
            continue
        try:
            text = read_text(path, encoding='utf-8', errors='replace')
        except OSError:
            continue
        lines = text.splitlines()
        loc = len(lines)
        deprecated_hits = len(DEPRECATED_MARKER_RE.findall(text))
        profile = {
            'path': rel,
            'domain': classify_domain(rel),
            'loc': loc,
            'deprecated_hits': deprecated_hits,
            'functions': 0,
            'classes': 0,
            'public_defs': 0,
            'assignments': 0,
            'alias_assignments': 0,
            'imports': 0,
            'has_all': False,
            'import_only': False,
            'function_bodies': [],
            'semantic_signatures': [],
            'public_names': [],
            'import_modules': [],
            'branch_count': 0,
            'max_function_branches': 0,
        }
        try:
            tree = ast.parse(text)
        except SyntaxError:
            profiles.append(profile)
            continue

        import_only = True
        body_payloads: List[Dict[str, object]] = []
        semantic_payloads: List[Dict[str, object]] = []
        import_modules: Set[str] = set()
        import_bindings: Set[str] = set()
        public_names: List[str] = []
        profile['branch_count'] = _count_branch_nodes(tree)
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                profile['imports'] = int(profile['imports']) + 1
                import_modules.update(_extract_import_modules(node))
                import_bindings.update(_extract_import_bindings(node))
                continue
            if _is_docstring_expr(node):
                continue
            if _is_all_assignment(node):
                profile['has_all'] = True
                continue
            import_only = False
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                profile['assignments'] = int(profile['assignments']) + 1
                if _is_import_alias_assignment(node=node, import_bindings=import_bindings):
                    profile['alias_assignments'] = int(profile['alias_assignments']) + 1
                continue
            for definition in _iter_module_level_definitions(node):
                if isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    profile['functions'] = int(profile['functions']) + 1
                    if not str(definition.name).startswith('_'):
                        profile['public_defs'] = int(profile['public_defs']) + 1
                        public_names.append(str(definition.name))
                    payload = _function_body_payload(node=definition, lines=lines)
                    if payload is not None:
                        body_payloads.append(payload)
                        profile['max_function_branches'] = max(
                            int(profile['max_function_branches'] or 0),
                            int(payload.get('branch_count') or 0),
                        )
                    semantic_payload = _function_semantic_payload(node=definition, lines=lines)
                    if semantic_payload is not None:
                        semantic_payloads.append(semantic_payload)
                    continue
                if isinstance(definition, ast.ClassDef):
                    profile['classes'] = int(profile['classes']) + 1
                    if not str(definition.name).startswith('_'):
                        profile['public_defs'] = int(profile['public_defs']) + 1
                        public_names.append(str(definition.name))
        profile['import_only'] = import_only and int(profile['imports']) > 0
        profile['function_bodies'] = body_payloads
        profile['semantic_signatures'] = semantic_payloads
        profile['import_modules'] = sorted(import_modules)
        profile['public_names'] = sorted(set(public_names))
        profiles.append(profile)
    return profiles


def _iter_module_level_definitions(node: ast.AST) -> Iterable[ast.AST]:
    """Yield module-level defs, including defs nested in top-level control wrappers."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        yield node
        return

    child_nodes: List[ast.AST] = []
    if isinstance(node, ast.If):
        child_nodes.extend(node.body)
        child_nodes.extend(node.orelse)
    elif isinstance(node, ast.Try):
        child_nodes.extend(node.body)
        child_nodes.extend(node.orelse)
        child_nodes.extend(node.finalbody)
        for handler in node.handlers:
            child_nodes.extend(handler.body)
    elif isinstance(node, ast.With):
        child_nodes.extend(node.body)
    else:
        async_with_type = getattr(ast, 'AsyncWith', None)
        if async_with_type is not None and isinstance(node, async_with_type):
            child_nodes.extend(node.body)
        else:
            match_type = getattr(ast, 'Match', None)
            if match_type is not None and isinstance(node, match_type):
                for case in node.cases:
                    child_nodes.extend(case.body)

    for child in child_nodes:
        for nested in _iter_module_level_definitions(child):
            yield nested


def _is_docstring_expr(node: ast.AST) -> bool:
    """Return true when node is a module docstring expression."""
    if not isinstance(node, ast.Expr):
        return False
    value = node.value
    constant_type = getattr(ast, 'Constant', None)
    if constant_type is not None and isinstance(value, constant_type):
        return isinstance(getattr(value, 'value', None), str)
    str_type = getattr(ast, 'Str', None)
    return str_type is not None and isinstance(value, str_type)


def _is_all_assignment(node: ast.AST) -> bool:
    """Return true when node assigns to __all__ only."""
    targets: List[ast.AST] = []
    if isinstance(node, ast.Assign):
        targets = list(node.targets)
    elif isinstance(node, ast.AnnAssign):
        targets = [node.target]
    if not targets:
        return False
    normalized: List[str] = []
    for target in targets:
        if isinstance(target, ast.Name):
            normalized.append(str(target.id))
    return bool(normalized) and all(name == '__all__' for name in normalized)


def _function_body_payload(*, node: ast.AST, lines: Sequence[str]) -> Optional[Dict[str, object]]:
    """Build duplicate-detection payload for a top-level function body."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    if not node.body:
        return None
    body_start = getattr(node.body[0], 'lineno', getattr(node, 'lineno', 1))
    body_end = _node_end_lineno(node, fallback=len(lines))
    if body_end < body_start:
        return None
    body_lines = list(lines[body_start - 1 : body_end])
    normalized_parts: List[str] = []
    for line in body_lines:
        segment = line.split('#', 1)[0]
        token = ''.join(ch for ch in segment if not ch.isspace())
        if token:
            normalized_parts.append(token)
    if not normalized_parts:
        return None
    normalized_body = '\n'.join(normalized_parts)
    body_line_count = max(0, body_end - body_start + 1)
    if body_line_count < DRY_MIN_BODY_LINES:
        return None
    if len(normalized_body) < DRY_MIN_BODY_CHARS:
        return None
    digest = hashlib.sha1(normalized_body.encode('utf-8')).hexdigest()
    return {
        'digest': digest,
        'body_lines': body_line_count,
        'name': str(node.name),
        'branch_count': _count_branch_nodes(node),
    }


def _function_semantic_payload(
    *, node: ast.AST, lines: Sequence[str]
) -> Optional[Dict[str, object]]:
    """Build semantic-signature payload for cross-file structural clone detection."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    if not node.body:
        return None
    start = getattr(node, 'lineno', 1)
    end = _node_end_lineno(node, fallback=len(lines))
    line_count = max(0, end - start + 1)
    if line_count < SEMANTIC_MIN_FUNCTION_LINES:
        return None
    semantic_tokens: List[str] = []
    for child in ast.walk(node):
        token = _semantic_ast_token(child)
        if token:
            semantic_tokens.append(token)
    if len(semantic_tokens) < 24:
        return None
    digest_input = '|'.join(semantic_tokens)
    digest = hashlib.sha1(digest_input.encode('utf-8')).hexdigest()
    return {
        'digest': digest,
        'line_count': line_count,
        'branch_count': _count_branch_nodes(node),
        'name': str(getattr(node, 'name', '') or ''),
    }


def _semantic_ast_token(node: ast.AST) -> Optional[str]:
    """Return canonical semantic token for one AST node."""
    if isinstance(node, ast.Name):
        return 'Name'
    if isinstance(node, ast.Constant):
        value = getattr(node, 'value', None)
        return 'Constant:{0}'.format(type(value).__name__)
    if isinstance(node, ast.Attribute):
        return 'Attribute:{0}'.format(str(getattr(node, 'attr', '') or ''))
    if isinstance(node, ast.Call):
        target = getattr(node, 'func', None)
        if isinstance(target, ast.Name):
            return 'Call:{0}'.format(str(target.id))
        if isinstance(target, ast.Attribute):
            return 'CallAttr:{0}'.format(str(getattr(target, 'attr', '') or ''))
        return 'Call'
    if isinstance(node, ast.BinOp):
        return 'BinOp:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.BoolOp):
        return 'BoolOp:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.Compare):
        names = [type(op).__name__ for op in getattr(node, 'ops', [])]
        if names:
            return 'Compare:{0}'.format(','.join(names))
    if isinstance(node, ast.UnaryOp):
        return 'UnaryOp:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.Assign):
        return 'Assign'
    if isinstance(node, ast.AnnAssign):
        return 'AnnAssign'
    if isinstance(node, ast.AugAssign):
        return 'AugAssign:{0}'.format(type(node.op).__name__)
    if isinstance(node, ast.Return):
        return 'Return'
    if isinstance(node, ast.For):
        return 'For'
    if isinstance(node, ast.While):
        return 'While'
    if isinstance(node, ast.If):
        return 'If'
    if isinstance(node, ast.Try):
        return 'Try'
    if isinstance(node, ast.With):
        return 'With'
    if isinstance(node, ast.AsyncWith):
        return 'AsyncWith'
    if isinstance(node, ast.ListComp):
        return 'ListComp'
    if isinstance(node, ast.DictComp):
        return 'DictComp'
    if isinstance(node, ast.SetComp):
        return 'SetComp'
    if isinstance(node, ast.GeneratorExp):
        return 'GeneratorExp'
    if isinstance(node, ast.Subscript):
        return 'Subscript'
    if isinstance(node, ast.keyword):
        return 'Keyword'
    return type(node).__name__


def _extract_import_modules(node: ast.AST) -> List[str]:
    """Extract canonical module tokens from import nodes."""
    modules: Set[str] = set()
    if isinstance(node, ast.Import):
        for alias in node.names:
            name = str(getattr(alias, 'name', '') or '').strip()
            if name:
                modules.add(name)
    elif isinstance(node, ast.ImportFrom):
        module = str(getattr(node, 'module', '') or '').strip()
        if module:
            modules.add(module)
        for alias in node.names:
            alias_name = str(getattr(alias, 'name', '') or '').strip()
            if module and alias_name:
                modules.add('{0}.{1}'.format(module, alias_name))
    return sorted(modules)


def _extract_import_bindings(node: ast.AST) -> List[str]:
    """Extract bound symbol names introduced by an import statement."""
    names: List[str] = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            raw_name = str(getattr(alias, 'name', '') or '').strip()
            as_name = str(getattr(alias, 'asname', '') or '').strip()
            if as_name:
                names.append(as_name)
                continue
            if raw_name:
                names.append(raw_name.split('.', 1)[0])
    elif isinstance(node, ast.ImportFrom):
        for alias in node.names:
            raw_name = str(getattr(alias, 'name', '') or '').strip()
            as_name = str(getattr(alias, 'asname', '') or '').strip()
            if as_name:
                names.append(as_name)
            elif raw_name:
                names.append(raw_name)
    return [name for name in names if name]


def _assignment_value_name(value: ast.AST) -> Optional[str]:
    """Return referenced symbol name for simple alias assignment values."""
    if isinstance(value, ast.Name):
        name = str(getattr(value, 'id', '') or '').strip()
        return name or None
    if isinstance(value, ast.Attribute):
        cursor = value
        while isinstance(cursor, ast.Attribute):
            cursor = cursor.value
        if isinstance(cursor, ast.Name):
            name = str(getattr(cursor, 'id', '') or '').strip()
            return name or None
    return None


def _is_import_alias_assignment(*, node: ast.AST, import_bindings: Set[str]) -> bool:
    """Return True when assignment aliases an imported symbol/module binding."""
    if isinstance(node, (ast.Assign, ast.AnnAssign)):
        value = node.value
    else:
        return False
    if value is None:
        return False
    ref = _assignment_value_name(value)
    return bool(ref and ref in import_bindings)


def _count_branch_nodes(node: ast.AST) -> int:
    """Count branch/control-flow nodes as a lightweight complexity signal."""
    branch_nodes = (
        ast.If,
        ast.For,
        ast.AsyncFor,
        ast.While,
        ast.Try,
        ast.With,
        ast.AsyncWith,
        ast.BoolOp,
    )
    match_type = getattr(ast, 'Match', None)
    if match_type is not None:
        branch_nodes = (*branch_nodes, match_type)
    return sum(1 for child in ast.walk(node) if isinstance(child, branch_nodes))


def _node_end_lineno(node: ast.AST, *, fallback: int) -> int:
    """Return safe end line for an AST node."""
    end = getattr(node, 'end_lineno', None)
    if isinstance(end, int) and end >= 1:
        return end
    fallback_limit = max(fallback, 1)
    max_lineno = 0
    for child in ast.walk(node):
        child_end = getattr(child, 'end_lineno', None)
        if isinstance(child_end, int) and child_end >= 1:
            max_lineno = max(max_lineno, child_end)
            continue
        child_lineno = getattr(child, 'lineno', None)
        if isinstance(child_lineno, int) and child_lineno >= 1:
            max_lineno = max(max_lineno, child_lineno)
    if max_lineno >= 1:
        return min(max_lineno, fallback_limit)
    lineno = getattr(node, 'lineno', 1)
    if not isinstance(lineno, int) or lineno < 1:
        lineno = 1
    return min(max(lineno, 1), fallback_limit)


def _collect_dry_duplicate_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect DRY duplicate-function-body signals."""
    return _collect_structural_family_signals(
        profiles,
        collector_name='collect_dry_duplicate_signals',
    )


def _collect_semantic_clone_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect cross-file semantic-clone clusters for abstraction/unification opportunities."""
    return _collect_structural_family_signals(
        profiles,
        collector_name='collect_semantic_clone_signals',
    )


def _collect_solid_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect SOLID/SRP structural signals for oversized responsibility surfaces."""
    return _collect_structural_family_signals(
        profiles,
        collector_name='collect_solid_signals',
    )


def _collect_shim_reexport_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect no-deprecated/no-shim signals."""
    return _collect_structural_family_signals(
        profiles,
        collector_name='collect_shim_reexport_signals',
    )


def _collect_structural_family_signals(
    profiles: Sequence[Dict[str, object]],
    *,
    collector_name: str,
) -> List[Dict[str, object]]:
    """Dispatch one structural-signal collector by function name."""
    collector = getattr(structural_signals, collector_name, None)
    if not callable(collector):
        return []
    return list(collector(profiles))


def _collect_mece_fragmentation_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect MECE fragmentation signals for convergent substrate candidates."""
    by_stem: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        stem = Path(path).stem
        token = stem.lower()
        if len(token) < 4 or token in GENERIC_FRAGMENTATION_STEMS:
            continue
        by_stem[token].append(profile)

    signals: List[Dict[str, object]] = []
    for stem, rows in sorted(by_stem.items(), key=lambda item: item[0]):
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        if len(files) < 4 or len(domains) < 2:
            continue
        score = min(30, 8 + len(files) + max(0, len(domains) - 1) * 3)
        signals.append(
            {
                'key': '__domain__/core-architecture/mece-fragmentation/{0}'.format(stem),
                'path': None,
                'domain': 'core-architecture',
                'signal': 'mece_fragmentation',
                'score': score,
                'destructive_candidate': len(files) >= 8,
                'details': {
                    'stem': stem,
                    'file_count': len(files),
                    'domain_count': len(domains),
                    'sample_files': files[:8],
                    'domains': domains,
                },
                'action': 'unify-shared-substrate',
            }
        )
    return signals


def _collect_interface_fragmentation_signals(
    profiles: Sequence[Dict[str, object]],
    *,
    classify_domain: Callable[[str], str],
) -> List[Dict[str, object]]:
    """Collect repeated public API symbol fragmentation (abstraction candidates)."""
    by_symbol: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        names = profile.get('public_names')
        if not isinstance(names, list):
            continue
        domain = str(profile.get('domain') or classify_domain(path))
        for raw in names:
            name = str(raw or '').strip()
            token = name.lower()
            if len(token) < 6:
                continue
            if token in GENERIC_SYMBOL_NAMES:
                continue
            by_symbol[token].append({'path': path, 'domain': domain})

    path_buckets: Dict[str, Dict[str, object]] = {}
    for symbol, rows in sorted(by_symbol.items(), key=lambda item: item[0]):
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        if len(files) < 3 or len(domains) < 2:
            continue
        for path in files:
            bucket = path_buckets.get(path)
            if bucket is None:
                bucket = {
                    'path': path,
                    'domain': classify_domain(path),
                    'symbol_count': 0,
                    'max_file_count': 0,
                    'max_domain_count': 0,
                    'sample_symbols': [],
                    'sample_paths': [],
                }
                path_buckets[path] = bucket
            bucket['symbol_count'] = int(bucket.get('symbol_count') or 0) + 1
            bucket['max_file_count'] = max(int(bucket.get('max_file_count') or 0), len(files))
            bucket['max_domain_count'] = max(int(bucket.get('max_domain_count') or 0), len(domains))
            sample_symbols = {str(item) for item in bucket.get('sample_symbols', [])}
            sample_symbols.add(symbol)
            bucket['sample_symbols'] = sorted(sample_symbols)[:8]
            sample_paths = {str(item) for item in bucket.get('sample_paths', [])}
            sample_paths.update(files[:8])
            bucket['sample_paths'] = sorted(sample_paths)[:8]

    signals: List[Dict[str, object]] = []
    for path, bucket in sorted(path_buckets.items(), key=lambda item: item[0]):
        symbol_count = int(bucket.get('symbol_count') or 0)
        max_file_count = int(bucket.get('max_file_count') or 0)
        max_domain_count = int(bucket.get('max_domain_count') or 0)
        score = min(
            26,
            8 + symbol_count * 2 + max_file_count + max(0, max_domain_count - 1) * 2,
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(bucket.get('domain') or classify_domain(path)),
                'signal': 'interface_fragmentation',
                'score': score,
                'destructive_candidate': (
                    max_file_count >= 8 and max_domain_count >= 3 and symbol_count >= 2
                ),
                'details': {
                    'symbol_count': symbol_count,
                    'max_file_count': max_file_count,
                    'max_domain_count': max_domain_count,
                    'sample_symbols': list(bucket.get('sample_symbols') or []),
                    'sample_paths': list(bucket.get('sample_paths') or []),
                },
                'action': 'unify-shared-substrate',
            }
        )
    return signals


def _collect_ir_substrate_signals(
    profiles: Sequence[Dict[str, object]],
    *,
    classify_domain: Callable[[str], str],
) -> List[Dict[str, object]]:
    """Collect IR substrate opportunities from cross-domain pipeline/schema surfaces."""
    by_hint: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        stem = Path(path).stem.lower()
        matched = [hint for hint in IR_STEM_HINTS if hint in stem]
        if not matched:
            continue
        entry = {
            'path': path,
            'domain': str(profile.get('domain') or classify_domain(path)),
            'loc': int(profile.get('loc') or 0),
        }
        for hint in matched:
            by_hint[hint].append(entry)

    signals: List[Dict[str, object]] = []
    for hint, rows in sorted(by_hint.items(), key=lambda item: item[0]):
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        max_loc = max(int(item.get('loc') or 0) for item in rows)
        if len(files) < 3 or len(domains) < 2:
            continue
        score = min(28, 8 + len(files) + len(domains) * 2 + max(0, (max_loc - 180) // 120))
        signals.append(
            {
                'key': '__domain__/core-architecture/ir-substrate/{0}'.format(hint),
                'path': None,
                'domain': 'core-architecture',
                'signal': 'ir_substrate_candidate',
                'score': score,
                'destructive_candidate': len(files) >= 6 and len(domains) >= 3,
                'details': {
                    'hint': hint,
                    'file_count': len(files),
                    'domain_count': len(domains),
                    'max_loc': max_loc,
                    'sample_files': files[:8],
                    'domains': domains,
                },
                'action': 'introduce-ir-substrate',
            }
        )
    return signals


def _collect_rust_offload_signals(
    profiles: Sequence[Dict[str, object]],
    *,
    classify_domain: Callable[[str], str],
) -> List[Dict[str, object]]:
    """Collect Python hotspots suitable for Rust offload pilot."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path or not path.startswith('packages/'):
            continue
        loc = int(profile.get('loc') or 0)
        branch_count = int(profile.get('branch_count') or 0)
        max_function_branches = int(profile.get('max_function_branches') or 0)
        functions = int(profile.get('functions') or 0)
        deprecated_hits = int(profile.get('deprecated_hits') or 0)
        if deprecated_hits > 0:
            continue
        if loc < 260 or functions < 6:
            continue
        if max_function_branches < 16 and (branch_count < 45 or functions < 10):
            continue
        score = min(
            26,
            8
            + max(0, (loc - 220) // 80)
            + max(0, (max_function_branches - 12) // 2)
            + branch_count // 40,
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(profile.get('domain') or classify_domain(path)),
                'signal': 'rust_offload_candidate',
                'score': score,
                'destructive_candidate': loc >= 420 and max_function_branches >= 24,
                'details': {
                    'loc': loc,
                    'branch_count': branch_count,
                    'max_function_branches': max_function_branches,
                    'functions': functions,
                },
                'action': 'pilot-rust-offload',
            }
        )
    return signals


def _collect_layer_boundary_signals(
    profiles: Sequence[Dict[str, object]],
    *,
    classify_domain: Callable[[str], str],
    module_matches_prefix: Callable[[str, str], bool],
) -> List[Dict[str, object]]:
    """Collect cross-layer dependency violations (boundary hardening opportunities)."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        modules = profile.get('import_modules')
        if not isinstance(modules, list):
            continue
        violations: Set[str] = set()
        for module in modules:
            token = str(module or '')
            if not token:
                continue
            if path.startswith('packages/') and module_matches_prefix(token, 'scripts'):
                violations.add('packages-imports-scripts')
            if path.startswith('packages/') and module_matches_prefix(token, 'tests'):
                violations.add('packages-imports-tests')
            if path.startswith(('scripts/', 'tools/', 'skills/')) and module_matches_prefix(
                token, 'tests'
            ):
                violations.add('runtime-imports-tests')
        if not violations:
            continue
        score = min(24, 8 + len(violations) * 4 + len(modules) // 6)
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(profile.get('domain') or classify_domain(path)),
                'signal': 'layer_boundary_violation',
                'score': score,
                'destructive_candidate': len(violations) >= 2 and score >= 18,
                'details': {
                    'violations': sorted(violations),
                    'sample_imports': sorted(str(item) for item in modules[:8]),
                },
                'action': 'stabilize-boundary',
            }
        )
    return signals


def _module_matches_prefix(module: str, prefix: str) -> bool:
    """Return true when module token maps to a layer prefix."""
    normalized = module.strip('.')
    return (
        normalized == prefix
        or normalized.startswith(prefix + '.')
        or ('.' + prefix + '.') in normalized
    )


def _collect_style_drift_signals(
    profiles: Sequence[Dict[str, object]],
    *,
    classify_domain: Callable[[str], str],
) -> List[Dict[str, object]]:
    """Collect naming-style drift signals by directory."""
    stems_by_dir: Dict[str, List[str]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if '/' not in path:
            continue
        directory = path.rsplit('/', 1)[0]
        stem = Path(path).stem
        stems_by_dir[directory].append(stem)

    signals: List[Dict[str, object]] = []
    for directory, stems in sorted(stems_by_dir.items(), key=lambda item: item[0]):
        total = len(stems)
        if total < 8:
            continue
        non_snake = [stem for stem in stems if NON_SNAKE_RE.match(stem) is None]
        if len(non_snake) < 2:
            continue
        ratio = len(non_snake) / float(total)
        if ratio < 0.20:
            continue
        score = min(20, 6 + len(non_snake) * 2 + int(ratio * 10))
        target = '{0}/**/*.py'.format(directory)
        signals.append(
            {
                'key': '__dir__/{0}'.format(directory),
                'path': target,
                'domain': classify_domain(directory),
                'signal': 'style_drift',
                'score': score,
                'destructive_candidate': False,
                'details': {
                    'directory': directory,
                    'total_files': total,
                    'non_snake_files': len(non_snake),
                    'non_snake_ratio': round(ratio, 3),
                    'sample_stems': sorted(non_snake)[:8],
                },
                'action': 'normalize-module-layout',
            }
        )
    return signals
