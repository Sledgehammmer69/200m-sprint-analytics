from datetime import datetime

from airflow.sdk import dag, task


@dag(
    dag_id="first_practice_dag",
    schedule=None,
    start_date=datetime(2026, 12, 17),
    catchup=False,
    tags=["learning"],
)
def first_practice_dag():

    @task
    def start_task():
        print("Starting my first Airflow pipeline!")

    @task
    def process_task():
        print("Processing sprint training data...")

    @task
    def finish_task():
        print("Pipeline completed successfully!")

    start = start_task()
    process = process_task()
    finish = finish_task()

    start >> process >> finish


first_practice_dag()