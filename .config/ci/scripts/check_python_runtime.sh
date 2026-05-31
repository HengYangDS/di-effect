#!/bin/sh
set -eu

expected="${DI_EFFECT_EXPECTED_PYTHON_VERSION:-}"

if [ -z "${expected}" ]; then
  if [ "${DI_EFFECT_CI_PYTHON_MATRIX:-0}" = "1" ]; then
    expected="${PYTHON_VERSION:-}"
    if [ -z "${expected}" ]; then
      echo "PYTHON_VERSION is required when DI_EFFECT_CI_PYTHON_MATRIX=1." >&2
      exit 1
    fi
  else
    expected="$(
      python - <<'PY'
from pathlib import Path
import tomllib

payload = tomllib.loads(
    Path('.config/tooling/repo/python_portability_authority.toml').read_text(encoding='utf-8')
)
print(payload['runtime']['default'])
PY
    )"
  fi
fi

if [ "${DI_EFFECT_CI_PYTHON_MATRIX:-0}" = "1" ]; then
  python - "${expected}" <<'PY'
from pathlib import Path
import sys
import tomllib

expected = sys.argv[1]
payload = tomllib.loads(
    Path('.config/tooling/repo/python_portability_authority.toml').read_text(encoding='utf-8')
)
lanes = tuple(payload['runtime']['portability_lanes'])
if expected not in lanes:
    joined = ', '.join(lanes)
    raise SystemExit(f'PYTHON_VERSION {expected} is not declared in runtime portability lanes: {joined}.')
PY
fi

actual="$(
  python - <<'PY'
import sys

print(f'{sys.version_info.major}.{sys.version_info.minor}')
PY
)"
python_executable="$(
  python - <<'PY'
import sys

print(sys.executable)
PY
)"

di_effect_python="${DI_EFFECT_PYTHON:-python}"
di_effect_actual="$(
  "${di_effect_python}" - <<'PY'
import sys

print(f'{sys.version_info.major}.{sys.version_info.minor}')
PY
)"
di_effect_executable="$(
  "${di_effect_python}" - <<'PY'
import sys

print(sys.executable)
PY
)"

echo "CI Python runtime: expected=${expected} python=${actual} executable=${python_executable} DI_EFFECT_PYTHON=${di_effect_python} di_effect_python=${di_effect_actual} di_effect_executable=${di_effect_executable}"

if [ "${actual}" != "${expected}" ]; then
  echo "python resolves to ${actual}, expected ${expected}." >&2
  exit 1
fi

if [ "${di_effect_actual}" != "${expected}" ]; then
  echo "DI_EFFECT_PYTHON resolves to ${di_effect_actual}, expected ${expected}." >&2
  exit 1
fi
