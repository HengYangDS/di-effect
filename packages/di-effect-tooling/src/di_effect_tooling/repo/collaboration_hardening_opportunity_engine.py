#!/usr/bin/env python
"""Opportunity-engine collaboration-hardening helpers.

Responsibility: enforce opportunity-engine contract surfaces and rewrite-probe scope rules.
Usage: imported by scripts.maintenance.harden_collaboration.
Boundary: opportunity-engine contract checking and rewrite-probe evaluation only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import sys
from hashlib import sha256
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CHANGED_FILES_MANIFEST_ENV',
    'OPPORTUNITY_ENGINE_REWRITE_PROBES',
    'OPPORTUNITY_ENGINE_REWRITE_SCOPE_PREFIXES',
    'OPPORTUNITY_ENGINE_TARGETS',
    'ensure_opportunity_engine_contract',
    'probe_opportunity_engine_rewrites',
]

# ============================================================================
# Types and Constants
# ============================================================================

FindingFactory = Callable[..., Dict[str, object]]
RepoCommandRunner = Callable[..., Tuple[int, str, str]]
ProbeRecord = Tuple[str, int, List[str]]

CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
OPPORTUNITY_ENGINE_TARGETS = (
    'scripts/maintenance/opportunity_engine.py',
    'scripts/maintenance/auto_optimize_docs.py',
)
OPPORTUNITY_ENGINE_REWRITE_SCOPE_PREFIXES = (
    'scripts/_internal/',
    'scripts/generate/',
    'scripts/maintenance/',
    'scripts/sync/',
    'packages/di-effect-tooling/src/di_effect_tooling/',
)
OPPORTUNITY_ENGINE_REWRITE_PROBES = (
    (
        'sync_cli_inventory_check',
        [sys.executable, '-m', 'scripts.sync.sync_cli_inventory', '--check', '--no-cache'],
    ),
    (
        'generate_completions_check',
        [sys.executable, '-m', 'scripts.generate.generate_completions', '--check'],
    ),
    (
        'discover_refactor_opportunities',
        [sys.executable, '-m', 'scripts.maintenance.discover_refactor_opportunities'],
    ),
    (
        'sync_refactor_opportunity_tasks_dry',
        [sys.executable, '-m', 'scripts.maintenance.sync_refactor_opportunity_tasks'],
    ),
)

# ============================================================================
# Public API
# ============================================================================


def ensure_opportunity_engine_contract(
    *,
    root: Path,
    apply: bool,
    finding_factory: FindingFactory,
) -> Dict[str, object]:
    """Ensure docs opportunity engine stays on the public contract surface.

    Args:
        root (Path): Repository root that contains the governed target files.
        apply (bool): Whether to rewrite the governed files when drift is detected.
        finding_factory (FindingFactory): Factory that renders the governance finding payload.

    Returns:
        Dict[str, object]: Finding payload describing the contract-check outcome.
    """
    engine_path = root / OPPORTUNITY_ENGINE_TARGETS[0]
    docs_path = root / OPPORTUNITY_ENGINE_TARGETS[1]
    missing_paths = [str(path) for path in (engine_path, docs_path) if not path.exists()]
    if missing_paths:
        return finding_factory(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='open',
            fixable=False,
            details='missing path(s): {0}'.format(', '.join(missing_paths)),
        )
    engine_text = read_text(engine_path, encoding='utf-8-sig')
    docs_text = read_text(docs_path, encoding='utf-8-sig')
    issues = _opportunity_engine_contract_issues(engine_text=engine_text, docs_text=docs_text)
    if not issues:
        return finding_factory(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='pass',
            details='public contract is intact',
        )
    if not apply:
        return finding_factory(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='open',
            fixable=True,
            details='; '.join(issues),
        )
    updated_engine = re.sub(
        r'^(\s*)def run_command_specs\(',
        r'\1def _run_command_specs(',
        engine_text,
        flags=re.MULTILINE,
    )
    updated_engine = re.sub(
        r'^(\s*)def execute_opportunity_cycle\(',
        r'\1def _execute_opportunity_cycle(',
        updated_engine,
        flags=re.MULTILINE,
    )
    updated_engine = re.sub(
        r'(?<!_)run_command_specs\(',
        '_run_command_specs(',
        updated_engine,
    )
    updated_engine = re.sub(
        r'(?<!_)execute_opportunity_cycle\(',
        '_execute_opportunity_cycle(',
        updated_engine,
    )
    updated_engine = re.sub(
        r'^\s*run_command_specs\s*=.*$',
        'run_command_specs = _run_command_specs',
        updated_engine,
        flags=re.MULTILINE,
    )
    updated_engine = re.sub(
        r'^\s*execute_opportunity_cycle\s*=.*$',
        'execute_opportunity_cycle = _execute_opportunity_cycle',
        updated_engine,
        flags=re.MULTILINE,
    )
    if not re.search(
        r'^\s*run_command_specs\s*=\s*_run_command_specs\s*$',
        updated_engine,
        flags=re.MULTILINE,
    ) or not re.search(
        r'^\s*execute_opportunity_cycle\s*=\s*_execute_opportunity_cycle\s*$',
        updated_engine,
        flags=re.MULTILINE,
    ):
        updated_engine = (
            updated_engine.rstrip()
            + '\n\n'
            + 'run_command_specs = _run_command_specs\n'
            + 'execute_opportunity_cycle = _execute_opportunity_cycle\n'
        )
    updated_docs = re.sub(
        r'^\s*from scripts\._internal\.opportunity_engine import _?execute_opportunity_cycle\s*$',
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle',
        docs_text,
        flags=re.MULTILINE,
    )
    updated_docs = re.sub(
        r'^\s*from scripts\.maintenance\.opportunity_engine import _execute_opportunity_cycle\s*$',
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle',
        updated_docs,
        flags=re.MULTILINE,
    )
    updated_docs = re.sub(
        r'\b_execute_opportunity_cycle\(',
        'execute_opportunity_cycle(',
        updated_docs,
    )
    if updated_engine != engine_text:
        write_text(engine_path, updated_engine, encoding='utf-8', newline='\n')
    if updated_docs != docs_text:
        write_text(docs_path, updated_docs, encoding='utf-8', newline='\n')
    final_engine = read_text(engine_path, encoding='utf-8-sig')
    final_docs = read_text(docs_path, encoding='utf-8-sig')
    final_issues = _opportunity_engine_contract_issues(
        engine_text=final_engine,
        docs_text=final_docs,
    )
    if final_issues:
        return finding_factory(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='error',
            fixable=True,
            details='; '.join(final_issues),
        )
    return finding_factory(
        rule_id='opportunity_engine_contract',
        title='Opportunity engine public contract is enforced',
        status='fixed',
        fixable=True,
        details='rewrote opportunity engine/doc consumer to public aliases over private implementations',
    )


def probe_opportunity_engine_rewrites(
    *,
    root: Path,
    apply: bool,
    finding_factory: FindingFactory,
    run_repo_command: RepoCommandRunner,
    rewrite_probes: Sequence[Tuple[str, Sequence[str]]] = OPPORTUNITY_ENGINE_REWRITE_PROBES,
    targets: Sequence[str] = OPPORTUNITY_ENGINE_TARGETS,
    scope_prefixes: Sequence[str] = OPPORTUNITY_ENGINE_REWRITE_SCOPE_PREFIXES,
    changed_files_manifest_env: str = CHANGED_FILES_MANIFEST_ENV,
) -> Dict[str, object]:
    """Probe suspected commands and report if they rewrite opportunity engine targets.

    Args:
        root (Path): Repository root that contains the governed target files.
        apply (bool): Whether to repair known contract drift when rewrite probes detect it.
        finding_factory (FindingFactory): Factory that renders the governance finding payload.
        run_repo_command (RepoCommandRunner): Command runner used to execute rewrite probes.
        rewrite_probes (Sequence[Tuple[str, Sequence[str]]]): Named commands that may rewrite the
            governed targets.
        targets (Sequence[str]): Relative target paths whose contents are hashed between probes.
        scope_prefixes (Sequence[str]): Changed-file prefixes that require running rewrite probes.
        changed_files_manifest_env (str): Environment variable that points at the shared changed-files
            manifest.

    Returns:
        Dict[str, object]: Finding payload describing whether rewrite probes observed drift.
    """
    changed_files = _load_changed_files_scope(
        root=root,
        changed_files_manifest_env=changed_files_manifest_env,
    )
    if not _scope_touches_prefixes(changed_files, prefixes=scope_prefixes):
        changed_count = len(changed_files) if changed_files is not None else 0
        return finding_factory(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='pass',
            details=(
                'scope skip: changed files do not touch opportunity-engine governance surfaces '
                '(count={0})'
            ).format(changed_count),
        )
    before_hashes, missing = _collect_target_hashes(root=root, targets=targets)
    if missing:
        return finding_factory(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='open',
            fixable=False,
            details='missing target path(s): {0}'.format(', '.join(missing)),
        )
    probe_records: List[ProbeRecord] = []
    drift_records: List[ProbeRecord] = []
    for label, command in rewrite_probes:
        code, _, _ = run_repo_command(root=root, command=command)
        after_hashes, _ = _collect_target_hashes(root=root, targets=targets)
        changed = _changed_target_paths(before=before_hashes, after=after_hashes)
        record: ProbeRecord = (label, code, changed)
        probe_records.append(record)
        if changed:
            drift_records.append(record)
        before_hashes = after_hashes

    if not drift_records:
        return finding_factory(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='pass',
            details='; '.join(_render_probe_records(probe_records)),
        )

    drift_details = _format_drift_records(drift_records)
    engine_path = root / targets[0]
    docs_path = root / targets[1]
    engine_text = read_text(engine_path, encoding='utf-8-sig')
    docs_text = read_text(docs_path, encoding='utf-8-sig')
    issues = _opportunity_engine_contract_issues(engine_text=engine_text, docs_text=docs_text)
    if not apply:
        return finding_factory(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='open',
            fixable=bool(issues),
            details=drift_details
            if not issues
            else '{0}; {1}'.format(drift_details, '; '.join(issues)),
        )
    if not issues:
        return finding_factory(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='open',
            fixable=False,
            details='{0}; drift does not match known contract issues'.format(drift_details),
        )
    repaired = ensure_opportunity_engine_contract(
        root=root,
        apply=True,
        finding_factory=finding_factory,
    )
    final_engine = read_text(engine_path, encoding='utf-8-sig')
    final_docs = read_text(docs_path, encoding='utf-8-sig')
    final_issues = _opportunity_engine_contract_issues(
        engine_text=final_engine,
        docs_text=final_docs,
    )
    if final_issues:
        return finding_factory(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='error',
            fixable=True,
            details='{0}; {1}'.format(drift_details, '; '.join(final_issues)),
        )
    repair_status = str(repaired.get('status', 'fixed'))
    return finding_factory(
        rule_id='opportunity_engine_rewrite_probe',
        title='Opportunity engine rewrite probes show no drift',
        status='fixed' if repair_status in {'fixed', 'pass'} else 'error',
        fixable=True,
        details='{0}; auto-repaired via opportunity_engine_contract'.format(drift_details),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_changed_files_scope(
    *,
    root: Path,
    changed_files_manifest_env: str,
) -> Optional[Tuple[str, ...]]:
    """Return normalized changed-file scope from the shared manifest when available.

    Args:
        root (Path): Repository root used to resolve relative manifest paths.
        changed_files_manifest_env (str): Environment variable that carries the manifest location.

    Returns:
        Optional[Tuple[str, ...]]: Normalized changed-file paths, or `None` when no manifest exists.
    """
    raw_manifest = str(os.environ.get(changed_files_manifest_env, '') or '').strip()
    if not raw_manifest:
        return None
    manifest_path = Path(raw_manifest)
    if not manifest_path.is_absolute():
        manifest_path = root / manifest_path
    if not manifest_path.is_file():
        return None
    entries = {
        line.strip().replace('\\', '/')
        for line in read_text(manifest_path, encoding='utf-8-sig').splitlines()
        if line.strip()
    }
    return tuple(sorted(entries))


def _scope_touches_prefixes(
    changed_files: Optional[Sequence[str]],
    *,
    prefixes: Sequence[str],
) -> bool:
    """Return whether changed scope touches any configured governance prefixes.

    Args:
        changed_files (Optional[Sequence[str]]): Changed-file scope from the shared manifest.
        prefixes (Sequence[str]): Governed prefixes that require rewrite-probe execution.

    Returns:
        bool: `True` when the scope is unknown or overlaps a governed prefix.
    """
    if changed_files is None:
        return True
    normalized_prefixes = tuple(str(prefix).strip().replace('\\', '/') for prefix in prefixes)
    return any(
        path.startswith(prefix)
        for path in changed_files
        for prefix in normalized_prefixes
        if prefix
    )


def _opportunity_engine_contract_issues(*, engine_text: str, docs_text: str) -> List[str]:
    """Collect public-contract drift issues for opportunity engine integration.

    Args:
        engine_text (str): Current opportunity-engine implementation source text.
        docs_text (str): Current docs automation consumer source text.

    Returns:
        List[str]: Ordered contract-drift issue messages across engine and docs consumers.
    """
    return _engine_contract_issues(engine_text) + _docs_contract_issues(docs_text)


def _engine_contract_issues(engine_text: str) -> List[str]:
    """Collect opportunity-engine implementation drift issues.

    Args:
        engine_text (str): Current opportunity-engine implementation source text.

    Returns:
        List[str]: Implementation-side drift issue messages.
    """
    issues: List[str] = []
    if re.search(r'^\s*def run_command_specs\(', engine_text, flags=re.MULTILINE):
        issues.append('public def run_command_specs() detected')
    if re.search(r'^\s*def execute_opportunity_cycle\(', engine_text, flags=re.MULTILINE):
        issues.append('public def execute_opportunity_cycle() detected')
    if not re.search(r'^\s*def _run_command_specs\(', engine_text, flags=re.MULTILINE):
        issues.append('missing private def _run_command_specs()')
    if not re.search(r'^\s*def _execute_opportunity_cycle\(', engine_text, flags=re.MULTILINE):
        issues.append('missing private def _execute_opportunity_cycle()')
    if not re.search(
        r'^\s*run_command_specs\s*=\s*_run_command_specs\s*$',
        engine_text,
        flags=re.MULTILINE,
    ):
        issues.append('missing public alias run_command_specs = _run_command_specs')
    if not re.search(
        r'^\s*execute_opportunity_cycle\s*=\s*_execute_opportunity_cycle\s*$',
        engine_text,
        flags=re.MULTILINE,
    ):
        issues.append('missing public alias execute_opportunity_cycle = _execute_opportunity_cycle')
    return issues


def _docs_contract_issues(docs_text: str) -> List[str]:
    """Collect doc-consumer drift issues for the opportunity engine.

    Args:
        docs_text (str): Current docs automation consumer source text.

    Returns:
        List[str]: Consumer-side drift issue messages.
    """
    issues: List[str] = []
    if re.search(
        r'^\s*from scripts\._internal\.opportunity_engine import _?execute_opportunity_cycle\s*$',
        docs_text,
        flags=re.MULTILINE,
    ):
        issues.append('auto_optimize_docs imports internal opportunity_engine')
    if re.search(
        r'^\s*from scripts\.maintenance\.opportunity_engine import _execute_opportunity_cycle\s*$',
        docs_text,
        flags=re.MULTILINE,
    ):
        issues.append('auto_optimize_docs imports private _execute_opportunity_cycle')
    if not re.search(
        r'^\s*from scripts\.maintenance\.opportunity_engine import execute_opportunity_cycle\s*$',
        docs_text,
        flags=re.MULTILINE,
    ):
        issues.append('auto_optimize_docs missing execute_opportunity_cycle import')
    if re.search(r'\b_execute_opportunity_cycle\(', docs_text):
        issues.append('auto_optimize_docs calls private _execute_opportunity_cycle()')
    return issues


def _collect_target_hashes(
    *,
    root: Path,
    targets: Sequence[str],
) -> Tuple[Dict[str, str], List[str]]:
    """Collect sha256 hashes for target files.

    Args:
        root (Path): Repository root that contains the governed target files.
        targets (Sequence[str]): Relative target paths whose contents should be hashed.

    Returns:
        Tuple[Dict[str, str], List[str]]: Mapping of existing target paths to content hashes and the
            list of missing target paths.
    """
    hashes: Dict[str, str] = {}
    missing: List[str] = []
    for relative in targets:
        path = root / relative
        if not path.exists():
            missing.append(relative)
            continue
        hashes[relative] = sha256(path.read_bytes()).hexdigest()
    return hashes, missing


def _changed_target_paths(*, before: Dict[str, str], after: Dict[str, str]) -> List[str]:
    """Return changed paths between two hash snapshots.

    Args:
        before (Dict[str, str]): Hash snapshot collected before a probe command runs.
        after (Dict[str, str]): Hash snapshot collected after a probe command runs.

    Returns:
        List[str]: Sorted governed target paths whose hashes changed.
    """
    keys = sorted(set(before).intersection(after))
    return [path for path in keys if before.get(path) != after.get(path)]


def _render_probe_records(records: Sequence[ProbeRecord]) -> List[str]:
    """Render compact probe records.

    Args:
        records (Sequence[ProbeRecord]): Probe records collected during drift detection.

    Returns:
        List[str]: Compact record strings for finding details.
    """
    rendered: List[str] = []
    for label, exit_code, changed_paths in records:
        marker = ','.join(str(path) for path in changed_paths) if changed_paths else '-'
        rendered.append('{0}(exit={1},changed={2})'.format(label, exit_code, marker))
    return rendered


def _format_drift_records(records: Sequence[ProbeRecord]) -> str:
    """Render drift probe records for finding details.

    Args:
        records (Sequence[ProbeRecord]): Probe records that observed target drift.

    Returns:
        str: Human-readable finding details for drift observations.
    """
    parts = _render_probe_records(records)
    return 'drift detected: {0}'.format('; '.join(parts))
