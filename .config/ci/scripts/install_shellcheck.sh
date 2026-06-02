#!/bin/sh
set -eu

if command -v shellcheck >/dev/null 2>&1; then
  shellcheck --version
  exit 0
fi

shellcheck_version="${SHELLCHECK_VERSION:-0.11.0}"
shellcheck_cache_dir="${DI_EFFECT_CI_SHELLCHECK_CACHE_DIR:-var/cache/shellcheck}"
shellcheck_tool_dir="${DI_EFFECT_CI_SHELLCHECK_TOOL_DIR:-var/tools/ci/shellcheck}"
ci_bin_dir="var/tools/ci/bin"
attempts="${DI_EFFECT_CI_PACKAGE_ATTEMPTS:-4}"
delay_seconds="${DI_EFFECT_CI_PACKAGE_RETRY_DELAY_SECONDS:-3}"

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

link_shellcheck() {
  shellcheck_path="$1"
  mkdir -p "${ci_bin_dir}"
  ln -sf "$(pwd)/${shellcheck_path}" "${ci_bin_dir}/shellcheck"
  if [ -d /usr/local/bin ]; then
    if [ "$(id -u)" = "0" ] && [ -w /usr/local/bin ]; then
      ln -sf "$(pwd)/${shellcheck_path}" /usr/local/bin/shellcheck
    elif command -v sudo >/dev/null 2>&1; then
      sudo ln -sf "$(pwd)/${shellcheck_path}" /usr/local/bin/shellcheck || true
    fi
  fi
  ci_bin_path="$(pwd)/${ci_bin_dir}"
  PATH="${ci_bin_path}:${PATH}"
  export PATH
}

install_shellcheck_binary() {
  case "$(uname -s)" in
    Linux) ;;
    *)
      echo "Official ShellCheck binary bootstrap requires a Linux runner." >&2
      return 1
      ;;
  esac

  case "$(uname -m)" in
    x86_64 | amd64) shellcheck_arch="x86_64" ;;
    aarch64 | arm64) shellcheck_arch="aarch64" ;;
    *)
      echo "Unsupported architecture for ShellCheck binary bootstrap: $(uname -m)" >&2
      return 1
      ;;
  esac

  if ! command -v curl >/dev/null 2>&1; then
    echo "curl is required for ShellCheck binary bootstrap." >&2
    return 1
  fi

  archive_name="shellcheck-v${shellcheck_version}.linux.${shellcheck_arch}.tar.xz"
  archive_path="${shellcheck_cache_dir}/${archive_name}"
  shellcheck_dir_name="shellcheck-v${shellcheck_version}"
  shellcheck_prefix="${shellcheck_tool_dir}/${shellcheck_dir_name}-${shellcheck_arch}"
  shellcheck_path="${shellcheck_prefix}/shellcheck"

  if [ ! -x "${shellcheck_path}" ]; then
    mkdir -p "${shellcheck_cache_dir}" "${shellcheck_tool_dir}" var/tmp/ci
    if [ ! -s "${archive_path}" ]; then
      sh .config/ci/scripts/download_file.sh \
        "https://github.com/koalaman/shellcheck/releases/download/v${shellcheck_version}/${archive_name}" \
        "${archive_path}"
    fi
    extract_dir="var/tmp/ci/shellcheck-extract.$$"
    rm -rf "${extract_dir}"
    mkdir -p "${extract_dir}"
    tar -xJf "${archive_path}" -C "${extract_dir}"
    rm -rf "${shellcheck_prefix}"
    mv "${extract_dir}/${shellcheck_dir_name}" "${shellcheck_prefix}"
    rm -rf "${extract_dir}"
  fi

  if [ ! -x "${shellcheck_path}" ]; then
    echo "ShellCheck binary archive did not provide ${shellcheck_path}." >&2
    return 1
  fi

  link_shellcheck "${shellcheck_path}"
  command -v shellcheck >/dev/null 2>&1
}

if install_shellcheck_binary; then
  :
elif command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  di_effect_ci_package_retry di_effect_ci_apt_get update
  di_effect_ci_package_retry di_effect_ci_apt_get install -y --no-install-recommends shellcheck
elif command -v apk >/dev/null 2>&1; then
  di_effect_ci_package_retry apk add --no-cache shellcheck
else
  echo "ShellCheck is required but no supported package manager was found." >&2
  exit 1
fi

if ! command -v shellcheck >/dev/null 2>&1; then
  echo "ShellCheck installation completed without providing shellcheck on PATH." >&2
  exit 1
fi

shellcheck --version
