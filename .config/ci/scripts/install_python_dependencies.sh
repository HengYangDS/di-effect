#!/bin/sh
set -eu

script_name=".config/ci/scripts/install_python_dependencies.sh"
python_bin="${DI_EFFECT_CI_INSTALL_PYTHON:-python}"
attempts="${DI_EFFECT_CI_PIP_INSTALL_ATTEMPTS:-4}"
delay_seconds="${DI_EFFECT_CI_PIP_INSTALL_RETRY_DELAY_SECONDS:-5}"
python_index_url="${DI_EFFECT_CI_PYTHON_INDEX_URL:-${PIP_INDEX_URL:-https://pypi.org/simple}}"
uv_http_timeout="${DI_EFFECT_CI_UV_HTTP_TIMEOUT:-120}"

export PIP_INDEX_URL="${PIP_INDEX_URL:-${python_index_url}}"
export UV_DEFAULT_INDEX="${UV_DEFAULT_INDEX:-${python_index_url}}"
export UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-${uv_http_timeout}}"

case "${attempts}" in
  '' | *[!0-9]*)
    echo "DI_EFFECT_CI_PIP_INSTALL_ATTEMPTS must be a positive integer." >&2
    exit 2
    ;;
esac
if [ "${attempts}" -lt 1 ]; then
  echo "DI_EFFECT_CI_PIP_INSTALL_ATTEMPTS must be at least 1." >&2
  exit 2
fi

di_effect_ci_retry() {
  attempt=1
  while :; do
    if "$@"; then
      return 0
    fi
    command_status=$?
    if [ "${attempt}" -ge "${attempts}" ]; then
      echo "Command failed after ${attempts} attempt(s): $*" >&2
      return "${command_status}"
    fi
    echo "Command failed with status ${command_status}; retrying ${attempt}/${attempts}: $*" >&2
    sleep "${delay_seconds}"
    attempt=$((attempt + 1))
  done
}

di_effect_ci_pip_install_once() {
  if "${python_bin}" -m pip install --help 2>/dev/null | grep -q -- '--root-user-action'; then
    "${python_bin}" -m pip install --root-user-action=ignore "$@"
    return $?
  fi

  pip_stderr="var/tmp/ci/pip-install.stderr"
  mkdir -p "$(dirname "${pip_stderr}")"
  rm -f "${pip_stderr}"
  "${python_bin}" -m pip install "$@" 2>"${pip_stderr}"
  pip_status=$?
  if [ -s "${pip_stderr}" ]; then
    grep -v "WARNING: Running pip as the 'root' user" "${pip_stderr}" >&2 || true
  fi
  return "${pip_status}"
}

di_effect_ci_pip_install() {
  di_effect_ci_retry di_effect_ci_pip_install_once "$@"
}

di_effect_ci_install_requirements() {
  requirements_path="$1"
  if [ -z "${requirements_path}" ]; then
    echo "requirements path is required." >&2
    exit 2
  fi
  if [ "${DI_EFFECT_CI_INSTALL_USE_UV:-1}" = "1" ] && command -v uv >/dev/null 2>&1; then
    di_effect_ci_retry uv pip install --default-index "${UV_DEFAULT_INDEX}" --system -r "${requirements_path}"
    return $?
  fi
  di_effect_ci_pip_install -r "${requirements_path}"
}

command="${1:-}"
case "${command}" in
  bootstrap-tools)
    shift
    if [ "$#" -ne 0 ]; then
      echo "usage: sh ${script_name} bootstrap-tools" >&2
      exit 2
    fi
    di_effect_ci_pip_install --upgrade pip uv
    ;;
  requirements)
    shift
    if [ "$#" -ne 1 ]; then
      echo "usage: sh ${script_name} requirements <requirements-file>" >&2
      exit 2
    fi
    di_effect_ci_install_requirements "$1"
    ;;
  pip)
    shift
    if [ "$#" -eq 0 ]; then
      echo "usage: sh ${script_name} pip <pip-install-args...>" >&2
      exit 2
    fi
    di_effect_ci_pip_install "$@"
    ;;
  *)
    echo "usage: sh ${script_name} {bootstrap-tools|requirements|pip} ..." >&2
    exit 2
    ;;
esac
