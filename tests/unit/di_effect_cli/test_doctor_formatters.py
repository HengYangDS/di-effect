"""Tests for doctor formatter helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_cli.doctor.output.formatters as formatters

# ============================================================================
# Tests
# ============================================================================


def test_format_timestamp_none() -> None:
    snapshot = {
        "plan_cache": {"hits": 0, "misses": 0, "evictions": 0, "size": 0, "maxsize": 10},
        "plans": [
            {
                "plan_id": "p1",
                "computation": "c1",
                "compatible": True,
                "valid": True,
                "dependency_count": 0,
                "precompiled_count": 0,
                "lazy_count": 0,
                "dynamic_count": 0,
                "compiled_at": None,
                "compile_ms": 0.0,
                "uses": 0,
                "last_used_at": None,
            }
        ],
    }
    text = formatters.format_plan_snapshot(snapshot)
    assert "Compiled at" in text
    assert "Last used at" in text
    assert "-\n" in text or " : -" in text


def test_format_timestamp_epoch() -> None:
    snapshot = {
        "plan_cache": {"hits": 0, "misses": 0, "evictions": 0, "size": 0, "maxsize": 10},
        "plans": [
            {
                "plan_id": "p1",
                "computation": "c1",
                "compatible": True,
                "valid": True,
                "dependency_count": 0,
                "precompiled_count": 0,
                "lazy_count": 0,
                "dynamic_count": 0,
                "compiled_at": 0.0,
                "compile_ms": 0.0,
                "uses": 0,
                "last_used_at": 0.0,
            }
        ],
    }
    text = formatters.format_plan_snapshot(snapshot)
    assert "1970-01-01T00:00:00Z" in text


def test_format_diagnostics_with_config_and_edges() -> None:
    payload = {
        "registry_version": "r1",
        "graph_version": "g1",
        "plan_cache": {"hits": 1, "misses": 2, "evictions": 0, "size": 1, "maxsize": 4},
        "graph": {"node_count": 3, "edge_count": 2, "is_dag": True},
        "unresolved_edges": [
            {"dependent": "A", "dependency": "B", "lazy": False},
        ],
        "config": {
            "auto_compile": True,
            "compile_threshold": 3,
            "compile_cache_size": 8,
            "share_plan_cache": True,
            "use_global_cache": False,
            "cache_maxsize": 32,
            "cache_ttl": 60,
            "strict_markers": True,
            "diagnostics_level": "full",
        },
    }
    text = formatters.format_diagnostics(payload)
    assert "Doctor Diagnostics" in text
    assert "Versions" in text
    assert "Registry version" in text
    assert "Config" in text
    assert "Unresolved edges" in text
    assert "Unresolved Edges" in text
    assert "A -> B (eager)" in text


def test_format_diagnostics_without_config() -> None:
    payload = {
        "registry_version": "r1",
        "graph_version": "g1",
        "plan_cache": {"hits": 0, "misses": 0, "evictions": 0, "size": 0, "maxsize": 4},
        "graph": {"node_count": 0, "edge_count": 0, "is_dag": True},
        "unresolved_edges": [],
        "config": {},
    }
    text = formatters.format_diagnostics(payload)
    assert "Doctor Diagnostics" in text
    assert "Registry version" in text
    assert "Config:" not in text


def test_format_plan_snapshot_empty() -> None:
    snapshot = {
        "plan_cache": {"hits": 0, "misses": 0, "evictions": 0, "size": 0, "maxsize": 10},
        "plans": [],
    }
    text = formatters.format_plan_snapshot(snapshot)
    assert "Plan Cache Snapshot" in text
    assert "No cached plans." in text


def test_format_plan_snapshot_policy_without_auto_prune() -> None:
    snapshot = {
        "plan_cache": {"hits": 0, "misses": 0, "evictions": 0, "size": 0, "maxsize": 10},
        "policy": "lru",
        "auto_prune": None,
        "plans": [],
    }
    text = formatters.format_plan_snapshot(snapshot)
    assert "Snapshot" in text
    assert "Policy" in text
    assert "lru" in text


def test_format_plan_snapshot_incompatible() -> None:
    snapshot = {
        "plan_cache": {"hits": 1, "misses": 0, "evictions": 0, "size": 1, "maxsize": 10},
        "schema_version": "1.0",
        "policy": "lru",
        "auto_prune": True,
        "pruned": {"removed": 1, "remaining": 0, "mode": "strict"},
        "plans": [
            {
                "plan_id": "p1",
                "computation": "c1",
                "compatible": False,
                "valid": False,
                "dependency_count": 1,
                "precompiled_count": 0,
                "lazy_count": 0,
                "dynamic_count": 0,
                "compiled_at": None,
                "compile_ms": 1.5,
                "uses": 2,
                "last_used_at": None,
                "compatibility_report": {
                    "plan_registry_version": "r1",
                    "current_registry_version": "r2",
                    "plan_graph_version": "g1",
                    "current_graph_version": "g2",
                    "alias_mismatch_count": 1,
                    "registration_mismatch_count": 1,
                    "mismatch_samples": {
                        "alias": [
                            {
                                "requested": "A",
                                "plan_resolved": "B",
                                "current_resolved": "C",
                            }
                        ],
                        "registration": [{"key": "K", "plan_version": 1, "current_version": 2}],
                    },
                },
            }
        ],
    }
    text = formatters.format_plan_snapshot(snapshot)
    assert "Schema version" in text
    assert "1.0" in text
    assert "Policy" in text
    assert "lru" in text
    assert "Pruning" in text
    assert "Plan p1" in text
    assert "Status" in text
    assert "invalid" in text
    assert "Registry" in text
    assert "Graph" in text
    assert "Alias mismatch" in text
    assert "Registration mismatch" in text
