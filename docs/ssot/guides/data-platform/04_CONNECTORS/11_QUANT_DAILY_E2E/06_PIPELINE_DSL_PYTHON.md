# Pipeline DSL (Python)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Show the orchestration spec with CDC + PIT + factor sinks.

File: `examples/quant_scenarios/daily_factor_pipeline.py`

```python
spec = (
    pipeline(
        "a_share_daily_e2e",
        metadata={
            "partition.granularity": "day",
        },
        run_context=build_run_context(trade_date="2026-01-02"),
        require_run_context=True,
    )
    .schedule("@daily")
    .steps(
        extract,
        quality_snapshot,
        build_cdc,
        merge_zipper,
        compute_factor,
        quality_factor,
        load_zipper,
        load_factor_ddb,
        load_factor_csv,
    )
    .build()
)
```
