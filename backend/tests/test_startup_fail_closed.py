from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
import app.main as main


def test_invalid_configuration_prevents_startup(monkeypatch):
    monkeypatch.setattr(main, "validate_settings", Mock(side_effect=RuntimeError("invalid configuration")))
    initialize = Mock()
    monkeypatch.setattr(main, "init_db", initialize)
    with pytest.raises(RuntimeError, match="invalid configuration"):
        with TestClient(main.app):
            pass
    initialize.assert_not_called()


def test_production_database_failure_prevents_startup(monkeypatch):
    monkeypatch.setattr(main.settings, "environment", "production")
    monkeypatch.setattr(main, "validate_settings", Mock())
    monkeypatch.setattr(main, "init_db", Mock(side_effect=RuntimeError("database unavailable")))
    with pytest.raises(RuntimeError, match="database unavailable"):
        with TestClient(main.app):
            pass
