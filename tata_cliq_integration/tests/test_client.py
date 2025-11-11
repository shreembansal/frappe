import requests
import requests_mock
import pytest

from tata_cliq_integration.client import TataCliqClient
from tata_cliq_integration.config import TataCliqConfig
from tata_cliq_integration.exceptions import APIError


def make_config() -> TataCliqConfig:
    return TataCliqConfig(
        client_id="client",
        client_secret="secret",
        seller_id="seller",
        webhook_secret="whsec",
    )


def test_get_orders_success():
    config = make_config()
    session = requests.Session()

    with requests_mock.Mocker(session=session) as mocker:
        mocker.post(
            config.auth_url,
            json={"access_token": "token123", "expires_in": 3600},
        )
        mocker.get(
            f"{config.api_base_url}/v1/orders",
            json={"orders": [{"order_id": "123", "status": "CREATED"}]},
        )

        client = TataCliqClient(config=config, session=session)
        response = client.get_orders()
        assert response["orders"][0]["order_id"] == "123"


def test_get_orders_retries_and_raises():
    config = make_config()
    session = requests.Session()
    config.max_retries = 1

    with requests_mock.Mocker(session=session) as mocker:
        mocker.post(
            config.auth_url,
            json={"access_token": "token123", "expires_in": 3600},
        )
        mocker.get(
            f"{config.api_base_url}/v1/orders",
            status_code=500,
            json={"message": "Server error"},
        )

        client = TataCliqClient(config=config, session=session)
        with pytest.raises(APIError):
            client.get_orders()
