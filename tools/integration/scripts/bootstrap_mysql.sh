#!/usr/bin/env bash
set -euo pipefail

: "${MYSQL_HOST:?MYSQL_HOST is required}"
: "${MYSQL_ROOT_PASSWORD:?MYSQL_ROOT_PASSWORD is required}"
: "${MYSQL_DATABASE:?MYSQL_DATABASE is required}"
: "${MYSQL_USER:?MYSQL_USER is required}"
: "${MYSQL_PASSWORD:?MYSQL_PASSWORD is required}"

MYSQL_BOOTSTRAP_USERS="${MYSQL_BOOTSTRAP_USERS:-}"

ready=""
for _ in $(seq 1 30); do
  if mysqladmin ping -h "${MYSQL_HOST}" -u root -p"${MYSQL_ROOT_PASSWORD}"; then
    ready="1"
    break
  fi
  sleep 2
done
if [ -z "${ready}" ]; then
  echo "MySQL not ready after retries." >&2
  exit 1
fi

mysql -h "${MYSQL_HOST}" -u root -p"${MYSQL_ROOT_PASSWORD}" -e "CREATE DATABASE IF NOT EXISTS ${MYSQL_DATABASE}; CREATE USER IF NOT EXISTS '${MYSQL_USER}'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}'; ALTER USER '${MYSQL_USER}'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}'; GRANT ALL PRIVILEGES ON ${MYSQL_DATABASE}.* TO '${MYSQL_USER}'@'%'; FLUSH PRIVILEGES;"

for bootstrap_user in $(echo "${MYSQL_BOOTSTRAP_USERS}" | tr ',' ' '); do
  bootstrap_user="$(echo "${bootstrap_user}" | tr -d ' ')"
  [ -z "${bootstrap_user}" ] && continue
  mysql -h "${MYSQL_HOST}" -u root -p"${MYSQL_ROOT_PASSWORD}" -e "CREATE USER IF NOT EXISTS '${bootstrap_user}'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}'; ALTER USER '${bootstrap_user}'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}'; GRANT ALL PRIVILEGES ON ${MYSQL_DATABASE}.* TO '${bootstrap_user}'@'%'; FLUSH PRIVILEGES;"
done
