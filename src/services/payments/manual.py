"""Operator-verified bank-transfer payment flow with no checkout integration."""

from __future__ import annotations

from src.core.exceptions import InvalidStateTransitionError
from src.services.payments.base import (
    CreatePaymentCommand,
    CreateRefundCommand,
    PaymentResult,
    PaymentStatusResult,
    RefundResult,
    WebhookPaymentEvent,
)


class ManualPaymentProvider:
    """Create pending payment records; an authorized operator verifies settlement manually.

    This adapter never initiates a bank transfer, creates a payment link, or marks a
    transaction successful automatically. Manual refunds also require an operator.
    """

    provider_name = "manual"

    async def create_payment(self, cmd: CreatePaymentCommand) -> PaymentResult:
        return PaymentResult(
            provider=self.provider_name,
            provider_payment_id=f"manual_{cmd.internal_payment_id.hex}",
            status="pending",
            confirmation_url="",
            raw_response={
                "mode": "operator_verified_bank_transfer",
                "awaiting_operator_confirmation": True,
            },
        )

    async def get_payment(self, provider_payment_id: str) -> PaymentStatusResult:
        raise InvalidStateTransitionError(
            "Ручной перевод не проверяется автоматически. Сверьте поступление в кабинете банка."
        )

    async def create_refund(self, cmd: CreateRefundCommand) -> RefundResult:
        raise InvalidStateTransitionError(
            "Автоматический возврат для ручного перевода недоступен. "
            "Выполните и сверьте возврат через банк согласно договору и закону."
        )

    def verify_webhook_ip(self, client_ip: str) -> bool:
        return False

    def parse_webhook(self, body: dict[str, object]) -> WebhookPaymentEvent:
        raise InvalidStateTransitionError("Вебхук провайдера для ручных переводов не используется")

    async def close(self) -> None:
        return None
