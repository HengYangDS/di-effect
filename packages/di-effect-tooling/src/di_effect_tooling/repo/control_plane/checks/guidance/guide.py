"""Fail when tracked agent entrypoint guidance drifts from the contract policy."""

# ============================================================================
# Imports
# ============================================================================

import posixpath
import re
from collections.abc import Sequence
from pathlib import Path
from re import Pattern

from attrs import field
from attrs import frozen

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    AGENT_GUIDE_CONTRACT_POLICY_PATH,
)
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)
from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology_strict
from di_effect_tooling.repo.repo_ontology.rules_projection import SURFACE_COVERAGE_MATRIX_END
from di_effect_tooling.repo.repo_ontology.rules_projection import SURFACE_COVERAGE_MATRIX_START
from di_effect_tooling.repo.repo_ontology.rules_projection import render_surface_coverage_matrix
from di_effect_tooling.repo.repo_ontology.rules_projection import surface_coverage_rows
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import DOCTOR_ROOT_MODULE
from di_effect_tooling.repo.runtime.markdown.reference_labels import ReferenceLabelPolicy
from di_effect_tooling.repo.runtime.markdown.reference_labels import (
    collect_reference_label_line_findings,
)
from di_effect_tooling.repo.runtime.markdown.reference_labels import load_reference_label_policy
from di_effect_tooling.repo.runtime.markdown.structure import iter_visible_markdown_lines
from di_effect_tooling.repo.runtime.markdown.structure import markdown_section_lines
from di_effect_tooling.repo.runtime.markdown.structure import markdown_section_tables
from di_effect_tooling.repo.runtime.markdown.structure import markdown_section_titles
from di_effect_tooling.repo.runtime.markdown.structure import normalize_markdown_literal
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root  # noqa: F401
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_AGENTS_PATH = Path('AGENTS.md')
RULES_ROOT_PATH = Path('rules/README.md')
AGENT_GUIDE_PATH = Path('rules/agents/agents.md')
HEADING_RE = re.compile(r'^(?P<level>#{1,6})\s+(?P<title>.+?)\s*$')
SECTION_RE = re.compile(r'^##\s+(?P<title>.+?)\s*$')
LINK_RE = re.compile(r'\[[^\]]+\]\((?P<target>[^)#]+)(?:#[^)]+)?\)')
REFERENCE_LINK_RE = re.compile(r'\[[^\]]+\]\[(?P<label>[^\]]+)\]')
REFERENCE_DEFINITION_RE = re.compile(r'^\[(?P<label>[^\]]+)\]:\s*(?P<target>\S+)', re.MULTILINE)
NEGATIVE_RETIRED_CONTEXT_TOKENS = (
    'do not',
    'historical',
    'compatibility',
    'forbidden',
    'residue',
    'projection',
)
_STATIC_RETIRED_PUBLIC_GUIDANCE_RULES: tuple[tuple[Pattern[str], str], ...] = (
    (
        re.compile(
            r'python\s+-m\s+(?:scripts\.git|di_effect_tooling\.repo\.commands\.git)\.[A-Za-z0-9_.-]+'
        ),
        'uses noncanonical di_effect_tooling.repo.commands.git command guidance; use `di-effect repo ...` instead',
    ),
)
RETIRED_PUBLIC_GUIDANCE_RULES: tuple[tuple[Pattern[str], str], ...] = ()


@frozen
class _DocumentContract:
    rel_path: str
    sections: tuple[str, ...] = field(factory=tuple, converter=tuple)
    targets: tuple[tuple[str, tuple[str, ...]], ...] = field(factory=tuple, converter=tuple)
    markers: tuple[str, ...] = field(factory=tuple, converter=tuple)
    section_markers: tuple[tuple[str, tuple[str, ...]], ...] = field(
        factory=tuple,
        converter=tuple,
    )
    max_heading_level: int | None = None
    retired_public_guidance: bool = False
    rules_root_coverage: bool = False


# ============================================================================
# Private Helpers
# ============================================================================


def _build_command_plane_retired_public_guidance_rules() -> Sequence[tuple[Pattern[str], str]]:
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


def _reference_targets(*, source_rel: str, text: str) -> dict[str, str]:
    pairs = (
        (
            _reference_label(str(match.group('label'))),
            _resolve_link_target(source_rel=source_rel, target=str(match.group('target'))),
        )
        for match in REFERENCE_DEFINITION_RE.finditer(text)
    )
    return {label: target for label, target in pairs if label and target}


def _section_targets(
    *,
    source_rel: str,
    lines: Sequence[str],
    reference_targets: dict[str, str] | None = None,
) -> list[str]:
    targets: list[str] = []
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
) -> list[str]:
    issues: list[str] = []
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
) -> list[str]:
    actual = _section_targets(
        source_rel=rel_path,
        lines=markdown_section_lines(text, section, SECTION_RE),
        reference_targets=_reference_targets(source_rel=rel_path, text=text),
    )
    if tuple(actual) == tuple(expected):
        return []
    return [f'{rel_path}#{section} targets drifted: expected {list(expected)!r}, found {actual!r}']


def _check_markers(*, rel_path: str, text: str, markers: Sequence[str]) -> list[str]:
    normalized_text = normalize_markdown_literal(text)
    return [
        f'{rel_path} missing required marker {marker!r}'
        for marker in markers
        if normalize_markdown_literal(marker) not in normalized_text
    ]


def _check_section_markers(
    *,
    rel_path: str,
    text: str,
    section: str,
    markers: Sequence[str],
) -> list[str]:
    section_text = '\n'.join(markdown_section_lines(text, section, SECTION_RE))
    return _check_markers(rel_path=f'{rel_path}#{section}', text=section_text, markers=markers)


def _expected_rules_root_coverage_rows(root: Path) -> tuple[tuple[str, ...], ...]:
    return surface_coverage_rows(load_repo_ontology_strict(root))


def _render_rules_root_coverage_matrix(root: Path) -> str:
    policy = load_agent_guide_contract_policy()
    return render_surface_coverage_matrix(
        _expected_rules_root_coverage_rows(root),
        header=tuple(policy.RULES_ROOT_COVERAGE_TABLE_HEADERS),
    )


def _check_rules_root_coverage_matrix(*, root: Path, text: str) -> list[str]:
    policy = load_agent_guide_contract_policy()
    expected_header = tuple(policy.RULES_ROOT_COVERAGE_TABLE_HEADERS)
    issues: list[str] = []
    if SURFACE_COVERAGE_MATRIX_START not in text or SURFACE_COVERAGE_MATRIX_END not in text:
        issues.append(
            f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract missing RepoOS coverage projection markers'
        )
    try:
        expected_rows = _expected_rules_root_coverage_rows(root)
    except ValueError as exc:
        return [f'{RULES_ROOT_PATH.as_posix()}#Coverage Contract RepoOS coverage invalid: {exc}']
    for header, rows in markdown_section_tables(text, 'Coverage Contract', SECTION_RE):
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
    rows: Sequence[tuple[str, ...]],
    expected_rows: Sequence[tuple[str, ...]],
) -> list[str]:
    actual_by_surface = {row[0]: row for row in rows if row}
    expected_by_surface = {row[0]: row for row in expected_rows if row}
    issues: list[str] = []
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


def _check_max_heading_level(*, rel_path: str, text: str, max_level: int) -> list[str]:
    issues: list[str] = []
    for line_no, line in iter_visible_markdown_lines(text):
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


def _check_duplicate_headings(*, rel_path: str, text: str) -> list[str]:
    issues: list[str] = []
    seen: dict[tuple[int, str], int] = {}
    for line_no, line in iter_visible_markdown_lines(text):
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


def _check_retired_public_guidance(*, rel_path: str, text: str) -> list[str]:
    issues: list[str] = []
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


def _fallback_visible_repo_paths(root: Path) -> list[str]:
    return sorted(
        {
            rel_path
            for path in root.rglob('*')
            if path.is_file() and '.git' not in path.relative_to(root).parts
            for rel_path in (normalize_rel_path(path.relative_to(root).as_posix()),)
            if rel_path and rel_path != '.'
        }
    )


def _visible_repo_paths(root: Path) -> list[str]:
    git_visible = git_ls_files(root, ['.'], include_untracked=True, suffixes=None)
    if not git_visible:
        return _fallback_visible_repo_paths(root)
    rel_paths: list[str] = []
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
    return bool(parts) and (
        parts[-1] == 'AGENTS.md'
        or 'agents' in parts
        or 'agent_directives' in parts
        or parts[-1] == 'agent_manifest.json'
    )


def _matches_allowed_agent_protocol_surface(rel_path: str, policy: RuntimeNamespace) -> bool:
    normalized = normalize_rel_path(rel_path)
    return (
        normalized in policy.AGENT_PROTOCOL_SURFACE_EXACT_PATHS
        or any(
            normalized.startswith(prefix) for prefix in policy.AGENT_PROTOCOL_SURFACE_PREFIX_PATHS
        )
        or matches_any_path_glob(normalized, policy.AGENT_PROTOCOL_SURFACE_GLOB_PATHS)
    )


def _collect_agent_protocol_surface_issues(
    visible_paths: Sequence[str], policy: RuntimeNamespace
) -> list[str]:
    issues: list[str] = []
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
) -> list[str]:
    return [
        rel_path
        for rel_path in visible_paths
        if matches_any_path_glob(rel_path, policy.RULE_CONTRACT_PATH_GLOBS)
    ]


def _classified_rule_paths(
    *,
    rule_contract_paths: Sequence[str],
    policy: RuntimeNamespace,
) -> frozenset[str]:
    return frozenset(
        _rule_classification_memberships(
            rule_contract_paths=rule_contract_paths,
            policy=policy,
        )
    )


def _rule_classification_memberships(
    *,
    rule_contract_paths: Sequence[str],
    policy: RuntimeNamespace,
) -> dict[str, tuple[str, ...]]:
    memberships: dict[str, list[str]] = {}

    def add(category: str, rel_paths: Sequence[str]) -> None:
        for rel_path in rel_paths:
            memberships.setdefault(rel_path, []).append(category)

    base_paths = {
        RULES_ROOT_PATH.as_posix(),
        AGENT_GUIDE_PATH.as_posix(),
    }
    add('base entrypoint', tuple(sorted(base_paths)))
    add('rule_surface', tuple(str(contract.path) for contract in policy.RULE_SURFACE_CONTRACTS))
    add('rule_contract', tuple(rule_contract_paths))
    return {rel_path: tuple(categories) for rel_path, categories in memberships.items()}


def _collect_rule_classification_overlap_issues(
    memberships: dict[str, tuple[str, ...]],
) -> list[str]:
    issues: list[str] = []
    for rel_path, categories in sorted(memberships.items()):
        if len(categories) <= 1:
            continue
        issues.append(
            f'{rel_path}: rules Markdown has overlapping agent guide contract classifications '
            f'{list(categories)!r}; keep each rules document in exactly one of base entrypoint, '
            'rule_surface, or rule_contract'
        )
    return issues


def _guideline_taxonomy_memberships(policy: RuntimeNamespace) -> dict[str, tuple[str, ...]]:
    memberships: dict[str, list[str]] = {}

    def add(category: str, rel_paths: Sequence[str]) -> None:
        for rel_path in rel_paths:
            memberships.setdefault(rel_path, []).append(category)

    add('index', tuple(policy.GUIDELINE_INDEX_PATHS))
    add('decision', tuple(policy.GUIDELINE_DECISION_PATHS))
    add('metadata', tuple(policy.GUIDELINE_METADATA_PATHS))
    add('reference', tuple(policy.GUIDELINE_REFERENCE_PATHS))
    return {rel_path: tuple(categories) for rel_path, categories in memberships.items()}


def _guideline_split_paths(visible_paths: Sequence[str]) -> tuple[str, ...]:
    return tuple(
        rel_path
        for rel_path in visible_paths
        if rel_path.startswith('rules/guidelines/') and rel_path.endswith('.md')
    )


def _line_count(text: str) -> int:
    return len(text.splitlines())


def _guideline_line_limits(policy: RuntimeNamespace) -> dict[str, int]:
    return {
        'index': int(policy.GUIDELINE_MAX_INDEX_LINES),
        'decision': int(policy.GUIDELINE_MAX_DECISION_LINES),
        'metadata': int(policy.GUIDELINE_MAX_METADATA_LINES),
        'reference': int(policy.GUIDELINE_MAX_REFERENCE_LINES),
    }


def _collect_guideline_route_issues(
    *,
    memberships: dict[str, tuple[str, ...]],
    policy: RuntimeNamespace,
) -> list[str]:
    issues: list[str] = []
    route_paths = _guideline_route_paths(policy)
    declared_guidelines = set(memberships)
    route_allowed = set(policy.GUIDELINE_DECISION_PATHS) | set(policy.GUIDELINE_REFERENCE_PATHS)
    for rel_path in sorted(route_paths.difference(declared_guidelines)):
        issues.append(
            f'{rel_path}: guideline route step targets a path outside guideline_taxonomy; '
            'add the path to the taxonomy or remove it from route_steps'
        )
    for rel_path in sorted(route_paths.difference(route_allowed)):
        issues.append(
            f'{rel_path}: guideline route step must point to decision or reference material; '
            'entrypoint, index, and metadata files cannot own the decision route'
        )
    return issues


def _collect_guideline_taxonomy_issues(
    *,
    visible_paths: Sequence[str],
    documents: dict[str, str],
    policy: RuntimeNamespace,
) -> list[str]:
    issues: list[str] = []
    memberships = _guideline_taxonomy_memberships(policy)
    visible_guidelines = set(_guideline_split_paths(visible_paths))
    declared_guidelines = set(memberships)

    for rel_path in sorted(visible_guidelines.difference(declared_guidelines)):
        issues.append(
            f'{rel_path}: guideline document is not classified by guideline_taxonomy; '
            'add it to index_paths, decision_paths, metadata_paths, or reference_paths'
        )
    for rel_path in sorted(declared_guidelines.difference(visible_guidelines)):
        issues.append(f'{rel_path}: guideline_taxonomy declares a missing guideline document')
    for rel_path, categories in sorted(memberships.items()):
        if len(categories) <= 1:
            continue
        issues.append(
            f'{rel_path}: guideline document has overlapping guideline_taxonomy categories '
            f'{list(categories)!r}; keep each guideline split document in exactly one category'
        )

    expected_bundle = (
        *tuple(policy.GUIDELINE_DECISION_PATHS),
        *tuple(policy.GUIDELINE_REFERENCE_PATHS),
        *tuple(policy.GUIDELINE_METADATA_PATHS),
    )
    actual_bundle = tuple(policy.GUIDELINE_BUNDLE_SOURCE_PATHS)
    if actual_bundle != expected_bundle:
        issues.append(
            'guideline_taxonomy.bundle_order must equal decision_paths + reference_paths + '
            f'metadata_paths: expected {list(expected_bundle)!r}, found {list(actual_bundle)!r}'
        )

    issues.extend(_collect_guideline_route_issues(memberships=memberships, policy=policy))

    line_limits = _guideline_line_limits(policy)
    for rel_path, categories in sorted(memberships.items()):
        text = documents.get(rel_path)
        if text is None:
            continue
        category = categories[0]
        line_limit = line_limits[category]
        actual_lines = _line_count(text)
        if actual_lines <= line_limit:
            continue
        issues.append(
            f'{rel_path}: guideline {category} document has {actual_lines} lines; '
            f'max is {line_limit}. Split reference data, compact prose, or move facts to the '
            'owning SSOT'
        )
    return issues


def _guideline_route_paths(policy: RuntimeNamespace) -> set[str]:
    paths: set[str] = set()
    for row in policy.GUIDELINE_ROUTE_STEPS:
        raw_paths = getattr(row, 'paths', ())
        if not isinstance(raw_paths, tuple):
            continue
        paths.update(str(path) for path in raw_paths)
    return paths


def _collect_unclassified_rule_document_issues(
    visible_paths: Sequence[str],
    *,
    classified_rule_paths: frozenset[str],
) -> list[str]:
    issues: list[str] = []
    for rel_path in visible_paths:
        if not rel_path.startswith('rules/') or not rel_path.endswith('.md'):
            continue
        if rel_path in classified_rule_paths:
            continue
        issues.append(
            f'{rel_path}: rules Markdown is not classified by the agent guide contract policy; '
            'add it to rule_surfaces or rule_contracts.path_globs, or remove the ungoverned rule '
            'surface'
        )
    return issues


def _collect_rule_tree_contract_issues(
    root: Path,
    documents: dict[str, str],
    visible_paths: Sequence[str],
    policy: RuntimeNamespace,
) -> list[str]:
    issues: list[str] = []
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
            text = read_text(root / Path(rel_path), encoding='utf-8')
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


def _collect_semantic_reference_label_issues(
    documents: dict[str, str],
    policy: ReferenceLabelPolicy,
) -> list[str]:
    issues: list[str] = []
    for rel_path, text in sorted(documents.items()):
        issues.extend(
            collect_reference_label_line_findings(
                Path(rel_path),
                text.splitlines(keepends=True),
                policy=policy,
            )
        )
    return issues


def _base_document_contracts(policy: RuntimeNamespace) -> tuple[_DocumentContract, ...]:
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
            section_markers=(('Contract', policy.RULES_ROOT_RULE_KERNEL_FIELDS),),
            max_heading_level=int(policy.AGENT_GUIDE_MAX_HEADING_LEVEL),
            retired_public_guidance=True,
        ),
    )


def _rule_surface_contracts(policy: RuntimeNamespace) -> tuple[_DocumentContract, ...]:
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
) -> tuple[_DocumentContract, ...]:
    contract_markers = policy.RULE_CONTRACT_FIELDS or policy.RULES_ROOT_RULE_KERNEL_FIELDS
    reference_markers = policy.RULE_CONTRACT_REFERENCE_MARKERS
    max_heading_level = int(policy.RULE_CONTRACT_MAX_HEADING_LEVEL)
    contracts = []
    for rel_path in rel_paths:
        section_markers = contract_markers
        if matches_any_path_glob(rel_path, policy.RULE_CONTRACT_REFERENCE_PATH_GLOBS):
            section_markers = (*section_markers, *reference_markers)
        contracts.append(
            _DocumentContract(
                rel_path=rel_path,
                sections=('Contract',),
                section_markers=(('Contract', section_markers),),
                max_heading_level=max_heading_level,
                retired_public_guidance=True,
            )
        )
    return tuple(contracts)


def _collect_document_contract_issues(
    *,
    root: Path,
    text: str,
    contract: _DocumentContract,
) -> list[str]:
    issues: list[str] = []
    rel_path = contract.rel_path
    if contract.sections:
        issues.extend(
            _check_section_sequence(
                rel_path=rel_path,
                actual=markdown_section_titles(text, SECTION_RE),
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


def _collect_issues(root: Path) -> list[str]:
    policy = load_agent_guide_contract_policy()
    visible_paths = _visible_repo_paths(root)
    issues: list[str] = []
    issues.extend(_collect_agent_protocol_surface_issues(visible_paths, policy))
    rule_contract_paths = _rule_contract_paths(visible_paths, policy)
    rule_memberships = _rule_classification_memberships(
        rule_contract_paths=rule_contract_paths,
        policy=policy,
    )
    classified_rule_paths = frozenset(rule_memberships)
    issues.extend(_collect_rule_classification_overlap_issues(rule_memberships))
    issues.extend(
        _collect_unclassified_rule_document_issues(
            visible_paths,
            classified_rule_paths=classified_rule_paths,
        )
    )
    documents: dict[str, str] = {
        rel_path: read_text(root / Path(rel_path), encoding='utf-8')
        for rel_path in (
            ROOT_AGENTS_PATH.as_posix(),
            RULES_ROOT_PATH.as_posix(),
            AGENT_GUIDE_PATH.as_posix(),
            *(str(contract.path) for contract in policy.RULE_SURFACE_CONTRACTS),
            *rule_contract_paths,
        )
    }
    issues.extend(
        _collect_guideline_taxonomy_issues(
            visible_paths=visible_paths,
            documents=documents,
            policy=policy,
        )
    )
    issues.extend(_collect_rule_tree_contract_issues(root, documents, visible_paths, policy))
    issues.extend(
        _collect_semantic_reference_label_issues(
            documents,
            load_reference_label_policy(root),
        )
    )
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
main = RootIssueCheck(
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
