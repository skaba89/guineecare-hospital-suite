from fastapi import Response
from unittest.mock import Mock

from app.modules.observability.routes import health_ready
from app.core import redis


def test_configured_redis_unavailable_blocks_readiness(monkeypatch):
    monkeypatch.setattr(redis, "REDIS_URL", "redis://ci.invalid:6379/0")
    monkeypatch.setattr(redis, "get_redis_client", lambda: None)
    response = Response()
    result = health_ready(response, Mock())
    assert response.status_code == 503
    assert result["checks"]["redis"] == "fail"
    assert result["status"] == "degraded"


def test_readiness_does_not_expose_database_exception(monkeypatch):
    monkeypatch.setattr(redis, "REDIS_URL", "")
    db = Mock()
    db.execute.side_effect = RuntimeError("synthetic-secret")
    response = Response()
    result = health_ready(response, db)
    assert response.status_code == 503
    assert result["checks"]["database"] == "fail"
    assert "synthetic-secret" not in str(result)
