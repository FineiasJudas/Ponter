"""Formato único de erro: {"error": {"code": "...", "message": "..."}}."""
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler as drf_handler

DEFAULT_CODES = {400: "BAD_REQUEST", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED",
                 413: "FILE_TOO_LARGE", 415: "UNSUPPORTED_MEDIA_TYPE", 422: "INVALID_MAPPING", 502: "SOURCE_UNAVAILABLE"}


class ApiError(APIException):
    def __init__(self, status_code: int, code: str, message: str, **extra):
        super().__init__(detail=message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.extra = extra


def exception_handler(exc, context):
    response = drf_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, ApiError):
        body = {"code": exc.code, "message": exc.message, **exc.extra}
    else:
        body = {"code": DEFAULT_CODES.get(response.status_code, "ERROR"), "message": str(exc.detail)}
    response.data = {"error": body}
    return response
