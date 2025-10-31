"""Scraper module for fetching app metadata from Aptoide API."""

import re
from typing import Any

import httpx

from app.config import settings


class AptoideNotFoundError(Exception):
    """Raised when package is not found on Aptoide."""

    pass


class AptoideUpstreamError(Exception):
    """Raised when Aptoide upstream is unavailable or returns unexpected response."""

    pass


def _human_mb(bytes_size: int | None) -> str | None:
    """
    Convert byte size to human-readable MB format.

    Args:
        bytes_size: Size in bytes to convert

    Returns:
        Formatted string like "152.5 MB" or None if invalid input
    """
    if not isinstance(bytes_size, int) or bytes_size <= 0:
        return None
    return f"{bytes_size / 1e6:.1f} MB"


def _human_downloads(n: int | None) -> str | None:
    """
    Format download count in human-readable format (K/M/B).

    Args:
        n: Download count to format

    Returns:
        Formatted string like "2B", "5M", "1K" or plain number string, None if invalid
    """
    if not isinstance(n, int) or n < 0:
        return None
    if n >= 1_000_000_000:
        return f"{n/1_000_000_000:.0f}B"
    if n >= 1_000_000:
        return f"{n/1_000_000:.0f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}K"
    return str(n)


def _parse_owner_dn(owner: str | None) -> dict[str, str | None]:
    """
    Parse DN-like string into components.
    Example: "CN=Brian Acton, OU=Engineering, O=WhatsApp Inc., L=Santa Clara, ST=California, C=US"
    """
    if not owner or not isinstance(owner, str):
        return {"CN": None, "O": None, "L": None, "ST": None, "C": None}

    parts = [p.strip() for p in owner.split(",") if p.strip()]
    kv: dict[str, str] = {}
    for p in parts:
        if "=" in p:
            k, v = p.split("=", 1)
            kv[k.strip()] = v.strip()

    return {
        "CN": kv.get("CN"),
        "O": kv.get("O"),
        "L": kv.get("L"),
        "ST": kv.get("ST"),
        "C": kv.get("C"),
    }


def _build_ws_hosts() -> list[str]:
    """
    Build list of wsXX hosts for optional fallback scanning.
    """
    rng = settings.WS_SCAN_RANGE
    m = re.match(r"^\s*(\d+)\s*-\s*(\d+)\s*$", rng)
    if not m:
        return []
    start, end = int(m.group(1)), int(m.group(2))
    hosts = [f"https://ws{i}.aptoide.com/api/7" for i in range(start, end + 1)]
    return hosts


async def _fetch_once(client: httpx.AsyncClient, base: str, package_name: str) -> dict[str, Any]:
    """
    Fetch app metadata from a single Aptoide API endpoint.

    Args:
        client: HTTP client for making requests
        base: Base URL of the Aptoide API endpoint
        package_name: Package identifier to fetch

    Returns:
        Raw app data dictionary from Aptoide API

    Raises:
        AptoideNotFoundError: If package is not found
        AptoideUpstreamError: If request fails or returns unexpected response
    """
    url = f"{base.rstrip('/')}/app/getMeta"
    try:
        resp = await client.get(url, params={"package_name": package_name})
    except httpx.RequestError as exc:
        # Network-level issue (DNS, connect timeout, etc.)
        raise AptoideUpstreamError(str(exc)) from exc

    if resp.status_code == 404:
        # Aptoide can return 200 with empty data too — handle both paths
        raise AptoideNotFoundError(f"Package '{package_name}' not found")

    if resp.status_code != 200:
        raise AptoideUpstreamError(f"Unexpected status: {resp.status_code}")

    try:
        data: dict[str, Any] = resp.json() or {}
    except ValueError as exc:
        raise AptoideUpstreamError("Invalid JSON from upstream") from exc

    app = data.get("data")
    if not app or not isinstance(app, dict):
        # Sometimes API wraps as {"data": {"app": {...}}}, sometimes "data" is already the app dict
        app = data.get("data", {}).get("app")

    if not app:
        raise AptoideNotFoundError(f"Package '{package_name}' not found")

    if not isinstance(app, dict):
        raise AptoideUpstreamError(f"Unexpected data type from upstream: {type(app).__name__}")

    return app


async def fetch_app_info(package_name: str) -> dict[str, Any]:
    """
    Fetch and normalize app information from Aptoide API.

    Attempts to fetch from primary endpoint, with optional fallback to other wsXX hosts
    if enabled in configuration. Normalizes the response into a flat dictionary structure.

    Args:
        package_name: Package identifier (e.g., "com.facebook.katana")

    Returns:
        Normalized dictionary with app metadata, ready for AppInfo model

    Raises:
        AptoideNotFoundError: If package doesn't exist on any endpoint
        AptoideUpstreamError: If all endpoints fail or return invalid data
    """
    timeouts = httpx.Timeout(
        connect=settings.HTTP_CONNECT_TIMEOUT,
        read=settings.HTTP_READ_TIMEOUT,
        write=settings.HTTP_READ_TIMEOUT,
        pool=settings.HTTP_READ_TIMEOUT,
    )

    async with httpx.AsyncClient(timeout=timeouts, follow_redirects=True) as client:
        bases = [str(settings.APTOIDE_API_BASE)]
        if settings.ENABLE_WS_SCANNING:
            # Put primary base first, then additional wsXX bases for fallback
            bases.extend([b for b in _build_ws_hosts() if b != str(settings.APTOIDE_API_BASE)])

        last_error: Exception | None = None
        for base in bases:
            try:
                raw = await _fetch_once(client, base, package_name)
                break
            except AptoideNotFoundError:
                raise
            except Exception as exc:
                # Keep trying other bases
                last_error = exc
                continue
        else:
            # Exhausted all bases
            raise AptoideUpstreamError(str(last_error) if last_error else "Unknown upstream error")

    file_data = raw.get("file") or {}
    hw = file_data.get("hardware") or {}
    sig = file_data.get("signature") or {}
    dn = _parse_owner_dn(sig.get("owner"))
    stats = raw.get("stats") or {}
    media = raw.get("media") or {}

    info = {
        "name": raw.get("name"),
        "size": _human_mb(raw.get("size")),
        "downloads": _human_downloads(stats.get("downloads")),
        "version": file_data.get("vername"),
        "release_date": file_data.get("added") or raw.get("added"),
        "min_screen": hw.get("screen"),
        "supported_cpu": hw.get("cpus") or None,
        "package_id": raw.get("package"),
        "sha1_signature": sig.get("sha1"),
        "developer_cn": dn.get("CN"),
        "organization": dn.get("O"),
        "local": dn.get("L"),
        "country": dn.get("C"),
        "state_city": dn.get("ST"),
        "icon": raw.get("icon"),
        "description": media.get("description"),
    }

    # Basic sanity checks
    if not info["name"] or not info["package_id"]:
        raise AptoideUpstreamError("Missing critical fields in upstream response")

    return info
