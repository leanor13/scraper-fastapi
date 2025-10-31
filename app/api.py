"""API routes and endpoints."""

from fastapi import APIRouter, HTTPException, Query
from starlette import status

from app.models import AppInfo
from app.scraper import AptoideNotFoundError, AptoideUpstreamError, fetch_app_info

router = APIRouter()


@router.get("/aptoide", response_model=AppInfo, status_code=status.HTTP_200_OK)  # type: ignore[misc]
async def get_aptoide_app(
    package_name: str = Query(
        ...,
        min_length=3,
        max_length=255,
        pattern=r"^[a-zA-Z0-9_.]+$",
        description="Package identifier (e.g., com.facebook.katana). Must contain only alphanumeric characters, dots, and underscores. Case-sensitive.",
    )
) -> AppInfo:
    """
    Fetch app metadata from Aptoide by package name.

    Args:
        package_name: Package identifier (e.g., "com.facebook.katana"). Case-sensitive.

    Returns:
        AppInfo: Application metadata model

    Raises:
        HTTPException: 404 if package not found, 502 if upstream error, 500 for unexpected errors
    """
    try:
        info = await fetch_app_info(package_name)
    except AptoideNotFoundError as exc:
        # 404 for missing package
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AptoideUpstreamError as exc:
        # 502 for upstream problems
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        # 500 for unexpected issues (defense in depth)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error"
        ) from exc

    return AppInfo(**info)

@router.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    """Simple welcome route (hidden from Swagger)."""
    return {"message": "Aptoide Scraper API. See /docs for Swagger UI."}