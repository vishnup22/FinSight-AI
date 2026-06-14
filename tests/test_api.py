from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from backend.main import app
from backend.routers import analyse as analyse_router
from backend.routers import history as history_router


@pytest.fixture
def mock_storage(monkeypatch):
    async def create_job(job_id: str, ticker: str, query: str) -> None:
        return None

    async def get_job(job_id: str):
        return None

    async def get_history(limit: int = 20, status: str | None = None):
        return [{"id": "job-1", "ticker": "AAPL", "status": status or "completed"}]

    monkeypatch.setattr(analyse_router.storage, "create_job", create_job)
    monkeypatch.setattr(analyse_router.storage, "get_job", get_job)
    monkeypatch.setattr(history_router.storage, "get_history", get_history)

    async def noop_job(*args, **kwargs):
        return None

    monkeypatch.setattr(analyse_router, "_run_single_job", noop_job)
    monkeypatch.setattr(analyse_router, "_run_compare_job", noop_job)
    monkeypatch.setattr(analyse_router, "_run_portfolio_job", noop_job)


@pytest_asyncio.fixture
async def client(mock_storage):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health_200(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_root_returns_info(client):
    response = await client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "FinSight-AI"
    assert "POST /api/v1/analyse" in body["endpoints"]


@pytest.mark.asyncio
async def test_analyse_invalid_ticker_422(client):
    response = await client.post("/api/v1/analyse", json={"ticker": "AAP-L"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_analyse_valid_returns_job_id(client):
    response = await client.post("/api/v1/analyse", json={"ticker": "AAPL"})
    assert response.status_code == 200
    body = response.json()
    assert body["job_id"]
    assert body["status"] == "pending"


@pytest.mark.asyncio
async def test_status_unknown_404(client):
    response = await client.get("/api/v1/status/unknown")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_history_returns_list(client):
    response = await client.get("/api/v1/history")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
