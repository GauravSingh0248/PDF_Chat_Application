import pytest
from unittest.mock import MagicMock, patch

from app.core.dependencies import get_current_user_id
from app.core.exceptions import TemporaryAuthDisabledException


@pytest.mark.asyncio
async def test_dev_user_dependency():
    request = MagicMock()
    request.state = MagicMock()

    with patch("app.core.dependencies.get_settings") as settings:
        settings.return_value.is_production = False
        settings.return_value.dev_user_id = "dev-user-001"
        user_id = await get_current_user_id(request)

    assert user_id == "dev-user-001"
    assert request.state.user_id == "dev-user-001"


@pytest.mark.asyncio
async def test_production_blocks_temporary_auth():
    request = MagicMock()
    request.state = MagicMock()

    with patch("app.core.dependencies.get_settings") as settings:
        settings.return_value.is_production = True
        settings.return_value.dev_user_id = "dev-user-001"
        with pytest.raises(TemporaryAuthDisabledException):
            await get_current_user_id(request)
