"""Fail when tracked agent entrypoint guidance drifts from the contract policy."""

# ============================================================================
# Imports
# ============================================================================

import posixpath
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    AGENT_GUIDE_CONTRACT_POLICY_PATH,
)
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)
from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology_strict
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import DOCTOR_ROOT_MODULE
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root  # noqa: F401
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

ROOT_AGENTS_PATH = Path('AGENTS.md')

# ============================================================================
# Types and Constants
# ============================================================================

RULES_ROOT_PATH = Path('rules/README.md')
AGENT_GUIDE_PATH = Path('rules/agents/agents.md')
HEADING_RE = re.compile(r'^(?P<level>#{1,6})\s+(?P<title>.+?)\s*$')
SECTION_RE = re.compile(r'^##\s+(?P<title>.+?)\s*$')
LINK_RE = re.compile(r'\[[^\]]+\]\((?P<target>[^)#]+)(?:#[^)]+)?\)')
REFERENCE_LINK_RE = re.compile(r'\[[^\]]+\]\[(?P<label>[^\]]+)\]')
REFERENCE_DEFINITION_RE = re.compile(r'^\[(?P<label>[^\]]+)\]:\s*(?P<target>\S+)')
NEGATIVE_RETIRED_CONTEXT_TOKENS = (
    'do not',
    'historical',
    'compatibility',
    'forbidden',
    'residue',
    'projection',
)
_STATIC_RETIRED_PUBLIC_GUIDANCE_RULES: Tuple[Tuple[Pattern[str], str], ...] = (
    (
        re.compile(
            r'python\s+-m\s+(?:scripts\.git|di_effect_tooling\.repo\.commands\.git)\.[A-Za-z0-9_.-]+'
        ),
        'uses noncanonical di_effect_tooling.repo.commands.git command guidance; use `di-effect repo ...` instead',
    ),
)
RETIRED_PUBLIC_GUIDANCE_RULES: Tuple[Tuple[Pattern[str], str], ...] = ()
_MIN_MARKDOWN_TABLE_LINES = 2
MARKDOWN_ESCAPED_LITERAL_RE = re.compile(r'\\([\\`*_{}\[\]()#+\-.!<>|])')
_COVERAGE_MATRIX_START = '<!-- repoos:surface-coverage:start -->'
_COVERAGE_MATRIX_END = '<!-- repoos:surface-coverage:end -->'


@frozen
class _DocumentContract:
    """Declarative guide checks for one tracked markdown document."""

    rel_path: str
    sections: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    targets: Tuple[Tuple[str, Tuple[str, ...]], ...] = field(factory=tuple, converter=tuple)
    markers: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    section_markers: Tuple[Tuple[str, Tuple[str, ...]], ...] = field(
        factory=tuple,
        converter=tuple,
    )
    max_heading_level: Optional[int] = None
    retired_public_guidance: bool = False
    rules_root_coverage: bool = False


# ============================================================================
# Private Helpers
# ============================================================================


def _read_repo_file(root: Path, rel_path: Path) -> str:
    return read_text(root / rel_path, encoding='utf-8')


def _build_command_plane_retired_public_guidance_rules() -> Sequence[Tuple[Pattern[str], str]]:
    seen = set()
    rules = []
    for spec in iter_command_plane_command_specs():
        message = 'uses retired public command guidance; use `{}` instead'.format(
            getattr(spec, 'safe_example', spec.command)
        )
        path_pattern = r'\s+'.join(re.escape(token) for token in spec.path)
        if path_pattern:
            command_pattern = re.compile(
                rf'python\s+-m\s+{re.escape(DOCTOR_ROOT_MODULE)}\s+{path_pattern}(?:\s|$)'
            )
            key = (command_pattern.pattern, message)
            if key not in seen:
                seen.add(key)
                rules.append((command_pattern, message))
        for module in getattr(spec, 'bound_modules', ()):
            normalized = str(module or '').strip()
            if not normalized:
                continue
            pattern = re.compile(rf'python\s+-m\s+{re.escape(normalized)}(?:\s|$)')
            key = (pattern.pattern, message)
            if key in seen:
                continue
            seen.add(key)
            rules.append((pattern, message))
    return tuple(rules)


def _section_titles(text: str) -> List[str]:
    headings: List[str] = []
    for _, line in _markdown_lines_outside_fences(text):
        match = SECTION_RE.match(line)
        if match is not None:
            headings.append(str(match.group('title')).strip())
    return headings


def _section_lines(text: str, heading: str) -> List[str]:
    active = False
    lines: List[str] = []
    in_fence = False
    for line in text.splitlines():
        fence = _markdown_fence_marker(line)
        if fence:
            if active:
                lines.append(line)
            in_fence = not in_fence
            continue
        match = None if in_fence else SECTION_RE.match(line)
        if match is not None:
            current = str(match.group('title')).strip()
            if current == heading:
                active = True
                continue
            if active:
                break
        if active:
            lines.append(line)
    return lines


def _markdown_lines_outside_fences(text: str) -> List[Tuple[int, str]]:
    lines: List[Tuple[int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        if _markdown_fence_marker(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        lines.append((line_no, line))
    return lines


def _markdown_fence_marker(line: str) -> bool:
    stripped = line.lstrip()
    return stripped.startswith(('```', '~~~'))


def _resolve_link_target(*, source_rel: str, target: str) -> str:
    raw_target = str(target).strip().split('#', maxsplit=1)[0]
    if not raw_target:
        return ''
    if '://' in raw_target or raw_target.startswith('mailto:'):
        return ''
    base_dir = posixpath.dirname(source_rel)
    combined = posixpath.normpath(posixpath.join(base_dir, raw_target))
    return normalize_rel_path(combined)


def _reference_label(raw: str) -> str:
    return ' '.join(str(raw).strip().lower().split())


def _reference_targets(*, source_rel: str, text: str) -> Dict[str, str]:
    targets: Dict[str, str] = {}
    for line in text.splitlines():
        match = REFERENCE_DEFINITION_RE.match(line)
        if match is None:
            continue
        label = _reference_label(str(match.group('label')))
        target = _resolve_link_target(source_rel=source_rel, target=str(match.group('target')))
        if label and target:
            targets[label] = target
    return targets


def _section_targets(
    *,
    source_rel: str,
    lines: Sequence[str],
    reference_targets: Optional[Dict[str, str]] = None,
) -> List[str]:
    targets: List[str] = []
    resolved_references = reference_targets or {}
    for line in lines:
        for match in LINK_RE.finditer(line):
            target = _resolve_link_target(source_rel=source_rel, target=str(match.group('target')))
            if not target:
                continue
            targets.append(target)
        for match in REFERENCE_LINK_RE.finditer(line):
            label = _reference_label(str(match.group('label')))
            target = resolved_references.get(label, '')
            if not target:
                continue
            targets.append(target)
    return targets


def _check_section_sequence(
    *,
    rel_path: str,
    actual: Sequence[str],
    expected: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    cursor = 0
    actual_list = list(actual)
    for title in expected:
        try:
            index = actual_list.index(title, cursor)
        except ValueError:
            issues.append(f'{rel_path} missing required section "{title}"')
            continue
        cursor = index + 1
    return issues


def _check_section_targets(
    *,
    rel_path: str,
    text: str,
    section: str,
    expected: Sequence[str],
) -> List[str]:
    actual = _section_targets(
        source_rel=rel_path,
        lines=_section_lines(text, section),
        reference_targets=_reference_targets(source_rel=rel_path, text=text),
    )
    if tuple(actual) == tuple(expected):
        return []
    return [f'{rel_path}#{section} targets drifted: expected {list(expected)!r}, found {actual!r}']


def _check_markers(*, rel_path: str, text: str, markers: Sequence[str]) -> List[str]:
    normalized_text = _normalize_markdown_contract_literal(text)
    return [
        f'{rel_path} missing required marker {marker!r}'
        for marker in markers
        if _normalize_markdown_contract_literal(marker) not in normalized_text
    ]


def _check_section_markers(
    *,
    rel_path: str,
    text: str,
    section: str,
    markers: Sequence[str],
) -> List[str]:
    section_text = '\n'.join(_section_lines(text, section))
    return _check_markers(rel_path=f'{rel_path}#{section}', text=section_text, markers=markers)


def _split_markdown_table_row(line: str) -> Tuple[str, ...]:
    stripped = line.strip()
    if not stripped.startswith('|') or not stripped.endswith('|'):
        return ()
    return tuple(
        _normalize_markdown_contract_literal(cell) for cell in stripped.strip('|').split('|')
    )


def _normalize_markdown_contract_literal(value: object) -> str:
    """Normalize Markdown-rendered literals before comparing contract payloads."""
    collapsed = ' '.join(str(value).strip().split())
    return MARKDOWN_ESCAPED_LITERAL_RE.sub(r'\1', collapsed)


def _is_markdown_separator_row(cells: Sequence[str]) -> bool:
    if not cells:
        return False
    for cell in cells:
        token = str(cell).replace(':', '').replace('-', '').strip()
        if token:
            return False
    return True


def _section_tables(
    text: str, section: str
) -> List[Tuple[Tuple[str, ...], Tuple[Tuple[str, ...], ...]]]:
    tables: List[Tuple[Tuple[str, ...], Tuple[Tuple[str, ...], ...]]] = []
    lines = _section_lines(text, section)
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip().startswith('|'):
            index += 1
            continue
        table_lines = []
        while index < len(lines) and lines[index].strip().startswith('|'):
            table_lines.append(lines[index])
            index += 1
        if len(table_lines) < _MIN_MARKDOWN_TABLE_LINES:
            continue
        header = _split_markdown_table_row(table_lines[0])
        separator = _split_markdown_table_row(table_lines[1])
        if not header or not _is_markdown_separator_row(separator):
            continue
        rows = tuple(
            row
            for row in (_split_markdown_table_row(table_line) for table_line in table_lines[2:])
            if row
        )
        tables.append((header, rows))
    return tables


def _coverage_cell(values: Sequence[str]) -> str:
    return '; '.join(str(value) for value in values)


def _markdown_table_cell(value: object) -> str:
    return str(value).replace('|', '\\|').replace('*', '\\*')


def _expected_rules_root_coverage_rows(root: Path) -> Tuple[Tuple[str, ...], ...]:
    ontology = load_repo_ontology_strict(root)
    coverage_by_path = {
        entry.surface_path: entry for entry in getattr(ontology, 'surface_coverages', ())
    }
    rows: List[Tuple[str, ...]] = []
    for surface in ontology.surface_roles:
        coverage = coverage_by_path.get(surface.path)
        if coverage is None:
            continue
        rows.append(
            (
                surface.path,
                coverage.subject,
                _coverage_cell(coverage.contracts),
                coverage.transition,
                _coverage_cell(coverage.evidence),
                coverage.stop,
            )
        )
    return tuple(rows)


def _render_rules_root_coverage_matrix(root: Path) -> str:
    policy = load_agent_guide_contract_policy()
    header = tuple(policy.RULES_ROOT_COVERAGE_TABLE_HEADERS)
    separator = tuple('---' for _ in header)
    rendered = [
        _COVERAGE_MATRIX_START,
        _render_markdown_table_row(header),
        _render_markdown_table_row(separator),
    ]
    rendered.extend(
        _render_markdown_table_row(row) for row in _expected_rules_root_coverage_rows(root)
    )
    rendered.append(_COVERAGE_MATRIX_END)
    return '\n'.join(rendered)


def _render_markdown_table_row(cells: Sequence[object]) -> str:
    return '| {} |'.format(' | '.join(_markdown_table_cell(cell) for cell in cells))


def _check_rules_root_coverage_matrix(*, root: Path, text: str) -> List[str]:
    policy = load_agent_guide_contract_policy()
    expected_header = tuple(policy.RULES_ROOT_COVERAGE_TABLE_HEADERS)
    issues: List[str] = []
    if _COVERAGE_MATRIX_START not in text or _COVERAGE_MATRIX_END not in text:
        issues.append(
            f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract missing RepoOS coverage projection markers'
        )
    try:
        expected_rows = _expected_rules_root_coverage_rows(root)
    except ValueError as exc:
        return [f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract RepoOS coverage invalid: {exc}']
    for header, rows in _section_tables(text, 'Coverage Contract'):
        if header != expected_header:
            continue
        if rows == expected_rows:
            return issues
        return issues + _coverage_matrix_diff(rows=rows, expected_rows=expected_rows)
    issues.append(
        f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract missing coverage matrix table '
        f'with headers {list(expected_header)}'
    )
    return issues


def _coverage_matrix_diff(
    *,
    rows: Sequence[Tuple[str, ...]],
    expected_rows: Sequence[Tuple[str, ...]],
) -> List[str]:
    actual_by_surface = {row[0]: row for row in rows if row}
    expected_by_surface = {row[0]: row for row in expected_rows if row}
    issues: List[str] = []
    for surface, expected in expected_by_surface.items():
        actual = actual_by_surface.get(surface)
        if actual is None:
            issues.append(
                f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract missing surface {surface!r}'
            )
            continue
        if actual != expected:
            issues.append(
                f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract row for surface '
                f'{surface!r} drifted: expected {expected!r}, found {actual!r}'
            )
    for surface in sorted(set(actual_by_surface).difference(expected_by_surface)):
        issues.append(
            f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract has unexpected surface {surface!r}'
        )
    return issues


def _check_max_heading_level(*, rel_path: str, text: str, max_level: int) -> List[str]:
    issues: List[str] = []
    for line_no, line in _markdown_lines_outside_fences(text):
        match = HEADING_RE.match(line)
        if match is None:
            continue
        level = len(str(match.group('level')))
        if level <= max_level:
            continue
        title = str(match.group('title')).strip()
        issues.append(
            f'{rel_path}:{line_no} heading "{title}" uses level {level}; max is {max_level}'
        )
    return issues


def _check_duplicate_headings(*, rel_path: str, text: str) -> List[str]:
    issues: List[str] = []
    seen: Dict[Tuple[int, str], int] = {}
    for line_no, line in _markdown_lines_outside_fences(text):
        match = HEADING_RE.match(line)
        if match is None:
            continue
        level = len(str(match.group('level')))
        title = str(match.group('title')).strip()
        key = (level, title)
        first_line = seen.get(key)
        if first_line is None:
            seen[key] = line_no
            continue
        issues.append(
            f'{rel_path}:{line_no} duplicates heading "{title}" first declared at line {first_line}'
        )
    return issues


def _check_retired_public_guidance(*, rel_path: str, text: str) -> List[str]:
    issues: List[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        lowered = line.lower()
        if any(token in lowered for token in NEGATIVE_RETIRED_CONTEXT_TOKENS):
            continue
        for pattern, message in RETIRED_PUBLIC_GUIDANCE_RULES:
            if pattern.search(line) is None:
                continue
            issues.append(f'{rel_path}:{line_no} {message}')
            break
    return issues


def _fallback_visible_repo_paths(root: Path) -> List[str]:
    rel_paths: List[str] = []
    for path in root.rglob('*'):
        if not path.is_file():
            continue
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        if '.git' in relative.parts:
            continue
        rel_path = normalize_rel_path(relative.as_posix())
        if not rel_path or rel_path == '.':
            continue
        rel_paths.append(rel_path)
    return sorted(set(rel_paths))


def _visible_repo_paths(root: Path) -> List[str]:
    git_visible = git_ls_files(root, ['.'], include_untracked=True, suffixes=None)
    if not git_visible:
        return _fallback_visible_repo_paths(root)
    rel_paths: List[str] = []
    for path in git_visible:
        try:
            rel_path = normalize_rel_path(path.relative_to(root).as_posix())
        except ValueError:
            continue
        if not rel_path or rel_path == '.':
            continue
        rel_paths.append(rel_path)
    return sorted(set(rel_paths))


def _looks_like_agent_protocol_surface(rel_path: str) -> bool:
    parts = tuple(part for part in normalize_rel_path(rel_path).split('/') if part)
    if not parts:
        return False
    if parts[-1] == 'AGENTS.md':
        return True
    return 'agents' in parts or 'agent_directives' in parts or parts[-1] == 'agent_manifest.json'


def _matches_allowed_agent_protocol_surface(rel_path: str, policy: RuntimeNamespace) -> bool:
    normalized = normalize_rel_path(rel_path)
    if normalized in policy.AGENT_PROTOCOL_SURFACE_EXACT_PATHS:
        return True
    if any(normalized.startswith(prefix) for prefix in policy.AGENT_PROTOCOL_SURFACE_PREFIX_PATHS):
        return True
    return matches_any_path_glob(normalized, policy.AGENT_PROTOCOL_SURFACE_GLOB_PATHS)


def _collect_agent_protocol_surface_issues(
    visible_paths: Sequence[str], policy: RuntimeNamespace
) -> List[str]:
    issues: List[str] = []
    for rel_path in visible_paths:
        if not _looks_like_agent_protocol_surface(rel_path):
            continue
        if _matches_allowed_agent_protocol_surface(rel_path, policy):
            continue
        issues.append(
            f'{rel_path}: uses `agents` protocol naming outside the tracked allowlist; keep '
            '`agents` naming confined to AGENTS.md, rules/agents/, '
            'docs/_meta/agent_* metadata, and skills/*/agents/interface.yaml surfaces'
        )
    return issues


def _rule_contract_paths(
    visible_paths: Sequence[str],
    policy: RuntimeNamespace,
) -> List[str]:
    if not policy.RULE_CONTRACT_PATH_GLOBS:
        return []
    return [
        rel_path
        for rel_path in visible_paths
        if matches_any_path_glob(rel_path, policy.RULE_CONTRACT_PATH_GLOBS)
    ]


def _is_reference_rule_contract_path(rel_path: str, policy: RuntimeNamespace) -> bool:
    return matches_any_path_glob(rel_path, policy.RULE_CONTRACT_REFERENCE_PATH_GLOBS)


def _collect_rule_tree_contract_issues(
    root: Path,
    documents: Dict[str, str],
    visible_paths: Sequence[str],
    policy: RuntimeNamespace,
) -> List[str]:
    issues: List[str] = []
    disallowed_prefixes = tuple(policy.RULE_CONTRACT_DISALLOWED_PATH_PREFIXES)
    max_heading_level = int(policy.RULE_CONTRACT_ALL_RULES_MAX_HEADING_LEVEL)
    for rel_path in visible_paths:
        if any(rel_path.startswith(prefix) for prefix in disallowed_prefixes):
            issues.append(
                f'{rel_path}: retired rule debt path is not allowed; remove the debt instead of resurrecting it'
            )
        if not rel_path.startswith('rules/') or not rel_path.endswith('.md'):
            continue
        text = documents.get(rel_path)
        if text is None:
            text = _read_repo_file(root, Path(rel_path))
            documents[rel_path] = text
        issues.extend(
            _check_max_heading_level(
                rel_path=rel_path,
                text=text,
                max_level=max_heading_level,
            )
        )
        issues.extend(_check_duplicate_headings(rel_path=rel_path, text=text))
    return issues


def _base_document_contracts(policy: RuntimeNamespace) -> Tuple[_DocumentContract, ...]:
    return (
        _DocumentContract(
            rel_path=ROOT_AGENTS_PATH.as_posix(),
            sections=policy.ROOT_AGENTS_REQUIRED_SECTIONS,
            targets=(
                (
                    'Canonical Surfaces',
                    policy.ROOT_AGENTS_CANONICAL_SURFACES,
                ),
            ),
            markers=policy.ROOT_AGENTS_OPERATING_RULE_MARKERS,
            retired_public_guidance=True,
        ),
        _DocumentContract(
            rel_path=RULES_ROOT_PATH.as_posix(),
            sections=policy.RULES_ROOT_REQUIRED_SECTIONS,
            targets=(
                ('Authority Order', policy.RULES_ROOT_AUTHORITY_ORDER),
                ('Entry Points', policy.RULES_ROOT_ENTRY_POINTS),
            ),
            section_markers=(
                (
                    'Tao Alignment',
                    policy.RULES_ROOT_TAO_ALIGNMENT_MARKERS,
                ),
                ('Rule Kernel', policy.RULES_ROOT_RULE_KERNEL_FIELDS),
                (
                    'Coverage Contract',
                    policy.RULES_ROOT_COVERAGE_AXES + policy.RULES_ROOT_COVERAGE_SURFACE_MARKERS,
                ),
            ),
            rules_root_coverage=True,
        ),
        _DocumentContract(
            rel_path=AGENT_GUIDE_PATH.as_posix(),
            sections=policy.AGENT_GUIDE_REQUIRED_SECTIONS,
            targets=(
                ('Authority Order', policy.AGENT_GUIDE_AUTHORITY_ORDER),
                (
                    'Required Reading (SSOT-first)',
                    policy.AGENT_GUIDE_REQUIRED_READING,
                ),
            ),
            markers=policy.AGENT_GUIDE_EXECUTION_MARKERS + policy.AGENT_GUIDE_REPORTING_MARKERS,
            retired_public_guidance=True,
        ),
    )


def _rule_surface_contracts(policy: RuntimeNamespace) -> Tuple[_DocumentContract, ...]:
    return tuple(
        _DocumentContract(
            rel_path=str(contract.path),
            sections=contract.sections,
            section_markers=(('Contract', policy.RULES_ROOT_RULE_KERNEL_FIELDS),),
            markers=contract.markers,
            max_heading_level=int(contract.max_heading_level),
            retired_public_guidance=True,
        )
        for contract in policy.RULE_SURFACE_CONTRACTS
    )


def _rule_contract_document_contracts(
    policy: RuntimeNamespace,
    rel_paths: Sequence[str],
) -> Tuple[_DocumentContract, ...]:
    contract_markers = policy.RULE_CONTRACT_FIELDS or policy.RULES_ROOT_RULE_KERNEL_FIELDS
    reference_markers = policy.RULE_CONTRACT_REFERENCE_MARKERS
    max_heading_level = int(policy.RULE_CONTRACT_MAX_HEADING_LEVEL)
    return tuple(
        _DocumentContract(
            rel_path=rel_path,
            sections=('Contract',),
            section_markers=(('Contract', contract_markers),),
            markers=reference_markers if _is_reference_rule_contract_path(rel_path, policy) else (),
            max_heading_level=max_heading_level,
            retired_public_guidance=True,
        )
        for rel_path in rel_paths
    )


def _collect_document_contract_issues(
    *,
    root: Path,
    text: str,
    contract: _DocumentContract,
) -> List[str]:
    issues: List[str] = []
    rel_path = contract.rel_path
    if contract.sections:
        issues.extend(
            _check_section_sequence(
                rel_path=rel_path,
                actual=_section_titles(text),
                expected=contract.sections,
            )
        )
    for section, expected in contract.targets:
        issues.extend(
            _check_section_targets(
                rel_path=rel_path,
                text=text,
                section=section,
                expected=expected,
            )
        )
    if contract.markers:
        issues.extend(_check_markers(rel_path=rel_path, text=text, markers=contract.markers))
    for section, markers in contract.section_markers:
        issues.extend(
            _check_section_markers(
                rel_path=rel_path,
                text=text,
                section=section,
                markers=markers,
            )
        )
    if contract.max_heading_level is not None:
        issues.extend(
            _check_max_heading_level(
                rel_path=rel_path,
                text=text,
                max_level=contract.max_heading_level,
            )
        )
    if contract.rules_root_coverage:
        issues.extend(_check_rules_root_coverage_matrix(root=root, text=text))
    if contract.retired_public_guidance:
        issues.extend(_check_retired_public_guidance(rel_path=rel_path, text=text))
    return issues


def _collect_issues(root: Path) -> List[str]:
    policy = load_agent_guide_contract_policy()
    visible_paths = _visible_repo_paths(root)
    issues: List[str] = []
    issues.extend(_collect_agent_protocol_surface_issues(visible_paths, policy))
    rule_contract_paths = _rule_contract_paths(visible_paths, policy)
    documents: Dict[str, str] = {
        rel_path: _read_repo_file(root, Path(rel_path))
        for rel_path in (
            ROOT_AGENTS_PATH.as_posix(),
            RULES_ROOT_PATH.as_posix(),
            AGENT_GUIDE_PATH.as_posix(),
            *(str(contract.path) for contract in policy.RULE_SURFACE_CONTRACTS),
            *rule_contract_paths,
        )
    }
    issues.extend(_collect_rule_tree_contract_issues(root, documents, visible_paths, policy))
    document_contracts = (
        *_base_document_contracts(policy),
        *_rule_surface_contracts(policy),
        *_rule_contract_document_contracts(policy, rule_contract_paths),
    )
    for document_contract in document_contracts:
        issues.extend(
            _collect_document_contract_issues(
                root=root,
                text=documents[document_contract.rel_path],
                contract=document_contract,
            )
        )

    return issues


# ============================================================================
# Module State
# ============================================================================

RETIRED_PUBLIC_GUIDANCE_RULES = (
    *_STATIC_RETIRED_PUBLIC_GUIDANCE_RULES,
    *_build_command_plane_retired_public_guidance_rules(),
)
CLI_CHECK = RootIssueCheck(
    'Agent guide contract',
    collect_issues=_collect_issues,
    usage=build_command_plane_tool_text('control-plane.check.guide'),
    description='Fail when tracked agent entrypoint guidance drifts from the contract policy.',
    rows=(
        ('Policy', AGENT_GUIDE_CONTRACT_POLICY_PATH),
        (
            'Entrypoints',
            'AGENTS.md, rules/README.md, rules/agents/*.md, rules/guidelines.md, rules/lint/README.md',
        ),
    ),
    hint='update the tracked entrypoint docs and .config/tooling/repo/agent_guide_contract.toml together',
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
