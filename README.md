# 🏃 200m Sprint Analytics

An end-to-end data engineering project that tracks 200m sprint training sessions and analyses training progression using Python, Apache Airflow, Snowflake, dbt, and Streamlit.

The project uses an Excel workbook as its data source. When the workbook is updated, a file watcher detects the change and triggers an automated pipeline that validates, ingests, transforms, and loads the training data into Snowflake. A Streamlit dashboard then presents training statistics and progression.

## Architecture

```mermaid
flowchart TD
    A[Excel Workbook] --> B[Excel File Watcher]
    B -->|Detects stable file change| C[Apache Airflow DAG]
    C --> D[Python Ingestion]
    D -->|Validate and clean| E[Processed CSV Files]
    E --> F[Snowflake Loader]
    F -->|Upsert using MERGE| G[Snowflake RAW]
    G --> H[dbt Staging Models]
    H --> I[dbt Mart Model]
    I --> J[Snowflake ANALYTICS]
    J --> K[Streamlit Dashboard]
    C --> L[dbt Tests]
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data ingestion and validation |
| Pandas | Excel processing and data cleaning |
| OpenPyXL | Reading Excel workbooks |
| Apache Airflow 3.1.5 | Pipeline orchestration |
| Docker Compose | Running Airflow services |
| PostgreSQL 16 | Airflow metadata database |
| Snowflake | Cloud data warehouse |
| Snowflake Connector | Loading data into Snowflake |
| dbt | Data transformation and testing |
| Streamlit | Interactive analytics dashboard |

## Project Structure

```text
200m-sprint-analytics/
│
├── airflow/
│   ├── dags/
│   │   └── sprint_analytics_pipeline.py
│   ├── config/
│   │   └── dbt/
│   ├── Dockerfile
│   └── docker-compose.yml
│
├── dashboard/
│   ├── app.py
│   └── snowflake_connection.py
│
├── ingestion/
│   ├── read_excel.py
│   └── snowflake_loader.py
│
├── sprint_analytics/
│   ├── models/
│   │   ├── staging/
│   │   │   └── sprint/
│   │   │       ├── sources.yml
│   │   │       ├── schema.yml
│   │   │       ├── stg_sprint__sessions.sql
│   │   │       └── stg_sprint__attempts.sql
│   │   │
│   │   └── marts/
│   │       ├── fct_sprint_session_summary.sql
│   │       └── schema.yml
│   │
│   ├── tests/
│   │   └── assert_positive_steps.sql
│   └── dbt_project.yml
│
├── data/
│   └── 200m_training_records.xlsx
│
├── watch_excel.py
├── start_project.sh
├── stop_project.sh
└── requirements.txt
```

*Note: The personal Excel workbook and generated/processed data files are kept locally and are not included in the Git repository.*

## Data Model

The source Excel workbook contains two worksheets.

### 1. Sessions

Stores information about each training session.

| Column | Description |
|---|---|
| `session_id` | Unique training session identifier |
| `training_date` | Date of training |
| `event` | Training event |
| `status` | Training status: `normal` or `slightly injured` |

### 2. Attempts

Stores individual attempts within each session.

| Column | Description |
|---|---|
| `attempt_id` | Unique attempt identifier |
| `session_id` | Associated training session |
| `set_number` | Attempt sequence within the session |
| `steps_to_complete` | Number of steps recorded to complete 200m |

Each session can contain multiple attempts.

## Data Pipeline

### 1. Excel Monitoring

`watch_excel.py` continuously monitors the Excel workbook.

- Detects workbook changes using file modification time and file size.
- Waits for the file to remain stable before triggering the pipeline.
- Triggers the Airflow DAG through Docker Compose.
- Maintains watcher state in a local JSON file.
- Retries when triggering the DAG fails.

The Airflow DAG uses `schedule=None`. Pipeline execution is initiated by the Excel watcher rather than a time-based Airflow schedule.

### 2. Data Ingestion and Validation

`ingestion/read_excel.py` uses Pandas to read the `Sessions` and `Attempts` worksheets.

The ingestion process performs data quality checks for:

- Missing values.
- Duplicate rows.
- Duplicate session and attempt IDs.
- Invalid session statuses.
- Non-positive or invalid step counts.
- Invalid session references in the Attempts worksheet.
- Required columns.

Session statuses are standardised by trimming whitespace and converting values to lowercase.

A final data quality gate stops the pipeline if validation errors are detected.

Validated data is exported into:

```text
data/processed/
├── sessions_clean.csv
└── attempts_clean.csv
```

### 3. Snowflake Loading

`ingestion/snowflake_loader.py` loads the processed CSV files into Snowflake.

Target tables:

```text
SPRINT_DB.RAW.SESSIONS_RAW
SPRINT_DB.RAW.ATTEMPTS_RAW
```

The loading process:

1. Reads the processed CSV files.
2. Converts column names to uppercase.
3. Creates temporary staging tables.
4. Loads data using Snowflake's `write_pandas`.
5. Uses SQL `MERGE` statements to update existing records or insert new records.

The merge keys are `SESSION_ID` and `ATTEMPT_ID`, helping prevent duplicate records when existing data is reprocessed.

### 4. dbt Transformations

dbt transforms the raw Snowflake tables into staging models and an analytical mart.

**Staging models**

- `stg_sprint__sessions`
- `stg_sprint__attempts`

These models standardise column names and clean session status values.

**Mart model**

`fct_sprint_session_summary`

The mart aggregates attempt-level data into session-level metrics, including:

- Total attempts.
- Average steps.
- Lowest steps.
- Highest steps.
- First attempt steps.
- Last attempt steps.
- Difference between final and first attempt steps.

The resulting analytical model is stored in:

```text
SPRINT_DB.ANALYTICS.FCT_SPRINT_SESSION_SUMMARY
```

Airflow executes `dbt run` followed by `dbt test` as part of the pipeline.

### 5. Streamlit Dashboard

The Streamlit application reads transformed data directly from Snowflake.

Dashboard features include:

- Total training sessions.
- Total attempts.
- Average steps.
- Latest training session.
- Training status filter.
- Training date range filter.
- Attempt progression line chart.
- Manual data refresh.

The dashboard queries:

```text
SPRINT_DB.ANALYTICS.FCT_SPRINT_SESSION_SUMMARY
SPRINT_DB.ANALYTICS.STG_SPRINT__ATTEMPTS
```

Data is cached for 300 seconds, with a manual refresh option.

## Running the Project

### Prerequisites

Before running the project, ensure you have:

- Docker and Docker Compose.
- Python installed.
- Required Python packages.
- A configured Snowflake account and warehouse.
- Snowflake RSA key-pair authentication configured.
- Required environment variables and Airflow/dbt configuration files.
- The Excel workbook prepared locally.

The required credentials and private key must be configured locally. They are intentionally excluded from this repository.

### 1. Clone the repository

```bash
git clone https://github.com/Sledgehammmer69/200m-sprint-analytics.git

cd 200m-sprint-analytics
```

### 2. Prepare the Excel workbook

Place your workbook at:

```text
data/200m_training_records.xlsx
```

The workbook must contain the `Sessions` and `Attempts` worksheets with the required columns documented above.

### 3. Start the project

```bash
chmod +x start_project.sh stop_project.sh

./start_project.sh
```

The startup script starts the Airflow Docker services, starts the Excel watcher service, and launches the Streamlit dashboard.

### 4. Access the applications

| Application | URL |
|---|---|
| Streamlit Dashboard | http://localhost:8501 |
| Airflow Web Interface | http://localhost:8080 |

### 5. Trigger the pipeline

Update and save the Excel workbook.

The watcher detects the stable file change and triggers the `sprint_analytics_pipeline` DAG in Airflow.

The pipeline then executes:

```text
ingest_excel
      ↓
load_snowflake
      ↓
dbt_run
      ↓
dbt_test
```

### 6. Stop the project

```bash
./stop_project.sh
```

This stops the Streamlit process, Excel watcher service, and Airflow Docker services.

## Future Improvements

- Add more sprint performance metrics.
- Introduce historical performance analysis.
- Expand the dashboard with additional visualisations.
- Improve automated data quality monitoring.
- Explore additional orchestration and deployment options.

## Author

**200m Sprint Analytics**

Built as a personal data engineering project to explore automated data ingestion, data quality validation, cloud data warehousing, transformation workflows, and analytics dashboard development.