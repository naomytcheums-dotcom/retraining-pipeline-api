"""In-memory model version registry with a gated promotion workflow and
manual rollback. A candidate only reaches production if it beats the
current production version on the configured metric — and if a
promoted version later turns out to be a mistake, rollback restores a
specific earlier version without needing to retrain."""
from datetime import datetime, timezone

_versions: list[dict] = []
_production_version: int | None = None


class RegistryError(Exception):
    pass


def register_version(metrics: dict, epoch_params: dict, artifacts: dict) -> dict:
    version_id = len(_versions) + 1
    entry = {
        "version": version_id,
        "metrics": metrics,
        "epoch_params": epoch_params,
        "artifacts": artifacts,
        "registered_at": datetime.now(timezone.utc).isoformat(),
    }
    _versions.append(entry)
    return entry


def get_production() -> dict | None:
    if _production_version is None:
        return None
    return _versions[_production_version - 1]


def get_history() -> list[dict]:
    return [{k: v for k, v in entry.items() if k != "artifacts"} for entry in _versions]


def evaluate_gate(candidate_version: int, primary_metric: str) -> dict:
    global _production_version
    candidate = _versions[candidate_version - 1]
    current = get_production()

    if current is None:
        _production_version = candidate_version
        return {
            "promoted": True,
            "reason": "No existing production version — promoted directly.",
            "new_production_version": candidate_version,
            "previous_production_version": None,
        }

    candidate_score = candidate["metrics"][primary_metric]
    current_score = current["metrics"][primary_metric]

    if candidate_score < current_score:
        return {
            "promoted": False,
            "reason": (
                f"Deployment gate failed: candidate {primary_metric}={candidate_score} does not beat "
                f"current production {primary_metric}={current_score} (v{current['version']})."
            ),
            "new_production_version": None,
            "previous_production_version": current["version"],
        }

    previous = current["version"]
    _production_version = candidate_version
    return {
        "promoted": True,
        "reason": (
            f"Deployment gate passed: candidate {primary_metric}={candidate_score} beats current "
            f"production {primary_metric}={current_score} (v{previous})."
        ),
        "new_production_version": candidate_version,
        "previous_production_version": previous,
    }


def rollback(target_version: int) -> dict:
    global _production_version
    if target_version < 1 or target_version > len(_versions):
        raise RegistryError(f"Version {target_version} does not exist.")
    previous = _production_version
    _production_version = target_version
    return {
        "rolled_back": True,
        "new_production_version": target_version,
        "previous_production_version": previous,
    }
