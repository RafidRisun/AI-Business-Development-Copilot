from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.settings import settings
from app.main import app


@pytest.fixture
def api():
    assert settings.app_env == "test"
    with TestClient(
        app,
        headers={
            "Authorization": "Bearer " + settings.operator_token.get_secret_value()
        },
    ) as client:
        client.tag = "checkout_regression_" + uuid4().hex[:10]
        yield client
