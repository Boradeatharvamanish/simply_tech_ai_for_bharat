"""
Lambda handler for assignment management endpoints.

This module provides API endpoints for brand assignment creation, status updates,
creator assignment retrieval, and content calendar management.
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timedelta, timezone
import uuid

from src.shared.dynamodb_utils import db_client
from src.shared.error_handling import ValidationError, ExternalServiceError, handle_exception
from src.shared.logger import get_logger
from src.shared.config import settings

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Creator-Brand Platform - Assignment API",
    description="Assignment management and content calendar endpoints",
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


# Request/Response Models
class CreateAssignmentRequest(BaseModel):
    """Request to create a new assignment."""
    brand_id: str = Field(..., description="Brand UUID")
    creator_id: str = Field(..., description="Creator UUID")
    campaign_id: str = Field(..., description="Campaign UUID")
    brief: str = Field(..., min_length=10, description="Assignment brief")
    deliverables: List[str] = Field(..., min_items=1, description="List of deliverables")
    deadline: str = Field(..., description="Deadline in ISO 8601 format")


class AssignmentResponse(BaseModel):
    """Assignment details response."""
    assignment_id: str
    brand_id: str
    creator_id: str
    campaign_id: str
    campaign_name: Optional[str] = None
    brand_name: Optional[str] = None
    brief: str
    deliverables: List[str]
    deadline: str
    status: str
    brand_decision: Optional[str] = None
    decision_feedback: Optional[str] = None
    created_at: str
    accepted_at: Optional[str] = None
    submitted_at: Optional[str] = None
    completed_at: Optional[str] = None


class UpdateStatusRequest(BaseModel):
    """Request to update assignment status."""
    status: str = Field(..., description="New status: pending, accepted, in_progress, submitted, completed")
    user_id: str = Field(..., description="User making the update")
    role: str = Field(..., description="User role: creator or brand")


class UpdateStatusResponse(BaseModel):
    """Status update response."""
    assignment_id: str
    old_status: str
    new_status: str
    updated_at: str
    message: str


class CreatorAssignmentsResponse(BaseModel):
    """Response for creator's assignments."""
    creator_id: str
    assignments: List[AssignmentResponse]
    total_assignments: int


class CalendarEvent(BaseModel):
    """Calendar event for an assignment."""
    assignment_id: str
    campaign_name: str
    brand_name: str
    deadline: str
    status: str
    is_urgent: bool
    hours_remaining: Optional[float] = None


class ContentCalendarResponse(BaseModel):
    """Response for creator's content calendar."""
    creator_id: str
    events: List[CalendarEvent]
    total_events: int
    urgent_count: int


# API Endpoints
@app.post("/assignments", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
async def create_assignment(request: CreateAssignmentRequest):
    """
    Create a new brand assignment for a creator.
    
    Validates deadline is at least 48 hours in the future, creates assignment
    with pending status, and triggers notification to creator.
    
    Args:
        request: Assignment creation request
    
    Returns:
        Created assignment details
    
    Raises:
        HTTPException: If validation fails or creation fails
    
    Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6
    """
    logger.info(
        f"Creating assignment",
        brand_id=request.brand_id,
        creator_id=request.creator_id,
        campaign_id=request.campaign_id
    )
    
    try:
        # Validate deadline is at least 48 hours in future
        deadline_dt = datetime.fromisoformat(request.deadline.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        hours_until_deadline = (deadline_dt - now).total_seconds() / 3600
        
        if hours_until_deadline < 48:
            raise ValidationError(
                f"Deadline must be at least 48 hours in the future. "
                f"Current deadline is only {hours_until_deadline:.1f} hours away."
            )
        
        # Verify campaign exists
        campaign = db_client.get_item(
            table_name=settings.brand_campaigns_table,
            key={'campaign_id': request.campaign_id}
        )
        if not campaign:
            raise ValidationError(f"Campaign not found: {request.campaign_id}")
        
        # Verify creator exists
        creator = db_client.get_item(
            table_name=settings.creators_table,
            key={'creator_id': request.creator_id}
        )
        if not creator:
            raise ValidationError(f"Creator not found: {request.creator_id}")
        
        # Generate assignment ID
        assignment_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        
        # Create assignment record
        assignment = {
            'assignment_id': assignment_id,
            'brand_id': request.brand_id,
            'creator_id': request.creator_id,
            'campaign_id': request.campaign_id,
            'brief': request.brief,
            'deliverables': request.deliverables,
            'deadline': request.deadline,
            'status': 'pending',
            'brand_decision': 'accepted',  # Creating assignment implies acceptance
            'created_at': created_at,
            'seed_data': False
        }
        
        # Store in database
        db_client.put_item(settings.brand_assignments_table, assignment)
        
        logger.info(
            f"Assignment created successfully",
            assignment_id=assignment_id,
            creator_id=request.creator_id,
            campaign_id=request.campaign_id
        )
        
        # TODO: Trigger notification to creator (Requirement 9.1, 9.2)
        # This would be implemented in a separate notification service
        
        return AssignmentResponse(
            assignment_id=assignment_id,
            brand_id=request.brand_id,
            creator_id=request.creator_id,
            campaign_id=request.campaign_id,
            campaign_name=campaign.get('campaign_name'),
            brand_name=campaign.get('brand_name'),
            brief=request.brief,
            deliverables=request.deliverables,
            deadline=request.deadline,
            status='pending',
            brand_decision='accepted',
            created_at=created_at
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to create assignment: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error creating assignment: {str(e)}")
        raise handle_exception(e)


@app.get("/assignments/{assignment_id}", response_model=AssignmentResponse)
async def get_assignment(assignment_id: str):
    """
    Get assignment details by ID.
    
    Retrieves complete assignment information including campaign and brand details.
    
    Args:
        assignment_id: Assignment UUID
    
    Returns:
        Assignment details
    
    Raises:
        HTTPException: If assignment not found
    
    Requirements: 9.3
    """
    logger.info(f"Getting assignment: {assignment_id}")
    
    try:
        # Retrieve assignment
        assignment = db_client.get_item(
            table_name=settings.brand_assignments_table,
            key={'assignment_id': assignment_id}
        )
        
        if not assignment:
            raise ValidationError(f"Assignment not found: {assignment_id}")
        
        # Get campaign details for additional context
        campaign = db_client.get_item(
            table_name=settings.brand_campaigns_table,
            key={'campaign_id': assignment['campaign_id']}
        )
        
        logger.info(f"Assignment retrieved: {assignment_id}")
        
        return AssignmentResponse(
            assignment_id=assignment['assignment_id'],
            brand_id=assignment['brand_id'],
            creator_id=assignment['creator_id'],
            campaign_id=assignment['campaign_id'],
            campaign_name=campaign.get('campaign_name') if campaign else None,
            brand_name=campaign.get('brand_name') if campaign else None,
            brief=assignment['brief'],
            deliverables=assignment['deliverables'],
            deadline=assignment['deadline'],
            status=assignment['status'],
            brand_decision=assignment.get('brand_decision'),
            decision_feedback=assignment.get('decision_feedback'),
            created_at=assignment['created_at'],
            accepted_at=assignment.get('accepted_at'),
            submitted_at=assignment.get('submitted_at'),
            completed_at=assignment.get('completed_at')
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to get assignment: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error getting assignment: {str(e)}")
        raise handle_exception(e)


@app.put("/assignments/{assignment_id}/status", response_model=UpdateStatusResponse)
async def update_assignment_status(assignment_id: str, request: UpdateStatusRequest):
    """
    Update assignment status with workflow validation.
    
    Validates status transitions and updates appropriate timestamp fields.
    Valid transitions: pending -> accepted -> in_progress -> submitted -> completed
    
    Args:
        assignment_id: Assignment UUID
        request: Status update request
    
    Returns:
        Status update confirmation
    
    Raises:
        HTTPException: If invalid status transition or update fails
    
    Requirements: 9.3, 9.4, 9.5
    """
    logger.info(
        f"Updating assignment status",
        assignment_id=assignment_id,
        new_status=request.status,
        user_id=request.user_id
    )
    
    try:
        # Retrieve current assignment
        assignment = db_client.get_item(
            table_name=settings.brand_assignments_table,
            key={'assignment_id': assignment_id}
        )
        
        if not assignment:
            raise ValidationError(f"Assignment not found: {assignment_id}")
        
        old_status = assignment['status']
        new_status = request.status
        
        # Validate status transition
        valid_statuses = ['pending', 'accepted', 'in_progress', 'submitted', 'completed']
        if new_status not in valid_statuses:
            raise ValidationError(f"Invalid status: {new_status}. Must be one of {valid_statuses}")
        
        # Validate status workflow
        status_order = {
            'pending': 0,
            'accepted': 1,
            'in_progress': 2,
            'submitted': 3,
            'completed': 4
        }
        
        if status_order[new_status] < status_order[old_status]:
            raise ValidationError(
                f"Invalid status transition: {old_status} -> {new_status}. "
                f"Cannot move backwards in workflow."
            )
        
        # Verify user authorization
        if request.role == 'creator' and assignment['creator_id'] != request.user_id:
            raise ValidationError("Creator can only update their own assignments")
        elif request.role == 'brand' and assignment['brand_id'] != request.user_id:
            raise ValidationError("Brand can only update their own assignments")
        
        # Update status and timestamp
        updated_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        update_expression = "SET #status = :status"
        expression_attribute_names = {'#status': 'status'}
        expression_attribute_values = {':status': new_status}
        
        # Update appropriate timestamp field
        if new_status == 'accepted' and not assignment.get('accepted_at'):
            update_expression += ", accepted_at = :timestamp"
            expression_attribute_values[':timestamp'] = updated_at
        elif new_status == 'submitted' and not assignment.get('submitted_at'):
            update_expression += ", submitted_at = :timestamp"
            expression_attribute_values[':timestamp'] = updated_at
        elif new_status == 'completed' and not assignment.get('completed_at'):
            update_expression += ", completed_at = :timestamp"
            expression_attribute_values[':timestamp'] = updated_at
        
        # Perform update
        db_client.update_item(
            table_name=settings.brand_assignments_table,
            key={'assignment_id': assignment_id},
            update_expression=update_expression,
            expression_attribute_names=expression_attribute_names,
            expression_attribute_values=expression_attribute_values
        )
        
        logger.info(
            f"Assignment status updated",
            assignment_id=assignment_id,
            old_status=old_status,
            new_status=new_status
        )
        
        # TODO: Trigger notification to opposite party (Requirement 9.4)
        # This would be implemented in a separate notification service
        
        return UpdateStatusResponse(
            assignment_id=assignment_id,
            old_status=old_status,
            new_status=new_status,
            updated_at=updated_at,
            message=f"Assignment status updated from {old_status} to {new_status}"
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to update assignment status: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error updating assignment status: {str(e)}")
        raise handle_exception(e)


@app.get("/creators/{creator_id}/assignments", response_model=CreatorAssignmentsResponse)
async def get_creator_assignments(
    creator_id: str,
    status_filter: Optional[str] = None,
    brand_id: Optional[str] = None
):
    """
    Get all assignments for a creator with optional filters.
    
    Retrieves assignments sorted by deadline, with optional filtering by
    status and brand.
    
    Args:
        creator_id: Creator UUID
        status_filter: Optional status filter (pending, accepted, in_progress, submitted, completed)
        brand_id: Optional brand ID filter
    
    Returns:
        List of creator's assignments
    
    Raises:
        HTTPException: If query fails
    
    Requirements: 10.1, 10.6
    """
    logger.info(
        f"Getting assignments for creator",
        creator_id=creator_id,
        status_filter=status_filter,
        brand_id=brand_id
    )
    
    try:
        # Query assignments using creator-status-index
        if status_filter:
            assignments = db_client.query(
                table_name=settings.brand_assignments_table,
                index_name='creator-status-index',
                key_condition_expression='creator_id = :creator_id AND #status = :status',
                expression_attribute_names={'#status': 'status'},
                expression_attribute_values={
                    ':creator_id': creator_id,
                    ':status': status_filter
                }
            )
        else:
            # Query all assignments for creator
            assignments = db_client.query(
                table_name=settings.brand_assignments_table,
                index_name='creator-status-index',
                key_condition_expression='creator_id = :creator_id',
                expression_attribute_values={':creator_id': creator_id}
            )
        
        # Apply brand filter if provided
        if brand_id:
            assignments = [a for a in assignments if a.get('brand_id') == brand_id]
        
        # Sort by deadline
        assignments.sort(key=lambda x: x['deadline'])
        
        # Enrich with campaign details
        enriched_assignments = []
        for assignment in assignments:
            campaign = db_client.get_item(
                table_name=settings.brand_campaigns_table,
                key={'campaign_id': assignment['campaign_id']}
            )
            
            enriched_assignments.append(AssignmentResponse(
                assignment_id=assignment['assignment_id'],
                brand_id=assignment['brand_id'],
                creator_id=assignment['creator_id'],
                campaign_id=assignment['campaign_id'],
                campaign_name=campaign.get('campaign_name') if campaign else None,
                brand_name=campaign.get('brand_name') if campaign else None,
                brief=assignment['brief'],
                deliverables=assignment['deliverables'],
                deadline=assignment['deadline'],
                status=assignment['status'],
                brand_decision=assignment.get('brand_decision'),
                decision_feedback=assignment.get('decision_feedback'),
                created_at=assignment['created_at'],
                accepted_at=assignment.get('accepted_at'),
                submitted_at=assignment.get('submitted_at'),
                completed_at=assignment.get('completed_at')
            ))
        
        logger.info(
            f"Assignments retrieved for creator",
            creator_id=creator_id,
            total_assignments=len(enriched_assignments)
        )
        
        return CreatorAssignmentsResponse(
            creator_id=creator_id,
            assignments=enriched_assignments,
            total_assignments=len(enriched_assignments)
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to get creator assignments: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error getting creator assignments: {str(e)}")
        raise handle_exception(e)


@app.get("/creators/{creator_id}/calendar", response_model=ContentCalendarResponse)
async def get_content_calendar(
    creator_id: str,
    days_ahead: int = 30,
    status_filter: Optional[str] = None
):
    """
    Get creator's content calendar showing assignments and deadlines.
    
    Returns calendar view with assignments grouped by date, highlighting
    urgent assignments (deadline within 48 hours).
    
    Args:
        creator_id: Creator UUID
        days_ahead: Number of days to look ahead (default: 30)
        status_filter: Optional status filter
    
    Returns:
        Content calendar with events
    
    Raises:
        HTTPException: If query fails
    
    Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6
    """
    logger.info(
        f"Getting content calendar for creator",
        creator_id=creator_id,
        days_ahead=days_ahead
    )
    
    try:
        # Query assignments for creator
        if status_filter:
            assignments = db_client.query(
                table_name=settings.brand_assignments_table,
                index_name='creator-status-index',
                key_condition_expression='creator_id = :creator_id AND #status = :status',
                expression_attribute_names={'#status': 'status'},
                expression_attribute_values={
                    ':creator_id': creator_id,
                    ':status': status_filter
                }
            )
        else:
            assignments = db_client.query(
                table_name=settings.brand_assignments_table,
                index_name='creator-status-index',
                key_condition_expression='creator_id = :creator_id',
                expression_attribute_values={':creator_id': creator_id}
            )
        
        # Filter by date range
        now = datetime.now(timezone.utc)
        end_date = now + timedelta(days=days_ahead)
        
        calendar_events = []
        urgent_count = 0
        
        for assignment in assignments:
            deadline_dt = datetime.fromisoformat(assignment['deadline'].replace('Z', '+00:00'))
            
            # Only include assignments within date range
            if deadline_dt <= end_date:
                # Get campaign details
                campaign = db_client.get_item(
                    table_name=settings.brand_campaigns_table,
                    key={'campaign_id': assignment['campaign_id']}
                )
                
                # Calculate hours remaining
                hours_remaining = (deadline_dt - now).total_seconds() / 3600
                is_urgent = hours_remaining <= 48 and hours_remaining > 0
                
                if is_urgent:
                    urgent_count += 1
                
                calendar_events.append(CalendarEvent(
                    assignment_id=assignment['assignment_id'],
                    campaign_name=campaign.get('campaign_name', 'Unknown Campaign') if campaign else 'Unknown Campaign',
                    brand_name=campaign.get('brand_name', 'Unknown Brand') if campaign else 'Unknown Brand',
                    deadline=assignment['deadline'],
                    status=assignment['status'],
                    is_urgent=is_urgent,
                    hours_remaining=hours_remaining if hours_remaining > 0 else None
                ))
        
        # Sort by deadline
        calendar_events.sort(key=lambda x: x.deadline)
        
        logger.info(
            f"Content calendar retrieved",
            creator_id=creator_id,
            total_events=len(calendar_events),
            urgent_count=urgent_count
        )
        
        return ContentCalendarResponse(
            creator_id=creator_id,
            events=calendar_events,
            total_events=len(calendar_events),
            urgent_count=urgent_count
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to get content calendar: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error getting content calendar: {str(e)}")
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
        "service": "assignment",
        "version": "1.0.0"
    }


# Lambda handler
handler = Mangum(app, lifespan="off")
