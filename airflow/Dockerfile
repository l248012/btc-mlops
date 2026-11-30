FROM apache/airflow:slim-2.10.5-python3.10

USER airflow

COPY airflow/requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir \
    "apache-airflow==2.10.5" \
    -r /tmp/requirements.txt \
    && pip check

ENV PYTHONPATH=/opt/airflow/project \
    DATA_DIR=/opt/airflow/project/data \
    MODEL_DIR=/opt/airflow/project/models \
    PYTHONUNBUFFERED=1 \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1