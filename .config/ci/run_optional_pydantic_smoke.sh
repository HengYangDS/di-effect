#!/bin/sh
set -eu

if [ "$#" -ne 3 ]; then
  echo "usage: sh .config/ci/run_optional_pydantic_smoke.sh <group> <lockfile> <expected-major>" >&2
  exit 2
fi

group="$1"
requirements_path="$2"
expected_major="$3"

case "${group}" in
  optional-pydantic1 | optional-pydantic2 | optional-pydantic2-*) ;;
  *)
    echo "unsupported optional pydantic group: ${group}" >&2
    exit 2
    ;;
esac

case "${requirements_path}" in
  .config/requirements/requirements-optional-pydantic*.lock) ;;
  *)
    echo "unsupported optional pydantic lockfile: ${requirements_path}" >&2
    exit 2
    ;;
esac

case "${expected_major}" in
  1 | 2) ;;
  *)
    echo "expected pydantic major must be 1 or 2: ${expected_major}" >&2
    exit 2
    ;;
esac

if [ ! -f "${requirements_path}" ]; then
  echo "missing optional pydantic lockfile: ${requirements_path}" >&2
  exit 1
fi

root="${DI_EFFECT_REPO_ROOT:-$(pwd)}"
venv_dir="var/tmp/ci/venvs/${group}"
pytest_temp="var/tmp/ci/pytest-${group}"

rm -rf "${venv_dir}" "${pytest_temp}"
mkdir -p "$(dirname "${venv_dir}")" "$(dirname "${pytest_temp}")"
python -m venv "${venv_dir}"

venv_python="${venv_dir}/bin/python"
if [ ! -x "${venv_python}" ]; then
  venv_python="${venv_dir}/Scripts/python.exe"
fi
if [ ! -x "${venv_python}" ]; then
  echo "optional pydantic smoke venv has no python executable: ${venv_dir}" >&2
  exit 1
fi

"${venv_python}" -m pip install --disable-pip-version-check --upgrade pip
"${venv_python}" -m pip install --disable-pip-version-check \
  pytest==9.0.2 \
  pytest-env==1.5.0 \
  pytest-timeout==2.4.0

for package_dir in \
  "${root}/packages/di-effect-foundation" \
  "${root}/packages/di-effect-core" \
  "${root}/packages/di-effect-stdlib"; do
  "${venv_python}" -m pip install --disable-pip-version-check -e "${package_dir}"
done

"${venv_python}" -m pip install --disable-pip-version-check -r "${requirements_path}"
"${venv_python}" -m pip check

actual_major="$(
  "${venv_python}" -c "import pydantic; print(str(getattr(pydantic, 'VERSION', getattr(pydantic, '__version__', '0'))).split('.', 1)[0])"
)"
if [ "${actual_major}" != "${expected_major}" ]; then
  echo "optional pydantic smoke expected major ${expected_major}, got ${actual_major}" >&2
  exit 1
fi

repo_pythonpath="${root}"
for src_dir in "${root}"/packages/*/src; do
  if [ -d "${src_dir}" ]; then
    repo_pythonpath="${repo_pythonpath}:${src_dir}"
  fi
done
if [ -n "${PYTHONPATH:-}" ]; then
  repo_pythonpath="${repo_pythonpath}:${PYTHONPATH}"
fi

export PYTHONPATH="${repo_pythonpath}"
export PYTHONDONTWRITEBYTECODE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
classified_pythonwarnings='error,ignore:pkg_resources is deprecated as an API:UserWarning,ignore:Field name .schema. in .SchemaDiffResult. shadows an attribute in parent .BaseModel.:UserWarning'
if [ -n "${PYTHONWARNINGS:-}" ]; then
  export PYTHONWARNINGS="${PYTHONWARNINGS},${classified_pythonwarnings}"
else
  export PYTHONWARNINGS="${classified_pythonwarnings}"
fi

"${venv_python}" -m pytest \
  -q \
  -p pytest_timeout \
  -o addopts= \
  -o required_plugins= \
  --import-mode=importlib \
  --basetemp "${pytest_temp}" \
  tests/unit/di_effect_core/test_optional_pydantic.py \
  tests/unit/di_effect_stdlib/test_pydantic_runtime_matrix.py
