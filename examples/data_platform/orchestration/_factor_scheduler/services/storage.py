"""Storage service for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

import time
from datetime import date
from typing import Any

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from examples._runtime.output import example_output
from examples.data_platform.orchestration._factor_scheduler.constants import UPLOAD_SLEEP_S

# ============================================================================
# Public API
# ============================================================================


class StorageService:
    """Local object-storage boundary double for final factor files.

    The example records the storage interaction shape without claiming provider execution.
    """

    def __init__(self) -> None:
        """Initialize storage service."""
        self.bucket = 'quant-factors'
        example_output('di-effect.examples.factor_scheduler').info(
            '[StorageService] Initialized bucket: {bucket}', bucket=self.bucket
        )

    def upload_factor(
        self,
        factor_name: str,
        target_date: date,
        data: dict[str, Any],
    ) -> Result[str, str]:
        """Upload factor data to object storage.

        Args:
            factor_name (str): Factor identifier (e.g., 'momentum_20d').
            target_date (date): Calculation date.
            data (dict[str, Any]): Factor data to upload.

        Returns:
            Result[str, str]: Object storage path or error message.

        Example:
            >>> storage = StorageService()
            >>> result = storage.upload_factor('momentum_20d', date(2024, 1, 15), data)
            >>> result.value
            's3://quant-factors/momentum_20d/2024-01-15.parquet'
        """
        path = f's3://{self.bucket}/{factor_name}/{target_date}.parquet'
        example_output('di-effect.examples.factor_scheduler').info(
            '[StorageService] Upload factor: {path} ({count} records)',
            path=path,
            count=len(data),
        )
        time.sleep(UPLOAD_SLEEP_S)
        return Success(value=path)
