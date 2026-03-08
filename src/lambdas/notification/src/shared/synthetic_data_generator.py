"""
Synthetic Data Generation Module

This module generates realistic synthetic video data for new creators to handle cold start scenarios.
It implements correlation logic between features and performance outcomes, with niche-specific multipliers.

Requirements: 1.3, 2.2, 23.1, 23.2, 23.3, 23.4, 23.5
"""

import random
import uuid
import math
from decimal import Decimal
from datetime import datetime, timedelta
from typing import Dict, List, Any


def to_decimal(value: float) -> Decimal:
    """Convert float to Decimal for DynamoDB compatibility."""
    return Decimal(str(round(value, 4)))


def get_niche_engagement_multiplier(niche: str) -> float:
    """
    Get engagement rate multiplier for a specific niche.
    
    Args:
        niche: Content niche (Tech, Fitness, Finance, Fashion)
        
    Returns:
        Multiplier value for engagement rates
        
    Niche multipliers:
    - Tech: 0.8 (lower engagement due to technical content)
    - Fitness: 1.0 (baseline engagement)
    - Finance: 0.7 (lower engagement due to serious content)
    - Fashion: 1.2 (higher engagement due to visual appeal)
    """
    multipliers = {
        "Tech": 0.8,
        "Fitness": 1.0,
        "Finance": 0.7,
        "Fashion": 1.2
    }
    
    # Default to 1.0 if niche not found
    return multipliers.get(niche, 1.0)


def generate_emotion_distribution() -> Dict[str, float]:
    """
    Generate realistic emotion distribution for video analysis.
    
    Returns:
        Dictionary with emotion percentages that sum to 1.0
    """
    # Generate random distribution that sums to 1.0
    emotions = ["happy", "surprised", "neutral", "sad"]
    values = [random.random() for _ in emotions]
    total = sum(values)
    
    # Normalize to sum to 1.0
    distribution = {emotion: value / total for emotion, value in zip(emotions, values)}
    
    return distribution


def generate_past_timestamp(days_ago: int) -> str:
    """
    Generate ISO 8601 timestamp for a date in the past.
    
    Args:
        days_ago: Number of days in the past
        
    Returns:
        ISO 8601 formatted timestamp string
    """
    past_date = datetime.utcnow() - timedelta(days=days_ago)
    return past_date.isoformat() + "Z"


def lognormal_sample(mean: float, sigma: float) -> float:
    """
    Generate a sample from a log-normal distribution.
    
    Args:
        mean: Mean of the underlying normal distribution
        sigma: Standard deviation of the underlying normal distribution
        
    Returns:
        Sample from log-normal distribution
    """
    # Generate normal random variable
    normal_sample = random.gauss(mean, sigma)
    # Return exp of normal sample
    return math.exp(normal_sample)


def generate_synthetic_video_with_correlations(
    creator_id: str,
    niche: str,
    category: str,
    performance_label: str = None
) -> Dict[str, Any]:
    """
    Generate a single synthetic video with realistic feature correlations.
    
    This function implements the core correlation logic:
    - hook_score → retention_rate (strong positive correlation)
    - emotional_intensity → engagement_rate (moderate positive correlation)
    - novelty_score → views (moderate positive correlation)
    - Niche multipliers applied to engagement rates
    
    Args:
        creator_id: UUID of the creator
        niche: Content niche (Tech, Fitness, Finance, Fashion)
        category: Specific category within the niche
        performance_label: Optional target performance level (low, medium, high)
        
    Returns:
        Dictionary containing complete video record with all features
        
    Requirements: 1.3, 2.2, 23.1, 23.2, 23.3, 23.4, 23.5
    """
    # If no performance label specified, randomly assign with realistic distribution
    if performance_label is None:
        performance_label = random.choices(
            ["low", "medium", "high"],
            weights=[0.3, 0.5, 0.2]  # 30% low, 50% medium, 20% high
        )[0]
    
    # Generate pre-production features based on performance label
    # Higher performance videos have better hook scores, emotional intensity, and novelty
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
    
    # Generate other pre-production features
    video_length = random.choice([30, 60, 90, 120, 180, 300, 600])
    posting_hour = random.randint(0, 23)
    hashtag_count = random.randint(3, 15)
    
    # Generate post-production features
    # Scene count correlates with video length
    scene_count = max(1, int(video_length / random.uniform(10, 20)))
    face_count = random.randint(0, 3)
    emotion_distribution = generate_emotion_distribution()
    speech_rate = random.uniform(120, 180)  # words per minute
    brightness = random.uniform(0.3, 0.8)
    motion_intensity = random.uniform(0.2, 0.9)
    
    # CORRELATION LOGIC: Calculate performance outcomes based on features
    
    # 1. Engagement rate correlation with emotional_intensity and hook_score
    # Base engagement calculated from multiple factors
    base_engagement = (
        hook_score * 0.4 +           # Hook is most important for engagement
        emotional_intensity * 0.3 +   # Emotional content drives engagement
        novelty_score * 0.2 +         # Novel content gets more engagement
        trend_alignment * 0.1         # Trending content helps
    )
    
    # Apply niche multiplier for engagement rates
    niche_multiplier = get_niche_engagement_multiplier(niche)
    
    # Add some variance (±20%) to make it realistic
    engagement_rate = base_engagement * niche_multiplier * random.uniform(0.8, 1.2)
    
    # Clamp to valid range [0.02, 0.15] (2% to 15%)
    engagement_rate = max(0.02, min(0.15, engagement_rate))
    
    # 2. Views correlation with novelty_score
    # Log-normal distribution with mean influenced by novelty and performance label
    if performance_label == "high":
        base_log_mean = 11  # ~50K-500K views
    elif performance_label == "medium":
        base_log_mean = 9   # ~5K-50K views
    else:
        base_log_mean = 7   # ~500-5K views
    
    # Novelty score shifts the mean slightly
    log_mean = base_log_mean + (novelty_score - 0.5) * 0.5
    views = int(lognormal_sample(log_mean, 1))
    
    # 3. Retention rate correlation with hook_score
    # Strong correlation: good hook = high retention
    # Base retention is 40%, hook can add up to 35% more
    retention_rate = 0.4 + (hook_score * 0.35) + random.uniform(-0.05, 0.05)
    
    # Clamp to valid range [0.3, 0.85]
    retention_rate = max(0.3, min(0.85, retention_rate))
    
    # 4. CTR (Click-Through Rate) correlation with hook_score
    # Hook score influences whether people click
    ctr = 0.01 + (hook_score * 0.06) + random.uniform(-0.005, 0.005)
    
    # Clamp to valid range [0.01, 0.08]
    ctr = max(0.01, min(0.08, ctr))
    
    # Generate video ID and timestamp
    video_id = str(uuid.uuid4())
    created_at = generate_past_timestamp(days_ago=random.randint(30, 365))
    
    # Construct complete video record
    video = {
        "video_id": video_id,
        "creator_id": creator_id,
        "category": category,
        "niche": niche,
        
        # Pre-production features
        "hook_score": to_decimal(hook_score),
        "emotional_intensity": to_decimal(emotional_intensity),
        "novelty_score": to_decimal(novelty_score),
        "video_length": video_length,
        "posting_hour": posting_hour,
        "hashtag_count": hashtag_count,
        "trend_alignment": to_decimal(trend_alignment),
        
        # Post-production features
        "scene_count": scene_count,
        "face_count": face_count,
        "emotion_distribution": {
            emotion: to_decimal(value) 
            for emotion, value in emotion_distribution.items()
        },
        "speech_rate": to_decimal(speech_rate),
        "brightness": to_decimal(brightness),
        "motion_intensity": to_decimal(motion_intensity),
        
        # Performance outcomes (correlated with features)
        "views": views,
        "engagement_rate": to_decimal(engagement_rate),
        "retention_rate": to_decimal(retention_rate),
        "ctr": to_decimal(ctr),
        "performance_label": performance_label,
        
        # Metadata
        "synthetic_data": True,
        "created_at": created_at
    }
    
    return video


def generate_creator_synthetic_history(
    creator_id: str,
    niche: str,
    categories: List[str],
    video_count: int = None
) -> List[Dict[str, Any]]:
    """
    Generate synthetic video history for a creator (30-50 videos).
    
    Args:
        creator_id: UUID of the creator
        niche: Content niche (Tech, Fitness, Finance, Fashion)
        categories: List of categories within the niche
        video_count: Optional specific count (defaults to random 30-50)
        
    Returns:
        List of synthetic video records
        
    Requirements: 1.3, 2.1, 2.2
    """
    # Generate 30-50 videos if count not specified
    if video_count is None:
        video_count = random.randint(30, 50)
    
    # Performance distribution: 30% low, 50% medium, 20% high
    performance_labels = (
        ["low"] * int(video_count * 0.3) +
        ["medium"] * int(video_count * 0.5) +
        ["high"] * int(video_count * 0.2)
    )
    
    # Shuffle to randomize order
    random.shuffle(performance_labels)
    
    videos = []
    for perf_label in performance_labels:
        # Randomly select category from available categories
        category = random.choice(categories)
        
        # Generate video with correlations
        video = generate_synthetic_video_with_correlations(
            creator_id=creator_id,
            niche=niche,
            category=category,
            performance_label=perf_label
        )
        
        videos.append(video)
    
    return videos


# ============================================================================
# SEED DATA GENERATION FUNCTIONS
# Requirements: 28.1, 28.2, 28.3, 28.4, 28.5, 28.6, 28.8, 28.9, 28.10, 28.11
# ============================================================================

# Niche and category definitions
NICHE_CATEGORIES = {
    "Tech": ["smartphones", "laptops", "AI tools", "gaming", "software reviews"],
    "Fitness": ["workout routines", "nutrition", "yoga", "mental health", "sports"],
    "Finance": ["investing", "crypto", "personal finance", "entrepreneurship", "career advice"],
    "Fashion": ["outfit styling", "beauty", "travel", "home decor", "food"]
}

# Campaign categories
CAMPAIGN_CATEGORIES = {
    "Tech": ["smartphone launches", "software tools", "gaming peripherals"],
    "Fitness": ["supplements", "workout equipment", "fitness apps"],
    "Finance": ["investment platforms", "banking apps", "financial education"],
    "Fashion": ["clothing lines", "beauty products", "lifestyle services"]
}

# Trend topics
TREND_TOPICS = {
    "Tech": ["AI tools", "smartphone comparisons", "productivity hacks", "tech news"],
    "Fitness": ["workout challenges", "meal prep", "wellness routines", "fitness myths"],
    "Finance": ["market analysis", "saving tips", "side hustles", "investment strategies"],
    "Fashion": ["seasonal styling", "beauty tutorials", "sustainable fashion"]
}


def generate_seed_creators(count: int = 100) -> List[Dict[str, Any]]:
    """
    Generate seed creator profiles distributed across niches.
    
    Distribution:
    - Tech/Gadgets: 25 creators
    - Fitness/Health: 25 creators
    - Finance/Business: 25 creators
    - Fashion/Lifestyle: 25 creators
    
    Args:
        count: Total number of creators to generate (default: 100)
        
    Returns:
        List of creator profile dictionaries
        
    Requirements: 28.1
    """
    creators = []
    niches = list(NICHE_CATEGORIES.keys())
    creators_per_niche = count // len(niches)
    
    for niche in niches:
        for i in range(creators_per_niche):
            creator_id = str(uuid.uuid4())
            
            # Generate realistic creator data
            follower_count = int(lognormal_sample(10, 1.5))  # 10K-500K followers
            follower_count = max(1000, min(1000000, follower_count))
            
            # Generate audience demographics
            countries = ["US", "UK", "CA", "AU", "IN", "DE", "FR"]
            age_groups = ["18-24", "25-34", "35-44", "45-54", "55+"]
            
            # Select 1-3 primary countries
            primary_countries = random.sample(countries, k=random.randint(1, 3))
            country_distribution = {}
            remaining = 1.0
            for idx, country in enumerate(primary_countries):
                if idx == len(primary_countries) - 1:
                    country_distribution[country] = remaining
                else:
                    pct = random.uniform(0.2, remaining - 0.1)
                    country_distribution[country] = pct
                    remaining -= pct
            
            # Age distribution
            age_distribution = {}
            remaining = 1.0
            for idx, age_group in enumerate(age_groups):
                if idx == len(age_groups) - 1:
                    age_distribution[age_group] = remaining
                else:
                    pct = random.uniform(0.05, remaining - 0.1)
                    age_distribution[age_group] = pct
                    remaining -= pct
            
            # Gender distribution
            gender_distribution = {
                "male": random.uniform(0.3, 0.7),
                "female": 0,
                "other": random.uniform(0.01, 0.05)
            }
            gender_distribution["female"] = 1.0 - gender_distribution["male"] - gender_distribution["other"]
            
            # Select 2-4 categories from niche
            niche_tags = random.sample(NICHE_CATEGORIES[niche], k=random.randint(2, 4))
            
            creator = {
                "creator_id": creator_id,
                "user_id": str(uuid.uuid4()),
                "name": f"{niche} Creator {i+1}",
                "email": f"creator_{niche.lower()}_{i+1}@example.com",
                "niche": niche,
                "niche_tags": niche_tags,
                "bio": f"Content creator specializing in {', '.join(niche_tags)}",
                "follower_count": follower_count,
                "audience_demographics": {
                    "countries": {k: to_decimal(v) for k, v in country_distribution.items()},
                    "age_groups": {k: to_decimal(v) for k, v in age_distribution.items()},
                    "gender": {k: to_decimal(v) for k, v in gender_distribution.items()}
                },
                "portfolio_url": f"https://portfolio.example.com/{creator_id}",
                "content_style": random.choice(["educational", "entertaining", "inspirational", "review-based"]),
                "avg_engagement_rate": to_decimal(0.0),  # Will be calculated from videos
                "seed_data": True,
                "created_at": generate_past_timestamp(days_ago=random.randint(180, 730)),
                "embedding_vector": None,  # Will be generated separately
                "embedding_model_version": "titan-embed-text-v1"
            }
            
            creators.append(creator)
    
    return creators


def generate_seed_videos(creators: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Generate 40-60 videos per creator with performance distribution.
    
    Performance distribution:
    - 30% low performance
    - 50% medium performance
    - 20% high performance
    
    Args:
        creators: List of creator profiles
        
    Returns:
        List of video records
        
    Requirements: 28.2, 28.7
    """
    all_videos = []
    
    for creator in creators:
        # Generate 40-60 videos per creator
        video_count = random.randint(40, 60)
        
        videos = generate_creator_synthetic_history(
            creator_id=creator["creator_id"],
            niche=creator["niche"],
            categories=creator["niche_tags"],
            video_count=video_count
        )
        
        # Mark as seed data
        for video in videos:
            video["seed_data"] = True
        
        all_videos.extend(videos)
    
    return all_videos


def generate_seed_campaigns(count: int = 30) -> List[Dict[str, Any]]:
    """
    Generate seed brand campaigns distributed across categories.
    
    Distribution:
    - Tech brands: 8 campaigns
    - Fitness brands: 8 campaigns
    - Finance brands: 7 campaigns
    - Fashion brands: 7 campaigns
    
    Args:
        count: Total number of campaigns to generate (default: 30)
        
    Returns:
        List of campaign dictionaries
        
    Requirements: 28.3, 28.4
    """
    campaigns = []
    
    # Distribution per category
    distribution = {
        "Tech": 8,
        "Fitness": 8,
        "Finance": 7,
        "Fashion": 7
    }
    
    objectives = ["awareness", "conversion", "engagement"]
    budget_levels = {
        "low": (500, 2000),
        "medium": (2000, 10000),
        "high": (10000, 50000)
    }
    lifecycle_stages = ["emerging", "peak", "declining"]
    
    for category, campaign_count in distribution.items():
        for i in range(campaign_count):
            campaign_id = str(uuid.uuid4())
            brand_id = str(uuid.uuid4())
            
            # Select campaign type
            campaign_type = random.choice(CAMPAIGN_CATEGORIES[category])
            
            # Select budget level
            budget_level = random.choice(["low", "medium", "high"])
            budget_range = budget_levels[budget_level]
            budget = random.randint(budget_range[0], budget_range[1])
            
            # Select lifecycle stage with distribution: 40% emerging, 40% peak, 20% declining
            lifecycle_stage = random.choices(
                lifecycle_stages,
                weights=[0.4, 0.4, 0.2]
            )[0]
            
            # Generate target demographics
            countries = random.sample(["US", "UK", "CA", "AU", "IN", "DE", "FR"], k=random.randint(2, 4))
            age_groups = random.sample(["18-24", "25-34", "35-44", "45-54"], k=random.randint(2, 3))
            
            campaign = {
                "campaign_id": campaign_id,
                "brand_id": brand_id,
                "brand_name": f"{category} Brand {i+1}",
                "campaign_name": f"{campaign_type.title()} Campaign {i+1}",
                "category": category,
                "campaign_type": campaign_type,
                "objective": random.choice(objectives),
                "budget": budget,
                "budget_level": budget_level,
                "brief": f"Seeking creators to promote our {campaign_type}. Looking for authentic content that resonates with our target audience.",
                "deliverables": [
                    "1 main video (60-90 seconds)",
                    "3 social media posts",
                    "Brand mention in description"
                ],
                "target_demographics": {
                    "countries": countries,
                    "age_groups": age_groups,
                    "interests": NICHE_CATEGORIES[category][:3]
                },
                "lifecycle_stage": lifecycle_stage,
                "status": "active",
                "seed_data": True,
                "created_at": generate_past_timestamp(days_ago=random.randint(1, 30)),
                "embedding_vector": None,  # Will be generated separately
                "embedding_model_version": "titan-embed-text-v1"
            }
            
            campaigns.append(campaign)
    
    return campaigns


def generate_seed_trends(count: int = 15) -> List[Dict[str, Any]]:
    """
    Generate seed trending topics distributed across categories.
    
    Distribution:
    - Tech: 4 trends
    - Fitness: 4 trends
    - Finance: 4 trends
    - Fashion: 3 trends
    
    Args:
        count: Total number of trends to generate (default: 15)
        
    Returns:
        List of trend dictionaries
        
    Requirements: 28.5, 28.6
    """
    trends = []
    
    # Distribution per category
    distribution = {
        "Tech": 4,
        "Fitness": 4,
        "Finance": 4,
        "Fashion": 3
    }
    
    lifecycle_stages = ["emerging", "peak", "declining"]
    
    for category, trend_count in distribution.items():
        available_topics = TREND_TOPICS[category]
        
        for i in range(trend_count):
            trend_id = str(uuid.uuid4())
            
            # Select lifecycle stage with distribution: 30% emerging, 50% peak, 20% declining
            lifecycle_stage = random.choices(
                lifecycle_stages,
                weights=[0.3, 0.5, 0.2]
            )[0]
            
            # Popularity score based on lifecycle stage
            if lifecycle_stage == "emerging":
                popularity_score = random.randint(30, 60)
            elif lifecycle_stage == "peak":
                popularity_score = random.randint(70, 95)
            else:  # declining
                popularity_score = random.randint(20, 50)
            
            # Select topic
            topic = available_topics[i % len(available_topics)]
            
            # Generate target demographics
            age_groups = random.sample(["18-24", "25-34", "35-44", "45-54"], k=random.randint(2, 3))
            
            trend = {
                "trend_id": trend_id,
                "trend_name": topic,
                "category": category,
                "description": f"Trending topic about {topic} in the {category} niche",
                "popularity_score": popularity_score,
                "lifecycle_stage": lifecycle_stage,
                "target_demographics": {
                    "age_groups": age_groups,
                    "interests": [topic]
                },
                "seed_data": True,
                "created_at": generate_past_timestamp(days_ago=random.randint(1, 14)),
                "embedding_vector": None,  # Will be generated separately
                "embedding_model_version": "titan-embed-text-v1"
            }
            
            trends.append(trend)
    
    return trends


def generate_seed_assignments(
    creators: List[Dict[str, Any]],
    campaigns: List[Dict[str, Any]],
    count: int = 50
) -> List[Dict[str, Any]]:
    """
    Generate seed historical assignments with brand decisions.
    
    Distribution:
    - 80% accepted
    - 20% rejected
    
    Status distribution:
    - 60% completed
    - 25% in_progress
    - 15% pending
    
    Args:
        creators: List of creator profiles
        campaigns: List of campaigns
        count: Total number of assignments to generate (default: 50)
        
    Returns:
        List of assignment dictionaries
        
    Requirements: 28.8
    """
    assignments = []
    
    # Status distribution
    status_counts = {
        "completed": int(count * 0.6),
        "in_progress": int(count * 0.25),
        "pending": int(count * 0.15)
    }
    # Adjust to ensure we have exactly count items
    total = sum(status_counts.values())
    if total < count:
        status_counts["completed"] += (count - total)
    
    statuses = (
        ["completed"] * status_counts["completed"] +
        ["in_progress"] * status_counts["in_progress"] +
        ["pending"] * status_counts["pending"]
    )
    random.shuffle(statuses)
    
    # Brand decision distribution: 80% accepted, 20% rejected
    decision_counts = {
        "accepted": int(count * 0.8),
        "rejected": int(count * 0.2)
    }
    # Adjust to ensure we have exactly count items
    total = sum(decision_counts.values())
    if total < count:
        decision_counts["accepted"] += (count - total)
    
    decisions = (
        ["accepted"] * decision_counts["accepted"] +
        ["rejected"] * decision_counts["rejected"]
    )
    random.shuffle(decisions)
    
    for i in range(count):
        assignment_id = str(uuid.uuid4())
        
        # Randomly select creator and campaign
        creator = random.choice(creators)
        campaign = random.choice(campaigns)
        
        status = statuses[i]
        brand_decision = decisions[i]
        
        # Generate timestamps based on status
        created_days_ago = random.randint(10, 90)
        created_at = generate_past_timestamp(days_ago=created_days_ago)
        
        # Deadline is 7-14 days after creation
        deadline_days = random.randint(7, 14)
        deadline = generate_past_timestamp(days_ago=max(0, created_days_ago - deadline_days))
        
        assignment = {
            "assignment_id": assignment_id,
            "campaign_id": campaign["campaign_id"],
            "creator_id": creator["creator_id"],
            "brand_id": campaign["brand_id"],
            "brief": campaign["brief"],
            "deliverables": campaign["deliverables"],
            "deadline": deadline,
            "status": status,
            "brand_decision": brand_decision,
            "feedback": "Great collaboration!" if brand_decision == "accepted" else "Not the right fit",
            "seed_data": True,
            "created_at": created_at
        }
        
        # Add timestamps based on status
        if status in ["in_progress", "completed"]:
            assignment["accepted_at"] = generate_past_timestamp(
                days_ago=created_days_ago - random.randint(1, 3)
            )
        
        if status == "completed":
            assignment["submitted_at"] = generate_past_timestamp(
                days_ago=created_days_ago - random.randint(5, 10)
            )
            assignment["completed_at"] = generate_past_timestamp(
                days_ago=created_days_ago - random.randint(7, 12)
            )
        
        assignments.append(assignment)
    
    return assignments


def generate_all_seed_data() -> Dict[str, List[Dict[str, Any]]]:
    """
    Generate complete seed data for platform initialization.
    
    This function generates:
    - 100 creator profiles (25 per niche)
    - 4000+ synthetic videos (40-60 per creator)
    - 30 campaigns (distributed across categories)
    - 15 trends (distributed across categories)
    - 50 historical assignments (80% accepted, 20% rejected)
    
    Returns:
        Dictionary containing all seed data:
        {
            "creators": [...],
            "videos": [...],
            "campaigns": [...],
            "trends": [...],
            "assignments": [...]
        }
        
    Requirements: 28.1, 28.2, 28.3, 28.4, 28.5, 28.6, 28.7, 28.8, 28.9, 28.10, 28.11
    """
    print("Generating seed creators...")
    creators = generate_seed_creators(count=100)
    
    print(f"Generated {len(creators)} creators")
    print("Generating seed videos...")
    videos = generate_seed_videos(creators)
    
    print(f"Generated {len(videos)} videos")
    print("Generating seed campaigns...")
    campaigns = generate_seed_campaigns(count=30)
    
    print(f"Generated {len(campaigns)} campaigns")
    print("Generating seed trends...")
    trends = generate_seed_trends(count=15)
    
    print(f"Generated {len(trends)} trends")
    print("Generating seed assignments...")
    assignments = generate_seed_assignments(creators, campaigns, count=50)
    
    print(f"Generated {len(assignments)} assignments")
    
    return {
        "creators": creators,
        "videos": videos,
        "campaigns": campaigns,
        "trends": trends,
        "assignments": assignments
    }
