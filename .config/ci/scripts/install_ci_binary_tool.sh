#!/bin/sh
set -eu

script_name=".config/ci/scripts/install_ci_binary_tool.sh"

if [ "$#" -lt 5 ] || [ "$#" -gt 7 ]; then
  echo "usage: sh ${script_name} <tool> <version> <archive-name> <url> <kind> [archive-member] [binary-name]" >&2
  exit 2
fi

tool="$1"
version="$2"
archive_name="$3"
url="$4"
kind="$5"
archive_member="${6:-${tool}}"
binary_name="${7:-${tool}}"

cache_root="${DI_EFFECT_CI_TOOL_CACHE_DIR:-var/cache/ci-tools}"
tool_root="${DI_EFFECT_CI_TOOL_DIR:-var/tools/ci/tools}"
ci_bin_dir="var/tools/ci/bin"
artifact_key="$(printf '%s' "${archive_name}" | sed 's/[^A-Za-z0-9._-]/_/g')"
archive_path="${cache_root}/${tool}/${version}/${archive_name}"
install_dir="${tool_root}/${tool}-${version}-${artifact_key}"
binary_path="${install_dir}/${binary_name}"

case "${kind}" in
  raw | gzip | tar-gz) ;;
  *)
    echo "unsupported CI binary archive kind '${kind}'." >&2
    exit 2
    ;;
esac

mkdir -p "${cache_root}/${tool}/${version}" "${tool_root}" "${ci_bin_dir}" var/tmp/ci

if [ ! -s "${archive_path}" ]; then
  sh .config/ci/scripts/download_file.sh "${url}" "${archive_path}"
fi

if [ ! -x "${binary_path}" ]; then
  extract_dir="var/tmp/ci/${tool}-extract.$$"
  rm -rf "${extract_dir}"
  mkdir -p "${extract_dir}" "${install_dir}"
  case "${kind}" in
    raw)
      cp "${archive_path}" "${binary_path}"
      ;;
    gzip)
      gzip -dc "${archive_path}" >"${binary_path}"
      ;;
    tar-gz)
      tar -xzf "${archive_path}" -C "${extract_dir}" "${archive_member}"
      cp "${extract_dir}/${archive_member}" "${binary_path}"
      ;;
  esac
  rm -rf "${extract_dir}"
  chmod +x "${binary_path}"
fi

if [ ! -x "${binary_path}" ]; then
  echo "${tool} bootstrap completed without executable ${binary_path}." >&2
  exit 1
fi

ln -sf "$(pwd)/${binary_path}" "${ci_bin_dir}/${binary_name}"
printf 'Installed %s %s at %s/%s\n' "${tool}" "${version}" "${ci_bin_dir}" "${binary_name}"
