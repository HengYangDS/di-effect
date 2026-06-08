"""Tests for subject-owned skill-activation contract checks."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.skill_activation.model.contract_rules.subject as subject_module
import di_effect_tooling.repo.runtime.skill_activation.model.contracts as module
import di_effect_tooling.repo.runtime.skill_activation.model.repo_closure as repo_closure_module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_subject_policy(
    root: Path,
    rows: Sequence[Mapping[str, object]],
    *,
    retired_names: tuple[str, ...] = (),
) -> None:
    (root / 'docs').mkdir(parents=True, exist_ok=True)
    (root / 'docs' / 'README.md').write_text('# Docs\n', encoding='utf-8')
    policy_path = root / module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '[meta]',
        'version = 2',
        'owner = "architecture-committee"',
        'updated = "2026-05-21"',
        '',
    ]
    if retired_names:
        lines.extend(
            [
                '[retired]',
                f'skill_names = [{_toml_string_list(retired_names)}]',
                '',
            ]
        )
    lines.extend(
        [
            '[coverage]',
            'required_roots = ["docs", "skills"]',
            '',
        ]
    )
    for row in rows:
        skill_name = str(row['name'])
        lines.extend(
            [
                '[[skill]]',
                f'name = "{skill_name}"',
                f'priority = {row.get("priority", 10)}',
            ]
        )
        lines.extend(
            f'{field} = "{row[field]}"'
            for field in ('subject', 'operation', 'authority', 'lifecycle')
            if field in row
        )
        for field in ('may_coactivate', 'supports', 'excludes'):
            values = tuple(str(item) for item in row.get(field, ()))
            lines.append(f'{field} = [{_toml_string_list(values)}]')
        lines.extend(
            [
                'intent_tokens = ["demo"]',
                f'path_globs = ["docs/**", "skills/{skill_name}/**"]',
                f'pre_reads = ["docs/README.md", "skills/{skill_name}/SKILL.md"]',
                'during_rules = ["keep contract aligned"]',
                'post_checks = ["pytest"]',
                'broadcast_targets = ["knowledge"]',
                'closure_artifacts = ["evidence"]',
                '',
            ]
        )
    write_toml_mapping_text_file(policy_path, '\n'.join(lines))


def _subject_row(
    name: str,
    *,
    priority: int = 10,
    subject: str = 'demo',
    operation: str = 'govern',
    authority: str = 'primary',
    lifecycle: str = 'active',
    may_coactivate: tuple[str, ...] = (),
    supports: tuple[str, ...] = (),
    excludes: tuple[str, ...] = (),
) -> dict[str, object]:
    return {
        'name': name,
        'priority': priority,
        'subject': subject,
        'operation': operation,
        'authority': authority,
        'lifecycle': lifecycle,
        'may_coactivate': may_coactivate,
        'supports': supports,
        'excludes': excludes,
    }


def _toml_string_list(values: Sequence[str]) -> str:
    return ', '.join(f'"{value}"' for value in values)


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


def test_collect_contract_report_requires_subject_contract_fields(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-alpha-governance'
    write_skill(tmp_path, skill_name)
    _write_subject_policy(
        tmp_path,
        [
            {
                'name': skill_name,
                'priority': 10,
                'may_coactivate': (),
                'supports': (),
                'excludes': (),
            }
        ],
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-alpha-governance' must declare subject"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-alpha-governance' must declare operation"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-alpha-governance' must declare authority"
        ),
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-alpha-governance' must declare lifecycle"
        ),
    ]


def test_collect_contract_report_rejects_duplicate_primary_subject_owner(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    write_skill(tmp_path, 'di-effect-alpha-governance')
    write_skill(tmp_path, 'di-effect-beta-governance')
    _write_subject_policy(
        tmp_path,
        [
            _subject_row('di-effect-alpha-governance', priority=10, subject='knowledge'),
            _subject_row('di-effect-beta-governance', priority=20, subject='knowledge'),
        ],
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            ".config/tooling/repo/skill_activation_contracts.toml: subject 'knowledge' "
            "has multiple primary skill owners: 'di-effect-alpha-governance', "
            "'di-effect-beta-governance'"
        )
    ]


def test_collect_contract_report_requires_action_support_target(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-alpha-governance'
    write_skill(tmp_path, skill_name)
    _write_subject_policy(
        tmp_path,
        [
            _subject_row(
                skill_name,
                authority='action',
                subject='knowledge-action',
                supports=(),
            )
        ],
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-alpha-governance' with authority action must declare at "
            'least one supports target'
        )
    ]


def test_collect_contract_report_rejects_unknown_relation_target(
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
) -> None:
    skill_name = 'di-effect-alpha-governance'
    write_skill(tmp_path, skill_name)
    _write_subject_policy(
        tmp_path,
        [
            _subject_row(
                skill_name,
                may_coactivate=('di-effect-missing-governance',),
            )
        ],
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contract 'di-effect-alpha-governance' may_coactivate references unknown "
            "skill 'di-effect-missing-governance'"
        )
    ]


def test_collect_contract_report_requires_declared_overlap_relation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
    tracked_paths: Callable[..., list[Path]],
) -> None:
    write_skill(tmp_path, 'di-effect-alpha-governance')
    write_skill(tmp_path, 'di-effect-beta-governance')
    (tmp_path / 'docs').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'docs' / 'shared.md').write_text('# Shared\n', encoding='utf-8')
    _write_subject_policy(
        tmp_path,
        [
            _subject_row('di-effect-alpha-governance', priority=10, subject='alpha'),
            _subject_row('di-effect-beta-governance', priority=20, subject='beta'),
        ],
    )
    tracked = (
        'docs/shared.md',
        'skills/di-effect-alpha-governance/SKILL.md',
        'skills/di-effect-beta-governance/SKILL.md',
    )
    monkeypatch.setattr(
        subject_module,
        'git_ls_files',
        lambda *_args, **_kwargs: tracked_paths(tmp_path, *tracked),
    )
    monkeypatch.setattr(
        repo_closure_module,
        'git_ls_files',
        lambda *_args, **_kwargs: tracked_paths(tmp_path, *tracked),
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=True)

    assert messages == [
        (
            '.config/tooling/repo/skill_activation_contracts.toml: skill activation '
            "contracts 'di-effect-alpha-governance' and 'di-effect-beta-governance' "
            "overlap on 'docs/shared.md' without may_coactivate, supports, or excludes"
        )
    ]


def test_collect_contract_report_rejects_retired_skill_name_residue(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    write_skill: Callable[[Path, str], None],
    tracked_paths: Callable[..., list[Path]],
) -> None:
    skill_name = 'di-effect-alpha-governance'
    retired_name = 'di-effect-old-governance'
    write_skill(tmp_path, skill_name)
    skill_path = tmp_path / 'skills' / skill_name / 'SKILL.md'
    skill_path.write_text(
        _skill_text(
            skill_name,
            f'# Demo\n\nUse {retired_name} never.\n\n## References\n\nNo bundled references.\n',
        ),
        encoding='utf-8',
    )
    _write_subject_policy(
        tmp_path,
        [_subject_row(skill_name)],
        retired_names=(retired_name,),
    )
    monkeypatch.setattr(
        subject_module,
        'git_ls_files',
        lambda *_args, **_kwargs: tracked_paths(tmp_path, f'skills/{skill_name}/SKILL.md'),
    )

    messages = module.collect_contract_issues(tmp_path, enforce_repo_closure=False)

    assert messages == [
        (
            f'skills/{skill_name}/SKILL.md: retired skill name {retired_name!r} remains in '
            'active skill surface'
        )
    ]
