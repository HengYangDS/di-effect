FROM python:3.12-slim AS agentic-base

ENV DEBIAN_FRONTEND=noninteractive
ARG OPENSPEC_VERSION=1.6.0

# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        git \
        jq \
        nodejs \
        npm \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/bash app
WORKDIR /workspace

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

CMD ["sleep", "infinity"]

FROM agentic-base AS agentic-openspec
RUN npm install --global "@fission-ai/openspec@${OPENSPEC_VERSION}"
USER app
