"""FastAPI application entry point."""

from fastapi import FastAPI
from starlette import status

from app.api import router as api_router

app = FastAPI(
    title="Aptoide Scraper API",
    version="1.0.0",
    description=(
        "Simple FastAPI service that fetches application metadata "
        "from Aptoide and returns it as normalized JSON."
    ),
)

app.include_router(api_router)


@app.get("/health", status_code=status.HTTP_200_OK)  # type: ignore[misc]
async def health() -> dict[str, str]:
    """
    Health check endpoint for monitoring and load balancers.

    Returns:
        dict: Status indicator with "ok" status
    """
    return {"status": "ok"}
