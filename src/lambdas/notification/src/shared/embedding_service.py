"""
Embedding generation service for creator profiles, campaigns, and trends.

This module provides functions to generate semantic embeddings using AWS Bedrock Titan Embeddings.
All embeddings are 1536-dimensional vectors that enable semantic similarity matching.
"""
from typing import Dict, Any, List
from .bedrock_client import get_bedrock_client
from .config import settings
from .logger import get_logger

logger = get_logger(__name__)


def generate_profile_embedding(profile: Dict[str, Any]) -> List[float]:
    """
    Generate embedding vector for creator profile using Titan Embeddings.
    
    Combines niche_tags, bio, and content_style into a text representation
    that captures the creator's content focus and style.
    
    Args:
        profile: Creator profile dictionary containing:
            - niche_tags: List of niche/category tags
            - bio: Creator biography text
            - content_style: Content style descriptor
            - audience_demographics: Optional audience info
    
    Returns:
        1536-dimensional embedding vector
    
    Raises:
        ExternalServiceError: If Bedrock API call fails
    
    Example:
        >>> profile = {
        ...     "niche_tags": ["tech", "smartphones", "reviews"],
        ...     "bio": "Tech reviewer focusing on smartphones and gadgets",
        ...     "content_style": "educational"
        ... }
        >>> embedding = generate_profile_embedding(profile)
        >>> len(embedding)
        1536
    """
    # Build text representation of profile
    text_parts = []
    
    # Add niche tags
    if "niche_tags" in profile and profile["niche_tags"]:
        niche_text = ", ".join(profile["niche_tags"])
        text_parts.append(f"Niche: {niche_text}")
    
    # Add bio
    if "bio" in profile and profile["bio"]:
        text_parts.append(f"Bio: {profile['bio']}")
    
    # Add content style
    if "content_style" in profile and profile["content_style"]:
        text_parts.append(f"Content Style: {profile['content_style']}")
    
    # Add audience demographics if available
    if "audience_demographics" in profile:
        demographics = profile["audience_demographics"]
        
        if "interests" in demographics and demographics["interests"]:
            interests_text = ", ".join(demographics["interests"])
            text_parts.append(f"Audience Interests: {interests_text}")
        
        if "countries" in demographics and demographics["countries"]:
            countries_text = ", ".join(demographics["countries"])
            text_parts.append(f"Audience Countries: {countries_text}")
    
    # Combine all parts
    profile_text = ". ".join(text_parts)
    
    logger.info(
        "Generating profile embedding",
        text_length=len(profile_text),
        has_niche=bool(profile.get("niche_tags")),
        has_bio=bool(profile.get("bio"))
    )
    
    # Generate embedding using Bedrock
    bedrock_client = get_bedrock_client()
    embedding = bedrock_client.generate_embeddings(profile_text)
    
    logger.info(
        "Profile embedding generated",
        embedding_dimensions=len(embedding),
        model_version=settings.titan_embeddings_model_id
    )
    
    return embedding


def generate_campaign_embedding(campaign: Dict[str, Any]) -> List[float]:
    """
    Generate embedding vector for brand campaign using Titan Embeddings.
    
    Combines campaign name, category, objective, brief, and target demographics
    into a text representation that captures the campaign's focus and requirements.
    
    Args:
        campaign: Campaign dictionary containing:
            - campaign_name: Name of the campaign
            - category: Campaign category (Tech, Fitness, Finance, Fashion)
            - objective: Campaign objective (awareness, conversion, engagement)
            - brief: Campaign brief text
            - target_demographics: Target audience info
            - deliverables: Optional deliverables list
    
    Returns:
        1536-dimensional embedding vector
    
    Raises:
        ExternalServiceError: If Bedrock API call fails
    
    Example:
        >>> campaign = {
        ...     "campaign_name": "Smartphone Launch Campaign",
        ...     "category": "Tech",
        ...     "objective": "awareness",
        ...     "brief": "Launch new flagship smartphone with focus on camera features"
        ... }
        >>> embedding = generate_campaign_embedding(campaign)
        >>> len(embedding)
        1536
    """
    # Build text representation of campaign
    text_parts = []
    
    # Add campaign name
    if "campaign_name" in campaign and campaign["campaign_name"]:
        text_parts.append(f"Campaign: {campaign['campaign_name']}")
    
    # Add brand name if available
    if "brand_name" in campaign and campaign["brand_name"]:
        text_parts.append(f"Brand: {campaign['brand_name']}")
    
    # Add category
    if "category" in campaign and campaign["category"]:
        text_parts.append(f"Category: {campaign['category']}")
    
    # Add objective
    if "objective" in campaign and campaign["objective"]:
        text_parts.append(f"Objective: {campaign['objective']}")
    
    # Add brief
    if "brief" in campaign and campaign["brief"]:
        text_parts.append(f"Brief: {campaign['brief']}")
    
    # Add deliverables if available
    if "deliverables" in campaign and campaign["deliverables"]:
        if isinstance(campaign["deliverables"], list):
            deliverables_text = ", ".join(campaign["deliverables"])
        else:
            deliverables_text = str(campaign["deliverables"])
        text_parts.append(f"Deliverables: {deliverables_text}")
    
    # Add target demographics if available
    if "target_demographics" in campaign:
        demographics = campaign["target_demographics"]
        
        if "countries" in demographics and demographics["countries"]:
            countries_text = ", ".join(demographics["countries"])
            text_parts.append(f"Target Countries: {countries_text}")
        
        if "age_groups" in demographics and demographics["age_groups"]:
            age_text = ", ".join(demographics["age_groups"])
            text_parts.append(f"Target Age Groups: {age_text}")
        
        if "interests" in demographics and demographics["interests"]:
            interests_text = ", ".join(demographics["interests"])
            text_parts.append(f"Target Interests: {interests_text}")
    
    # Combine all parts
    campaign_text = ". ".join(text_parts)
    
    logger.info(
        "Generating campaign embedding",
        text_length=len(campaign_text),
        category=campaign.get("category"),
        has_brief=bool(campaign.get("brief"))
    )
    
    # Generate embedding using Bedrock
    bedrock_client = get_bedrock_client()
    embedding = bedrock_client.generate_embeddings(campaign_text)
    
    logger.info(
        "Campaign embedding generated",
        embedding_dimensions=len(embedding),
        model_version=settings.titan_embeddings_model_id
    )
    
    return embedding


def generate_trend_embedding(trend: Dict[str, Any]) -> List[float]:
    """
    Generate embedding vector for trending topic using Titan Embeddings.
    
    Combines trend name, category, description, and target demographics
    into a text representation that captures the trend's theme and audience.
    
    Args:
        trend: Trend dictionary containing:
            - trend_name: Name of the trend
            - category: Trend category (Tech, Fitness, Finance, Fashion)
            - description: Trend description text
            - target_demographics: Optional target audience info
    
    Returns:
        1536-dimensional embedding vector
    
    Raises:
        ExternalServiceError: If Bedrock API call fails
    
    Example:
        >>> trend = {
        ...     "trend_name": "AI Tools for Productivity",
        ...     "category": "Tech",
        ...     "description": "Latest AI-powered productivity tools and workflows"
        ... }
        >>> embedding = generate_trend_embedding(trend)
        >>> len(embedding)
        1536
    """
    # Build text representation of trend
    text_parts = []
    
    # Add trend name
    if "trend_name" in trend and trend["trend_name"]:
        text_parts.append(f"Trend: {trend['trend_name']}")
    
    # Add category
    if "category" in trend and trend["category"]:
        text_parts.append(f"Category: {trend['category']}")
    
    # Add description
    if "description" in trend and trend["description"]:
        text_parts.append(f"Description: {trend['description']}")
    
    # Add target demographics if available
    if "target_demographics" in trend:
        demographics = trend["target_demographics"]
        
        if "countries" in demographics and demographics["countries"]:
            countries_text = ", ".join(demographics["countries"])
            text_parts.append(f"Target Countries: {countries_text}")
        
        if "age_groups" in demographics and demographics["age_groups"]:
            age_text = ", ".join(demographics["age_groups"])
            text_parts.append(f"Target Age Groups: {age_text}")
        
        if "interests" in demographics and demographics["interests"]:
            interests_text = ", ".join(demographics["interests"])
            text_parts.append(f"Target Interests: {interests_text}")
    
    # Combine all parts
    trend_text = ". ".join(text_parts)
    
    logger.info(
        "Generating trend embedding",
        text_length=len(trend_text),
        category=trend.get("category"),
        has_description=bool(trend.get("description"))
    )
    
    # Generate embedding using Bedrock
    bedrock_client = get_bedrock_client()
    embedding = bedrock_client.generate_embeddings(trend_text)
    
    logger.info(
        "Trend embedding generated",
        embedding_dimensions=len(embedding),
        model_version=settings.titan_embeddings_model_id
    )
    
    return embedding


def get_embedding_model_version() -> str:
    """
    Get the current embedding model version identifier.
    
    This version string should be stored alongside all generated embeddings
    to ensure compatibility when computing similarity scores.
    
    Returns:
        Embedding model version string (e.g., "titan-embed-v1")
    """
    # Extract version from model ID
    # Format: amazon.titan-embed-text-v1 -> titan-embed-v1
    model_id = settings.titan_embeddings_model_id
    
    if "titan-embed" in model_id:
        # Extract the version part
        if "v1" in model_id:
            return "titan-embed-v1"
        elif "v2" in model_id:
            return "titan-embed-v2"
    
    # Default fallback
    return "titan-embed-v1"
