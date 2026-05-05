import pytest
from src.core.config import Settings


class TestConfig:
    def test_default_settings(self):
        settings = Settings()
        assert settings.MAX_TOKENS == 2000
        assert settings.MODEL_NAME == "qwen-max"
        assert settings.REDIS_CACHE_TTL == 3600

    def test_settings_from_env(self, monkeypatch):
        monkeypatch.setenv("MAX_TOKENS", "3000")
        monkeypatch.setenv("MODEL_NAME", "qwen-vl-plus")

        settings = Settings()
        assert settings.MAX_TOKENS == 3000
        assert settings.MODEL_NAME == "qwen-vl-plus"
