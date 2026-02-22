"""Solutions Layer: Factor Calculation Scheduler with DI.

Architecture Layer: Solutions (Application Scenarios)
Scenario: Daily factor calculation orchestration for quantitative platform
Reference: ADR-012 (DI boundaries), ADR-023 (Effect boundaries)

Run: python -m examples.orchestration.factor_scheduler
"""

# ============================================================================
# Imports
# ============================================================================

from examples.orchestration._factor_scheduler.calculator import FactorCalculator
from examples.orchestration._factor_scheduler.runner import run_factor_scheduler_demo
from examples.orchestration._factor_scheduler.scheduler import FactorScheduler
from examples.orchestration._factor_scheduler.services import CacheService
from examples.orchestration._factor_scheduler.services import DatabaseConnection
from examples.orchestration._factor_scheduler.services import StorageService
from examples.orchestration._factor_scheduler.types import FactorConfig
from examples.orchestration._factor_scheduler.types import FactorResult

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CacheService',
    'DatabaseConnection',
    'FactorCalculator',
    'FactorConfig',
    'FactorResult',
    'FactorScheduler',
    'StorageService',
    'run_factor_scheduler_demo',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the factor scheduler demo."""
    return run_factor_scheduler_demo()


if __name__ == '__main__':
    raise SystemExit(main())
