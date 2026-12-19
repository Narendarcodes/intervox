from fastapi import FastAPI

from app.routes import invites

app = FastAPI(title="Intervox API")
app.include_router(invites.router)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
