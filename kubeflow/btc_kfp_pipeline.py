import os
from pathlib import Path

from kfp import compiler, dsl


IMAGE = os.getenv(
    "BTC_PIPELINE_IMAGE",
    "talharao826/btc-forecast:latest",
)


@dsl.container_component
def fetch_btc_data(
    raw_dataset: dsl.Output[dsl.Dataset],
):
    """Download historical BTC-USD data."""

    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-c"],
        args=[
            """
import os
import shutil
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as directory:
    data_dir = Path(directory) / "data"

    os.environ["DATA_DIR"] = str(data_dir)

    from src.etl_fetch import fetch_data

    fetch_data()

    source = data_dir / "raw" / "btc_usd.csv"
    destination = Path(sys.argv[1])

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copyfile(source, destination)

    print("Raw dataset artifact:", destination)
""",
            raw_dataset.path,
        ],
    )


@dsl.container_component
def preprocess_btc_data(
    raw_dataset: dsl.Input[dsl.Dataset],
    processed_dataset: dsl.Output[dsl.Dataset],
):
    """Clean historical data and calculate technical indicators."""

    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-c"],
        args=[
            """
import os
import shutil
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as directory:
    data_dir = Path(directory) / "data"

    raw_dir = data_dir / "raw"

    raw_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copyfile(
        sys.argv[1],
        raw_dir / "btc_usd.csv",
    )

    os.environ["DATA_DIR"] = str(data_dir)

    from src.preprocess import preprocess_data

    preprocess_data()

    source = (
        data_dir
        / "processed"
        / "btc_processed.csv"
    )

    destination = Path(sys.argv[2])

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copyfile(source, destination)

    print("Processed dataset artifact:", destination)
""",
            raw_dataset.path,
            processed_dataset.path,
        ],
    )


@dsl.container_component
def train_btc_model(
    processed_dataset: dsl.Input[dsl.Dataset],
    trained_model: dsl.Output[dsl.Model],
    evaluation_metrics: dsl.Output[dsl.Artifact],
):
    """Train and evaluate the seven-day ARIMA model."""

    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-c"],
        args=[
            """
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)

    data_dir = root / "data"
    model_dir = root / "models"

    processed_dir = data_dir / "processed"

    processed_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    model_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copyfile(
        sys.argv[1],
        processed_dir / "btc_processed.csv",
    )

    os.environ["DATA_DIR"] = str(data_dir)
    os.environ["MODEL_DIR"] = str(model_dir)

    from src.train_forecast import train_model

    train_model()

    model_output = Path(sys.argv[2])
    metrics_output = Path(sys.argv[3])

    model_output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    metrics_output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copyfile(
        model_dir / "model.pkl",
        model_output,
    )

    shutil.copyfile(
        model_dir / "metrics.json",
        metrics_output,
    )

    metrics = json.loads(
        metrics_output.read_text()
    )

    print("Model evaluation metrics:")
    print(json.dumps(metrics, indent=4))

    print("Trained model artifact:", model_output)
    print("Evaluation metrics artifact:", metrics_output)
""",
            processed_dataset.path,
            trained_model.path,
            evaluation_metrics.path,
        ],
    )


@dsl.pipeline(
    name="btc-forecasting-pipeline",
    description=(
        "Bitcoin data ingestion, feature engineering, "
        "ARIMA model training and evaluation."
    ),
)
def btc_forecasting_pipeline():
    """Define the complete Bitcoin forecasting pipeline."""

    fetch_task = fetch_btc_data()

    preprocess_task = preprocess_btc_data(
        raw_dataset=fetch_task.outputs["raw_dataset"],
    )

    train_task = train_btc_model(
        processed_dataset=preprocess_task.outputs[
            "processed_dataset"
        ],
    )

    fetch_task.set_caching_options(False)
    preprocess_task.set_caching_options(False)
    train_task.set_caching_options(False)


if __name__ == "__main__":

    output_path = Path(__file__).with_suffix(".yaml")

    compiler.Compiler().compile(
        pipeline_func=btc_forecasting_pipeline,
        package_path=str(output_path),
    )

    print("Kubeflow pipeline compiled successfully.")
    print(f"Pipeline specification: {output_path}")
    print(f"Container image: {IMAGE}")
