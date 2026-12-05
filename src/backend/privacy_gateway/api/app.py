from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from privacy_gateway.adapters.connections import ProviderConnections
from privacy_gateway.application.gateway import Gateway, Prepared, Session
from privacy_gateway.domain.errors import PrivacyError


class PrepareInput(BaseModel):
    text: str = Field(min_length=1)
    terms: list[str] = Field(default_factory=list)
    request_id: str | None = None


class SnapshotInput(BaseModel):
    prepared_id: str


class AdjustInput(BaseModel):
    released: list[str]
    masked: list[str]


class ProviderInput(BaseModel):
    provider: str
    model: str


class CreateSessionInput(BaseModel):
    provider: str | None = None
    model: str | None = None


class TitleInput(BaseModel):
    title: str = Field(min_length=1)


def create_app(
    gateway: Gateway | None = None, connections: ProviderConnections | None = None
) -> FastAPI:
    service = gateway or Gateway()
    connections = connections or ProviderConnections(service.provider)

    @asynccontextmanager
    async def lifespan(app):
        yield
        await connections.close()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.gateway = service

    @app.exception_handler(PrivacyError)
    async def privacy_error(request: Request, error: PrivacyError):
        return JSONResponse({"code": str(error)}, status_code=409)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        return JSONResponse({"code": "INVALID_INPUT"}, status_code=422)

    def identity(session: Session) -> dict[str, str]:
        return {
            "id": session.id,
            "provider": session.provider.provider_id,
            "model": session.provider.model,
        }

    def preview_view(prepared: Prepared) -> dict[str, object]:
        return {
            "id": prepared.id,
            "sanitized": prepared.method.sent,
            "body": prepared.body.decode("utf-8"),
            "method_changes": prepared.method.changes(prepared.original),
            "method_adjust": {
                "released": prepared.method.released,
                "masked": prepared.method.masked,
            },
        }

    @app.get("/api/bootstrap")
    async def bootstrap():
        return {
            "provider": service.provider.provider_id,
            "model": service.provider.model,
            "local_available": bool(service.method.key),
        }

    @app.post("/api/sessions")
    async def create_session(data: CreateSessionInput):
        provider = service.provider
        if data.provider is not None or data.model is not None:
            provider = await connections.resolve(data.provider or "", data.model or "")
        return identity(service.create_session(provider))

    @app.get("/api/sessions")
    async def list_sessions():
        return {
            "sessions": [
                {
                    **identity(session),
                    "title": session.title,
                    "message_count": len(session.messages),
                    "provider_confirmed": True,
                }
                for session in service.sessions.values()
            ]
        }

    @app.get("/api/sessions/{session_id}")
    async def get_session(session_id: str):
        session = service.session(session_id)
        return {
            **identity(session),
            "title": session.title,
            "messages": session.messages,
            "terms": session.terms,
            "provider_confirmed": True,
        }

    @app.post("/api/sessions/{session_id}/title")
    async def rename_session(session_id: str, data: TitleInput):
        session = service.session(session_id)
        service.rename_session(session, data.title)
        return {"id": session.id, "title": session.title}

    @app.delete("/api/sessions/{session_id}")
    async def delete_session(session_id: str):
        service.delete(service.session(session_id))
        return {"ok": True}

    @app.get("/api/providers")
    async def providers():
        await connections.refresh_models()
        return {"providers": connections.catalog()}

    @app.post("/api/providers/codex/check")
    async def check_connection():
        await connections.check()
        return {"providers": connections.catalog()}

    @app.post("/api/providers/codex/login")
    async def login():
        await connections.start_login()
        return {"providers": connections.catalog()}

    @app.post("/api/providers/codex/login/cancel")
    async def cancel_login():
        await connections.cancel_login()
        return {"providers": connections.catalog()}

    @app.post("/api/sessions/{session_id}/provider")
    async def select_provider(session_id: str, data: ProviderInput):
        session = service.session(session_id)
        service.discard(session)
        provider = await connections.resolve(data.provider, data.model)
        service.select_provider(session, provider)
        return identity(session)

    @app.post("/api/sessions/{session_id}/prepare")
    async def prepare(session_id: str, data: PrepareInput):
        session = service.session(session_id)
        prepared = await service.prepare_message(
            session, data.text, tuple(t.strip() for t in data.terms if t.strip()), data.request_id
        )
        return preview_view(prepared)

    @app.post("/api/sessions/{session_id}/prepared/{prepared_id}/adjust")
    async def adjust_method(session_id: str, prepared_id: str, data: AdjustInput):
        session = service.session(session_id)
        return preview_view(
            service.adjust_method(session, prepared_id, tuple(data.released), tuple(data.masked))
        )

    @app.post("/api/sessions/{session_id}/cancel-prepare")
    async def cancel_prepare(session_id: str, data: SnapshotInput):
        service.cancel_prepare(service.session(session_id), data.prepared_id)
        return {"ok": True}

    @app.post("/api/sessions/{session_id}/send")
    async def send(session_id: str, data: SnapshotInput):
        session = service.session(session_id)
        return {
            "content": await service.send(session, data.prepared_id),
            "provider": session.provider.provider_id,
        }

    @app.post("/api/sessions/{session_id}/discard")
    async def discard(session_id: str, data: SnapshotInput):
        service.discard(service.session(session_id), data.prepared_id)
        return {"ok": True}

    @app.post("/api/sessions/{session_id}/cancel")
    async def cancel(session_id: str, data: SnapshotInput):
        service.cancel(service.session(session_id), data.prepared_id)
        return {"ok": True}

    web = Path(__file__).resolve().parents[1] / "web"
    if (web / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=web / "assets"), name="assets")

    @app.get("/")
    async def index():
        if not (web / "index.html").is_file():
            return JSONResponse({"code": "UI_NOT_BUILT"}, status_code=503)
        return FileResponse(web / "index.html")

    return app
