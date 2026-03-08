"""
Lambda handler for notification endpoints.

This module provides API endpoints for retrieving and managing notifications.
"""
from fastapi import FastAPI, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from src.shared.notification_service import get_notification_service
from src.shared.error_handling import ValidationError, ExternalServiceError, handle_exception
from src.shared.logger import get_logger
from src.shared.config import settings

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Creator-Brand Platform - Notification API",
    description="Notification management endpoints",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Response Models
class NotificationResponse(BaseModel):
    """Single notification response."""
    notification_id: str
    user_id: str
    notification_type: str
    title: str
    message: str
    metadata: Dict[str, Any]
    read: bool
    created_at: str
    read_at: Optional[str] = None


class NotificationsListResponse(BaseModel):
    """List of notifications response."""
    notifications: List[NotificationResponse]
    count: int
    unread_count: int


class MarkReadResponse(BaseModel):
    """Mark notification as read response."""
    success: bool
    notification: NotificationResponse


# API Endpoints
@app.get("/notifications/{user_id}", response_model=NotificationsListResponse)
async def get_notifications(
    user_id: str,
    unread_only: bool = Query(False, description="Return only unread notifications"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of notifications to return")
):
    """
    Get user's notifications.
    
    Retrieves notifications for a user, optionally filtered by read status.
    Notifications are sorted by timestamp (newest first).
    
    **Validates: Requirements 9.1, 9.2**
    
    Args:
        user_id: ID of the user
        unread_only: If True, return only unread notifications
        limit: Maximum number of notifications to return (1-100)
    
    Returns:
        List of notifications with counts
    
    Raises:
        HTTPException: If retrieval fails
    """
    logger.info(f"Get notifications request for user: {user_id}, unread_only: {unread_only}")
    
    try:
        notification_service = get_notification_service()
        
        # Get all notifications (up to limit)
        all_notifications = notification_service.get_user_notifications(
            user_id=user_id,
            unread_only=False,
            limit=limit
        )
        
        # Calculate unread count
        unread_count = sum(1 for n in all_notifications if not n.get("read", False))
        
        # Filter if requested
        if unread_only:
            notifications = [n for n in all_notifications if not n.get("read", False)]
        else:
            notifications = all_notifications
        
        logger.info(f"Retrieved {len(notifications)} notifications for user {user_id}")
        
        return {
            "notifications": notifications,
            "count": len(notifications),
            "unread_count": unread_count
        }
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to get notifications: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error getting notifications: {str(e)}")
        raise handle_exception(e)


@app.put("/notifications/{notification_id}/read", response_model=MarkReadResponse)
async def mark_notification_read(
    notification_id: str,
    user_id: str = Query(..., description="ID of the user (for validation)")
):
    """
    Mark notification as read.
    
    Updates the notification's read status and records the timestamp.
    
    **Validates: Requirements 25.2, 25.3**
    
    Args:
        notification_id: ID of the notification to mark as read
        user_id: ID of the user (for validation)
    
    Returns:
        Success status and updated notification
    
    Raises:
        HTTPException: If update fails or notification not found
    """
    logger.info(f"Mark notification {notification_id} as read for user {user_id}")
    
    try:
        notification_service = get_notification_service()
        
        notification = notification_service.mark_notification_read(
            notification_id=notification_id,
            user_id=user_id
        )
        
        logger.info(f"Notification {notification_id} marked as read")
        
        return {
            "success": True,
            "notification": notification
        }
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to mark notification as read: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error marking notification as read: {str(e)}")
        raise handle_exception(e)


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "notifications",
        "version": "1.0.0"
    }


# Lambda handler
handler = Mangum(app, lifespan="off")
