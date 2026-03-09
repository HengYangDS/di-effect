FROM python:3.12-slim AS agentic-base

ENV DEBIAN_FRONTEND=noninteractive
ARG OPENSPEC_VERSION=1.2.0
ARG TASK_MASTER_AI_VERSION=0.43.0
ARG SPEC_KITTY_CLI_VERSION=1.0.3
ARG SPECFACT_PIP_REF=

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

COPY tools/autonomy/scripts /opt/di-effect/tools/autonomy/scripts
RUN chmod +x /opt/di-effect/tools/autonomy/scripts/*.sh

ENV PATH="/opt/di-effect/tools/autonomy/scripts:${PATH}"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["/opt/di-effect/tools/autonomy/scripts/entrypoint.sh"]
CMD ["sleep", "infinity"]

FROM agentic-base AS agentic-openspec
RUN npm install --global "@fission-ai/openspec@${OPENSPEC_VERSION}"
USER app

FROM agentic-base AS agentic-taskmaster
RUN npm install --global "task-master-ai@${TASK_MASTER_AI_VERSION}"
USER app

FROM agentic-base AS agentic-speckitty
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir "spec-kitty-cli==${SPEC_KITTY_CLI_VERSION}"
USER app

FROM agentic-base AS agentic-specfact
RUN pip install --no-cache-dir --upgrade pip \
    && if [ -n "${SPECFACT_PIP_REF}" ]; then pip install --no-cache-dir "${SPECFACT_PIP_REF}"; fi
USER app
