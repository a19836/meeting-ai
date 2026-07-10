from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from meeting_ai.api.routes.maintenance import router as maintenance_router
from meeting_ai.api.routes.recording import router as recording_router
from meeting_ai.models import HealthResponse


def create_app():
    app = FastAPI(
        title='Meeting AI API',
        version='1.0.0',
        description='Public HTTP API for Meeting AI CLI and web clients.',
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=['*'],
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )

    @app.get('/health', response_model=HealthResponse, tags=['system'])
    def health_check():
        return HealthResponse()

    app.include_router(recording_router, prefix='/api/v1')
    app.include_router(maintenance_router, prefix='/api/v1')
    return app


app = create_app()


def run(host='0.0.0.0', port=8000, reload=False):
    import uvicorn

    uvicorn.run('meeting_ai.api.main:app', host=host, port=port, reload=reload)

