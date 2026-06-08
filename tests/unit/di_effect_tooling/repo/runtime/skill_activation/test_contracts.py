"""Tests for skill-activation contract owners."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

import pytest

import di_effect_tooling.repo.runtime.skill_activation.model.contracts as module
import di_effect_tooling.repo.runtime.skill_activation.model.repo_closure as repo_closure_module
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._toml import write_toml_mapping_text_file
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


class _SkillActivationEvent(Protocol):
    name: str
    severity: str
    payload: Mapping[str, object]
    context: Mapping[str, object]


class _SkillActivationEventRecorder(Protocol):
    events: list[_SkillActivationEvent]


def _write_minimal_mcp_assembly(
    root: Path,
    *,
    profiles: tuple[str, ...],
    aliases: Mapping[str, str] | None = None,
    contract_profiles: tuple[str, ...] = (),
    default_profile: str = 'default',
) -> None:
    assembly_path = root / '.config' / 'tooling' / 'mcp' / 'assembly.toml'
    lines = [
        f'default_profile = "{default_profile}"',
    ]
    if contract_profiles:
        quoted_profiles = ', '.join(f'"{profile}"' for profile in contract_profiles)
        lines.append(f'contract_profiles = [{quoted_profiles}]')
    if aliases:
        lines.append('')
        lines.append('[aliases]')
        for alias, profile in sorted(aliases.items()):
            lines.append(f'{alias} = "{profile}"')
    lines.append('')
    for profile in profiles:
        lines.append(f'[profiles."{profile}"]')
        lines.append('description = "Test profile."')
        lines.append('')
    write_toml_text_file(assembly_path, '\n'.join(lines), ensure_parent=True)


def _write_single_skill_policy(root: Path, skill_name: str) -> None:
    policy_path = root / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-05-20"',
                '',
                '[coverage]',
                'required_roots = ["skills"]',
                '',
                '[[skill]]',
                f'name = "{skill_name}"',
                'priority = 10',
                'intent_tokens = ["skill"]',
                f'path_globs = ["skills/{skill_name}/**"]',
                f'pre_reads = ["skills/{skill_name}/SKILL.md"]',
                'during_rules = ["keep skill guidance aligned"]',
                'post_checks = ["pytest"]',
                'broadcast_targets = ["knowledge"]',
                'closure_artifacts = ["skill evidence"]',
                '',
            ]
        ),
    )


def _skill_text(skill_name: str, body: str) -> str:
    return (
        '---\n'
        f'name: {skill_name}\n'
        'description: Demo skill. Use when testing skill activation contracts.\n'
        '---\n\n'
        f'{body}'
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_contract_issues_reports_uncovered_required_path(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    (tmp_path / 'docs').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / 'README.md').write_text('# Docs\n', encoding='utf-8')
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-04-22"\n\n[coverage]\nrequired_roots = ["docs"]\nrequired_paths = ["pyproject.toml"]\n\n[[skill]]\nname = "di-effect-knowledge-surface-governance"\npriority = 10\nintent_tokens = ["docs"]\npath_globs = ["docs/**"]\npre_reads = ["docs/README.md", "skills/di-effect-knowledge-surface-governance/SKILL.md"]\nduring_rules = ["keep docs aligned"]\npost_checks = ["pytest"]\nbroadcast_targets = ["knowledge"]\nclosure_artifacts = ["doc diff"]\n',
    )

    issues = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert issues == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: '
            "no skill activation contract covers required path 'pyproject.toml'"
        )
    ]


def test_collect_contract_report_exposes_core_validation_metadata(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    (tmp_path / 'docs').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / 'README.md').write_text('# Docs\n', encoding='utf-8')
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-04-22"\n\n[coverage]\nrequired_roots = ["docs"]\nrequired_paths = ["pyproject.toml"]\n\n[[skill]]\nname = "di-effect-knowledge-surface-governance"\npriority = 10\nintent_tokens = ["docs"]\npath_globs = ["docs/**"]\npre_reads = ["docs/README.md", "skills/di-effect-knowledge-surface-governance/SKILL.md"]\nduring_rules = ["keep docs aligned"]\npost_checks = ["pytest"]\nbroadcast_targets = ["knowledge"]\nclosure_artifacts = ["doc diff"]\n',
    )

    contract_report = module.collect_contract_report(tmp_path, enforce_repo_closure=False)

    assert isinstance(contract_report, ValidationReport)
    assert contract_report.ok is False
    assert contract_report.issues[0].message == (
        '.config/tooling/repo/skill_activation_contracts.toml: '
        "no skill activation contract covers required path 'pyproject.toml'"
    )
    assert contract_report.issues[0].key == 'required_scope_coverage'
    assert contract_report.issues[0].code == 'skill_activation_contract.required_scope_coverage'


def test_collect_contract_report_enforces_phase_contract(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    (tmp_path / 'docs').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / 'README.md').write_text('# Docs\n', encoding='utf-8')
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-04-22"\n\n[coverage]\nrequired_roots = ["docs"]\n\n[[skill]]\nname = "di-effect-knowledge-surface-governance"\npriority = 10\nintent_tokens = ["docs"]\npath_globs = ["docs/**"]\npre_reads = ["docs/README.md", "docs/missing.md"]\nduring_rules = ["keep docs aligned"]\npost_checks = ["pytest"]\nbroadcast_targets = ["knowledge", "chat"]\nclosure_artifacts = ["doc diff"]\n',
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-knowledge-surface-governance' must include "
            "'skills/di-effect-knowledge-surface-governance/SKILL.md' in pre_reads"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-knowledge-surface-governance' pre_read path not found: "
            'docs/missing.md'
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-knowledge-surface-governance' uses unsupported broadcast "
            "target 'chat'"
        ),
    ]


def test_collect_contract_issues_requires_inline_only_reference_marker(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-skill-portfolio-governance'
    write_skill(tmp_path, skill_name)
    (tmp_path / 'skills' / skill_name / 'SKILL.md').write_text(
        _skill_text(skill_name, '# Demo skill\n'),
        encoding='utf-8',
    )
    _write_single_skill_policy(tmp_path, skill_name)

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            f'skills/{skill_name}/SKILL.md: inline-only skill must include ## References with '
            "'No bundled references'"
        )
    ]


def test_collect_contract_issues_requires_reference_navigation_links(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-skill-portfolio-governance'
    skill_dir = tmp_path / 'skills' / skill_name
    write_skill(tmp_path, skill_name)
    (skill_dir / 'SKILL.md').write_text(
        _skill_text(
            skill_name,
            '# Demo skill\n\n## References\n\n- Details are available when needed.\n',
        ),
        encoding='utf-8',
    )
    (skill_dir / 'references').mkdir(parents=True, exist_ok=True)
    (skill_dir / 'references' / 'detail.md').write_text('# Detail\n', encoding='utf-8')
    _write_single_skill_policy(tmp_path, skill_name)

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            f'skills/{skill_name}/SKILL.md: missing navigation link to bundled reference '
            "'references/detail.md'"
        )
    ]


def test_collect_contract_issues_requires_contents_for_long_reference(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-skill-portfolio-governance'
    skill_dir = tmp_path / 'skills' / skill_name
    write_skill(tmp_path, skill_name)
    (skill_dir / 'SKILL.md').write_text(
        _skill_text(
            skill_name,
            '# Demo skill\n\n## References\n\n- Details: [references/detail.md](references/detail.md)\n',
        ),
        encoding='utf-8',
    )
    (skill_dir / 'references').mkdir(parents=True, exist_ok=True)
    (skill_dir / 'references' / 'detail.md').write_text(
        '\n'.join(['# Detail', ''] + [f'Line {index}' for index in range(101)]),
        encoding='utf-8',
    )
    _write_single_skill_policy(tmp_path, skill_name)

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            f'skills/{skill_name}/references/detail.md: reference files over 100 lines '
            'must include ## Contents or ## Table of Contents near the top'
        )
    ]


def test_collect_contract_issues_requires_frontmatter_name_to_match_directory(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-skill-portfolio-governance'
    write_skill(tmp_path, skill_name)
    (tmp_path / 'skills' / skill_name / 'SKILL.md').write_text(
        _skill_text(
            'di-effect-other-skill',
            '# Demo skill\n\n## References\n\nNo bundled references.\n',
        ),
        encoding='utf-8',
    )
    _write_single_skill_policy(tmp_path, skill_name)

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            f"skills/{skill_name}/SKILL.md: frontmatter name 'di-effect-other-skill' "
            f"must match skill directory '{skill_name}'"
        )
    ]


def test_collect_contract_issues_requires_frontmatter_trigger_guidance(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-skill-portfolio-governance'
    write_skill(tmp_path, skill_name)
    (tmp_path / 'skills' / skill_name / 'SKILL.md').write_text(
        (
            '---\n'
            f'name: {skill_name}\n'
            'description: Demo skill without trigger phrase.\n'
            '---\n\n'
            '# Demo skill\n\n'
            '## References\n\n'
            'No bundled references.\n'
        ),
        encoding='utf-8',
    )
    _write_single_skill_policy(tmp_path, skill_name)

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        f'skills/{skill_name}/SKILL.md: frontmatter description must include Use when trigger guidance'
    ]


def test_collect_contract_issues_requires_interface_prompt_to_invoke_own_skill(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-skill-portfolio-governance'
    write_skill(tmp_path, skill_name)
    (tmp_path / 'skills' / skill_name / 'agents' / 'interface.yaml').write_text(
        (
            'interface:\n'
            '  display_name: "Demo"\n'
            '  short_description: "Demo"\n'
            '  default_prompt: "Use $di-effect-other-skill"\n'
        ),
        encoding='utf-8',
    )
    _write_single_skill_policy(tmp_path, skill_name)

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            f'skills/{skill_name}/agents/interface.yaml: interface.default_prompt must start '
            f"with 'Use ${skill_name}'"
        ),
        (
            f'skills/{skill_name}/agents/interface.yaml: interface.default_prompt must not '
            "invoke non-own skill token '$di-effect-other-skill'"
        ),
    ]


def test_collect_contract_report_rejects_unregistered_dieffect_post_check(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-agent-workspace-bootstrap')
    (tmp_path / 'docs' / 'operations').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / 'operations' / 'agentic-workspace.md').write_text(
        '# Agentic Workspace\n',
        encoding='utf-8',
    )
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-05-05"\n\n[coverage]\nrequired_roots = ["docs"]\n\n[[skill]]\nname = "di-effect-agent-workspace-bootstrap"\npriority = 10\nintent_tokens = ["bootstrap-agentic-team"]\npath_globs = ["docs/**"]\npre_reads = ["docs/operations/agentic-workspace.md", "skills/di-effect-agent-workspace-bootstrap/SKILL.md"]\nduring_rules = ["use tracked projections"]\npost_checks = ["di-effect workspace mcp ghost-smoke --client ai"]\nbroadcast_targets = ["run"]\nclosure_artifacts = ["projection evidence"]\n',
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation contract '
            "'di-effect-agent-workspace-bootstrap' post_check command is not registered on the "
            'command plane: di-effect workspace mcp ghost-smoke --client ai'
        )
    ]


def test_collect_contract_report_reserves_mcp_profile_tokens_for_mcp_owner(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-agent-workspace-bootstrap')
    write_skill(tmp_path, 'di-effect-mcp-profile-projection')
    _write_minimal_mcp_assembly(tmp_path, profiles=('agentic-team',))
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-05-06"\n\n[coverage]\nrequired_roots = ["skills"]\n\n[[skill]]\nname = "di-effect-agent-workspace-bootstrap"\npriority = 10\nintent_tokens = ["agentic-team"]\npath_globs = ["skills/di-effect-agent-workspace-bootstrap/**"]\npre_reads = ["skills/di-effect-agent-workspace-bootstrap/SKILL.md"]\nduring_rules = ["bootstrap role-matrix only"]\npost_checks = ["pytest"]\nbroadcast_targets = ["coordinator"]\nclosure_artifacts = ["bootstrap evidence"]\n\n[[skill]]\nname = "di-effect-mcp-profile-projection"\npriority = 20\nintent_tokens = ["mcp", "agentic-team"]\npath_globs = ["skills/di-effect-mcp-profile-projection/**"]\npre_reads = ["skills/di-effect-mcp-profile-projection/SKILL.md"]\nduring_rules = ["own profile projections"]\npost_checks = ["pytest"]\nbroadcast_targets = ["run"]\nclosure_artifacts = ["profile evidence"]\n',
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-agent-workspace-bootstrap' intent_token 'agentic-team' "
            "is an MCP profile token owned by 'di-effect-mcp-profile-projection' from "
            "'.config/tooling/mcp/assembly.toml'"
        )
    ]


def test_collect_contract_report_requires_mcp_owner_to_claim_assembly_profile_tokens(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-mcp-profile-projection')
    _write_minimal_mcp_assembly(
        tmp_path,
        profiles=('docs-memory', 'agentic-memory'),
        aliases={'agentic-verify': 'agentic-memory'},
        contract_profiles=('docs-memory',),
        default_profile='default',
    )
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-05-06"\n\n[coverage]\nrequired_roots = ["skills"]\n\n[[skill]]\nname = "di-effect-mcp-profile-projection"\npriority = 10\nintent_tokens = ["mcp", "agentic-memory"]\npath_globs = ["skills/di-effect-mcp-profile-projection/**"]\npre_reads = ["skills/di-effect-mcp-profile-projection/SKILL.md"]\nduring_rules = ["own profile projections"]\npost_checks = ["pytest"]\nbroadcast_targets = ["run"]\nclosure_artifacts = ["profile evidence"]\n',
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-mcp-profile-projection' must include MCP profile intent_token "
            "'agentic-verify' from '.config/tooling/mcp/assembly.toml'"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-mcp-profile-projection' must include MCP profile intent_token "
            "'docs-memory' from '.config/tooling/mcp/assembly.toml'"
        ),
    ]


def test_collect_contract_report_requires_module_layout_front_door_for_python_scope(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    (tmp_path / 'rules' / 'agents').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'rules' / 'agents' / 'agents.md').write_text('# Agents\n', encoding='utf-8')
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-04-22"\n\n[coverage]\nrequired_roots = ["packages"]\n\n[[skill]]\nname = "di-effect-code-change-implementation"\npriority = 10\nintent_tokens = ["code"]\npath_globs = ["packages/**"]\npre_reads = ["rules/agents/agents.md", "skills/di-effect-code-change-implementation/SKILL.md"]\nduring_rules = ["update code and tests together"]\npost_checks = ["pytest"]\nbroadcast_targets = ["build"]\nclosure_artifacts = ["validation evidence"]\n',
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation contract '
            "'di-effect-code-change-implementation' covers governed Python module-layout paths but missing "
            "one required post_check command from ('di-effect repo normalize module-layout "
            "--apply --changed-only', 'di-effect repo normalize module-layout --all')"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation contract '
            "'di-effect-code-change-implementation' covers governed Python module-layout paths but missing "
            "one required post_check command from ('di-effect repo check layout governed-python "
            "--changed-only', 'di-effect repo check layout governed-python')"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation contract '
            "'di-effect-code-change-implementation' covers governed Python module-layout paths but missing "
            "one required post_check command from ('di-effect repo check layout python-blank-lines "
            "--changed-only', 'di-effect repo check layout python-blank-lines')"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation contract '
            "'di-effect-code-change-implementation' covers governed Python module-layout paths but missing "
            "one required post_check command from ('di-effect repo check layout module-layout "
            "--changed-only --no-cache', 'DI_EFFECT_MODULE_LAYOUT_FULL=1 di-effect repo check layout "
            "module-layout --no-cache')"
        ),
    ]


def test_collect_contract_report_emits_core_hook_event(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
    write_policy: Callable[[Path], None],
    skill_activation_event_recorder: _SkillActivationEventRecorder,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)

    contract_report = module.collect_contract_report(
        tmp_path,
        paths=['packages/demo.py'],
        enforce_repo_closure=False,
    )

    assert contract_report.ok is True
    assert len(skill_activation_event_recorder.events) == 1
    event = skill_activation_event_recorder.events[0]
    assert event.name == 'tooling.skill_activation.contracts.evaluated'
    assert event.severity == 'info'
    assert event.payload['ok'] is True
    assert event.payload['policy_path'] == '.config/tooling/repo/skill_activation_contracts.toml'
    assert event.payload['paths'] == ['packages/demo.py']
    assert event.payload['path_count'] == 1
    assert event.payload['contract_skill_count'] == 2
    assert event.payload['issue_count'] == 0
    assert event.context['lane'] == 'repo.runtime.skill_activation'
    assert event.context['owner'] == 'contracts'
    assert event.context['correlation_id'] == 'skill_activation.contracts:packages/demo.py'
    assert str(event.context['scope_id']).strip()


def test_collect_contract_issues_reports_absent_unmatched_requested_path(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
    write_policy: Callable[[Path], None],
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)

    issues = module.collect_contract_issues(
        tmp_path,
        paths=['openspec/removed/proposal.md'],
        enforce_repo_closure=False,
    )

    assert issues == [
        'openspec/removed/proposal.md: no tracked skill activation contract matches this path'
    ]


def test_collect_contract_issues_reports_uncovered_tracked_repo_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
    write_policy: Callable[[Path], None],
    tracked_paths: Callable[..., list[Path]],
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    monkeypatch.setattr(
        repo_closure_module,
        'git_ls_files',
        lambda *_args, **_kwargs: tracked_paths(
            tmp_path,
            'docs/guide.md',
            'packages/demo.py',
            'LICENSE',
        ),
    )

    issues = module.collect_contract_issues(tmp_path)

    assert issues == ['LICENSE: no tracked skill activation contract covers this tracked repo path']


def test_collect_contract_issues_ignores_volatile_changed_scope_artifacts(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
    write_policy: Callable[[Path], None],
    tracked_paths: Callable[..., list[Path]],
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    monkeypatch.setattr(
        repo_closure_module,
        'git_ls_files',
        lambda *_args, **_kwargs: tracked_paths(
            tmp_path,
            'docs/guide.md',
            'packages/demo.py',
            'var/artifacts/coordination/kernel_convergence_chat_handoff.md',
            '.gitlab-ci-local/.gitignore',
            '.merge_file_XaljJ6',
        ),
    )

    assert module.collect_contract_issues(tmp_path) == []


def test_collect_contract_issues_reports_stale_path_glob(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
    tracked_paths: Callable[..., list[Path]],
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    (tmp_path / 'docs').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / 'README.md').write_text('# Docs\n', encoding='utf-8')
    policy_path = tmp_path / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-04-22"\n\n[coverage]\nrequired_roots = ["docs"]\n\n[[skill]]\nname = "di-effect-knowledge-surface-governance"\npriority = 10\nintent_tokens = ["docs"]\npath_globs = ["docs/**", "ghost/**"]\npre_reads = ["docs/README.md", "skills/di-effect-knowledge-surface-governance/SKILL.md"]\nduring_rules = ["keep docs aligned"]\npost_checks = ["pytest"]\nbroadcast_targets = ["knowledge"]\nclosure_artifacts = ["doc diff"]\n',
    )
    monkeypatch.setattr(
        repo_closure_module,
        'git_ls_files',
        lambda *_args, **_kwargs: tracked_paths(tmp_path, 'docs/guide.md'),
    )

    issues = module.collect_contract_issues(tmp_path)

    assert issues == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-knowledge-surface-governance' declares stale path_glob 'ghost/**' "
            'that matches no tracked repo path'
        )
    ]


def test_live_contract_has_no_repo_wide_skill_activation_gaps() -> None:
    assert module.collect_contract_issues(repo_root()) == []
