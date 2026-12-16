from datetime import datetime, timedelta, timezone

from airflow.sdk import DAG, Param
from airflow.providers.ssh.operators.ssh import SSHOperator


with DAG(
    dag_id="dataops_transactions_pipeline",
    description="DataOps ETL pipeline from RustFS to PostgreSQL",
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    params={
        "git_sha": Param(
            default="",
            type="string",
            pattern="^([0-9a-f]{40})?$",
            description="GitHub deployment commit SHA",
        ),
    },
    default_args={
        "owner": "dataops",
        "retries": 1,
        "retry_delay": timedelta(minutes=1),
    },
    tags=["dataops", "week14", "pandas", "etl"],
) as dag:

    run_etl = SSHOperator(
        task_id="run_etl_on_spark_client",
        ssh_conn_id="spark_client_ssh",
        conn_timeout=30,
        cmd_timeout=600,
        command="""
            set -e

            source /etc/dataops/runtime.env

            cd /opt/dataops

            if [ ! -d .git ]; then
                git clone \
                    --branch main \
                    https://github.com/akca99/week14-dataops.git .
            fi

            git fetch origin main

            GIT_SHA="{{ params.git_sha }}"

            if [ -z "$GIT_SHA" ]; then
                GIT_SHA=$(git rev-parse origin/main)
            fi

            if ! [[ "$GIT_SHA" =~ ^[0-9a-f]{40}$ ]]; then
                echo "Invalid Git commit SHA"
                exit 1
            fi

            git merge-base --is-ancestor "$GIT_SHA" origin/main

            git checkout --detach "$GIT_SHA"

            echo "Application Git commit:"
            git rev-parse HEAD

            echo "Starting ETL application..."

            python apps/etl_transactions.py

            echo "ETL application completed."
        """,
    )
