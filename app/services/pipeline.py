"""Orchestrates one retraining pipeline run as a sequence of named,
independently-timed stages — the same shape a CI/CD tool gives a build:
fetch data, train, evaluate, compare against production, decide.
Every stage's duration is a real wall-clock measurement around real
work (data generation, scikit-learn training, gate comparison), and
every run is recorded so pipeline history can be inspected later,
exactly like a build history page.
"""
import time
from datetime import datetime, timezone

from app.config import settings
from app.services import registry
from app.services.data import EPOCHS, get_epoch_batch
from app.services.trainer import train_candidate

_runs: list[dict] = []
_next_epoch = 0


class PipelineError(Exception):
    pass


def _run_stage(name: str, fn):
    start = time.perf_counter()
    try:
        result = fn()
        status = "success"
        error = None
    except Exception as exc:  # noqa: BLE001
        result = None
        status = "failed"
        error = str(exc)
    duration_ms = round((time.perf_counter() - start) * 1000, 3)
    return {"name": name, "status": status, "duration_ms": duration_ms, "error": error}, result


def trigger_run() -> dict:
    global _next_epoch

    if _next_epoch >= len(EPOCHS):
        raise PipelineError(
            f"All {len(EPOCHS)} simulated data epochs have been consumed — no more incoming data to retrain on."
        )

    run_id = len(_runs) + 1
    epoch_index = _next_epoch
    stages = []

    fetch_stage, batch = _run_stage("fetch_data", lambda: get_epoch_batch(epoch_index))
    stages.append(fetch_stage)
    if fetch_stage["status"] == "failed":
        run = {"run_id": run_id, "epoch": epoch_index, "triggered_at": datetime.now(timezone.utc).isoformat(), "stages": stages, "outcome": "error"}
        _runs.append(run)
        _next_epoch += 1
        return run

    X, y, epoch_params = batch

    train_stage, trained = _run_stage("train", lambda: train_candidate(X, y))
    stages.append(train_stage)
    if train_stage["status"] == "failed":
        run = {"run_id": run_id, "epoch": epoch_index, "triggered_at": datetime.now(timezone.utc).isoformat(), "stages": stages, "outcome": "error"}
        _runs.append(run)
        _next_epoch += 1
        return run

    metrics = trained["metrics"]

    register_stage, registered = _run_stage(
        "register_candidate",
        lambda: registry.register_version(
            metrics, epoch_params, {"model": trained["model"], "scaler": trained["scaler"]}
        ),
    )
    stages.append(register_stage)

    gate_stage, gate_result = _run_stage(
        "evaluate_gate",
        lambda: registry.evaluate_gate(registered["version"], settings.primary_metric),
    )
    stages.append(gate_stage)

    run = {
        "run_id": run_id,
        "epoch": epoch_index,
        "triggered_at": datetime.now(timezone.utc).isoformat(),
        "candidate_version": registered["version"],
        "metrics": metrics,
        "epoch_params": epoch_params,
        "stages": stages,
        "outcome": "promoted" if gate_result["promoted"] else "rejected",
        "gate_reason": gate_result["reason"],
    }
    _runs.append(run)
    _next_epoch += 1
    return run


def get_runs() -> list[dict]:
    return _runs


def get_run(run_id: int) -> dict | None:
    for run in _runs:
        if run["run_id"] == run_id:
            return run
    return None


def remaining_epochs() -> int:
    return len(EPOCHS) - _next_epoch
