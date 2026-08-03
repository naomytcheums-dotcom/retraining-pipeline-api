from fastapi import APIRouter, Depends, HTTPException

from app.auth import require_api_key
from app.schemas import PipelineRun, RollbackRequest, RollbackResponse, VersionSummary
from app.services import pipeline, registry

router = APIRouter(prefix="/api", tags=["pipeline"])


@router.post("/pipeline/trigger", response_model=PipelineRun, dependencies=[Depends(require_api_key)])
def trigger_pipeline() -> PipelineRun:
    try:
        run = pipeline.trigger_run()
    except pipeline.PipelineError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return PipelineRun(**run)


@router.get("/pipeline/runs", response_model=list[PipelineRun])
def list_runs() -> list[PipelineRun]:
    return [PipelineRun(**run) for run in pipeline.get_runs()]


@router.get("/pipeline/runs/{run_id}", response_model=PipelineRun)
def get_run(run_id: int) -> PipelineRun:
    run = pipeline.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found.")
    return PipelineRun(**run)


@router.get("/registry/production", response_model=VersionSummary)
def get_production() -> VersionSummary:
    production = registry.get_production()
    if production is None:
        raise HTTPException(status_code=404, detail="No production version yet — trigger a pipeline run first.")
    return VersionSummary(**{k: v for k, v in production.items() if k != "artifacts"})


@router.get("/registry/versions", response_model=list[VersionSummary])
def get_versions() -> list[VersionSummary]:
    return [VersionSummary(**entry) for entry in registry.get_history()]


@router.post("/registry/rollback", response_model=RollbackResponse, dependencies=[Depends(require_api_key)])
def rollback(payload: RollbackRequest) -> RollbackResponse:
    try:
        result = registry.rollback(payload.target_version)
    except registry.RegistryError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return RollbackResponse(**result)


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}
