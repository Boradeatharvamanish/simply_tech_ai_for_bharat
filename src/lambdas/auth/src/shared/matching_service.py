"""
Matching Service Module

Provides core algorithms for computing match scores between creators and campaigns.
Includes cosine similarity calculation for embedding vectors.
"""

import math
from typing import List


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Compute cosine similarity between two embedding vectors.
    
    Cosine similarity measures the cosine of the angle between two vectors,
    resulting in a value between -1 and 1 (or 0 and 1 for embeddings).
    
    Formula: cos(θ) = (A · B) / (||A|| × ||B||)
    where:
    - A · B is the dot product of vectors A and B
    - ||A|| and ||B|| are the magnitudes (norms) of the vectors
    
    Args:
        vec1: First embedding vector (list of floats)
        vec2: Second embedding vector (list of floats)
        
    Returns:
        float: Cosine similarity score between 0 and 1
        
    Raises:
        ValueError: If vectors have different dimensions
        ValueError: If either vector is a zero vector (magnitude = 0)
        ValueError: If vectors are empty
        
    Examples:
        >>> cosine_similarity([1.0, 0.0, 0.0], [1.0, 0.0, 0.0])
        1.0
        >>> cosine_similarity([1.0, 0.0], [0.0, 1.0])
        0.0
    """
    # Edge case: empty vectors
    if not vec1 or not vec2:
        raise ValueError("Vectors cannot be empty")
    
    # Edge case: different dimensions
    if len(vec1) != len(vec2):
        raise ValueError(
            f"Vectors must have the same dimension. "
            f"Got vec1: {len(vec1)}, vec2: {len(vec2)}"
        )
    
    # Calculate dot product
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    
    # Calculate magnitudes (norms)
    norm1 = math.sqrt(sum(a * a for a in vec1))
    norm2 = math.sqrt(sum(b * b for b in vec2))
    
    # Edge case: zero vectors (magnitude = 0)
    if norm1 == 0.0 or norm2 == 0.0:
        raise ValueError(
            "Cannot compute cosine similarity for zero vectors. "
            f"Magnitudes: vec1={norm1}, vec2={norm2}"
        )
    
    # Compute cosine similarity
    similarity = dot_product / (norm1 * norm2)
    
    return similarity


def compute_audience_overlap(creator_demo: dict, campaign_demo: dict) -> float:
    """
    Compute audience demographic overlap between creator and campaign.
    
    Calculates a weighted score based on four demographic components:
    - Country overlap: 40% weight (Jaccard similarity)
    - Age group overlap: 30% weight (Jaccard similarity)
    - Gender match: 20% weight (distribution alignment)
    - Interest overlap: 10% weight (Jaccard similarity)
    
    Args:
        creator_demo: Creator audience demographics dict containing:
            - countries: list of country codes (e.g., ["US", "UK", "CA"])
            - age_groups: list of age ranges (e.g., ["18-24", "25-34"])
            - gender_distribution: dict mapping gender to percentage (e.g., {"male": 0.6, "female": 0.4})
            - interests: list of interest tags (optional)
        campaign_demo: Campaign target demographics dict containing:
            - countries: list of target country codes
            - age_groups: list of target age ranges
            - gender_preference: target gender ("male", "female", "any")
            - interests: list of target interest tags (optional)
            
    Returns:
        float: Weighted audience overlap score between 0.0 and 1.0
        
    Raises:
        ValueError: If required demographic fields are missing
        ValueError: If demographic data is invalid (empty sets for required fields)
        
    Examples:
        >>> creator = {
        ...     "countries": ["US", "UK"],
        ...     "age_groups": ["18-24", "25-34"],
        ...     "gender_distribution": {"male": 0.7, "female": 0.3},
        ...     "interests": ["tech", "gaming"]
        ... }
        >>> campaign = {
        ...     "countries": ["US"],
        ...     "age_groups": ["18-24"],
        ...     "gender_preference": "male",
        ...     "interests": ["tech"]
        ... }
        >>> score = compute_audience_overlap(creator, campaign)
        >>> 0.0 <= score <= 1.0
        True
    """
    # Validate required fields
    required_creator_fields = ["countries", "age_groups", "gender_distribution"]
    required_campaign_fields = ["countries", "age_groups", "gender_preference"]
    
    for field in required_creator_fields:
        if field not in creator_demo:
            raise ValueError(f"Creator demographics missing required field: {field}")
    
    for field in required_campaign_fields:
        if field not in campaign_demo:
            raise ValueError(f"Campaign demographics missing required field: {field}")
    
    # Country overlap (40% weight) - Jaccard similarity
    creator_countries = set(creator_demo["countries"])
    campaign_countries = set(campaign_demo["countries"])
    
    if not creator_countries or not campaign_countries:
        raise ValueError("Countries list cannot be empty")
    
    country_intersection = len(creator_countries & campaign_countries)
    country_union = len(creator_countries | campaign_countries)
    country_overlap = country_intersection / country_union
    
    # Age group overlap (30% weight) - Jaccard similarity
    creator_ages = set(creator_demo["age_groups"])
    campaign_ages = set(campaign_demo["age_groups"])
    
    if not creator_ages or not campaign_ages:
        raise ValueError("Age groups list cannot be empty")
    
    age_intersection = len(creator_ages & campaign_ages)
    age_union = len(creator_ages | campaign_ages)
    age_overlap = age_intersection / age_union
    
    # Gender match (20% weight)
    if campaign_demo["gender_preference"] == "any":
        gender_match = 1.0
    else:
        target_gender = campaign_demo["gender_preference"]
        creator_gender_dist = creator_demo["gender_distribution"]
        # Get the percentage of target gender in creator's audience
        # Default to 0.5 (neutral) if gender not present
        gender_match = creator_gender_dist.get(target_gender, 0.5)
    
    # Interest overlap (10% weight) - Jaccard similarity
    creator_interests = set(creator_demo.get("interests", []))
    campaign_interests = set(campaign_demo.get("interests", []))
    
    if creator_interests and campaign_interests:
        interest_intersection = len(creator_interests & campaign_interests)
        interest_union = len(creator_interests | campaign_interests)
        interest_overlap = interest_intersection / interest_union
    else:
        # Neutral score if no interest data available
        interest_overlap = 0.5
    
    # Calculate weighted average
    audience_score = (
        0.40 * country_overlap +
        0.30 * age_overlap +
        0.20 * gender_match +
        0.10 * interest_overlap
    )
    
    return audience_score


def get_niche_baseline_engagement(niche: str) -> float:
    """
    Get baseline engagement rate for a specific niche.

    These baseline values represent the expected average engagement rate
    for each content niche, used for normalization in match scoring.

    Args:
        niche: Content niche (Tech, Fitness, Finance, Fashion)

    Returns:
        Baseline engagement rate (as decimal, e.g., 0.05 = 5%)

    Baseline values:
    - Tech: 4% (0.04) - Lower engagement due to technical content
    - Fitness: 5% (0.05) - Baseline engagement
    - Finance: 3.5% (0.035) - Lower engagement due to serious content
    - Fashion: 6% (0.06) - Higher engagement due to visual appeal
    """
    baselines = {
        "Tech": 0.04,
        "Fitness": 0.05,
        "Finance": 0.035,
        "Fashion": 0.06
    }

    # Default to 5% if niche not found
    return baselines.get(niche, 0.05)


def compute_category_performance(
    creator_id: str,
    campaign_category: str,
    category_performance_data: dict = None
) -> float:
    """
    Compute creator's historical performance strength in a campaign category.

    This function calculates how well a creator performs in a specific content
    category by normalizing their engagement against niche baselines and applying
    confidence weighting based on video count.

    The calculation follows these steps:
    1. Retrieve aggregated performance data for the category
    2. Normalize average engagement against niche baseline
    3. Apply confidence weighting based on video count (more videos = higher confidence)
    4. Return final category strength score

    Args:
        creator_id: Unique identifier for the creator
        campaign_category: Category to evaluate (e.g., "Tech", "Fitness", "Finance", "Fashion")
        category_performance_data: Optional pre-fetched data from Creator_Category_Performance table.
            If None, returns neutral score. Expected structure:
            {
                "creator_id": str,
                "category": str,
                "video_count": int,
                "avg_engagement_rate": float,
                "niche": str  # Required for baseline lookup
            }

    Returns:
        float: Category strength score between 0.0 and 1.0
            - 0.5: Neutral score (no history in category)
            - < 0.5: Below-average performance in category
            - > 0.5: Above-average performance in category
            - Capped at 1.0 maximum

    Raises:
        ValueError: If category_performance_data is provided but missing required fields

    Examples:
        >>> # Creator with no history in category
        >>> compute_category_performance("creator123", "Tech", None)
        0.5

        >>> # Creator with strong performance in category
        >>> data = {
        ...     "creator_id": "creator123",
        ...     "category": "Tech",
        ...     "video_count": 15,
        ...     "avg_engagement_rate": 0.06,
        ...     "niche": "Tech"
        ... }
        >>> score = compute_category_performance("creator123", "Tech", data)
        >>> score > 0.5
        True
    """
    # If no category performance data provided, return neutral score
    if category_performance_data is None:
        return 0.5

    # Validate required fields
    required_fields = ["video_count", "avg_engagement_rate", "niche"]
    for field in required_fields:
        if field not in category_performance_data:
            raise ValueError(
                f"Category performance data missing required field: {field}"
            )

    # Extract data
    video_count = category_performance_data["video_count"]
    avg_engagement = category_performance_data["avg_engagement_rate"]
    niche = category_performance_data["niche"]

    # Handle edge case: no videos in category
    if video_count == 0:
        return 0.5

    # Get niche baseline for normalization
    niche_baseline = get_niche_baseline_engagement(niche)

    # Normalize engagement against baseline
    # A creator with engagement equal to baseline gets 1.0
    # Above baseline gets > 1.0, below baseline gets < 1.0
    normalized_engagement = avg_engagement / niche_baseline

    # Apply confidence weighting based on video count
    # More videos = higher confidence in the score
    # Reaches maximum confidence (1.0) at 10+ videos
    # Formula: min(1.0, video_count / 10)
    video_count_confidence = min(1.0, video_count / 10.0)

    # Calculate final category score
    # Base score is normalized engagement, adjusted by confidence
    # Low confidence (few videos) pulls score toward neutral (0.7 baseline)
    # High confidence (many videos) uses full normalized score (1.0 weight)
    # Formula: normalized_engagement * (0.7 + 0.3 * confidence)
    category_score = normalized_engagement * (0.7 + 0.3 * video_count_confidence)

    # Cap at 1.0 to prevent scores above maximum
    return min(1.0, category_score)




def get_niche_baseline_engagement(niche: str) -> float:
    """
    Get baseline engagement rate for a specific niche.
    
    These baseline values represent the expected average engagement rate
    for each content niche, used for normalization in match scoring.
    
    Args:
        niche: Content niche (Tech, Fitness, Finance, Fashion)
        
    Returns:
        Baseline engagement rate (as decimal, e.g., 0.05 = 5%)
        
    Baseline values:
    - Tech: 4% (0.04) - Lower engagement due to technical content
    - Fitness: 5% (0.05) - Baseline engagement
    - Finance: 3.5% (0.035) - Lower engagement due to serious content
    - Fashion: 6% (0.06) - Higher engagement due to visual appeal
    """
    baselines = {
        "Tech": 0.04,
        "Fitness": 0.05,
        "Finance": 0.035,
        "Fashion": 0.06
    }
    
    # Default to 5% if niche not found
    return baselines.get(niche, 0.05)


def compute_category_performance(
    creator_id: str,
    campaign_category: str,
    category_performance_data: dict = None
) -> float:
    """
    Compute creator's historical performance strength in a campaign category.
    
    This function calculates how well a creator performs in a specific content
    category by normalizing their engagement against niche baselines and applying
    confidence weighting based on video count.
    
    The calculation follows these steps:
    1. Retrieve aggregated performance data for the category
    2. Normalize average engagement against niche baseline
    3. Apply confidence weighting based on video count (more videos = higher confidence)
    4. Return final category strength score
    
    Args:
        creator_id: Unique identifier for the creator
        campaign_category: Category to evaluate (e.g., "Tech", "Fitness", "Finance", "Fashion")
        category_performance_data: Optional pre-fetched data from Creator_Category_Performance table.
            If None, returns neutral score. Expected structure:
            {
                "creator_id": str,
                "category": str,
                "video_count": int,
                "avg_engagement_rate": float,
                "niche": str  # Required for baseline lookup
            }
            
    Returns:
        float: Category strength score between 0.0 and 1.0
            - 0.5: Neutral score (no history in category)
            - < 0.5: Below-average performance in category
            - > 0.5: Above-average performance in category
            - Capped at 1.0 maximum
            
    Raises:
        ValueError: If category_performance_data is provided but missing required fields
        
    Examples:
        >>> # Creator with no history in category
        >>> compute_category_performance("creator123", "Tech", None)
        0.5
        
        >>> # Creator with strong performance in category
        >>> data = {
        ...     "creator_id": "creator123",
        ...     "category": "Tech",
        ...     "video_count": 15,
        ...     "avg_engagement_rate": 0.06,
        ...     "niche": "Tech"
        ... }
        >>> score = compute_category_performance("creator123", "Tech", data)
        >>> score > 0.5
        True
    """
    # If no category performance data provided, return neutral score
    if category_performance_data is None:
        return 0.5
    
    # Validate required fields
    required_fields = ["video_count", "avg_engagement_rate", "niche"]
    for field in required_fields:
        if field not in category_performance_data:
            raise ValueError(
                f"Category performance data missing required field: {field}"
            )
    
    # Extract data
    video_count = category_performance_data["video_count"]
    avg_engagement = category_performance_data["avg_engagement_rate"]
    niche = category_performance_data["niche"]
    
    # Handle edge case: no videos in category
    if video_count == 0:
        return 0.5
    
    # Get niche baseline for normalization
    niche_baseline = get_niche_baseline_engagement(niche)
    
    # Normalize engagement against baseline
    # A creator with engagement equal to baseline gets 1.0
    # Above baseline gets > 1.0, below baseline gets < 1.0
    normalized_engagement = avg_engagement / niche_baseline
    
    # Apply confidence weighting based on video count
    # More videos = higher confidence in the score
    # Reaches maximum confidence (1.0) at 10+ videos
    # Formula: min(1.0, video_count / 10)
    video_count_confidence = min(1.0, video_count / 10.0)
    
    # Calculate final category score
    # Base score is normalized engagement, adjusted by confidence
    # Low confidence (few videos) pulls score toward neutral (0.7 baseline)
    # High confidence (many videos) uses full normalized score (1.0 weight)
    # Formula: normalized_engagement * (0.7 + 0.3 * confidence)
    category_score = normalized_engagement * (0.7 + 0.3 * video_count_confidence)
    
    # Cap at 1.0 to prevent scores above maximum
    return min(1.0, category_score)


def compute_engagement_alignment(
    creator: dict,
    campaign: dict,
    creator_videos: list = None
) -> float:
    """
    Compute how well creator's engagement metrics align with campaign requirements.
    
    This function evaluates engagement fit by:
    1. Normalizing creator engagement against niche baseline
    2. Comparing against campaign budget tier requirements
    3. Evaluating follower count alignment with budget tier
    4. Combining both factors with weighted average
    
    Args:
        creator: Creator profile dict containing:
            - avg_engagement_rate: Average engagement rate (decimal, e.g., 0.05 = 5%)
            - niche_tags: List of niche tags (first tag used for baseline lookup)
            - follower_count: Total follower count
        campaign: Campaign dict containing:
            - budget_tier: Budget tier ("low", "medium", or "high")
        creator_videos: Optional list of creator videos (not used in current implementation)
        
    Returns:
        float: Engagement alignment score between 0.0 and 1.0
            - 1.0: Perfect alignment (meets/exceeds requirements)
            - < 1.0: Partial alignment (below requirements)
            
    Raises:
        ValueError: If required fields are missing from creator or campaign
        
    Budget Tier Requirements:
        - low: 70% of niche baseline acceptable
        - medium: 100% of niche baseline required
        - high: 130% of niche baseline expected
        
    Examples:
        >>> creator = {
        ...     "avg_engagement_rate": 0.05,
        ...     "niche_tags": ["Tech"],
        ...     "follower_count": 50000
        ... }
        >>> campaign = {"budget_tier": "medium"}
        >>> score = compute_engagement_alignment(creator, campaign)
        >>> 0.0 <= score <= 1.0
        True
    """
    # Validate required fields
    required_creator_fields = ["avg_engagement_rate", "niche_tags", "follower_count"]
    for field in required_creator_fields:
        if field not in creator:
            raise ValueError(f"Creator missing required field: {field}")
    
    if "budget_tier" not in campaign:
        raise ValueError("Campaign missing required field: budget_tier")
    
    # Get creator's average engagement
    avg_engagement = creator["avg_engagement_rate"]
    
    # Get niche baseline
    niche = creator["niche_tags"][0] if creator["niche_tags"] else "Unknown"
    niche_baseline = get_niche_baseline_engagement(niche)
    
    # Normalize creator engagement against baseline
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
    
    # Weighted combination: 70% engagement score, 30% follower alignment
    final_engagement_fit = 0.7 * engagement_score + 0.3 * budget_follower_alignment
    
    return final_engagement_fit


def compute_budget_follower_fit(follower_count: int, budget_tier: str) -> float:
    """
    Check if creator's follower count aligns with campaign budget tier.
    
    Different budget tiers target different creator sizes:
    - Low budget: Micro/small creators (5K-50K followers)
    - Medium budget: Mid-tier creators (30K-200K followers)
    - High budget: Large creators (100K-1M followers)
    
    The function returns:
    - 1.0 if follower count is within the ideal range
    - < 1.0 if follower count is below minimum (proportional penalty)
    - < 1.0 if follower count is above maximum (proportional penalty)
    
    Args:
        follower_count: Creator's total follower count
        budget_tier: Campaign budget tier ("low", "medium", or "high")
        
    Returns:
        float: Follower alignment score between 0.0 and 1.0
            - 1.0: Follower count within ideal range
            - < 1.0: Follower count outside ideal range
            
    Raises:
        ValueError: If budget_tier is not recognized
        ValueError: If follower_count is negative
        
    Budget Tier Ranges:
        - low: 5,000 - 50,000 followers
        - medium: 30,000 - 200,000 followers
        - high: 100,000 - 1,000,000 followers
        
    Examples:
        >>> # Perfect fit for low budget
        >>> compute_budget_follower_fit(25000, "low")
        1.0
        
        >>> # Below minimum for medium budget
        >>> compute_budget_follower_fit(15000, "medium")
        0.5
        
        >>> # Above maximum for low budget
        >>> compute_budget_follower_fit(100000, "low")
        0.5
    """
    # Validate inputs
    if follower_count < 0:
        raise ValueError("Follower count cannot be negative")
    
    # Define budget tier follower ranges
    budget_follower_ranges = {
        "low": (5000, 50000),
        "medium": (30000, 200000),
        "high": (100000, 1000000)
    }
    
    if budget_tier not in budget_follower_ranges:
        raise ValueError(
            f"Invalid budget_tier: {budget_tier}. "
            f"Must be one of: {list(budget_follower_ranges.keys())}"
        )
    
    min_followers, max_followers = budget_follower_ranges[budget_tier]
    
    # Check if within ideal range
    if min_followers <= follower_count <= max_followers:
        return 1.0
    elif follower_count < min_followers:
        # Below minimum: proportional penalty
        return follower_count / min_followers
    else:  # follower_count > max_followers
        # Above maximum: proportional penalty
        return max_followers / follower_count



def calculate_history_depth_score(creator_videos: list) -> float:
    """
    Calculate confidence score based on ratio of real to synthetic video data.
    
    This score represents the reliability of the creator's performance history.
    More real videos = higher confidence in match predictions.
    
    Formula: real_count / (real_count + synthetic_count)
    
    Args:
        creator_videos: List of video dicts, each containing:
            - synthetic_data: bool flag indicating if video is synthetic
            
    Returns:
        float: History depth score between 0.0 and 1.0
            - 0.0: All videos are synthetic (new creator)
            - 1.0: All videos are real (established creator)
            - 0.5: Equal mix of real and synthetic
            
    Examples:
        >>> # New creator with only synthetic data
        >>> videos = [{"synthetic_data": True}] * 50
        >>> calculate_history_depth_score(videos)
        0.0
        
        >>> # Established creator with all real data
        >>> videos = [{"synthetic_data": False}] * 50
        >>> calculate_history_depth_score(videos)
        1.0
        
        >>> # Creator with 25 real and 25 synthetic videos
        >>> videos = [{"synthetic_data": False}] * 25 + [{"synthetic_data": True}] * 25
        >>> calculate_history_depth_score(videos)
        0.5
    """
    # Handle edge case: no videos
    if not creator_videos:
        return 0.0
    
    # Count real vs synthetic videos
    real_count = sum(1 for video in creator_videos if not video.get("synthetic_data", False))
    total_count = len(creator_videos)
    
    # Calculate ratio
    history_depth = real_count / total_count
    
    return history_depth


def compute_final_match_score(
    creator: dict,
    campaign: dict,
    creator_videos: list = None,
    category_performance_data: dict = None
) -> dict:
    """
    Compute weighted final match score combining all match components.
    
    This is the main matching algorithm that combines four components:
    1. Embedding similarity (40% weight) - Semantic content alignment
    2. Audience match (25% weight) - Demographic overlap
    3. Category strength (20% weight) - Historical performance in category
    4. Engagement fit (15% weight) - Engagement metrics alignment
    
    The base score is then adjusted by a confidence factor based on the
    ratio of real to synthetic video data (creator_history_depth_score).
    
    Formula:
        base_score = 0.4*embedding_sim + 0.25*audience + 0.2*category + 0.15*engagement
        confidence_adjustment = 0.7 + 0.3*history_depth
        final_score = base_score * confidence_adjustment
    
    Args:
        creator: Creator profile dict containing:
            - embedding_vector: List of floats (embedding vector)
            - audience_demographics: Dict with demographic data
            - avg_engagement_rate: Float (average engagement rate)
            - niche_tags: List of niche tags
            - follower_count: Int (total followers)
        campaign: Campaign dict containing:
            - embedding_vector: List of floats (embedding vector)
            - target_demographics: Dict with target demographic data
            - category: String (campaign category)
            - budget_tier: String ("low", "medium", or "high")
        creator_videos: Optional list of creator video dicts for history analysis
            Each video should have "synthetic_data" bool flag
        category_performance_data: Optional dict with category performance stats
            
    Returns:
        dict: Match score components containing:
            - final_match_score: Float (0.0 to 1.0) - Overall match score
            - embedding_similarity: Float (0.0 to 1.0) - Semantic similarity
            - audience_match: Float (0.0 to 1.0) - Demographic overlap
            - category_strength: Float (0.0 to 1.0) - Category performance
            - engagement_fit: Float (0.0 to 1.0) - Engagement alignment
            - creator_history_depth_score: Float (0.0 to 1.0) - Data confidence
            
    Raises:
        ValueError: If required fields are missing from creator or campaign
        ValueError: If embedding vectors have different dimensions
        
    Examples:
        >>> creator = {
        ...     "embedding_vector": [0.1] * 1536,
        ...     "audience_demographics": {
        ...         "countries": ["US"],
        ...         "age_groups": ["18-24"],
        ...         "gender_distribution": {"male": 0.6, "female": 0.4}
        ...     },
        ...     "avg_engagement_rate": 0.05,
        ...     "niche_tags": ["Tech"],
        ...     "follower_count": 50000
        ... }
        >>> campaign = {
        ...     "embedding_vector": [0.1] * 1536,
        ...     "target_demographics": {
        ...         "countries": ["US"],
        ...         "age_groups": ["18-24"],
        ...         "gender_preference": "any"
        ...     },
        ...     "category": "Tech",
        ...     "budget_tier": "medium"
        ... }
        >>> result = compute_final_match_score(creator, campaign)
        >>> 0.0 <= result["final_match_score"] <= 1.0
        True
    """
    # Validate required fields
    required_creator_fields = [
        "embedding_vector",
        "audience_demographics",
        "avg_engagement_rate",
        "niche_tags",
        "follower_count"
    ]
    for field in required_creator_fields:
        if field not in creator:
            raise ValueError(f"Creator missing required field: {field}")
    
    required_campaign_fields = [
        "embedding_vector",
        "target_demographics",
        "category",
        "budget_tier"
    ]
    for field in required_campaign_fields:
        if field not in campaign:
            raise ValueError(f"Campaign missing required field: {field}")
    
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
        creator.get("creator_id", ""),
        campaign["category"],
        category_performance_data
    )
    
    # Component 4: Engagement Fit (15% weight)
    engagement_fit = compute_engagement_alignment(
        creator,
        campaign,
        creator_videos
    )
    
    # Calculate base score with weighted components
    base_score = (
        0.40 * embedding_sim +
        0.25 * audience_match +
        0.20 * category_strength +
        0.15 * engagement_fit
    )
    
    # Apply confidence adjustment based on data quality
    # New creators with only synthetic data get lower confidence
    # Established creators with real data get higher confidence
    history_depth = calculate_history_depth_score(creator_videos or [])
    confidence_adjustment = 0.7 + 0.3 * history_depth
    
    # Calculate final score
    final_score = base_score * confidence_adjustment
    
    # Return all components for transparency and debugging
    return {
        "final_match_score": round(final_score, 3),
        "embedding_similarity": round(embedding_sim, 3),
        "audience_match": round(audience_match, 3),
        "category_strength": round(category_strength, 3),
        "engagement_fit": round(engagement_fit, 3),
        "creator_history_depth_score": round(history_depth, 3)
    }
