from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import init_db
from .routers import agents, exam, export, knowledge, knowledge_graph, path, profile, report, resources, session, settings as settings_router, tutor
from .services.settings_service import get_runtime_llm_config

settings = get_settings()

app = FastAPI(
    title="EduAgent API",
    description="EduAgent personalized learning resource generation platform.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health():
    llm_config = get_runtime_llm_config()
    provider = llm_config.get("provider", "mock")
    configured = provider == "mock" or bool(llm_config.get("api_key") or (llm_config.get("appid") and llm_config.get("api_secret")))
    return {
        "status": "ok",
        "app": settings.app_name,
        "mock_mode": provider == "mock" or not configured,
        "llm_provider": provider if configured else "mock",
    }


app.include_router(profile.router, prefix="/api/profile", tags=["profile"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["knowledge"])
app.include_router(knowledge_graph.router, prefix="/api/knowledge-graph", tags=["knowledge-graph"])
app.include_router(resources.router, prefix="/api/resources", tags=["resources"])
app.include_router(path.router, prefix="/api/path", tags=["learning-path"])
app.include_router(tutor.router, prefix="/api/tutor", tags=["tutor"])
app.include_router(exam.router, prefix="/api/exam", tags=["exam"])
app.include_router(report.router, prefix="/api/report", tags=["report"])
app.include_router(export.router, prefix="/api/export", tags=["export"])
app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(settings_router.router, prefix="/api/settings", tags=["settings"])
app.include_router(session.router, prefix="/api/session", tags=["session"])
