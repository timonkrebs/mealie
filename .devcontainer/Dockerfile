# Empfehlung: bookworm statt bullseye für bessere Kompatibilität in Codespaces
ARG VARIANT="3.12-bookworm"
FROM mcr.microsoft.com/devcontainers/python:${VARIANT}

# Outdated Yarn GPG Key fix (wichtig!)
RUN rm -f /etc/apt/sources.list.d/yarn.list /usr/share/keyrings/yarn-archive-keyring.gpg || true

# Node.js Installation (beibehalten aus Original)
ARG NODE_VERSION="22"
RUN su vscode -c "umask 0002 && . /usr/local/share/nvm/nvm.sh && nvm install ${NODE_VERSION} && npm install -g yarn"

# Globale Tools
RUN npm install -g @go-task/cli json-schema-to-typescript

# System-Pakete für die Übung hinzufügen
RUN apt-get update && apt-get install --no-install-recommends -y \
    graphviz \
    jq \
    sqlite3 \
    curl \
    build-essential \
    ffmpeg \
    libpq-dev \
    libwebp-dev \
    libsasl2-dev libldap2-dev libssl-dev \
    gnupg gnupg2 gnupg1

# Globale NPM Tools (Task ist essenziell für Mealie)
RUN npm install -g @go-task/cli json-schema-to-typescript

# Python Tooling: uv installieren
RUN pip install uv
ENV UV_LINK_MODE=copy

# Shell-History Settings (beibehalten aus Original)
RUN echo "export PROMPT_COMMAND='history -a'" >> /home/vscode/.bashrc \
    && echo "export HISTFILE=~/commandhistory/.bash_history" >> /home/vscode/.bashrc \
    && mkdir -p /home/vscode/commandhistory \
    && chown vscode:vscode -R /home/vscode/

RUN mkdir -p /run/secrets && chown vscode:vscode /run/secrets
