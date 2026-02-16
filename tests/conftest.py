"""
Shared test fixtures for mk-srv-apification.

Strategy:
- Mock Google Cloud Secret Manager at module level (before any app import)
- Mock database engine (no real DB connection in CI)
- Mock RBAC filters via dependency_overrides
- Use httpx.AsyncClient with ASGITransport for async tests

IMPORTANT: All mocking of google.cloud and database must happen BEFORE
importing anything from `app`, because database.py calls get_secrets()
at module level during import.
"""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ============================================================================
# 1. ENVIRONMENT SETUP (before any app imports)
# ============================================================================
os.environ["ENVIRONMENT"] = "development"
os.environ["GOOGLE_CLOUD_PROJECT"] = "test-project"

# ============================================================================
# 2. MOCK GOOGLE CLOUD SECRET MANAGER (before any app imports)
# ============================================================================
# The app's import chain: app.__init__ -> app.main -> app.core -> database.py
# database.py calls get_secrets() at module level, which calls SecretManager.__init__
# which creates a secretmanager.SecretManagerServiceClient()
# We must mock the client BEFORE any app import.

# Create a mock Secret Manager client
_mock_sm_client = MagicMock()

# Mock the access_secret_version to return test values
_secret_values = {
    "mysql-user": "test_user",
    "mysql-password": "test_pass",
    "mysql-host": "localhost",
    "mysql-port": "3306",
    "mysql-database": "test_db",
    "mysql-charset": "utf8mb4",
}


def _mock_access_secret_version(request):
    """Return mock secret values based on the secret name."""
    secret_name = request.get("name", "") if isinstance(request, dict) else str(request)
    mock_response = MagicMock()
    # Match the last meaningful part of the secret name
    for key, value in _secret_values.items():
        if key in secret_name:
            mock_response.payload.data.decode.return_value = value
            return mock_response
    # Default fallback
    mock_response.payload.data.decode.return_value = "mock_value"
    return mock_response


_mock_sm_client.access_secret_version = _mock_access_secret_version

# Patch the SecretManagerServiceClient constructor
_sm_patcher = patch(
    "google.cloud.secretmanager.SecretManagerServiceClient",
    return_value=_mock_sm_client,
)
_sm_patcher.start()

# ============================================================================
# 3. MOCK ASYNC DATABASE ENGINE (before any app imports)
# ============================================================================
# database.py creates an async engine at module level with create_async_engine()
# We need to mock this to prevent real DB connections.

_mock_engine = MagicMock()
_mock_engine.dispose = AsyncMock()

# Mock engine.connect() to return an async context manager
_mock_conn = AsyncMock()
_mock_conn.execute = AsyncMock(return_value=MagicMock(scalar=MagicMock(return_value=1)))
_mock_engine.connect = MagicMock(return_value=_mock_conn)

# Mock async_sessionmaker to return mock sessions
_mock_session_factory = MagicMock()

_engine_patcher = patch(
    "sqlalchemy.ext.asyncio.create_async_engine",
    return_value=_mock_engine,
)
_session_patcher = patch(
    "sqlalchemy.ext.asyncio.async_sessionmaker",
    return_value=_mock_session_factory,
)
_engine_patcher.start()
_session_patcher.start()

# Also mock Google Cloud Logging to prevent any GCP calls
import contextlib

_logging_patcher = patch("google.cloud.logging.Client", MagicMock())
with contextlib.suppress(Exception):
    _logging_patcher.start()

# ============================================================================
# 4. NOW import the app (after all mocking)
# ============================================================================
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.database import get_db  # noqa: E402
from app.core.rbac import extract_rbac_filters  # noqa: E402
from app.main import app  # noqa: E402

# ============================================================================
# 5. SAMPLE DATA
# ============================================================================

SAMPLE_RBAC_FILTERS = {
    "username": "test.user",
    "role_name": "PROMOTOR",
    "hierarchy_level": 8,
    "data_scope": "personal_clients",
    "geographic_scope": "single_branch",
    "filter_type": "personal",
    "sucursal_id": 1,
    "distribuidor_id": 1,
}


# ============================================================================
# 6. FIXTURES
# ============================================================================


@pytest.fixture
def sample_rbac_filters():
    """Return sample RBAC filters dict."""
    return SAMPLE_RBAC_FILTERS.copy()


@pytest.fixture
def mock_db_session():
    """Create a mock AsyncSession."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    return session


@pytest.fixture
async def client(mock_db_session):
    """
    Async test client with mocked DB and RBAC dependencies.

    Uses httpx.AsyncClient with ASGITransport for proper async support.
    """

    async def override_get_db():
        yield mock_db_session

    async def override_extract_rbac_filters():
        return SAMPLE_RBAC_FILTERS.copy()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[extract_rbac_filters] = override_extract_rbac_filters

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def client_no_rbac(mock_db_session):
    """
    Async test client with DB mock but WITHOUT RBAC override.

    Useful for testing RBAC header requirement.
    """

    async def override_get_db():
        yield mock_db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
