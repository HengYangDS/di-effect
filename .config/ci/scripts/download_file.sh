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
max_time_seconds="${DI_EFFECT_CI_DOWNLOAD_MAX_TIME_SECONDS:-300}"
low_speed_limit="${DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_LIMIT:-1024}"
low_speed_time_seconds="${DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_TIME_SECONDS:-30}"

validate_positive_integer() {
  name="$1"
  value="$2"
  case "${value}" in
    '' | *[!0-9]*)
      echo "${name} must be a positive integer." >&2
      exit 2
      ;;
  esac

  if [ "${value}" -lt 1 ]; then
    echo "${name} must be at least 1." >&2
    exit 2
  fi
}

validate_positive_integer DI_EFFECT_CI_DOWNLOAD_ATTEMPTS "${attempts}"
validate_positive_integer DI_EFFECT_CI_DOWNLOAD_RETRY_DELAY_SECONDS "${delay_seconds}"
validate_positive_integer DI_EFFECT_CI_DOWNLOAD_CONNECT_TIMEOUT_SECONDS "${connect_timeout_seconds}"
validate_positive_integer DI_EFFECT_CI_DOWNLOAD_MAX_TIME_SECONDS "${max_time_seconds}"
validate_positive_integer DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_LIMIT "${low_speed_limit}"
validate_positive_integer DI_EFFECT_CI_DOWNLOAD_LOW_SPEED_TIME_SECONDS "${low_speed_time_seconds}"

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

download_once() {
  if [ -s "${tmp}" ]; then
    partial_size="$(wc -c <"${tmp}" | tr -d ' ')"
    echo "Resuming partial download (${partial_size} bytes): ${url}" >&2
    if curl -fsSL \
      -C - \
      --connect-timeout "${connect_timeout_seconds}" \
      --max-time "${max_time_seconds}" \
      --speed-limit "${low_speed_limit}" \
      --speed-time "${low_speed_time_seconds}" \
      -o "${tmp}" \
      "${url}"; then
      return 0
    fi
    status=$?
    if [ "${status}" -eq 33 ]; then
      echo "Server rejected resume; restarting download: ${url}" >&2
      rm -f "${tmp}"
    else
      return "${status}"
    fi
  fi

  curl -fsSL \
    --connect-timeout "${connect_timeout_seconds}" \
    --max-time "${max_time_seconds}" \
    --speed-limit "${low_speed_limit}" \
    --speed-time "${low_speed_time_seconds}" \
    -o "${tmp}" \
    "${url}"
}

rm -f "${tmp}"
attempt=1
while :; do
  if download_once; then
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
