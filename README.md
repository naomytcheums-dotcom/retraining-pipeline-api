# Retraining Pipeline API

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat&logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)

A **CI/CD-style automated retraining pipeline**: each trigger fetches a new batch of data, actually trains a fresh scikit-learn model, evaluates it against a fixed validation set, and only promotes it to production if it genuinely beats the current version — with full per-stage timing and a manual rollback path.

## Why a fixed validation set

A pipeline that evaluates every new candidate against a *different* holdout set can't tell "the new model is better" apart from "this batch happened to be easier to score on." Every candidate here is judged against the exact same 2,000-sample validation set, generated once and never touched again — the only way a retraining gate's comparisons stay meaningful across runs.

## Honest gate behaviour, not a rigged demo

Six simulated data epochs are fed through the pipeline one trigger at a time, each with a different label-noise level (some batches are cleaner than others — real incoming data isn't uniformly good). Measured result, real scikit-learn training every time:

| Run | Epoch noise (flip_y) | F1 (candidate) | Outcome |
|---|---|---|---|
| 1 | 0.25 | 0.549 | Promoted (no existing production) |
| 2 | 0.10 | 0.660 | Promoted (beats v1) |
| 3 | 0.30 | 0.607 | **Rejected** (below v2's 0.660) |
| 4 | 0.08 | 0.707 | Promoted (beats v2) |
| 5 | 0.35 | 0.251 | **Rejected** (below v4's 0.707) |
| 6 | 0.05 | 0.622 | **Rejected** (below v4's 0.707) |

3 of 6 retraining attempts passed the gate. Production stays on v4 — the pipeline correctly refused to deploy three worse candidates, including the noisiest batch (run 5) and, notably, run 6 despite it having the lowest injected label noise of all six: real training runs don't always rank the way you'd guess from the input parameters alone, which is exactly why the gate compares actual measured metrics rather than trusting the data's supposed quality.

## Endpoints

### `POST /api/pipeline/trigger`

Runs one full pipeline cycle (fetch → train → register → gate) against the next simulated data epoch. Returns the complete run record, including per-stage status and duration in milliseconds.

**Headers**
- `X-API-Key` — required only if `API_ACCESS_KEY` is set on the server

**Response**
```json
{
  "run_id": 4,
  "epoch": 3,
  "candidate_version": 4,
  "metrics": {"accuracy": 0.70, "f1": 0.7065},
  "stages": [
    {"name": "fetch_data", "status": "success", "duration_ms": 2.5},
    {"name": "train", "status": "success", "duration_ms": 17.2},
    {"name": "register_candidate", "status": "success", "duration_ms": 0.02},
    {"name": "evaluate_gate", "status": "success", "duration_ms": 0.01}
  ],
  "outcome": "promoted",
  "gate_reason": "Deployment gate passed: candidate f1=0.7065 beats current production f1=0.66 (v2)."
}
```

**Errors**: `409` once all simulated data epochs are consumed.

### `GET /api/pipeline/runs`, `GET /api/pipeline/runs/{run_id}`

Full pipeline run history, or one run's detail.

### `GET /api/registry/production`, `GET /api/registry/versions`

The current production model version, and every registered version with its metrics.

### `POST /api/registry/rollback`

Manually points production at any previously registered version — no retraining, no gate, immediate effect. For when a promoted model turns out to be a mistake once it's actually live.

```json
{ "target_version": 2 }
```

### `GET /api/health`, `GET /docs`

Health check and Swagger UI.

## Tech stack

scikit-learn (LogisticRegression), FastAPI, Pydantic. No LLM, no external API key required.

## Running locally

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8150
```

## Deploying

**Render:**
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment variables: `PRIMARY_METRIC` (default `f1`), `API_ACCESS_KEY` (optional), `CORS_ORIGINS`

## Status

This is an MVP built for portfolio purposes. Data epochs, run history, and the model registry are all in-memory and reset on restart, and there are only 6 simulated epochs total — a real deployment would pull from an actual data source with no fixed end, persist run history and model artifacts, and likely add a minimum-improvement margin to the gate (not just "any improvement") to avoid promoting on noise.
