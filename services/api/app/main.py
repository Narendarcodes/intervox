from fastapi import FastAPI

from app import auth
from app.routes import invites, recruiter, suggest

app = FastAPI(title="Intervox API")
app.include_router(auth.router)
app.include_router(invites.router)
app.include_router(recruiter.router)
app.include_router(suggest.router)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
