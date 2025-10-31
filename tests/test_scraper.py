"""Unit tests for scraper helper functions."""

from typing import Any
from unittest.mock import AsyncMock, Mock, patch

import pytest

from app.scraper import (
    AptoideNotFoundError,
    AptoideUpstreamError,
    _fetch_once,
    _human_downloads,
    _human_mb,
    _parse_owner_dn,
    fetch_app_info,
)


class TestHumanMB:
    """Test cases for _human_mb function."""

    def test_valid_bytes(self) -> None:
        """Test conversion of valid byte sizes."""
        assert _human_mb(1_000_000) == "1.0 MB"
        assert _human_mb(5_500_000) == "5.5 MB"
        assert _human_mb(152_500_000) == "152.5 MB"

    def test_zero_bytes(self) -> None:
        """Test that zero bytes returns None."""
        assert _human_mb(0) is None

    def test_negative_bytes(self) -> None:
        """Test that negative bytes returns None."""
        assert _human_mb(-100) is None

    def test_none_input(self) -> None:
        """Test that None input returns None."""
        assert _human_mb(None) is None

    def test_small_bytes(self) -> None:
        """Test that small byte values still format correctly."""
        assert _human_mb(500_000) == "0.5 MB"
        assert _human_mb(1) == "0.0 MB"


class TestHumanDownloads:
    """Test cases for _human_downloads function."""

    def test_billions(self) -> None:
        """Test billions formatting."""
        assert _human_downloads(2_000_000_000) == "2B"
        assert _human_downloads(1_500_000_000) == "2B"  # rounded

    def test_millions(self) -> None:
        """Test millions formatting."""
        assert _human_downloads(5_000_000) == "5M"
        assert _human_downloads(1_500_000) == "2M"  # rounded

    def test_thousands(self) -> None:
        """Test thousands formatting."""
        assert _human_downloads(5_000) == "5K"
        assert _human_downloads(1_500) == "2K"  # rounded

    def test_below_thousand(self) -> None:
        """Test values below 1000."""
        assert _human_downloads(500) == "500"
        assert _human_downloads(99) == "99"
        assert _human_downloads(0) == "0"

    def test_negative(self) -> None:
        """Test that negative values return None."""
        assert _human_downloads(-1) is None
        assert _human_downloads(-100) is None

    def test_none_input(self) -> None:
        """Test that None input returns None."""
        assert _human_downloads(None) is None


class TestParseOwnerDN:
    """Test cases for _parse_owner_dn function."""

    def test_valid_dn_string(self) -> None:
        """Test parsing of valid DN string."""
        owner = "CN=Facebook Corporation, O=Facebook Mobile, L=Palo Alto, ST=California, C=US"
        result = _parse_owner_dn(owner)
        assert result["CN"] == "Facebook Corporation"
        assert result["O"] == "Facebook Mobile"
        assert result["L"] == "Palo Alto"
        assert result["ST"] == "California"
        assert result["C"] == "US"

    def test_partial_dn_string(self) -> None:
        """Test parsing DN string with only some fields."""
        owner = "CN=John Doe, O=Test Company"
        result = _parse_owner_dn(owner)
        assert result["CN"] == "John Doe"
        assert result["O"] == "Test Company"
        assert result["L"] is None
        assert result["ST"] is None
        assert result["C"] is None

    def test_none_input(self) -> None:
        """Test that None input returns all None fields."""
        result = _parse_owner_dn(None)
        assert result == {"CN": None, "O": None, "L": None, "ST": None, "C": None}

    def test_empty_string(self) -> None:
        """Test that empty string returns all None fields."""
        result = _parse_owner_dn("")
        assert result == {"CN": None, "O": None, "L": None, "ST": None, "C": None}

    def test_malformed_dn_string(self) -> None:
        """Test parsing malformed DN string (no equals signs)."""
        owner = "CN Facebook, O Company"
        result = _parse_owner_dn(owner)
        # Should return all None since no valid key=value pairs
        assert result == {"CN": None, "O": None, "L": None, "ST": None, "C": None}

    def test_dn_with_extra_spaces(self) -> None:
        """Test parsing DN string with extra whitespace."""
        owner = "CN= Facebook Corp , O= Test Inc , L= New York "
        result = _parse_owner_dn(owner)
        assert result["CN"] == "Facebook Corp"
        assert result["O"] == "Test Inc"
        assert result["L"] == "New York"

    def test_dn_with_multiple_equals(self) -> None:
        """Test parsing DN string where value contains equals sign."""
        owner = "CN=John=Middle=Doe, O=Company"
        result = _parse_owner_dn(owner)
        # Should split on first equals only
        assert result["CN"] == "John=Middle=Doe"
        assert result["O"] == "Company"


class TestFetchOnceErrorHandling:
    """Test error handling in _fetch_once function."""

    @pytest.mark.asyncio
    async def test_non_200_status_code(self) -> None:
        """Test handling of non-200 status codes (500, 503, etc.)."""
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.json = Mock(return_value={})
        mock_client.get.return_value = mock_response

        with pytest.raises(AptoideUpstreamError, match="Unexpected status: 500"):
            await _fetch_once(mock_client, "https://ws75.aptoide.com/api/7", "com.test.app")

    @pytest.mark.asyncio
    async def test_invalid_json_response(self) -> None:
        """Test handling of invalid JSON response."""
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json = Mock(side_effect=ValueError("Invalid JSON"))
        mock_client.get.return_value = mock_response

        with pytest.raises(AptoideUpstreamError, match="Invalid JSON from upstream"):
            await _fetch_once(mock_client, "https://ws75.aptoide.com/api/7", "com.test.app")

    @pytest.mark.asyncio
    async def test_empty_json_response(self) -> None:
        """Test handling of empty JSON response."""
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json = Mock(return_value={})
        mock_client.get.return_value = mock_response

        with pytest.raises(AptoideNotFoundError, match="Package 'com.test.app' not found"):
            await _fetch_once(mock_client, "https://ws75.aptoide.com/api/7", "com.test.app")

    @pytest.mark.asyncio
    async def test_missing_data_field(self) -> None:
        """Test handling when API response has no 'data' field."""
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json = Mock(return_value={"info": {"status": "OK"}})  # Missing 'data' field
        mock_client.get.return_value = mock_response

        with pytest.raises(AptoideNotFoundError, match="Package 'com.test.app' not found"):
            await _fetch_once(mock_client, "https://ws75.aptoide.com/api/7", "com.test.app")

    @pytest.mark.asyncio
    async def test_data_not_dict(self) -> None:
        """Test handling when 'data' field is not a dict."""
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json = Mock(return_value={"info": {"status": "OK"}})
        mock_client.get.return_value = mock_response

        with pytest.raises(AptoideNotFoundError, match="Package 'com.test.app' not found"):
            await _fetch_once(mock_client, "https://ws75.aptoide.com/api/7", "com.test.app")


class TestFetchAppInfoErrorHandling:
    """Test error handling in fetch_app_info function."""

    @patch("app.scraper._fetch_once")
    @pytest.mark.asyncio
    async def test_missing_critical_fields(self, mock_fetch_once: AsyncMock) -> None:
        """Test handling when response is missing critical fields (name or package_id)."""
        # Missing 'name' field
        mock_fetch_once.return_value = {
            "package": "com.test.app",
            "file": {"vername": "1.0.0"},
        }

        with pytest.raises(AptoideUpstreamError, match="Missing critical fields in upstream response"):
            await fetch_app_info("com.test.app")

        # Missing 'package' field
        mock_fetch_once.return_value = {
            "name": "TestApp",
            "file": {"vername": "1.0.0"},
        }

        with pytest.raises(AptoideUpstreamError, match="Missing critical fields in upstream response"):
            await fetch_app_info("com.test.app")

    @patch("app.scraper._fetch_once")
    @pytest.mark.asyncio
    async def test_empty_critical_fields(self, mock_fetch_once: AsyncMock) -> None:
        """Test handling when name or package_id are empty strings."""
        # Empty 'name' field
        mock_fetch_once.return_value = {
            "name": "",
            "package": "com.test.app",
            "file": {"vername": "1.0.0"},
        }

        with pytest.raises(AptoideUpstreamError, match="Missing critical fields in upstream response"):
            await fetch_app_info("com.test.app")

        # Empty 'package' field
        mock_fetch_once.return_value = {
            "name": "TestApp",
            "package": "",
            "file": {"vername": "1.0.0"},
        }

        with pytest.raises(AptoideUpstreamError, match="Missing critical fields in upstream response"):
            await fetch_app_info("com.test.app")
