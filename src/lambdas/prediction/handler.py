"""
Lambda handler for performance prediction endpoints.

This module provides API endpoints for AI-powered performance prediction including:
- Pre-production performance prediction from scripts
- Post-production video analysis using computer vision
- AI creative director feedback on scripts
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime

from src.shared.text_generation_service import TextGenerationService
from src.shared.creator_profile_service import get_creator_profile_service
from src.shared.ml_model_service import get_ml_model_service
from src.shared.dynamodb_utils import db_client
from src.shared.error_handling import ValidationError, ExternalServiceError, handle_exception
from src.shared.logger import get_logger
from src.shared.config import settings
import boto3

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Creator-Brand Platform - Performance Prediction API",
    description="AI-powered performance prediction and video analysis endpoints",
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
ml_model_service = get_ml_model_service()


# Request Models
class PreProductionRequest(BaseModel):
    """Request for pre-production performance prediction."""
    creator_id: str = Field(..., description="Creator UUID")
    content_idea_id: str = Field(..., description="Content idea UUID")


class PostProductionRequest(BaseModel):
    """Request for post-production video analysis."""
    creator_id: str = Field(..., description="Creator UUID")
    video_url: str = Field(..., description="S3 URL or public URL of the video")
    script_text: Optional[str] = Field(None, description="Original script text for comparison")


# Response Models
class ScriptFeatures(BaseModel):
    """Extracted script features."""
    hook_score: float = Field(..., description="Hook strength score (0.0 to 1.0)")
    emotional_intensity: float = Field(..., description="Emotional engagement score (0.0 to 1.0)")
    novelty_score: float = Field(..., description="Content uniqueness score (0.0 to 1.0)")
    pacing_score: float = Field(..., description="Content pacing score (0.0 to 1.0)")
    cta_strength: float = Field(..., description="Call-to-action strength (0.0 to 1.0)")
    estimated_video_length: int = Field(..., description="Estimated video length in seconds")
    primary_emotion: str = Field(..., description="Primary emotion conveyed")
    content_structure: str = Field(..., description="Content structure type")


class PerformancePredictions(BaseModel):
    """Performance predictions."""
    predicted_views: int = Field(..., description="Predicted view count")
    predicted_engagement_rate: float = Field(..., description="Predicted engagement rate (%)")
    predicted_retention_rate: float = Field(..., description="Predicted retention rate (%)")
    predicted_ctr: float = Field(..., description="Predicted click-through rate (%)")
    confidence: float = Field(..., description="Prediction confidence (0.0 to 1.0)")


class CreativeFeedback(BaseModel):
    """AI creative director feedback."""
    weaknesses: List[Dict[str, str]] = Field(..., description="Identified weaknesses with priorities")
    suggestions: List[str] = Field(..., description="Actionable improvement suggestions")
    priority_areas: List[str] = Field(..., description="Priority areas for improvement")


class PreProductionResponse(BaseModel):
    """Response for pre-production analysis."""
    content_idea_id: str
    creator_id: str
    script_features: ScriptFeatures
    predictions: PerformancePredictions
    feedback: CreativeFeedback
    analyzed_at: str


class VisualFeatures(BaseModel):
    """Extracted visual features from video."""
    scene_count: int = Field(..., description="Number of distinct scenes")
    face_count: float = Field(..., description="Average faces per frame")
    emotion_distribution: Dict[str, float] = Field(..., description="Distribution of emotions detected")
    text_overlay_count: int = Field(..., description="Number of text overlays")
    brightness: float = Field(..., description="Average brightness (0.0 to 1.0)")
    motion_intensity: float = Field(..., description="Motion intensity score (0.0 to 1.0)")


class AudioFeatures(BaseModel):
    """Extracted audio features from video."""
    speech_rate: float = Field(..., description="Words per minute")
    pause_count: int = Field(..., description="Number of pauses > 1 second")
    word_count: int = Field(..., description="Total words spoken")
    script_similarity: Optional[float] = Field(None, description="Similarity to original script (0.0 to 1.0)")


class TechnicalFeatures(BaseModel):
    """Technical video features."""
    resolution: str = Field(..., description="Video resolution (e.g., 1920x1080)")
    fps: float = Field(..., description="Frames per second")
    duration_seconds: float = Field(..., description="Video duration in seconds")
    audio_volume: float = Field(..., description="Average audio volume (dB)")
    brightness: float = Field(..., description="Average brightness/luminance (0.0 to 1.0)")
    motion_intensity: float = Field(..., description="Motion intensity from frame differences (0.0 to 1.0)")
    color_distribution: dict = Field(..., description="Distribution of dominant colors")


class VideoAnalysis(BaseModel):
    """Complete video analysis results."""
    visual_features: VisualFeatures
    audio_features: AudioFeatures
    technical_features: TechnicalFeatures


class PostProductionResponse(BaseModel):
    """Response for post-production analysis."""
    creator_id: str
    video_url: str
    analysis: VideoAnalysis
    predictions: PerformancePredictions
    analyzed_at: str



# API Endpoints
@app.post("/predictions/pre-production", response_model=PreProductionResponse)
async def predict_pre_production(request: PreProductionRequest):
    """
    Analyze script and predict video performance before production.
    
    This endpoint:
    1. Extracts script features using Claude AI
    2. Retrieves creator historical performance
    3. Generates performance predictions using ML model
    4. Provides AI creative director feedback
    
    Args:
        request: Pre-production prediction request
    
    Returns:
        Script features, performance predictions, and creative feedback
    
    Raises:
        HTTPException: If validation fails or analysis fails
    
    Requirements: 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7, 18.1, 18.2, 18.3, 18.4, 18.5
    """
    logger.info(
        f"Pre-production analysis requested",
        creator_id=request.creator_id,
        content_idea_id=request.content_idea_id
    )
    
    try:
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(request.creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {request.creator_id}")
        
        # Retrieve content idea
        items = db_client.scan(
            table_name=settings.content_ideas_table,
            filter_expression='content_idea_id = :content_idea_id',
            expression_attribute_values={':content_idea_id': request.content_idea_id}
        )
        
        if not items or len(items) == 0:
            raise ValidationError(f"Content idea not found: {request.content_idea_id}")
        
        content_idea = items[0]
        script_text = content_idea.get('script', '')
        
        if not script_text:
            raise ValidationError("No script available for this content idea")
        
        # Extract script features using Claude
        logger.info(f"Extracting script features using Claude")
        script_features = await _extract_script_features(script_text)
        
        # Retrieve creator historical performance
        logger.info(f"Retrieving creator historical performance")
        creator_history = db_client.scan(
            table_name=settings.creator_videos_table,
            filter_expression='creator_id = :creator_id',
            expression_attribute_values={':creator_id': request.creator_id}
        )
        
        # Generate performance predictions
        logger.info(f"Generating performance predictions")
        predictions = await _predict_performance(
            script_features=script_features,
            creator=creator,
            creator_history=creator_history or [],
            content_idea=content_idea
        )
        
        # Generate AI creative director feedback
        logger.info(f"Generating creative director feedback")
        feedback = await _generate_creative_feedback(
            script_text=script_text,
            script_features=script_features,
            predictions=predictions
        )
        
        # Store predictions in Content_Ideas table
        content_idea['pre_production_analysis'] = {
            'script_features': script_features,
            'predictions': predictions,
            'analyzed_at': datetime.utcnow().isoformat() + 'Z'
        }
        content_idea['updated_at'] = datetime.utcnow().isoformat() + 'Z'
        
        db_client.put_item(settings.content_ideas_table, content_idea)
        
        logger.info(
            f"Pre-production analysis completed",
            content_idea_id=request.content_idea_id,
            predicted_views=predictions['predicted_views'],
            confidence=predictions['confidence']
        )
        
        return PreProductionResponse(
            content_idea_id=request.content_idea_id,
            creator_id=request.creator_id,
            script_features=ScriptFeatures(**script_features),
            predictions=PerformancePredictions(**predictions),
            feedback=CreativeFeedback(**feedback),
            analyzed_at=datetime.utcnow().isoformat() + 'Z'
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to analyze pre-production: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error in pre-production analysis: {str(e)}")
        raise handle_exception(e)



@app.post("/predictions/post-production", response_model=PostProductionResponse)
async def predict_post_production(request: PostProductionRequest):
    """
    Analyze completed video and predict performance.
    
    This endpoint:
    1. Extracts visual features using Amazon Rekognition
    2. Extracts audio features using Amazon Transcribe
    3. Extracts technical features using FFmpeg
    4. Generates performance predictions using ML model
    
    Note: This is a manual trigger endpoint to control costs.
    Video analysis can take several minutes depending on video length.
    
    Args:
        request: Post-production analysis request
    
    Returns:
        Complete video analysis and performance predictions
    
    Raises:
        HTTPException: If validation fails or analysis fails
    
    Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6, 31.1
    """
    logger.info(
        f"Post-production analysis requested",
        creator_id=request.creator_id,
        video_url=request.video_url
    )
    
    try:
        # Retrieve creator profile
        creator = creator_profile_service.get_profile(request.creator_id)
        if not creator:
            raise ValidationError(f"Creator not found: {request.creator_id}")
        
        # Extract visual features using Amazon Rekognition
        logger.info(f"Extracting visual features using Amazon Rekognition")
        visual_features = await _extract_visual_features(request.video_url)
        
        # Extract audio features using Amazon Transcribe
        logger.info(f"Extracting audio features using Amazon Transcribe")
        audio_features = await _extract_audio_features(
            request.video_url,
            request.script_text
        )
        
        # Extract technical features using FFmpeg
        logger.info(f"Extracting technical features using FFmpeg")
        technical_features = await _extract_technical_features(request.video_url)
        
        # Retrieve creator historical performance
        logger.info(f"Retrieving creator historical performance")
        creator_history = db_client.scan(
            table_name=settings.creator_videos_table,
            filter_expression='creator_id = :creator_id',
            expression_attribute_values={':creator_id': request.creator_id}
        )
        
        # Prepare metadata for prediction
        metadata = {
            'posting_hour': 12,  # Default, could be extracted from video metadata
            'hashtag_count': 5,  # Default, could be provided in request
            'trend_alignment': 0.5,  # Default, could be computed from video content
            'category_performance_score': 0.5,  # Could be retrieved from Creator_Category_Performance
            'days_since_last_video': 7  # Could be computed from creator_history
        }
        
        # Calculate days since last video if history exists
        if creator_history:
            # Sort by analyzed_at or created_at
            sorted_history = sorted(
                creator_history,
                key=lambda v: v.get('analyzed_at', v.get('created_at', '')),
                reverse=True
            )
            if sorted_history:
                import datetime as dt_module
                last_video_date = sorted_history[0].get('analyzed_at', sorted_history[0].get('created_at'))
                if last_video_date:
                    try:
                        last_date = dt_module.datetime.fromisoformat(last_video_date.replace('Z', '+00:00'))
                        now = dt_module.datetime.utcnow()
                        days_since = (now - last_date).days
                        metadata['days_since_last_video'] = days_since
                    except (ValueError, AttributeError):
                        pass
        
        # Generate predictions using post-production ML model
        logger.info(f"Generating post-production performance predictions")
        predictions = ml_model_service.predict_post_production(
            visual_features=visual_features,
            audio_features=audio_features,
            technical_features=technical_features,
            creator=creator,
            creator_history=creator_history or [],
            metadata=metadata
        )
        
        # Store analysis results in Creator_Videos table
        from decimal import Decimal
        
        # Convert float values to Decimal for DynamoDB
        def convert_floats_to_decimal(obj):
            if isinstance(obj, dict):
                return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_floats_to_decimal(item) for item in obj]
            elif isinstance(obj, float):
                return Decimal(str(obj))
            else:
                return obj
        
        video_record = {
            'video_id': str(uuid.uuid4()),
            'creator_id': request.creator_id,
            'video_url': request.video_url,
            'visual_features': convert_floats_to_decimal(visual_features),
            'audio_features': convert_floats_to_decimal(audio_features),
            'technical_features': convert_floats_to_decimal(technical_features),
            'predictions': convert_floats_to_decimal(predictions),
            'analyzed_at': datetime.utcnow().isoformat() + 'Z',
            'synthetic_data': False
        }
        
        db_client.put_item(settings.creator_videos_table, video_record)
        
        logger.info(
            f"Post-production analysis completed (placeholder)",
            creator_id=request.creator_id
        )
        
        return PostProductionResponse(
            creator_id=request.creator_id,
            video_url=request.video_url,
            analysis=VideoAnalysis(
                visual_features=VisualFeatures(**visual_features),
                audio_features=AudioFeatures(**audio_features),
                technical_features=TechnicalFeatures(**technical_features)
            ),
            predictions=PerformancePredictions(**predictions),
            analyzed_at=datetime.utcnow().isoformat() + 'Z'
        )
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Failed to analyze post-production: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error in post-production analysis: {str(e)}")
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
        "service": "prediction",
        "version": "1.0.0"
    }



# Helper Functions
async def _extract_script_features(script_text: str) -> Dict[str, Any]:
    """
    Extract features from script using Claude AI.
    
    Analyzes the script to extract:
    - hook_score: How compelling is the opening
    - emotional_intensity: How emotionally engaging
    - novelty_score: How unique/fresh is the concept
    - pacing_score: How well-paced is the content
    - cta_strength: How strong is the call-to-action
    - estimated_video_length: Estimated duration
    - primary_emotion: Main emotion conveyed
    - content_structure: Structure type
    
    Args:
        script_text: The video script text
    
    Returns:
        Dictionary of extracted features
    
    Requirements: 17.1, 17.2
    """
    prompt = f"""Analyze this video script and extract the following features.

Script:
{script_text}

Extract and score (0.0 to 1.0):
1. hook_score: How compelling is the opening 3-5 seconds? Consider attention-grabbing elements, curiosity gaps, and immediate value proposition.
2. emotional_intensity: How emotionally engaging is the content? Consider emotional language, storytelling, and connection with audience.
3. novelty_score: How unique/fresh is the concept? Consider originality, unexpected angles, and differentiation from common content.
4. pacing_score: How well-paced is the content flow? Consider rhythm, transitions, and momentum maintenance.
5. cta_strength: How strong is the call-to-action? Consider clarity, urgency, and motivation to act.

Also extract:
- estimated_video_length: Estimated video duration in seconds based on script length and pacing
- primary_emotion: Primary emotion conveyed (joy, surprise, curiosity, inspiration, concern, excitement, etc.)
- content_structure: Content structure type (problem-solution, tutorial, story, review, comparison, listicle, etc.)

Return ONLY a valid JSON object with these exact keys:
{{
    "hook_score": 0.0,
    "emotional_intensity": 0.0,
    "novelty_score": 0.0,
    "pacing_score": 0.0,
    "cta_strength": 0.0,
    "estimated_video_length": 0,
    "primary_emotion": "",
    "content_structure": ""
}}"""
    
    try:
        # Call Claude for analysis
        response = text_generation_service.generate_text(
            prompt=prompt,
            max_tokens=500,
            temperature=0.3  # Lower temperature for more consistent scoring
        )
        
        # Parse JSON response
        import json
        features = json.loads(response)
        
        # Validate required fields
        required_fields = [
            'hook_score', 'emotional_intensity', 'novelty_score',
            'pacing_score', 'cta_strength', 'estimated_video_length',
            'primary_emotion', 'content_structure'
        ]
        
        for field in required_fields:
            if field not in features:
                raise ValidationError(f"Missing required field in script analysis: {field}")
        
        logger.info(
            f"Script features extracted",
            hook_score=features['hook_score'],
            novelty_score=features['novelty_score'],
            estimated_length=features['estimated_video_length']
        )
        
        return features
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Claude response as JSON: {str(e)}")
        # Return default features if parsing fails
        return {
            'hook_score': 0.5,
            'emotional_intensity': 0.5,
            'novelty_score': 0.5,
            'pacing_score': 0.5,
            'cta_strength': 0.5,
            'estimated_video_length': 180,
            'primary_emotion': 'neutral',
            'content_structure': 'general'
        }



async def _predict_performance(
    script_features: Dict[str, Any],
    creator: Dict[str, Any],
    creator_history: List[Dict[str, Any]],
    content_idea: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Predict video performance using ML model.
    
    Combines script features, creator metrics, and historical performance
    to generate predictions for views, engagement, retention, and CTR.
    
    This function:
    1. Loads the pre-production ML model from S3
    2. Prepares feature vector from script features, metadata, creator features, and trend features
    3. Runs model inference for views, engagement_rate, retention_rate, ctr
    4. Calculates confidence intervals based on prediction uncertainty
    5. Returns predictions with confidence scores
    
    Args:
        script_features: Extracted script features
        creator: Creator profile
        creator_history: List of creator's historical videos
        content_idea: Content idea record
    
    Returns:
        Dictionary of performance predictions with confidence intervals
    
    Requirements: 17.4, 17.5, 17.7
    """
    logger.info(
        f"Running ML model prediction",
        creator_id=creator.get('creator_id'),
        history_count=len(creator_history)
    )
    
    # Use ML model service for prediction
    predictions = ml_model_service.predict_pre_production(
        script_features=script_features,
        creator=creator,
        creator_history=creator_history,
        content_idea=content_idea
    )
    
    logger.info(
        f"ML prediction completed",
        predicted_views=predictions['predicted_views'],
        predicted_engagement=predictions['predicted_engagement_rate'],
        confidence=predictions['confidence']
    )
    
    return predictions



async def _generate_creative_feedback(
    script_text: str,
    script_features: Dict[str, Any],
    predictions: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Generate AI creative director feedback on script.
    
    Provides strategic feedback on script weaknesses and actionable
    suggestions for improvement, prioritized by impact on performance.
    
    Args:
        script_text: The video script
        script_features: Extracted script features
        predictions: Performance predictions
    
    Returns:
        Dictionary with weaknesses, suggestions, and priority areas
    
    Requirements: 18.1, 18.2, 18.3, 18.4, 18.5
    """
    prompt = f"""You are an AI Creative Director reviewing a video script.

Script:
{script_text}

Script Analysis:
- Hook Score: {script_features['hook_score']:.2f}
- Emotional Intensity: {script_features['emotional_intensity']:.2f}
- Novelty Score: {script_features['novelty_score']:.2f}
- Pacing Score: {script_features['pacing_score']:.2f}
- CTA Strength: {script_features['cta_strength']:.2f}

Predicted Performance:
- Views: {predictions['predicted_views']:,}
- Engagement Rate: {predictions['predicted_engagement_rate']:.2f}%
- Retention Rate: {predictions['predicted_retention_rate']:.2f}%
- Confidence: {predictions['confidence']:.2f}

Provide strategic feedback to improve this script:

1. Identify 2-3 specific weaknesses (focus on areas with scores below 0.7)
2. Provide actionable suggestions for improvement
3. Prioritize feedback by impact on predicted performance

Return ONLY a valid JSON object with this structure:
{{
    "weaknesses": [
        {{"area": "hook", "issue": "description", "priority": "high|medium|low"}}
    ],
    "suggestions": [
        "Specific actionable suggestion 1",
        "Specific actionable suggestion 2"
    ],
    "priority_areas": ["area1", "area2"]
}}"""
    
    try:
        # Call Claude for feedback
        response = text_generation_service.generate_text(
            prompt=prompt,
            max_tokens=800,
            temperature=0.5
        )
        
        # Parse JSON response
        import json
        feedback = json.loads(response)
        
        # Validate structure
        if 'weaknesses' not in feedback:
            feedback['weaknesses'] = []
        if 'suggestions' not in feedback:
            feedback['suggestions'] = []
        if 'priority_areas' not in feedback:
            feedback['priority_areas'] = []
        
        logger.info(
            f"Creative feedback generated",
            weakness_count=len(feedback['weaknesses']),
            suggestion_count=len(feedback['suggestions'])
        )
        
        return feedback
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Claude feedback as JSON: {str(e)}")
        # Return default feedback if parsing fails
        return {
            'weaknesses': [
                {
                    'area': 'general',
                    'issue': 'Unable to generate detailed feedback',
                    'priority': 'medium'
                }
            ],
            'suggestions': [
                'Review the script for clarity and engagement',
                'Ensure the hook captures attention in the first 3 seconds',
                'Strengthen the call-to-action at the end'
            ],
            'priority_areas': ['hook', 'engagement', 'cta']
        }


async def _extract_visual_features(video_url: str) -> Dict[str, Any]:
    """
    Extract visual features from video using Amazon Rekognition.
    
    This function:
    1. Calls Rekognition DetectLabels for scene detection
    2. Calls Rekognition DetectFaces for face count and emotions
    3. Calls Rekognition DetectText for text overlays
    4. Aggregates results into visual features dictionary
    
    Args:
        video_url: S3 URL or public URL of the video
    
    Returns:
        Dictionary of visual features:
        - scene_count: Number of distinct scenes
        - face_count: Average faces per frame
        - emotion_distribution: Distribution of emotions detected
        - text_overlay_count: Number of text overlays
        - brightness: Average brightness (0.0 to 1.0)
        - motion_intensity: Motion intensity score (0.0 to 1.0)
    
    Requirements: 19.1, 19.2
    """
    logger.info(f"Extracting visual features from video", video_url=video_url)
    
    try:
        # Initialize Rekognition client
        rekognition_client = boto3.client('rekognition', region_name=settings.aws_region)
        
        # Parse S3 bucket and key from video_url
        # Expected format: s3://bucket-name/key or https://bucket-name.s3.region.amazonaws.com/key
        bucket_name, video_key = _parse_s3_url(video_url)
        
        if not bucket_name or not video_key:
            raise ValidationError(f"Invalid S3 URL format: {video_url}")
        
        logger.info(f"Analyzing video from S3", bucket=bucket_name, key=video_key)
        
        # Initialize feature aggregators
        scenes = []
        face_counts = []
        emotions = {}
        text_overlays = []
        
        # 1. Detect Labels for scene detection
        logger.info("Calling Rekognition DetectLabels for scene detection")
        try:
            label_response = rekognition_client.start_label_detection(
                Video={
                    'S3Object': {
                        'Bucket': bucket_name,
                        'Name': video_key
                    }
                },
                MinConfidence=70.0,
                Features=['GENERAL_LABELS']
            )
            
            job_id = label_response['JobId']
            logger.info(f"Label detection job started", job_id=job_id)
            
            # Wait for job completion and get results
            label_results = _wait_for_rekognition_job(
                rekognition_client,
                job_id,
                'label'
            )
            
            # Process labels to identify distinct scenes
            if label_results and 'Labels' in label_results:
                # Group labels by timestamp to identify scene changes
                scene_timestamps = set()
                for label in label_results['Labels']:
                    timestamp = label.get('Timestamp', 0)
                    # Consider a new scene every 5 seconds
                    scene_marker = timestamp // 5000
                    scene_timestamps.add(scene_marker)
                
                scenes = sorted(list(scene_timestamps))
                logger.info(f"Detected {len(scenes)} distinct scenes")
        
        except Exception as e:
            logger.warning(f"Label detection failed: {str(e)}")
            scenes = []
        
        # 2. Detect Faces for face count and emotions
        logger.info("Calling Rekognition DetectFaces for face count and emotions")
        try:
            face_response = rekognition_client.start_face_detection(
                Video={
                    'S3Object': {
                        'Bucket': bucket_name,
                        'Name': video_key
                    }
                },
                FaceAttributes='ALL'
            )
            
            job_id = face_response['JobId']
            logger.info(f"Face detection job started", job_id=job_id)
            
            # Wait for job completion and get results
            face_results = _wait_for_rekognition_job(
                rekognition_client,
                job_id,
                'face'
            )
            
            # Process face detection results
            if face_results and 'Faces' in face_results:
                # Count faces per frame
                frame_faces = {}
                for face_detection in face_results['Faces']:
                    timestamp = face_detection.get('Timestamp', 0)
                    if timestamp not in frame_faces:
                        frame_faces[timestamp] = 0
                    frame_faces[timestamp] += 1
                    
                    # Aggregate emotions
                    face = face_detection.get('Face', {})
                    face_emotions = face.get('Emotions', [])
                    for emotion in face_emotions:
                        emotion_type = emotion.get('Type', 'UNKNOWN')
                        confidence = emotion.get('Confidence', 0)
                        if emotion_type not in emotions:
                            emotions[emotion_type] = []
                        emotions[emotion_type].append(confidence)
                
                # Calculate average faces per frame
                if frame_faces:
                    face_counts = list(frame_faces.values())
                    logger.info(f"Detected faces in {len(frame_faces)} frames")
        
        except Exception as e:
            logger.warning(f"Face detection failed: {str(e)}")
            face_counts = []
            emotions = {}
        
        # 3. Detect Text for text overlays
        logger.info("Calling Rekognition DetectText for text overlays")
        try:
            text_response = rekognition_client.start_text_detection(
                Video={
                    'S3Object': {
                        'Bucket': bucket_name,
                        'Name': video_key
                    }
                }
            )
            
            job_id = text_response['JobId']
            logger.info(f"Text detection job started", job_id=job_id)
            
            # Wait for job completion and get results
            text_results = _wait_for_rekognition_job(
                rekognition_client,
                job_id,
                'text'
            )
            
            # Process text detection results
            if text_results and 'TextDetections' in text_results:
                # Count unique text overlays (deduplicate by text content)
                unique_texts = set()
                for text_detection in text_results['TextDetections']:
                    text_data = text_detection.get('TextDetection', {})
                    detected_text = text_data.get('DetectedText', '')
                    text_type = text_data.get('Type', '')
                    
                    # Only count LINE type (not individual words)
                    if text_type == 'LINE' and detected_text:
                        unique_texts.add(detected_text)
                
                text_overlays = list(unique_texts)
                logger.info(f"Detected {len(text_overlays)} unique text overlays")
        
        except Exception as e:
            logger.warning(f"Text detection failed: {str(e)}")
            text_overlays = []
        
        # Aggregate results into visual features
        scene_count = len(scenes)
        avg_face_count = sum(face_counts) / len(face_counts) if face_counts else 0.0
        
        # Calculate emotion distribution (normalize to percentages)
        emotion_distribution = {}
        if emotions:
            total_emotion_samples = sum(len(values) for values in emotions.values())
            for emotion_type, confidences in emotions.items():
                avg_confidence = sum(confidences) / len(confidences)
                # Weight by both frequency and confidence
                weight = (len(confidences) / total_emotion_samples) * (avg_confidence / 100.0)
                emotion_distribution[emotion_type.lower()] = round(weight, 3)
        
        text_overlay_count = len(text_overlays)
        
        # Placeholder values for brightness and motion_intensity
        # These will be implemented in Task 15.3 using FFmpeg
        brightness = 0.5
        motion_intensity = 0.5
        
        visual_features = {
            'scene_count': scene_count,
            'face_count': round(avg_face_count, 2),
            'emotion_distribution': emotion_distribution,
            'text_overlay_count': text_overlay_count,
            'brightness': brightness,
            'motion_intensity': motion_intensity
        }
        
        logger.info(
            f"Visual features extracted successfully",
            scene_count=scene_count,
            avg_face_count=avg_face_count,
            text_overlay_count=text_overlay_count,
            emotions=list(emotion_distribution.keys())
        )
        
        return visual_features
        
    except Exception as e:
        logger.error(f"Failed to extract visual features: {str(e)}")
        # Return default features on error
        return {
            'scene_count': 0,
            'face_count': 0.0,
            'emotion_distribution': {},
            'text_overlay_count': 0,
            'brightness': 0.5,
            'motion_intensity': 0.5
        }


def _parse_s3_url(url: str) -> tuple:
    """
    Parse S3 URL to extract bucket name and key.
    
    Supports formats:
    - s3://bucket-name/path/to/file.mp4
    - https://bucket-name.s3.region.amazonaws.com/path/to/file.mp4
    - https://s3.region.amazonaws.com/bucket-name/path/to/file.mp4
    
    Args:
        url: S3 URL
    
    Returns:
        Tuple of (bucket_name, key)
    """
    import re
    from urllib.parse import urlparse
    
    parsed = urlparse(url)
    
    # Handle s3:// format
    if parsed.scheme == 's3':
        bucket_name = parsed.netloc
        key = parsed.path.lstrip('/')
        return bucket_name, key
    
    # Handle https:// format
    if parsed.scheme == 'https':
        # Format: https://bucket-name.s3.region.amazonaws.com/path/to/file
        if '.s3.' in parsed.netloc and '.amazonaws.com' in parsed.netloc:
            bucket_name = parsed.netloc.split('.s3.')[0]
            key = parsed.path.lstrip('/')
            return bucket_name, key
        
        # Format: https://s3.region.amazonaws.com/bucket-name/path/to/file
        if parsed.netloc.startswith('s3.') and '.amazonaws.com' in parsed.netloc:
            path_parts = parsed.path.lstrip('/').split('/', 1)
            if len(path_parts) == 2:
                bucket_name = path_parts[0]
                key = path_parts[1]
                return bucket_name, key
    
    return None, None


async def _extract_audio_features(video_url: str, script_text: Optional[str] = None) -> Dict[str, Any]:
    """
    Extract audio features from video using Amazon Transcribe.
    
    This function:
    1. Extracts audio track from video using FFmpeg
    2. Calls Amazon Transcribe for speech-to-text
    3. Analyzes transcription to calculate:
       - speech_rate: Words per minute
       - pause_count: Number of pauses > 1 second
       - word_count: Total words spoken
    4. If script provided, computes script_similarity using cosine similarity
    
    Args:
        video_url: S3 URL or public URL of the video
        script_text: Optional original script text for comparison
    
    Returns:
        Dictionary of audio features:
        - speech_rate: Words per minute
        - pause_count: Number of pauses > 1 second
        - word_count: Total words spoken
        - script_similarity: Similarity to original script (0.0 to 1.0) if script provided
    
    Requirements: 19.1, 19.2, 19.4
    """
    logger.info(f"Extracting audio features from video", video_url=video_url)
    
    try:
        # Initialize Transcribe client
        transcribe_client = boto3.client('transcribe', region_name=settings.aws_region)
        s3_client = boto3.client('s3', region_name=settings.aws_region)
        
        # Parse S3 bucket and key from video_url
        bucket_name, video_key = _parse_s3_url(video_url)
        
        if not bucket_name or not video_key:
            raise ValidationError(f"Invalid S3 URL format: {video_url}")
        
        logger.info(f"Transcribing audio from S3", bucket=bucket_name, key=video_key)
        
        # Generate unique job name
        import time
        job_name = f"transcribe-{int(time.time())}-{uuid.uuid4().hex[:8]}"
        
        # Start transcription job
        # Note: Transcribe can work directly with video files (MP4, etc.)
        transcribe_response = transcribe_client.start_transcription_job(
            TranscriptionJobName=job_name,
            Media={
                'MediaFileUri': f"s3://{bucket_name}/{video_key}"
            },
            MediaFormat='mp4',  # Adjust based on video format
            LanguageCode='en-US',  # TODO: Make this configurable
            Settings={
                'ShowSpeakerLabels': False,
                'MaxSpeakerLabels': 1
            }
        )
        
        logger.info(f"Transcription job started", job_name=job_name)
        
        # Wait for transcription job to complete
        transcription_result = _wait_for_transcribe_job(
            transcribe_client,
            job_name,
            max_wait_seconds=300
        )
        
        # Get transcription results from S3
        transcript_uri = transcription_result['TranscriptionJob']['Transcript']['TranscriptFileUri']
        logger.info(f"Transcription completed, fetching results", uri=transcript_uri)
        
        # Download and parse transcription JSON
        import json
        import requests
        
        transcript_response = requests.get(transcript_uri)
        transcript_data = transcript_response.json()
        
        # Extract transcript text and timing information
        results = transcript_data.get('results', {})
        transcripts = results.get('transcripts', [])
        items = results.get('items', [])
        
        if not transcripts:
            logger.warning("No transcription results found")
            return {
                'speech_rate': 0.0,
                'pause_count': 0,
                'word_count': 0,
                'script_similarity': None
            }
        
        # Get full transcript text
        transcript_text = transcripts[0].get('transcript', '')
        
        # Calculate word count
        words = transcript_text.split()
        word_count = len(words)
        
        # Calculate speech rate (words per minute)
        # Get video duration from items
        if items:
            last_item = items[-1]
            end_time = float(last_item.get('end_time', 0))
            
            if end_time > 0:
                duration_minutes = end_time / 60.0
                speech_rate = word_count / duration_minutes if duration_minutes > 0 else 0.0
            else:
                speech_rate = 0.0
        else:
            speech_rate = 0.0
        
        # Calculate pause count (pauses > 1 second)
        pause_count = 0
        prev_end_time = 0.0
        
        for item in items:
            if item.get('type') == 'pronunciation':
                start_time = float(item.get('start_time', 0))
                
                # Check gap between previous word and current word
                if prev_end_time > 0:
                    gap = start_time - prev_end_time
                    if gap > 1.0:  # Pause longer than 1 second
                        pause_count += 1
                
                prev_end_time = float(item.get('end_time', 0))
        
        # Calculate script similarity if script provided
        script_similarity = None
        if script_text:
            script_similarity = _calculate_text_similarity(script_text, transcript_text)
        
        audio_features = {
            'speech_rate': round(speech_rate, 1),
            'pause_count': pause_count,
            'word_count': word_count,
            'script_similarity': round(script_similarity, 3) if script_similarity is not None else None
        }
        
        logger.info(
            f"Audio features extracted successfully",
            speech_rate=audio_features['speech_rate'],
            pause_count=pause_count,
            word_count=word_count,
            script_similarity=audio_features['script_similarity']
        )
        
        # Clean up transcription job
        try:
            transcribe_client.delete_transcription_job(TranscriptionJobName=job_name)
            logger.info(f"Transcription job deleted", job_name=job_name)
        except Exception as e:
            logger.warning(f"Failed to delete transcription job: {str(e)}")
        
        return audio_features
        
    except Exception as e:
        logger.error(f"Failed to extract audio features: {str(e)}")
        # Return default features on error
        return {
            'speech_rate': 0.0,
            'pause_count': 0,
            'word_count': 0,
            'script_similarity': None
        }


def _wait_for_transcribe_job(client, job_name: str, max_wait_seconds: int = 300) -> Dict[str, Any]:
    """
    Wait for Transcribe job to complete and retrieve results.
    
    Args:
        client: Boto3 Transcribe client
        job_name: Job name to wait for
        max_wait_seconds: Maximum time to wait in seconds
    
    Returns:
        Job results dictionary
    
    Raises:
        ExternalServiceError: If job fails or times out
    """
    import time
    
    logger.info(f"Waiting for Transcribe job", job_name=job_name)
    
    start_time = time.time()
    
    while True:
        elapsed = time.time() - start_time
        if elapsed > max_wait_seconds:
            raise ExternalServiceError(
                service='Amazon Transcribe',
                message=f"Transcription job timed out after {max_wait_seconds}s"
            )
        
        # Get job status
        response = client.get_transcription_job(TranscriptionJobName=job_name)
        
        status = response['TranscriptionJob']['TranscriptionJobStatus']
        
        if status == 'COMPLETED':
            logger.info(f"Transcribe job completed", job_name=job_name)
            return response
        elif status == 'FAILED':
            failure_reason = response['TranscriptionJob'].get('FailureReason', 'Unknown error')
            raise ExternalServiceError(
                service='Amazon Transcribe',
                message=f"Transcription job failed: {failure_reason}"
            )
        elif status == 'IN_PROGRESS':
            logger.debug(f"Transcribe job in progress", job_name=job_name)
            time.sleep(5)  # Wait 5 seconds before checking again
        else:
            logger.warning(f"Unknown job status: {status}")
            time.sleep(5)


def _calculate_text_similarity(text1: str, text2: str) -> float:
    """
    Calculate similarity between two texts using cosine similarity of word vectors.
    
    This is a simple implementation using TF-IDF vectors.
    For production, consider using more sophisticated methods like sentence embeddings.
    
    Args:
        text1: First text (e.g., original script)
        text2: Second text (e.g., transcribed speech)
    
    Returns:
        Similarity score between 0.0 and 1.0
    
    Requirements: 19.4
    """
    from collections import Counter
    import math
    
    # Normalize texts: lowercase and split into words
    words1 = text1.lower().split()
    words2 = text2.lower().split()
    
    if not words1 or not words2:
        return 0.0
    
    # Create word frequency vectors
    counter1 = Counter(words1)
    counter2 = Counter(words2)
    
    # Get all unique words
    all_words = set(counter1.keys()) | set(counter2.keys())
    
    # Create vectors
    vector1 = [counter1.get(word, 0) for word in all_words]
    vector2 = [counter2.get(word, 0) for word in all_words]
    
    # Calculate cosine similarity
    dot_product = sum(v1 * v2 for v1, v2 in zip(vector1, vector2))
    magnitude1 = math.sqrt(sum(v * v for v in vector1))
    magnitude2 = math.sqrt(sum(v * v for v in vector2))
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    
    similarity = dot_product / (magnitude1 * magnitude2)
    
    return max(0.0, min(1.0, similarity))  # Clamp to [0, 1]


def _parse_s3_url(url: str) -> tuple:
    """
    Parse S3 URL to extract bucket name and key.
    
    Supports formats:
    - s3://bucket-name/path/to/file.mp4
    - https://bucket-name.s3.region.amazonaws.com/path/to/file.mp4
    - https://s3.region.amazonaws.com/bucket-name/path/to/file.mp4
    
    Args:
        url: S3 URL
    
    Returns:
        Tuple of (bucket_name, key)
    """
    import re
    from urllib.parse import urlparse
    
    parsed = urlparse(url)
    
    # Handle s3:// format
    if parsed.scheme == 's3':
        bucket_name = parsed.netloc
        key = parsed.path.lstrip('/')
        return bucket_name, key
    
    # Handle https:// format
    if parsed.scheme == 'https':
        # Format: https://bucket-name.s3.region.amazonaws.com/path/to/file
        if '.s3.' in parsed.netloc and '.amazonaws.com' in parsed.netloc:
            bucket_name = parsed.netloc.split('.s3.')[0]
            key = parsed.path.lstrip('/')
            return bucket_name, key
        
        # Format: https://s3.region.amazonaws.com/bucket-name/path/to/file
        if parsed.netloc.startswith('s3.') and '.amazonaws.com' in parsed.netloc:
            path_parts = parsed.path.lstrip('/').split('/', 1)
            if len(path_parts) == 2:
                bucket_name = path_parts[0]
                key = path_parts[1]
                return bucket_name, key
    
    return None, None


def _wait_for_rekognition_job(client, job_id: str, job_type: str, max_wait_seconds: int = 300) -> Dict[str, Any]:
    """
    Wait for Rekognition job to complete and retrieve results.
    
    Args:
        client: Boto3 Rekognition client
        job_id: Job ID to wait for
        job_type: Type of job ('label', 'face', 'text')
        max_wait_seconds: Maximum time to wait in seconds
    
    Returns:
        Job results dictionary
    
    Raises:
        ExternalServiceError: If job fails or times out
    """
    import time
    
    logger.info(f"Waiting for Rekognition {job_type} job", job_id=job_id)
    
    start_time = time.time()
    
    while True:
        elapsed = time.time() - start_time
        if elapsed > max_wait_seconds:
            raise ExternalServiceError(
                service='Amazon Rekognition',
                message=f"{job_type} job timed out after {max_wait_seconds}s"
            )
        
        # Get job status based on type
        if job_type == 'label':
            response = client.get_label_detection(JobId=job_id)
        elif job_type == 'face':
            response = client.get_face_detection(JobId=job_id)
        elif job_type == 'text':
            response = client.get_text_detection(JobId=job_id)
        else:
            raise ValidationError(f"Unknown job type: {job_type}")
        
        status = response.get('JobStatus')
        
        if status == 'SUCCEEDED':
            logger.info(f"Rekognition {job_type} job completed", job_id=job_id)
            return response
        elif status == 'FAILED':
            error_msg = response.get('StatusMessage', 'Unknown error')
            raise ExternalServiceError(
                service='Amazon Rekognition',
                message=f"{job_type} job failed: {error_msg}"
            )
        elif status == 'IN_PROGRESS':
            logger.debug(f"Rekognition {job_type} job in progress", job_id=job_id)
            time.sleep(5)  # Wait 5 seconds before checking again
        else:
            logger.warning(f"Unknown job status: {status}")
            time.sleep(5)


async def _extract_technical_features(video_url: str) -> Dict[str, Any]:
    """
    Extract technical video features using FFmpeg.
    
    This function analyzes video files to extract:
    - Brightness: Average luminance across frames
    - Motion intensity: Frame-to-frame difference indicating movement
    - Color distribution: Dominant colors in the video
    - Audio volume: Average audio level in decibels
    - Resolution: Video dimensions (width x height)
    - FPS: Frames per second
    
    Args:
        video_url: S3 URL of the video file
    
    Returns:
        Dictionary containing technical features
    
    Raises:
        ExternalServiceError: If FFmpeg analysis fails
        ValidationError: If video URL is invalid
    
    Requirements: 19.1, 19.2
    """
    import subprocess
    import tempfile
    import os
    import json
    from collections import Counter
    
    logger.info(f"Extracting technical features using FFmpeg", video_url=video_url)
    
    try:
        # Parse S3 URL
        bucket_name, key = _parse_s3_url(video_url)
        if not bucket_name or not key:
            raise ValidationError(f"Invalid S3 URL format: {video_url}")
        
        # Download video from S3 to temporary file
        s3_client = boto3.client('s3')
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_video:
            video_path = temp_video.name
            logger.info(f"Downloading video from S3", bucket=bucket_name, key=key)
            s3_client.download_file(bucket_name, key, video_path)
        
        try:
            # Extract basic video metadata (resolution, fps, duration)
            logger.info(f"Extracting video metadata with FFprobe")
            ffprobe_cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                video_path
            ]
            
            result = subprocess.run(
                ffprobe_cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                raise ExternalServiceError(
                    service='FFmpeg',
                    message=f"FFprobe failed: {result.stderr}"
                )
            
            metadata = json.loads(result.stdout)
            
            # Extract video stream info
            video_stream = None
            audio_stream = None
            
            for stream in metadata.get('streams', []):
                if stream.get('codec_type') == 'video' and not video_stream:
                    video_stream = stream
                elif stream.get('codec_type') == 'audio' and not audio_stream:
                    audio_stream = stream
            
            if not video_stream:
                raise ValidationError("No video stream found in file")
            
            # Get resolution
            width = video_stream.get('width', 0)
            height = video_stream.get('height', 0)
            resolution = f"{width}x{height}"
            
            # Get FPS
            fps_str = video_stream.get('r_frame_rate', '30/1')
            if '/' in fps_str:
                num, denom = fps_str.split('/')
                fps = float(num) / float(denom) if float(denom) != 0 else 30.0
            else:
                fps = float(fps_str)
            
            # Get duration
            duration_seconds = float(metadata.get('format', {}).get('duration', 0))
            
            # Extract brightness using FFmpeg filter
            logger.info(f"Analyzing brightness")
            brightness_cmd = [
                'ffmpeg',
                '-i', video_path,
                '-vf', 'signalstats',
                '-f', 'null',
                '-'
            ]
            
            result = subprocess.run(
                brightness_cmd,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            # Parse brightness from stderr (FFmpeg outputs to stderr)
            brightness_values = []
            for line in result.stderr.split('\n'):
                if 'lavfi.signalstats.YAVG' in line:
                    try:
                        # Extract YAVG value (average luminance, 0-255)
                        parts = line.split('lavfi.signalstats.YAVG=')
                        if len(parts) > 1:
                            value = float(parts[1].split()[0])
                            brightness_values.append(value)
                    except (ValueError, IndexError):
                        continue
            
            # Calculate average brightness (normalize to 0-1)
            if brightness_values:
                avg_brightness = sum(brightness_values) / len(brightness_values)
                brightness = avg_brightness / 255.0
            else:
                # Fallback: use a default value
                brightness = 0.5
                logger.warning("Could not extract brightness, using default value")
            
            # Extract motion intensity using frame difference
            logger.info(f"Analyzing motion intensity")
            motion_cmd = [
                'ffmpeg',
                '-i', video_path,
                '-vf', 'select=gt(scene\\,0.0),metadata=print:file=-',
                '-f', 'null',
                '-'
            ]
            
            result = subprocess.run(
                motion_cmd,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            # Count scene changes as proxy for motion intensity
            scene_changes = result.stderr.count('Parsed_metadata')
            
            # Normalize motion intensity (more scene changes = higher motion)
            # Assume 0-100 scene changes for a typical video
            if duration_seconds > 0:
                motion_intensity = min(1.0, scene_changes / (duration_seconds * 0.5))
            else:
                motion_intensity = 0.5
            
            # Extract dominant colors using FFmpeg
            logger.info(f"Analyzing color distribution")
            
            # Sample frames and extract color palette
            color_cmd = [
                'ffmpeg',
                '-i', video_path,
                '-vf', 'fps=1,scale=320:240',
                '-frames:v', '10',
                '-f', 'image2pipe',
                '-vcodec', 'rawvideo',
                '-pix_fmt', 'rgb24',
                '-'
            ]
            
            result = subprocess.run(
                color_cmd,
                capture_output=True,
                timeout=60
            )
            
            # Analyze color distribution from raw RGB data
            if result.returncode == 0 and result.stdout:
                # Sample pixels from the output
                rgb_data = result.stdout
                pixel_count = len(rgb_data) // 3
                
                # Sample every 1000th pixel to get color distribution
                colors = []
                for i in range(0, min(pixel_count, 10000), 1000):
                    idx = i * 3
                    if idx + 2 < len(rgb_data):
                        r, g, b = rgb_data[idx], rgb_data[idx+1], rgb_data[idx+2]
                        
                        # Categorize into basic colors
                        if r > 150 and g < 100 and b < 100:
                            colors.append('red')
                        elif r < 100 and g > 150 and b < 100:
                            colors.append('green')
                        elif r < 100 and g < 100 and b > 150:
                            colors.append('blue')
                        elif r > 150 and g > 150 and b < 100:
                            colors.append('yellow')
                        elif r > 150 and g < 100 and b > 150:
                            colors.append('magenta')
                        elif r < 100 and g > 150 and b > 150:
                            colors.append('cyan')
                        elif r > 200 and g > 200 and b > 200:
                            colors.append('white')
                        elif r < 50 and g < 50 and b < 50:
                            colors.append('black')
                        else:
                            colors.append('neutral')
                
                # Get color distribution
                if colors:
                    color_counts = Counter(colors)
                    total = sum(color_counts.values())
                    color_distribution = {
                        color: round(count / total, 3)
                        for color, count in color_counts.most_common()
                    }
                else:
                    color_distribution = {'neutral': 1.0}
            else:
                color_distribution = {'neutral': 1.0}
                logger.warning("Could not extract color distribution, using default")
            
            # Extract audio volume
            audio_volume = 0.0
            if audio_stream:
                logger.info(f"Analyzing audio volume")
                volume_cmd = [
                    'ffmpeg',
                    '-i', video_path,
                    '-af', 'volumedetect',
                    '-f', 'null',
                    '-'
                ]
                
                result = subprocess.run(
                    volume_cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                # Parse mean volume from stderr
                for line in result.stderr.split('\n'):
                    if 'mean_volume:' in line:
                        try:
                            parts = line.split('mean_volume:')
                            if len(parts) > 1:
                                volume_str = parts[1].split('dB')[0].strip()
                                audio_volume = float(volume_str)
                                break
                        except (ValueError, IndexError):
                            continue
            
            technical_features = {
                'resolution': resolution,
                'fps': round(fps, 2),
                'duration_seconds': round(duration_seconds, 2),
                'audio_volume': round(audio_volume, 2),
                'brightness': round(brightness, 3),
                'motion_intensity': round(motion_intensity, 3),
                'color_distribution': color_distribution
            }
            
            logger.info(
                f"Technical features extracted successfully",
                resolution=resolution,
                fps=fps,
                duration=duration_seconds,
                brightness=brightness,
                motion_intensity=motion_intensity
            )
            
            return technical_features
            
        finally:
            # Clean up temporary file
            if os.path.exists(video_path):
                os.unlink(video_path)
                logger.debug(f"Cleaned up temporary video file")
    
    except subprocess.TimeoutExpired:
        raise ExternalServiceError(
            service='FFmpeg',
            message="FFmpeg analysis timed out"
        )
    except Exception as e:
        logger.error(f"Failed to extract technical features: {str(e)}")
        raise ExternalServiceError(
            service='FFmpeg',
            message=f"Failed to extract technical features: {str(e)}"
        )


# Lambda handler
handler = Mangum(app)
