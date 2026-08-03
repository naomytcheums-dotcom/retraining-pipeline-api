from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import pipeline

app = FastAPI(
    title="Retraining Pipeline API",
    description="A CI/CD-style automated retraining pipeline: fetch data, train, evaluate against a fixed validation set, and gate promotion against the current production version — with manual rollback.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pipeline.router)
