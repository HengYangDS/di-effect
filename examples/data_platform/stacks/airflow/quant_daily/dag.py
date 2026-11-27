"""Airflow DAG for quant daily CDC + factor computation (compiled from PipelineSpec).

Responsibility: expose the quant daily Airflow projection as the module-level ``dag``.
Usage: an Airflow deployment parses this folder when ``AIRFLOW__CORE__DAGS_FOLDER`` names
``examples/data_platform/stacks/airflow``; the repository root must be on ``sys.path``.
Boundary: projection lookup only; the scenario and its compilation stay under ``examples/``.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_airflow_projection_bundle,
)

# ============================================================================
# Types and Constants
# ============================================================================

dag = build_quant_daily_airflow_projection_bundle().projection("dag")
