"""Uniform API error shape: {"error": {"code", "message", "fields"}}."""
from rest_framework import status
from rest_framework.exceptions import APIException, NotAuthenticated, ValidationError
from rest_framework.views import exception_handler as drf_exception_handler


class ApiError(APIException):
    """Domain error with a stable, machine-readable code."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "BAD_REQUEST"

    def __init__(self, code: str, message: str, status_code: int | None = None):
        if status_code is not None:
            self.status_code = status_code
        super().__init__(detail=message, code=code)
        self.api_code = code
        self.message = message


_STATUS_CODES = {
    401: "NOT_AUTHENTICATED",
    403: "PERMISSION_DENIED",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    429: "THROTTLED",
}


def exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # unhandled -> Django 500 (never leak details)

    fields: dict = {}
    if isinstance(exc, ApiError):
        code, message = exc.api_code, exc.message
    elif isinstance(exc, ValidationError):
        code, message = "VALIDATION_ERROR", "The request could not be processed."
        fields = response.data if isinstance(response.data, dict) else {"non_field_errors": response.data}
    elif isinstance(exc, NotAuthenticated):
        code, message = "NOT_AUTHENTICATED", "Authentication is required."
    else:
        code = _STATUS_CODES.get(response.status_code, "ERROR")
        message = str(getattr(exc, "detail", "Request failed."))

    response.data = {"error": {"code": code, "message": message, "fields": fields}}
    return response
