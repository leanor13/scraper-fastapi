# Aptoide Scraper API

A FastAPI-based REST API service that fetches and normalizes application metadata from the Aptoide app store. This service provides a clean interface to retrieve app information by package name.

## Features

- ✓ Fetch app metadata from Aptoide by package name
- ✓ Normalized JSON response with consistent structure
- ✓ Comprehensive error handling (404, 502, 500, 422)
- ✓ Async/await support for high performance
- ✓ Integration tests included
- ✓ Fully type-annotated codebase
- ✓ Configurable via environment variables
- ✓ Production-ready with health check endpoint

## Tech Stack

- **Python 3.11** - Stable, well-tested version with excellent performance and ecosystem support
- **FastAPI** - Modern async web framework
- **Pydantic** - Data validation and settings management
- **httpx** - Async HTTP client
- **pytest** - Testing framework
- **mypy** - Static type checking
- **Ruff & Black** - Code formatting and linting

All dependencies are pinned in requirements.txt for reproducibility.

## Project Structure

```
scraper_fastapi/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI application entry point
│   ├── api.py            # API routes and endpoints
│   ├── scraper.py        # Aptoide API scraper logic
│   ├── models.py         # Pydantic data models
│   └── config.py         # Application configuration
├── tests/
│   ├── __init__.py
│   └── test_api.py       # Integration tests
├── .env.example          # Environment variables template
├── .gitignore
├── .pre-commit-config.yaml
├── pyproject.toml        # Tool configurations
├── requirements.txt      # Python dependencies
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.11 (recommended) or Python 3.9+
- pip (Python package manager)

### Installation

1. **Clone the repository** (if applicable):
   ```bash
   git clone <repository-url>
   cd scraper_fastapi
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up pre-commit hooks** (optional):
   ```bash
   pre-commit install
   ```

5. **Configure environment variables** (optional):
   ```bash
   cp .env.example .env
   # Edit .env if you need to customize settings
   ```

## Running the Project

### Using Makefile (Recommended)

The project includes a `Makefile` for convenient command execution. Run `make help` to see all available commands.

**Quick start:**
```bash
make run              # Run application locally with hot reload
make docker-build     # Build Docker image
make docker-run       # Run Docker container
make docker-stop      # Stop Docker container
make docker-logs      # View container logs
make test             # Run tests
make test-cov         # Run tests with coverage
make format           # Format code (black, isort, ruff)
make lint             # Run linters (ruff, mypy)
make clean            # Clean Python cache files
```

**Docker workflow:**
```bash
make docker-build     # Build image
make docker-run       # Start container
make docker-logs      # Monitor logs (Ctrl+C to exit)
make docker-stop      # Stop container
make docker-clean     # Remove container and image
make docker-restart   # Restart container
```

### Using Docker

Build and run the application using Docker:

```bash
docker build -t aptoide-scraper .
docker run -p 8000:8000 aptoide-scraper
```

Or use Makefile:
```bash
make docker-build
make docker-run
```

The API will be available at `http://localhost:8000`

### Development Server

Start the FastAPI development server:

```bash
uvicorn app.main:app --reload
```

Or use Makefile:
```bash
make run
```

The API will be available at `http://localhost:8000`

### Interactive API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Documentation

### Endpoints

#### `GET /aptoide`

Fetch app metadata from Aptoide by package name.

**Query Parameters:**
- `package_name` (required): Package identifier (e.g., `com.facebook.katana`). Case-sensitive.
  - Minimum length: 3 characters
  - Maximum length: 255 characters

**Example Request:**
```bash
curl "http://localhost:8000/aptoide?package_name=com.facebook.katana"
```

**Example Response (200 OK):**
```json
{
  "name": "Facebook",
  "size": "152.5 MB",
  "downloads": "2B",
  "version": "532.0.0.55.71",
  "release_date": "2025-09-30 17:06:59",
  "min_screen": "SMALL",
  "supported_cpu": ["arm64-v8a"],
  "package_id": "com.facebook.katana",
  "sha1_signature": "8A:3C:4B:26:2D:72:1A:CD:49:A4:BF:97:D5:21:31:99:C8:6F:A2:B9",
  "developer_cn": "Facebook Corporation",
  "organization": "Facebook Mobile",
  "local": "Palo Alto",
  "country": "US",
  "state_city": "CA",
  "icon": "https://...",
  "description": "Connect with friends and the world..."
}
```

**Error Responses:**

- **404 Not Found**: Package doesn't exist on Aptoide
  ```json
  {
    "detail": "Package 'com.invalid.app' not found"
  }
  ```

- **422 Unprocessable Entity**: Invalid or missing query parameter
  ```json
  {
    "detail": [
      {
        "type": "missing",
        "loc": ["query", "package_name"],
        "msg": "Field required"
      }
    ]
  }
  ```

- **502 Bad Gateway**: Aptoide upstream service unavailable or returned unexpected response
  ```json
  {
    "detail": "Unexpected status: 503"
  }
  ```

- **500 Internal Server Error**: Unexpected application error
  ```json
  {
    "detail": "Internal error"
  }
  ```

#### `GET /health`

Health check endpoint for monitoring and load balancers.

**Example Request:**
```bash
curl http://localhost:8000/health
```

**Example Response:**
```json
{
  "status": "ok"
}
```

## Testing

Run the test suite:

```bash
pytest -v
```

For faster feedback during development (stops on first failure, quiet mode):

```bash
pytest --maxfail=1 --disable-warnings -q
```

To check test coverage:

Using pytest-cov (recommended):
```bash
pytest --cov=app --cov-report=term-missing
```

For HTML coverage report:
```bash
pytest --cov=app --cov-report=html
open htmlcov/index.html
```

Or using the coverage command directly:
```bash
coverage run -m pytest
coverage report
```

The tests include:
- Successful app metadata retrieval
- 404 handling for non-existent packages
- Validation error handling for missing parameters

## Configuration

The application can be configured via environment variables in a `.env` file:

```env
# Aptoide API base URL
APTOIDE_API_BASE=https://ws75.aptoide.com/api/7

# HTTP timeout settings (in seconds)
HTTP_CONNECT_TIMEOUT=5.0
HTTP_READ_TIMEOUT=10.0

# Optional: Enable fallback scanning across multiple wsXX hosts
ENABLE_WS_SCANNING=false
WS_SCAN_RANGE=2-99
```

If no `.env` file is provided, default values from `app/config.py` will be used.

## Design Decisions and Assumptions

### API Endpoint Assumptions

- **Aptoide API Base URL**: The service assumes the Aptoide API is available at `https://ws75.aptoide.com/api/7` by default. This is based on reverse engineering the public Aptoide website's API calls.
- **Configurability**: If the Aptoide API endpoint changes (e.g., to a different `wsXX` host), it can be easily configured via the `APTOIDE_API_BASE` environment variable in `.env` without code changes.

### Python Version Choice

- **Python 3.11**: This version was chosen over newer releases (3.12, 3.13) for several reasons:
  - **Production Stability**: Python 3.11 is widely adopted in production environments and has proven stability
  - **Ecosystem Compatibility**: Better compatibility with the dependency ecosystem; some packages may not fully support the latest Python versions
  - **Performance Balance**: Python 3.11 includes significant performance improvements from 3.9+ while maintaining excellent compatibility
  - **Docker/CI/CD**: Many CI/CD and container platforms default to or recommend 3.11 for production workloads
  - **Meets Requirements**: Satisfies the task requirement of "Python 3.9+" while using a modern, well-tested version

### Architecture

- **Modular Structure**: Code is organized into separate modules (`api`, `scraper`, `models`, `config`) for maintainability and testability.
- **Async/Await**: Full async support using `httpx` for better performance with I/O-bound operations.
- **Type Safety**: Comprehensive type hints throughout the codebase for better IDE support and catching errors early.

### Error Handling

- **Custom Exceptions**: `AptoideNotFoundError` and `AptoideUpstreamError` provide clear distinction between different error types.
- **HTTP Status Codes**: Proper use of RESTful status codes:
  - `404` for missing packages
  - `502` for upstream service issues
  - `500` for unexpected application errors
  - `422` for validation errors

### Data Normalization

- **Human-Readable Formats**: Size and download counts are formatted for readability (e.g., "152.5 MB", "2B").
- **Optional Fields**: Most fields are optional to handle cases where Aptoide API doesn't return complete data.
- **Signature Parsing**: Developer certificate information (DN format) is parsed into structured fields (CN, O, L, ST, C).

### Scalability Considerations

- **Configurable Endpoints**: Support for fallback scanning across multiple Aptoide API hosts (wsXX) for resilience.
- **Timeout Configuration**: Configurable HTTP timeouts to prevent hanging requests.
- **Response Validation**: Pydantic models ensure consistent response structure and validation.

### Limitations
- Relies on Aptoide public API, which may rate-limit requests.
- No caching layer implemented (by design for challenge simplicity).

### Code Quality

- **Type Checking**: mypy configured with strict mode for comprehensive type checking.
- **Linting**: Ruff and Black for code formatting and style consistency.
- **Pre-commit Hooks**: Automated code quality checks before commits.
- **Test Coverage**: Integration tests for main API endpoints.

## Development

### Code Formatting

Format code with Black:
```bash
black .
```

### Linting

Check code style with Ruff:
```bash
ruff check .
```

### Type Checking

Run mypy:
```bash
mypy .
```

### Run All Checks

Run all pre-commit hooks:
```bash
pre-commit run --all-files
```

## License

This project was created as part of a coding challenge for Aptoide.
