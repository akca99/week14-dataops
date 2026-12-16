FROM veribilimiokulu/pyspark:4.1.3_python-3.12_java21

USER root

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        openssh-server \
        git \
        sudo && \
    rm -rf /var/lib/apt/lists/*

RUN python -m pip install --no-cache-dir boto3==1.45.1

# Create SSH user
RUN id ssh_train >/dev/null 2>&1 || \
    useradd -m -s /bin/bash ssh_train

# Configure SSH security
RUN mkdir -p /run/sshd /etc/ssh/sshd_config.d && \
    printf '%s\n' \
        'PasswordAuthentication no' \
        'KbdInteractiveAuthentication no' \
        'PubkeyAuthentication yes' \
        'PermitRootLogin no' \
        'AllowUsers ssh_train' \
        > /etc/ssh/sshd_config.d/00-dataops.conf

WORKDIR /opt/dataops

COPY docker/spark_client/entrypoint.sh /usr/local/bin/dataops-entrypoint.sh

RUN sed -i 's/\r$//' /usr/local/bin/dataops-entrypoint.sh && \
    chmod +x /usr/local/bin/dataops-entrypoint.sh

EXPOSE 22

ENTRYPOINT ["/usr/local/bin/dataops-entrypoint.sh"]