"""
🚨 Global Error Handling & Exception Management
Provides consistent error responses across all endpoints
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from core.logging_config import logger_api
from core.schemas import ErrorResponse
import traceback


class APIException(Exception):
    """Base exception for API errors"""
    def __init__(self, message: str, code: int = 500, detail: str = None):
        self.message = message
        self.code = code
        self.detail = detail
        super().__init__(self.message)


class NotFoundError(APIException):
    """404 Not Found"""
    def __init__(self, message: str = "Resource not found", detail: str = None):
        super().__init__(message, 404, detail)


class BadRequestError(APIException):
    """400 Bad Request"""
    def __init__(self, message: str = "Bad request", detail: str = None):
        super().__init__(message, 400, detail)


class ConflictError(APIException):
    """409 Conflict"""
    def __init__(self, message: str = "Resource conflict", detail: str = None):
        super().__init__(message, 409, detail)


class RateLimitError(APIException):
    """429 Too Many Requests"""
    def __init__(self, message: str = "Rate limit exceeded", detail: str = None):
        super().__init__(message, 429, detail)


class InternalServerError(APIException):
    """500 Internal Server Error"""
    def __init__(self, message: str = "Internal server error", detail: str = None):
        super().__init__(message, 500, detail)


async def api_exception_handler(request: Request, exc: APIException):
    """Handle custom API exceptions"""
    logger_api.error(f"API Exception: {exc.message} (Code: {exc.code})")
    
    return JSONResponse(
        status_code=exc.code,
        content={
            "status": "error",
            "code": exc.code,
            "message": exc.message,
            "detail": exc.detail,
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(x) for x in error["loc"][1:]),
            "message": error["msg"],
            "type": error["type"],
        })
    
    logger_api.warning(f"Validation Error: {request.url} - {errors}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "status": "error",
            "code": 422,
            "message": "Validation error",
            "errors": errors,
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    """Handle database exceptions"""
    logger_api.error(f"Database Error: {str(exc)}")
    logger_api.debug(traceback.format_exc())
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "code": 500,
            "message": "Database error",
            "detail": "An error occurred while processing your request",
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger_api.error(f"Unexpected Error: {str(exc)}")
    logger_api.debug(traceback.format_exc())
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "code": 500,
            "message": "Internal server error",
            "detail": "An unexpected error occurred",
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


def register_error_handlers(app):
    """Register all error handlers with the FastAPI app"""
    app.add_exception_handler(APIException, api_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
