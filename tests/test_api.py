from unittest.mock import AsyncMock, patch

import pytest
from fastapi import status
from httpx import AsyncClient

from app.main import app


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_aptoide_success(async_client: AsyncClient) -> None:
    """Integration test: valid package name should return 200 and expected keys."""
    response = await async_client.get("/aptoide", params={"package_name": "com.facebook.katana"})

    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    # Basic field presence
    for key in ["name", "package_id", "version", "downloads"]:
        assert key in data, f"Missing expected key: {key}"

    # JSON schema validation - check types
    assert isinstance(data["name"], str)
    assert isinstance(data["package_id"], str)
    if data.get("downloads"):
        assert isinstance(data["downloads"], str)
    if data.get("version"):
        assert isinstance(data["version"], str)

    # Optional sanity check: package_id must match input
    assert data["package_id"] == "com.facebook.katana"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_aptoide_not_found(async_client: AsyncClient) -> None:
    """Integration test: nonexistent package should return 404."""
    response = await async_client.get("/aptoide", params={"package_name": "fake.nonexistent.app"})

    assert response.status_code == status.HTTP_404_NOT_FOUND
    detail = response.json().get("detail")
    assert "not found" in detail.lower()


@pytest.mark.asyncio
async def test_missing_param(async_client: AsyncClient) -> None:
    """Validation error if query param missing."""
    response = await async_client.get("/aptoide")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio
async def test_health_endpoint(async_client: AsyncClient) -> None:
    """Health check endpoint should return 200 OK."""
    response = await async_client.get("/health")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data == {"status": "ok"}


@pytest.mark.asyncio
async def test_package_name_too_short(async_client: AsyncClient) -> None:
    """Package name below minimum length should return 422."""
    response = await async_client.get("/aptoide", params={"package_name": "ab"})  # min is 3

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio
async def test_package_name_too_long(async_client: AsyncClient) -> None:
    """Package name exceeding maximum length should return 422."""
    long_name = "a" * 256  # max is 255
    response = await async_client.get("/aptoide", params={"package_name": long_name})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio
async def test_package_name_boundary_min(async_client: AsyncClient) -> None:
    """Package name at minimum length (3) should pass validation."""
    response = await async_client.get("/aptoide", params={"package_name": "com"})

    # Validation should pass (not 422), package may or may not exist (200 or 404)
    assert response.status_code != status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.status_code in (status.HTTP_200_OK, status.HTTP_404_NOT_FOUND)


@pytest.mark.asyncio
async def test_package_name_invalid_characters(async_client: AsyncClient) -> None:
    """Package name with invalid characters (spaces, special chars) should return 422."""
    response = await async_client.get("/aptoide", params={"package_name": "com.facebook app"})  # space

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio
async def test_package_name_valid_with_underscore(async_client: AsyncClient) -> None:
    """Package name with underscore should pass validation."""
    response = await async_client.get("/aptoide", params={"package_name": "com_test_app"})

    # Validation should pass (not 422), package may or may not exist (200 or 404)
    assert response.status_code != status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.status_code in (status.HTTP_200_OK, status.HTTP_404_NOT_FOUND)


@pytest.mark.asyncio
async def test_get_aptoide_upstream_error(async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Test upstream error handling - Aptoide API returns 502 Bad Gateway."""

    async def mock_fetch_app_info(*_: object, **__: object) -> None:
        from app.scraper import AptoideUpstreamError

        raise AptoideUpstreamError("Server error")

    monkeypatch.setattr("app.api.fetch_app_info", mock_fetch_app_info)

    response = await async_client.get("/aptoide", params={"package_name": "com.whatever"})

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
    detail = response.json().get("detail")
    assert "error" in detail.lower() or "upstream" in detail.lower() or "server" in detail.lower()


@patch("app.scraper._fetch_once")
@pytest.mark.asyncio
async def test_fetch_app_info_mocked(mock_fetch_once: AsyncMock) -> None:
    """Test fetch_app_info with mocked HTTP response for isolation."""
    from app.scraper import fetch_app_info

    mock_fetch_once.return_value = {
        "name": "MockApp",
        "package": "com.mock.app",
        "file": {
            "vername": "1.0.0",
            "size": 123456,
            "added": "2024-01-01 00:00:00",
            "hardware": {"screen": "SMALL", "cpus": ["arm64-v8a"]},
            "signature": {
                "sha1": "AB:CD:EF",
                "owner": "CN=Mock Developer, O=Mock Org, L=Mock City, ST=Mock State, C=US",
            },
        },
        "stats": {"downloads": 5000000},
        "media": {"description": "Mock app description"},
    }

    result = await fetch_app_info("com.mock.app")

    assert result["name"] == "MockApp"
    assert result["package_id"] == "com.mock.app"
    assert result["version"] == "1.0.0"
    assert isinstance(result["downloads"], str)
    assert result["developer_cn"] == "Mock Developer"
    assert result["organization"] == "Mock Org"
