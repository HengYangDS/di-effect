FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive
ARG ACT_VERSION=v0.2.82
ARG ACTIONLINT_VERSION=1.7.11
ARG GITLAB_CI_LOCAL_VERSION=4.66.0
ARG DOCKER_CLI_VERSION=27.5.1
ARG BUN_VERSION=1.2.4
ARG VALE_VERSION=3.9.5
ARG TAPLO_VERSION=0.10.0

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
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
        yq \
        unzip \
        tmux \
    && rm -rf /var/lib/apt/lists/*

RUN ln -sf /usr/bin/fdfind /usr/local/bin/fd

RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    case "${arch}" in \
      amd64) act_arch="x86_64"; actionlint_arch="amd64"; docker_arch="x86_64"; bun_arch="x64"; vale_arch="64-bit"; taplo_arch="x86_64" ;; \
      arm64) act_arch="arm64"; actionlint_arch="arm64"; docker_arch="aarch64"; bun_arch="aarch64"; vale_arch="arm64"; taplo_arch="aarch64" ;; \
      *) echo "Unsupported architecture: ${arch}" >&2; exit 1 ;; \
    esac; \
    curl -fsSL "https://github.com/oven-sh/bun/releases/download/bun-v${BUN_VERSION}/bun-linux-${bun_arch}.zip" -o /tmp/bun.zip; \
    unzip -q /tmp/bun.zip -d /tmp; \
    mv /tmp/bun-linux-${bun_arch}/bun /usr/local/bin/bun; \
    chmod +x /usr/local/bin/bun; \
    curl -fsSL "https://github.com/tamasfe/taplo/releases/download/${TAPLO_VERSION}/taplo-linux-${taplo_arch}.gz" -o /tmp/taplo.gz; \
    gzip -dc /tmp/taplo.gz > /usr/local/bin/taplo; \
    chmod +x /usr/local/bin/taplo; \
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
    rm -rf /tmp/bun.zip /tmp/bun-linux-${bun_arch} /tmp/taplo.gz /tmp/docker /tmp/docker-cli.tgz /tmp/act.tgz /tmp/actionlint.tgz /tmp/vale.tgz

RUN npm install --global \
    "gitlab-ci-local@${GITLAB_CI_LOCAL_VERSION}"

RUN useradd --create-home --shell /bin/bash app
WORKDIR /workspace

COPY .config/requirements/requirements-dev.txt /tmp/requirements-dev.txt
COPY .config/requirements/requirements-dev.lock /tmp/requirements-dev.lock
RUN pip install --no-cache-dir --upgrade pip \
    && if [ -f /tmp/requirements-dev.lock ]; then pip install --no-cache-dir -r /tmp/requirements-dev.lock; else pip install --no-cache-dir -r /tmp/requirements-dev.txt; fi

COPY tools/autonomy/scripts /opt/di-effect/tools/autonomy/scripts
RUN chmod +x /opt/di-effect/tools/autonomy/scripts/*.sh \
    && ln -sf /opt/di-effect/tools/autonomy/scripts/autonomy_tmux.sh /usr/local/bin/autonomy-tmux \
    && ln -sf /opt/di-effect/tools/autonomy/scripts/run_ci_parity.sh /usr/local/bin/autonomy-ci-parity \
    && ln -sf /opt/di-effect/tools/autonomy/scripts/run_ci_emulators.sh /usr/local/bin/autonomy-ci-emulators

ENV PATH="/opt/di-effect/tools/autonomy/scripts:${PATH}"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

USER app
ENTRYPOINT ["/opt/di-effect/tools/autonomy/scripts/entrypoint.sh"]
CMD ["/opt/di-effect/tools/autonomy/scripts/run_scheduler.sh"]
