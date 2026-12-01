import json
import math
import os
import shutil
import tempfile
from pathlib import Path


def meets_threshold(metrics, max_mape=5.0):
    """Determine whether candidate metrics satisfy acceptance criteria."""
    try:
        mae = float(metrics["mae"])
        rmse = float(metrics["rmse"])
        mape = float(metrics["mape"])

        values = (mae, rmse, mape)

        return (
            all(math.isfinite(value) for value in values)
            and all(value >= 0 for value in values)
            and math.isfinite(max_mape)
            and 0 < max_mape
            and mape <= max_mape
            and metrics["test_days"] == 7
            and bool(metrics["model_version"])
        )

    except (KeyError, TypeError, ValueError):
        return False


def atomic_copy(source, destination):
    """Publish a file using an atomic replacement."""
    source = Path(source)
    destination = Path(destination)

    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            dir=destination.parent,
            prefix=f".{destination.name}.",
            delete=False,
        ) as temporary_file:

            temporary_path = Path(temporary_file.name)

            with source.open("rb") as source_file:
                shutil.copyfileobj(source_file, temporary_file)

            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        temporary_path.chmod(0o644)
        os.replace(temporary_path, destination)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def register_model(candidate_dir, production_dir, max_mape=5.0):
    """Promote an accepted candidate into production storage."""
    candidate_dir = Path(candidate_dir)
    production_dir = Path(production_dir)

    candidate_model = candidate_dir / "model.pkl"
    candidate_metrics = candidate_dir / "metrics.json"

    if not candidate_model.is_file():
        raise FileNotFoundError("Candidate model artifact is missing.")

    if not candidate_metrics.is_file():
        raise FileNotFoundError("Candidate metrics file is missing.")

    with candidate_metrics.open() as file:
        metrics = json.load(file)

    print(f"Candidate model version: {metrics.get('model_version')}")
    print(f"Candidate MAE: {metrics.get('mae')}")
    print(f"Candidate RMSE: {metrics.get('rmse')}")
    print(f"Candidate MAPE: {metrics.get('mape')}%")
    print(f"Maximum permitted MAPE: {max_mape}%")

    if not meets_threshold(metrics, max_mape):
        print("MODEL REJECTED: Acceptance criteria not satisfied.")
        print("Existing production model preserved.")
        return False

    production_dir.mkdir(parents=True, exist_ok=True)

    atomic_copy(
        candidate_model,
        production_dir / "model.pkl",
    )

    atomic_copy(
        candidate_metrics,
        production_dir / "metrics.json",
    )

    print("MODEL REGISTERED SUCCESSFULLY")
    print(f"Production model version: {metrics['model_version']}")

    return True
