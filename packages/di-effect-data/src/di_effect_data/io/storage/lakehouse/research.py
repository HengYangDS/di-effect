"""Lakehouse research writer.

Responsibility: Replace the named trading-day partitions of a research-derived DuckLake table,
setting the write discipline and creating the table in its namespace schema when absent.
Usage: Call ``replace_research_partitions`` with a DuckDB connection that already has the lake
catalog attached, inside the transaction that named the days; the caller owns the transaction.
Boundary: No transaction; no factor derivation (that is the research job's); no export or raw write.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from datetime import date
from datetime import datetime

from di_effect_data.io.storage.ducklake import replace_ducklake_partitions
from di_effect_data.io.storage.lakehouse._duckdb import ensure_table
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.dataset import require_namespace
from di_effect_data.io.storage.lakehouse.export import apply_write_discipline

# ============================================================================
# Public API
# ============================================================================


def replace_research_partitions(
    connection: object,
    dataset: LakeDataset,
    data: object,
    *,
    days: Sequence[date],
    alias: str = "lake",
) -> int:
    """Make the named days of a research table hold exactly ``data``, creating it when absent.

    Once ``data`` is accepted, the write discipline is applied and the table is created in its
    namespace schema, partitioned by the declaration's trading-day column, the first time it is
    written. Replacing deletes the named days and appends ``data``, so call it inside the one
    transaction that owns the read and the write.

    Args:
        connection: An open DuckDB connection with the lake catalog attached, inside a transaction.
        dataset: The table's declaration; it must be in the ``research`` namespace.
        data: The new rows, in any form ``replace_ducklake_partitions`` accepts.
        days: The trading days to replace; each partition's old rows are removed.
        alias: The name the lake catalog is attached under.

    Returns:
        The number of rows appended.

    Raises:
        LakeError: The declaration is not in the ``research`` namespace.
        ValueError: No day is named, a day is not a date, or ``data`` holds rows outside the days.
    """
    require_namespace(dataset, "research")
    alias = plain_identifier(alias, field="alias")
    chosen = tuple(days)
    if not chosen:
        raise ValueError("days must name at least one partition")
    if any(isinstance(day, datetime) or not isinstance(day, date) for day in chosen):
        raise ValueError("days must hold dates")
    return replace_ducklake_partitions(
        connection,
        dataset.qualified,
        data,
        column=dataset.partition_column,
        values=chosen,
        alias=alias,
        prepare=lambda: _prepare(connection, dataset, alias=alias),
    )


def _prepare(connection: object, dataset: LakeDataset, *, alias: str) -> None:
    """Apply the write discipline and create the table, once the rows are accepted."""
    apply_write_discipline(connection, alias=alias)
    ensure_table(connection, dataset, alias=alias)
