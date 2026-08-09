import pytest
from pydantic import ValidationError

from src.utils.config import Settings


def test_settings_loads_with_required_env(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    settings = Settings(_env_file=None)
    assert settings.anthropic_api_key == "test-key"
    assert settings.log_level == "INFO"
    assert settings.api_port == 8000


def test_settings_raises_without_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
