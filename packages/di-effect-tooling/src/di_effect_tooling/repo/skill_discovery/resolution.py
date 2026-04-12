"""Skill-discovery input resolution helpers.

Responsibility: Resolve repo-local discovery inputs with safe fallbacks across linked worktrees and runtime report directories.
Usage: Call from local-first discovery entrypoints to resolve effective report input paths.
Boundary: Repo-local path selection only; no diagnostic summarization.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple
from xml.etree import ElementTree as ET

from di_effect_tooling.evidence.session import resolve_evidence_dir as resolve_runtime_evidence_dir
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_EVENTS_JSONL
from di_effect_tooling.repo.control_plane_runtime import resolve_agents_runtime_dir
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = ['resolve_discovery_inputs', 'serialize_input_resolution']

# ============================================================================
# Public API
# ============================================================================

_TEST_REPORT_DIR_ENV = 'DI_EFFECT_TEST_REPORT_DIR'
_TEST_REPORT_NAME_ENV = 'DI_EFFECT_TEST_REPORT_NAME'
_COVERAGE_XML_ENV = 'DI_EFFECT_COVERAGE_XML'
_TEST_REPORT_FALLBACK_REL = Path('var') / 'tmp' / 'reports' / 'tests'


def resolve_discovery_inputs(
    *,
    root: Path,
    evidence_root: Path,
    events_path: Path,
    tests_summary_path: Path,
    coverage_xml_path: Path,
    primary_worktree_resolver: Optional[Callable[..., object]] = None,
) -> Dict[str, Dict[str, object]]:
    """Resolve effective discovery inputs with safe repo-local fallbacks.

    Args:
        root (Path): Repository root.
        evidence_root (Path): Configured assumptions root.
        events_path (Path): Configured events log path.
        tests_summary_path (Path): Configured tests summary path.
        coverage_xml_path (Path): Configured coverage XML path.
        primary_worktree_resolver (Optional[Callable[..., object]]): Optional resolver override
            used to discover the primary worktree when evaluating from a linked checkout.

    Returns:
        Dict[str, Dict[str, object]]: Resolved input descriptors.
    """
    primary_root = _resolve_primary_worktree_root(
        root,
        primary_worktree_resolver=primary_worktree_resolver,
    )
    assumptions_root = _resolve_evidence_root(
        root=root,
        configured_path=evidence_root,
        primary_root=primary_root,
    )
    tests_summary = _resolve_tests_summary_path(
        root=root,
        configured_path=tests_summary_path,
        primary_root=primary_root,
    )
    coverage_xml = _resolve_coverage_xml_input(
        root=root,
        configured_path=coverage_xml_path,
        tests_summary_path=Path(str(tests_summary.get('path') or coverage_xml_path)),
        primary_root=primary_root,
    )
    events_log = _resolve_events_input(
        root=root,
        configured_path=events_path,
        primary_root=primary_root,
    )
    return {
        'assumptions_root': assumptions_root,
        'events_log': events_log,
        'tests_summary': tests_summary,
        'coverage_xml': coverage_xml,
    }


def serialize_input_resolution(resolution: Dict[str, object]) -> Dict[str, object]:
    """Serialize one path-resolution snapshot into report-friendly fields.

    Args:
        resolution (Dict[str, object]): Raw resolution payload.

    Returns:
        Dict[str, object]: Serialized resolution fields.
    """
    return {
        'configured_path': str(resolution.get('configured_path') or ''),
        'resolved_path': str(resolution.get('path') or ''),
        'source': str(resolution.get('source') or 'configured'),
        'fallback_used': bool(resolution.get('fallback_used')),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_evidence_root(
    *,
    root: Path,
    configured_path: Path,
    primary_root: Optional[Path] = None,
) -> Dict[str, object]:
    """Resolve assumptions root from configured path or runtime evidence env.

    Args:
        root (Path): Repository root.
        configured_path (Path): Configured assumptions root.
        primary_root (Optional[Path]): Primary worktree root, if available.

    Returns:
        Dict[str, object]: Resolution payload.
    """
    runtime_evidence_root = resolve_runtime_evidence_dir(root, None, None)
    candidates = [('configured', configured_path)]
    if runtime_evidence_root is not None:
        candidates.append(('runtime_evidence', runtime_evidence_root))
    if primary_root is not None:
        candidates.append(('primary_worktree_evidence', primary_root / 'var' / 'evidence'))
    return _select_input_resolution(
        configured_path=configured_path,
        candidates=candidates,
        validator=_looks_like_assumptions_root,
    )


def _resolve_events_input(
    *,
    root: Path,
    configured_path: Path,
    primary_root: Optional[Path] = None,
) -> Dict[str, object]:
    """Resolve events input across shared control-plane and autonomy artifacts.

    Args:
        root (Path): Repository root.
        configured_path (Path): Configured events log path.
        primary_root (Optional[Path]): Primary worktree root, if available.

    Returns:
        Dict[str, object]: Resolution payload.
    """
    candidates = [('configured', configured_path)]
    candidates.append(
        (
            'shared_control_plane',
            _resolve_shared_control_plane_events_path(root, primary_root=primary_root),
        )
    )
    candidates.append(('autonomy_cycle', root / AUTONOMY_EVENTS_JSONL))
    return _select_input_resolution(
        configured_path=configured_path,
        candidates=candidates,
    )


def _resolve_tests_summary_path(
    *,
    root: Path,
    configured_path: Path,
    primary_root: Optional[Path] = None,
) -> Dict[str, object]:
    """Resolve tests summary from configured, env-driven, and fallback roots.

    Args:
        root (Path): Repository root.
        configured_path (Path): Configured summary path.
        primary_root (Optional[Path]): Primary worktree root, if available.

    Returns:
        Dict[str, object]: Resolution payload.
    """
    report_name = _normalize_test_report_name(os.environ.get(_TEST_REPORT_NAME_ENV))
    report_roots = _candidate_test_report_roots(
        root,
        configured_root=configured_path.parent,
        primary_root=primary_root,
    )
    candidates = [('configured', configured_path)]
    for label, report_root in report_roots:
        candidates.append((f'{label}_configured_name', report_root / configured_path.name))
        if report_name:
            candidates.append((f'{label}_report_name', report_root / f'{report_name}.json'))
    if not _has_valid_candidate(candidates, validator=_looks_like_test_summary):
        candidates.extend(
            _discover_report_files(report_roots=report_roots, filename=configured_path.name)
        )
        if report_name and report_name != configured_path.stem:
            candidates.extend(
                _discover_report_files(
                    report_roots=report_roots,
                    filename=f'{report_name}.json',
                )
            )
    return _select_input_resolution(
        configured_path=configured_path,
        candidates=candidates,
        validator=_looks_like_test_summary,
    )


def _resolve_coverage_xml_input(
    *,
    root: Path,
    configured_path: Path,
    tests_summary_path: Path,
    primary_root: Optional[Path] = None,
) -> Dict[str, object]:
    """Resolve coverage XML from configured, env-driven, and fallback roots.

    Args:
        root (Path): Repository root.
        configured_path (Path): Configured coverage path.
        tests_summary_path (Path): Resolved tests summary path.
        primary_root (Optional[Path]): Primary worktree root, if available.

    Returns:
        Dict[str, object]: Resolution payload.
    """
    report_roots = _candidate_test_report_roots(
        root,
        configured_root=configured_path.parent,
        primary_root=primary_root,
    )
    candidates = [('configured', configured_path)]
    raw_env_path = str(os.environ.get(_COVERAGE_XML_ENV) or '').strip()
    if raw_env_path:
        env_path = Path(raw_env_path)
        if not env_path.is_absolute():
            env_path = (root / env_path).resolve()
        candidates.append(('runtime_env', env_path))
    candidates.append(('tests_summary_peer', tests_summary_path.parent / configured_path.name))
    for label, report_root in report_roots:
        candidates.append((f'{label}_configured_name', report_root / configured_path.name))
    if not _has_valid_candidate(candidates, validator=_looks_like_coverage_xml):
        candidates.extend(
            _discover_report_files(report_roots=report_roots, filename=configured_path.name)
        )
    return _select_input_resolution(
        configured_path=configured_path,
        candidates=candidates,
        validator=_looks_like_coverage_xml,
    )


def _resolve_shared_control_plane_events_path(
    root: Path,
    *,
    primary_root: Optional[Path] = None,
) -> Path:
    """Resolve the shared control-plane events log for linked worktrees.

    Args:
        root (Path): Repository root.
        primary_root (Optional[Path]): Primary worktree root, if available.

    Returns:
        Path: Shared events log path.
    """
    state_root = primary_root or root
    try:
        return resolve_agents_runtime_dir(state_root, current_root=root) / 'events.log'
    except RuntimeError:
        return root / 'var' / 'tools' / 'agents' / 'events.log'


def _candidate_test_report_roots(
    root: Path,
    *,
    configured_root: Path,
    primary_root: Optional[Path] = None,
) -> List[Tuple[str, Path]]:
    """Return repo-local test report roots ordered by confidence.

    Args:
        root (Path): Repository root.
        configured_root (Path): Configured report root.
        primary_root (Optional[Path]): Primary worktree root, if available.

    Returns:
        List[Tuple[str, Path]]: Ordered report-root candidates.
    """
    candidates: List[Tuple[str, Path]] = [('configured_report_root', configured_root)]
    raw_report_dir = str(os.environ.get(_TEST_REPORT_DIR_ENV) or '').strip()
    if raw_report_dir:
        report_dir = Path(raw_report_dir)
        if not report_dir.is_absolute():
            report_dir = (root / report_dir).resolve()
        candidates.append(('runtime_report_root', report_dir))
    if primary_root is not None:
        candidates.append(('primary_report_root', primary_root / 'var' / 'reports' / 'tests'))
    candidates.append(('default_report_root', root / 'var' / 'reports' / 'tests'))
    candidates.append(('fallback_report_root', root / _TEST_REPORT_FALLBACK_REL))
    unique: List[Tuple[str, Path]] = []
    seen = set()
    for label, path in candidates:
        key = str(path)
        if key in seen:
            continue
        unique.append((label, path))
        seen.add(key)
    return unique


def _resolve_primary_worktree_root(
    root: Path,
    *,
    primary_worktree_resolver: Optional[Callable[..., object]] = None,
) -> Optional[Path]:
    """Return primary worktree root when evaluating from a linked checkout.

    Args:
        root (Path): Current worktree root.
        primary_worktree_resolver (Optional[Callable[..., object]]): Optional resolver override
            used to discover the primary worktree for linked checkout fallback paths.

    Returns:
        Optional[Path]: Primary worktree root, or `None`.
    """
    git_marker = root / '.git'
    if not git_marker.exists():
        return None
    try:
        resolver = primary_worktree_resolver or evaluate_primary_worktree_branch
        status = resolver(
            root,
            current_root=root,
        )
    except RuntimeError:
        return None
    primary_worktree = getattr(status, 'primary_worktree', None)
    primary_root = getattr(primary_worktree, 'path', None)
    if not isinstance(primary_root, Path):
        return None
    resolved_root = root.resolve()
    resolved_primary = primary_root.resolve()
    if resolved_primary == resolved_root:
        return None
    return resolved_primary


def _discover_report_files(
    *,
    report_roots: Iterable[Tuple[str, Path]],
    filename: str,
) -> List[Tuple[str, Path]]:
    """Return recent nested report files under known test report roots.

    Args:
        report_roots (Iterable[Tuple[str, Path]]): Candidate report roots.
        filename (str): Target filename.

    Returns:
        List[Tuple[str, Path]]: Recent discovered matches.
    """
    discovered: List[Tuple[str, Path]] = []
    for label, report_root in report_roots:
        if not report_root.exists():
            continue
        try:
            matches = sorted(
                report_root.rglob(filename),
                key=lambda item: item.stat().st_mtime,
                reverse=True,
            )
        except OSError:
            continue
        for path in matches[:8]:
            discovered.append((f'{label}_history', path))
    return discovered


def _has_valid_candidate(
    candidates: Iterable[Tuple[str, Path]],
    *,
    validator: Optional[Callable[[Path], bool]] = None,
) -> bool:
    """Return whether one direct candidate already exists and validates.

    Args:
        candidates (Iterable[Tuple[str, Path]]): Candidate resolution paths.
        validator (Optional[Callable[[Path], bool]]): Optional validator callback.

    Returns:
        bool: `True` when one candidate already validates.
    """
    seen = set()
    for _source, candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if not candidate.exists():
            continue
        if validator is not None and not bool(validator(candidate)):
            continue
        return True
    return False


def _normalize_test_report_name(raw: Optional[str]) -> str:
    """Normalize report-name env semantics to one report basename.

    Args:
        raw (Optional[str]): Raw report-name token.

    Returns:
        str: Normalized report basename.
    """
    if not raw:
        return 'summary'
    name = raw.strip()
    if not name:
        return 'summary'
    if name.endswith('.json'):
        name = Path(name).stem
    return name.replace('\\', '_').replace('/', '_') or 'summary'


def _looks_like_test_summary(path: Path) -> bool:
    """Return whether one JSON file matches the pytest summary schema.

    Args:
        path (Path): Candidate summary path.

    Returns:
        bool: `True` when the file looks like a summary JSON.
    """
    if not path.exists():
        return False
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return False
    if not isinstance(payload, dict):
        return False
    return any(key in payload for key in ('status', 'exit_code', 'outcomes'))


def _looks_like_assumptions_root(path: Path) -> bool:
    """Return whether one directory contains skill-discovery assumptions files.

    Args:
        path (Path): Candidate assumptions root.

    Returns:
        bool: `True` when one `assumptions.json` file is present.
    """
    if not path.exists() or not path.is_dir():
        return False
    try:
        next(path.glob('**/assumptions.json'))
    except StopIteration:
        return False
    except OSError:
        return False
    return True


def _looks_like_coverage_xml(path: Path) -> bool:
    """Return whether one XML file looks like a Cobertura coverage report.

    Args:
        path (Path): Candidate coverage path.

    Returns:
        bool: `True` when the file looks like coverage XML.
    """
    if not path.exists():
        return False
    try:
        root = ET.parse(path).getroot()  # noqa: S314
    except ET.ParseError:
        return False
    return root.tag == 'coverage' or 'line-rate' in root.attrib


def _select_input_resolution(
    *,
    configured_path: Path,
    candidates: Iterable[Tuple[str, Path]],
    validator: Optional[Callable[[Path], bool]] = None,
) -> Dict[str, object]:
    """Pick the first existing candidate and preserve configured-path diagnostics.

    Args:
        configured_path (Path): Configured path.
        candidates (Iterable[Tuple[str, Path]]): Candidate resolution paths.
        validator (Optional[Callable[[Path], bool]]): Optional validator callback.

    Returns:
        Dict[str, object]: Resolution payload.
    """
    unique: List[Tuple[str, Path]] = []
    seen = set()
    for source, candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        unique.append((source, candidate))
        seen.add(key)
    for source, candidate in unique:
        if not candidate.exists():
            continue
        if validator is not None and not bool(validator(candidate)):
            continue
        return {
            'path': str(candidate),
            'configured_path': str(configured_path),
            'source': source,
            'fallback_used': source != 'configured' or candidate != configured_path,
        }
    return {
        'path': str(configured_path),
        'configured_path': str(configured_path),
        'source': 'configured',
        'fallback_used': False,
    }
