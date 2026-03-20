"""Integration tests for API gateway."""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from fastapi import FastAPI

from ai_os.api.gateway import create_api, SessionManager


@pytest_asyncio.fixture
async def api_client():
    """Create API client for testing."""
    session_manager = SessionManager()
    app = create_api(session_manager=session_manager)

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.mark.asyncio
async def test_health_check(api_client):
    """Test health check endpoint."""
    response = await api_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.asyncio
async def test_create_session(api_client):
    """Test session creation."""
    response = await api_client.post("/sessions", json={
        "max_cost_usd": 5.0,
        "max_concurrent_tasks": 3,
        "ttl_seconds": 1800
    })
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert data["status"] == "active"
    assert data["cost_usd"] == 0.0


@pytest.mark.asyncio
async def test_get_session(api_client):
    """Test getting session details."""
    # Create session
    create_response = await api_client.post("/sessions", json={
        "max_cost_usd": 5.0,
        "max_concurrent_tasks": 3,
        "ttl_seconds": 1800
    })
    session_id = create_response.json()["session_id"]

    # Get session
    response = await api_client.get(f"/sessions/{session_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id


@pytest.mark.asyncio
async def test_close_session(api_client):
    """Test closing a session."""
    # Create session
    create_response = await api_client.post("/sessions", json={
        "max_cost_usd": 5.0,
        "max_concurrent_tasks": 3,
        "ttl_seconds": 1800
    })
    session_id = create_response.json()["session_id"]

    # Close session
    response = await api_client.delete(f"/sessions/{session_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "closed"


@pytest.mark.asyncio
async def test_list_tools(api_client):
    """Test listing available tools."""
    response = await api_client.get("/tools")
    assert response.status_code == 200
    data = response.json()
    # Should return empty list if no tool executor configured
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_nonexistent_session(api_client):
    """Test getting a nonexistent session."""
    response = await api_client.get("/sessions/nonexistent-id")
    assert response.status_code == 404
