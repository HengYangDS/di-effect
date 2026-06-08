"""Terminal architecture contract policy checks.

Responsibility: validate the terminal architecture contract and its bounded agent capsule.
Usage: import from the package-owned ``repo check governance terminal-contract`` CLI.
Boundary: policy evaluation only; terminal contract construction stays in architecture runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule import (
    build_terminal_agent_capsule,
)
from di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule import (
    validate_terminal_agent_capsule,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    collect_terminal_framework_overclaim_issues,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    terminal_architecture_contract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_architecture_contract,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Terminal architecture contract'
CHECK_HINT = (
    'Update the terminal architecture contract records or active terminal docs; do not claim target '
    'framework membranes as current support without promotion evidence.'
)
_TERMINAL_DOC_REL_PATHS = (
    Path('docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md'),
    Path('docs/operations/blueprint/bp-035-terminal-architecture-canonical-blueprint.md'),
    Path('docs/operations/blueprint/bp-036-event-bus-runtime-substrate-adoption.md'),
    Path('docs/operations/blueprint/bp-037-framework-dependency-retirement-selection.md'),
    Path('docs/operations/blueprint/bp-038-data-quant-hotpath-architecture.md'),
    Path('docs/operations/blueprint/bp-039-package-topology-core-convergence.md'),
)

# ============================================================================
# Public API
# ============================================================================


def collect_terminal_contract_issues(root: Path) -> Sequence[str]:
    """Return terminal contract and active-document overclaim issues."""
    contract = terminal_architecture_contract()
    capsule = build_terminal_agent_capsule(contract)
    issues = [
        *validate_terminal_architecture_contract(contract),
        *validate_terminal_agent_capsule(capsule, contract=contract),
    ]
    doc_paths = []
    for rel_path in _TERMINAL_DOC_REL_PATHS:
        path = root / rel_path
        if path.is_file():
            doc_paths.append(path)
        else:
            issues.append(f'missing terminal active doc: {rel_path.as_posix()}')
    issues.extend(collect_terminal_framework_overclaim_issues(root, paths=tuple(doc_paths)))
    return tuple(issues)
