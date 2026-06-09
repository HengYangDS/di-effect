FROM temporalio/admin-tools:1.31.0 AS temporal-admin-tools

FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive
ARG ACT_VERSION=v0.2.89
ARG ACTIONLINT_VERSION=1.7.12
ARG GITLAB_CI_LOCAL_VERSION=4.72.0
ARG DOCKER_CLI_VERSION=29.5.3
ARG BUN_VERSION=1.3.14
ARG VALE_VERSION=3.14.2
ARG MERMAID_CLI_VERSION=11.15.0
ARG LYCHEE_VERSION=lychee-v0.24.2
ARG TAPLO_VERSION=0.10.0
ARG SHFMT_VERSION=v3.13.1

# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        chromium \
        chromium-sandbox \
        curl \
        fd-find \
        git \
        jq \
        just \
        nodejs \
        npm \
        procps \
        ripgrep \
        rsync \
        shellcheck \
        yq \
        unzip \
        tmux \
    && rm -rf /var/lib/apt/lists/*

RUN ln -sf /usr/bin/fdfind /usr/local/bin/fd

RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    case "${arch}" in \
      amd64) act_arch="x86_64"; actionlint_arch="amd64"; docker_arch="x86_64"; bun_arch="x64"; vale_arch="64-bit"; lychee_arch="x86_64"; taplo_arch="x86_64"; shfmt_arch="amd64" ;; \
      arm64) act_arch="arm64"; actionlint_arch="arm64"; docker_arch="aarch64"; bun_arch="aarch64"; vale_arch="arm64"; lychee_arch="aarch64"; taplo_arch="aarch64"; shfmt_arch="arm64" ;; \
      *) echo "Unsupported architecture: ${arch}" >&2; exit 1 ;; \
    esac; \
    curl -fsSL "https://github.com/oven-sh/bun/releases/download/bun-v${BUN_VERSION}/bun-linux-${bun_arch}.zip" -o /tmp/bun.zip; \
    unzip -q /tmp/bun.zip -d /tmp; \
    mv /tmp/bun-linux-${bun_arch}/bun /usr/local/bin/bun; \
    chmod +x /usr/local/bin/bun; \
    curl -fsSL "https://github.com/tamasfe/taplo/releases/download/${TAPLO_VERSION}/taplo-linux-${taplo_arch}.gz" -o /tmp/taplo.gz; \
    gzip -dc /tmp/taplo.gz > /usr/local/bin/taplo; \
    chmod +x /usr/local/bin/taplo; \
    curl -fsSL "https://github.com/mvdan/sh/releases/download/${SHFMT_VERSION}/shfmt_${SHFMT_VERSION}_linux_${shfmt_arch}" -o /usr/local/bin/shfmt; \
    chmod +x /usr/local/bin/shfmt; \
    curl -fsSL "https://download.docker.com/linux/static/stable/${docker_arch}/docker-${DOCKER_CLI_VERSION}.tgz" -o /tmp/docker-cli.tgz; \
    tar -xzf /tmp/docker-cli.tgz -C /tmp; \
    mv /tmp/docker/docker /usr/local/bin/docker; \
    chmod +x /usr/local/bin/docker; \
    curl -fsSL "https://github.com/nektos/act/releases/download/${ACT_VERSION}/act_Linux_${act_arch}.tar.gz" -o /tmp/act.tgz; \
    tar -xzf /tmp/act.tgz -C /usr/local/bin act; \
    chmod +x /usr/local/bin/act; \
    curl -fsSL "https://github.com/rhysd/actionlint/releases/download/v${ACTIONLINT_VERSION}/actionlint_${ACTIONLINT_VERSION}_linux_${actionlint_arch}.tar.gz" -o /tmp/actionlint.tgz; \
    tar -xzf /tmp/actionlint.tgz -C /usr/local/bin actionlint; \
    chmod +x /usr/local/bin/actionlint; \
    curl -fsSL "https://github.com/errata-ai/vale/releases/download/v${VALE_VERSION}/vale_${VALE_VERSION}_Linux_${vale_arch}.tar.gz" -o /tmp/vale.tgz; \
    tar -xzf /tmp/vale.tgz -C /tmp; \
    mv /tmp/vale /usr/local/bin/vale; \
    chmod +x /usr/local/bin/vale; \
    curl -fsSL "https://github.com/lycheeverse/lychee/releases/download/${LYCHEE_VERSION}/lychee-${lychee_arch}-unknown-linux-gnu.tar.gz" -o /tmp/lychee.tgz; \
    tar -xzf /tmp/lychee.tgz -C /tmp; \
    mv "/tmp/lychee-${lychee_arch}-unknown-linux-gnu/lychee" /usr/local/bin/lychee; \
    chmod +x /usr/local/bin/lychee; \
    rm -rf /tmp/bun.zip /tmp/bun-linux-${bun_arch} /tmp/taplo.gz /tmp/docker /tmp/docker-cli.tgz /tmp/act.tgz /tmp/actionlint.tgz /tmp/vale.tgz /tmp/lychee.tgz /tmp/lychee-${lychee_arch}-unknown-linux-gnu

# hadolint ignore=DL3044
ENV PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium
ENV PUPPETEER_SKIP_DOWNLOAD=true

# hadolint ignore=DL3059
RUN npm install --global \
    "gitlab-ci-local@${GITLAB_CI_LOCAL_VERSION}" \
    "@mermaid-js/mermaid-cli@${MERMAID_CLI_VERSION}"

# hadolint ignore=DL3059
RUN useradd --create-home --shell /bin/bash app \
    && mkdir -p /Users \
    && chown app:app /Users
WORKDIR /workspace

COPY .config/requirements/requirements-dev.txt /tmp/requirements-dev.txt
COPY .config/requirements/requirements-dev.lock /tmp/requirements-dev.lock
# hadolint ignore=DL3013
RUN pip install --no-cache-dir --upgrade pip \
    && if [ -f /tmp/requirements-dev.lock ]; then pip install --no-cache-dir -r /tmp/requirements-dev.lock; else pip install --no-cache-dir -r /tmp/requirements-dev.txt; fi

COPY --from=temporal-admin-tools /usr/local/bin/temporal /usr/local/bin/temporal
COPY --from=temporal-admin-tools /usr/local/bin/temporal-sql-tool /usr/local/bin/temporal-sql-tool
COPY --from=temporal-admin-tools /etc/temporal/schema /etc/temporal/schema

RUN ln -sf /workspace/di-effect /usr/local/bin/di-effect

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DI_EFFECT_REPO_ROOT=/workspace
ENV DI_EFFECT_PYTHON=/usr/local/bin/python
ENV DI_EFFECT_IN_DOCKER_GATE=1

USER app
ENTRYPOINT ["/usr/local/bin/di-effect", "repo", "autonomy", "container", "bootstrap", "--"]
CMD ["sleep", "infinity"]
