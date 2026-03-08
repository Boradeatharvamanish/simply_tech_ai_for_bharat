"""
Lambda handler for trend management endpoints.

This module provides API endpoints for centralized trend management including:
- Querying active trends
- Updating trend popularity scores
- Managing trend lifecycle stages
- Admin endpoints for trend management
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from src.shared.dynamodb_utils import db_client
from src.shared.error_handling import ValidationError, handle_exception
from src.shared.logger import get_logger
from src.shared.config import settings

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Creator-Brand Platform - Trend Management API",
    description="Centralized trend management endpoints",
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
class TrendResponse(BaseModel):
    """Response for a single trend."""
    trend_id: str
    trend_name: str
    category: str
    description: str
    popularity_score: float
    lifecycle_stage: str
    target_demographics: Dict[str, List[str]]
    engagement_count: int
    created_at: str
    updated_at: str


class TrendsListResponse(BaseModel):
    """Response for list of trends."""
    trends: List[TrendResponse]
    total_count: int
    category: Optional[str]
    lifecycle_stage: Optional[str]


class TrendUpdateRequest(BaseModel):
    """Request to update trend properties."""
    popularity_score: Optional[float] = Field(None, ge=0, le=100, description="Popularity score 0-100")
    lifecycle_stage: Optional[str] = Field(None, description="Lifecycle stage: emerging, peak, declining, expired")
    engagement_count: Optional[int] = Field(None, ge=0, description="Number of creators who used this trend")


class TrendUpdateResponse(BaseModel):
    """Response for trend update."""
    trend_id: str
    updated_fields: List[str]
    updated_at: str


# API Endpoints
@app.get("/trends", response_model=TrendsListResponse)
async def get_trends(
    category: Optional[str] = Query(None, description="Filter by category: Tech, Fitness, Finance, Fashion"),
    lifecycle_stage: Optional[str] = Query(None, description="Filter by lifecycle: emerging, peak, declining, expired"),
    min_popularity: Optional[float] = Query(None, ge=0, le=100, description="Minimum popularity score"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of trends to return")
):
    """
    Get all trends with optional filtering.
    
    Admin endpoint to query trends from the centralized Trend_Engine table.
    Supports filtering by category, lifecycle stage, and minimum popularity.
    
    Args:
        category: Optional category filter (Tech, Fitness, Finance, Fashion)
        lifecycle_stage: Optional lifecycle filter (emerging, peak, declining, expired)
        min_popularity: Optional minimum popularity score (0-100)
        limit: Maximum number of trends to return (default: 50, max: 100)
    
    Returns:
        List of trends matching the filters
    
    Requirements: 16.1, 16.2, 16.3
    """
    logger.info(
        "Querying trends",
        category=category,
        lifecycle_stage=lifecycle_stage,
        min_popularity=min_popularity,
        limit=limit
    )
    
    try:
        # Build filter expression
        filter_parts = []
        expression_values = {}
        
        if category:
            filter_parts.append("category = :category")
            expression_values[":category"] = category
        
        if lifecycle_stage:
            filter_parts.append("lifecycle_stage = :lifecycle_stage")
            expression_values[":lifecycle_stage"] = lifecycle_stage
        
        if min_popularity is not None:
            filter_parts.append("popularity_score >= :min_popularity")
            expression_values[":min_popularity"] = min_popularity
        
        # Query trends
        if filter_parts:
            filter_expression = " AND ".join(filter_parts)
            trends = db_client.scan(
                table_name=settings.trend_engine_table,
                filter_expression=filter_expression,
                expression_attribute_values=expression_values
            )
        else:
            trends = db_client.scan(table_name=settings.trend_engine_table)
        
        if not trends:
            logger.info("No trends found matching filters")
            return TrendsListResponse(
                trends=[],
                total_count=0,
                category=category,
                lifecycle_stage=lifecycle_stage
            )
        
        # Sort by popularity score descending
        trends.sort(key=lambda x: x.get('popularity_score', 0), reverse=True)
        
        # Limit results
        trends = trends[:limit]
        
        # Convert to response models
        trend_responses = []
        for trend in trends:
            trend_responses.append(TrendResponse(
                trend_id=trend['trend_id'],
                trend_name=trend['trend_name'],
                category=trend['category'],
                description=trend.get('description', ''),
                popularity_score=trend.get('popularity_score', 0),
                lifecycle_stage=trend.get('lifecycle_stage', 'emerging'),
                target_demographics=trend.get('target_demographics', {}),
                engagement_count=trend.get('engagement_count', 0),
                created_at=trend.get('created_at', ''),
                updated_at=trend.get('updated_at', '')
            ))
        
        logger.info(
            "Trends retrieved successfully",
            total_count=len(trend_responses),
            category=category,
            lifecycle_stage=lifecycle_stage
        )
        
        return TrendsListResponse(
            trends=trend_responses,
            total_count=len(trend_responses),
            category=category,
            lifecycle_stage=lifecycle_stage
        )
        
    except Exception as e:
        logger.error(f"Failed to query trends: {str(e)}")
        raise handle_exception(e)


@app.get("/trends/{trend_id}", response_model=TrendResponse)
async def get_trend(trend_id: str):
    """
    Get a specific trend by ID.
    
    Args:
        trend_id: Trend UUID
    
    Returns:
        Trend details
    
    Raises:
        HTTPException: If trend not found
    
    Requirements: 16.1, 16.2
    """
    logger.info(f"Retrieving trend: {trend_id}")
    
    try:
        # Query Trend_Engine table
        trend = db_client.get_item(
            table_name=settings.trend_engine_table,
            key={'trend_id': trend_id}
        )
        
        if not trend:
            raise ValidationError(f"Trend not found: {trend_id}")
        
        logger.info(
            "Trend retrieved successfully",
            trend_id=trend_id,
            trend_name=trend.get('trend_name')
        )
        
        return TrendResponse(
            trend_id=trend['trend_id'],
            trend_name=trend['trend_name'],
            category=trend['category'],
            description=trend.get('description', ''),
            popularity_score=trend.get('popularity_score', 0),
            lifecycle_stage=trend.get('lifecycle_stage', 'emerging'),
            target_demographics=trend.get('target_demographics', {}),
            engagement_count=trend.get('engagement_count', 0),
            created_at=trend.get('created_at', ''),
            updated_at=trend.get('updated_at', '')
        )
        
    except ValidationError as e:
        logger.error(f"Failed to retrieve trend: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error retrieving trend: {str(e)}")
        raise handle_exception(e)


@app.put("/trends/{trend_id}", response_model=TrendUpdateResponse)
async def update_trend(trend_id: str, request: TrendUpdateRequest):
    """
    Update trend properties (admin endpoint).
    
    Allows updating popularity score, lifecycle stage, and engagement count.
    Used for manual trend management and scheduled updates.
    
    Args:
        trend_id: Trend UUID
        request: Update request with fields to modify
    
    Returns:
        Update confirmation with modified fields
    
    Raises:
        HTTPException: If trend not found or validation fails
    
    Requirements: 16.2, 16.4
    """
    logger.info(
        f"Updating trend: {trend_id}",
        popularity_score=request.popularity_score,
        lifecycle_stage=request.lifecycle_stage,
        engagement_count=request.engagement_count
    )
    
    try:
        # Validate lifecycle stage if provided
        if request.lifecycle_stage:
            valid_stages = ['emerging', 'peak', 'declining', 'expired']
            if request.lifecycle_stage not in valid_stages:
                raise ValidationError(
                    f"Invalid lifecycle_stage: {request.lifecycle_stage}. "
                    f"Must be one of: {', '.join(valid_stages)}"
                )
        
        # Retrieve existing trend
        trend = db_client.get_item(
            table_name=settings.trend_engine_table,
            key={'trend_id': trend_id}
        )
        
        if not trend:
            raise ValidationError(f"Trend not found: {trend_id}")
        
        # Track updated fields
        updated_fields = []
        
        # Update fields if provided
        if request.popularity_score is not None:
            trend['popularity_score'] = request.popularity_score
            updated_fields.append('popularity_score')
        
        if request.lifecycle_stage is not None:
            old_stage = trend.get('lifecycle_stage')
            trend['lifecycle_stage'] = request.lifecycle_stage
            updated_fields.append('lifecycle_stage')
            
            # Archive if transitioning to expired
            if request.lifecycle_stage == 'expired' and old_stage != 'expired':
                trend['expires_at'] = datetime.utcnow().isoformat() + 'Z'
                updated_fields.append('expires_at')
                logger.info(f"Trend archived: {trend_id}")
        
        if request.engagement_count is not None:
            trend['engagement_count'] = request.engagement_count
            updated_fields.append('engagement_count')
        
        # Update timestamp
        trend['updated_at'] = datetime.utcnow().isoformat() + 'Z'
        
        # Save to database
        db_client.put_item(settings.trend_engine_table, trend)
        
        logger.info(
            f"Trend updated successfully",
            trend_id=trend_id,
            updated_fields=updated_fields
        )
        
        return TrendUpdateResponse(
            trend_id=trend_id,
            updated_fields=updated_fields,
            updated_at=trend['updated_at']
        )
        
    except ValidationError as e:
        logger.error(f"Failed to update trend: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error updating trend: {str(e)}")
        raise handle_exception(e)


@app.post("/trends/{trend_id}/increment-engagement")
async def increment_trend_engagement(trend_id: str):
    """
    Increment engagement count for a trend.
    
    Called when a creator generates content using this trend.
    Updates engagement_count and potentially popularity_score.
    
    Args:
        trend_id: Trend UUID
    
    Returns:
        Updated engagement count
    
    Requirements: 16.4
    """
    logger.info(f"Incrementing engagement for trend: {trend_id}")
    
    try:
        # Retrieve trend
        trend = db_client.get_item(
            table_name=settings.trend_engine_table,
            key={'trend_id': trend_id}
        )
        
        if not trend:
            raise ValidationError(f"Trend not found: {trend_id}")
        
        # Increment engagement count
        current_engagement = trend.get('engagement_count', 0)
        trend['engagement_count'] = current_engagement + 1
        
        # Update popularity score based on engagement
        # Simple formula: increase popularity by 0.5 per engagement, capped at 100
        current_popularity = trend.get('popularity_score', 0)
        new_popularity = min(current_popularity + 0.5, 100)
        trend['popularity_score'] = new_popularity
        
        # Update timestamp
        trend['updated_at'] = datetime.utcnow().isoformat() + 'Z'
        
        # Save to database
        db_client.put_item(settings.trend_engine_table, trend)
        
        logger.info(
            f"Trend engagement incremented",
            trend_id=trend_id,
            engagement_count=trend['engagement_count'],
            popularity_score=trend['popularity_score']
        )
        
        return {
            "trend_id": trend_id,
            "engagement_count": trend['engagement_count'],
            "popularity_score": trend['popularity_score'],
            "updated_at": trend['updated_at']
        }
        
    except ValidationError as e:
        logger.error(f"Failed to increment engagement: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error incrementing engagement: {str(e)}")
        raise handle_exception(e)


@app.post("/trends/update-popularity")
async def update_trend_popularity():
    """
    Scheduled endpoint to update trend popularity and lifecycle stages.
    
    This endpoint is triggered by EventBridge on a schedule to:
    - Update popularity scores based on engagement
    - Transition lifecycle stages based on time and engagement
    - Archive expired trends
    
    Returns:
        Summary of updates performed
    
    Requirements: 16.3, 16.4, 16.5
    """
    logger.info("Starting scheduled trend popularity update")
    
    try:
        # Query all trends
        all_trends = db_client.scan(table_name=settings.trend_engine_table)
        
        if not all_trends:
            logger.info("No trends found to update")
            return {
                "status": "success",
                "trends_updated": 0,
                "trends_transitioned": 0,
                "trends_archived": 0
            }
        
        trends_updated = 0
        trends_transitioned = 0
        trends_archived = 0
        current_time = datetime.utcnow()
        
        for trend in all_trends:
            trend_id = trend['trend_id']
            updated = False
            
            # Skip already expired trends
            if trend.get('lifecycle_stage') == 'expired':
                continue
            
            # Calculate trend age in days
            created_at_str = trend['created_at'].replace('Z', '+00:00')
            created_at = datetime.fromisoformat(created_at_str)
            age_days = (current_time - created_at.replace(tzinfo=None)).days
            
            # Get current metrics
            engagement_count = trend.get('engagement_count', 0)
            current_popularity = trend.get('popularity_score', 0)
            current_stage = trend.get('lifecycle_stage', 'emerging')
            
            # Apply natural decay to popularity (0.5% per day)
            decay_factor = 0.995 ** age_days
            decayed_popularity = current_popularity * decay_factor
            
            # Boost from engagement (0.5 points per engagement)
            engagement_boost = engagement_count * 0.5
            
            # Calculate new popularity (capped at 100)
            new_popularity = min(decayed_popularity + engagement_boost, 100)
            
            # Update popularity if changed significantly (> 0.1 difference)
            if abs(new_popularity - current_popularity) > 0.1:
                trend['popularity_score'] = round(new_popularity, 2)
                updated = True
            
            # Determine lifecycle stage transitions
            new_stage = current_stage
            
            if current_stage == 'emerging':
                # Transition to peak if popularity > 70 or age > 7 days with engagement
                if new_popularity >= 70 or (age_days >= 7 and engagement_count >= 10):
                    new_stage = 'peak'
                    trends_transitioned += 1
                    logger.info(
                        f"Trend transitioned to peak",
                        trend_id=trend_id,
                        trend_name=trend.get('trend_name'),
                        popularity=new_popularity,
                        engagement=engagement_count
                    )
            
            elif current_stage == 'peak':
                # Transition to declining if popularity < 50 or age > 30 days
                if new_popularity < 50 or age_days > 30:
                    new_stage = 'declining'
                    trends_transitioned += 1
                    logger.info(
                        f"Trend transitioned to declining",
                        trend_id=trend_id,
                        trend_name=trend.get('trend_name'),
                        popularity=new_popularity,
                        age_days=age_days
                    )
            
            elif current_stage == 'declining':
                # Transition to expired if popularity < 20 or age > 60 days
                if new_popularity < 20 or age_days > 60:
                    new_stage = 'expired'
                    trend['expires_at'] = current_time.isoformat() + 'Z'
                    trends_archived += 1
                    logger.info(
                        f"Trend archived",
                        trend_id=trend_id,
                        trend_name=trend.get('trend_name'),
                        popularity=new_popularity,
                        age_days=age_days
                    )
            
            # Update stage if changed
            if new_stage != current_stage:
                trend['lifecycle_stage'] = new_stage
                updated = True
            
            # Save if any updates were made
            if updated:
                trend['updated_at'] = current_time.isoformat() + 'Z'
                db_client.put_item(settings.trend_engine_table, trend)
                trends_updated += 1
        
        logger.info(
            "Trend popularity update completed",
            trends_updated=trends_updated,
            trends_transitioned=trends_transitioned,
            trends_archived=trends_archived
        )
        
        return {
            "status": "success",
            "trends_updated": trends_updated,
            "trends_transitioned": trends_transitioned,
            "trends_archived": trends_archived,
            "timestamp": current_time.isoformat() + 'Z'
        }
        
    except Exception as e:
        logger.error(f"Failed to update trend popularity: {str(e)}")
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
        "service": "trend",
        "version": "1.0.0"
    }


# Lambda handler
handler = Mangum(app)
