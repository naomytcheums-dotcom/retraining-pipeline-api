from pydantic import BaseModel


class StageResult(BaseModel):
    name: str
    status: str
    duration_ms: float
    error: str | None = None


class PipelineRun(BaseModel):
    run_id: int
    epoch: int
    triggered_at: str
    candidate_version: int | None = None
    metrics: dict[str, float] | None = None
    epoch_params: dict | None = None
    stages: list[StageResult]
    outcome: str
    gate_reason: str | None = None


class VersionSummary(BaseModel):
    version: int
    metrics: dict[str, float]
    epoch_params: dict
    registered_at: str


class RollbackRequest(BaseModel):
    target_version: int


class RollbackResponse(BaseModel):
    rolled_back: bool
    new_production_version: int
    previous_production_version: int | None
