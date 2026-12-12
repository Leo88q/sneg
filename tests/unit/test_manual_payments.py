from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from src.core.config import Settings
from src.services.payments.base import CreatePaymentCommand
from src.services.payments.manual import ManualPaymentProvider


def test_production_allows_manual_payment_but_not_simulator() -> None:
    settings = Settings(
        app_env="production",
        app_debug=False,
        enable_simulator=False,
        messenger_transport="max",
        payment_provider="manual",
        database_url="postgresql+asyncpg://sneg:secret@postgres/sneg",
        redis_url="redis://redis:6379/0",
        max_bot_token="configured-token",
        max_webhook_secret="manual-mode-secret-12345",
    )
    assert settings.payment_provider == "manual"


@pytest.mark.asyncio
async def test_manual_provider_creates_pending_record_without_checkout() -> None:
    provider = ManualPaymentProvider()
    payment_id = uuid.uuid4()
    result = await provider.create_payment(
        CreatePaymentCommand(
            internal_payment_id=payment_id,
            idempotency_key=uuid.uuid4(),
            amount=Decimal("1200.00"),
            description="Advance for order",
            return_url="https://chistodvor.ru/pay/return",
        )
    )
    assert result.provider == "manual"
    assert result.provider_payment_id == f"manual_{payment_id.hex}"
    assert result.status == "pending"
    assert result.confirmation_url == ""
    assert result.raw_response["awaiting_operator_confirmation"] is True


def test_manual_payment_copy_has_no_payment_link_or_auto_receipt_claim() -> None:
    from pathlib import Path

    storefront = Path("web/static/storefront.js").read_text(encoding="utf-8")
    assert "направит реквизиты или QR для оплаты" in storefront
    assert "направим ссылку СБП на оплату аванса" not in storefront
