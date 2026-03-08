"""
Claude text generation service for match explanations, outreach emails, content scripts, and feedback.

This module provides AI-powered text generation using AWS Bedrock Claude 3 Haiku with:
- Prompt building utilities for different use cases
- Response caching to avoid redundant API calls
- Structured output parsing
- Cost optimization through caching
"""
from typing import Dict, Any, Optional, List
import hashlib
import json
from datetime import datetime, timedelta
from .bedrock_client import get_bedrock_client
from .dynamodb_utils import db_client
from .config import settings
from .logger import get_logger
from .error_handling import ValidationError

logger = get_logger(__name__)


class TextGenerationService:
    """Service for Claude-powered text generation with caching."""
    
    def __init__(self):
        """Initialize text generation service."""
        self.bedrock_client = get_bedrock_client()
        self.dynamodb_client = db_client
        self.cache_table_name = "AI_Response_Cache"
        self.cache_ttl_days = 7  # Cache responses for 7 days
    
    def _generate_cache_key(self, prompt_type: str, context: Dict[str, Any]) -> str:
        """
        Generate cache key from prompt type and context.
        
        Args:
            prompt_type: Type of prompt (match_explanation, outreach_email, etc.)
            context: Context dictionary used to build the prompt
        
        Returns:
            SHA256 hash of the prompt type and context
        """
        # Create deterministic string from context
        context_str = json.dumps(context, sort_keys=True)
        cache_input = f"{prompt_type}:{context_str}"
        
        # Generate hash
        cache_key = hashlib.sha256(cache_input.encode()).hexdigest()
        
        return cache_key
    
    def _get_cached_response(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached response if available and not expired.
        
        Args:
            cache_key: Cache key to lookup
        
        Returns:
            Cached response dictionary or None if not found/expired
        """
        try:
            item = self.dynamodb_client.get_item(
                self.cache_table_name,
                {"cache_key": cache_key}
            )
            
            if item:
                # Check if expired (DynamoDB TTL is eventual, so we check manually too)
                if "expires_at" in item:
                    expires_at = datetime.fromisoformat(item["expires_at"])
                    if datetime.utcnow() > expires_at:
                        logger.info("Cache entry expired", cache_key=cache_key)
                        return None
                
                logger.info("Cache hit", cache_key=cache_key, prompt_type=item.get("prompt_type"))
                return item.get("response_data")
            
            logger.info("Cache miss", cache_key=cache_key)
            return None
            
        except Exception as e:
            logger.warning(
                "Error retrieving cached response",
                cache_key=cache_key,
                error=str(e)
            )
            # Don't fail on cache errors, just proceed without cache
            return None
    
    def _cache_response(
        self,
        cache_key: str,
        prompt_type: str,
        response_data: Dict[str, Any]
    ) -> None:
        """
        Cache response for future use.
        
        Args:
            cache_key: Cache key
            prompt_type: Type of prompt
            response_data: Response data to cache
        """
        try:
            # Calculate expiration
            expires_at = datetime.utcnow() + timedelta(days=self.cache_ttl_days)
            ttl = int(expires_at.timestamp())
            
            item = {
                "cache_key": cache_key,
                "prompt_type": prompt_type,
                "response_data": response_data,
                "created_at": datetime.utcnow().isoformat(),
                "expires_at": expires_at.isoformat(),
                "ttl": ttl
            }
            
            self.dynamodb_client.put_item(self.cache_table_name, item)
            
            logger.info(
                "Response cached",
                cache_key=cache_key,
                prompt_type=prompt_type,
                expires_at=expires_at.isoformat()
            )
            
        except Exception as e:
            logger.warning(
                "Error caching response",
                cache_key=cache_key,
                error=str(e)
            )
            # Don't fail on cache errors
    
    def generate_match_explanation(
        self,
        creator: Dict[str, Any],
        campaign: Dict[str, Any],
        match_components: Dict[str, float]
    ) -> str:
        """
        Generate AI explanation for why a creator matches a campaign.
        
        Args:
            creator: Creator profile dictionary
            campaign: Campaign dictionary
            match_components: Dictionary with match score components:
                - embedding_similarity
                - audience_match
                - category_strength
                - engagement_fit
                - final_score
        
        Returns:
            Explanation text (2-3 sentences)
        
        Raises:
            ExternalServiceError: If Claude API call fails
            ValidationError: If required fields are missing
        
        Example:
            >>> explanation = service.generate_match_explanation(
            ...     creator={"niche_tags": ["tech"], "avg_engagement_rate": 0.08},
            ...     campaign={"campaign_name": "Smartphone Launch", "category": "Tech"},
            ...     match_components={"final_score": 0.85, "audience_match": 0.90}
            ... )
        """
        # Validate inputs
        if not creator or not campaign or not match_components:
            raise ValidationError("Creator, campaign, and match_components are required")
        
        # Build context for caching
        context = {
            "creator_id": creator.get("creator_id"),
            "campaign_id": campaign.get("campaign_id"),
            "match_components": match_components
        }
        
        # Check cache
        cache_key = self._generate_cache_key("match_explanation", context)
        cached_response = self._get_cached_response(cache_key)
        
        if cached_response:
            return cached_response.get("explanation", "")
        
        # Build prompt
        prompt = self._build_match_explanation_prompt(creator, campaign, match_components)
        
        # Call Claude
        logger.info(
            "Generating match explanation",
            creator_id=creator.get("creator_id"),
            campaign_id=campaign.get("campaign_id"),
            final_score=match_components.get("final_score")
        )
        
        explanation = self.bedrock_client.invoke_claude(
            prompt=prompt,
            max_tokens=500,
            temperature=0.7,
            system_prompt="You are an AI matching assistant explaining creator-campaign compatibility."
        )
        
        # Cache response
        response_data = {"explanation": explanation}
        self._cache_response(cache_key, "match_explanation", response_data)
        
        logger.info(
            "Match explanation generated",
            creator_id=creator.get("creator_id"),
            campaign_id=campaign.get("campaign_id"),
            explanation_length=len(explanation)
        )
        
        return explanation

    def _build_match_explanation_prompt(
        self,
        creator: Dict[str, Any],
        campaign: Dict[str, Any],
        components: Dict[str, float]
    ) -> str:
        """Build structured prompt for match explanation."""
        # Extract creator info
        niche_tags = ", ".join(creator.get("niche_tags", []))
        audience_demographics = creator.get("audience_demographics", {})
        audience_countries = ", ".join(audience_demographics.get("countries", []))
        audience_age = ", ".join(audience_demographics.get("age_groups", []))
        avg_engagement = creator.get("avg_engagement_rate", 0) * 100
        follower_count = creator.get("follower_count", 0)
        
        # Extract campaign info
        brand_name = campaign.get("brand_name", "Brand")
        campaign_name = campaign.get("campaign_name", "Campaign")
        category = campaign.get("category", "")
        objective = campaign.get("objective", "")
        target_demographics = campaign.get("target_demographics", {})
        target_countries = ", ".join(target_demographics.get("countries", []))
        target_age = ", ".join(target_demographics.get("age_groups", []))
        
        # Extract match components
        embedding_sim = components.get("embedding_similarity", 0)
        audience_match = components.get("audience_match", 0)
        category_strength = components.get("category_strength", 0)
        engagement_fit = components.get("engagement_fit", 0)
        final_score = components.get("final_score", 0)
        
        prompt = f"""You are an AI matching assistant explaining why a creator matches a brand campaign.

Creator Profile:
- Niche: {niche_tags}
- Audience: {audience_countries} | Age: {audience_age}
- Avg Engagement: {avg_engagement:.1f}%
- Follower Count: {follower_count:,}

Campaign Details:
- Brand: {brand_name}
- Campaign: {campaign_name}
- Category: {category}
- Objective: {objective}
- Target Audience: {target_countries} | Age: {target_age}

Match Score Components:
- Content Similarity: {embedding_sim:.2f}
- Audience Match: {audience_match:.2f}
- Category Strength: {category_strength:.2f}
- Engagement Fit: {engagement_fit:.2f}
- Final Score: {final_score:.2f}

Generate a concise 2-3 sentence explanation highlighting:
1. Why this creator's audience aligns with the campaign
2. The creator's relevant category performance or content expertise
3. Specific strengths that make this a good match

Keep it professional, specific, and actionable. Focus on the strongest match components."""
        
        return prompt
    
    def generate_outreach_email(
        self,
        creator: Dict[str, Any],
        campaign: Dict[str, Any],
        match_explanation: str
    ) -> Dict[str, Any]:
        """
        Generate personalized outreach email from creator to brand.
        
        Args:
            creator: Creator profile dictionary
            campaign: Campaign dictionary
            match_explanation: Previously generated match explanation
        
        Returns:
            Dictionary with:
                - subject: Email subject line
                - body: Email body text
                - collaboration_ideas: List of collaboration ideas
        
        Raises:
            ExternalServiceError: If Claude API call fails
            ValidationError: If required fields are missing
        
        Example:
            >>> email = service.generate_outreach_email(
            ...     creator={"name": "TechReviewer", "niche_tags": ["tech"]},
            ...     campaign={"campaign_name": "Smartphone Launch"},
            ...     match_explanation="Great audience alignment..."
            ... )
            >>> print(email["subject"])
        """
        # Validate inputs
        if not creator or not campaign:
            raise ValidationError("Creator and campaign are required")
        
        # Build context for caching
        context = {
            "creator_id": creator.get("creator_id"),
            "campaign_id": campaign.get("campaign_id"),
            "match_explanation": match_explanation
        }
        
        # Check cache
        cache_key = self._generate_cache_key("outreach_email", context)
        cached_response = self._get_cached_response(cache_key)
        
        if cached_response:
            return cached_response
        
        # Build prompt
        prompt = self._build_outreach_email_prompt(creator, campaign, match_explanation)
        
        # Call Claude
        logger.info(
            "Generating outreach email",
            creator_id=creator.get("creator_id"),
            campaign_id=campaign.get("campaign_id")
        )
        
        response_text = self.bedrock_client.invoke_claude(
            prompt=prompt,
            max_tokens=1000,
            temperature=0.8,
            system_prompt="You are a professional content creator writing outreach emails to brands."
        )
        
        # Parse response
        email_data = self._parse_outreach_email_response(response_text)
        
        # Cache response
        self._cache_response(cache_key, "outreach_email", email_data)
        
        logger.info(
            "Outreach email generated",
            creator_id=creator.get("creator_id"),
            campaign_id=campaign.get("campaign_id"),
            subject_length=len(email_data.get("subject", ""))
        )
        
        return email_data
    
    def _build_outreach_email_prompt(
        self,
        creator: Dict[str, Any],
        campaign: Dict[str, Any],
        explanation: str
    ) -> str:
        """Build structured prompt for outreach email generation."""
        creator_name = creator.get("name", "Creator")
        niche_tags = ", ".join(creator.get("niche_tags", []))
        portfolio_url = creator.get("portfolio_url", "")
        email = creator.get("email", "")
        
        brand_name = campaign.get("brand_name", "Brand")
        campaign_name = campaign.get("campaign_name", "Campaign")
        objective = campaign.get("objective", "")
        brief = campaign.get("brief", "")
        
        prompt = f"""Generate a professional outreach email from a content creator to a brand.

Creator: {creator_name}
Creator Niche: {niche_tags}
Creator Portfolio: {portfolio_url}
Creator Email: {email}

Campaign: {campaign_name}
Brand: {brand_name}
Campaign Objective: {objective}
Campaign Brief: {brief}

Match Context: {explanation}

Generate the email with the following structure:

SUBJECT: [Compelling subject line under 60 characters]

BODY:
[Professional, enthusiastic email body of 150-200 words that:
- Opens with a personalized greeting
- Expresses genuine interest in the campaign
- References the match context naturally
- Highlights relevant creator experience
- Proposes collaboration value
- Includes a clear call-to-action
- Closes professionally with contact info]

COLLABORATION IDEAS:
1. [Specific collaboration idea 1]
2. [Specific collaboration idea 2]
3. [Specific collaboration idea 3]

Tone: Professional but personable, showing genuine interest and enthusiasm.
Include the creator's contact info and portfolio link in the signature.

Format your response exactly as shown above with SUBJECT:, BODY:, and COLLABORATION IDEAS: sections."""
        
        return prompt
    
    def _parse_outreach_email_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse Claude response into structured email data.
        
        Args:
            response_text: Raw response from Claude
        
        Returns:
            Dictionary with subject, body, and collaboration_ideas
        """
        email_data = {
            "subject": "",
            "body": "",
            "collaboration_ideas": []
        }
        
        # Split response into sections
        lines = response_text.strip().split("\n")
        current_section = None
        body_lines = []
        ideas = []
        
        for line in lines:
            line = line.strip()
            
            if line.startswith("SUBJECT:"):
                current_section = "subject"
                email_data["subject"] = line.replace("SUBJECT:", "").strip()
            elif line.startswith("BODY:"):
                current_section = "body"
            elif line.startswith("COLLABORATION IDEAS:"):
                current_section = "ideas"
            elif current_section == "body" and line:
                body_lines.append(line)
            elif current_section == "ideas" and line:
                # Remove numbering and extract idea
                idea = line.lstrip("0123456789.-) ").strip()
                if idea:
                    ideas.append(idea)
        
        # Join body lines
        email_data["body"] = "\n\n".join(body_lines)
        email_data["collaboration_ideas"] = ideas
        
        # Fallback if parsing failed
        if not email_data["subject"] or not email_data["body"]:
            logger.warning("Failed to parse email response, using raw text")
            email_data["body"] = response_text
            email_data["subject"] = "Partnership Opportunity"
        
        return email_data

    def generate_content_script(
        self,
        creator: Dict[str, Any],
        source_type: str,
        source_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate video content script from creator idea, trend, or assignment.
        
        Args:
            creator: Creator profile dictionary
            source_type: Type of source ("creator_idea", "trend", "assignment")
            source_data: Source-specific data:
                - For "creator_idea": {"idea_text": str}
                - For "trend": {"trend_name": str, "description": str, "popularity_score": float}
                - For "assignment": {"brief": str, "deliverables": list, "brand_guidelines": str}
        
        Returns:
            Dictionary with:
                - script: Complete script text
                - hook: Opening hook (3-5 seconds)
                - scene_breakdown: List of scene descriptions
                - voiceover_text: Complete narration text
                - visual_plan: Visual shot descriptions
                - audio_plan: Music and sound effects plan
                - thumbnail_ideas: List of thumbnail concepts
                - stock_footage_keywords: List of keywords for stock footage
        
        Raises:
            ExternalServiceError: If Claude API call fails
            ValidationError: If required fields are missing or invalid source_type
        
        Example:
            >>> script = service.generate_content_script(
            ...     creator={"niche_tags": ["tech"], "content_style": "educational"},
            ...     source_type="creator_idea",
            ...     source_data={"idea_text": "Review of new smartphone camera features"}
            ... )
        """
        # Validate inputs
        if source_type not in ["creator_idea", "trend", "assignment"]:
            raise ValidationError(f"Invalid source_type: {source_type}")
        
        if not creator or not source_data:
            raise ValidationError("Creator and source_data are required")
        
        # Build context for caching
        context = {
            "creator_id": creator.get("creator_id"),
            "source_type": source_type,
            "source_data": source_data
        }
        
        # Check cache
        cache_key = self._generate_cache_key("content_script", context)
        cached_response = self._get_cached_response(cache_key)
        
        if cached_response:
            return cached_response
        
        # Build prompt based on source type
        prompt = self._build_content_script_prompt(creator, source_type, source_data)
        
        # Call Claude with higher token limit for script generation
        logger.info(
            "Generating content script",
            creator_id=creator.get("creator_id"),
            source_type=source_type
        )
        
        response_text = self.bedrock_client.invoke_claude(
            prompt=prompt,
            max_tokens=3000,
            temperature=0.8,
            system_prompt="You are an expert content creator and scriptwriter."
        )
        
        # Parse response
        script_data = self._parse_content_script_response(response_text)
        
        # Cache response
        self._cache_response(cache_key, "content_script", script_data)
        
        logger.info(
            "Content script generated",
            creator_id=creator.get("creator_id"),
            source_type=source_type,
            script_length=len(script_data.get("script", ""))
        )
        
        return script_data
    
    def _build_content_script_prompt(
        self,
        creator: Dict[str, Any],
        source_type: str,
        source_data: Dict[str, Any]
    ) -> str:
        """Build structured prompt for content script generation."""
        # Extract creator info
        niche_tags = ", ".join(creator.get("niche_tags", []))
        content_style = creator.get("content_style", "educational")
        audience_demographics = creator.get("audience_demographics", {})
        audience_age = ", ".join(audience_demographics.get("age_groups", ["18-34"]))
        
        base_prompt = f"""Generate a complete video script for a content creator.

Creator Profile:
- Niche: {niche_tags}
- Content Style: {content_style}
- Audience Age: {audience_age}

"""
        
        if source_type == "creator_idea":
            idea_text = source_data.get("idea_text", "")
            base_prompt += f"""Creator's Idea: {idea_text}

Generate a script that brings this idea to life with the creator's authentic voice.
"""
        
        elif source_type == "trend":
            trend_name = source_data.get("trend_name", "")
            description = source_data.get("description", "")
            popularity = source_data.get("popularity_score", 0)
            base_prompt += f"""Trending Topic: {trend_name}
Trend Description: {description}
Popularity Score: {popularity}/100

Generate a script that:
- Capitalizes on the trend's viral potential
- Includes trend-specific hooks and references
- Provides a unique angle on the trend
- Maintains the creator's authentic voice
"""
        
        elif source_type == "assignment":
            brief = source_data.get("brief", "")
            deliverables = source_data.get("deliverables", [])
            brand_guidelines = source_data.get("brand_guidelines", "")
            brand_name = source_data.get("brand_name", "Brand")
            campaign_name = source_data.get("campaign_name", "Campaign")
            
            deliverables_text = "\n".join([f"- {d}" for d in deliverables]) if deliverables else "N/A"
            
            base_prompt += f"""Brand Assignment:
- Brand: {brand_name}
- Campaign: {campaign_name}
- Brief: {brief}
- Deliverables:
{deliverables_text}
- Brand Guidelines: {brand_guidelines}

Generate a script that:
- Addresses all deliverables in the brief
- Incorporates required brand messaging naturally
- Maintains creator authenticity
- Meets brand compliance requirements
"""
        
        base_prompt += """
Generate the script with the following structure:

HOOK: [Attention-grabbing opening for first 3-5 seconds]

INTRODUCTION: [15-20 second introduction]

MAIN CONTENT:
Scene 1: [Description and dialogue]
Scene 2: [Description and dialogue]
Scene 3: [Description and dialogue]
[Continue as needed]

CALL-TO-ACTION: [Final 10 seconds with clear CTA]

VOICEOVER TEXT:
[Complete narration text, word-for-word]

VISUAL PLAN:
[Shot-by-shot visual descriptions including camera angles, b-roll, graphics]

AUDIO PLAN:
[Music style, sound effects, audio transitions]

THUMBNAIL IDEAS:
1. [Thumbnail concept 1]
2. [Thumbnail concept 2]
3. [Thumbnail concept 3]

STOCK FOOTAGE KEYWORDS:
[Comma-separated keywords for finding stock footage]

Format your response exactly as shown above with clear section headers."""
        
        return base_prompt
    
    def _parse_content_script_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse Claude response into structured script data.
        
        Args:
            response_text: Raw response from Claude
        
        Returns:
            Dictionary with all script components
        """
        script_data = {
            "script": response_text,  # Store full response
            "hook": "",
            "scene_breakdown": [],
            "voiceover_text": "",
            "visual_plan": "",
            "audio_plan": "",
            "thumbnail_ideas": [],
            "stock_footage_keywords": []
        }
        
        # Split response into sections
        lines = response_text.split("\n")
        current_section = None
        section_content = []
        
        for line in lines:
            line_stripped = line.strip()
            
            # Detect section headers
            if line_stripped.startswith("HOOK:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "hook"
                section_content = [line_stripped.replace("HOOK:", "").strip()]
            elif line_stripped.startswith("INTRODUCTION:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "introduction"
                section_content = [line_stripped.replace("INTRODUCTION:", "").strip()]
            elif line_stripped.startswith("MAIN CONTENT:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "main_content"
                section_content = []
            elif line_stripped.startswith("CALL-TO-ACTION:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "cta"
                section_content = [line_stripped.replace("CALL-TO-ACTION:", "").strip()]
            elif line_stripped.startswith("VOICEOVER TEXT:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "voiceover"
                section_content = []
            elif line_stripped.startswith("VISUAL PLAN:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "visual"
                section_content = []
            elif line_stripped.startswith("AUDIO PLAN:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "audio"
                section_content = []
            elif line_stripped.startswith("THUMBNAIL IDEAS:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "thumbnails"
                section_content = []
            elif line_stripped.startswith("STOCK FOOTAGE KEYWORDS:"):
                if current_section:
                    self._store_section_content(script_data, current_section, section_content)
                current_section = "keywords"
                section_content = []
            elif current_section and line_stripped:
                section_content.append(line_stripped)
        
        # Store last section
        if current_section:
            self._store_section_content(script_data, current_section, section_content)
        
        return script_data
    
    def _store_section_content(
        self,
        script_data: Dict[str, Any],
        section: str,
        content: List[str]
    ) -> None:
        """Store parsed section content in script_data."""
        if section == "hook":
            script_data["hook"] = " ".join(content)
        elif section == "main_content":
            # Extract scenes
            scenes = []
            for line in content:
                if line.startswith("Scene"):
                    scenes.append(line)
            script_data["scene_breakdown"] = scenes
        elif section == "voiceover":
            script_data["voiceover_text"] = "\n".join(content)
        elif section == "visual":
            script_data["visual_plan"] = "\n".join(content)
        elif section == "audio":
            script_data["audio_plan"] = "\n".join(content)
        elif section == "thumbnails":
            # Extract numbered items
            ideas = []
            for line in content:
                idea = line.lstrip("0123456789.-) ").strip()
                if idea:
                    ideas.append(idea)
            script_data["thumbnail_ideas"] = ideas
        elif section == "keywords":
            # Parse comma-separated keywords
            keywords_text = " ".join(content)
            keywords = [k.strip() for k in keywords_text.split(",") if k.strip()]
            script_data["stock_footage_keywords"] = keywords

    def generate_creative_feedback(
        self,
        script: str,
        script_features: Dict[str, float],
        predictions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate AI creative director feedback on script quality.
        
        Args:
            script: Complete script text
            script_features: Dictionary with extracted features:
                - hook_score: 0.0 to 1.0
                - emotional_intensity: 0.0 to 1.0
                - novelty_score: 0.0 to 1.0
                - pacing_score: 0.0 to 1.0
                - cta_strength: 0.0 to 1.0
            predictions: Dictionary with performance predictions:
                - predicted_views: int
                - predicted_engagement: float
                - predicted_retention: float
        
        Returns:
            Dictionary with:
                - weaknesses: List of identified weaknesses
                - suggestions: List of actionable suggestions
                - priority_improvements: List of high-impact improvements
        
        Raises:
            ExternalServiceError: If Claude API call fails
            ValidationError: If required fields are missing
        
        Example:
            >>> feedback = service.generate_creative_feedback(
            ...     script="...",
            ...     script_features={"hook_score": 0.6, "pacing_score": 0.7},
            ...     predictions={"predicted_views": 50000, "predicted_engagement": 0.05}
            ... )
        """
        # Validate inputs
        if not script or not script_features or not predictions:
            raise ValidationError("Script, script_features, and predictions are required")
        
        # Build context for caching
        context = {
            "script_hash": hashlib.sha256(script.encode()).hexdigest()[:16],
            "script_features": script_features,
            "predictions": predictions
        }
        
        # Check cache
        cache_key = self._generate_cache_key("creative_feedback", context)
        cached_response = self._get_cached_response(cache_key)
        
        if cached_response:
            return cached_response
        
        # Build prompt
        prompt = self._build_creative_feedback_prompt(script, script_features, predictions)
        
        # Call Claude
        logger.info(
            "Generating creative feedback",
            hook_score=script_features.get("hook_score"),
            predicted_views=predictions.get("predicted_views")
        )
        
        response_text = self.bedrock_client.invoke_claude(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.7,
            system_prompt="You are an expert AI Creative Director providing strategic feedback on video scripts."
        )
        
        # Parse response
        feedback_data = self._parse_creative_feedback_response(response_text)
        
        # Cache response
        self._cache_response(cache_key, "creative_feedback", feedback_data)
        
        logger.info(
            "Creative feedback generated",
            weaknesses_count=len(feedback_data.get("weaknesses", [])),
            suggestions_count=len(feedback_data.get("suggestions", []))
        )
        
        return feedback_data
    
    def _build_creative_feedback_prompt(
        self,
        script: str,
        features: Dict[str, float],
        predictions: Dict[str, Any]
    ) -> str:
        """Build structured prompt for creative feedback generation."""
        # Truncate script if too long
        script_preview = script[:1000] + "..." if len(script) > 1000 else script
        
        hook_score = features.get("hook_score", 0)
        emotional_intensity = features.get("emotional_intensity", 0)
        novelty_score = features.get("novelty_score", 0)
        pacing_score = features.get("pacing_score", 0)
        cta_strength = features.get("cta_strength", 0)
        
        predicted_views = predictions.get("predicted_views", 0)
        predicted_engagement = predictions.get("predicted_engagement", 0) * 100
        predicted_retention = predictions.get("predicted_retention", 0) * 100
        
        prompt = f"""You are an AI Creative Director reviewing a video script for performance optimization.

Script Preview:
{script_preview}

Script Analysis Scores (0.0 to 1.0):
- Hook Score: {hook_score:.2f}
- Emotional Intensity: {emotional_intensity:.2f}
- Novelty Score: {novelty_score:.2f}
- Pacing Score: {pacing_score:.2f}
- CTA Strength: {cta_strength:.2f}

Predicted Performance:
- Views: {predicted_views:,}
- Engagement Rate: {predicted_engagement:.1f}%
- Retention Rate: {predicted_retention:.1f}%

Provide strategic feedback to improve the script's performance potential:

WEAKNESSES:
[Identify 2-3 specific weaknesses in:
- Hook strength and attention-grabbing
- Pacing and content flow
- Emotional arc and engagement
- Call-to-action clarity and strength
Be specific and reference actual script elements]

SUGGESTIONS:
[Provide 3-5 actionable suggestions for improvement:
- Specific changes to script sections
- Techniques to enhance engagement
- Ways to strengthen weak areas
Be concrete and implementable]

PRIORITY IMPROVEMENTS:
[List 2-3 high-impact changes that would most improve predicted performance:
- Focus on changes with biggest ROI
- Prioritize by impact on views, engagement, and retention
- Be specific about what to change and why]

Format your response exactly as shown above with WEAKNESSES:, SUGGESTIONS:, and PRIORITY IMPROVEMENTS: sections."""
        
        return prompt
    
    def _parse_creative_feedback_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse Claude response into structured feedback data.
        
        Args:
            response_text: Raw response from Claude
        
        Returns:
            Dictionary with weaknesses, suggestions, and priority_improvements
        """
        feedback_data = {
            "weaknesses": [],
            "suggestions": [],
            "priority_improvements": []
        }
        
        # Split response into sections
        lines = response_text.split("\n")
        current_section = None
        
        for line in lines:
            line_stripped = line.strip()
            
            if line_stripped.startswith("WEAKNESSES:"):
                current_section = "weaknesses"
            elif line_stripped.startswith("SUGGESTIONS:"):
                current_section = "suggestions"
            elif line_stripped.startswith("PRIORITY IMPROVEMENTS:"):
                current_section = "priority_improvements"
            elif current_section and line_stripped:
                # Remove bullet points and numbering
                item = line_stripped.lstrip("•-*0123456789.) ").strip()
                if item and len(item) > 10:  # Filter out section headers
                    feedback_data[current_section].append(item)
        
        return feedback_data
    
    def generate_brand_creator_analysis(
        self,
        creator: Dict[str, Any],
        campaign: Dict[str, Any],
        match_score: float
    ) -> Dict[str, Any]:
        """
        Generate brand-side analysis of creator fit and ROI estimation.
        
        Args:
            creator: Creator profile dictionary
            campaign: Campaign dictionary
            match_score: Final match score (0.0 to 1.0)
        
        Returns:
            Dictionary with:
                - analysis: Text analysis of creator fit
                - strengths: List of creator strengths
                - risks: List of potential risks
                - estimated_roi: Dictionary with ROI metrics
        
        Raises:
            ExternalServiceError: If Claude API call fails
            ValidationError: If required fields are missing
        
        Example:
            >>> analysis = service.generate_brand_creator_analysis(
            ...     creator={"name": "TechReviewer", "avg_engagement_rate": 0.08},
            ...     campaign={"campaign_name": "Product Launch", "budget_tier": "medium"},
            ...     match_score=0.85
            ... )
        """
        # Validate inputs
        if not creator or not campaign:
            raise ValidationError("Creator and campaign are required")
        
        # Build context for caching
        context = {
            "creator_id": creator.get("creator_id"),
            "campaign_id": campaign.get("campaign_id"),
            "match_score": match_score
        }
        
        # Check cache
        cache_key = self._generate_cache_key("brand_analysis", context)
        cached_response = self._get_cached_response(cache_key)
        
        if cached_response:
            return cached_response
        
        # Build prompt
        prompt = self._build_brand_analysis_prompt(creator, campaign, match_score)
        
        # Call Claude
        logger.info(
            "Generating brand creator analysis",
            creator_id=creator.get("creator_id"),
            campaign_id=campaign.get("campaign_id"),
            match_score=match_score
        )
        
        response_text = self.bedrock_client.invoke_claude(
            prompt=prompt,
            max_tokens=1200,
            temperature=0.7,
            system_prompt="You are a brand marketing analyst evaluating creator partnerships."
        )
        
        # Parse response
        analysis_data = self._parse_brand_analysis_response(response_text)
        
        # Calculate ROI estimate
        analysis_data["estimated_roi"] = self._estimate_roi(creator, campaign)
        
        # Cache response
        self._cache_response(cache_key, "brand_analysis", analysis_data)
        
        logger.info(
            "Brand creator analysis generated",
            creator_id=creator.get("creator_id"),
            campaign_id=campaign.get("campaign_id")
        )
        
        return analysis_data
    
    def _build_brand_analysis_prompt(
        self,
        creator: Dict[str, Any],
        campaign: Dict[str, Any],
        match_score: float
    ) -> str:
        """Build structured prompt for brand creator analysis."""
        creator_name = creator.get("name", "Creator")
        niche_tags = ", ".join(creator.get("niche_tags", []))
        follower_count = creator.get("follower_count", 0)
        avg_engagement = creator.get("avg_engagement_rate", 0) * 100
        audience_demographics = creator.get("audience_demographics", {})
        
        campaign_name = campaign.get("campaign_name", "Campaign")
        brand_name = campaign.get("brand_name", "Brand")
        objective = campaign.get("objective", "")
        budget_tier = campaign.get("budget_tier", "medium")
        
        prompt = f"""You are a brand marketing analyst evaluating a creator partnership opportunity.

Creator Profile:
- Name: {creator_name}
- Niche: {niche_tags}
- Followers: {follower_count:,}
- Avg Engagement: {avg_engagement:.1f}%
- Audience: {audience_demographics}

Campaign:
- Brand: {brand_name}
- Campaign: {campaign_name}
- Objective: {objective}
- Budget Tier: {budget_tier}

Match Score: {match_score:.2f}/1.0

Provide a comprehensive analysis for the brand:

ANALYSIS:
[2-3 paragraphs covering:
- Overall creator fit for this campaign
- Audience alignment and reach potential
- Content quality indicators
- Engagement trends and reliability]

STRENGTHS:
[List 3-4 key strengths:
- Specific advantages this creator brings
- Unique value propositions
- Performance indicators]

RISKS:
[List 2-3 potential risks or considerations:
- Areas of concern
- Mitigation strategies
- Factors to monitor]

Format your response exactly as shown above with ANALYSIS:, STRENGTHS:, and RISKS: sections."""
        
        return prompt
    
    def _parse_brand_analysis_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Claude response into structured analysis data."""
        analysis_data = {
            "analysis": "",
            "strengths": [],
            "risks": []
        }
        
        lines = response_text.split("\n")
        current_section = None
        analysis_lines = []
        
        for line in lines:
            line_stripped = line.strip()
            
            if line_stripped.startswith("ANALYSIS:"):
                current_section = "analysis"
            elif line_stripped.startswith("STRENGTHS:"):
                if current_section == "analysis":
                    analysis_data["analysis"] = "\n".join(analysis_lines)
                current_section = "strengths"
            elif line_stripped.startswith("RISKS:"):
                current_section = "risks"
            elif current_section == "analysis" and line_stripped:
                analysis_lines.append(line_stripped)
            elif current_section in ["strengths", "risks"] and line_stripped:
                item = line_stripped.lstrip("•-*0123456789.) ").strip()
                if item and len(item) > 10:
                    analysis_data[current_section].append(item)
        
        # Store analysis if not already stored
        if not analysis_data["analysis"] and analysis_lines:
            analysis_data["analysis"] = "\n".join(analysis_lines)
        
        return analysis_data
    
    def _estimate_roi(
        self,
        creator: Dict[str, Any],
        campaign: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Estimate campaign ROI based on creator metrics.
        
        Args:
            creator: Creator profile
            campaign: Campaign details
        
        Returns:
            Dictionary with ROI estimates
        """
        follower_count = creator.get("follower_count", 0)
        engagement_rate = creator.get("avg_engagement_rate", 0)
        
        # Budget estimates by tier
        budget_ranges = {
            "low": (500, 2000),
            "medium": (2000, 10000),
            "high": (10000, 50000)
        }
        
        budget_tier = campaign.get("budget_tier", "medium")
        min_budget, max_budget = budget_ranges.get(budget_tier, (2000, 10000))
        avg_budget = (min_budget + max_budget) / 2
        
        # Estimate reach and engagement
        expected_reach = int(follower_count * engagement_rate)
        expected_views = int(expected_reach * 1.5)  # Viral coefficient
        expected_engagements = int(expected_views * engagement_rate)
        
        # Calculate cost metrics
        cost_per_view = avg_budget / expected_views if expected_views > 0 else 0
        cost_per_engagement = avg_budget / expected_engagements if expected_engagements > 0 else 0
        
        # Estimate conversions based on objective
        objective = campaign.get("objective", "awareness")
        if objective == "conversion":
            conversion_rate = 0.02  # 2% conversion rate
            expected_conversions = int(expected_views * conversion_rate)
        elif objective == "engagement":
            expected_conversions = expected_engagements
        else:  # awareness
            expected_conversions = expected_views
        
        cost_per_conversion = avg_budget / expected_conversions if expected_conversions > 0 else 0
        
        return {
            "estimated_budget": avg_budget,
            "expected_reach": expected_reach,
            "expected_views": expected_views,
            "expected_engagements": expected_engagements,
            "expected_conversions": expected_conversions,
            "cost_per_view": round(cost_per_view, 3),
            "cost_per_engagement": round(cost_per_engagement, 2),
            "cost_per_conversion": round(cost_per_conversion, 2)
        }


# Global service instance
_text_generation_service: Optional[TextGenerationService] = None


def get_text_generation_service() -> TextGenerationService:
    """
    Get global TextGenerationService instance (singleton pattern).
    
    Returns:
        TextGenerationService instance
    """
    global _text_generation_service
    if _text_generation_service is None:
        _text_generation_service = TextGenerationService()
    return _text_generation_service
