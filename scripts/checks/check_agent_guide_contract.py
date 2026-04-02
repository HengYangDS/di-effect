#!/usr/bin/env python
"""Fail when tracked agent entrypoint guidance drifts from the contract policy."""

# ============================================================================
# Imports
# ============================================================================

import posixpath
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.agent_guide_contract_policy import AGENT_GUIDE_AUTHORITY_ORDER
from di_effect_tooling.repo.agent_guide_contract_policy import AGENT_GUIDE_BASELINE_MARKERS
from di_effect_tooling.repo.agent_guide_contract_policy import AGENT_GUIDE_CONTRACT_POLICY_PATH
from di_effect_tooling.repo.agent_guide_contract_policy import AGENT_GUIDE_REPORTING_MARKERS
from di_effect_tooling.repo.agent_guide_contract_policy import AGENT_GUIDE_REQUIRED_READING
from di_effect_tooling.repo.agent_guide_contract_policy import AGENT_GUIDE_REQUIRED_SECTIONS
from di_effect_tooling.repo.agent_guide_contract_policy import ROOT_AGENTS_CANONICAL_SURFACES
from di_effect_tooling.repo.agent_guide_contract_policy import ROOT_AGENTS_OPERATING_RULE_MARKERS
from di_effect_tooling.repo.agent_guide_contract_policy import ROOT_AGENTS_REQUIRED_SECTIONS
from di_effect_tooling.repo.agent_guide_contract_policy import RULES_ROOT_AUTHORITY_ORDER
from di_effect_tooling.repo.agent_guide_contract_policy import RULES_ROOT_ENTRY_POINTS
from di_effect_tooling.repo.agent_guide_contract_policy import RULES_ROOT_REQUIRED_SECTIONS
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ROOT_AGENTS_PATH = Path('AGENTS.md')
RULES_ROOT_PATH = Path('rules/README.md')
AGENT_GUIDE_PATH = Path('rules/agents/agents.md')
SECTION_RE = re.compile(r'^##\s+(?P<title>.+?)\s*$')
LINK_RE = re.compile(r'\[[^\]]+\]\((?P<target>[^)#]+)(?:#[^)]+)?\)')

# ============================================================================
# Helpers
# ============================================================================


def _read_repo_file(root: Path, rel_path: Path) -> str:
    """Read one repo-relative text file using UTF-8 with BOM tolerance."""
    return read_text(root / rel_path, encoding='utf-8-sig', errors='replace')


def _section_titles(text: str) -> List[str]:
    """Return level-two markdown headings in document order."""
    headings: List[str] = []
    for line in text.splitlines():
        match = SECTION_RE.match(line)
        if match is not None:
            headings.append(str(match.group('title')).strip())
    return headings


def _section_lines(text: str, heading: str) -> List[str]:
    """Return lines that belong to one named level-two markdown section."""
    active = False
    lines: List[str] = []
    for line in text.splitlines():
        match = SECTION_RE.match(line)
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


def _resolve_link_target(*, source_rel: str, target: str) -> str:
    """Resolve one markdown link target into repo-relative POSIX form."""
    raw_target = str(target).strip()
    if not raw_target:
        return ''
    if '://' in raw_target or raw_target.startswith('mailto:'):
        return ''
    base_dir = posixpath.dirname(source_rel)
    combined = posixpath.normpath(posixpath.join(base_dir, raw_target))
    return normalize_rel_path(combined)


def _section_targets(*, source_rel: str, lines: Sequence[str]) -> List[str]:
    """Return normalized repo-relative markdown link targets from one section body."""
    targets: List[str] = []
    for line in lines:
        for match in LINK_RE.finditer(line):
            target = _resolve_link_target(source_rel=source_rel, target=str(match.group('target')))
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
    """Return issues when required headings are missing or out of order."""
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
    """Return issues when one section's link targets drift from policy order."""
    actual = _section_targets(source_rel=rel_path, lines=_section_lines(text, section))
    if tuple(actual) == tuple(expected):
        return []
    return [
        '{0}#{1} targets drifted: expected {2!r}, found {3!r}'.format(
            rel_path,
            section,
            list(expected),
            actual,
        )
    ]


def _check_markers(*, rel_path: str, text: str, markers: Sequence[str]) -> List[str]:
    """Return issues for missing required literal markers."""
    issues: List[str] = []
    normalized_text = ' '.join(text.split())
    for marker in markers:
        normalized_marker = ' '.join(str(marker).split())
        if normalized_marker not in normalized_text:
            issues.append('{0} missing required marker {1!r}'.format(rel_path, marker))
    return issues


def _collect_issues(root: Path) -> List[str]:
    """Collect agent guidance contract drift issues."""
    issues: List[str] = []
    documents: Dict[str, str] = {
        ROOT_AGENTS_PATH.as_posix(): _read_repo_file(root, ROOT_AGENTS_PATH),
        RULES_ROOT_PATH.as_posix(): _read_repo_file(root, RULES_ROOT_PATH),
        AGENT_GUIDE_PATH.as_posix(): _read_repo_file(root, AGENT_GUIDE_PATH),
    }

    root_agents_rel = ROOT_AGENTS_PATH.as_posix()
    root_agents_text = documents[root_agents_rel]
    issues.extend(
        _check_section_sequence(
            rel_path=root_agents_rel,
            actual=_section_titles(root_agents_text),
            expected=ROOT_AGENTS_REQUIRED_SECTIONS,
        )
    )
    issues.extend(
        _check_section_targets(
            rel_path=root_agents_rel,
            text=root_agents_text,
            section='Canonical Surfaces',
            expected=ROOT_AGENTS_CANONICAL_SURFACES,
        )
    )
    issues.extend(
        _check_markers(
            rel_path=root_agents_rel,
            text=root_agents_text,
            markers=ROOT_AGENTS_OPERATING_RULE_MARKERS,
        )
    )

    rules_root_rel = RULES_ROOT_PATH.as_posix()
    rules_root_text = documents[rules_root_rel]
    issues.extend(
        _check_section_sequence(
            rel_path=rules_root_rel,
            actual=_section_titles(rules_root_text),
            expected=RULES_ROOT_REQUIRED_SECTIONS,
        )
    )
    issues.extend(
        _check_section_targets(
            rel_path=rules_root_rel,
            text=rules_root_text,
            section='Authority Order',
            expected=RULES_ROOT_AUTHORITY_ORDER,
        )
    )
    issues.extend(
        _check_section_targets(
            rel_path=rules_root_rel,
            text=rules_root_text,
            section='Entry Points',
            expected=RULES_ROOT_ENTRY_POINTS,
        )
    )

    agent_guide_rel = AGENT_GUIDE_PATH.as_posix()
    agent_guide_text = documents[agent_guide_rel]
    issues.extend(
        _check_section_sequence(
            rel_path=agent_guide_rel,
            actual=_section_titles(agent_guide_text),
            expected=AGENT_GUIDE_REQUIRED_SECTIONS,
        )
    )
    issues.extend(
        _check_section_targets(
            rel_path=agent_guide_rel,
            text=agent_guide_text,
            section='Authority Order',
            expected=AGENT_GUIDE_AUTHORITY_ORDER,
        )
    )
    issues.extend(
        _check_section_targets(
            rel_path=agent_guide_rel,
            text=agent_guide_text,
            section='Required Reading (SSOT-first)',
            expected=AGENT_GUIDE_REQUIRED_READING,
        )
    )
    issues.extend(
        _check_markers(
            rel_path=agent_guide_rel,
            text=agent_guide_text,
            markers=AGENT_GUIDE_BASELINE_MARKERS,
        )
    )
    issues.extend(
        _check_markers(
            rel_path=agent_guide_rel,
            text=agent_guide_text,
            markers=AGENT_GUIDE_REPORTING_MARKERS,
        )
    )
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            'Agent guide contract',
            rows=[
                ('Policy', AGENT_GUIDE_CONTRACT_POLICY_PATH),
                ('Entrypoints', 'AGENTS.md, rules/README.md, rules/agents/agents.md'),
            ],
            issues=issues,
            hint='update the tracked entrypoint docs and .config/tooling/repo/agent_guide_contract.toml together',
        )
        return 1
    emit_check_success('Agent guide contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
