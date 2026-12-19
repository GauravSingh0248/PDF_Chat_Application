"""Shared FastAPI dependencies.

Authentication is intentionally postponed. This module provides a temporary
development-only user identity that can later be replaced with JWT auth.
"""

from __future__ import annotations

import logging

from fastapi import Request

from app.core.config import get_settings
from app.core.exceptions import TemporaryAuthDisabledException


logger = logging.getLogger(__name__)


async def get_current_user_id(request: Request) -> str:
    """
    Return the current user id.

    Development: uses DEV_USER_ID from settings.
    Production: temporary auth is disabled — replace with JWT later.
    Never trust a user_id supplied by the frontend.
    """

    settings = get_settings()

    if settings.is_production:
        logger.error(
            "Temporary development user dependency invoked in production environment"
        )
        raise TemporaryAuthDisabledException()

    user_id = settings.dev_user_id
    if not user_id:
        raise TemporaryAuthDisabledException(
            "DEV_USER_ID is not configured for development authentication."
        )

    # Attach for downstream logging without trusting client input.
    request.state.user_id = user_id
    return user_id
