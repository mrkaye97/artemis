from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from artemis.api import applications, cdn, companies, postings, preferences, users

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root() -> str:
    return "Hello from Artemis!"


@app.head("/health")
async def ping() -> str:
    return "ok"


app.include_router(companies.router)
app.include_router(postings.router)
app.include_router(preferences.router)
app.include_router(users.router)
app.include_router(applications.router)
app.include_router(cdn.router)
