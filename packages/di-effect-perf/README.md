# di-effect-perf

Performance and resilience extensions for di-effect.

Optional extras:
- `parallel`: joblib helpers for CPU-bound parallelism
- `redis`: redis client for distributed caching (python >= 3.7; Redis protocol, Dragonfly compatible)

Public API notes:
- Caching decorators and invalidation live in `di_effect_perf.caching.memory`.
- Distributed cache is `di_effect_perf.caching.redis.RedisCache`.
- Hybrid cache is `di_effect_perf.caching.hybrid.HybridCache`.
- Shared caching helpers are centralized in `di_effect_perf.caching.kernel` (SSOT).
  They are not re-exported; import directly only if you intentionally depend on them.
- Resilience helpers live in `di_effect_perf.resilience` (bulkhead, retry, timeout, circuit breaker).
- Unified guard chain lives in `di_effect_perf.resilience.guard.guard`.
- Parallel helpers live in `di_effect_perf.parallel` (optional joblib).
