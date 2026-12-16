#!/bin/bash

set -e

echo "Starting Spark Client configuration..."

# Generate SSH host keys
ssh-keygen -A

# Configure SSH public key authentication
install -d -m 700 -o ssh_train -g ssh_train \
    /home/ssh_train/.ssh

install -m 600 -o ssh_train -g ssh_train \
    /run/secrets/airflow_public_key \
    /home/ssh_train/.ssh/authorized_keys

# Prepare application directory
mkdir -p /opt/dataops
chown ssh_train:ssh_train /opt/dataops

# Prepare secure runtime configuration
install -d -m 750 -o root -g ssh_train /etc/dataops

# Configure secure GitHub authentication
if [ -f /run/github-auth/github_token ] && [ -s /run/github-auth/github_token ]; then
    install -m 640 -o root -g ssh_train \
        /run/github-auth/github_token \
        /etc/dataops/github_token
else
    rm -f /etc/dataops/github_token
    echo "Public GitHub repository mode."
fi

umask 077

ENV_FILE=/etc/dataops/runtime.env

# Export only required ETL environment variables
VARIABLES=(
    S3_ENDPOINT_URL
    AWS_ACCESS_KEY_ID
    AWS_SECRET_ACCESS_KEY
    AWS_DEFAULT_REGION
    S3_BUCKET
    S3_OBJECT_KEY
    POSTGRES_HOST
    POSTGRES_PORT
    POSTGRES_DB
    POSTGRES_USER
    POSTGRES_PASSWORD
)

{
    for VAR in "${VARIABLES[@]}"; do
        if [[ -z "${!VAR:-}" ]]; then
            echo "Missing required variable: $VAR" >&2
            exit 1
        fi

        printf 'export %s=%q\n' "$VAR" "${!VAR}"
    done
} > "$ENV_FILE"

# Make Git authentication available in SSH sessions
printf '%s\n' \
    'export GIT_ASKPASS=/usr/local/bin/git-askpass.sh' \
    'export GIT_TERMINAL_PROMPT=0' \
    'export GITHUB_TOKEN_FILE=/etc/dataops/github_token' \
    >> "$ENV_FILE"

chown root:ssh_train "$ENV_FILE"
chmod 640 "$ENV_FILE"

umask 022

echo "ETL environment configuration completed."
echo "Spark Client SSH configuration completed."

exec /usr/sbin/sshd -D -e
