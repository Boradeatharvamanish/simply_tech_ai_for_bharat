"""
Notification service for email and in-app notifications.

This module provides functionality for managing notifications including:
- Storing notifications in DynamoDB
- Retrieving user notifications
- Marking notifications as read
- Filtering by read/unread status
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4
import boto3
from botocore.exceptions import ClientError

from src.shared.config import settings
from src.shared.logger import get_logger
from src.shared.error_handling import ExternalServiceError, ValidationError

logger = get_logger(__name__)


class NotificationService:
    """Service for managing notifications."""
    
    def __init__(self):
        """Initialize notification service."""
        self.dynamodb = boto3.resource('dynamodb', region_name=settings.aws_region)
        self.table_name = "Notifications"
        self.table = self.dynamodb.Table(self.table_name)
    
    def create_notification(
        self,
        user_id: str,
        notification_type: str,
        title: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a new notification.
        
        Args:
            user_id: ID of the user to notify
            notification_type: Type of notification (assignment_created, campaign_lifecycle, deadline_reminder, etc.)
            title: Notification title
            message: Notification message
            metadata: Optional metadata (campaign_id, assignment_id, etc.)
        
        Returns:
            Created notification
        
        Raises:
            ValidationError: If required fields are missing
            ExternalServiceError: If database operation fails
        """
        if not user_id or not notification_type or not title or not message:
            raise ValidationError("user_id, notification_type, title, and message are required")
        
        notification_id = str(uuid4())
        timestamp = datetime.utcnow().isoformat()
        
        notification = {
            "notification_id": notification_id,
            "user_id": user_id,
            "notification_type": notification_type,
            "title": title,
            "message": message,
            "metadata": metadata or {},
            "read": False,
            "created_at": timestamp,
            "read_at": None
        }
        
        try:
            self.table.put_item(Item=notification)
            logger.info(f"Created notification {notification_id} for user {user_id}")
            return notification
        except Exception as e:
            logger.error(f"Failed to create notification: {str(e)}")
            raise ExternalServiceError("DynamoDB", f"Failed to create notification: {str(e)}")
    
    def get_user_notifications(
        self,
        user_id: str,
        unread_only: bool = False,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get notifications for a user.
        
        Args:
            user_id: ID of the user
            unread_only: If True, return only unread notifications
            limit: Maximum number of notifications to return
        
        Returns:
            List of notifications sorted by timestamp (newest first)
        
        Raises:
            ValidationError: If user_id is missing
            ExternalServiceError: If database operation fails
        """
        if not user_id:
            raise ValidationError("user_id is required")
        
        try:
            # Query notifications by user_id using GSI
            response = self.table.query(
                IndexName="user-index",
                KeyConditionExpression="user_id = :user_id",
                ExpressionAttributeValues={":user_id": user_id},
                ScanIndexForward=False,  # Sort descending (newest first)
                Limit=limit
            )
            
            notifications = response.get("Items", [])
            
            # Filter by read status if requested
            if unread_only:
                notifications = [n for n in notifications if not n.get("read", False)]
            
            logger.info(f"Retrieved {len(notifications)} notifications for user {user_id}")
            return notifications
            
        except Exception as e:
            logger.error(f"Failed to get notifications for user {user_id}: {str(e)}")
            raise ExternalServiceError("DynamoDB", f"Failed to get notifications: {str(e)}")
    
    def mark_notification_read(self, notification_id: str, user_id: str) -> Dict[str, Any]:
        """
        Mark a notification as read.
        
        Args:
            notification_id: ID of the notification
            user_id: ID of the user (for validation)
        
        Returns:
            Updated notification
        
        Raises:
            ValidationError: If notification_id or user_id is missing
            ExternalServiceError: If database operation fails
        """
        if not notification_id or not user_id:
            raise ValidationError("notification_id and user_id are required")
        
        timestamp = datetime.utcnow().isoformat()
        
        try:
            response = self.table.update_item(
                Key={"notification_id": notification_id},
                UpdateExpression="SET #read = :read, read_at = :read_at",
                ConditionExpression="user_id = :user_id",
                ExpressionAttributeNames={"#read": "read"},
                ExpressionAttributeValues={
                    ":read": True,
                    ":read_at": timestamp,
                    ":user_id": user_id
                },
                ReturnValues="ALL_NEW"
            )
            
            notification = response.get("Attributes", {})
            logger.info(f"Marked notification {notification_id} as read")
            return notification
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'ConditionalCheckFailedException':
                logger.error(f"Notification {notification_id} not found or user_id mismatch")
                raise ValidationError("Notification not found or access denied")
            else:
                logger.error(f"Failed to mark notification as read: {str(e)}")
                raise ExternalServiceError("DynamoDB", f"Failed to mark notification as read: {str(e)}")
        except Exception as e:
            logger.error(f"Failed to mark notification as read: {str(e)}")
            raise ExternalServiceError("DynamoDB", f"Failed to mark notification as read: {str(e)}")
    
    def send_assignment_notification(
        self,
        assignment: Dict[str, Any],
        recipient_id: str,
        notification_type: str
    ) -> Dict[str, Any]:
        """
        Send notification about assignment event.
        
        Args:
            assignment: Assignment data
            recipient_id: ID of the recipient (creator or brand)
            notification_type: Type of notification (assignment_created, assignment_accepted, etc.)
        
        Returns:
            Created notification
        """
        # Build notification message based on type
        messages = {
            "assignment_created": {
                "title": "New Assignment",
                "message": f"You have a new assignment from {assignment.get('brand_name', 'a brand')}"
            },
            "assignment_accepted": {
                "title": "Assignment Accepted",
                "message": f"Creator accepted your assignment: {assignment.get('brief', '')[:50]}..."
            },
            "assignment_submitted": {
                "title": "Assignment Submitted",
                "message": f"Creator submitted deliverables for: {assignment.get('brief', '')[:50]}..."
            },
            "assignment_completed": {
                "title": "Assignment Completed",
                "message": f"Assignment marked complete: {assignment.get('brief', '')[:50]}..."
            }
        }
        
        notification_data = messages.get(notification_type, {
            "title": "Assignment Update",
            "message": "Your assignment has been updated"
        })
        
        metadata = {
            "assignment_id": assignment.get("assignment_id"),
            "campaign_id": assignment.get("campaign_id"),
            "brand_id": assignment.get("brand_id"),
            "creator_id": assignment.get("creator_id")
        }
        
        return self.create_notification(
            user_id=recipient_id,
            notification_type=notification_type,
            title=notification_data["title"],
            message=notification_data["message"],
            metadata=metadata
        )
    
    def send_campaign_lifecycle_notification(
        self,
        campaign: Dict[str, Any],
        creator_ids: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Send notification about campaign lifecycle change.
        
        Args:
            campaign: Campaign data
            creator_ids: List of creator IDs to notify
        
        Returns:
            List of created notifications
        """
        lifecycle_stage = campaign.get("lifecycle_stage", "")
        
        # Build message based on lifecycle stage
        if lifecycle_stage == "peak":
            title = "Campaign Trending!"
            message = f"Campaign '{campaign.get('campaign_name')}' is trending! Act now for best visibility."
        elif lifecycle_stage == "declining":
            title = "Campaign Ending Soon"
            message = f"Campaign '{campaign.get('campaign_name')}' is ending soon - complete assignments."
        else:
            title = "Campaign Update"
            message = f"Campaign '{campaign.get('campaign_name')}' has been updated."
        
        metadata = {
            "campaign_id": campaign.get("campaign_id"),
            "brand_id": campaign.get("brand_id"),
            "lifecycle_stage": lifecycle_stage
        }
        
        notifications = []
        for creator_id in creator_ids:
            try:
                notification = self.create_notification(
                    user_id=creator_id,
                    notification_type="campaign_lifecycle",
                    title=title,
                    message=message,
                    metadata=metadata
                )
                notifications.append(notification)
            except Exception as e:
                logger.error(f"Failed to send notification to creator {creator_id}: {str(e)}")
        
        logger.info(f"Sent {len(notifications)} campaign lifecycle notifications")
        return notifications
    
    def send_deadline_reminder(
        self,
        assignment: Dict[str, Any],
        hours_remaining: int
    ) -> Dict[str, Any]:
        """
        Send deadline reminder notification.
        
        Args:
            assignment: Assignment data
            hours_remaining: Hours remaining until deadline
        
        Returns:
            Created notification
        """
        creator_id = assignment.get("creator_id")
        
        title = "Assignment Deadline Reminder"
        message = f"Assignment deadline in {hours_remaining} hours: {assignment.get('brief', '')[:50]}..."
        
        metadata = {
            "assignment_id": assignment.get("assignment_id"),
            "campaign_id": assignment.get("campaign_id"),
            "brand_id": assignment.get("brand_id"),
            "deadline": assignment.get("deadline"),
            "hours_remaining": hours_remaining
        }
        
        return self.create_notification(
            user_id=creator_id,
            notification_type="deadline_reminder",
            title=title,
            message=message,
            metadata=metadata
        )


# Singleton instance
_notification_service = None


def get_notification_service() -> NotificationService:
    """
    Get singleton notification service instance.
    
    Returns:
        NotificationService instance
    """
    global _notification_service
    if _notification_service is None:
        _notification_service = NotificationService()
    return _notification_service
