# Design: strict-push-process-lifecycle-repair

---

## Approach

Both failing call sites are narrow local git probes. The autonomy projection can use
`run_command(..., capture_output=True, encoding='utf-8')`; the design-prep ledger needs the existing
timeout behavior, so it uses `run_timed_command(..., timeout=10, encoding='utf-8')`.

The helper functions continue returning `''` when git exits nonzero or cannot produce usable output.

## Alternatives

- Keeping direct `subprocess.Popen` with local allowlists was rejected because the canonical process
  execution boundary already supports these calls.
