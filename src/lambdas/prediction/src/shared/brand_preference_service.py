"""
Brand Preference Learning Service

Tracks brand decisions on creator matches and learns preferences to improve
future match score calculations. Analyzes historical acceptance/rejection patterns
to compute brand-specific preference weights.

Requirements: 21.1, 21.2, 21.3, 21.4, 21.5, 21.6
"""

from typing import Dict, List, Optional
from collections import defaultdict


def compute_brand_preference_weights(
    brand_assignments: List[Dict]
) -> Dict[str, float]:
    """
    Analyze historical brand decisions and compute preference weights.
    
    This function learns from a brand's past decisions (accepted/rejected assignments)
    to identify patterns in their preferences. It analyzes:
    - Follower count ranges (micro, small, medium, large creators)
    - Engagement rate ranges (low, medium, high engagement)
    - Niche preferences (which content niches they prefer)
    - Content style preferences (educational, entertaining, etc.)
    
    The weights represent how much the brand values each characteristic:
    - Weight > 1.0: Brand prefers this characteristic (accepts more often)
    - Weight = 1.0: Neutral (no preference detected)
    - Weight < 1.0: Brand avoids this characteristic (rejects more often)
    
    Args:
        brand_assignments: List of assignment dicts from Brand_Assignments table.
            Each assignment should contain:
            - brand_decision: "accepted" or "rejected"
            - creator_follower_count: int (creator's follower count)
            - creator_engagement_rate: float (creator's engagement rate)
            - creator_niche: str (creator's primary niche)
            - creator_content_style: str (creator's content style)
            
    Returns:
        Dict with preference weights for different characteristics:
        {
            "follower_ranges": {
                "micro": float,      # 0-10K followers
                "small": float,      # 10K-50K followers
                "medium": float,     # 50K-200K followers
                "large": float       # 200K+ followers
            },
            "engagement_ranges": {
                "low": float,        # < 3% engagement
                "medium": float,     # 3-7% engagement
                "high": float        # > 7% engagement
            },
            "niche_preferences": {
                "Tech": float,
                "Fitness": float,
                "Finance": float,
                "Fashion": float
            },
            "content_style_preferences": {
                "educational": float,
                "entertaining": float,
                "inspirational": float,
                "review": float
            }
        }
        
    Examples:
        >>> assignments = [
        ...     {
        ...         "brand_decision": "accepted",
        ...         "creator_follower_count": 75000,
        ...         "creator_engagement_rate": 0.06,
        ...         "creator_niche": "Tech",
        ...         "creator_content_style": "review"
        ...     },
        ...     {
        ...         "brand_decision": "rejected",
        ...         "creator_follower_count": 5000,
        ...         "creator_engagement_rate": 0.03,
        ...         "creator_niche": "Fashion",
        ...         "creator_content_style": "entertaining"
        ...     }
        ... ]
        >>> weights = compute_brand_preference_weights(assignments)
        >>> "follower_ranges" in weights
        True
    """
    # Initialize counters for each category
    follower_stats = {
        "micro": {"accepted": 0, "rejected": 0},      # 0-10K
        "small": {"accepted": 0, "rejected": 0},      # 10K-50K
        "medium": {"accepted": 0, "rejected": 0},     # 50K-200K
        "large": {"accepted": 0, "rejected": 0}       # 200K+
    }
    
    engagement_stats = {
        "low": {"accepted": 0, "rejected": 0},        # < 3%
        "medium": {"accepted": 0, "rejected": 0},     # 3-7%
        "high": {"accepted": 0, "rejected": 0}        # > 7%
    }
    
    niche_stats = defaultdict(lambda: {"accepted": 0, "rejected": 0})
    content_style_stats = defaultdict(lambda: {"accepted": 0, "rejected": 0})
    
    # Analyze each assignment
    for assignment in brand_assignments:
        decision = assignment.get("brand_decision", "")
        if decision not in ["accepted", "rejected"]:
            continue
        
        # Categorize follower count
        follower_count = assignment.get("creator_follower_count", 0)
        if follower_count < 10000:
            follower_range = "micro"
        elif follower_count < 50000:
            follower_range = "small"
        elif follower_count < 200000:
            follower_range = "medium"
        else:
            follower_range = "large"
        follower_stats[follower_range][decision] += 1
        
        # Categorize engagement rate
        engagement_rate = assignment.get("creator_engagement_rate", 0.0)
        if engagement_rate < 0.03:
            engagement_range = "low"
        elif engagement_rate < 0.07:
            engagement_range = "medium"
        else:
            engagement_range = "high"
        engagement_stats[engagement_range][decision] += 1
        
        # Track niche preferences
        niche = assignment.get("creator_niche", "Unknown")
        niche_stats[niche][decision] += 1
        
        # Track content style preferences
        content_style = assignment.get("creator_content_style", "Unknown")
        content_style_stats[content_style][decision] += 1
    
    # Compute preference weights
    # Weight = acceptance_rate / overall_acceptance_rate
    # This normalizes for brands that accept most or reject most creators
    
    total_accepted = sum(
        stats["accepted"] 
        for category_stats in [follower_stats, engagement_stats]
        for stats in category_stats.values()
    ) / 2  # Divide by 2 since we counted twice
    
    total_decisions = sum(
        stats["accepted"] + stats["rejected"]
        for category_stats in [follower_stats, engagement_stats]
        for stats in category_stats.values()
    ) / 2  # Divide by 2 since we counted twice
    
    # Handle edge case: no decisions yet
    if total_decisions == 0:
        return _get_neutral_weights()
    
    overall_acceptance_rate = total_accepted / total_decisions
    
    # Compute follower range weights
    follower_weights = {}
    for range_name, stats in follower_stats.items():
        total = stats["accepted"] + stats["rejected"]
        if total == 0:
            # No data for this range, use neutral weight
            follower_weights[range_name] = 1.0
        else:
            acceptance_rate = stats["accepted"] / total
            # Normalize by overall acceptance rate
            if overall_acceptance_rate > 0:
                weight = acceptance_rate / overall_acceptance_rate
            else:
                weight = 1.0
            follower_weights[range_name] = round(weight, 3)
    
    # Compute engagement range weights
    engagement_weights = {}
    for range_name, stats in engagement_stats.items():
        total = stats["accepted"] + stats["rejected"]
        if total == 0:
            engagement_weights[range_name] = 1.0
        else:
            acceptance_rate = stats["accepted"] / total
            if overall_acceptance_rate > 0:
                weight = acceptance_rate / overall_acceptance_rate
            else:
                weight = 1.0
            engagement_weights[range_name] = round(weight, 3)
    
    # Compute niche weights
    niche_weights = {}
    for niche, stats in niche_stats.items():
        total = stats["accepted"] + stats["rejected"]
        if total == 0:
            niche_weights[niche] = 1.0
        else:
            acceptance_rate = stats["accepted"] / total
            if overall_acceptance_rate > 0:
                weight = acceptance_rate / overall_acceptance_rate
            else:
                weight = 1.0
            niche_weights[niche] = round(weight, 3)
    
    # Compute content style weights
    content_style_weights = {}
    for style, stats in content_style_stats.items():
        total = stats["accepted"] + stats["rejected"]
        if total == 0:
            content_style_weights[style] = 1.0
        else:
            acceptance_rate = stats["accepted"] / total
            if overall_acceptance_rate > 0:
                weight = acceptance_rate / overall_acceptance_rate
            else:
                weight = 1.0
            content_style_weights[style] = round(weight, 3)
    
    return {
        "follower_ranges": follower_weights,
        "engagement_ranges": engagement_weights,
        "niche_preferences": niche_weights,
        "content_style_preferences": content_style_weights
    }


def _get_neutral_weights() -> Dict[str, Dict[str, float]]:
    """
    Return neutral weights (all 1.0) when no historical data is available.
    
    Returns:
        Dict with all weights set to 1.0 (neutral)
    """
    return {
        "follower_ranges": {
            "micro": 1.0,
            "small": 1.0,
            "medium": 1.0,
            "large": 1.0
        },
        "engagement_ranges": {
            "low": 1.0,
            "medium": 1.0,
            "high": 1.0
        },
        "niche_preferences": {},
        "content_style_preferences": {}
    }


def apply_brand_preferences(
    match_score: float,
    creator: Dict,
    brand_preferences: Dict[str, Dict[str, float]]
) -> float:
    """
    Adjust match score based on learned brand preferences.
    
    This function applies brand-specific preference weights to a base match score,
    increasing scores for creators with characteristics the brand prefers and
    decreasing scores for characteristics the brand tends to reject.
    
    The adjustment is multiplicative and bounded to prevent extreme changes:
    - Maximum boost: 1.3x (30% increase)
    - Maximum penalty: 0.7x (30% decrease)
    
    Args:
        match_score: Base match score (0.0 to 1.0) from compute_final_match_score
        creator: Creator profile dict containing:
            - follower_count: int
            - avg_engagement_rate: float
            - niche_tags: list of str (first tag used)
            - content_style: str
        brand_preferences: Preference weights dict from compute_brand_preference_weights
            
    Returns:
        float: Adjusted match score (0.0 to 1.0)
        
    Raises:
        ValueError: If match_score is not between 0.0 and 1.0
        ValueError: If required creator fields are missing
        
    Examples:
        >>> creator = {
        ...     "follower_count": 75000,
        ...     "avg_engagement_rate": 0.06,
        ...     "niche_tags": ["Tech"],
        ...     "content_style": "review"
        ... }
        >>> preferences = {
        ...     "follower_ranges": {"medium": 1.2},
        ...     "engagement_ranges": {"medium": 1.1},
        ...     "niche_preferences": {"Tech": 1.3},
        ...     "content_style_preferences": {"review": 1.2}
        ... }
        >>> adjusted = apply_brand_preferences(0.75, creator, preferences)
        >>> adjusted > 0.75  # Score should increase due to preferences
        True
    """
    # Validate match score
    if not 0.0 <= match_score <= 1.0:
        raise ValueError(f"Match score must be between 0.0 and 1.0, got {match_score}")
    
    # Validate required creator fields
    required_fields = ["follower_count", "avg_engagement_rate", "niche_tags", "content_style"]
    for field in required_fields:
        if field not in creator:
            raise ValueError(f"Creator missing required field: {field}")
    
    # If no preferences learned yet, return original score
    if not brand_preferences:
        return match_score
    
    # Extract creator characteristics
    follower_count = creator["follower_count"]
    engagement_rate = creator["avg_engagement_rate"]
    niche = creator["niche_tags"][0] if creator["niche_tags"] else "Unknown"
    content_style = creator["content_style"]
    
    # Determine follower range
    if follower_count < 10000:
        follower_range = "micro"
    elif follower_count < 50000:
        follower_range = "small"
    elif follower_count < 200000:
        follower_range = "medium"
    else:
        follower_range = "large"
    
    # Determine engagement range
    if engagement_rate < 0.03:
        engagement_range = "low"
    elif engagement_rate < 0.07:
        engagement_range = "medium"
    else:
        engagement_range = "high"
    
    # Get preference weights (default to 1.0 if not found)
    follower_weight = brand_preferences.get("follower_ranges", {}).get(follower_range, 1.0)
    engagement_weight = brand_preferences.get("engagement_ranges", {}).get(engagement_range, 1.0)
    niche_weight = brand_preferences.get("niche_preferences", {}).get(niche, 1.0)
    content_style_weight = brand_preferences.get("content_style_preferences", {}).get(content_style, 1.0)
    
    # Compute combined preference multiplier
    # Use weighted average of all preference weights
    # Weights: follower (25%), engagement (25%), niche (30%), content_style (20%)
    combined_multiplier = (
        0.25 * follower_weight +
        0.25 * engagement_weight +
        0.30 * niche_weight +
        0.20 * content_style_weight
    )
    
    # Bound the multiplier to prevent extreme adjustments
    # Maximum boost: 1.3x (30% increase)
    # Maximum penalty: 0.7x (30% decrease)
    bounded_multiplier = max(0.7, min(1.3, combined_multiplier))
    
    # Apply multiplier to match score
    adjusted_score = match_score * bounded_multiplier
    
    # Ensure final score stays within [0.0, 1.0] range
    adjusted_score = max(0.0, min(1.0, adjusted_score))
    
    return round(adjusted_score, 3)
