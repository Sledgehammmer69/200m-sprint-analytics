from datetime import datetime

from airflow.sdk import dag, task


@dag(
    dag_id="airflow_smoke_test",
    schedule=None,
    start_date=datetime(2026, 12, 17),
    catchup=False,
    tags=["smoke-test"],
)
def airflow_smoke_test():

    @task
    def test_task():
        print("Airflow task execution is working!")

    test_task()


airflow_smoke_test()
