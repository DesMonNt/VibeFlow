FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates git \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y nodejs \
    && npm install -g @anthropic-ai/claude-code \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

RUN groupadd -r agent && \
    useradd -r -g agent -m -d /home/agent -s /bin/bash agent && \
    mkdir -p /home/agent && \
    chown -R agent:agent /home/agent

WORKDIR /home/agent

USER agent

CMD ["sleep", "infinity"]
