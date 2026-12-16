# Week 14 — End-to-End DataOps Pipeline

## 1. Project Overview

This project implements an end-to-end DataOps pipeline for cleaning
dirty store transaction data and loading it into PostgreSQL.

The pipeline integrates Git-based development, automated testing,
code review, continuous deployment, workflow orchestration,
object storage and data quality validation.

## 2. Architecture

```mermaid
flowchart TD
    A[Developer] --> B[Dev Branch]
    B --> C[GitHub Actions CI]
    C --> D[Pull Request and Code Review]
    D --> E[Main Branch]
    E --> F[GitHub Actions CD]
    E --> G[Airflow GitDagBundle]
    F --> H[Self-hosted Runner]
    H --> I[Airflow DAG]
    G --> I
    I -->|SSHOperator| J[Spark Client Container]
    K[RustFS Bronze Bucket] -->|Extract| J
    J --> L[Pandas Data Cleaning]
    L -->|Full Load| M[PostgreSQL]
```

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Windows and WSL2 | Development environment |
| Oracle Linux | Linux environment |
| VS Code | Development IDE |
| Docker Compose | Container orchestration |
| Python 3.12 | Application development |
| Pandas | Data cleaning and transformation |
| RustFS | S3-compatible object storage |
| PostgreSQL 17 | Target database |
| Apache Airflow 3.1.5 | Workflow orchestration |
| GitDagBundle | Git-based DAG synchronization |
| SSHOperator | Remote application execution |
| GitHub Actions | CI/CD automation |
| Pytest | Automated unit testing |
| Codex | Automated code review |

## 4. Project Structure

```text
week14-dataops/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── cd.yml
├── apps/
│   ├── clean_transactions.py
│   └── etl_transactions.py
├── dags/
│   └── dataops_transactions_dag.py
├── docker/
│   ├── airflow/
│   │   └── Dockerfile
│   └── spark_client/
│       ├── Dockerfile
│       └── entrypoint.sh
├── scripts/
│   └── analyze_dataset.py
├── tests/
│   └── test_clean_transactions.py
├── screenshots/
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## 5. Data Source and Target

### Source

Dataset: dirty_store_transactions.csv

Original dataset:

https://raw.githubusercontent.com/erkansirin78/datasets/refs/heads/master/dirty_store_transactions.csv

| Property | Value |
|---|---|
| Storage | RustFS |
| Bucket | dataops-bronze |
| Object key | raw/dirty_store_transactions.csv |
| Format | CSV |
| Raw records | 37,853 |

### Target

| Property | Value |
|---|---|
| Database | PostgreSQL |
| Database name | traindb |
| Schema | public |
| Table | clean_data_transactions |
| Load strategy | Full load |

## 6. Prerequisites

- Docker and Docker Compose
- Git
- Bash-compatible Linux environment
- Existing RustFS and PostgreSQL services
- External Docker network: 00_spark_compose_vbo
- GitHub repository access
- Docker Hub credentials for authenticated CI image pulls

## 7. Installation and Setup

### 7.1 Clone the repository

```bash
git clone https://github.com/akca99/week14-dataops.git
cd week14-dataops
```

The main branch is the deployment branch.
During development, use the dev branch.

### 7.2 Configure environment variables

```bash
cp .env.example .env
```

Update the environment file with valid RustFS and PostgreSQL
credentials, Airflow metadata database credentials and a JWT secret.

Generate a JWT secret using:

```bash
openssl rand -hex 32
```

Set AIRFLOW_UID to the current Linux user ID:

```bash
id -u
```

Do not commit the .env file.

### 7.3 Prepare the dataset

```bash
mkdir -p data

curl -fL \
  https://raw.githubusercontent.com/erkansirin78/datasets/refs/heads/master/dirty_store_transactions.csv \
  -o data/dirty_store_transactions.csv
```

Create the dataops-bronze bucket in RustFS and upload the dataset
using the following object key:

```text
raw/dirty_store_transactions.csv
```

Create the traindb database in the existing PostgreSQL service
if it does not already exist.

### 7.4 Generate SSH credentials

```bash
mkdir -p secrets
chmod 700 secrets

ssh-keygen -t ed25519 \
  -f secrets/airflow_ssh_key \
  -N "" \
  -C "airflow-spark-client"
```

The private key is mounted into Airflow.
The public key is installed in the Spark Client container.

### 7.5 Start Spark Client and metadata database

Ensure that SPARK_CLIENT_SSH_HOST_KEY has a temporary non-empty
placeholder in .env before starting these services.

```bash
docker compose build
docker compose up -d spark_client airflow-db
```

Retrieve the SSH host public key directly from the trusted
local container:

```bash
docker compose exec spark_client \
  cat /etc/ssh/ssh_host_ed25519_key.pub
```

Replace SPARK_CLIENT_SSH_HOST_KEY in .env with the key type
and public key value, excluding the trailing comment.

Strict SSH host key verification remains enabled.

### 7.6 Initialize Airflow

```bash
mkdir -p logs config plugins

docker compose run --rm \
  --user root \
  --entrypoint bash \
  airflow-init \
  -c "chown -R $(id -u):0 /opt/airflow/dag_bundles"

docker compose up airflow-init
```

Start Airflow services:

```bash
docker compose up -d \
  airflow-apiserver \
  airflow-scheduler \
  airflow-dag-processor \
  airflow-triggerer
```

Check container status:

```bash
docker compose ps
```

Airflow UI:

http://localhost:8080

The SSH connection is automatically configured using
AIRFLOW_CONN_SPARK_CLIENT_SSH.

No manual SSH connection creation is required.

## 8. Data Cleaning

The Pandas transformation application performs:

- Column name normalization.
- Removal of leading and trailing whitespace.
- Store location normalization.
- Store and product identifier normalization.
- Product category normalization.
- Currency and numeric value conversion.
- Date conversion.
- Missing value handling.
- Invalid price filtering.
- Price and discount consistency validation.
- Duplicate record removal.

Exact duplicate records are treated as redundant records because
the source dataset does not provide a unique transaction identifier.

The application validates the cleaned dataset before loading it
into PostgreSQL.

## 9. ETL Pipeline

### Extract

The application reads the CSV object directly from RustFS using
the S3-compatible API.

### Transform

Pandas applies the data cleaning and validation rules.

### Load

SQLAlchemy loads the cleaned records into PostgreSQL.

The full-load operation uses a database transaction containing
table truncation, data insertion and row count validation.

Repeated execution is designed to produce the same final dataset
when the source data is unchanged.

## 10. Airflow Orchestration

DAG ID:

```text
dataops_transactions_pipeline
```

Task ID:

```text
run_etl_on_spark_client
```

Airflow uses SSHOperator to execute the ETL application inside
the Spark Client container.

GitDagBundle retrieves DAG definitions from the main branch.

The remote application is retrieved from GitHub and checked out
using the deployment commit SHA.

No manual copying of DAG or application files into running
containers is required for the deployment workflow.

## 11. Continuous Integration

The CI workflow runs on:

- Push events targeting dev.
- Pull requests targeting main.

CI includes:

- Spark Client image build.
- Pandas unit tests.
- Airflow image build.
- DAG import validation.
- SSHOperator configuration validation.

GitHub Actions repository secrets:

- DOCKERHUB_USERNAME
- DOCKERHUB_TOKEN

### CI Results

| Validation | Result |
|---|---|
| Pandas unit tests | 7/7 passed |
| DAG validation | Passed |
| Latest PR and push checks | 4/4 passed |

## 12. Continuous Deployment

The CD workflow is configured to run automatically when
changes are pushed or merged into main.

Deployment workflow:

1. Check the Airflow container.
2. Wait for GitDagBundle synchronization.
3. Verify the expected Git commit SHA.
4. Trigger the Airflow DAG.
5. Pass the deployment commit SHA.
6. Monitor the DAG run.
7. Validate the final execution status.

A self-hosted GitHub Actions runner provides access to the
local Docker and Airflow environment.

Runner labels:

```text
self-hosted, linux, x64, week14-dataops
```

The runner must be registered and available for deployment.

End-to-end automated CD execution is pending final validation.

## 13. Code Review

An automated Codex review identified a missing SSH connection
configuration for fresh deployments.

The issue was addressed by:

- Defining AIRFLOW_CONN_SPARK_CLIENT_SSH in Docker Compose.
- Configuring the SSH host key through environment variables.
- Preserving strict host key verification.
- Updating .env.example.
- Testing remote SSH authentication and Python execution.

The SSH connection test and subsequent CI checks passed.

Formal pull request approval is pending.

## 14. Data Quality Results

The following results were obtained during development ETL tests.

| Metric | Result |
|---|---:|
| Raw records | 37,853 |
| Clean records | 5,941 |
| Removed duplicates | 31,912 |
| Remaining duplicates | 0 |
| Missing values | 0 |
| Normalized store locations | 5 |

### Store Location Distribution

| Location | Records |
|---|---:|
| Washington | 1,434 |
| Miami | 1,209 |
| New York | 1,152 |
| Denver | 1,091 |
| Houston | 1,055 |
| Total | 5,941 |

### PostgreSQL Validation

```sql
SELECT COUNT(*)
FROM public.clean_data_transactions;
```

Expected result for the current dataset:

```text
5941
```

Repeated development ETL execution returned the same row count
without introducing duplicate records.

## 15. Security

- Environment credentials are excluded from Git.
- SSH private keys are excluded from Git.
- SSH public key authentication is enabled.
- SSH password authentication is disabled.
- SSH host key verification is enabled.
- GitHub Actions secrets protect Docker Hub credentials.
- Airflow is exposed through a localhost-bound port.

SSH host keys must be revalidated if the Spark Client host
identity changes.

A self-hosted runner connected to a public repository introduces
security risks. An isolated runner environment and controlled
workflow execution are recommended.

## 16. Screenshots

### RustFS Dataset Upload

![RustFS Dataset Upload](screenshots/01_rustfs_dataset.png)

### PostgreSQL Validation

![PostgreSQL Validation](screenshots/03_postgresql_validation.png)

### ETL Idempotency Test

![ETL Idempotency Test](screenshots/04_idempotency_test.png)

### Airflow Service Health

![Airflow Service Health](screenshots/06_airflow_ui.png)

### SSH Connection Test Code

![SSH Connection Test Code](screenshots/07_airflow_ssh_connection.png)

### Pandas Unit Tests

![Pandas Unit Tests](screenshots/08_unit_tests.png)

### Initial CI Success

![Initial CI Success](screenshots/09_github_ci_success.png)

### Self-hosted Runner Registration

![Self-hosted Runner Registration](screenshots/10_github_runner_registration.png)

### CI After Docker Hub Authentication Fix

![CI After Docker Hub Authentication Fix](screenshots/11_final_ci_success.png)

### Codex Code Review

![Codex Code Review](screenshots/12_codex_review.png)

### Code Review Fix Response

![Code Review Fix Response](screenshots/14_review_fix_ci_success.png)

## 17. Project Status

| Milestone | Status |
|---|---|
| Dataset ingestion | Completed |
| Data cleaning | Completed |
| PostgreSQL full load development test | Completed |
| Idempotency validation | Completed |
| SSH connectivity | Completed |
| Automated unit tests | Completed |
| CI pipeline | Passed |
| GitDagBundle configuration | Configured |
| Automated code review | Completed |
| SSH review fix | Tested |
| Fresh installation validation | Pending |
| Formal PR approval | Pending |
| Main branch merge | Pending |
| End-to-end CD validation | Pending |
| Final Airflow execution | Pending |

## 18. Conclusion

This project demonstrates the integration of data engineering
and DataOps practices through automated testing, Git-based
deployment, workflow orchestration and data quality validation.

The final deployment results will be documented after the
pull request and automated CD process are completed.

## Private GitHub Repository Authentication

For private repository access, create a fine-grained GitHub
Personal Access Token with the following permissions:

- Repository access: week14-dataops
- Contents: Read-only
- Metadata: Read-only

Store the token locally in `secrets/github/github_token`.

The token is excluded from Git through `.gitignore`.

Git authentication is handled through `GIT_ASKPASS`
for both Airflow GitDagBundle and the Spark Client.

No GitHub credentials are hardcoded in the application
or committed to the repository.

## Final Deployment Results

The DataOps pipeline was automatically triggered after
merging Pull Request #1 from dev into main.

The first deployment attempt failed due to a PostgreSQL
password mismatch. The local environment configuration
was corrected without changing the application code.

The second GitHub Actions CD attempt completed successfully.

### Pipeline Results

| Metric | Result |
|---|---:|
| Source records | 37853 |
| Duplicate records removed | 31912 |
| Missing or invalid records removed | 0 |
| Cleaned records | 5941 |
| PostgreSQL loaded records | 5941 |
| Remaining duplicate records | 0 |
| GitHub CI | SUCCESS |
| GitHub CD | SUCCESS |
| Airflow DAG | SUCCESS |
| SSHOperator | SUCCESS |
| Full Load | SUCCESS |

### Deployment Evidence

#### GitHub Actions CD

![GitHub CD Success](screenshots/15_github_cd_success.png)

#### PostgreSQL Final Validation

![PostgreSQL Validation](screenshots/16_final_postgresql_validation.png)

#### Airflow DAG Success

![Airflow DAG Success](screenshots/17_airflow_dag_success.png)

#### Airflow ETL Logs

![Airflow ETL Logs](screenshots/18_airflow_etl_logs.png)

### Review and Deployment Notes

- Automated code review was performed using Codex.
- Independent human reviewer approval was not obtained.
- DAG files were synchronized using GitDagBundle.
- Application code was retrieved automatically from GitHub.
- No manual code transfer was required for deployment.
- Private repository authentication requires a valid
  read-only GitHub token.
- The self-hosted runner requires access to the local
  Docker environment.

### Final Conclusion

The project successfully demonstrates an end-to-end
DataOps workflow integrating GitHub, GitHub Actions,
Apache Airflow, RustFS, Pandas and PostgreSQL.

The final PostgreSQL table contains 5941 unique records
with zero duplicate rows.


## Public Repository and Security

GitHub authentication is optional for public repositories.

Create the local authentication directory before starting Docker Compose:

    mkdir -p secrets/github
    chmod 700 secrets/github

For public repositories, leave this directory empty.
For private repositories, store a read-only GitHub token in
`secrets/github/github_token` with permission mode 600.

### Self-hosted Runner Security

The automatic CI/CD pipeline was successfully demonstrated before
the self-hosted runner was stopped and deregistered.

The runner was removed for security reasons before public submission.
Future automatic deployments require a properly configured trusted runner.

### Authentication Validation

- Spark Client private repository access: PASS
- Airflow private repository access: PASS
- Airflow-to-Spark SSH connection: PASS
- Spark Client startup without a GitHub token: PASS

Anonymous GitHub access and end-to-end deployment with the updated
public repository configuration have not yet been validated.
