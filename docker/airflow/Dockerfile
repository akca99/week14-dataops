FROM apache/airflow:3.1.5

USER root

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        git \
        openssh-client && \
    rm -rf /var/lib/apt/lists/*

USER airflow

RUN pip install --no-cache-dir \
    "apache-airflow==3.1.5" \
    apache-airflow-providers-ssh \
    apache-airflow-providers-git