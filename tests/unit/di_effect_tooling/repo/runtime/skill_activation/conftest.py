"""Shared fixtures for skill-activation owner tests."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.skill_activation.model.events as skill_activation_events
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_tooling.repo.runtime.skill_activation.model.contracts import POLICY_PATH
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def write_skill() -> Callable[[Path, str], None]:
    def _write_skill(root: Path, name: str) -> None:
        skill_dir = root / 'skills' / name
        (skill_dir / 'agents').mkdir(parents=True, exist_ok=True)
        (skill_dir / 'SKILL.md').write_text(
            (
                '---\n'
                f'name: {name}\n'
                'description: Demo skill. Use when testing skill activation contracts.\n'
                '---\n\n'
                '# Demo skill\n\n'
                '## References\n\n'
                'No bundled references.\n'
            ),
            encoding='utf-8',
        )
        (skill_dir / 'agents' / 'interface.yaml').write_text(
            (
                'interface:\n'
                '  display_name: "Demo"\n'
                '  short_description: "Demo"\n'
                f'  default_prompt: "Use ${name}"\n'
            ),
            encoding='utf-8',
        )

    return _write_skill


@pytest.fixture
def write_policy() -> Callable[[Path], None]:
    def _write_policy(root: Path) -> None:
        (root / 'docs').mkdir(parents=True, exist_ok=True)
        (root / 'docs' / 'README.md').write_text('# Docs\n', encoding='utf-8')
        (root / 'rules' / 'agents').mkdir(parents=True, exist_ok=True)
        (root / 'rules' / 'agents' / 'agents.md').write_text(
            '# Agents\n',
            encoding='utf-8',
        )
        policy_path = root / POLICY_PATH
        policy_path.parent.mkdir(parents=True, exist_ok=True)
        write_toml_mapping_text_file(
            policy_path,
            '\n'.join(
                [
                    '[meta]',
                    'version = 1',
                    'owner = "architecture-committee"',
                    'updated = "2026-04-21"',
                    '',
                    '[coverage]',
                    'required_roots = ["docs", "packages"]',
                    '',
                    '[[skill]]',
                    'name = "di-effect-knowledge-surface-governance"',
                    'priority = 10',
                    'intent_tokens = ["docs"]',
                    'path_globs = ["docs/**"]',
                    'pre_reads = ["docs/README.md", "skills/di-effect-knowledge-surface-governance/SKILL.md"]',
                    'during_rules = ["keep docs aligned"]',
                    'post_checks = ["di-effect policy run --mode fast --working-tree-scope"]',
                    'broadcast_targets = ["knowledge"]',
                    'closure_artifacts = ["doc diff"]',
                    '',
                    '[[skill]]',
                    'name = "di-effect-code-change-implementation"',
                    'priority = 20',
                    'intent_tokens = ["code"]',
                    'path_globs = ["packages/**"]',
                    'pre_reads = ["rules/agents/agents.md", "skills/di-effect-code-change-implementation/SKILL.md"]',
                    'during_rules = ["update code and tests together"]',
                    'post_checks = ["di-effect repo normalize module-layout --apply --changed-only", "di-effect repo check layout governed-python --changed-only", "di-effect repo check layout python-blank-lines --changed-only", "di-effect repo check layout module-layout --changed-only --no-cache", "pytest"]',
                    'broadcast_targets = ["build"]',
                    'closure_artifacts = ["validation evidence"]',
                    '',
                ]
            ),
        )

    return _write_policy


@pytest.fixture
def tracked_paths() -> Callable[..., list[Path]]:
    def _tracked_paths(root: Path, *paths: str) -> list[Path]:
        return [root / rel_path for rel_path in paths]

    return _tracked_paths


@pytest.fixture
def skill_activation_event_recorder(
    monkeypatch: pytest.MonkeyPatch,
) -> 'SkillActivationEventRecorder':
    """Bind one local hook manager to the skill-activation event owner module."""
    hooks = HookManager()
    recorder = SkillActivationEventRecorder()
    hooks.register(recorder)
    monkeypatch.setattr(skill_activation_events, 'get_global_hooks', lambda: hooks)
    return recorder


# ============================================================================
# Private Helpers
# ============================================================================


class SkillActivationEventRecorder:
    """Collect skill-activation hook events for focused assertions."""

    def __init__(self) -> None:
        self.events: list[object] = []

    @hookimpl
    def on_event(self, event: object) -> None:
        self.events.append(event)
