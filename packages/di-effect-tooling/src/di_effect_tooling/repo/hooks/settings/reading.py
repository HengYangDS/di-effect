"""Hook settings reader.

Responsibility: resolve canonical hook operator settings from one environment mapping.
Usage: imported by hook entrypoints and focused settings tests.
Boundary: reading only; stage-specific accessors live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_tooling.repo.hooks.settings.model import HookSettings
from di_effect_tooling.repo.hooks.settings.parsing import PRE_COMMIT_PROOF_CHOICES
from di_effect_tooling.repo.hooks.settings.parsing import PRE_PUSH_MODE_CHOICES
from di_effect_tooling.repo.hooks.settings.parsing import RUNTIME_CHOICES
from di_effect_tooling.repo.hooks.settings.parsing import hook_choice
from di_effect_tooling.repo.hooks.settings.parsing import hook_values
from di_effect_tooling.repo.hooks.settings.parsing import resolve_pre_push_mode

# ============================================================================
# Public API
# ============================================================================


def read_hook_settings(env: Optional[Mapping[str, str]] = None) -> HookSettings:
    """Return resolved hook operator settings from one environment mapping."""
    values = hook_values(env)
    pre_push_mode = hook_choice(
        values,
        'push',
        default='standard',
        choices=PRE_PUSH_MODE_CHOICES,
    )
    pre_push_proof, branch_bypassed, skip_requested = resolve_pre_push_mode(pre_push_mode)
    return HookSettings(
        values=values,
        runtime=hook_choice(values, 'runtime', default='auto', choices=RUNTIME_CHOICES),
        pre_commit_proof=hook_choice(
            values,
            'commit',
            default='fast',
            choices=PRE_COMMIT_PROOF_CHOICES,
        ),
        pre_push_mode=pre_push_mode,
        pre_push_proof=pre_push_proof,
        pre_push_branch_bypassed=branch_bypassed,
        pre_push_skip_requested=skip_requested,
    )
