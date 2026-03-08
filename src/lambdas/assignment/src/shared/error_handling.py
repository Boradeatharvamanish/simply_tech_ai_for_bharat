"""
Error handling utilities and custom exceptions.
"""
from typing import Optional, Dict, Any
from fastapi import HTTPException, status
from botocore.exceptions import ClientError
from .logger import get_logger

logger = get_logger(__name__)


class PlatformException(Exception):
    """Base exception for platform errors."""
    
    def __init__(self, message: str, status_code: int = 500, details: Optional[Dict[str, Any]] = None):
        """
        Initialize platform exception.
        
        Args:
            message: Error message
            status_code: HTTP status code
            details: Additional error details
        """
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(PlatformException):
    """Validation error exception."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, status.HTTP_400_BAD_REQUEST, details)


class NotFoundError(PlatformException):
    """Resource not found exception."""
    
    def __init__(self, resource: str, resource_id: str):
        message = f"{resource} with id {resource_id} not found"
        super().__init__(message, status.HTTP_404_NOT_FOUND)


class AuthenticationError(PlatformException):
    """Authentication error exception."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, status.HTTP_401_UNAUTHORIZED)


class AuthorizationError(PlatformException):
    """Authorization error exception."""
    
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message, status.HTTP_403_FORBIDDEN)


class ExternalServiceError(PlatformException):
    """External service error exception."""
    
    def __init__(self, service: str, message: str):
        full_message = f"Error calling {service}: {message}"
        super().__init__(full_message, status.HTTP_503_SERVICE_UNAVAILABLE)


def handle_exception(e: Exception) -> HTTPException:
    """
    Convert exception to HTTPException.
    
    Args:
        e: Exception to handle
    
    Returns:
        HTTPException with appropriate status code and message
    """
    if isinstance(e, PlatformException):
        logger.error(
            f"Platform exception: {e.message}",
            status_code=e.status_code,
            details=e.details
        )
        return HTTPException(
            status_code=e.status_code,
            detail={
                "message": e.message,
                "details": e.details
            }
        )
    else:
        logger.error(f"Unhandled exception: {str(e)}", exception_type=type(e).__name__)
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "message": "Internal server error",
                "details": {}
            }
        )


def validate_required_fields(data: Dict[str, Any], required_fields: list[str]) -> None:
    """
    Validate that required fields are present in data.
    
    Args:
        data: Data dictionary to validate
        required_fields: List of required field names
    
    Raises:
        ValidationError: If any required field is missing
    """
    missing_fields = [field for field in required_fields if field not in data or data[field] is None]
    
    if missing_fields:
        raise ValidationError(
            f"Missing required fields: {', '.join(missing_fields)}",
            details={"missing_fields": missing_fields}
        )


def validate_field_type(data: Dict[str, Any], field: str, expected_type: type) -> None:
    """
    Validate that a field has the expected type.
    
    Args:
        data: Data dictionary to validate
        field: Field name to check
        expected_type: Expected type
    
    Raises:
        ValidationError: If field type doesn't match
    """
    if field in data and not isinstance(data[field], expected_type):
        raise ValidationError(
            f"Field '{field}' must be of type {expected_type.__name__}",
            details={"field": field, "expected_type": expected_type.__name__, "actual_type": type(data[field]).__name__}
        )


def handle_aws_error(error: ClientError, operation: str) -> None:
    """
    Handle AWS ClientError and raise appropriate exception.
    
    Args:
        error: AWS ClientError exception
        operation: Description of the operation that failed
    
    Raises:
        ExternalServiceError: For AWS service errors
    """
    error_code = error.response['Error']['Code']
    error_message = error.response['Error']['Message']
    
    logger.error(
        f"AWS error during {operation}",
        error_code=error_code,
        error_message=error_message
    )
    
    raise ExternalServiceError(
        service="AWS",
        message=f"Failed to {operation}: {error_message}"
    )
