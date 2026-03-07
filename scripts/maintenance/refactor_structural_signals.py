"""Internal structural signal collectors for refactor opportunities."""

# ============================================================================
# Imports
# ============================================================================

from collections import defaultdict
from typing import Dict
from typing import List
from typing import Sequence

# ============================================================================
# Config
# ============================================================================

DOMAIN_RULES = [
    (('packages/',), 'core-architecture'),
    (('scripts/', 'tests/'), 'quality-gates'),
    (('docs/', 'rules/'), 'docs-governance'),
    (('tools/mcp/',), 'mcp-profile'),
    (('skills/',), 'skills-platform'),
    (('examples/',), 'feature-delivery'),
]

# ============================================================================
# Helpers
# ============================================================================


def _normalize_path(value: str) -> str:
    """Normalize path separators and trim."""
    return value.replace('\\', '/').lstrip('./').strip()


def _classify_domain(path: str) -> str:
    """Classify domain from path prefix rules."""
    normalized = _normalize_path(path)
    if not normalized:
        return 'feature-delivery'
    for prefixes, domain in DOMAIN_RULES:
        if normalized.startswith(prefixes):
            return domain
    return 'feature-delivery'


def _collect_dry_duplicate_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect DRY duplicate-function-body signals."""
    groups: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        domain = str(profile.get('domain') or _classify_domain(path))
        payloads = profile.get('function_bodies')
        if not isinstance(payloads, list):
            continue
        for payload in payloads:
            if not isinstance(payload, dict):
                continue
            digest = str(payload.get('digest') or '')
            if not digest:
                continue
            groups[digest].append(
                {
                    'path': path,
                    'domain': domain,
                    'body_lines': int(payload.get('body_lines') or 0),
                    'name': str(payload.get('name') or ''),
                }
            )

    path_buckets: Dict[str, Dict[str, object]] = {}
    for rows in groups.values():
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        if len(files) < 2:
            continue
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        max_body_lines = max(int(item.get('body_lines') or 0) for item in rows)
        if len(files) == 2 and max_body_lines < 12:
            continue
        function_names = sorted({str(item.get('name') or '') for item in rows if item.get('name')})
        for path in files:
            bucket = path_buckets.get(path)
            if bucket is None:
                bucket = {
                    'path': path,
                    'domain': _classify_domain(path),
                    'group_count': 0,
                    'max_group_size': 0,
                    'max_body_lines': 0,
                    'domain_span': 0,
                    'sample_paths': [],
                    'sample_functions': [],
                }
                path_buckets[path] = bucket
            bucket['group_count'] = int(bucket.get('group_count') or 0) + 1
            bucket['max_group_size'] = max(int(bucket.get('max_group_size') or 0), len(files))
            bucket['max_body_lines'] = max(int(bucket.get('max_body_lines') or 0), max_body_lines)
            bucket['domain_span'] = max(int(bucket.get('domain_span') or 0), len(domains))
            sample_paths = {str(value) for value in bucket.get('sample_paths', [])}
            sample_paths.update(files[:6])
            bucket['sample_paths'] = sorted(sample_paths)[:6]
            sample_functions = {str(value) for value in bucket.get('sample_functions', [])}
            sample_functions.update(function_names[:6])
            bucket['sample_functions'] = sorted(sample_functions)[:6]

    signals: List[Dict[str, object]] = []
    for path, bucket in sorted(path_buckets.items(), key=lambda item: item[0]):
        group_count = int(bucket.get('group_count') or 0)
        max_group_size = int(bucket.get('max_group_size') or 0)
        max_body_lines = int(bucket.get('max_body_lines') or 0)
        domain_span = int(bucket.get('domain_span') or 0)
        score = min(
            34,
            8 + group_count * 3 + max_group_size + max(0, (max_body_lines - 8) // 8),
        )
        action = (
            'unify-shared-substrate'
            if max_group_size >= 4 and domain_span >= 2
            else 'extract-shared-kernel'
        )
        destructive = max_group_size >= 5 or (
            action == 'unify-shared-substrate' and group_count >= 2
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(bucket.get('domain') or _classify_domain(path)),
                'signal': 'dry_duplicate_logic',
                'score': score,
                'destructive_candidate': destructive,
                'details': {
                    'group_count': group_count,
                    'duplicate_group_size': max_group_size,
                    'max_body_lines': max_body_lines,
                    'domain_span': domain_span,
                    'sample_paths': list(bucket.get('sample_paths') or []),
                    'sample_functions': list(bucket.get('sample_functions') or []),
                },
                'action': action,
            }
        )
    return signals


def _collect_semantic_clone_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect cross-file semantic-clone clusters for abstraction/unification opportunities."""
    groups: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        domain = str(profile.get('domain') or _classify_domain(path))
        payloads = profile.get('semantic_signatures')
        if not isinstance(payloads, list):
            continue
        for payload in payloads:
            if not isinstance(payload, dict):
                continue
            digest = str(payload.get('digest') or '')
            if not digest:
                continue
            groups[digest].append(
                {
                    'path': path,
                    'domain': domain,
                    'line_count': int(payload.get('line_count') or 0),
                    'branch_count': int(payload.get('branch_count') or 0),
                    'name': str(payload.get('name') or ''),
                }
            )

    path_buckets: Dict[str, Dict[str, object]] = {}
    for rows in groups.values():
        files = sorted({str(item.get('path') or '') for item in rows if item.get('path')})
        domains = sorted(
            {str(item.get('domain') or '') for item in rows if str(item.get('domain') or '')}
        )
        if len(files) < 3 or len(domains) < 2:
            continue
        max_lines = max(int(item.get('line_count') or 0) for item in rows)
        max_branches = max(int(item.get('branch_count') or 0) for item in rows)
        if max_lines < 10 and max_branches < 3:
            continue
        function_names = sorted({str(item.get('name') or '') for item in rows if item.get('name')})
        for path in files:
            bucket = path_buckets.get(path)
            if bucket is None:
                bucket = {
                    'path': path,
                    'domain': _classify_domain(path),
                    'cluster_count': 0,
                    'max_cluster_size': 0,
                    'max_domain_count': 0,
                    'max_lines': 0,
                    'max_branches': 0,
                    'sample_paths': [],
                    'sample_functions': [],
                }
                path_buckets[path] = bucket
            bucket['cluster_count'] = int(bucket.get('cluster_count') or 0) + 1
            bucket['max_cluster_size'] = max(int(bucket.get('max_cluster_size') or 0), len(files))
            bucket['max_domain_count'] = max(
                int(bucket.get('max_domain_count') or 0),
                len(domains),
            )
            bucket['max_lines'] = max(int(bucket.get('max_lines') or 0), max_lines)
            bucket['max_branches'] = max(int(bucket.get('max_branches') or 0), max_branches)
            sample_paths = {str(value) for value in bucket.get('sample_paths', [])}
            sample_paths.update(files[:8])
            bucket['sample_paths'] = sorted(sample_paths)[:8]
            sample_functions = {str(value) for value in bucket.get('sample_functions', [])}
            sample_functions.update(function_names[:8])
            bucket['sample_functions'] = sorted(sample_functions)[:8]

    signals: List[Dict[str, object]] = []
    for path, bucket in sorted(path_buckets.items(), key=lambda item: item[0]):
        cluster_count = int(bucket.get('cluster_count') or 0)
        max_cluster_size = int(bucket.get('max_cluster_size') or 0)
        max_domain_count = int(bucket.get('max_domain_count') or 0)
        max_lines = int(bucket.get('max_lines') or 0)
        max_branches = int(bucket.get('max_branches') or 0)
        score = min(
            36,
            10
            + cluster_count * 3
            + max_cluster_size
            + max(0, max_domain_count - 1) * 2
            + max(0, (max_lines - 12) // 8)
            + max(0, max_branches - 3),
        )
        action = (
            'unify-shared-substrate'
            if (
                (max_cluster_size >= 4 and max_domain_count >= 2)
                or (max_cluster_size >= 3 and max_domain_count >= 3)
            )
            else 'extract-shared-kernel'
        )
        destructive = (
            max_cluster_size >= 6
            or (max_cluster_size >= 5 and max_domain_count >= 3)
            or (cluster_count >= 3 and action == 'unify-shared-substrate')
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(bucket.get('domain') or _classify_domain(path)),
                'signal': 'semantic_clone_cluster',
                'score': score,
                'destructive_candidate': destructive,
                'details': {
                    'cluster_count': cluster_count,
                    'max_cluster_size': max_cluster_size,
                    'max_domain_count': max_domain_count,
                    'max_lines': max_lines,
                    'max_branches': max_branches,
                    'sample_paths': list(bucket.get('sample_paths') or []),
                    'sample_functions': list(bucket.get('sample_functions') or []),
                },
                'action': action,
            }
        )
    return signals


def _collect_solid_signals(profiles: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Collect SOLID/SRP structural signals for oversized responsibility surfaces."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path:
            continue
        loc = int(profile.get('loc') or 0)
        public_defs = int(profile.get('public_defs') or 0)
        functions = int(profile.get('functions') or 0)
        classes = int(profile.get('classes') or 0)
        branch_count = int(profile.get('branch_count') or 0)
        max_function_branches = int(profile.get('max_function_branches') or 0)
        srp_surface = loc >= 380 and public_defs >= 14
        complex_surface = max_function_branches >= 20 or (branch_count >= 120 and public_defs >= 10)
        if not (srp_surface or complex_surface):
            continue
        score = min(
            40,
            10
            + max(0, public_defs - 12) * 2
            + max(0, (loc - 320) // 120)
            + max(0, (max_function_branches - 12) // 3)
            + max(0, (branch_count - 50) // 15),
        )
        destructive = (
            public_defs >= 24 or loc >= 900 or max_function_branches >= 24 or branch_count >= 150
        )
        signals.append(
            {
                'key': path,
                'path': path,
                'domain': str(profile.get('domain') or _classify_domain(path)),
                'signal': 'solid_srp_breach',
                'score': score,
                'destructive_candidate': destructive,
                'details': {
                    'loc': loc,
                    'public_defs': public_defs,
                    'functions': functions,
                    'classes': classes,
                    'branch_count': branch_count,
                    'max_function_branches': max_function_branches,
                },
                'action': (
                    'split-by-responsibility-destructive'
                    if destructive
                    else 'split-by-responsibility'
                ),
            }
        )
    return signals


def _collect_shim_reexport_signals(
    profiles: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Collect no-deprecated/no-shim signals."""
    signals: List[Dict[str, object]] = []
    for profile in profiles:
        path = str(profile.get('path') or '')
        if not path or not path.startswith(('packages/', 'scripts/')):
            continue
        loc = int(profile.get('loc') or 0)
        imports = int(profile.get('imports') or 0)
        has_all = bool(profile.get('has_all', False))
        import_only = bool(profile.get('import_only', False))
        deprecated_hits = int(profile.get('deprecated_hits') or 0)
        public_defs = int(profile.get('public_defs') or 0)
        functions = int(profile.get('functions') or 0)
        classes = int(profile.get('classes') or 0)
        assignments = int(profile.get('assignments') or 0)
        alias_assignments = int(profile.get('alias_assignments') or 0)
        value_assignments = max(0, assignments - alias_assignments)
        domain = str(profile.get('domain') or _classify_domain(path))
        thin_export_surface = (
            has_all
            and imports >= 2
            and public_defs == 0
            and functions == 0
            and classes == 0
            and value_assignments == 0
            and loc <= 220
        )

        if (import_only and has_all and imports >= 2 and loc <= 160) or thin_export_surface:
            score = min(30, 8 + imports * 3 + (2 if thin_export_surface and not import_only else 0))
            signals.append(
                {
                    'key': path,
                    'path': path,
                    'domain': domain,
                    'signal': 'reexport_shim_surface',
                    'score': score,
                    'destructive_candidate': True,
                    'details': {
                        'imports': imports,
                        'has_all': has_all,
                        'loc': loc,
                        'import_only': import_only,
                        'thin_export_surface': thin_export_surface,
                        'public_defs': public_defs,
                        'functions': functions,
                        'classes': classes,
                        'assignments': assignments,
                        'alias_assignments': alias_assignments,
                        'value_assignments': value_assignments,
                    },
                    'action': 'remove-' + 're' + 'export-shims',
                }
            )
        if deprecated_hits >= 2:
            score = min(24, 8 + deprecated_hits * 3)
            signals.append(
                {
                    'key': path,
                    'path': path,
                    'domain': domain,
                    'signal': 'deprecated_surface',
                    'score': score,
                    'destructive_candidate': deprecated_hits >= 4,
                    'details': {'deprecated_hits': deprecated_hits, 'loc': loc},
                    'action': 'remove-deprecated-surface',
                }
            )
    return signals


collect_dry_duplicate_signals = _collect_dry_duplicate_signals
collect_semantic_clone_signals = _collect_semantic_clone_signals
collect_solid_signals = _collect_solid_signals
collect_shim_reexport_signals = _collect_shim_reexport_signals
