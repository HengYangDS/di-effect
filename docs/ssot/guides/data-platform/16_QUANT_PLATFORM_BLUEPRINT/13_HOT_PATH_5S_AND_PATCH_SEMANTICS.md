# Hot Path (5s) and Patch Semantics

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized, Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Keep L1 under 5s without sacrificing correctness.

Hot path:

```text
ingest -> normalize -> dedupe -> stream_window -> minute_base(v0) -> publish -> patch(v1+)
```

Rules:

- v0 minute bars are published within 5s of the minute end.
- Late events are written to patch tables with monotonic patch_version.
- Consumers read base + latest patch; L3 finalizes PIT correctness.
- Watermarks are externalized and controlled by SLA policy.

Reference details: [Data Platform - Streaming and Real-time](../09_STREAMING_REALTIME.md).
