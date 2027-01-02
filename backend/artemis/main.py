from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from artemis.api import applications, cdn, companies, postings, preferences, users
from artemis.frontend import FRONTEND_DIRECTORY, FrontendFiles
from artemis.telemetry.tracing import provider

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.head("/health")
async def ping() -> str:
    return "ok"


app.include_router(companies.router)
app.include_router(postings.router)
app.include_router(preferences.router)
app.include_router(users.router)
app.include_router(applications.router)
app.include_router(cdn.router)

if FRONTEND_DIRECTORY.is_dir():
    app.mount("/", FrontendFiles(directory=FRONTEND_DIRECTORY, html=True))


FastAPIInstrumentor.instrument_app(
    app,
    tracer_provider=provider,
    exclude_spans=["receive", "send"],
)
