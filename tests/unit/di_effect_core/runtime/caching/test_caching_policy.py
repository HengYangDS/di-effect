"""Tests for HybridCache policy decisions."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.runtime.caching.policy import HybridCacheMetrics
from di_effect_core.runtime.caching.policy import HybridCachePolicy
from di_effect_core.runtime.caching.policy import should_enable_hybrid_cache

# ============================================================================
# Tests
# ============================================================================


def test_hybrid_cache_policy_blocks_low_qps():
    policy = HybridCachePolicy(min_qps=100.0, min_hit_rate=0.5, min_miss_latency_ms=1.0)
    metrics = HybridCacheMetrics(qps=20.0, hit_rate=0.9, miss_latency_ms=5.0)
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_blocks_low_hit_rate():
    policy = HybridCachePolicy(min_qps=10.0, min_hit_rate=0.9, min_miss_latency_ms=1.0)
    metrics = HybridCacheMetrics(qps=50.0, hit_rate=0.4, miss_latency_ms=5.0)
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_blocks_low_miss_latency():
    policy = HybridCachePolicy(min_qps=10.0, min_hit_rate=0.5, min_miss_latency_ms=5.0)
    metrics = HybridCacheMetrics(qps=50.0, hit_rate=0.8, miss_latency_ms=1.0)
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_requires_cross_process_reuse():
    policy = HybridCachePolicy(
        min_qps=10.0,
        min_hit_rate=0.5,
        min_miss_latency_ms=1.0,
        require_cross_process_reuse=True,
    )
    metrics = HybridCacheMetrics(
        qps=50.0, hit_rate=0.8, miss_latency_ms=5.0, cross_process_reuse=False
    )
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_allows_activation():
    metrics = HybridCacheMetrics(
        qps=500.0, hit_rate=0.9, miss_latency_ms=3.0, cross_process_reuse=True
    )
    assert should_enable_hybrid_cache(metrics) is True
