"""Local HTTP adapter. Public routes do not expose content, snapshots, or logs."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import RunConfig
from .content import ROOT
from .models import (
    ActionRequest,
    CreateWorld,
    ErrorResponse,
    Identity,
    Observation,
    PlayRules,
    StepResult,
)
from .persistence import StorageError, WorldService
from .rules import Catalogue
from .simulator import GameError


class PlayAssets(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response


def create_app(
    project_root: Path | None = None, data_dir: Path | None = None
) -> FastAPI:
    root = Path(project_root) if project_root else ROOT
    directory = (
        Path(data_dir) if data_dir else Path(os.environ.get("DG_DATA_DIR", "runs"))
    )

    @asynccontextmanager
    async def lifespan(app):
        catalogue, config = Catalogue(root), RunConfig.load(root)
        # Validate configuration references before opening the service.
        from .models import CreateWorld
        from .simulator import Simulator

        Simulator(
            catalogue,
            config,
            CreateWorld(
                world_id="startup", chain_id="startup", episode_id="startup", seed=0
            ),
        )
        app.state.service = WorldService(catalogue, config, directory)
        try:
            yield
        finally:
            app.state.service.close()

    app = FastAPI(
        title="Dungeon Gourmet",
        version=__version__,
        lifespan=lifespan,
        description="Local simulation API. World creation is an operator operation; player tools should expose only observation and actions.",
    )

    @app.exception_handler(GameError)
    async def game_error(request: Request, exc: GameError):
        return JSONResponse(
            status_code=exc.status,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "invalid_request",
                    "message": "The request does not match the documented schema.",
                }
            },
        )

    @app.exception_handler(StorageError)
    async def storage_error(request: Request, exc: StorageError):
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "code": "storage_unavailable",
                    "message": "This world cannot currently be loaded or saved. Contact the local operator; retry with the same request ID.",
                }
            },
        )

    errors = {
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    }

    web = Path(__file__).with_name("web")
    app.mount("/play-assets", PlayAssets(directory=web), name="play-assets")

    @app.get("/", include_in_schema=False)
    def human_playtest():
        return FileResponse(
            web / "index.html",
            headers={
                "Cache-Control": "no-cache",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
            },
        )

    @app.get("/v1/play-rules", response_model=PlayRules, tags=["player"])
    def public_play_rules(request: Request):
        config = request.app.state.service.config
        return PlayRules(
            **{
                key: getattr(config, key)
                for key in (
                    "horizon_minutes",
                    "action_limit",
                    "inventory_capacity",
                    "gather_count",
                    "gather_minutes",
                    "inspect_minutes",
                    "eat_minutes",
                    "discard_minutes",
                )
            }
        )

    @app.get("/health")
    def health():
        return {"status": "ok", "version": __version__}

    @app.post(
        "/v1/worlds", response_model=Observation, responses=errors, tags=["operator"]
    )
    def create_world(body: CreateWorld, request: Request):
        return request.app.state.service.create(body)

    @app.get(
        "/v1/worlds/{world_id}",
        response_model=Observation,
        responses=errors,
        tags=["player"],
    )
    def observe_world(world_id: Identity, request: Request):
        return request.app.state.service.observe(world_id)

    @app.post(
        "/v1/worlds/{world_id}/actions",
        response_model=StepResult,
        responses=errors,
        tags=["player"],
    )
    def act(world_id: Identity, body: ActionRequest, request: Request):
        return request.app.state.service.act(world_id, body)

    return app


app = create_app()
