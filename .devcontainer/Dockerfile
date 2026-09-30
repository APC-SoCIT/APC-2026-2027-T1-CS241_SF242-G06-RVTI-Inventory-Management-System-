FROM mcr.microsoft.com/devcontainers/python:1-3.11-bookworm

RUN rm -f /etc/apt/sources.list.d/yarn.list /etc/apt/sources.list.d/yarn.sources \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        build-essential \
        cron \
        curl \
        git \
        libffi-dev \
        libjpeg-dev \
        libmariadb-dev \
        libmariadb-dev-compat \
        libssl-dev \
        mariadb-client \
        mariadb-server \
        pkg-config \
        redis-server \
        supervisor \
        xvfb \
        zlib1g-dev \
        python3-dev \
        python3-setuptools \
        python3-venv \
    && rm -rf /var/lib/apt/lists/*

# MariaDB configuration for Frappe Framework v15
RUN printf '[mysqld]\ncharacter-set-client-handshake = FALSE\ncharacter-set-server = utf8mb4\ncollation-server = utf8mb4_unicode_ci\ndefault-storage-engine = InnoDB\nmax_allowed_packet = 256M\n\n[mysql]\ndefault-character-set = utf8mb4\n' \
    > /etc/mysql/mariadb.conf.d/99-frappe.cnf

USER vscode
