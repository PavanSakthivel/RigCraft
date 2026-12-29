"""FastAPI entry point. Run locally with: uvicorn app.main:app --reload"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import advisor, builds, parts, recommend
from app.config import settings

app = FastAPI(title="RigCraft API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check for CI, hosting and the frontend."""
    return {"status": "ok", "version": app.version}


app.include_router(parts.router, prefix="/parts", tags=["parts"])
app.include_router(builds.router)
app.include_router(advisor.router)
app.include_router(recommend.router)
