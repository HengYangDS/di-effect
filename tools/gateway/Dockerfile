# The gateway service image built from the workspace: Python 3.14 and uv from the digest-pinned
# base image, the governance package with its oidc extra installed from the lockfile, and the
# module entry point as the entrypoint running as the non-root user `gateway`. The Compose stack
# in docker-compose.gateway.yml runs it with the service flags.
FROM ghcr.io/astral-sh/uv:0.14.0-python3.14-trixie-slim@sha256:e77ac878fd4efce2e1def4c187ce5c96b81ad57ef7a744adb29e668650479e02

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock VERSION LICENSE NOTICE ./
COPY packages ./packages
RUN uv sync --frozen --no-dev --no-editable --package di-effect-governance --extra oidc

RUN useradd --system --uid 10001 --create-home gateway \
    && install -d -o gateway -g gateway /var/lib/gateway
USER gateway

ENTRYPOINT ["/app/.venv/bin/python", "-m", "di_effect_governance.policy.gateway_http.service"]
