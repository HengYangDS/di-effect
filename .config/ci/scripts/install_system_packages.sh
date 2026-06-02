#!/bin/sh
set -eu

if [ "$#" -eq 0 ]; then
  echo "usage: sh .config/ci/scripts/install_system_packages.sh <package...>" >&2
  exit 2
fi

attempts="${DI_EFFECT_CI_PACKAGE_ATTEMPTS:-4}"
delay_seconds="${DI_EFFECT_CI_PACKAGE_RETRY_DELAY_SECONDS:-3}"

case "${attempts}" in
  '' | *[!0-9]*)
    echo "DI_EFFECT_CI_PACKAGE_ATTEMPTS must be a positive integer." >&2
    exit 2
    ;;
esac
if [ "${attempts}" -lt 1 ]; then
  echo "DI_EFFECT_CI_PACKAGE_ATTEMPTS must be at least 1." >&2
  exit 2
fi

di_effect_ci_package_retry() {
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

di_effect_ci_apt_get() {
  if [ "$(id -u)" = "0" ]; then
    apt-get "$@"
    return $?
  fi
  sudo apt-get "$@"
}

di_effect_ci_apt_update_strict() {
  mkdir -p var/tmp/ci
  apt_update_log="var/tmp/ci/apt-update.$$.log"
  rm -f "${apt_update_log}"
  if di_effect_ci_apt_get \
    -o Acquire::Retries=3 \
    -o Acquire::http::Timeout=30 \
    -o Acquire::https::Timeout=30 \
    update >"${apt_update_log}" 2>&1; then
    cat "${apt_update_log}"
    if grep -Eq '^(W: Failed to fetch|W: Some index files failed|E:)' "${apt_update_log}"; then
      rm -f "${apt_update_log}"
      return 1
    fi
    rm -f "${apt_update_log}"
    return 0
  fi
  command_status=$?
  cat "${apt_update_log}" >&2 || true
  rm -f "${apt_update_log}"
  return "${command_status}"
}

di_effect_ci_apt_install() {
  di_effect_ci_apt_get \
    -o Acquire::Retries=3 \
    -o Acquire::http::Timeout=30 \
    -o Acquire::https::Timeout=30 \
    install -y --no-install-recommends "$@"
}

if command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  di_effect_ci_package_retry di_effect_ci_apt_update_strict
  di_effect_ci_package_retry di_effect_ci_apt_install "$@"
elif command -v apk >/dev/null 2>&1; then
  di_effect_ci_package_retry apk add --no-cache "$@"
elif command -v microdnf >/dev/null 2>&1; then
  di_effect_ci_package_retry microdnf install -y "$@"
else
  echo "System packages are required but no supported package manager was found: $*" >&2
  exit 1
fi
