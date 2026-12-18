from fastapi import FastAPI

app = FastAPI(title="Intervox API")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
