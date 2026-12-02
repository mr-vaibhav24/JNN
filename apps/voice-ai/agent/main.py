from fastapi import FastAPI

app = FastAPI(title="Neha voice service", version="0.1.0", docs_url=None, redoc_url=None)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
