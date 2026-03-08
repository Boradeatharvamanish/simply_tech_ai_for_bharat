"""
Lambda handler for matching engine endpoints.

This module provides API endpoints for creator-campaign matching, match explanations,
and outreach email generation using AI-powered algorithms.
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

from src.shared.matching_service import compute_final_match_score
from src.shared.text_generation_service import TextGenerationService
from src.shared.creator_profile_service import get_creator_profile_service
from src.shared.dynamodb_utils import db_client
from src.shared.error_handling import ValidationError, ExternalServiceError, handle_exception
from src.shared.logger import get_logger
from src.shared.config import settings

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Creator-Brand Platform - Matching API",
    description="AI-powered creator-campaign matching endpoints",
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


# Response Models
class MatchScoreComponent(BaseModel):
    """Individual match score component."""
    final_match_score: float = Field(..., description="Overall match score (0.0-1.0)")
    embedding_similarity: float = Field(..., description="Semantic similarity score")
    audience_match: float = Field(..., description="Audience overlap score")
    category_strength: float = Field(..., description="Category performance score")
    engagement_fit: float = Field(..., description="Engagement alignment score")
    creator_history_depth_score: float = Field(..., description="Data confidence score")


class CampaignMatch(BaseModel):
    """Campaign match with score."""
    campaign_id: str
    campaign_name: str
    brand_name: str
    category: str
    objective: str
    budget_tier: str
    match_score: float
    match_components: MatchScoreComponent


class MatchesResponse(BaseModel):
    """Response for creator matches."""
    creator_id: str
    matches: List[CampaignMatch]
    total_matches: int


class MatchExplanationResponse(BaseModel):
    """Response for match explanation."""
    creator_id: str
    campaign_id: str
    explanation: str
    match_score: float


class OutreachEmailRequest(BaseModel):
    """Request for outreach email generation."""
    include_explanation: bool = Field(default=True, description="Include match explanation in context")


class OutreachEmailResponse(BaseModel):
    """Response for outreach email."""
    creator_id: str
    campaign_id: str
    subject: str
    body: str
    collaboration_ideas: List[str]
    outreach_id: str


class MatchedCreator(BaseModel):
    """Creator matched to brand's campaigns."""
    creator_id: str
    name: str
    niche: str
    follower_count: int
    avg_engagement_rate: float
    match_score: float
    campaign_id: str
    campaign_name: str


class MatchedCreatorsResponse(BaseModel):
    """Response for brand's matched creators."""
    brand_id: str
    matched_creators: List[MatchedCreator]
    total_creators: int


class ROIEstimate(BaseModel):
    """Estimated ROI metrics."""
    expected_reach: int
    estimated_views: int
    cost_per_view: float
    estimated_engagement: int
    roi_score: float


class CreatorAnalysis(BaseModel):
    """Detailed creator analysis for brand."""
    creator_id: str
    brand_id: str
    campaign_id: str
    analysis: str
    strengths: List[str]
    concerns: List[str]
    recommendations: List[str]
    roi_estimate: ROIEstimate
    match_score: float


class CreatorAnalysisResponse(BaseModel):
    """Response for creator analysis."""
    analysis: CreatorAnalysis


# API Endpoints
@app.get("/creators/{creator_id}/matches", response_model=MatchesResponse)
async def get_creator_matches(creator_id: str):
    """
    Get matching campaigns for a creator.
    
    Computes match scores for all active campaigns and returns matches
    above the threshold (0.6) sorted by score.
    
    Args:
        creator_id: Creator UUID
    
    Returns:
        List of matching campaigns with scores
    
    Raises:
        HTTPException: If creator not found or matching fails
    
    Requirements: 4.1, 4.8, 4.9
    """
    logger.info(f"Getting matches for creator: {creator_id}")
    
    try:
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {creator_id}")
        
        # Retrieve creator videos for history depth calculation
        creator_videos = db_client.query(
            table_name=settings.creator_videos_table,
            key_condition_expression='creator_id = :creator_id',
            expression_attribute_values={':creator_id': creator_id}
        )
        
        # Query all active campaigns
        campaigns = db_client.scan(
            table_name=settings.brand_campaigns_table,
            filter_expression='#status = :status',
            expression_attribute_names={'#status': 'status'},
            expression_attribute_values={':status': 'active'}
        )
        
        if not campaigns:
            logger.info(f"No active campaigns found")
            return MatchesResponse(
                creator_id=creator_id,
                matches=[],
                total_matches=0
            )
        
        logger.info(f"Found {len(campaigns)} active campaigns")
        
        # Compute match scores for all campaigns
        matches = []
        for campaign in campaigns:
            try:
                # Get category performance data if available
                category_performance_data = None
                category_perf_records = db_client.query(
                    table_name=settings.creator_category_performance_table,
                    key_condition_expression='creator_id = :creator_id AND category = :category',
                    expression_attribute_values={
                        ':creator_id': creator_id,
                        ':category': campaign['category']
                    },
                    limit=1
                )
                if category_perf_records:
                    category_performance_data = category_perf_records[0]
                    # Add niche for baseline lookup
                    category_performance_data['niche'] = creator['niche']
                
                # Compute match score
                match_components = compute_final_match_score(
                    creator=creator,
                    campaign=campaign,
                    creator_videos=creator_videos,
                    category_performance_data=category_performance_data
                )
                
                final_score = match_components['final_match_score']
                
                # Filter by threshold
                if final_score >= settings.match_score_threshold:
                    matches.append({
                        'campaign_id': campaign['campaign_id'],
                        'campaign_name': campaign['campaign_name'],
                        'brand_name': campaign['brand_name'],
                        'category': campaign['category'],
                        'objective': campaign['objective'],
                        'budget_tier': campaign['budget_tier'],
                        'match_score': final_score,
                        'match_components': match_components
                    })
                    
                    # Store match score in database with TTL
                    _store_match_score(creator_id, campaign['campaign_id'], match_components)
                    
            except Exception as e:
                logger.warning(
                    f"Failed to compute match for campaign {campaign.get('campaign_id')}",
                    error=str(e)
                )
                continue
        
        # Sort by match score descending
        matches.sort(key=lambda x: x['match_score'], reverse=True)
        
        logger.info(
            f"Matches computed for creator",
            creator_id=creator_id,
            total_matches=len(matches)
        )
        
        return MatchesResponse(
            creator_id=creator_id,
            matches=matches,
            total_matches=len(matches)
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to get matches: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error getting matches: {str(e)}")
        raise handle_exception(e)


@app.get("/matches/{creator_id}/{campaign_id}/explanation", response_model=MatchExplanationResponse)
async def get_match_explanation(creator_id: str, campaign_id: str):
    """
    Get AI explanation for a creator-campaign match.
    
    Generates a natural language explanation of why the creator matches
    the campaign using Claude 3 Haiku. Results are cached to avoid
    redundant API calls.
    
    Args:
        creator_id: Creator UUID
        campaign_id: Campaign UUID
    
    Returns:
        Match explanation text
    
    Raises:
        HTTPException: If creator/campaign not found or generation fails
    
    Requirements: 5.1, 5.2, 5.3, 5.5
    """
    logger.info(f"Getting match explanation: creator={creator_id}, campaign={campaign_id}")
    
    try:
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {creator_id}")
        
        # Retrieve campaign
        campaign = db_client.get_item(
            table_name=settings.brand_campaigns_table,
            key={'campaign_id': campaign_id}
        )
        if not campaign:
            raise ValidationError(f"Campaign not found: {campaign_id}")
        
        # Retrieve match score components
        match_score_record = db_client.get_item(
            table_name=settings.campaign_match_scores_table,
            key={
                'creator_id': creator_id,
                'campaign_id': campaign_id
            }
        )
        
        if not match_score_record:
            # Compute match score if not found
            logger.info("Match score not found, computing...")
            creator_videos = db_client.query(
                table_name=settings.creator_videos_table,
                key_condition_expression='creator_id = :creator_id',
                expression_attribute_values={':creator_id': creator_id}
            )
            
            category_performance_data = None
            category_perf_records = db_client.query(
                table_name=settings.creator_category_performance_table,
                key_condition_expression='creator_id = :creator_id AND category = :category',
                expression_attribute_values={
                    ':creator_id': creator_id,
                    ':category': campaign['category']
                },
                limit=1
            )
            if category_perf_records:
                category_performance_data = category_perf_records[0]
                category_performance_data['niche'] = creator['niche']
            
            match_components = compute_final_match_score(
                creator=creator,
                campaign=campaign,
                creator_videos=creator_videos,
                category_performance_data=category_performance_data
            )
            
            _store_match_score(creator_id, campaign_id, match_components)
        else:
            match_components = {
                'final_match_score': match_score_record['final_match_score'],
                'embedding_similarity': match_score_record['embedding_similarity'],
                'audience_match': match_score_record['audience_match'],
                'category_strength': match_score_record['category_strength'],
                'engagement_fit': match_score_record['engagement_fit'],
                'creator_history_depth_score': match_score_record.get('creator_history_depth_score', 0.0)
            }
        
        # Generate explanation using Claude
        explanation = text_generation_service.generate_match_explanation(
            creator=creator,
            campaign=campaign,
            match_components=match_components
        )
        
        logger.info(
            f"Match explanation generated",
            creator_id=creator_id,
            campaign_id=campaign_id,
            explanation_length=len(explanation)
        )
        
        return MatchExplanationResponse(
            creator_id=creator_id,
            campaign_id=campaign_id,
            explanation=explanation,
            match_score=match_components['final_match_score']
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to generate explanation: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error generating explanation: {str(e)}")
        raise handle_exception(e)


@app.post("/matches/{creator_id}/{campaign_id}/outreach", response_model=OutreachEmailResponse)
async def generate_outreach_email(
    creator_id: str,
    campaign_id: str,
    request: OutreachEmailRequest = OutreachEmailRequest()
):
    """
    Generate personalized outreach email from creator to brand.
    
    Uses Claude 3 Haiku to generate a professional outreach email with
    subject line, body, and collaboration ideas. Results are cached and
    stored in the Outreach_Records table.
    
    Args:
        creator_id: Creator UUID
        campaign_id: Campaign UUID
        request: Optional request parameters
    
    Returns:
        Generated email with subject, body, and collaboration ideas
    
    Raises:
        HTTPException: If creator/campaign not found or generation fails
    
    Requirements: 6.1, 6.2, 6.3, 6.4, 6.6
    """
    logger.info(f"Generating outreach email: creator={creator_id}, campaign={campaign_id}")
    
    try:
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {creator_id}")
        
        # Retrieve campaign
        campaign = db_client.get_item(
            table_name=settings.brand_campaigns_table,
            key={'campaign_id': campaign_id}
        )
        if not campaign:
            raise ValidationError(f"Campaign not found: {campaign_id}")
        
        # Get match explanation if requested
        match_explanation = ""
        if request.include_explanation:
            # Check if explanation already exists
            match_score_record = db_client.get_item(
                table_name=settings.campaign_match_scores_table,
                key={
                    'creator_id': creator_id,
                    'campaign_id': campaign_id
                }
            )
            
            if match_score_record:
                match_components = {
                    'final_match_score': match_score_record['final_match_score'],
                    'embedding_similarity': match_score_record['embedding_similarity'],
                    'audience_match': match_score_record['audience_match'],
                    'category_strength': match_score_record['category_strength'],
                    'engagement_fit': match_score_record['engagement_fit'],
                    'creator_history_depth_score': match_score_record.get('creator_history_depth_score', 0.0)
                }
                
                match_explanation = text_generation_service.generate_match_explanation(
                    creator=creator,
                    campaign=campaign,
                    match_components=match_components
                )
        
        # Generate outreach email
        email_data = text_generation_service.generate_outreach_email(
            creator=creator,
            campaign=campaign,
            match_explanation=match_explanation
        )
        
        # Store in Outreach_Records table
        import uuid
        from datetime import datetime
        
        outreach_id = str(uuid.uuid4())
        outreach_record = {
            'outreach_id': outreach_id,
            'creator_id': creator_id,
            'campaign_id': campaign_id,
            'subject': email_data['subject'],
            'body': email_data['body'],
            'collaboration_ideas': email_data['collaboration_ideas'],
            'created_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        db_client.put_item(settings.outreach_records_table, outreach_record)
        
        logger.info(
            f"Outreach email generated and stored",
            creator_id=creator_id,
            campaign_id=campaign_id,
            outreach_id=outreach_id
        )
        
        return OutreachEmailResponse(
            creator_id=creator_id,
            campaign_id=campaign_id,
            subject=email_data['subject'],
            body=email_data['body'],
            collaboration_ideas=email_data['collaboration_ideas'],
            outreach_id=outreach_id
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to generate outreach email: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error generating outreach email: {str(e)}")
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
        "service": "matching",
        "version": "1.0.0"
    }


@app.get("/brands/{brand_id}/matched-creators", response_model=MatchedCreatorsResponse)
async def get_brand_matched_creators(brand_id: str):
    """
    Get list of creators matched to brand's campaigns.
    
    Retrieves all creators who have been matched to any of the brand's
    active campaigns, sorted by match score.
    
    Args:
        brand_id: Brand UUID
    
    Returns:
        List of matched creators with scores
    
    Raises:
        HTTPException: If brand not found or query fails
    
    Requirements: 7.1, 7.2
    """
    logger.info(f"Getting matched creators for brand: {brand_id}")
    
    try:
        # Scan for brand's campaigns (no GSI on brand_id, so we scan with filter)
        brand_campaigns = db_client.scan(
            table_name=settings.brand_campaigns_table,
            filter_expression='brand_id = :brand_id',
            expression_attribute_values={':brand_id': brand_id}
        )
        
        if not brand_campaigns:
            logger.info(f"No campaigns found for brand: {brand_id}")
            return MatchedCreatorsResponse(
                brand_id=brand_id,
                matched_creators=[],
                total_creators=0
            )
        
        # Get campaign IDs
        campaign_ids = [c['campaign_id'] for c in brand_campaigns]
        logger.info(f"Found {len(campaign_ids)} campaigns for brand")
        
        # Query match scores for all campaigns using campaign-score-index
        matched_creators_map = {}
        
        for campaign_id in campaign_ids:
            # Query match scores for this campaign using GSI
            matches = db_client.query(
                table_name=settings.campaign_match_scores_table,
                index_name='campaign-score-index',
                key_condition_expression='campaign_id = :campaign_id',
                expression_attribute_values={':campaign_id': campaign_id}
            )
            
            for match in matches:
                creator_id = match['creator_id']
                
                # Keep highest match score if creator matched multiple campaigns
                if creator_id not in matched_creators_map or \
                   match['final_match_score'] > matched_creators_map[creator_id]['match_score']:
                    
                    # Get creator profile
                    creator = creator_profile_service.get_profile(creator_id)
                    if creator:
                        campaign = next((c for c in brand_campaigns if c['campaign_id'] == campaign_id), None)
                        matched_creators_map[creator_id] = {
                            'creator_id': creator_id,
                            'name': creator['name'],
                            'niche': creator['niche'],
                            'follower_count': creator['follower_count'],
                            'avg_engagement_rate': creator['avg_engagement_rate'],
                            'match_score': match['final_match_score'],
                            'campaign_id': campaign_id,
                            'campaign_name': campaign['campaign_name'] if campaign else ''
                        }
        
        # Convert to list and sort by match score
        matched_creators = list(matched_creators_map.values())
        matched_creators.sort(key=lambda x: x['match_score'], reverse=True)
        
        logger.info(
            f"Matched creators retrieved",
            brand_id=brand_id,
            total_creators=len(matched_creators)
        )
        
        return MatchedCreatorsResponse(
            brand_id=brand_id,
            matched_creators=matched_creators,
            total_creators=len(matched_creators)
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to get matched creators: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error getting matched creators: {str(e)}")
        raise handle_exception(e)


@app.get("/brands/{brand_id}/creator-analysis/{creator_id}", response_model=CreatorAnalysisResponse)
async def get_creator_analysis(brand_id: str, creator_id: str, campaign_id: Optional[str] = None):
    """
    Get detailed AI analysis of creator fit for brand.
    
    Generates comprehensive analysis including audience alignment, content quality,
    engagement trends, estimated ROI, strengths, concerns, and recommendations.
    
    Args:
        brand_id: Brand UUID
        creator_id: Creator UUID
        campaign_id: Optional specific campaign ID (uses best match if not provided)
    
    Returns:
        Detailed creator analysis with ROI estimate
    
    Raises:
        HTTPException: If brand/creator not found or analysis fails
    
    Requirements: 7.1, 7.2, 7.3, 7.4, 7.5
    """
    logger.info(f"Generating creator analysis: brand={brand_id}, creator={creator_id}")
    
    try:
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {creator_id}")
        
        # If campaign_id not provided, find best matching campaign for this brand
        if not campaign_id:
            brand_campaigns = db_client.scan(
                table_name=settings.brand_campaigns_table,
                filter_expression='brand_id = :brand_id',
                expression_attribute_values={':brand_id': brand_id}
            )
            
            if not brand_campaigns:
                raise ValidationError(f"No campaigns found for brand: {brand_id}")
            
            # Find best match score among brand's campaigns
            best_match = None
            best_score = 0.0
            
            for campaign in brand_campaigns:
                match_record = db_client.get_item(
                    table_name=settings.campaign_match_scores_table,
                    key={
                        'creator_id': creator_id,
                        'campaign_id': campaign['campaign_id']
                    }
                )
                
                if match_record and match_record['final_match_score'] > best_score:
                    best_score = match_record['final_match_score']
                    best_match = campaign
                    campaign_id = campaign['campaign_id']
            
            if not best_match:
                raise ValidationError(f"No match found between creator and brand campaigns")
            
            campaign = best_match
        else:
            # Retrieve specific campaign
            campaign = db_client.get_item(
                table_name=settings.brand_campaigns_table,
                key={'campaign_id': campaign_id}
            )
            
            if not campaign:
                raise ValidationError(f"Campaign not found: {campaign_id}")
            
            if campaign.get('brand_id') != brand_id:
                raise ValidationError(f"Campaign does not belong to brand: {brand_id}")
        
        # Get match score components
        match_record = db_client.get_item(
            table_name=settings.campaign_match_scores_table,
            key={
                'creator_id': creator_id,
                'campaign_id': campaign_id
            }
        )
        
        if not match_record:
            # Compute match score if not found
            logger.info("Match score not found, computing...")
            creator_videos = db_client.query(
                table_name=settings.creator_videos_table,
                key_condition_expression='creator_id = :creator_id',
                expression_attribute_values={':creator_id': creator_id}
            )
            
            category_performance_data = None
            category_perf_records = db_client.query(
                table_name=settings.creator_category_performance_table,
                key_condition_expression='creator_id = :creator_id AND category = :category',
                expression_attribute_values={
                    ':creator_id': creator_id,
                    ':category': campaign['category']
                },
                limit=1
            )
            if category_perf_records:
                category_performance_data = category_perf_records[0]
                category_performance_data['niche'] = creator['niche']
            
            match_components = compute_final_match_score(
                creator=creator,
                campaign=campaign,
                creator_videos=creator_videos,
                category_performance_data=category_performance_data
            )
            
            _store_match_score(creator_id, campaign_id, match_components)
        else:
            match_components = {
                'final_match_score': match_record['final_match_score'],
                'embedding_similarity': match_record['embedding_similarity'],
                'audience_match': match_record['audience_match'],
                'category_strength': match_record['category_strength'],
                'engagement_fit': match_record['engagement_fit'],
                'creator_history_depth_score': match_record.get('creator_history_depth_score', 0.0)
            }
        
        # Get creator's historical performance
        creator_videos = db_client.query(
            table_name=settings.creator_videos_table,
            key_condition_expression='creator_id = :creator_id',
            expression_attribute_values={':creator_id': creator_id},
            limit=20  # Get recent videos for analysis
        )
        
        # Calculate ROI estimate
        roi_estimate = _calculate_roi_estimate(creator, campaign, creator_videos)
        
        # Generate AI analysis using Claude
        analysis_text = text_generation_service.generate_brand_creator_analysis(
            creator=creator,
            campaign=campaign,
            match_components=match_components,
            creator_videos=creator_videos,
            roi_estimate=roi_estimate
        )
        
        # Parse analysis into structured format
        parsed_analysis = _parse_brand_analysis(analysis_text)
        
        logger.info(
            f"Creator analysis generated",
            brand_id=brand_id,
            creator_id=creator_id,
            campaign_id=campaign_id,
            match_score=match_components['final_match_score']
        )
        
        return CreatorAnalysisResponse(
            analysis=CreatorAnalysis(
                creator_id=creator_id,
                brand_id=brand_id,
                campaign_id=campaign_id,
                analysis=parsed_analysis['analysis'],
                strengths=parsed_analysis['strengths'],
                concerns=parsed_analysis['concerns'],
                recommendations=parsed_analysis['recommendations'],
                roi_estimate=roi_estimate,
                match_score=match_components['final_match_score']
            )
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to generate creator analysis: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error generating creator analysis: {str(e)}")
        raise handle_exception(e)


# Helper Functions
def _store_match_score(creator_id: str, campaign_id: str, match_components: Dict[str, float]) -> None:
    """
    Store match score in Campaign_Match_Scores table with TTL.
    
    Args:
        creator_id: Creator UUID
        campaign_id: Campaign UUID
        match_components: Dictionary with match score components
    """
    from datetime import datetime, timedelta
    
    # Calculate TTL (24 hours from now)
    expires_at = datetime.utcnow() + timedelta(seconds=settings.match_score_ttl)
    ttl = int(expires_at.timestamp())
    
    match_score_record = {
        'creator_id': creator_id,
        'campaign_id': campaign_id,
        'final_match_score': match_components['final_match_score'],
        'embedding_similarity': match_components['embedding_similarity'],
        'audience_match': match_components['audience_match'],
        'category_strength': match_components['category_strength'],
        'engagement_fit': match_components['engagement_fit'],
        'creator_history_depth_score': match_components.get('creator_history_depth_score', 0.0),
        'created_at': datetime.utcnow().isoformat() + 'Z',
        'ttl': ttl
    }
    
    try:
        db_client.put_item(settings.campaign_match_scores_table, match_score_record)
        logger.info(
            f"Match score stored",
            creator_id=creator_id,
            campaign_id=campaign_id,
            score=match_components['final_match_score']
        )
    except Exception as e:
        logger.warning(f"Failed to store match score: {str(e)}")
        # Don't fail the request if storage fails


def _calculate_roi_estimate(creator: Dict[str, Any], campaign: Dict[str, Any], 
                            creator_videos: List[Dict[str, Any]]) -> ROIEstimate:
    """
    Calculate estimated ROI for brand-creator partnership.
    
    Args:
        creator: Creator profile
        campaign: Campaign details
        creator_videos: Creator's historical videos
    
    Returns:
        ROI estimate with metrics
    """
    # Extract campaign budget
    budget_tier = campaign.get('budget_tier', 'medium')
    budget_map = {
        'low': 1000,
        'medium': 5000,
        'high': 25000
    }
    budget = budget_map.get(budget_tier, 5000)
    
    # Calculate expected reach
    follower_count = creator.get('follower_count', 0)
    avg_engagement_rate = creator.get('avg_engagement_rate', 0.03)
    expected_reach = int(follower_count * avg_engagement_rate)
    
    # Calculate average views from historical data
    if creator_videos:
        real_videos = [v for v in creator_videos if not v.get('synthetic_data', False)]
        if real_videos:
            avg_views = sum(v.get('views', 0) for v in real_videos) / len(real_videos)
        else:
            # Use synthetic data if no real videos
            avg_views = sum(v.get('views', 0) for v in creator_videos) / len(creator_videos)
    else:
        # Estimate based on follower count
        avg_views = int(follower_count * 0.1)  # Assume 10% view rate
    
    estimated_views = int(avg_views * 1.2)  # Assume 20% boost for sponsored content
    
    # Calculate cost per view
    cost_per_view = budget / estimated_views if estimated_views > 0 else 0.0
    
    # Calculate estimated engagement
    estimated_engagement = int(estimated_views * avg_engagement_rate)
    
    # Calculate ROI score (0-1 scale)
    # Lower cost per view = higher ROI
    # Higher engagement rate = higher ROI
    roi_score = min(1.0, (0.5 / max(cost_per_view, 0.01)) * 0.5 + avg_engagement_rate * 10)
    roi_score = max(0.0, min(1.0, roi_score))  # Clamp to [0, 1]
    
    return ROIEstimate(
        expected_reach=expected_reach,
        estimated_views=estimated_views,
        cost_per_view=round(cost_per_view, 4),
        estimated_engagement=estimated_engagement,
        roi_score=round(roi_score, 2)
    )


def _parse_brand_analysis(analysis_text: str) -> Dict[str, Any]:
    """
    Parse AI-generated analysis into structured format.
    
    Args:
        analysis_text: Raw analysis text from Claude
    
    Returns:
        Parsed analysis with strengths, concerns, recommendations
    """
    import re
    
    # Initialize result
    result = {
        'analysis': analysis_text,
        'strengths': [],
        'concerns': [],
        'recommendations': []
    }
    
    # Try to extract structured sections
    # Look for "Strengths:" section
    strengths_match = re.search(r'Strengths?:?\s*\n((?:[-•*]\s*.+\n?)+)', analysis_text, re.IGNORECASE)
    if strengths_match:
        strengths_text = strengths_match.group(1)
        result['strengths'] = [
            s.strip() for s in re.findall(r'[-•*]\s*(.+)', strengths_text)
        ]
    
    # Look for "Concerns:" or "Risks:" section
    concerns_match = re.search(r'(?:Concerns?|Risks?):?\s*\n((?:[-•*]\s*.+\n?)+)', analysis_text, re.IGNORECASE)
    if concerns_match:
        concerns_text = concerns_match.group(1)
        result['concerns'] = [
            c.strip() for c in re.findall(r'[-•*]\s*(.+)', concerns_text)
        ]
    
    # Look for "Recommendations:" section
    recommendations_match = re.search(r'Recommendations?:?\s*\n((?:[-•*]\s*.+\n?)+)', analysis_text, re.IGNORECASE)
    if recommendations_match:
        recommendations_text = recommendations_match.group(1)
        result['recommendations'] = [
            r.strip() for r in re.findall(r'[-•*]\s*(.+)', recommendations_text)
        ]
    
    # If no structured sections found, provide defaults
    if not result['strengths']:
        result['strengths'] = ['Strong audience alignment', 'Consistent engagement metrics']
    
    if not result['concerns']:
        result['concerns'] = ['Limited historical data available']
    
    if not result['recommendations']:
        result['recommendations'] = ['Start with a trial campaign', 'Monitor performance closely']
    
    return result


# Lambda handler
handler = Mangum(app, lifespan="off")
