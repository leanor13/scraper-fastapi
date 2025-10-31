.PHONY: help install run test test-cov test-cov-html lint format docker-build docker-run docker-stop docker-rm docker-clean docker-logs docker-restart clean clean-all

# Default target
help:
	@echo "Available commands:"
	@echo "  make install       - Install dependencies"
	@echo "  make run           - Run the application locally"
	@echo "  make test          - Run tests"
	@echo "  make test-cov      - Run tests with coverage"
	@echo "  make test-cov-html - Generate HTML coverage report"
	@echo "  make lint          - Run linters (ruff, mypy)"
	@echo "  make format        - Format code (black, isort, ruff)"
	@echo "  make docker-build  - Build Docker image"
	@echo "  make docker-run    - Run Docker container"
	@echo "  make docker-stop   - Stop Docker container"
	@echo "  make docker-clean  - Stop and remove Docker container/image"
	@echo "  make docker-logs   - Show Docker container logs"
	@echo "  make docker-restart - Restart Docker container"
	@echo "  make clean         - Clean Python cache files"
	@echo "  make clean-all     - Clean everything including Docker"

# Application commands
install:
	pip install -r requirements.txt

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Testing
test:
	pytest -v

test-cov:
	pytest --cov=app --cov-report=term-missing

test-cov-html:
	pytest --cov=app --cov-report=html
	@echo "Coverage report generated in htmlcov/index.html"

# Linting and formatting
lint:
	ruff check app/ tests/
	mypy app/

format:
	black app/ tests/
	isort app/ tests/
	ruff check --fix app/ tests/

# Docker commands
docker-build:
	docker build -t aptoide-scraper .

docker-run:
	docker run -d -p 8000:8000 --name aptoide-scraper aptoide-scraper

docker-stop:
	docker stop aptoide-scraper || true

docker-rm:
	docker rm aptoide-scraper || true

docker-clean: docker-stop docker-rm
	docker rmi -f aptoide-scraper || true

docker-logs:
	docker logs -f aptoide-scraper

docker-restart: docker-stop docker-rm docker-run

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache .coverage htmlcov/ .ruff_cache/

clean-all: clean docker-clean
