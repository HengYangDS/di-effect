"""Documentation auto-block rendering runtime.

Responsibility: render deterministic generated blocks for governed documentation.
Usage: imported by the docs auto-block control runtime.
Boundary: local artifact reading and Markdown block rendering only.
"""

# ============================================================================
# Imports
# ============================================================================

import posixpath
from collections.abc import Sequence
from pathlib import Path
from xml.etree import ElementTree as StdlibElementTree

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_core.typing.dynamic import as_dynamic
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.docs.automation.auto_blocks.freshness import render_doc_freshness_audit
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)
from di_effect_tooling.runtime.shape import float_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

try:
    from defusedxml import ElementTree as _DefusedElementTree
except ModuleNotFoundError:  # pragma: no cover - exercised in minimal tool environments
    _SafeElementTree: DynamicValue = as_dynamic(StdlibElementTree)
else:
    _SafeElementTree = as_dynamic(_DefusedElementTree)

# ============================================================================
# Public API
# ============================================================================


def render_block(block_id: str, root: Path, policy: dict, *, doc_path: Path) -> str:
    """Render one configured auto-block."""
    if block_id == 'guideline_activation_route':
        return _render_guideline_activation_route(root, doc_path=doc_path)
    if block_id == 'guideline_taxonomy':
        return _render_guideline_taxonomy(root, doc_path=doc_path)
    if block_id == 'guideline_index':
        return _render_guideline_index(root, doc_path=doc_path)
    if block_id == 'guideline_appendices_index':
        return _render_guideline_appendices_index(root, doc_path=doc_path)
    if block_id == 'package_inventory':
        return _render_package_inventory(root, doc_path=doc_path)
    if block_id == 'status_metrics':
        return _render_status_metrics(root)
    if block_id == 'doc_freshness_audit':
        return render_doc_freshness_audit(root, policy)
    return ''


# ============================================================================
# Private Helpers
# ============================================================================


def _render_guideline_activation_route(root: Path, *, doc_path: Path) -> str:
    policy = load_agent_guide_contract_policy()
    headers = ('Step', 'Load', 'Use When')
    rows = [
        (
            f'**{step.step}**',
            _guideline_link_list(root, doc_path=doc_path, rel_paths=tuple(step.paths)),
            step.use_when,
        )
        for step in tuple(policy.GUIDELINE_ROUTE_STEPS)
    ]
    return '\n'.join(_format_markdown_table(headers, rows)) + '\n'


def _render_guideline_taxonomy(root: Path, *, doc_path: Path) -> str:
    policy = load_agent_guide_contract_policy()
    headers = ('Role', 'Owns', 'Physical Surface', 'Must Not Own')
    rows = [
        (
            role.name,
            role.owns,
            _guideline_target_link(
                root,
                doc_path=doc_path,
                rel_path=role.surface_path,
                label=role.surface_label,
            ),
            role.must_not_own,
        )
        for role in tuple(policy.GUIDELINE_ROLE_ROWS)
    ]
    return '\n'.join(_format_markdown_table(headers, rows)) + '\n'


def _render_guideline_index(root: Path, *, doc_path: Path) -> str:
    policy = load_agent_guide_contract_policy()
    sections = (
        ('Decision', tuple(policy.GUIDELINE_DECISION_PATHS)),
        ('Metadata', tuple(policy.GUIDELINE_METADATA_PATHS)),
        ('Reference', tuple(policy.GUIDELINE_REFERENCE_PATHS)),
    )
    lines: list[str] = []
    for role, rel_paths in sections:
        if lines:
            lines.append('')
        lines.append(f'- **{role}**')
        lines.append('')
        lines.extend(
            _guideline_link_line(root, doc_path=doc_path, rel_path=rel_path, indent='  ')
            for rel_path in rel_paths
        )
    return '\n'.join(lines) + '\n'


def _render_guideline_appendices_index(root: Path, *, doc_path: Path) -> str:
    policy = load_agent_guide_contract_policy()
    lines = [
        _guideline_link_line(root, doc_path=doc_path, rel_path=rel_path)
        for rel_path in tuple(policy.GUIDELINE_REFERENCE_PATHS)
    ]
    return '\n'.join(lines) + '\n'


def _guideline_link_line(
    root: Path,
    *,
    doc_path: Path,
    rel_path: str,
    indent: str = '',
) -> str:
    return f'{indent}- {_guideline_target_link(root, doc_path=doc_path, rel_path=rel_path)}'


def _guideline_link_list(
    root: Path,
    *,
    doc_path: Path,
    rel_paths: Sequence[str],
) -> str:
    return ', '.join(
        _guideline_target_link(root, doc_path=doc_path, rel_path=rel_path) for rel_path in rel_paths
    )


def _guideline_target_link(
    root: Path,
    *,
    doc_path: Path,
    rel_path: str,
    label: str | None = None,
) -> str:
    target = Path(rel_path)
    is_dir = rel_path.endswith('/') or (root / target).is_dir()
    title = label if label is not None else _document_title(root / target)
    return f'[{title}]({_relative_link(doc_path, target, is_dir=is_dir)})'


def _document_title(path: Path) -> str:
    if path.exists():
        _, lines = read_text_lines(path, encoding='utf-8')
        for line in lines:
            title = line.removeprefix('# ').strip()
            if title != line:
                return title
    return path.stem.replace('_', ' ').replace('-', ' ').title()


def _render_package_inventory(root: Path, *, doc_path: Path) -> str:
    package_root = root / 'packages'
    active = _active_package_names(root)
    headers = ('Package', 'Location')
    rows: list[tuple[str, str]] = []
    if not package_root.is_dir():
        return '\n'.join(_format_markdown_table(headers, rows)) + '\n'
    for package in sorted(path for path in package_root.iterdir() if path.is_dir()):
        if active is not None and package.name not in active:
            continue
        target = package / 'README.md' if (package / 'README.md').exists() else package
        rel = _relative_link(doc_path, target.relative_to(root), is_dir=target.is_dir())
        rows.append((f'`{package.name}`', f'[`packages/{package.name}`]({rel})'))
    return '\n'.join(_format_markdown_table(headers, rows)) + '\n'


def _format_markdown_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
) -> list[str]:
    widths = [len(value) for value in headers]
    for row in rows:
        widths = [max(width, len(value)) for width, value in zip(widths, row, strict=False)]
    lines = [_format_markdown_row(headers, widths)]
    lines.append(_format_markdown_row(tuple('-' * width for width in widths), widths))
    lines.extend(_format_markdown_row(row, widths) for row in rows)
    return lines


def _format_markdown_row(values: Sequence[str], widths: Sequence[int]) -> str:
    return (
        '| '
        + ' | '.join(value.ljust(width) for value, width in zip(values, widths, strict=False))
        + ' |'
    )


def _active_package_names(root: Path) -> set[str] | None:
    path = root / '.config/tooling/repo/package_metadata.toml'
    try:
        payload = load_optional_toml_mapping(path)
    except (OSError, TypeError, ValueError):
        return None
    names = set()
    for row in mapping_sequence(payload.get('package')):
        if row.get('disposition', 'keep') != 'keep':
            continue
        name = str(row.get('name', '')).strip()
        if name:
            names.add(name)
    return names or None


def _relative_link(doc_path: Path, target: Path, *, is_dir: bool) -> str:
    rel = posixpath.relpath(target.as_posix(), start=doc_path.parent.as_posix() or '.')
    if is_dir and not rel.endswith('/'):
        rel += '/'
    return rel


def _read_junit(report: Path) -> dict[str, str]:
    if not report.exists():
        return {}
    root = _SafeElementTree.fromstring(read_text(report, encoding='utf-8'))
    suite = root if root.tag == 'testsuite' else root.find('testsuite')
    if suite is None:
        return {}
    return {
        key: suite.attrib.get(key, '')
        for key in ('tests', 'failures', 'errors', 'skipped', 'timestamp')
    }


def _read_coverage(path: Path) -> float | None:
    if not path.exists():
        return None
    try:
        payload = load_json_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return None
    totals = mapping_or_empty(payload.get('totals'))
    value = totals.get('percent_covered') or totals.get('line_rate')
    try:
        numeric = float_value(value)
    except (TypeError, ValueError):
        return None
    return numeric / 100 if numeric > 1 else numeric


def _read_coverage_fail_under(pyproject: Path) -> float | None:
    if not pyproject.exists():
        return None
    try:
        payload = load_optional_toml_mapping(pyproject)
    except (OSError, TypeError, ValueError):
        return None
    tool = mapping_or_empty(payload.get('tool'))
    coverage = mapping_or_empty(tool.get('coverage'))
    report = mapping_or_empty(coverage.get('report'))
    value = report.get('fail_under')
    try:
        numeric = float_value(value)
    except (TypeError, ValueError):
        return None
    return numeric / 100 if numeric > 1 else numeric


def _read_python_policy(pyproject: Path) -> dict[str, str]:
    if not pyproject.exists():
        return {}
    try:
        payload = load_optional_toml_mapping(pyproject)
    except (OSError, TypeError, ValueError):
        return {}
    tool = mapping_or_empty(payload.get('tool'))
    di_effect = mapping_or_empty(tool.get('di_effect'))
    policy = mapping_or_empty(di_effect.get('python'))
    return {key: str(policy.get(key, '')) for key in ('min', 'max', 'default') if key in policy}


def _read_summary(summary: Path) -> dict[str, str]:
    if not summary.exists():
        return {}
    try:
        payload = load_json_mapping(summary, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return {}
    run = mapping_or_empty(payload.get('run'))
    git = mapping_or_empty(run.get('git'))
    collection = mapping_or_empty(payload.get('collection'))
    return {
        'status': str(payload.get('status', '')),
        'start': str(run.get('start', '')),
        'end': str(run.get('end', '')),
        'report_commit': str(git.get('commit', '')),
        'report_dirty': str(git.get('dirty', '')),
        'targets': ', '.join(string_sequence(run.get('targets'))),
        'selected': str(collection.get('selected', '0')),
        'deselected': str(collection.get('deselected', '0')),
        'total': str(collection.get('total', '0')),
    }


def _read_adr_counts(_path: Path) -> dict[str, int]:
    return {'total': 0}


def _format_test_collection(summary: dict[str, str], junit: dict[str, str]) -> str:
    try:
        selected = int(summary.get('selected', '0'))
        deselected = int(summary.get('deselected', '0'))
        total = int(summary.get('total', '0'))
        tests = int(junit.get('tests', '0'))
    except ValueError:
        return 'collection summary unavailable'
    if selected <= 0 or total <= 0 or selected != tests:
        return 'collection summary unavailable'
    return f'selected {selected}, deselected {deselected}, collection total {total}'


def _format_test_scope(summary: dict[str, str]) -> str:
    targets = summary.get('targets', '').strip()
    return f'explicit targets: {targets}' if targets else 'scope unavailable'


def _format_test_evidence(summary: dict[str, str], _checkout_head: str) -> str:
    parts = []
    if summary.get('status'):
        parts.append(summary['status'])
    if summary.get('end'):
        parts.append('end {}'.format(summary['end']))
    if summary.get('report_commit'):
        parts.append('report commit {}'.format(summary['report_commit']))
    if summary.get('report_dirty'):
        parts.append('report dirty {}'.format(summary['report_dirty']))
    return ', '.join(parts)


def _render_status_metrics(root: Path) -> str:
    junit = _read_junit(root / 'var/reports/junit.xml')
    coverage = _read_coverage(root / 'coverage.json')
    fail_under = _read_coverage_fail_under(root / 'pyproject.toml')
    summary = _read_summary(root / 'var/reports/test-summary.json')
    lines = []
    if junit:
        lines.append(
            '- Tests (latest junit): {tests} total, {failures} failed, {errors} errors, {skipped} skipped'.format(
                **junit
            )
        )
    lines.append(f'- Test collection: {_format_test_collection(summary, junit)}')
    lines.append(f'- Test scope: {_format_test_scope(summary)}')
    if coverage is not None and fail_under is not None:
        status = 'below threshold' if coverage < fail_under else 'meets threshold'
        lines.append(
            f'- Coverage (line-rate): {coverage:.2%} vs fail-under {fail_under:.2%} ({status})'
        )
    evidence = _format_test_evidence(summary, '')
    if evidence:
        lines.append(f'- Test evidence: {evidence}')
    return '\n'.join(lines) + '\n'


def _count_packages(packages_root: Path) -> int:
    root = packages_root.parent
    active = _active_package_names(root)
    if active is not None:
        return len(active)
    if not packages_root.is_dir():
        return 0
    return sum(1 for path in packages_root.iterdir() if path.is_dir())
