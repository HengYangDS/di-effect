#!/bin/sh
set -eu

if [ "$#" -eq 0 ]; then
  echo "usage: sh .config/ci/scripts/install_system_packages.sh <package...>" >&2
  exit 2
fi

attempts="${DI_EFFECT_CI_PACKAGE_ATTEMPTS:-4}"
delay_seconds="${DI_EFFECT_CI_PACKAGE_RETRY_DELAY_SECONDS:-3}"
apt_cache_dir="${DI_EFFECT_CI_APT_CACHE_DIR:-var/cache/apt}"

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
    else
      command_status=$?
    fi
    if [ "${attempt}" -ge "${attempts}" ]; then
      echo "Command failed after ${attempts} attempt(s): $*" >&2
      return "${command_status}"
    fi
    echo "Command failed with status ${command_status}; retrying ${attempt}/${attempts}: $*" >&2
    sleep "${delay_seconds}"
    attempt=$((attempt + 1))
  done
}

di_effect_ci_prepare_apt_cache() {
  mkdir -p \
    "${apt_cache_dir}/archives/partial" \
    "${apt_cache_dir}/lists/partial"
}

di_effect_ci_apt_lists_available() {
  if [ ! -d "${apt_cache_dir}/lists" ]; then
    return 1
  fi
  find "${apt_cache_dir}/lists" -type f ! -name lock ! -path '*/partial/*' | grep -q .
}

di_effect_ci_apt_get() {
  apt_lists_dir="$(pwd)/${apt_cache_dir}/lists"
  apt_archives_dir="$(pwd)/${apt_cache_dir}/archives"
  apt_args="
    -o Dir::State::lists=${apt_lists_dir}
    -o Dir::Cache::archives=${apt_archives_dir}
    -o Acquire::Retries=3
    -o Acquire::http::Timeout=30
    -o Acquire::https::Timeout=30
  "
  if [ "$(id -u)" = "0" ]; then
    # shellcheck disable=SC2086
    apt-get ${apt_args} "$@"
    return $?
  fi
  # shellcheck disable=SC2086
  sudo apt-get ${apt_args} "$@"
}

di_effect_ci_apt_update_strict() {
  di_effect_ci_prepare_apt_cache
  mkdir -p var/tmp/ci
  apt_update_log="var/tmp/ci/apt-update.$$.log"
  rm -f "${apt_update_log}"
  if di_effect_ci_apt_get update >"${apt_update_log}" 2>&1; then
    cat "${apt_update_log}"
    if grep -Eq '^(W: Failed to fetch|W: Some index files failed|E:)' "${apt_update_log}"; then
      if di_effect_ci_apt_lists_available; then
        echo "Apt update reported transient fetch warnings; using cached package lists." >&2
        rm -f "${apt_update_log}"
        return 0
      fi
      rm -f "${apt_update_log}"
      return 1
    fi
    rm -f "${apt_update_log}"
    return 0
  fi
  command_status=$?
  cat "${apt_update_log}" >&2 || true
  rm -f "${apt_update_log}"
  if di_effect_ci_apt_lists_available; then
    echo "Apt update failed with status ${command_status}; using cached package lists." >&2
    return 0
  fi
  return "${command_status}"
}

di_effect_ci_apt_install() {
  di_effect_ci_prepare_apt_cache
  di_effect_ci_apt_get install -y --no-install-recommends "$@"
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
