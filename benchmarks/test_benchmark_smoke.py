"""Smoke benchmark to ensure pytest-benchmark output is generated."""


def _sum_range() -> int:
    total = 0
    for value in range(1000):
        total += value
    return total


def test_benchmark_smoke(benchmark) -> None:
    result = benchmark(_sum_range)
    assert result == 499500
