#!/bin/sh
set -eu

if [ -n "${NODE_MAJOR:-}" ]; then
  node_major="${NODE_MAJOR}"
else
  node_major="$(cat .node-version)"
fi
node_major="${node_major#v}"
node_exact_version=""
case "${node_major}" in
  *.*)
    node_exact_version="${node_major}"
    node_major="${node_major%%.*}"
    ;;
esac

case "${node_major}" in
  '' | *[!0-9]*)
    echo "Node major version must be numeric; got '${node_major}'." >&2
    exit 1
    ;;
esac

node_cache_dir="${DI_EFFECT_CI_NODE_CACHE_DIR:-var/cache/node}"
node_tool_dir="${DI_EFFECT_CI_NODE_TOOL_DIR:-var/tools/ci/node}"
ci_bin_dir="var/tools/ci/bin"
binary_first="${DI_EFFECT_CI_NODE_BINARY_FIRST:-1}"
nodesource_fallback="${DI_EFFECT_CI_NODE_NODESOURCE_FALLBACK:-1}"

installed_node_matches() {
  if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
    return 1
  fi
  installed_version="$(node --version 2>/dev/null || true)"
  case "${installed_version}" in
    v"${node_major}".*) return 0 ;;
    *) return 1 ;;
  esac
}

install_missing_system_packages() {
  missing_packages=""
  for package in "$@"; do
    case "${package}" in
      ca-certificates)
        if [ ! -f /etc/ssl/certs/ca-certificates.crt ]; then
          missing_packages="${missing_packages} ${package}"
        fi
        ;;
      curl)
        if ! command -v curl >/dev/null 2>&1; then
          missing_packages="${missing_packages} ${package}"
        fi
        ;;
      gnupg)
        if ! command -v gpg >/dev/null 2>&1; then
          missing_packages="${missing_packages} ${package}"
        fi
        ;;
      *)
        missing_packages="${missing_packages} ${package}"
        ;;
    esac
  done
  if [ -n "${missing_packages}" ]; then
    # shellcheck disable=SC2086
    sh .config/ci/scripts/install_system_packages.sh ${missing_packages}
  fi
}

link_node_tools() {
  node_prefix="$1"
  mkdir -p "${ci_bin_dir}"
  for tool in node npm npx; do
    if [ -x "${node_prefix}/bin/${tool}" ]; then
      ln -sf "$(pwd)/${node_prefix}/bin/${tool}" "${ci_bin_dir}/${tool}"
      if [ "$(id -u)" = "0" ] && [ -d /usr/local/bin ] && [ -w /usr/local/bin ]; then
        ln -sf "$(pwd)/${node_prefix}/bin/${tool}" "/usr/local/bin/${tool}"
      fi
    fi
  done
  ci_bin_path="$(pwd)/${ci_bin_dir}"
  PATH="${ci_bin_path}:${PATH}"
  export PATH
}

resolve_node_archive() {
  node_arch="$1"
  shasums_path="$2"
  if [ -n "${node_exact_version}" ]; then
    printf 'node-v%s-linux-%s.tar.gz\n' "${node_exact_version}" "${node_arch}"
    return 0
  fi
  awk -v node_arch="${node_arch}" '
    $2 ~ "^node-v[0-9][0-9.]*-linux-" node_arch "\\.tar\\.gz$" {
      print $2
      exit
    }
  ' "${shasums_path}"
}

verify_node_archive() {
  shasums_path="$1"
  archive_name="$2"
  archive_path="$3"
  if ! command -v sha256sum >/dev/null 2>&1; then
    echo "sha256sum is required to verify downloaded Node archives." >&2
    return 1
  fi
  expected_sha="$(awk -v archive="${archive_name}" '$2 == archive { print $1; exit }' "${shasums_path}")"
  if [ -z "${expected_sha}" ]; then
    echo "Node archive ${archive_name} was not listed in SHASUMS256.txt." >&2
    return 1
  fi
  printf '%s  %s\n' "${expected_sha}" "${archive_path}" | sha256sum -c -
}

install_node_binary() {
  case "$(uname -s)" in
    Linux) ;;
    *)
      echo "Official Node binary cache bootstrap requires a Linux container runner." >&2
      return 1
      ;;
  esac

  case "$(uname -m)" in
    x86_64 | amd64) node_arch="x64" ;;
    aarch64 | arm64) node_arch="arm64" ;;
    *)
      echo "Unsupported architecture for Node binary cache bootstrap: $(uname -m)" >&2
      return 1
      ;;
  esac

  install_missing_system_packages ca-certificates curl

  mkdir -p "${node_cache_dir}" "${node_tool_dir}" var/tmp/ci
  if [ -n "${node_exact_version}" ]; then
    node_dist_path="v${node_exact_version}"
  else
    node_dist_path="latest-v${node_major}.x"
  fi
  shasums_path="var/tmp/ci/node-${node_dist_path}-SHASUMS256.txt"
  sh .config/ci/scripts/download_file.sh \
    "https://nodejs.org/dist/${node_dist_path}/SHASUMS256.txt" \
    "${shasums_path}"

  archive_name="$(resolve_node_archive "${node_arch}" "${shasums_path}")"
  if [ -z "${archive_name}" ]; then
    echo "Unable to resolve a Node linux-${node_arch} archive for major ${node_major}." >&2
    return 1
  fi

  archive_path="${node_cache_dir}/${archive_name}"
  if [ -s "${archive_path}" ]; then
    verify_node_archive "${shasums_path}" "${archive_name}" "${archive_path}" || rm -f "${archive_path}"
  fi
  if [ ! -s "${archive_path}" ]; then
    sh .config/ci/scripts/download_file.sh \
      "https://nodejs.org/dist/${node_dist_path}/${archive_name}" \
      "${archive_path}"
    verify_node_archive "${shasums_path}" "${archive_name}" "${archive_path}"
  fi

  node_dir_name="${archive_name%.tar.gz}"
  node_prefix="${node_tool_dir}/${node_dir_name}"
  if [ ! -x "${node_prefix}/bin/node" ] || [ ! -x "${node_prefix}/bin/npm" ]; then
    extract_dir="var/tmp/ci/node-extract.$$"
    rm -rf "${extract_dir}"
    mkdir -p "${extract_dir}"
    tar -xzf "${archive_path}" -C "${extract_dir}"
    rm -rf "${node_prefix}"
    mv "${extract_dir}/${node_dir_name}" "${node_prefix}"
    rm -rf "${extract_dir}"
  fi

  link_node_tools "${node_prefix}"
  installed_node_matches
}

install_node_nodesource() {
  if ! command -v apt-get >/dev/null 2>&1; then
    echo "NodeSource bootstrap requires apt-get on Linux container runners." >&2
    return 1
  fi

  export DEBIAN_FRONTEND=noninteractive

  install_missing_system_packages ca-certificates curl gnupg

  install -d -m 0755 /etc/apt/keyrings
  mkdir -p var/tmp/ci
  nodesource_key="var/tmp/ci/nodesource-repo.gpg.key"

  sh .config/ci/scripts/download_file.sh \
    "https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key" \
    "${nodesource_key}"

  if [ ! -s "${nodesource_key}" ]; then
    echo "NodeSource key download produced an empty file." >&2
    return 1
  fi

  gpg --batch --yes --dearmor -o /etc/apt/keyrings/nodesource.gpg "${nodesource_key}"
  chmod 0644 /etc/apt/keyrings/nodesource.gpg

  echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_${node_major}.x nodistro main" \
    >/etc/apt/sources.list.d/nodesource.list

  sh .config/ci/scripts/install_system_packages.sh nodejs
  installed_node_matches
}

if ! installed_node_matches; then
  if [ "${binary_first}" = "1" ] && install_node_binary; then
    :
  elif [ "${nodesource_fallback}" = "1" ] && install_node_nodesource; then
    :
  else
    echo "Unable to install Node.js ${node_major} through binary cache or NodeSource fallback." >&2
    exit 1
  fi
fi

node --version
npm --version
