FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    nodejs \
    npm \
    git \
    bash \
    coreutils \
    ca-certificates \
    && pip3 install --no-cache-dir pytest \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash sandboxuser \
    && mkdir -p /workspace \
    && chown -R sandboxuser:sandboxuser /workspace

USER sandboxuser
WORKDIR /workspace

CMD ["sleep", "infinity"]
