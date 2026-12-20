"""Erreurs structurees du service applicatif.

Un resultat de domaine valide mais musicalement incompatible n'est pas une
erreur 500 : c'est un RunResult. Les erreurs ci-dessous sont des erreurs de
contrat, d'etat ou de transport.
"""

from __future__ import annotations

from typing import Any


class AnaMuError(Exception):
    """Erreur stable, serialisable, avec code et details localises."""

    code: str = "internal_error"
    http_status: int = 500
    recoverable: bool = False

    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
        code: str | None = None,
        http_status: int | None = None,
        recoverable: bool | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details: dict[str, Any] = dict(details or {})
        if code is not None:
            self.code = code
        if http_status is not None:
            self.http_status = http_status
        if recoverable is not None:
            self.recoverable = recoverable

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
            "recoverable": self.recoverable,
        }


class ContractError(AnaMuError):
    code = "contract_invalid"
    http_status = 422
    recoverable = False


class ValidationFailed(AnaMuError):
    code = "validation_failed"
    http_status = 400
    recoverable = False


class NotFound(AnaMuError):
    code = "not_found"
    http_status = 404
    recoverable = False


class RevisionConflict(AnaMuError):
    code = "revision_conflict"
    http_status = 409
    recoverable = True

    def __init__(
        self,
        message: str,
        *,
        expected_revision_id: str,
        current_revision_id: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        merged = dict(details or {})
        merged.update(
            {
                "expected_revision_id": expected_revision_id,
                "current_revision_id": current_revision_id,
            }
        )
        super().__init__(message, details=merged, recoverable=True)
        self.expected_revision_id = expected_revision_id
        self.current_revision_id = current_revision_id


class LockViolation(AnaMuError):
    code = "lock_violation"
    http_status = 409
    recoverable = False


class PayloadTooLarge(AnaMuError):
    code = "payload_too_large"
    http_status = 413
    recoverable = False


class CapacityExceeded(AnaMuError):
    code = "capacity_exceeded"
    http_status = 429
    recoverable = True


class IdempotencyConflict(AnaMuError):
    code = "idempotency_conflict"
    http_status = 409
    recoverable = False


class OperationNotFound(NotFound):
    code = "operation_not_found"


class BudgetExceeded(AnaMuError):
    code = "budget_exceeded"
    http_status = 422
    recoverable = True


class UnauthorizedAccess(AnaMuError):
    code = "unauthorized"
    http_status = 403
    recoverable = False


def error_envelope(err: AnaMuError) -> dict[str, Any]:
    return {"error": err.to_dict()}
