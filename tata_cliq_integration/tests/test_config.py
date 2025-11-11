import os

import pytest

from tata_cliq_integration.config import TataCliqConfig
from tata_cliq_integration.exceptions import ConfigurationError


def test_config_from_env_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TATA_CLIQ_CLIENT_ID", "client")
    monkeypatch.setenv("TATA_CLIQ_CLIENT_SECRET", "secret")
    monkeypatch.setenv("TATA_CLIQ_SELLER_ID", "seller")
    config = TataCliqConfig.from_env()
    assert config.client_id == "client"
    assert config.seller_id == "seller"


def test_config_missing_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TATA_CLIQ_CLIENT_ID", raising=False)
    monkeypatch.delenv("TATA_CLIQ_CLIENT_SECRET", raising=False)
    monkeypatch.delenv("TATA_CLIQ_SELLER_ID", raising=False)

    with pytest.raises(ConfigurationError):
        TataCliqConfig.from_env()
