from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from dependencies.db import engine
from routers.inquiries import router as inquiries_router

app = FastAPI(title="Client Inquiry Inbox")
app.include_router(inquiries_router)

@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    #Report API availability and, when configured, database connectivity.
    if engine is None:
        return {"status": "ok", "database": "not_configured"}
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "database": "ok"}
