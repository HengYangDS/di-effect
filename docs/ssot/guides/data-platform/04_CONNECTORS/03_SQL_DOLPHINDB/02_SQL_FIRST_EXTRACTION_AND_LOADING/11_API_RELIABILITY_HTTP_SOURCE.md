# API Reliability (HTTP Source)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Provide deterministic, bounded retries for API ingestion.

Supported retry keys:

- `source.retry.attempts` (int, default: 1)
- `source.retry.wait_s` (float, base wait seconds)
- `source.retry.backoff` (float, multiplier)
- `source.retry.max_wait_s` (float, cap for exponential backoff)
- `source.retry.jitter_s` (float, random jitter)
- `source.retry.on_status` (str, comma-separated HTTP status codes; default: `429,500,502,503,504`)

Example:

```python
extract_step(
    name="extract_api",
    source={
        "source.type": "api",
        "source.url": "https://api.example.com/orders",
        "source.params": {"timeout_s": 10},
    },
    metadata={
        "source.retry.attempts": 3,
        "source.retry.wait_s": 1.0,
        "source.retry.backoff": 2.0,
        "source.retry.max_wait_s": 8.0,
        "source.retry.on_status": "429,500,502,503,504",
    },
    outputs=("orders_raw",),
)
```
