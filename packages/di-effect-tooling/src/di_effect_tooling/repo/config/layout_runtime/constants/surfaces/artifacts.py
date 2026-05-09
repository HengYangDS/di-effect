"""Artifact literal-path governance constants.

Responsibility: declare canonical artifact literal policies for config-layout source scans.
Usage: import from literal-path checks and changed-scope orchestration.
Boundary: artifact literal policy data only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_data.ir.storage.constants import DEFAULT_IR_CAS_ROOT
from di_effect_tooling.repo.artifact_defaults import AGENTIC_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import COMPLIANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import DIAGRAMS_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.artifact_defaults import E2E_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import GOLDEN_PATH_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import LEARNING_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import MAINTENANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_ARTIFACTS_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

_WORK_TRACKING_RUNTIME_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking/runtime.py'
)
_WORK_TRACKING_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking/policy.py'
)
_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py'
)
_IR_CAS_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-data/src/di_effect_data/ir/storage/constants.py'
)
ARTIFACT_LITERAL_SCAN_DIRS = (
    Path('packages'),
    Path('examples'),
)
ARTIFACT_LITERAL_POLICIES = {
    'work_tracking': {
        'label': 'Work-tracking',
        'literal': WORK_TRACKING_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.work_tracking.policy',
        'allowed_files': frozenset(
            {
                _WORK_TRACKING_RUNTIME_PATH,
                _WORK_TRACKING_ARTIFACT_DEFAULTS_PATH,
            }
        ),
    },
    'docs': {
        'label': 'Docs',
        'literal': DOCS_ARTIFACTS.root + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'openspec': {
        'label': 'OpenSpec',
        'literal': OPENSPEC_ARTIFACTS.root + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'handoffs': {
        'label': 'Handoff',
        'literal': HANDOFFS_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'agentic': {
        'label': 'Agentic',
        'literal': AGENTIC_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'compliance': {
        'label': 'Compliance',
        'literal': COMPLIANCE_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'maintenance': {
        'label': 'Maintenance',
        'literal': MAINTENANCE_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'learning': {
        'label': 'Learning',
        'literal': LEARNING_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'completions': {
        'label': 'Completions',
        'literal': COMPLETIONS_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'diagrams': {
        'label': 'Diagrams',
        'literal': DIAGRAMS_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'golden_path': {
        'label': 'Golden-path',
        'literal': GOLDEN_PATH_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'e2e': {
        'label': 'E2E',
        'literal': E2E_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.artifact_defaults',
        'allowed_files': frozenset({_ARTIFACT_DEFAULTS_PATH}),
    },
    'ir_cas': {
        'label': 'IR CAS',
        'literal': DEFAULT_IR_CAS_ROOT + '/',
        'module': 'di_effect_data.ir.storage.constants',
        'allowed_files': frozenset({_IR_CAS_ARTIFACT_DEFAULTS_PATH}),
    },
}
ARTIFACT_LITERAL_ALLOWED_FILES = frozenset(
    path for policy in ARTIFACT_LITERAL_POLICIES.values() for path in policy['allowed_files']
)
