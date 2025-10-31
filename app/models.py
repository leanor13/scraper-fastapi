"""Pydantic models for API responses."""

from typing import Optional

from pydantic import BaseModel, Field


class AppInfo(BaseModel):  # type: ignore[misc]
    """
    Application information model returned by the API.

    Contains normalized metadata about an Android application from Aptoide.
    Most fields are optional to handle cases where Aptoide API doesn't return complete data.
    """

    name: str
    size: Optional[str] = Field(None, description="Human-readable (e.g. '79.5 MB')")
    downloads: Optional[str] = None
    version: Optional[str] = None
    release_date: Optional[str] = None
    min_screen: Optional[str] = None
    supported_cpu: Optional[list[str]] = None
    package_id: str
    sha1_signature: Optional[str] = None
    developer_cn: Optional[str] = None
    organization: Optional[str] = None
    local: Optional[str] = None
    country: Optional[str] = None
    state_city: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
