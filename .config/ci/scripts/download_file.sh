#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
  echo "usage: sh .config/ci/scripts/download_file.sh <url> <destination>" >&2
  exit 2
fi

url="$1"
dest="$2"
attempts="${DI_EFFECT_CI_DOWNLOAD_ATTEMPTS:-4}"
delay_seconds="${DI_EFFECT_CI_DOWNLOAD_RETRY_DELAY_SECONDS:-3}"
connect_timeout_seconds="${DI_EFFECT_CI_DOWNLOAD_CONNECT_TIMEOUT_SECONDS:-20}"
max_time_seconds="${DI_EFFECT_CI_DOWNLOAD_MAX_TIME_SECONDS:-120}"

case "${attempts}" in
  '' | *[!0-9]*)
    echo "DI_EFFECT_CI_DOWNLOAD_ATTEMPTS must be a positive integer." >&2
    exit 2
    ;;
esac

if [ "${attempts}" -lt 1 ]; then
  echo "DI_EFFECT_CI_DOWNLOAD_ATTEMPTS must be at least 1." >&2
  exit 2
fi

case "${dest}" in
  */*)
    dest_dir="${dest%/*}"
    mkdir -p "${dest_dir}"
    ;;
  *)
    dest_dir="."
    ;;
esac

tmp="${dest}.tmp.$$"
trap 'rm -f "${tmp}"' EXIT HUP INT TERM

attempt=1
while :; do
  rm -f "${tmp}"
  if curl -fsSL \
    --connect-timeout "${connect_timeout_seconds}" \
    --max-time "${max_time_seconds}" \
    -o "${tmp}" \
    "${url}"; then
    if [ -s "${tmp}" ]; then
      mv "${tmp}" "${dest}"
      trap - EXIT HUP INT TERM
      exit 0
    fi
    status=1
    echo "Downloaded empty file from ${url}" >&2
  else
    status=$?
  fi

  if [ "${attempt}" -ge "${attempts}" ]; then
    echo "Download failed after ${attempts} attempt(s): ${url}" >&2
    exit "${status}"
  fi

  echo "Download failed with status ${status}; retrying ${attempt}/${attempts}: ${url}" >&2
  sleep "${delay_seconds}"
  attempt=$((attempt + 1))
done
