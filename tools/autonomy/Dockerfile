FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        curl \
        git \
        jq \
        just \
        nodejs \
        npm \
        procps \
        ripgrep \
        tmux \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/bash app
WORKDIR /workspace

COPY .config/requirements/requirements-dev.txt /tmp/requirements-dev.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /tmp/requirements-dev.txt

COPY tools/autonomy/scripts /opt/di-effect/tools/autonomy/scripts
RUN chmod +x /opt/di-effect/tools/autonomy/scripts/*.sh \
    && ln -sf /opt/di-effect/tools/autonomy/scripts/autonomy_tmux.sh /usr/local/bin/autonomy-tmux \
    && ln -sf /opt/di-effect/tools/autonomy/scripts/run_ci_parity.sh /usr/local/bin/autonomy-ci-parity

ENV PATH="/opt/di-effect/tools/autonomy/scripts:${PATH}"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

USER app
ENTRYPOINT ["/opt/di-effect/tools/autonomy/scripts/entrypoint.sh"]
CMD ["/opt/di-effect/tools/autonomy/scripts/run_scheduler.sh"]
