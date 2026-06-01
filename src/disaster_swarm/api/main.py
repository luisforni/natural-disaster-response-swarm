from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from .routes.providers import router as providers_router  # noqa: E402
from .routes.swarm import router as swarm_router  # noqa: E402

app = FastAPI(
    title="Disaster Response Swarm API",
    version="0.1.0",
    description="Multi-agent autonomous disaster response coordination",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(providers_router)
app.include_router(swarm_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": "0.1.0"}


def start() -> None:
    import uvicorn

    uvicorn.run(
        "disaster_swarm.api.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("ENV", "production") == "development",
    )


if __name__ == "__main__":
    start()
