import requests
import requests_mock

from tata_cliq_integration.auth import TokenManager
from tata_cliq_integration.config import TataCliqConfig


def make_config() -> TataCliqConfig:
    return TataCliqConfig(
        client_id="client",
        client_secret="secret",
        seller_id="seller",
        webhook_secret="whsec",
    )


def test_token_manager_fetches_and_caches_token() -> None:
    config = make_config()
    session = requests.Session()

    with requests_mock.Mocker(session=session) as mocker:
        mocker.post(
            config.auth_url,
            json={"access_token": "token123", "expires_in": 3600, "token_type": "Bearer"},
        )

        manager = TokenManager(config=config, session=session)
        first = manager.get_token()
        second = manager.get_token()

        assert first.token == "token123"
        assert second.token == "token123"
        assert len(mocker.request_history) == 1
