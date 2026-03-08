# Design Document: Creator-Brand Matching Platform

## Overview

The Creator-Brand Matching Platform is a full-stack AWS serverless application that connects content creators with brand campaigns using AI-powered matching, content creation assistance, and performance prediction. The platform consists of three core modules:

1. **Brand-Creator Matching Engine**: AI-powered matching using semantic embeddings, audience alignment, and performance history
2. **Content Creation Engine**: AI-assisted script generation, voiceover synthesis, and trend-based content ideation
3. **Performance Prediction & Analysis**: ML-based performance prediction for pre-production optimization and post-production analysis

The platform uses a serverless architecture built on AWS Lambda, API Gateway, DynamoDB, and AWS Bedrock (Claude 3 Haiku, Titan Embeddings). It handles cold start scenarios through synthetic data generation and provides real-time notifications for assignments and campaign lifecycle events.

### Key Design Principles

- **Serverless-first**: All compute runs on Lambda for automatic scaling and cost efficiency
- **AI-native**: Leverages AWS Bedrock for embeddings, text generation, and analysis
- **Data-driven**: ML models trained on synthetic and real data for performance prediction
- **User-centric**: Separate workflows for creators and brands with role-based access
- **Cost-conscious**: Manual triggers for expensive operations, caching for AI responses

## Architecture

### High-Level System Architecture


```mermaid
graph TB
    subgraph "Client Layer"
        Web[React Frontend]
    end
    
    subgraph "API Layer"
        APIGW[API Gateway + Cognito Auth]
    end
    
    subgraph "Application Layer - Lambda Functions"
        AuthLambda[Auth & Profile Management]
        MatchLambda[Matching Engine]
        ContentLambda[Content Creation]
        PredictLambda[Performance Prediction]
        NotifyLambda[Notification Service]
        AssignLambda[Assignment Management]
        TrendLambda[Trend Management]
    end
    
    subgraph "AI Services - AWS Bedrock"
        Claude[Claude 3 Haiku]
        Titan[Titan Embeddings]
    end
    
    subgraph "Media Processing"
        Rekognition[Amazon Rekognition]
        Transcribe[Amazon Transcribe]
        Polly[Amazon Polly]
    end
    
    subgraph "Data Layer"
        DDB[(DynamoDB Tables)]
        S3[(S3 Storage)]
    end
    
    subgraph "Orchestration"
        EventBridge[EventBridge Scheduler]
    end
    
    subgraph "ML Training"
        SageMaker[SageMaker Training Jobs]
    end
    
    Web --> APIGW
    APIGW --> AuthLambda
    APIGW --> MatchLambda
    APIGW --> ContentLambda
    APIGW --> PredictLambda
    APIGW --> AssignLambda
    
    MatchLambda --> Titan
    MatchLambda --> Claude
    ContentLambda --> Claude
    ContentLambda --> Polly
    PredictLambda --> Claude
    PredictLambda --> Rekognition
    PredictLambda --> Transcribe
    
    AuthLambda --> DDB
    MatchLambda --> DDB
    ContentLambda --> DDB
    PredictLambda --> DDB
    AssignLambda --> DDB
    TrendLambda --> DDB
    NotifyLambda --> DDB
    
    PredictLambda --> S3
    Polly --> S3
    
    EventBridge --> TrendLambda
    EventBridge --> MatchLambda
    
    AssignLambda --> NotifyLambda
    TrendLambda --> NotifyLambda
    
    DDB --> SageMaker
    SageMaker --> S3
```

### Technology Stack

**Frontend:**
- React 18 with TypeScript
- Tailwind CSS for styling
- React Router for navigation
- AWS Amplify for authentication integration
- Axios for API communication

**Backend:**
- AWS Lambda (Python 3.11)
- FastAPI for API framework
- Mangum for Lambda-FastAPI adapter
- Boto3 for AWS service integration

**AI/ML Services:**
- AWS Bedrock Claude 3 Haiku (text generation, analysis)
- AWS Bedrock Titan Embeddings (semantic vectors)
- Amazon Rekognition (video scene/face detection)
- Amazon Transcribe (speech-to-text)
- Amazon Polly (text-to-speech)
- SageMaker (ML model training)

**Data Storage:**
- DynamoDB (primary database)
- S3 (video files, audio files, ML models)

**Infrastructure:**
- API Gateway (REST API)
- AWS Cognito (authentication)
- EventBridge (scheduled tasks)
- CloudWatch (logging, monitoring)
- IAM (permissions management)



## Components and Interfaces

### 1. Authentication and Profile Management Module

**Responsibilities:**
- User registration and authentication via AWS Cognito
- Creator and brand profile management
- Synthetic data generation for new creators
- Embedding vector generation for profiles

**Key Components:**

#### AuthService
```python
class AuthService:
    def register_user(user_data: dict, role: str) -> dict:
        """Register new user with Cognito and create profile"""
        # Create Cognito user with role attribute
        # Generate user_id
        # Create profile in appropriate table
        # Return user credentials and profile
        
    def login(email: str, password: str) -> dict:
        """Authenticate user and return JWT token"""
        
    def get_profile(user_id: str, role: str) -> dict:
        """Retrieve user profile from database"""
```

#### CreatorProfileService
```python
class CreatorProfileService:
    def create_creator_profile(user_id: str, profile_data: dict) -> dict:
        """Create creator profile with onboarding data"""
        # Store profile in Creators table
        # Generate embedding vector for profile
        # Trigger synthetic data generation
        # Return complete profile
        
    def generate_profile_embedding(profile: dict) -> list[float]:
        """Generate embedding vector using Titan Embeddings"""
        # Combine niche_tags, bio, content_style into text
        # Call Bedrock Titan Embeddings
        # Return 1536-dimensional vector
        
    def update_profile(user_id: str, updates: dict) -> dict:
        """Update creator profile fields"""
```

#### SyntheticDataGenerator
```python
class SyntheticDataGenerator:
    def generate_creator_history(creator_id: str, profile: dict) -> list[dict]:
        """Generate 30-50 synthetic videos for new creator"""
        # Determine video count (random 30-50)
        # Generate videos across creator's niche categories
        # Apply realistic correlations between features
        # Store in Creator_Videos table with synthetic_data=True
        # Update Creator_Category_Performance aggregates
        # Return generated videos
        
    def generate_synthetic_video(creator_id: str, niche: str, category: str) -> dict:
        """Generate single synthetic video with realistic features"""
        # Pre-production features
        hook_score = random.uniform(0.3, 0.95)
        emotional_intensity = random.uniform(0.2, 0.9)
        novelty_score = random.uniform(0.1, 0.85)
        video_length = random.choice([30, 60, 90, 120, 180, 300, 600])
        posting_hour = random.randint(0, 23)
        hashtag_count = random.randint(3, 15)
        
        # Post-production features
        scene_count = int(video_length / random.uniform(5, 15))
        face_count = random.randint(0, 3)
        emotion_distribution = generate_emotion_distribution()
        speech_rate = random.uniform(120, 180)  # words per minute
        brightness = random.uniform(0.3, 0.8)
        motion_intensity = random.uniform(0.2, 0.9)
        
        # Performance outcomes (correlated with features)
        base_engagement = calculate_base_engagement(hook_score, emotional_intensity, novelty_score)
        niche_multiplier = get_niche_multiplier(niche)
        engagement_rate = base_engagement * niche_multiplier * random.uniform(0.8, 1.2)
        
        views = int(random.lognormal(8, 1.5))  # Log-normal distribution
        retention_rate = 0.4 + (hook_score * 0.3) + random.uniform(-0.1, 0.1)
        ctr = 0.02 + (hook_score * 0.05) + random.uniform(-0.01, 0.01)
        
        # Return complete video record
        
    def calculate_creator_history_depth_score(creator_id: str) -> float:
        """Calculate confidence score based on real vs synthetic data ratio"""
        # Query Creator_Videos for creator
        # Count real videos vs synthetic videos
        # Return real_count / (real_count + synthetic_count)
```



### 2. Brand-Creator Matching Engine Module

**Responsibilities:**
- Compute match scores between creators and campaigns
- Generate AI explanations for matches
- Generate personalized outreach emails
- Provide brand intelligence on creator fit

**Key Components:**

#### MatchingService
```python
class MatchingService:
    def compute_match_scores(creator_id: str) -> list[dict]:
        """Compute match scores for all active campaigns"""
        # Retrieve creator profile and embedding
        # Query all active campaigns
        # For each campaign:
        #   - Compute embedding_similarity
        #   - Compute audience_match
        #   - Compute category_strength
        #   - Compute engagement_fit
        #   - Calculate final_match_score
        # Filter scores >= 0.6 threshold
        # Store in Campaign_Match_Scores table
        # Return sorted matches
        
    def compute_embedding_similarity(creator_embedding: list[float], 
                                     campaign_embedding: list[float]) -> float:
        """Compute cosine similarity between embeddings"""
        # Ensure same embedding_model_version
        # Calculate dot product / (norm1 * norm2)
        # Return similarity score [0, 1]
        
    def compute_audience_match(creator_demographics: dict, 
                               campaign_target_demographics: dict) -> float:
        """Compute audience alignment score"""
        # Compare country overlap (weight: 0.4)
        # Compare age group overlap (weight: 0.3)
        # Compare gender distribution (weight: 0.2)
        # Compare interests overlap (weight: 0.1)
        # Return weighted average [0, 1]
        
    def compute_category_strength(creator_id: str, campaign_category: str) -> float:
        """Compute creator's performance in campaign category"""
        # Query Creator_Category_Performance for category
        # If no data, return 0.5 (neutral)
        # Normalize avg_engagement against niche baseline
        # Weight by video_count (more videos = higher confidence)
        # Return score [0, 1]
        
    def compute_engagement_fit(creator_metrics: dict, campaign_requirements: dict) -> float:
        """Compute engagement metrics alignment"""
        # Get niche_global_avg_engagement baseline
        # Normalize creator engagement_rate
        # Compare with campaign minimum requirements
        # Factor in follower count vs campaign budget tier
        # Return score [0, 1]
        
    def calculate_final_match_score(components: dict, creator_history_depth: float) -> float:
        """Calculate weighted final match score"""
        # Base score = 0.4*embedding_sim + 0.25*audience + 0.2*category + 0.15*engagement
        # Apply creator_history_depth_score as confidence adjustment
        # final_score = base_score * (0.7 + 0.3*history_depth)
        # Return final_score [0, 1]
```

#### MatchExplanationService
```python
class MatchExplanationService:
    def generate_match_explanation(creator: dict, campaign: dict, 
                                   match_components: dict) -> str:
        """Generate AI explanation using Claude"""
        # Check cache for existing explanation
        # Build prompt with creator profile, campaign details, score components
        # Call Claude 3 Haiku with structured prompt
        # Parse and format response
        # Cache explanation
        # Return explanation text
        
    def build_explanation_prompt(creator: dict, campaign: dict, 
                                 components: dict) -> str:
        """Build structured prompt for Claude"""
        prompt = f"""
        You are an AI matching assistant explaining why a creator matches a brand campaign.
        
        Creator Profile:
        - Niche: {creator['niche_tags']}
        - Audience: {creator['audience_demographics']}
        - Avg Engagement: {creator['avg_engagement_rate']}%
        - Follower Count: {creator['follower_count']}
        
        Campaign Details:
        - Brand: {campaign['brand_name']}
        - Category: {campaign['category']}
        - Objective: {campaign['objective']}
        - Target Audience: {campaign['target_demographics']}
        
        Match Score Components:
        - Embedding Similarity: {components['embedding_similarity']:.2f}
        - Audience Match: {components['audience_match']:.2f}
        - Category Strength: {components['category_strength']:.2f}
        - Engagement Fit: {components['engagement_fit']:.2f}
        - Final Score: {components['final_score']:.2f}
        
        Generate a concise 2-3 sentence explanation highlighting:
        1. Why this creator's audience aligns with the campaign
        2. The creator's relevant category performance
        3. Specific strengths that make this a good match
        """
        return prompt
```

#### OutreachEmailService
```python
class OutreachEmailService:
    def generate_outreach_email(creator: dict, campaign: dict, 
                                match_explanation: str) -> dict:
        """Generate personalized outreach email using Claude"""
        # Check cache for existing email
        # Build prompt with creator info, campaign details, match context
        # Call Claude 3 Haiku
        # Parse response into subject, body, collaboration_ideas
        # Store in Outreach_Records table
        # Cache email
        # Return email components
        
    def build_email_prompt(creator: dict, campaign: dict, explanation: str) -> str:
        """Build structured prompt for email generation"""
        prompt = f"""
        Generate a professional outreach email from creator to brand.
        
        Creator: {creator['name']}
        Creator Niche: {creator['niche_tags']}
        Creator Portfolio: {creator['portfolio_url']}
        
        Campaign: {campaign['campaign_name']}
        Brand: {campaign['brand_name']}
        Campaign Objective: {campaign['objective']}
        
        Match Context: {explanation}
        
        Generate:
        1. Subject line (compelling, under 60 chars)
        2. Email body (professional, enthusiastic, 150-200 words)
        3. 2-3 specific collaboration ideas
        
        Include creator's contact info and portfolio link.
        Tone: Professional but personable, showing genuine interest.
        """
        return prompt
```

#### BrandIntelligenceService
```python
class BrandIntelligenceService:
    def analyze_creator_fit(creator: dict, campaign: dict, 
                           match_score: float) -> dict:
        """Generate brand-side analysis of creator fit"""
        # Build prompt with creator metrics, campaign requirements
        # Call Claude 3 Haiku for analysis
        # Parse response into structured analysis
        # Calculate estimated ROI
        # Return analysis with recommendations
        
    def estimate_roi(creator_metrics: dict, campaign_budget: float) -> dict:
        """Estimate campaign ROI based on creator metrics"""
        # Calculate expected reach = follower_count * engagement_rate
        # Estimate views = reach * avg_ctr
        # Calculate cost_per_view = budget / views
        # Estimate conversions based on campaign objective
        # Return ROI metrics
```



### 3. Content Creation Engine Module

**Responsibilities:**
- Generate scripts from creator ideas, trends, or brand assignments
- Provide trend recommendations matched to creator niche
- Generate voiceover audio from scripts
- Manage centralized trend data

**Key Components:**

#### ContentIdeaService
```python
class ContentIdeaService:
    def generate_from_creator_idea(creator_id: str, idea_text: str) -> dict:
        """Generate script from creator's own idea"""
        # Retrieve creator profile for context
        # Build prompt with idea, niche, audience demographics
        # Call Claude 3 Haiku for script generation
        # Parse response into structured content
        # Store in Content_Ideas table
        # Return generated content
        
    def generate_from_trend(creator_id: str, trend_id: str) -> dict:
        """Generate script based on trending topic"""
        # Retrieve trend details from Trend_Engine
        # Retrieve creator profile
        # Build prompt with trend context, creator niche
        # Call Claude for script with trend-specific hooks
        # Store in Content_Ideas table with trend_id reference
        # Return generated content
        
    def generate_from_assignment(creator_id: str, assignment_id: str) -> dict:
        """Generate script for brand assignment"""
        # Retrieve assignment brief from Brand_Assignments
        # Retrieve campaign details
        # Retrieve creator profile
        # Build prompt with brand guidelines, deliverables, objectives
        # Call Claude for on-brand script
        # Validate script addresses all brief requirements
        # Store in Content_Ideas table with assignment_id reference
        # Return generated content
        
    def build_script_prompt(context: dict, source_type: str) -> str:
        """Build structured prompt for script generation"""
        base_prompt = f"""
        Generate a complete video script for a content creator.
        
        Creator Profile:
        - Niche: {context['niche_tags']}
        - Audience: {context['audience_demographics']}
        - Content Style: {context['content_style']}
        """
        
        if source_type == "creator_idea":
            base_prompt += f"""
            Creator's Idea: {context['idea_text']}
            
            Generate:
            1. Hook (first 3-5 seconds, attention-grabbing)
            2. Introduction (15-20 seconds)
            3. Main Content (scene-by-scene breakdown)
            4. Call-to-Action (final 10 seconds)
            5. Voiceover text (complete narration)
            6. Visual plan (shot descriptions)
            7. Audio plan (music style, sound effects)
            8. Thumbnail ideas (3 options)
            9. Stock footage keywords
            """
        elif source_type == "trend":
            base_prompt += f"""
            Trending Topic: {context['trend_name']}
            Trend Context: {context['trend_description']}
            Popularity: {context['popularity_score']}
            
            Generate a script that:
            - Capitalizes on the trend's viral potential
            - Includes trend-specific hooks and references
            - Maintains creator's authentic voice
            - Provides unique angle on the trend
            
            [Same output structure as above]
            """
        elif source_type == "assignment":
            base_prompt += f"""
            Brand Assignment:
            - Brand: {context['brand_name']}
            - Campaign: {context['campaign_name']}
            - Objective: {context['objective']}
            - Brief: {context['brief']}
            - Deliverables: {context['deliverables']}
            - Brand Guidelines: {context['brand_guidelines']}
            
            Generate a script that:
            - Addresses all deliverables in the brief
            - Incorporates required brand messaging
            - Maintains creator authenticity
            - Meets brand compliance requirements
            
            [Same output structure as above]
            Include: Brand compliance notes
            """
        
        return base_prompt
```

#### TrendService
```python
class TrendService:
    def get_matched_trends(creator_id: str) -> list[dict]:
        """Get trends matched to creator's niche"""
        # Retrieve creator profile and embedding
        # Query Trend_Engine for active trends
        # Compute relevance_score for each trend
        # Filter and sort by relevance
        # Return top 10 trends
        
    def compute_trend_relevance(creator: dict, trend: dict) -> float:
        """Compute how relevant a trend is to creator"""
        # Embedding similarity (weight: 0.5)
        # Niche tag overlap (weight: 0.3)
        # Audience demographic match (weight: 0.2)
        # Return relevance_score [0, 1]
        
    def update_trends_scheduled() -> None:
        """Scheduled task to update trend data (EventBridge trigger)"""
        # Query external trend sources (simulated)
        # Update popularity_scores based on engagement
        # Transition lifecycle stages (emerging -> peak -> declining)
        # Archive expired trends
        # Create new trending topics
        # Update Trend_Engine table
```

#### VoiceoverService
```python
class VoiceoverService:
    def generate_voiceover(script_text: str, voice_config: dict) -> dict:
        """Generate voiceover audio using Amazon Polly"""
        # Validate script length (max 500 words for 15s limit)
        # Call Amazon Polly with voice_id and language
        # Upload audio to S3
        # Generate signed URL (expires in 7 days)
        # Return audio_url and metadata
        
    def get_available_voices(language: str) -> list[dict]:
        """Get list of available Polly voices for language"""
        # Query Polly for voices
        # Filter by language
        # Return voice options with samples
```



### 4. Performance Prediction & Analysis Module

**Responsibilities:**
- Pre-production performance prediction from scripts
- AI creative director feedback on scripts
- Post-production video analysis using computer vision
- ML model training and versioning

**Key Components:**

#### PreProductionAnalysisService
```python
class PreProductionAnalysisService:
    def analyze_script(creator_id: str, content_idea_id: str) -> dict:
        """Analyze script and predict performance before shooting"""
        # Retrieve content idea (script)
        # Extract script features using Claude
        # Retrieve creator historical performance
        # Load pre-production ML model
        # Generate predictions
        # Store predictions in Content_Ideas table
        # Return predictions with confidence intervals
        
    def extract_script_features(script_text: str) -> dict:
        """Extract features from script using Claude"""
        prompt = f"""
        Analyze this video script and extract the following features:
        
        Script:
        {script_text}
        
        Extract and score (0.0 to 1.0):
        1. hook_score: How compelling is the opening 3-5 seconds?
        2. emotional_intensity: How emotionally engaging is the content?
        3. novelty_score: How unique/fresh is the concept?
        4. pacing_score: How well-paced is the content flow?
        5. cta_strength: How strong is the call-to-action?
        
        Also extract:
        - estimated_video_length (seconds)
        - primary_emotion (joy, surprise, curiosity, inspiration, etc.)
        - content_structure (problem-solution, tutorial, story, review, etc.)
        
        Return as JSON.
        """
        # Call Claude with prompt
        # Parse JSON response
        # Return features dict
        
    def predict_performance(features: dict, creator_history: list[dict]) -> dict:
        """Predict video performance using ML model"""
        # Load pre-production model from S3
        # Prepare feature vector:
        #   - Script features (hook_score, emotional_intensity, novelty_score)
        #   - Metadata (video_length, planned_posting_hour, hashtag_count)
        #   - Creator features (avg_engagement, follower_count, niche)
        #   - Historical patterns (avg_views, avg_retention)
        # Run model inference
        # Generate predictions: views, engagement_rate, retention_rate, ctr
        # Calculate confidence intervals based on model uncertainty
        # Return predictions dict
```

#### CreativeDirectorService
```python
class CreativeDirectorService:
    def generate_feedback(script: str, predictions: dict, 
                         script_features: dict) -> dict:
        """Generate AI creative director feedback"""
        prompt = f"""
        You are an AI Creative Director reviewing a video script.
        
        Script:
        {script}
        
        Script Analysis:
        - Hook Score: {script_features['hook_score']:.2f}
        - Emotional Intensity: {script_features['emotional_intensity']:.2f}
        - Novelty Score: {script_features['novelty_score']:.2f}
        - Pacing Score: {script_features['pacing_score']:.2f}
        - CTA Strength: {script_features['cta_strength']:.2f}
        
        Predicted Performance:
        - Views: {predictions['predicted_views']}
        - Engagement Rate: {predictions['predicted_engagement']:.2f}%
        - Retention Rate: {predictions['predicted_retention']:.2f}%
        
        Provide strategic feedback:
        1. Identify 2-3 specific weaknesses (hook, pacing, emotional arc, CTA)
        2. Provide actionable suggestions for improvement
        3. Prioritize feedback by impact on predicted performance
        4. Suggest specific changes to script sections
        
        Format as structured feedback with priority levels.
        """
        # Call Claude with prompt
        # Parse response into structured feedback
        # Return feedback dict with priorities
```

#### PostProductionAnalysisService
```python
class PostProductionAnalysisService:
    def analyze_video(creator_id: str, video_file_url: str, 
                     script_text: str = None) -> dict:
        """Comprehensive video analysis using AWS media services"""
        # Download video from S3
        # Run parallel analysis:
        #   - Rekognition for visual features
        #   - Transcribe for audio features
        #   - FFmpeg for technical features
        # Combine features
        # Load post-production ML model
        # Generate performance predictions
        # Store in Creator_Videos table
        # Return analysis results
        
    def extract_visual_features(video_path: str) -> dict:
        """Extract visual features using Amazon Rekognition"""
        # Call Rekognition DetectLabels for scene detection
        # Call Rekognition DetectFaces for face count and emotions
        # Call Rekognition DetectText for text overlays
        # Aggregate results:
        #   - scene_count: number of distinct scenes
        #   - face_count: average faces per frame
        #   - emotion_distribution: {happy: 0.6, surprised: 0.3, neutral: 0.1}
        #   - text_overlay_count: number of text elements
        # Return features dict
        
    def extract_audio_features(video_path: str, script_text: str = None) -> dict:
        """Extract audio features using Amazon Transcribe"""
        # Extract audio track from video
        # Call Transcribe for speech-to-text
        # Analyze transcription:
        #   - speech_rate: words per minute
        #   - pause_count: number of pauses > 1 second
        #   - word_count: total words spoken
        # If script_text provided:
        #   - script_similarity: cosine similarity between script and transcription
        # Return features dict
        
    def extract_technical_features(video_path: str) -> dict:
        """Extract technical features using FFmpeg"""
        # Run FFmpeg analysis:
        #   - brightness: average luminance
        #   - motion_intensity: frame-to-frame difference
        #   - color_distribution: dominant colors
        #   - audio_volume: average decibels
        #   - resolution: video dimensions
        #   - fps: frames per second
        # Return features dict
        
    def predict_post_production_performance(features: dict, 
                                           creator_history: list[dict]) -> dict:
        """Predict performance using post-production model"""
        # Load post-production model from S3
        # Prepare feature vector (all extracted features + creator features)
        # Run model inference
        # Generate predictions with confidence intervals
        # Return predictions dict
```

#### MLModelService
```python
class MLModelService:
    def train_pre_production_model() -> dict:
        """Train ML model for pre-production predictions"""
        # Query Creator_Videos for training data
        # Filter for videos with pre-production features
        # Prepare feature matrix X and target vector y
        # Weight real data higher than synthetic data
        # Split train/validation sets
        # Train model (Random Forest or XGBoost)
        # Evaluate on validation set (MAE, R-squared)
        # Save model to S3 with version tag
        # Update model registry
        # Return training metrics
        
    def train_post_production_model() -> dict:
        """Train ML model for post-production predictions"""
        # Query Creator_Videos for training data
        # Filter for videos with post-production features
        # Prepare feature matrix X and target vector y
        # Weight real data higher than synthetic data
        # Split train/validation sets
        # Train model (Random Forest or XGBoost)
        # Evaluate on validation set
        # Save model to S3 with version tag
        # Update model registry
        # Return training metrics
        
    def load_model(model_type: str, version: str = "latest") -> object:
        """Load ML model from S3"""
        # Construct S3 key for model
        # Download model file
        # Load model into memory
        # Return model object
        
    def get_model_version() -> str:
        """Get current production model version"""
        # Query model registry
        # Return latest version tag
```



### 5. Assignment Management Module

**Responsibilities:**
- Brand assignment creation and tracking
- Assignment status workflow management
- Content calendar for creators
- Deadline tracking and reminders

**Key Components:**

#### AssignmentService
```python
class AssignmentService:
    def create_assignment(brand_id: str, creator_id: str, 
                         campaign_id: str, assignment_data: dict) -> dict:
        """Create new brand assignment for creator"""
        # Validate deadline is at least 48 hours in future
        # Generate assignment_id
        # Store in Brand_Assignments table with status=pending
        # Link to campaign and creator
        # Trigger notification to creator
        # Return assignment details
        
    def update_assignment_status(assignment_id: str, new_status: str, 
                                 user_id: str, role: str) -> dict:
        """Update assignment status with workflow validation"""
        # Retrieve current assignment
        # Validate status transition (pending -> accepted -> in_progress -> submitted -> completed)
        # Update status and timestamp fields
        # Trigger notification to opposite party
        # Return updated assignment
        
    def get_creator_assignments(creator_id: str, filters: dict = None) -> list[dict]:
        """Get all assignments for creator with optional filters"""
        # Query Brand_Assignments by creator_id
        # Apply filters (status, brand, date range)
        # Join with campaign details
        # Sort by deadline
        # Return assignments list
        
    def get_brand_assignments(brand_id: str, filters: dict = None) -> list[dict]:
        """Get all assignments created by brand"""
        # Query Brand_Assignments by brand_id
        # Apply filters
        # Join with creator profiles
        # Return assignments list
```

#### ContentCalendarService
```python
class ContentCalendarService:
    def get_calendar_view(creator_id: str, start_date: str, end_date: str) -> dict:
        """Get calendar view of assignments for date range"""
        # Query assignments in date range
        # Group by date
        # Highlight urgent assignments (deadline < 48 hours)
        # Include assignment metadata (brand, title, status)
        # Return calendar data structure
        
    def get_upcoming_deadlines(creator_id: str, days_ahead: int = 7) -> list[dict]:
        """Get assignments with upcoming deadlines"""
        # Query assignments with deadline in next N days
        # Sort by deadline ascending
        # Return assignments with time remaining
```



### 6. Notification System Module

**Responsibilities:**
- Email and in-app notifications
- Assignment notifications
- Campaign lifecycle notifications
- Deadline reminders

**Key Components:**

#### NotificationService
```python
class NotificationService:
    def send_assignment_notification(assignment: dict, recipient_id: str, 
                                    notification_type: str) -> None:
        """Send notification about assignment event"""
        # Build notification message based on type:
        #   - assignment_created: "New assignment from {brand}"
        #   - assignment_accepted: "Creator accepted your assignment"
        #   - assignment_submitted: "Creator submitted deliverables"
        #   - assignment_completed: "Assignment marked complete"
        # Send email notification
        # Send in-app notification
        # Log notification delivery
        
    def send_campaign_lifecycle_notification(campaign: dict, 
                                            creator_ids: list[str]) -> None:
        """Send notification about campaign lifecycle change"""
        # Build message based on lifecycle stage:
        #   - peak: "Campaign {name} is trending! Act now for best visibility"
        #   - declining: "Campaign {name} ending soon - complete assignments"
        # Send to all matched creators with score > 0.7
        # Log notifications
        
    def send_deadline_reminder(assignment: dict, hours_remaining: int) -> None:
        """Send deadline reminder notification"""
        # Build urgent message with hours remaining
        # Send email and in-app notification
        # Mark reminder as sent to avoid duplicates
        
    def schedule_deadline_reminders(assignment_id: str, deadline: str) -> None:
        """Schedule reminder notifications for assignment"""
        # Calculate reminder times (48h and 24h before deadline)
        # Create EventBridge scheduled events
        # Store reminder schedule in database
        
    def get_user_notifications(user_id: str, unread_only: bool = False) -> list[dict]:
        """Get notifications for user"""
        # Query notifications by user_id
        # Filter by read status if requested
        # Sort by timestamp descending
        # Return notifications list
        
    def mark_notification_read(notification_id: str) -> None:
        """Mark notification as read"""
        # Update notification read status
        # Update read timestamp
```



### 7. Campaign Simulation Module

**Responsibilities:**
- Maintain active campaigns across categories
- Simulate campaign lifecycle transitions
- Generate realistic campaign data
- Trigger periodic campaign updates

**Key Components:**

#### CampaignSimulationService
```python
class CampaignSimulationService:
    def run_campaign_simulation() -> None:
        """Scheduled task to update campaigns (EventBridge every 6 hours)"""
        # Query existing campaigns
        # Update lifecycle stages based on time
        # Create new campaigns if count < 10
        # Archive expired campaigns
        # Trigger lifecycle notifications
        
    def create_simulated_campaign(category: str) -> dict:
        """Create realistic campaign in category"""
        # Generate campaign details:
        #   - brand_name (from predefined list or generated)
        #   - campaign_name (descriptive, category-specific)
        #   - objective (awareness, conversion, engagement)
        #   - target_demographics (country, age, gender, interests)
        #   - budget_tier (low, medium, high)
        #   - brief (detailed campaign description)
        #   - deliverables (video specs, posting requirements)
        #   - lifecycle_stage (emerging)
        # Generate embedding vector using Titan
        # Store in Brand_Campaigns table
        # Return campaign
        
    def transition_campaign_lifecycle(campaign_id: str) -> dict:
        """Transition campaign to next lifecycle stage"""
        # Retrieve campaign
        # Determine next stage based on time and engagement:
        #   - emerging (days 1-3)
        #   - peak (days 4-10)
        #   - declining (days 11-14)
        #   - expired (after day 14)
        # Update campaign status
        # Trigger notifications if transitioning to peak or declining
        # Return updated campaign
        
    def get_active_campaigns(category: str = None) -> list[dict]:
        """Get all active campaigns, optionally filtered by category"""
        # Query Brand_Campaigns where lifecycle_stage != expired
        # Filter by category if provided
        # Return campaigns list
```



### 8. Seed Data Generation Module

**Responsibilities:**
- Generate initial platform population (100 creators, 30 campaigns, 15 trends)
- Create realistic synthetic video histories
- Populate training data for ML models
- Generate historical assignments for brand preference learning

**Key Components:**

#### SeedDataService
```python
class SeedDataService:
    def populate_platform() -> dict:
        """Generate all seed data for platform initialization"""
        # Generate 100 creator profiles
        # Generate 40-60 videos per creator (4000+ total videos)
        # Generate 30 brand campaigns
        # Generate 15 trending topics
        # Generate 50 historical assignments
        # Return summary statistics
        
    def generate_seed_creators(count: int = 100) -> list[dict]:
        """Generate seed creator profiles across niches"""
        niche_distribution = {
            "Tech/Gadgets": 25,
            "Fitness/Health": 25,
            "Finance/Business": 25,
            "Fashion/Lifestyle": 25
        }
        
        creators = []
        for niche, niche_count in niche_distribution.items():
            for i in range(niche_count):
                creator = {
                    "creator_id": generate_id(),
                    "name": generate_creator_name(),
                    "niche_tags": generate_niche_tags(niche),
                    "bio": generate_bio(niche),
                    "follower_count": int(random.lognormal(10, 1.5)),  # 10K-500K range
                    "avg_engagement_rate": random.uniform(0.02, 0.15),
                    "audience_demographics": generate_demographics(),
                    "content_style": random.choice(["educational", "entertaining", "inspirational", "review"]),
                    "seed_data": True
                }
                # Generate embedding vector
                creator["embedding_vector"] = generate_profile_embedding(creator)
                creator["embedding_model_version"] = "titan-embed-v1"
                
                # Store in Creators table
                # Generate video history
                generate_seed_videos(creator["creator_id"], creator, random.randint(40, 60))
                
                creators.append(creator)
        
        return creators
        
    def generate_seed_videos(creator_id: str, creator_profile: dict, 
                            video_count: int) -> list[dict]:
        """Generate synthetic video history for seed creator"""
        videos = []
        categories = get_categories_for_niche(creator_profile["niche_tags"])
        
        # Performance distribution: 30% low, 50% medium, 20% high
        performance_labels = (
            ["low"] * int(video_count * 0.3) +
            ["medium"] * int(video_count * 0.5) +
            ["high"] * int(video_count * 0.2)
        )
        random.shuffle(performance_labels)
        
        for i, perf_label in enumerate(performance_labels):
            category = random.choice(categories)
            video = generate_synthetic_video_with_label(
                creator_id, 
                creator_profile["niche_tags"][0],
                category,
                perf_label
            )
            video["seed_data"] = True
            video["synthetic_data"] = True
            videos.append(video)
            
            # Store in Creator_Videos table
        
        # Update Creator_Category_Performance aggregates
        update_category_performance(creator_id, videos)
        
        return videos
        
    def generate_synthetic_video_with_label(creator_id: str, niche: str, 
                                           category: str, 
                                           performance_label: str) -> dict:
        """Generate synthetic video with target performance level"""
        # Base feature generation
        if performance_label == "high":
            hook_score = random.uniform(0.7, 0.95)
            emotional_intensity = random.uniform(0.6, 0.9)
            novelty_score = random.uniform(0.6, 0.85)
            trend_alignment = random.uniform(0.7, 1.0)
        elif performance_label == "medium":
            hook_score = random.uniform(0.4, 0.7)
            emotional_intensity = random.uniform(0.4, 0.7)
            novelty_score = random.uniform(0.3, 0.6)
            trend_alignment = random.uniform(0.4, 0.7)
        else:  # low
            hook_score = random.uniform(0.1, 0.4)
            emotional_intensity = random.uniform(0.1, 0.4)
            novelty_score = random.uniform(0.1, 0.3)
            trend_alignment = random.uniform(0.1, 0.4)
        
        # Generate correlated performance metrics
        base_engagement = (hook_score * 0.4 + emotional_intensity * 0.3 + 
                          novelty_score * 0.2 + trend_alignment * 0.1)
        niche_multiplier = get_niche_engagement_multiplier(niche)
        engagement_rate = base_engagement * niche_multiplier * random.uniform(0.8, 1.2)
        
        # Views with log-normal distribution
        if performance_label == "high":
            views = int(random.lognormal(11, 1))  # 50K-500K
        elif performance_label == "medium":
            views = int(random.lognormal(9, 1))   # 5K-50K
        else:
            views = int(random.lognormal(7, 1))   # 500-5K
        
        retention_rate = 0.4 + (hook_score * 0.35) + random.uniform(-0.05, 0.05)
        ctr = 0.01 + (hook_score * 0.06) + random.uniform(-0.005, 0.005)
        
        # Complete video record with all features
        video = {
            "video_id": generate_id(),
            "creator_id": creator_id,
            "category": category,
            "niche": niche,
            # Pre-production features
            "hook_score": hook_score,
            "emotional_intensity": emotional_intensity,
            "novelty_score": novelty_score,
            "video_length": random.choice([30, 60, 90, 120, 180, 300, 600]),
            "posting_hour": random.randint(0, 23),
            "hashtag_count": random.randint(3, 15),
            "trend_alignment": trend_alignment,
            # Post-production features
            "scene_count": random.randint(3, 15),
            "face_count": random.randint(0, 3),
            "emotion_distribution": generate_emotion_distribution(),
            "speech_rate": random.uniform(120, 180),
            "brightness": random.uniform(0.3, 0.8),
            "motion_intensity": random.uniform(0.2, 0.9),
            # Performance outcomes
            "views": views,
            "engagement_rate": engagement_rate,
            "retention_rate": retention_rate,
            "ctr": ctr,
            "performance_label": performance_label,
            "created_at": generate_past_timestamp(days_ago=random.randint(30, 365))
        }
        
        return video
        
    def generate_seed_campaigns(count: int = 30) -> list[dict]:
        """Generate seed brand campaigns"""
        category_distribution = {
            "Tech": 8,
            "Fitness": 8,
            "Finance": 7,
            "Fashion": 7
        }
        
        campaigns = []
        for category, cat_count in category_distribution.items():
            for i in range(cat_count):
                campaign = {
                    "campaign_id": generate_id(),
                    "brand_id": generate_id(),
                    "brand_name": generate_brand_name(category),
                    "campaign_name": generate_campaign_name(category),
                    "category": category,
                    "objective": random.choice(["awareness", "conversion", "engagement"]),
                    "target_demographics": generate_target_demographics(),
                    "budget_tier": random.choice(["low", "medium", "high"]),
                    "brief": generate_campaign_brief(category),
                    "deliverables": generate_deliverables(),
                    "lifecycle_stage": random.choices(
                        ["emerging", "peak", "declining"],
                        weights=[0.4, 0.4, 0.2]
                    )[0],
                    "created_at": generate_past_timestamp(days_ago=random.randint(1, 14)),
                    "seed_data": True
                }
                
                # Generate embedding vector
                campaign["embedding_vector"] = generate_campaign_embedding(campaign)
                campaign["embedding_model_version"] = "titan-embed-v1"
                
                campaigns.append(campaign)
                # Store in Brand_Campaigns table
        
        return campaigns
        
    def generate_seed_trends(count: int = 15) -> list[dict]:
        """Generate seed trending topics"""
        category_distribution = {
            "Tech": 4,
            "Fitness": 4,
            "Finance": 4,
            "Fashion": 3
        }
        
        trends = []
        for category, cat_count in category_distribution.items():
            for i in range(cat_count):
                trend = {
                    "trend_id": generate_id(),
                    "trend_name": generate_trend_name(category),
                    "category": category,
                    "description": generate_trend_description(category),
                    "popularity_score": random.uniform(50, 100),
                    "lifecycle_stage": random.choices(
                        ["emerging", "peak", "declining"],
                        weights=[0.3, 0.5, 0.2]
                    )[0],
                    "target_demographics": generate_target_demographics(),
                    "seed_data": True
                }
                
                # Generate embedding vector
                trend["embedding_vector"] = generate_trend_embedding(trend)
                trend["embedding_model_version"] = "titan-embed-v1"
                
                trends.append(trend)
                # Store in Trend_Engine table
        
        return trends
        
    def generate_seed_assignments(count: int = 50) -> list[dict]:
        """Generate historical assignments for brand preference learning"""
        # Query seed creators and campaigns
        # Generate assignments with realistic distribution:
        #   - 60% completed
        #   - 25% in_progress
        #   - 15% pending
        # Brand decisions: 80% accepted, 20% rejected
        # Return assignments
```



## Data Models

### DynamoDB Table Schemas

#### 1. Creators Table

**Purpose:** Store creator profiles and metadata

**Primary Key:**
- Partition Key: `creator_id` (String)

**Attributes:**
```python
{
    "creator_id": "string (UUID)",
    "user_id": "string (Cognito user ID)",
    "name": "string",
    "email": "string",
    "niche_tags": ["string"],  # e.g., ["tech", "smartphones", "reviews"]
    "bio": "string",
    "follower_count": "number",
    "avg_engagement_rate": "number",  # 0.0 to 1.0
    "audience_demographics": {
        "countries": ["string"],  # ["US", "UK", "CA"]
        "age_groups": ["string"],  # ["18-24", "25-34"]
        "gender_distribution": {"male": 0.6, "female": 0.4},
        "interests": ["string"]
    },
    "content_style": "string",  # "educational", "entertaining", "inspirational", "review"
    "portfolio_url": "string",
    "embedding_vector": [float],  # 1536-dimensional vector
    "embedding_model_version": "string",  # "titan-embed-v1"
    "creator_history_depth_score": "number",  # 0.0 to 1.0
    "seed_data": "boolean",
    "created_at": "string (ISO 8601)",
    "updated_at": "string (ISO 8601)"
}
```

**GSI:**
- `niche-index`: Partition Key = `niche_tags[0]`, Sort Key = `avg_engagement_rate`

---

#### 2. Creator_Videos Table

**Purpose:** Store creator video history with features and performance data

**Primary Key:**
- Partition Key: `creator_id` (String)
- Sort Key: `video_id` (String)

**Attributes:**
```python
{
    "video_id": "string (UUID)",
    "creator_id": "string",
    "category": "string",  # "smartphone_review", "workout_tutorial", etc.
    "niche": "string",
    "title": "string",
    "description": "string",
    
    # Pre-production features
    "hook_score": "number",  # 0.0 to 1.0
    "emotional_intensity": "number",  # 0.0 to 1.0
    "novelty_score": "number",  # 0.0 to 1.0
    "video_length": "number",  # seconds
    "posting_hour": "number",  # 0-23
    "hashtag_count": "number",
    "trend_alignment": "number",  # 0.0 to 1.0
    
    # Post-production features
    "scene_count": "number",
    "face_count": "number",
    "emotion_distribution": {
        "happy": "number",
        "surprised": "number",
        "neutral": "number",
        "sad": "number"
    },
    "speech_rate": "number",  # words per minute
    "brightness": "number",  # 0.0 to 1.0
    "motion_intensity": "number",  # 0.0 to 1.0
    "script_similarity": "number",  # 0.0 to 1.0 (if script available)
    
    # Performance outcomes
    "views": "number",
    "engagement_rate": "number",  # 0.0 to 1.0
    "retention_rate": "number",  # 0.0 to 1.0
    "ctr": "number",  # 0.0 to 1.0
    "performance_label": "string",  # "low", "medium", "high"
    
    # Metadata
    "synthetic_data": "boolean",
    "seed_data": "boolean",
    "video_url": "string (S3 URL)",
    "created_at": "string (ISO 8601)",
    "analyzed_at": "string (ISO 8601)"
}
```

**GSI:**
- `category-performance-index`: Partition Key = `category`, Sort Key = `engagement_rate`

---

#### 3. Creator_Category_Performance Table

**Purpose:** Aggregated performance statistics by creator and category

**Primary Key:**
- Partition Key: `creator_id` (String)
- Sort Key: `category` (String)

**Attributes:**
```python
{
    "creator_id": "string",
    "category": "string",
    "video_count": "number",
    "avg_views": "number",
    "avg_engagement_rate": "number",
    "avg_retention_rate": "number",
    "avg_ctr": "number",
    "total_views": "number",
    "best_performing_video_id": "string",
    "updated_at": "string (ISO 8601)"
}
```

---

#### 4. Brand_Campaigns Table

**Purpose:** Store brand campaigns and their details

**Primary Key:**
- Partition Key: `campaign_id` (String)

**Attributes:**
```python
{
    "campaign_id": "string (UUID)",
    "brand_id": "string",
    "brand_name": "string",
    "campaign_name": "string",
    "category": "string",  # "Tech", "Fitness", "Finance", "Fashion"
    "objective": "string",  # "awareness", "conversion", "engagement"
    "target_demographics": {
        "countries": ["string"],
        "age_groups": ["string"],
        "gender_preference": "string",  # "any", "male", "female"
        "interests": ["string"]
    },
    "budget_tier": "string",  # "low", "medium", "high"
    "budget_range": {
        "min": "number",
        "max": "number"
    },
    "brief": "string",  # Detailed campaign description
    "deliverables": ["string"],  # ["1 video 60-90s", "3 Instagram stories", etc.]
    "brand_guidelines": "string",
    "lifecycle_stage": "string",  # "emerging", "peak", "declining", "expired"
    "embedding_vector": [float],  # 1536-dimensional vector
    "embedding_model_version": "string",
    "seed_data": "boolean",
    "created_at": "string (ISO 8601)",
    "updated_at": "string (ISO 8601)",
    "expires_at": "string (ISO 8601)"
}
```

**GSI:**
- `category-lifecycle-index`: Partition Key = `category`, Sort Key = `lifecycle_stage`
- `lifecycle-index`: Partition Key = `lifecycle_stage`, Sort Key = `created_at`

---

#### 5. Campaign_Match_Scores Table

**Purpose:** Store computed match scores between creators and campaigns

**Primary Key:**
- Partition Key: `creator_id` (String)
- Sort Key: `campaign_id` (String)

**Attributes:**
```python
{
    "creator_id": "string",
    "campaign_id": "string",
    "embedding_similarity": "number",  # 0.0 to 1.0
    "audience_match": "number",  # 0.0 to 1.0
    "category_strength": "number",  # 0.0 to 1.0
    "engagement_fit": "number",  # 0.0 to 1.0
    "final_match_score": "number",  # 0.0 to 1.0
    "creator_history_depth_score": "number",  # Confidence adjustment
    "computed_at": "string (ISO 8601)",
    "ttl": "number"  # Expire after 24 hours
}
```

**GSI:**
- `campaign-score-index`: Partition Key = `campaign_id`, Sort Key = `final_match_score` (descending)

---

#### 6. Outreach_Records Table

**Purpose:** Store generated outreach emails and match explanations

**Primary Key:**
- Partition Key: `creator_id` (String)
- Sort Key: `campaign_id` (String)

**Attributes:**
```python
{
    "outreach_id": "string (UUID)",
    "creator_id": "string",
    "campaign_id": "string",
    "match_explanation": "string",  # AI-generated explanation
    "email_subject": "string",
    "email_body": "string",
    "collaboration_ideas": ["string"],
    "generated_at": "string (ISO 8601)",
    "sent_at": "string (ISO 8601)",  # null if not sent
    "ttl": "number"  # Cache for 7 days
}
```

---

#### 7. Brand_Assignments Table

**Purpose:** Store brand assignments to creators

**Primary Key:**
- Partition Key: `assignment_id` (String)

**Attributes:**
```python
{
    "assignment_id": "string (UUID)",
    "brand_id": "string",
    "creator_id": "string",
    "campaign_id": "string",
    "brief": "string",
    "deliverables": ["string"],
    "deadline": "string (ISO 8601)",
    "status": "string",  # "pending", "accepted", "in_progress", "submitted", "completed"
    "brand_decision": "string",  # "accepted", "rejected", null
    "decision_feedback": "string",  # Optional feedback text
    "created_at": "string (ISO 8601)",
    "accepted_at": "string (ISO 8601)",
    "submitted_at": "string (ISO 8601)",
    "completed_at": "string (ISO 8601)",
    "seed_data": "boolean"
}
```

**GSI:**
- `creator-status-index`: Partition Key = `creator_id`, Sort Key = `status`
- `brand-index`: Partition Key = `brand_id`, Sort Key = `created_at`
- `deadline-index`: Partition Key = `status`, Sort Key = `deadline`

---

#### 8. Content_Ideas Table

**Purpose:** Store generated content ideas and scripts

**Primary Key:**
- Partition Key: `creator_id` (String)
- Sort Key: `content_idea_id` (String)

**Attributes:**
```python
{
    "content_idea_id": "string (UUID)",
    "creator_id": "string",
    "source_type": "string",  # "creator_idea", "trend", "assignment"
    "source_id": "string",  # trend_id or assignment_id if applicable
    "input_text": "string",  # Original creator idea or brief
    
    # Generated content
    "script": "string",
    "hook": "string",
    "scene_breakdown": ["string"],
    "voiceover_text": "string",
    "visual_plan": "string",
    "audio_plan": "string",
    "thumbnail_ideas": ["string"],
    "stock_footage_keywords": ["string"],
    
    # Pre-production analysis
    "hook_score": "number",
    "emotional_intensity": "number",
    "novelty_score": "number",
    "pacing_score": "number",
    "cta_strength": "number",
    "predicted_views": "number",
    "predicted_engagement": "number",
    "predicted_retention": "number",
    "prediction_confidence": "number",
    
    # Creative director feedback
    "feedback": {
        "weaknesses": ["string"],
        "suggestions": ["string"],
        "priority_improvements": ["string"]
    },
    
    # Voiceover
    "voiceover_url": "string (S3 URL)",
    "voiceover_voice_id": "string",
    
    "created_at": "string (ISO 8601)",
    "updated_at": "string (ISO 8601)"
}
```

**GSI:**
- `source-index`: Partition Key = `source_type`, Sort Key = `created_at`

---

#### 9. Trend_Engine Table

**Purpose:** Centralized trend management for all modules

**Primary Key:**
- Partition Key: `trend_id` (String)

**Attributes:**
```python
{
    "trend_id": "string (UUID)",
    "trend_name": "string",
    "category": "string",  # "Tech", "Fitness", "Finance", "Fashion"
    "description": "string",
    "popularity_score": "number",  # 0 to 100
    "lifecycle_stage": "string",  # "emerging", "peak", "declining", "expired"
    "target_demographics": {
        "countries": ["string"],
        "age_groups": ["string"],
        "interests": ["string"]
    },
    "embedding_vector": [float],  # 1536-dimensional vector
    "embedding_model_version": "string",
    "engagement_count": "number",  # How many creators used this trend
    "seed_data": "boolean",
    "created_at": "string (ISO 8601)",
    "updated_at": "string (ISO 8601)",
    "expires_at": "string (ISO 8601)"
}
```

**GSI:**
- `category-popularity-index`: Partition Key = `category`, Sort Key = `popularity_score` (descending)
- `lifecycle-index`: Partition Key = `lifecycle_stage`, Sort Key = `popularity_score`



## API Endpoints

### Authentication Endpoints

```
POST /auth/register
Body: {
    "email": "string",
    "password": "string",
    "role": "creator" | "brand",
    "profile_data": {...}
}
Response: {
    "user_id": "string",
    "access_token": "string",
    "profile": {...}
}
```

```
POST /auth/login
Body: {
    "email": "string",
    "password": "string"
}
Response: {
    "access_token": "string",
    "refresh_token": "string",
    "user": {...}
}
```

### Creator Profile Endpoints

```
GET /creators/{creator_id}
Response: {
    "creator": {...}
}
```

```
PUT /creators/{creator_id}
Body: {
    "updates": {...}
}
Response: {
    "creator": {...}
}
```

```
GET /creators/{creator_id}/videos
Query: ?category=string&limit=number
Response: {
    "videos": [...],
    "pagination": {...}
}
```

### Matching Endpoints

```
GET /creators/{creator_id}/matches
Query: ?min_score=number&category=string
Response: {
    "matches": [
        {
            "campaign": {...},
            "match_score": number,
            "components": {...}
        }
    ]
}
```

```
GET /matches/{creator_id}/{campaign_id}/explanation
Response: {
    "explanation": "string",
    "match_components": {...}
}
```

```
POST /matches/{creator_id}/{campaign_id}/outreach
Response: {
    "email_subject": "string",
    "email_body": "string",
    "collaboration_ideas": [...]
}
```

### Brand Endpoints

```
GET /brands/{brand_id}/matched-creators
Query: ?campaign_id=string&min_score=number
Response: {
    "creators": [
        {
            "creator": {...},
            "match_score": number,
            "analysis": {...}
        }
    ]
}
```

```
GET /brands/{brand_id}/creator-analysis/{creator_id}
Query: ?campaign_id=string
Response: {
    "fit_analysis": "string",
    "roi_estimate": {...},
    "strengths": [...],
    "risks": [...]
}
```

### Assignment Endpoints

```
POST /assignments
Body: {
    "brand_id": "string",
    "creator_id": "string",
    "campaign_id": "string",
    "brief": "string",
    "deliverables": [...],
    "deadline": "string"
}
Response: {
    "assignment": {...}
}
```

```
GET /assignments/{assignment_id}
Response: {
    "assignment": {...}
}
```

```
PUT /assignments/{assignment_id}/status
Body: {
    "status": "string",
    "user_id": "string",
    "role": "string"
}
Response: {
    "assignment": {...}
}
```

```
GET /creators/{creator_id}/assignments
Query: ?status=string&brand_id=string
Response: {
    "assignments": [...]
}
```

```
GET /creators/{creator_id}/calendar
Query: ?start_date=string&end_date=string
Response: {
    "calendar": {
        "2024-01-15": [...],
        "2024-01-16": [...]
    }
}
```

### Content Creation Endpoints

```
POST /content/generate
Body: {
    "creator_id": "string",
    "source_type": "creator_idea" | "trend" | "assignment",
    "source_id": "string",
    "input_text": "string"
}
Response: {
    "content_idea": {...}
}
```

```
GET /content/{content_idea_id}
Response: {
    "content_idea": {...}
}
```

```
POST /content/{content_idea_id}/voiceover
Body: {
    "voice_id": "string",
    "language": "string"
}
Response: {
    "voiceover_url": "string",
    "duration": number
}
```

```
GET /creators/{creator_id}/trends
Query: ?category=string&limit=number
Response: {
    "trends": [
        {
            "trend": {...},
            "relevance_score": number
        }
    ]
}
```

### Performance Prediction Endpoints

```
POST /predictions/pre-production
Body: {
    "creator_id": "string",
    "content_idea_id": "string"
}
Response: {
    "predictions": {
        "views": number,
        "engagement_rate": number,
        "retention_rate": number,
        "confidence": number
    },
    "script_features": {...},
    "feedback": {...}
}
```

```
POST /predictions/post-production
Body: {
    "creator_id": "string",
    "video_url": "string",
    "script_text": "string"
}
Response: {
    "analysis": {
        "visual_features": {...},
        "audio_features": {...},
        "technical_features": {...}
    },
    "predictions": {...}
}
```

### Campaign Endpoints

```
GET /campaigns
Query: ?category=string&lifecycle_stage=string
Response: {
    "campaigns": [...]
}
```

```
GET /campaigns/{campaign_id}
Response: {
    "campaign": {...}
}
```

### Notification Endpoints

```
GET /notifications/{user_id}
Query: ?unread_only=boolean&limit=number
Response: {
    "notifications": [...]
}
```

```
PUT /notifications/{notification_id}/read
Response: {
    "success": boolean
}
```



## Algorithms and Implementation Details

### Synthetic Data Generation Algorithm

**Purpose:** Generate realistic video performance data with logical correlations for cold start handling and ML training.

**Algorithm:**

```python
def generate_synthetic_video_with_correlations(creator_profile, performance_label):
    """
    Generate synthetic video with realistic feature correlations
    
    Key Correlations:
    1. Hook score strongly influences retention and CTR
    2. Emotional intensity correlates with engagement rate
    3. Novelty score affects views (viral potential)
    4. Trend alignment boosts all metrics
    5. Niche determines baseline engagement multiplier
    6. Video length affects retention (shorter = higher retention)
    7. Posting hour affects initial views (peak hours = more views)
    """
    
    # Step 1: Generate base features based on performance label
    if performance_label == "high":
        hook_score = random.uniform(0.7, 0.95)
        emotional_intensity = random.uniform(0.6, 0.9)
        novelty_score = random.uniform(0.6, 0.85)
        trend_alignment = random.uniform(0.7, 1.0)
    elif performance_label == "medium":
        hook_score = random.uniform(0.4, 0.7)
        emotional_intensity = random.uniform(0.4, 0.7)
        novelty_score = random.uniform(0.3, 0.6)
        trend_alignment = random.uniform(0.4, 0.7)
    else:  # low
        hook_score = random.uniform(0.1, 0.4)
        emotional_intensity = random.uniform(0.1, 0.4)
        novelty_score = random.uniform(0.1, 0.3)
        trend_alignment = random.uniform(0.1, 0.4)
    
    # Step 2: Generate metadata features
    video_length = random.choice([30, 60, 90, 120, 180, 300, 600])
    posting_hour = random.randint(0, 23)
    hashtag_count = random.randint(3, 15)
    
    # Peak posting hours (9am, 12pm, 6pm, 9pm) get boost
    posting_hour_boost = 1.2 if posting_hour in [9, 12, 18, 21] else 1.0
    
    # Shorter videos get retention boost
    length_retention_factor = 1.0 - (video_length / 1200)  # Max 600s = 0.5 factor
    
    # Step 3: Generate post-production features (correlated with pre-production)
    scene_count = max(3, int(video_length / random.uniform(10, 20)))
    face_count = random.randint(0, 3)
    
    # Emotion distribution correlates with emotional_intensity
    if emotional_intensity > 0.7:
        emotion_distribution = {
            "happy": random.uniform(0.5, 0.8),
            "surprised": random.uniform(0.1, 0.3),
            "neutral": random.uniform(0.05, 0.15),
            "sad": random.uniform(0.0, 0.05)
        }
    else:
        emotion_distribution = {
            "happy": random.uniform(0.2, 0.5),
            "surprised": random.uniform(0.05, 0.2),
            "neutral": random.uniform(0.3, 0.6),
            "sad": random.uniform(0.0, 0.1)
        }
    
    # Normalize emotion distribution
    total = sum(emotion_distribution.values())
    emotion_distribution = {k: v/total for k, v in emotion_distribution.items()}
    
    speech_rate = random.uniform(120, 180)  # WPM
    brightness = random.uniform(0.3, 0.8)
    motion_intensity = random.uniform(0.2, 0.9)
    
    # Step 4: Calculate performance outcomes with correlations
    
    # Base engagement from content quality
    base_engagement = (
        hook_score * 0.35 +
        emotional_intensity * 0.25 +
        novelty_score * 0.20 +
        trend_alignment * 0.20
    )
    
    # Apply niche multiplier
    niche_multipliers = {
        "Tech": 0.8,
        "Fitness": 1.0,
        "Finance": 0.7,
        "Fashion": 1.2
    }
    niche = creator_profile["niche_tags"][0]
    niche_category = get_category_from_niche(niche)
    niche_multiplier = niche_multipliers.get(niche_category, 1.0)
    
    # Final engagement rate with noise
    engagement_rate = base_engagement * niche_multiplier * random.uniform(0.85, 1.15)
    engagement_rate = max(0.02, min(0.15, engagement_rate))  # Clamp to realistic range
    
    # Views with log-normal distribution (influenced by novelty and trend)
    view_base_mean = 8 + (novelty_score * 3) + (trend_alignment * 2)
    views = int(random.lognormal(view_base_mean, 1.2)) * posting_hour_boost
    
    # Retention rate (influenced by hook and video length)
    retention_base = 0.35 + (hook_score * 0.40)
    retention_rate = retention_base * (1 + length_retention_factor * 0.2)
    retention_rate = max(0.40, min(0.85, retention_rate + random.uniform(-0.05, 0.05)))
    
    # CTR (influenced by hook and thumbnail quality - approximated by novelty)
    ctr_base = 0.015 + (hook_score * 0.05) + (novelty_score * 0.02)
    ctr = max(0.01, min(0.08, ctr_base + random.uniform(-0.005, 0.005)))
    
    # Step 5: Return complete video record
    return {
        "video_id": generate_uuid(),
        "creator_id": creator_profile["creator_id"],
        "category": random.choice(get_categories_for_niche(niche)),
        "niche": niche,
        # Pre-production features
        "hook_score": round(hook_score, 3),
        "emotional_intensity": round(emotional_intensity, 3),
        "novelty_score": round(novelty_score, 3),
        "video_length": video_length,
        "posting_hour": posting_hour,
        "hashtag_count": hashtag_count,
        "trend_alignment": round(trend_alignment, 3),
        # Post-production features
        "scene_count": scene_count,
        "face_count": face_count,
        "emotion_distribution": emotion_distribution,
        "speech_rate": round(speech_rate, 1),
        "brightness": round(brightness, 3),
        "motion_intensity": round(motion_intensity, 3),
        # Performance outcomes
        "views": views,
        "engagement_rate": round(engagement_rate, 4),
        "retention_rate": round(retention_rate, 3),
        "ctr": round(ctr, 4),
        "performance_label": performance_label,
        "synthetic_data": True,
        "created_at": generate_past_timestamp()
    }
```

**Correlation Matrix:**

| Feature | Influences | Correlation Strength |
|---------|-----------|---------------------|
| hook_score | retention_rate, ctr | Strong (0.7-0.9) |
| emotional_intensity | engagement_rate | Strong (0.6-0.8) |
| novelty_score | views, engagement_rate | Medium (0.5-0.7) |
| trend_alignment | All metrics | Medium (0.4-0.6) |
| video_length | retention_rate | Negative Medium (-0.4 to -0.6) |
| posting_hour | views | Weak (0.2-0.3) |
| niche | engagement_rate | Multiplier effect |



### Matching Score Algorithm

**Purpose:** Compute multi-dimensional match score between creator and campaign.

**Algorithm:**

```python
def compute_final_match_score(creator, campaign, creator_videos):
    """
    Compute weighted match score with four components
    
    Formula:
    final_score = (
        0.40 * embedding_similarity +
        0.25 * audience_match +
        0.20 * category_strength +
        0.15 * engagement_fit
    ) * confidence_adjustment
    
    confidence_adjustment = 0.7 + 0.3 * creator_history_depth_score
    """
    
    # Component 1: Embedding Similarity (40% weight)
    embedding_sim = cosine_similarity(
        creator["embedding_vector"],
        campaign["embedding_vector"]
    )
    
    # Component 2: Audience Match (25% weight)
    audience_match = compute_audience_overlap(
        creator["audience_demographics"],
        campaign["target_demographics"]
    )
    
    # Component 3: Category Strength (20% weight)
    category_strength = compute_category_performance(
        creator["creator_id"],
        campaign["category"],
        creator_videos
    )
    
    # Component 4: Engagement Fit (15% weight)
    engagement_fit = compute_engagement_alignment(
        creator,
        campaign,
        creator_videos
    )
    
    # Calculate base score
    base_score = (
        0.40 * embedding_sim +
        0.25 * audience_match +
        0.20 * category_strength +
        0.15 * engagement_fit
    )
    
    # Apply confidence adjustment based on data quality
    history_depth = calculate_history_depth_score(creator_videos)
    confidence_adjustment = 0.7 + 0.3 * history_depth
    
    final_score = base_score * confidence_adjustment
    
    return {
        "final_match_score": round(final_score, 3),
        "embedding_similarity": round(embedding_sim, 3),
        "audience_match": round(audience_match, 3),
        "category_strength": round(category_strength, 3),
        "engagement_fit": round(engagement_fit, 3),
        "creator_history_depth_score": round(history_depth, 3)
    }


def cosine_similarity(vec1, vec2):
    """Compute cosine similarity between two vectors"""
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = math.sqrt(sum(a * a for a in vec1))
    norm2 = math.sqrt(sum(b * b for b in vec2))
    return dot_product / (norm1 * norm2)


def compute_audience_overlap(creator_demo, campaign_demo):
    """
    Compute audience demographic overlap
    
    Weights:
    - Country overlap: 40%
    - Age group overlap: 30%
    - Gender match: 20%
    - Interest overlap: 10%
    """
    # Country overlap (Jaccard similarity)
    creator_countries = set(creator_demo["countries"])
    campaign_countries = set(campaign_demo["countries"])
    country_overlap = len(creator_countries & campaign_countries) / len(creator_countries | campaign_countries)
    
    # Age group overlap
    creator_ages = set(creator_demo["age_groups"])
    campaign_ages = set(campaign_demo["age_groups"])
    age_overlap = len(creator_ages & campaign_ages) / len(creator_ages | campaign_ages)
    
    # Gender match
    if campaign_demo.get("gender_preference") == "any":
        gender_match = 1.0
    else:
        target_gender = campaign_demo["gender_preference"]
        creator_gender_dist = creator_demo["gender_distribution"]
        gender_match = creator_gender_dist.get(target_gender, 0.5)
    
    # Interest overlap
    creator_interests = set(creator_demo.get("interests", []))
    campaign_interests = set(campaign_demo.get("interests", []))
    if creator_interests and campaign_interests:
        interest_overlap = len(creator_interests & campaign_interests) / len(creator_interests | campaign_interests)
    else:
        interest_overlap = 0.5  # Neutral if no interest data
    
    # Weighted average
    audience_score = (
        0.40 * country_overlap +
        0.30 * age_overlap +
        0.20 * gender_match +
        0.10 * interest_overlap
    )
    
    return audience_score


def compute_category_performance(creator_id, campaign_category, creator_videos):
    """
    Compute creator's historical performance in campaign category
    """
    # Filter videos by category
    category_videos = [v for v in creator_videos if v["category"] == campaign_category]
    
    if not category_videos:
        return 0.5  # Neutral score if no history in category
    
    # Calculate average engagement in category
    avg_engagement = sum(v["engagement_rate"] for v in category_videos) / len(category_videos)
    
    # Get niche baseline for normalization
    niche = creator_videos[0]["niche"]
    niche_baseline = get_niche_baseline_engagement(niche)
    
    # Normalize against baseline
    normalized_engagement = avg_engagement / niche_baseline
    
    # Apply confidence based on video count (more videos = higher confidence)
    video_count_confidence = min(1.0, len(category_videos) / 10)  # Max confidence at 10+ videos
    
    # Final score
    category_score = normalized_engagement * (0.7 + 0.3 * video_count_confidence)
    
    return min(1.0, category_score)  # Cap at 1.0


def compute_engagement_alignment(creator, campaign, creator_videos):
    """
    Compute how well creator's engagement metrics align with campaign requirements
    """
    # Get creator's average engagement
    avg_engagement = creator["avg_engagement_rate"]
    
    # Get niche baseline
    niche = creator["niche_tags"][0]
    niche_baseline = get_niche_baseline_engagement(niche)
    
    # Normalize creator engagement
    normalized_engagement = avg_engagement / niche_baseline
    
    # Campaign budget tier implies minimum engagement expectations
    budget_tier_requirements = {
        "low": 0.7,      # 70% of baseline acceptable
        "medium": 1.0,   # At baseline
        "high": 1.3      # 130% of baseline expected
    }
    
    required_engagement = budget_tier_requirements.get(campaign["budget_tier"], 1.0)
    
    # Score based on how well creator meets requirement
    if normalized_engagement >= required_engagement:
        engagement_score = 1.0
    else:
        engagement_score = normalized_engagement / required_engagement
    
    # Factor in follower count vs budget
    follower_count = creator["follower_count"]
    budget_follower_alignment = compute_budget_follower_fit(follower_count, campaign["budget_tier"])
    
    # Weighted combination
    final_engagement_fit = 0.7 * engagement_score + 0.3 * budget_follower_alignment
    
    return final_engagement_fit


def compute_budget_follower_fit(follower_count, budget_tier):
    """Check if creator's follower count aligns with campaign budget"""
    budget_follower_ranges = {
        "low": (5000, 50000),
        "medium": (30000, 200000),
        "high": (100000, 1000000)
    }
    
    min_followers, max_followers = budget_follower_ranges[budget_tier]
    
    if min_followers <= follower_count <= max_followers:
        return 1.0
    elif follower_count < min_followers:
        return follower_count / min_followers
    else:  # follower_count > max_followers
        return max_followers / follower_count


def calculate_history_depth_score(creator_videos):
    """
    Calculate confidence score based on real vs synthetic data ratio
    """
    real_videos = [v for v in creator_videos if not v.get("synthetic_data", False)]
    total_videos = len(creator_videos)
    
    if total_videos == 0:
        return 0.0
    
    real_ratio = len(real_videos) / total_videos
    return real_ratio


def get_niche_baseline_engagement(niche):
    """Get baseline engagement rate for niche (from aggregated data)"""
    # These would be computed from actual data in production
    niche_baselines = {
        "Tech": 0.045,
        "Fitness": 0.065,
        "Finance": 0.038,
        "Fashion": 0.078
    }
    
    # Map specific niche to category
    for category, baseline in niche_baselines.items():
        if category.lower() in niche.lower():
            return baseline
    
    return 0.055  # Default baseline
```



### ML Model Architecture

**Purpose:** Train models for pre-production and post-production performance prediction.

#### Pre-Production Model

**Input Features (15 features):**

1. **Script Features (5):**
   - hook_score (0-1)
   - emotional_intensity (0-1)
   - novelty_score (0-1)
   - pacing_score (0-1)
   - cta_strength (0-1)

2. **Metadata Features (3):**
   - video_length (seconds, normalized)
   - posting_hour (0-23, cyclical encoding)
   - hashtag_count (normalized)

3. **Creator Features (4):**
   - avg_engagement_rate (normalized)
   - follower_count (log-normalized)
   - niche_category (one-hot encoded, 4 categories)
   - creator_history_depth_score (0-1)

4. **Trend Features (3):**
   - trend_alignment (0-1)
   - trend_popularity (0-100, normalized)
   - trend_lifecycle_stage (encoded: emerging=0.3, peak=1.0, declining=0.5)

**Target Variables (4):**
- predicted_views (log-transformed)
- predicted_engagement_rate (0-1)
- predicted_retention_rate (0-1)
- predicted_ctr (0-1)

**Model Architecture:**
```python
# Random Forest Regressor (Multi-output)
model = RandomForestRegressor(
    n_estimators=200,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=5,
    max_features='sqrt',
    random_state=42,
    n_jobs=-1
)

# Or XGBoost for better performance
model = MultiOutputRegressor(
    XGBRegressor(
        n_estimators=200,
        max_depth=8,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42
    )
)
```

**Training Process:**
```python
def train_pre_production_model():
    # 1. Load data
    videos = query_all_creator_videos()
    
    # 2. Filter for videos with pre-production features
    videos_with_features = [v for v in videos if "hook_score" in v]
    
    # 3. Prepare feature matrix X
    X = []
    for video in videos_with_features:
        features = [
            video["hook_score"],
            video["emotional_intensity"],
            video["novelty_score"],
            video.get("pacing_score", 0.5),
            video.get("cta_strength", 0.5),
            normalize_video_length(video["video_length"]),
            encode_cyclical_hour(video["posting_hour"]),
            normalize_hashtag_count(video["hashtag_count"]),
            video["creator_avg_engagement"],
            math.log10(video["creator_follower_count"]),
            encode_niche_category(video["niche"]),
            video.get("creator_history_depth_score", 1.0),
            video.get("trend_alignment", 0.5),
            normalize_trend_popularity(video.get("trend_popularity", 50)),
            encode_trend_lifecycle(video.get("trend_lifecycle", "peak"))
        ]
        X.append(features)
    
    # 4. Prepare target matrix y
    y = []
    for video in videos_with_features:
        targets = [
            math.log10(video["views"]),  # Log-transform views
            video["engagement_rate"],
            video["retention_rate"],
            video["ctr"]
        ]
        y.append(targets)
    
    # 5. Apply sample weights (real data weighted higher)
    sample_weights = [
        2.0 if not video.get("synthetic_data", False) else 1.0
        for video in videos_with_features
    ]
    
    # 6. Train/validation split
    X_train, X_val, y_train, y_val, w_train, w_val = train_test_split(
        X, y, sample_weights, test_size=0.2, random_state=42
    )
    
    # 7. Train model
    model.fit(X_train, y_train, sample_weight=w_train)
    
    # 8. Evaluate
    y_pred = model.predict(X_val)
    mae = mean_absolute_error(y_val, y_pred)
    r2 = r2_score(y_val, y_pred)
    
    # 9. Save model to S3
    model_version = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_model_to_s3(model, f"pre_production_model_{model_version}.pkl")
    
    return {
        "model_version": model_version,
        "mae": mae,
        "r2": r2,
        "training_samples": len(X_train),
        "validation_samples": len(X_val)
    }
```

#### Post-Production Model

**Input Features (20 features):**

1. **Visual Features (6):**
   - scene_count (normalized)
   - face_count (normalized)
   - emotion_happy_ratio (0-1)
   - emotion_surprised_ratio (0-1)
   - brightness (0-1)
   - motion_intensity (0-1)

2. **Audio Features (2):**
   - speech_rate (WPM, normalized)
   - script_similarity (0-1)

3. **Technical Features (3):**
   - video_length (normalized)
   - resolution_score (0-1, based on resolution)
   - audio_quality_score (0-1, based on volume consistency)

4. **Creator Features (4):**
   - avg_engagement_rate (normalized)
   - follower_count (log-normalized)
   - niche_category (one-hot encoded)
   - creator_history_depth_score (0-1)

5. **Metadata Features (5):**
   - posting_hour (cyclical encoding)
   - hashtag_count (normalized)
   - trend_alignment (0-1)
   - category_performance_score (0-1)
   - days_since_last_video (normalized)

**Target Variables (4):**
- predicted_views (log-transformed)
- predicted_engagement_rate (0-1)
- predicted_retention_rate (0-1)
- predicted_ctr (0-1)

**Model Architecture:** Same as pre-production (Random Forest or XGBoost)

**Training Process:** Similar to pre-production, but with post-production features



## Error Handling

### Error Categories and Handling Strategies

#### 1. Authentication Errors

**Errors:**
- Invalid credentials
- Expired tokens
- Insufficient permissions

**Handling:**
```python
class AuthenticationError(Exception):
    def __init__(self, message, error_code):
        self.message = message
        self.error_code = error_code

# In Lambda handler
try:
    user = authenticate_request(event)
except AuthenticationError as e:
    return {
        "statusCode": 401,
        "body": json.dumps({
            "error": e.message,
            "error_code": e.error_code
        })
    }
```

#### 2. AWS Service Errors

**Errors:**
- Bedrock throttling
- DynamoDB capacity exceeded
- S3 access denied
- Rekognition/Transcribe failures

**Handling:**
```python
import boto3
from botocore.exceptions import ClientError
import time

def call_bedrock_with_retry(prompt, max_retries=3):
    """Call Bedrock with exponential backoff retry"""
    for attempt in range(max_retries):
        try:
            response = bedrock_client.invoke_model(
                modelId="anthropic.claude-3-haiku-20240307-v1:0",
                body=json.dumps({"prompt": prompt})
            )
            return response
        except ClientError as e:
            if e.response['Error']['Code'] == 'ThrottlingException':
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    time.sleep(wait_time)
                    continue
            raise
    
    raise Exception("Max retries exceeded for Bedrock API")

def handle_dynamodb_error(error):
    """Handle DynamoDB errors with appropriate responses"""
    error_code = error.response['Error']['Code']
    
    if error_code == 'ProvisionedThroughputExceededException':
        return {
            "statusCode": 503,
            "body": json.dumps({
                "error": "Service temporarily unavailable. Please try again.",
                "retry_after": 5
            })
        }
    elif error_code == 'ResourceNotFoundException':
        return {
            "statusCode": 404,
            "body": json.dumps({"error": "Resource not found"})
        }
    else:
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Internal server error"})
        }
```

#### 3. Data Validation Errors

**Errors:**
- Missing required fields
- Invalid data types
- Out-of-range values
- Invalid foreign key references

**Handling:**
```python
from pydantic import BaseModel, validator, ValidationError

class AssignmentCreate(BaseModel):
    brand_id: str
    creator_id: str
    campaign_id: str
    brief: str
    deliverables: list[str]
    deadline: str
    
    @validator('deadline')
    def deadline_must_be_future(cls, v):
        deadline_dt = datetime.fromisoformat(v)
        min_deadline = datetime.now() + timedelta(hours=48)
        if deadline_dt < min_deadline:
            raise ValueError('Deadline must be at least 48 hours in future')
        return v
    
    @validator('deliverables')
    def deliverables_not_empty(cls, v):
        if not v:
            raise ValueError('Deliverables list cannot be empty')
        return v

# In Lambda handler
try:
    assignment_data = AssignmentCreate(**request_body)
except ValidationError as e:
    return {
        "statusCode": 400,
        "body": json.dumps({
            "error": "Validation failed",
            "details": e.errors()
        })
    }
```

#### 4. Business Logic Errors

**Errors:**
- Invalid status transitions
- Duplicate operations
- Resource conflicts

**Handling:**
```python
class BusinessLogicError(Exception):
    pass

def update_assignment_status(assignment_id, new_status, user_role):
    """Update assignment status with validation"""
    assignment = get_assignment(assignment_id)
    
    # Validate status transition
    valid_transitions = {
        "pending": ["accepted", "rejected"],
        "accepted": ["in_progress"],
        "in_progress": ["submitted"],
        "submitted": ["completed"]
    }
    
    current_status = assignment["status"]
    if new_status not in valid_transitions.get(current_status, []):
        raise BusinessLogicError(
            f"Invalid status transition from {current_status} to {new_status}"
        )
    
    # Validate user permissions
    if user_role == "creator" and new_status in ["completed"]:
        raise BusinessLogicError("Only brands can mark assignments as completed")
    
    # Update status
    update_item(assignment_id, {"status": new_status})
```

#### 5. External Service Timeouts

**Handling:**
```python
import signal

class TimeoutError(Exception):
    pass

def timeout_handler(signum, frame):
    raise TimeoutError("Operation timed out")

def analyze_video_with_timeout(video_url, timeout_seconds=25):
    """Analyze video with timeout to prevent Lambda timeout"""
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(timeout_seconds)
    
    try:
        result = analyze_video(video_url)
        signal.alarm(0)  # Cancel alarm
        return result
    except TimeoutError:
        return {
            "error": "Video analysis timed out",
            "partial_results": None
        }
```

#### 6. Logging and Monitoring

**CloudWatch Logging:**
```python
import logging
import json

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    request_id = context.request_id
    
    logger.info(json.dumps({
        "request_id": request_id,
        "event_type": "request_start",
        "path": event.get("path"),
        "method": event.get("httpMethod")
    }))
    
    try:
        result = process_request(event)
        
        logger.info(json.dumps({
            "request_id": request_id,
            "event_type": "request_success",
            "duration_ms": context.get_remaining_time_in_millis()
        }))
        
        return result
        
    except Exception as e:
        logger.error(json.dumps({
            "request_id": request_id,
            "event_type": "request_error",
            "error_type": type(e).__name__,
            "error_message": str(e),
            "stack_trace": traceback.format_exc()
        }))
        
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "Internal server error",
                "request_id": request_id
            })
        }
```



## Frontend Architecture

### Technology Stack

- **Framework:** React 18 with TypeScript
- **Styling:** Tailwind CSS
- **State Management:** React Context API + Custom Hooks
- **Routing:** React Router v6
- **API Client:** Axios with interceptors
- **Authentication:** AWS Amplify Auth
- **Build Tool:** Vite

### Component Structure

```
src/
├── components/
│   ├── auth/
│   │   ├── LoginForm.tsx
│   │   ├── RegisterForm.tsx
│   │   └── ProtectedRoute.tsx
│   ├── creator/
│   │   ├── Dashboard.tsx
│   │   ├── MatchList.tsx
│   │   ├── MatchCard.tsx
│   │   ├── AssignmentList.tsx
│   │   ├── ContentCalendar.tsx
│   │   ├── ContentIdeaGenerator.tsx
│   │   ├── TrendExplorer.tsx
│   │   └── PerformancePredictor.tsx
│   ├── brand/
│   │   ├── Dashboard.tsx
│   │   ├── CreatorMatchList.tsx
│   │   ├── CreatorAnalysis.tsx
│   │   ├── AssignmentCreator.tsx
│   │   └── CampaignManager.tsx
│   ├── shared/
│   │   ├── Navbar.tsx
│   │   ├── NotificationBell.tsx
│   │   ├── LoadingSpinner.tsx
│   │   └── ErrorBoundary.tsx
│   └── ui/
│       ├── Button.tsx
│       ├── Card.tsx
│       ├── Modal.tsx
│       └── Input.tsx
├── hooks/
│   ├── useAuth.ts
│   ├── useMatches.ts
│   ├── useAssignments.ts
│   ├── useNotifications.ts
│   └── useContentIdeas.ts
├── services/
│   ├── api.ts
│   ├── auth.service.ts
│   ├── match.service.ts
│   ├── assignment.service.ts
│   ├── content.service.ts
│   └── notification.service.ts
├── contexts/
│   ├── AuthContext.tsx
│   └── NotificationContext.tsx
├── types/
│   ├── creator.types.ts
│   ├── campaign.types.ts
│   ├── assignment.types.ts
│   └── api.types.ts
├── utils/
│   ├── formatters.ts
│   ├── validators.ts
│   └── constants.ts
└── App.tsx
```

### Key Components

#### Creator Dashboard
```typescript
// src/components/creator/Dashboard.tsx
import React, { useEffect, useState } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { useMatches } from '../../hooks/useMatches';
import { useAssignments } from '../../hooks/useAssignments';
import MatchList from './MatchList';
import AssignmentList from './AssignmentList';
import ContentCalendar from './ContentCalendar';

const CreatorDashboard: React.FC = () => {
  const { user } = useAuth();
  const { matches, loading: matchesLoading } = useMatches(user.creator_id);
  const { assignments, loading: assignmentsLoading } = useAssignments(user.creator_id);
  
  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Creator Dashboard</h1>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Matches Section */}
        <div className="lg:col-span-2">
          <h2 className="text-2xl font-semibold mb-4">Campaign Matches</h2>
          {matchesLoading ? (
            <LoadingSpinner />
          ) : (
            <MatchList matches={matches} />
          )}
        </div>
        
        {/* Assignments Section */}
        <div>
          <h2 className="text-2xl font-semibold mb-4">Active Assignments</h2>
          {assignmentsLoading ? (
            <LoadingSpinner />
          ) : (
            <AssignmentList assignments={assignments} />
          )}
        </div>
      </div>
      
      {/* Content Calendar */}
      <div className="mt-8">
        <h2 className="text-2xl font-semibold mb-4">Content Calendar</h2>
        <ContentCalendar creatorId={user.creator_id} />
      </div>
    </div>
  );
};

export default CreatorDashboard;
```

#### Match Card with Explanation
```typescript
// src/components/creator/MatchCard.tsx
import React, { useState } from 'react';
import { Campaign, MatchScore } from '../../types';
import { matchService } from '../../services/match.service';

interface MatchCardProps {
  campaign: Campaign;
  matchScore: MatchScore;
}

const MatchCard: React.FC<MatchCardProps> = ({ campaign, matchScore }) => {
  const [explanation, setExplanation] = useState<string | null>(null);
  const [showExplanation, setShowExplanation] = useState(false);
  
  const loadExplanation = async () => {
    if (!explanation) {
      const result = await matchService.getExplanation(
        campaign.campaign_id,
        matchScore.creator_id
      );
      setExplanation(result.explanation);
    }
    setShowExplanation(true);
  };
  
  return (
    <div className="bg-white rounded-lg shadow-md p-6 mb-4">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-xl font-bold">{campaign.campaign_name}</h3>
          <p className="text-gray-600">{campaign.brand_name}</p>
        </div>
        <div className="text-right">
          <div className="text-2xl font-bold text-green-600">
            {(matchScore.final_match_score * 100).toFixed(0)}%
          </div>
          <div className="text-sm text-gray-500">Match Score</div>
        </div>
      </div>
      
      <p className="text-gray-700 mb-4">{campaign.brief}</p>
      
      <div className="flex gap-2 mb-4">
        <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm">
          {campaign.category}
        </span>
        <span className="px-3 py-1 bg-purple-100 text-purple-800 rounded-full text-sm">
          {campaign.budget_tier}
        </span>
        <span className="px-3 py-1 bg-orange-100 text-orange-800 rounded-full text-sm">
          {campaign.lifecycle_stage}
        </span>
      </div>
      
      <div className="flex gap-2">
        <button
          onClick={loadExplanation}
          className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
        >
          Why This Match?
        </button>
        <button className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700">
          Generate Outreach
        </button>
      </div>
      
      {showExplanation && explanation && (
        <div className="mt-4 p-4 bg-gray-50 rounded">
          <p className="text-gray-800">{explanation}</p>
        </div>
      )}
    </div>
  );
};

export default MatchCard;
```

### API Service Layer

```typescript
// src/services/api.ts
import axios, { AxiosInstance } from 'axios';
import { Auth } from 'aws-amplify';

class ApiService {
  private client: AxiosInstance;
  
  constructor() {
    this.client = axios.create({
      baseURL: process.env.REACT_APP_API_URL,
      timeout: 30000,
    });
    
    // Request interceptor to add auth token
    this.client.interceptors.request.use(async (config) => {
      try {
        const session = await Auth.currentSession();
        const token = session.getIdToken().getJwtToken();
        config.headers.Authorization = `Bearer ${token}`;
      } catch (error) {
        console.error('Failed to get auth token', error);
      }
      return config;
    });
    
    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          // Redirect to login
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }
  
  get<T>(url: string, params?: any): Promise<T> {
    return this.client.get(url, { params }).then(res => res.data);
  }
  
  post<T>(url: string, data?: any): Promise<T> {
    return this.client.post(url, data).then(res => res.data);
  }
  
  put<T>(url: string, data?: any): Promise<T> {
    return this.client.put(url, data).then(res => res.data);
  }
  
  delete<T>(url: string): Promise<T> {
    return this.client.delete(url).then(res => res.data);
  }
}

export const apiService = new ApiService();
```



## Deployment Strategy

### Infrastructure as Code

All AWS resources will be provisioned using batch scripts for automated deployment.

#### Deployment Scripts Structure

```
deployment/
├── 1_setup_iam_roles.bat
├── 2_create_dynamodb_tables.bat
├── 3_deploy_lambda_functions.bat
├── 4_setup_api_gateway.bat
├── 5_configure_cognito.bat
├── 6_setup_eventbridge.bat
├── 7_deploy_frontend.bat
├── 8_seed_initial_data.bat
└── cleanup.bat
```

### Deployment Steps

#### Step 1: IAM Roles and Policies

```batch
@echo off
REM 1_setup_iam_roles.bat

echo Creating IAM roles for Lambda functions...

REM Create Lambda execution role
aws iam create-role ^
  --role-name CreatorPlatformLambdaRole ^
  --assume-role-policy-document file://policies/lambda-trust-policy.json

REM Attach policies
aws iam attach-role-policy ^
  --role-name CreatorPlatformLambdaRole ^
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

aws iam attach-role-policy ^
  --role-name CreatorPlatformLambdaRole ^
  --policy-arn arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess

aws iam attach-role-policy ^
  --role-name CreatorPlatformLambdaRole ^
  --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

REM Create custom policy for Bedrock
aws iam create-policy ^
  --policy-name BedrockAccessPolicy ^
  --policy-document file://policies/bedrock-policy.json

aws iam attach-role-policy ^
  --role-name CreatorPlatformLambdaRole ^
  --policy-arn arn:aws:iam::%ACCOUNT_ID%:policy/BedrockAccessPolicy

echo IAM roles created successfully
```

#### Step 2: DynamoDB Tables

```batch
@echo off
REM 2_create_dynamodb_tables.bat

echo Creating DynamoDB tables...

REM Creators table
aws dynamodb create-table ^
  --table-name Creators ^
  --attribute-definitions ^
    AttributeName=creator_id,AttributeType=S ^
    AttributeName=niche_tags,AttributeType=S ^
    AttributeName=avg_engagement_rate,AttributeType=N ^
  --key-schema ^
    AttributeName=creator_id,KeyType=HASH ^
  --billing-mode PAY_PER_REQUEST ^
  --global-secondary-indexes ^
    "IndexName=niche-index,KeySchema=[{AttributeName=niche_tags,KeyType=HASH},{AttributeName=avg_engagement_rate,KeyType=RANGE}],Projection={ProjectionType=ALL}"

REM Creator_Videos table
aws dynamodb create-table ^
  --table-name Creator_Videos ^
  --attribute-definitions ^
    AttributeName=creator_id,AttributeType=S ^
    AttributeName=video_id,AttributeType=S ^
    AttributeName=category,AttributeType=S ^
    AttributeName=engagement_rate,AttributeType=N ^
  --key-schema ^
    AttributeName=creator_id,KeyType=HASH ^
    AttributeName=video_id,KeyType=RANGE ^
  --billing-mode PAY_PER_REQUEST ^
  --global-secondary-indexes ^
    "IndexName=category-performance-index,KeySchema=[{AttributeName=category,KeyType=HASH},{AttributeName=engagement_rate,KeyType=RANGE}],Projection={ProjectionType=ALL}"

REM Creator_Category_Performance table
aws dynamodb create-table ^
  --table-name Creator_Category_Performance ^
  --attribute-definitions ^
    AttributeName=creator_id,AttributeType=S ^
    AttributeName=category,AttributeType=S ^
  --key-schema ^
    AttributeName=creator_id,KeyType=HASH ^
    AttributeName=category,KeyType=RANGE ^
  --billing-mode PAY_PER_REQUEST

REM Brand_Campaigns table
aws dynamodb create-table ^
  --table-name Brand_Campaigns ^
  --attribute-definitions ^
    AttributeName=campaign_id,AttributeType=S ^
    AttributeName=category,AttributeType=S ^
    AttributeName=lifecycle_stage,AttributeType=S ^
    AttributeName=created_at,AttributeType=S ^
  --key-schema ^
    AttributeName=campaign_id,KeyType=HASH ^
  --billing-mode PAY_PER_REQUEST ^
  --global-secondary-indexes ^
    "IndexName=category-lifecycle-index,KeySchema=[{AttributeName=category,KeyType=HASH},{AttributeName=lifecycle_stage,KeyType=RANGE}],Projection={ProjectionType=ALL}" ^
    "IndexName=lifecycle-index,KeySchema=[{AttributeName=lifecycle_stage,KeyType=HASH},{AttributeName=created_at,KeyType=RANGE}],Projection={ProjectionType=ALL}"

REM Campaign_Match_Scores table
aws dynamodb create-table ^
  --table-name Campaign_Match_Scores ^
  --attribute-definitions ^
    AttributeName=creator_id,AttributeType=S ^
    AttributeName=campaign_id,AttributeType=S ^
    AttributeName=final_match_score,AttributeType=N ^
  --key-schema ^
    AttributeName=creator_id,KeyType=HASH ^
    AttributeName=campaign_id,KeyType=RANGE ^
  --billing-mode PAY_PER_REQUEST ^
  --global-secondary-indexes ^
    "IndexName=campaign-score-index,KeySchema=[{AttributeName=campaign_id,KeyType=HASH},{AttributeName=final_match_score,KeyType=RANGE}],Projection={ProjectionType=ALL}"

REM Outreach_Records table
aws dynamodb create-table ^
  --table-name Outreach_Records ^
  --attribute-definitions ^
    AttributeName=creator_id,AttributeType=S ^
    AttributeName=campaign_id,AttributeType=S ^
  --key-schema ^
    AttributeName=creator_id,KeyType=HASH ^
    AttributeName=campaign_id,KeyType=RANGE ^
  --billing-mode PAY_PER_REQUEST

REM Brand_Assignments table
aws dynamodb create-table ^
  --table-name Brand_Assignments ^
  --attribute-definitions ^
    AttributeName=assignment_id,AttributeType=S ^
    AttributeName=creator_id,AttributeType=S ^
    AttributeName=brand_id,AttributeType=S ^
    AttributeName=status,AttributeType=S ^
    AttributeName=deadline,AttributeType=S ^
    AttributeName=created_at,AttributeType=S ^
  --key-schema ^
    AttributeName=assignment_id,KeyType=HASH ^
  --billing-mode PAY_PER_REQUEST ^
  --global-secondary-indexes ^
    "IndexName=creator-status-index,KeySchema=[{AttributeName=creator_id,KeyType=HASH},{AttributeName=status,KeyType=RANGE}],Projection={ProjectionType=ALL}" ^
    "IndexName=brand-index,KeySchema=[{AttributeName=brand_id,KeyType=HASH},{AttributeName=created_at,KeyType=RANGE}],Projection={ProjectionType=ALL}" ^
    "IndexName=deadline-index,KeySchema=[{AttributeName=status,KeyType=HASH},{AttributeName=deadline,KeyType=RANGE}],Projection={ProjectionType=ALL}"

REM Content_Ideas table
aws dynamodb create-table ^
  --table-name Content_Ideas ^
  --attribute-definitions ^
    AttributeName=creator_id,AttributeType=S ^
    AttributeName=content_idea_id,AttributeType=S ^
    AttributeName=source_type,AttributeType=S ^
    AttributeName=created_at,AttributeType=S ^
  --key-schema ^
    AttributeName=creator_id,KeyType=HASH ^
    AttributeName=content_idea_id,KeyType=RANGE ^
  --billing-mode PAY_PER_REQUEST ^
  --global-secondary-indexes ^
    "IndexName=source-index,KeySchema=[{AttributeName=source_type,KeyType=HASH},{AttributeName=created_at,KeyType=RANGE}],Projection={ProjectionType=ALL}"

REM Trend_Engine table
aws dynamodb create-table ^
  --table-name Trend_Engine ^
  --attribute-definitions ^
    AttributeName=trend_id,AttributeType=S ^
    AttributeName=category,AttributeType=S ^
    AttributeName=popularity_score,AttributeType=N ^
    AttributeName=lifecycle_stage,AttributeType=S ^
  --key-schema ^
    AttributeName=trend_id,KeyType=HASH ^
  --billing-mode PAY_PER_REQUEST ^
  --global-secondary-indexes ^
    "IndexName=category-popularity-index,KeySchema=[{AttributeName=category,KeyType=HASH},{AttributeName=popularity_score,KeyType=RANGE}],Projection={ProjectionType=ALL}" ^
    "IndexName=lifecycle-index,KeySchema=[{AttributeName=lifecycle_stage,KeyType=HASH},{AttributeName=popularity_score,KeyType=RANGE}],Projection={ProjectionType=ALL}"

echo All DynamoDB tables created successfully
```

#### Step 3: Lambda Functions

```batch
@echo off
REM 3_deploy_lambda_functions.bat

echo Packaging and deploying Lambda functions...

REM Package Lambda functions
cd lambda
pip install -r requirements.txt -t package/
cd package
zip -r ../auth_function.zip .
cd ..
zip -g auth_function.zip auth_handler.py

REM Deploy auth function
aws lambda create-function ^
  --function-name creator-platform-auth ^
  --runtime python3.11 ^
  --role arn:aws:iam::%ACCOUNT_ID%:role/CreatorPlatformLambdaRole ^
  --handler auth_handler.lambda_handler ^
  --zip-file fileb://auth_function.zip ^
  --timeout 30 ^
  --memory-size 512

REM Deploy matching function
aws lambda create-function ^
  --function-name creator-platform-matching ^
  --runtime python3.11 ^
  --role arn:aws:iam::%ACCOUNT_ID%:role/CreatorPlatformLambdaRole ^
  --handler matching_handler.lambda_handler ^
  --zip-file fileb://matching_function.zip ^
  --timeout 30 ^
  --memory-size 1024

REM Deploy content creation function
aws lambda create-function ^
  --function-name creator-platform-content ^
  --runtime python3.11 ^
  --role arn:aws:iam::%ACCOUNT_ID%:role/CreatorPlatformLambdaRole ^
  --handler content_handler.lambda_handler ^
  --zip-file fileb://content_function.zip ^
  --timeout 30 ^
  --memory-size 1024

REM Deploy performance prediction function
aws lambda create-function ^
  --function-name creator-platform-prediction ^
  --runtime python3.11 ^
  --role arn:aws:iam::%ACCOUNT_ID%:role/CreatorPlatformLambdaRole ^
  --handler prediction_handler.lambda_handler ^
  --zip-file fileb://prediction_function.zip ^
  --timeout 300 ^
  --memory-size 2048

REM Deploy assignment function
aws lambda create-function ^
  --function-name creator-platform-assignments ^
  --runtime python3.11 ^
  --role arn:aws:iam::%ACCOUNT_ID%:role/CreatorPlatformLambdaRole ^
  --handler assignment_handler.lambda_handler ^
  --zip-file fileb://assignment_function.zip ^
  --timeout 30 ^
  --memory-size 512

REM Deploy notification function
aws lambda create-function ^
  --function-name creator-platform-notifications ^
  --runtime python3.11 ^
  --role arn:aws:iam::%ACCOUNT_ID%:role/CreatorPlatformLambdaRole ^
  --handler notification_handler.lambda_handler ^
  --zip-file fileb://notification_function.zip ^
  --timeout 30 ^
  --memory-size 512

REM Deploy campaign simulation function
aws lambda create-function ^
  --function-name creator-platform-campaign-sim ^
  --runtime python3.11 ^
  --role arn:aws:iam::%ACCOUNT_ID%:role/CreatorPlatformLambdaRole ^
  --handler campaign_sim_handler.lambda_handler ^
  --zip-file fileb://campaign_sim_function.zip ^
  --timeout 60 ^
  --memory-size 512

echo All Lambda functions deployed successfully
```

#### Step 4: API Gateway

```batch
@echo off
REM 4_setup_api_gateway.bat

echo Creating API Gateway...

REM Create REST API
aws apigateway create-rest-api ^
  --name creator-platform-api ^
  --description "Creator-Brand Matching Platform API" ^
  --endpoint-configuration types=REGIONAL

REM Get API ID
set API_ID=<api-id-from-previous-command>

REM Create resources and methods (simplified - full script would include all endpoints)
REM This would be expanded to include all API endpoints

echo API Gateway created successfully
echo API ID: %API_ID%
```

#### Step 5: Seed Data

```batch
@echo off
REM 8_seed_initial_data.bat

echo Seeding initial platform data...

REM Invoke seed data Lambda function
aws lambda invoke ^
  --function-name creator-platform-seed-data ^
  --payload "{\"action\": \"seed_all\"}" ^
  response.json

echo Seed data generation complete
type response.json
```

### Environment Configuration

```python
# config.py
import os

class Config:
    # AWS Configuration
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    DYNAMODB_ENDPOINT = os.getenv("DYNAMODB_ENDPOINT", None)  # For local testing
    
    # Bedrock Configuration
    BEDROCK_CLAUDE_MODEL = "anthropic.claude-3-haiku-20240307-v1:0"
    BEDROCK_TITAN_EMBED_MODEL = "amazon.titan-embed-text-v1"
    
    # Table Names
    CREATORS_TABLE = "Creators"
    CREATOR_VIDEOS_TABLE = "Creator_Videos"
    CREATOR_CATEGORY_PERFORMANCE_TABLE = "Creator_Category_Performance"
    BRAND_CAMPAIGNS_TABLE = "Brand_Campaigns"
    CAMPAIGN_MATCH_SCORES_TABLE = "Campaign_Match_Scores"
    OUTREACH_RECORDS_TABLE = "Outreach_Records"
    BRAND_ASSIGNMENTS_TABLE = "Brand_Assignments"
    CONTENT_IDEAS_TABLE = "Content_Ideas"
    TREND_ENGINE_TABLE = "Trend_Engine"
    
    # S3 Configuration
    S3_BUCKET = os.getenv("S3_BUCKET", "creator-platform-assets")
    ML_MODELS_PREFIX = "ml-models/"
    VIDEOS_PREFIX = "videos/"
    AUDIO_PREFIX = "audio/"
    
    # API Configuration
    API_TIMEOUT = 30
    MAX_RETRIES = 3
    
    # Business Logic Configuration
    MIN_MATCH_SCORE_THRESHOLD = 0.6
    ASSIGNMENT_MIN_DEADLINE_HOURS = 48
    SYNTHETIC_VIDEO_COUNT_RANGE = (30, 50)
    
    # ML Configuration
    PRE_PRODUCTION_MODEL_VERSION = "latest"
    POST_PRODUCTION_MODEL_VERSION = "latest"
    MODEL_PREDICTION_CONFIDENCE_THRESHOLD = 0.7
```



## Testing Strategy

### Dual Testing Approach

The platform will use both unit testing and property-based testing for comprehensive coverage:

**Unit Tests:**
- Specific examples and edge cases
- Integration points between components
- Error conditions and boundary cases
- AWS service mocking for isolated testing

**Property-Based Tests:**
- Universal properties across all inputs
- Algorithmic correctness validation
- Performance characteristics
- Data correlation verification

**Testing Framework:**
- Unit Tests: pytest
- Property-Based Tests: Hypothesis (Python)
- Mocking: moto (AWS service mocking)
- Coverage Target: 80%+ code coverage

**Property Test Configuration:**
- Minimum 100 iterations per property test
- Each test tagged with feature name and property number
- Tag format: `# Feature: creator-brand-matching-platform, Property N: [property text]`

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property Reflection

After analyzing all acceptance criteria, the following redundancies were identified:
- Properties 1.3 and 23.3 both test synthetic data correlations - combined into Property 1
- Properties 2.1 and 2.2 both relate to synthetic data generation - kept separate as they test different aspects (performance vs correctness)
- Performance properties (5.4, 6.5, 12.5, 15.3, 17.6, 25.5) test similar concepts but for different endpoints - kept separate for specific validation

### Core Algorithm Properties

**Property 1: Synthetic Data Correlation Validity**

*For any* generated synthetic video, the performance outcomes (engagement_rate, retention_rate, views, ctr) should correlate positively with content quality features (hook_score, emotional_intensity, novelty_score, trend_alignment) within expected ranges based on niche multipliers.

**Validates: Requirements 1.3, 2.2, 23.3**

---

**Property 2: Synthetic Data Generation Performance**

*For any* new creator profile, generating 30-50 synthetic videos should complete within 5 seconds.

**Validates: Requirements 2.1**

---

**Property 3: Synthetic Data Volume Constraints**

*For any* new creator profile, the synthetic data generation should produce between 30 and 50 videos (inclusive).

**Validates: Requirements 1.3**

---

**Property 4: Match Score Formula Correctness**

*For any* creator and campaign with computed component scores (embedding_similarity, audience_match, category_strength, engagement_fit), the final_match_score should equal: 0.4 × embedding_similarity + 0.25 × audience_match + 0.2 × category_strength + 0.15 × engagement_fit, adjusted by creator_history_depth_score.

**Validates: Requirements 4.2**

---

**Property 5: Cosine Similarity Correctness**

*For any* two embedding vectors of the same dimension, the cosine similarity should equal the dot product divided by the product of their magnitudes, resulting in a value between -1 and 1.

**Validates: Requirements 4.3**

---

**Property 6: Match Score Threshold Filtering**

*For any* set of campaign matches for a creator, only campaigns with final_match_score >= 0.6 should be included in the returned results.

**Validates: Requirements 4.9**

---

**Property 7: Embedding Version Compatibility**

*For any* two embeddings being compared for similarity, if their embedding_model_version values differ, the system should either skip the comparison or return an error rather than computing an invalid similarity score.

**Validates: Requirements 24.3**

---

**Property 8: Engagement Normalization Correctness**

*For any* creator with engagement_rate E and niche with baseline engagement B, the normalized engagement should equal E / B.

**Validates: Requirements 22.2**

---

**Property 9: Script Similarity Calculation**

*For any* original script text and transcribed speech text, the script_similarity score should be computed using a text similarity metric (e.g., cosine similarity of TF-IDF vectors) and return a value between 0 and 1.

**Validates: Requirements 19.4**

---

### Data Validation Properties

**Property 10: Assignment Deadline Validation**

*For any* assignment creation request, if the deadline is less than 48 hours from the current time, the system should reject the request with a validation error.

**Validates: Requirements 8.6**

---

**Property 11: Required Field Enforcement**

*For any* DynamoDB table and any insert/update operation, if required fields are missing or have incorrect data types, the operation should fail with a validation error.

**Validates: Requirements 26.4**

---

### Performance Properties

**Property 12: Match Explanation Generation Performance**

*For any* creator-campaign pair, generating an AI explanation should complete within 3 seconds.

**Validates: Requirements 5.4**

---

**Property 13: Outreach Email Generation Performance**

*For any* creator-campaign pair, generating an outreach email should complete within 3 seconds.

**Validates: Requirements 6.5**

---

**Property 14: Content Idea Generation Performance**

*For any* content generation request (creator idea, trend, or assignment), generating the complete script and metadata should complete within 10 seconds.

**Validates: Requirements 12.5**

---

**Property 15: Voiceover Generation Performance**

*For any* script text up to 500 words, generating voiceover audio should complete within 15 seconds.

**Validates: Requirements 15.3**

---

**Property 16: Performance Prediction Performance**

*For any* pre-production analysis request, generating predictions with confidence intervals should complete within 5 seconds.

**Validates: Requirements 17.6**

---

**Property 17: API Response Time**

*For any* API endpoint request, the response should be returned within 30 seconds.

**Validates: Requirements 25.5**

---

### Seed Data Properties

**Property 18: Seed Creator Video Count**

*For any* seed creator generated during platform initialization, the number of synthetic videos should be between 40 and 60 (inclusive).

**Validates: Requirements 28.2**

---

**Property 19: Seed Video Performance Distribution**

*For any* seed creator's synthetic videos, approximately 30% should be labeled "low" performance, 50% "medium", and 20% "high", with a tolerance of ±5% for each category.

**Validates: Requirements 28.2**

---

**Property 20: Minimum Training Data Volume**

*For all* seed data generation, the total number of synthetic videos across all seed creators should be at least 4,000.

**Validates: Requirements 28.7**

---

### Caching and Optimization Properties

**Property 21: AI Response Caching**

*For any* creator-campaign pair, if an explanation or outreach email is requested twice, the second request should return the cached result without calling the Bedrock API.

**Validates: Requirements 31.2**

---

### Learning and Adaptation Properties

**Property 22: Trend Popularity Update**

*For any* trend, when creators engage with the trend (generate content using it), the popularity_score should increase proportionally to the engagement level.

**Validates: Requirements 16.4**

---

**Property 23: Brand Preference Learning**

*For any* brand, after recording multiple assignment decisions (accepted/rejected), the brand-specific preference weights should adjust to reflect the pattern of decisions, increasing weights for features present in accepted matches and decreasing weights for features in rejected matches.

**Validates: Requirements 21.5**

---

