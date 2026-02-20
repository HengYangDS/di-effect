#!/bin/bash
# Test all examples in docker

set -e

echo "=========================================="
echo "Testing di-effect Examples"
echo "=========================================="
echo ""

# Contracts layer - Result
echo "[1/10] Testing contracts/result/basics.py"
python -m examples.contracts.result.basics > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

echo "[2/10] Testing contracts/result/composition.py"
python -m examples.contracts.result.composition > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

# Contracts layer - Injector
echo "[3/10] Testing contracts/injector/registration.py"
python -m examples.contracts.injector.registration > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

echo "[4/10] Testing contracts/injector/scopes.py"
python -m examples.contracts.injector.scopes > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

# Contracts layer - Effect
echo "[5/10] Testing contracts/effect/basics.py"
python -m examples.contracts.effect.basics > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

# Contracts layer - Computation
echo "[6/10] Testing contracts/computation/basics.py"
python -m examples.contracts.computation.basics > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

# Quickstart
echo "[7/10] Testing quickstart/basic_di.py"
python -m examples.quickstart.basic_di > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

echo "[8/10] Testing quickstart/result_handling.py"
python -m examples.quickstart.result_handling > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

echo "[9/10] Testing quickstart/scoped_services.py"
python -m examples.quickstart.scoped_services > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

echo "[10/10] Testing quickstart/effect_composition.py"
python -m examples.quickstart.effect_composition > /dev/null 2>&1 && echo "  ✓ PASS" || echo "  ✗ FAIL"

echo ""
echo "=========================================="
echo "Test Summary"
echo "=========================================="
