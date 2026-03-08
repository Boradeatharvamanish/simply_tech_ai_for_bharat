"""
Lambda handler for content creation endpoints.

This module provides API endpoints for AI-powered content generation including:
- Script generation from creator ideas, trends, and brand assignments
- Voiceover generation using Amazon Polly
- Trend recommendations matched to creator niche
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime

from src.shared.text_generation_service import TextGenerationService
from src.shared.embedding_service import generate_trend_embedding, get_embedding_model_version
from src.shared.creator_profile_service import get_creator_profile_service
from src.shared.dynamodb_utils import db_client
from src.shared.error_handling import ValidationError, ExternalServiceError, handle_exception
from src.shared.logger import get_logger
from src.shared.config import settings
import boto3

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Creator-Brand Platform - Content Creation API",
    description="AI-powered content generation endpoints",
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

# Initialize services
text_generation_service = TextGenerationService()
creator_profile_service = get_creator_profile_service()
polly_client = boto3.client('polly', region_name=settings.aws_region)


# Request Models
class ContentGenerateRequest(BaseModel):
    """Request for content generation."""
    creator_id: str = Field(..., description="Creator UUID")
    source_type: str = Field(..., description="Source type: creator_idea, trend, or assignment")
    source_id: Optional[str] = Field(None, description="Trend ID or Assignment ID if applicable")
    input_text: str = Field(..., description="Creator's idea text or additional context")


class VoiceoverRequest(BaseModel):
    """Request for voiceover generation."""
    voice_id: str = Field(default="Joanna", description="Amazon Polly voice ID")
    language: str = Field(default="en-US", description="Language code")


# Response Models
class ContentIdeaResponse(BaseModel):
    """Response for generated content idea."""
    content_idea_id: str
    creator_id: str
    source_type: str
    source_id: Optional[str]
    script: str
    hook: str
    scene_breakdown: List[str]
    voiceover_text: str
    visual_plan: str
    audio_plan: str
    thumbnail_ideas: List[str]
    stock_footage_keywords: List[str]
    created_at: str


class VoiceoverResponse(BaseModel):
    """Response for voiceover generation."""
    content_idea_id: str
    voiceover_url: str
    voice_id: str
    duration_seconds: Optional[float]


class TrendRelevance(BaseModel):
    """Trend with relevance score."""
    trend_id: str
    trend_name: str
    category: str
    description: str
    popularity_score: float
    lifecycle_stage: str
    relevance_score: float


class TrendsResponse(BaseModel):
    """Response for creator trends."""
    creator_id: str
    trends: List[TrendRelevance]
    total_trends: int


# API Endpoints
@app.post("/content/generate", response_model=ContentIdeaResponse)
async def generate_content(request: ContentGenerateRequest):
    """
    Generate video content script from creator idea, trend, or brand assignment.
    
    Supports three source types:
    - creator_idea: Generate from creator's own idea
    - trend: Generate from trending topic
    - assignment: Generate from brand assignment brief
    
    Args:
        request: Content generation request with source type and input
    
    Returns:
        Generated content idea with complete script and production plan
    
    Raises:
        HTTPException: If validation fails or generation fails
    
    Requirements: 12.1, 13.1, 14.1
    """
    logger.info(
        f"Generating content",
        creator_id=request.creator_id,
        source_type=request.source_type
    )
    
    try:
        # Validate source type
        if request.source_type not in ["creator_idea", "trend", "assignment"]:
            raise ValidationError(f"Invalid source_type: {request.source_type}")
        
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(request.creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {request.creator_id}")
        
        # Build source data based on type
        source_data = {}
        
        if request.source_type == "creator_idea":
            # Generate from creator's own idea
            source_data = {
                "idea_text": request.input_text
            }
            
        elif request.source_type == "trend":
            # Generate from trending topic
            if not request.source_id:
                raise ValidationError("source_id (trend_id) is required for trend source type")
            
            # Retrieve trend details
            trend = db_client.get_item(
                table_name=settings.trend_engine_table,
                key={'trend_id': request.source_id}
            )
            
            if not trend:
                raise ValidationError(f"Trend not found: {request.source_id}")
            
            source_data = {
                "trend_name": trend.get("trend_name", ""),
                "description": trend.get("description", ""),
                "popularity_score": trend.get("popularity_score", 0),
                "category": trend.get("category", "")
            }
            
        elif request.source_type == "assignment":
            # Generate from brand assignment
            if not request.source_id:
                raise ValidationError("source_id (assignment_id) is required for assignment source type")
            
            # Retrieve assignment details
            assignment = db_client.get_item(
                table_name=settings.brand_assignments_table,
                key={'assignment_id': request.source_id}
            )
            
            if not assignment:
                raise ValidationError(f"Assignment not found: {request.source_id}")
            
            # Verify assignment belongs to creator
            if assignment.get('creator_id') != request.creator_id:
                raise ValidationError("Assignment does not belong to this creator")
            
            # Retrieve campaign details
            campaign = db_client.get_item(
                table_name=settings.brand_campaigns_table,
                key={'campaign_id': assignment.get('campaign_id')}
            )
            
            source_data = {
                "brief": assignment.get("brief", ""),
                "deliverables": assignment.get("deliverables", []),
                "brand_guidelines": campaign.get("brand_guidelines", "") if campaign else "",
                "brand_name": campaign.get("brand_name", "") if campaign else "",
                "campaign_name": campaign.get("campaign_name", "") if campaign else "",
                "objective": campaign.get("objective", "") if campaign else ""
            }
        
        # Generate script using Claude
        script_data = text_generation_service.generate_content_script(
            creator=creator,
            source_type=request.source_type,
            source_data=source_data
        )
        
        # Create content idea record
        content_idea_id = str(uuid.uuid4())
        content_idea = {
            'content_idea_id': content_idea_id,
            'creator_id': request.creator_id,
            'source_type': request.source_type,
            'source_id': request.source_id,
            'input_text': request.input_text,
            'script': script_data.get('script', ''),
            'hook': script_data.get('hook', ''),
            'scene_breakdown': script_data.get('scene_breakdown', []),
            'voiceover_text': script_data.get('voiceover_text', ''),
            'visual_plan': script_data.get('visual_plan', ''),
            'audio_plan': script_data.get('audio_plan', ''),
            'thumbnail_ideas': script_data.get('thumbnail_ideas', []),
            'stock_footage_keywords': script_data.get('stock_footage_keywords', []),
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'updated_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        # Store in Content_Ideas table
        db_client.put_item(settings.content_ideas_table, content_idea)
        
        logger.info(
            f"Content generated successfully",
            content_idea_id=content_idea_id,
            creator_id=request.creator_id,
            source_type=request.source_type,
            script_length=len(script_data.get('script', ''))
        )
        
        return ContentIdeaResponse(
            content_idea_id=content_idea_id,
            creator_id=request.creator_id,
            source_type=request.source_type,
            source_id=request.source_id,
            script=content_idea['script'],
            hook=content_idea['hook'],
            scene_breakdown=content_idea['scene_breakdown'],
            voiceover_text=content_idea['voiceover_text'],
            visual_plan=content_idea['visual_plan'],
            audio_plan=content_idea['audio_plan'],
            thumbnail_ideas=content_idea['thumbnail_ideas'],
            stock_footage_keywords=content_idea['stock_footage_keywords'],
            created_at=content_idea['created_at']
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to generate content: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error generating content: {str(e)}")
        raise handle_exception(e)


@app.get("/content/{content_idea_id}", response_model=ContentIdeaResponse)
async def get_content_idea(content_idea_id: str):
    """
    Retrieve a previously generated content idea.
    
    Args:
        content_idea_id: Content idea UUID
    
    Returns:
        Content idea with script and production plan
    
    Raises:
        HTTPException: If content idea not found
    
    Requirements: 12.1
    """
    logger.info(f"Retrieving content idea: {content_idea_id}")
    
    try:
        # Query Content_Ideas table
        # Since content_idea_id is the sort key, we need to scan or use GSI
        # For now, we'll scan with filter (in production, add GSI on content_idea_id)
        items = db_client.scan(
            table_name=settings.content_ideas_table,
            filter_expression='content_idea_id = :content_idea_id',
            expression_attribute_values={':content_idea_id': content_idea_id}
        )
        
        if not items or len(items) == 0:
            raise ValidationError(f"Content idea not found: {content_idea_id}")
        
        content_idea = items[0]
        
        logger.info(
            f"Content idea retrieved",
            content_idea_id=content_idea_id,
            creator_id=content_idea.get('creator_id')
        )
        
        return ContentIdeaResponse(
            content_idea_id=content_idea['content_idea_id'],
            creator_id=content_idea['creator_id'],
            source_type=content_idea['source_type'],
            source_id=content_idea.get('source_id'),
            script=content_idea.get('script', ''),
            hook=content_idea.get('hook', ''),
            scene_breakdown=content_idea.get('scene_breakdown', []),
            voiceover_text=content_idea.get('voiceover_text', ''),
            visual_plan=content_idea.get('visual_plan', ''),
            audio_plan=content_idea.get('audio_plan', ''),
            thumbnail_ideas=content_idea.get('thumbnail_ideas', []),
            stock_footage_keywords=content_idea.get('stock_footage_keywords', []),
            created_at=content_idea.get('created_at', '')
        )
        
    except ValidationError as e:
        logger.error(f"Failed to retrieve content idea: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error retrieving content idea: {str(e)}")
        raise handle_exception(e)


@app.post("/content/{content_idea_id}/voiceover", response_model=VoiceoverResponse)
async def generate_voiceover(content_idea_id: str, request: VoiceoverRequest = VoiceoverRequest()):
    """
    Generate voiceover audio for a content idea using Amazon Polly.
    
    Converts the voiceover text from the script into speech audio,
    uploads to S3, and returns a signed URL.
    
    Args:
        content_idea_id: Content idea UUID
        request: Voiceover generation parameters (voice_id, language)
    
    Returns:
        Voiceover URL and metadata
    
    Raises:
        HTTPException: If content idea not found or generation fails
    
    Requirements: 15.1, 15.2, 15.4, 15.5
    """
    logger.info(
        f"Generating voiceover",
        content_idea_id=content_idea_id,
        voice_id=request.voice_id
    )
    
    try:
        # Retrieve content idea
        items = db_client.scan(
            table_name=settings.content_ideas_table,
            filter_expression='content_idea_id = :content_idea_id',
            expression_attribute_values={':content_idea_id': content_idea_id}
        )
        
        if not items or len(items) == 0:
            raise ValidationError(f"Content idea not found: {content_idea_id}")
        
        content_idea = items[0]
        voiceover_text = content_idea.get('voiceover_text', '')
        
        if not voiceover_text:
            raise ValidationError("No voiceover text available for this content idea")
        
        # Validate script length (max 500 words for 15s limit)
        word_count = len(voiceover_text.split())
        if word_count > 500:
            raise ValidationError(
                f"Voiceover text too long ({word_count} words). Maximum 500 words allowed."
            )
        
        # Generate voiceover using Amazon Polly
        logger.info(f"Calling Amazon Polly", word_count=word_count, voice_id=request.voice_id)
        
        response = polly_client.synthesize_speech(
            Text=voiceover_text,
            OutputFormat='mp3',
            VoiceId=request.voice_id,
            LanguageCode=request.language,
            Engine='neural'  # Use neural engine for better quality
        )
        
        # Read audio stream
        audio_stream = response['AudioStream'].read()
        
        # Upload to S3
        s3_client = boto3.client('s3', region_name=settings.aws_region)
        s3_key = f"voiceovers/{content_idea['creator_id']}/{content_idea_id}.mp3"
        
        s3_client.put_object(
            Bucket=settings.audio_storage_bucket,
            Key=s3_key,
            Body=audio_stream,
            ContentType='audio/mpeg'
        )
        
        # Generate signed URL (expires in 7 days)
        voiceover_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': settings.audio_storage_bucket,
                'Key': s3_key
            },
            ExpiresIn=604800  # 7 days
        )
        
        # Update content idea with voiceover info
        content_idea['voiceover_url'] = voiceover_url
        content_idea['voiceover_voice_id'] = request.voice_id
        content_idea['updated_at'] = datetime.utcnow().isoformat() + 'Z'
        
        db_client.put_item(settings.content_ideas_table, content_idea)
        
        logger.info(
            f"Voiceover generated successfully",
            content_idea_id=content_idea_id,
            s3_key=s3_key,
            word_count=word_count
        )
        
        return VoiceoverResponse(
            content_idea_id=content_idea_id,
            voiceover_url=voiceover_url,
            voice_id=request.voice_id,
            duration_seconds=None  # Polly doesn't return duration directly
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to generate voiceover: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error generating voiceover: {str(e)}")
        raise handle_exception(e)


@app.get("/creators/{creator_id}/trends", response_model=TrendsResponse)
async def get_creator_trends(creator_id: str, category: Optional[str] = None, limit: int = 10):
    """
    Get trending topics matched to creator's niche.
    
    Retrieves active trends and computes relevance scores based on:
    - Embedding similarity between creator and trend
    - Niche tag overlap
    - Audience demographic match
    
    Args:
        creator_id: Creator UUID
        category: Optional category filter (Tech, Fitness, Finance, Fashion)
        limit: Maximum number of trends to return (default: 10)
    
    Returns:
        List of trends sorted by relevance score
    
    Raises:
        HTTPException: If creator not found or query fails
    
    Requirements: 13.1, 13.2
    """
    logger.info(
        f"Getting trends for creator",
        creator_id=creator_id,
        category=category,
        limit=limit
    )
    
    try:
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {creator_id}")
        
        # Query active trends
        if category:
            # Filter by category
            trends = db_client.scan(
                table_name=settings.trend_engine_table,
                filter_expression='category = :category AND lifecycle_stage <> :expired',
                expression_attribute_values={
                    ':category': category,
                    ':expired': 'expired'
                }
            )
        else:
            # Get all active trends
            trends = db_client.scan(
                table_name=settings.trend_engine_table,
                filter_expression='lifecycle_stage <> :expired',
                expression_attribute_values={':expired': 'expired'}
            )
        
        if not trends:
            logger.info(f"No active trends found")
            return TrendsResponse(
                creator_id=creator_id,
                trends=[],
                total_trends=0
            )
        
        logger.info(f"Found {len(trends)} active trends")
        
        # Compute relevance scores for each trend
        trend_relevances = []
        
        for trend in trends:
            relevance_score = _compute_trend_relevance(creator, trend)
            
            trend_relevances.append({
                'trend_id': trend['trend_id'],
                'trend_name': trend['trend_name'],
                'category': trend['category'],
                'description': trend.get('description', ''),
                'popularity_score': trend.get('popularity_score', 0),
                'lifecycle_stage': trend.get('lifecycle_stage', ''),
                'relevance_score': relevance_score
            })
        
        # Sort by relevance score descending
        trend_relevances.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        # Limit results
        trend_relevances = trend_relevances[:limit]
        
        logger.info(
            f"Trends computed for creator",
            creator_id=creator_id,
            total_trends=len(trend_relevances)
        )
        
        return TrendsResponse(
            creator_id=creator_id,
            trends=trend_relevances,
            total_trends=len(trend_relevances)
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to get trends: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error getting trends: {str(e)}")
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
        "service": "content",
        "version": "1.0.0"
    }


# Helper Functions
def _compute_trend_relevance(creator: Dict[str, Any], trend: Dict[str, Any]) -> float:
    """
    Compute relevance score for a trend to a creator.
    
    Uses weighted formula:
    - Embedding similarity: 50%
    - Niche tag overlap: 30%
    - Audience demographic match: 20%
    
    Args:
        creator: Creator profile dictionary
        trend: Trend dictionary
    
    Returns:
        Relevance score (0.0 to 1.0)
    
    Requirements: 13.2
    """
    # Embedding similarity (50% weight)
    embedding_sim = 0.0
    if 'embedding_vector' in creator and 'embedding_vector' in trend:
        # Check model version compatibility
        creator_version = creator.get('embedding_model_version', '')
        trend_version = trend.get('embedding_model_version', '')
        
        if creator_version == trend_version:
            embedding_sim = _cosine_similarity(
                creator['embedding_vector'],
                trend['embedding_vector']
            )
    
    # Niche tag overlap (30% weight)
    niche_overlap = 0.0
    creator_niches = set(creator.get('niche_tags', []))
    trend_category = trend.get('category', '')
    
    # Check if trend category matches any creator niche
    if trend_category.lower() in [n.lower() for n in creator_niches]:
        niche_overlap = 1.0
    else:
        # Partial match based on keywords
        trend_name_lower = trend.get('trend_name', '').lower()
        matching_niches = sum(1 for niche in creator_niches if niche.lower() in trend_name_lower)
        if creator_niches:
            niche_overlap = min(matching_niches / len(creator_niches), 1.0)
    
    # Audience demographic match (20% weight)
    demographic_match = 0.0
    creator_demographics = creator.get('audience_demographics', {})
    trend_demographics = trend.get('target_demographics', {})
    
    if creator_demographics and trend_demographics:
        # Country overlap
        creator_countries = set(creator_demographics.get('countries', []))
        trend_countries = set(trend_demographics.get('countries', []))
        
        if creator_countries and trend_countries:
            country_overlap = len(creator_countries & trend_countries) / len(creator_countries | trend_countries)
        else:
            country_overlap = 0.5  # Neutral if no data
        
        # Age group overlap
        creator_ages = set(creator_demographics.get('age_groups', []))
        trend_ages = set(trend_demographics.get('age_groups', []))
        
        if creator_ages and trend_ages:
            age_overlap = len(creator_ages & trend_ages) / len(creator_ages | trend_ages)
        else:
            age_overlap = 0.5  # Neutral if no data
        
        demographic_match = (country_overlap * 0.6 + age_overlap * 0.4)
    else:
        demographic_match = 0.5  # Neutral if no demographic data
    
    # Calculate weighted relevance score
    relevance_score = (
        embedding_sim * 0.5 +
        niche_overlap * 0.3 +
        demographic_match * 0.2
    )
    
    return relevance_score


def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Compute cosine similarity between two vectors.
    
    Args:
        vec1: First vector
        vec2: Second vector
    
    Returns:
        Cosine similarity (0.0 to 1.0)
    """
    if len(vec1) != len(vec2):
        return 0.0
    
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    magnitude1 = sum(a * a for a in vec1) ** 0.5
    magnitude2 = sum(b * b for b in vec2) ** 0.5
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    
    return dot_product / (magnitude1 * magnitude2)


# Lambda handler
handler = Mangum(app)
