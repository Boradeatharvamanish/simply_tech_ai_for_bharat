"""
Campaign Simulation Lambda Handler

This Lambda function is triggered by EventBridge every 6 hours to:
1. Update campaign lifecycle stages
2. Create new campaigns to maintain minimum active count
3. Archive expired campaigns
4. Trigger lifecycle notifications
"""
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List
from src.shared.config import settings, get_table_name
from src.shared.dynamodb_utils import db_client
from src.shared.embedding_service import generate_campaign_embedding, get_embedding_model_version
from src.shared.logger import get_logger

logger = get_logger(__name__)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for campaign simulation.
    
    Triggered by EventBridge scheduler every 6 hours.
    
    Args:
        event: EventBridge event (empty dict for scheduled events)
        context: Lambda context
    
    Returns:
        Response with simulation results
    """
    logger.info("Campaign simulation started", event_source="EventBridge")
    
    try:
        # Run campaign simulation
        result = run_campaign_simulation()
        
        logger.info(
            "Campaign simulation completed",
            campaigns_updated=result.get("campaigns_updated", 0),
            campaigns_created=result.get("campaigns_created", 0),
            campaigns_archived=result.get("campaigns_archived", 0)
        )
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Campaign simulation completed successfully",
                "result": result
            })
        }
    
    except Exception as e:
        logger.error(f"Campaign simulation failed: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "Campaign simulation failed",
                "message": str(e)
            })
        }


def run_campaign_simulation() -> Dict[str, Any]:
    """
    Run complete campaign simulation workflow.
    
    Returns:
        Dictionary with simulation results
    """
    campaigns_table = get_table_name("brand_campaigns")
    
    # Get all active campaigns
    active_campaigns = get_active_campaigns()
    
    # Update lifecycle stages
    campaigns_updated = 0
    campaigns_archived = 0
    
    for campaign in active_campaigns:
        updated = update_campaign_lifecycle(campaign)
        if updated:
            if campaign.get("lifecycle_stage") == "expired":
                campaigns_archived += 1
            else:
                campaigns_updated += 1
    
    # Check if we need to create new campaigns
    remaining_active = len([c for c in active_campaigns if c.get("lifecycle_stage") != "expired"])
    campaigns_created = 0
    
    if remaining_active < 10:
        campaigns_to_create = 10 - remaining_active
        logger.info(f"Creating {campaigns_to_create} new campaigns to maintain minimum count")
        
        # Distribute across categories
        categories = ["Tech", "Fitness", "Finance", "Fashion"]
        for i in range(campaigns_to_create):
            category = categories[i % len(categories)]
            campaign = create_simulated_campaign(category)
            if campaign:
                campaigns_created += 1
    
    return {
        "campaigns_updated": campaigns_updated,
        "campaigns_created": campaigns_created,
        "campaigns_archived": campaigns_archived,
        "total_active": remaining_active + campaigns_created
    }


def get_active_campaigns() -> List[Dict[str, Any]]:
    """
    Get all campaigns (including expired for lifecycle updates).
    
    Returns:
        List of campaign dictionaries
    """
    campaigns_table = get_table_name("brand_campaigns")
    
    # Scan all campaigns
    campaigns = db_client.scan(campaigns_table)
    
    logger.info(f"Retrieved {len(campaigns)} campaigns from database")
    
    return campaigns


def update_campaign_lifecycle(campaign: Dict[str, Any]) -> bool:
    """
    Update campaign lifecycle stage based on time elapsed.
    
    Lifecycle stages:
    - emerging: days 1-3
    - peak: days 4-10
    - declining: days 11-14
    - expired: after day 14
    
    Args:
        campaign: Campaign dictionary
    
    Returns:
        True if campaign was updated, False otherwise
    """
    campaigns_table = get_table_name("brand_campaigns")
    
    # Get current lifecycle stage
    current_stage = campaign.get("lifecycle_stage", "emerging")
    
    # Skip if already expired
    if current_stage == "expired":
        return False
    
    # Calculate days since creation
    created_at = campaign.get("created_at")
    if not created_at:
        logger.warning(f"Campaign {campaign.get('campaign_id')} missing created_at timestamp")
        return False
    
    # Parse timestamp
    if isinstance(created_at, str):
        created_date = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
    else:
        created_date = datetime.fromtimestamp(created_at)
    
    days_elapsed = (datetime.now() - created_date).days
    
    # Determine new stage
    new_stage = None
    if days_elapsed <= 3:
        new_stage = "emerging"
    elif days_elapsed <= 10:
        new_stage = "peak"
    elif days_elapsed <= 14:
        new_stage = "declining"
    else:
        new_stage = "expired"
    
    # Update if stage changed
    if new_stage != current_stage:
        logger.info(
            f"Transitioning campaign {campaign.get('campaign_id')} from {current_stage} to {new_stage}",
            days_elapsed=days_elapsed
        )
        
        # Update in database
        db_client.update_item(
            campaigns_table,
            key={"campaign_id": campaign["campaign_id"]},
            update_expression="SET lifecycle_stage = :stage, updated_at = :updated",
            expression_attribute_values={
                ":stage": new_stage,
                ":updated": datetime.now().isoformat()
            }
        )
        
        # TODO: Trigger lifecycle notifications (Task 10.4)
        # if new_stage in ["peak", "declining"]:
        #     trigger_lifecycle_notification(campaign, new_stage)
        
        return True
    
    return False


def create_simulated_campaign(category: str) -> Dict[str, Any]:
    """
    Create a realistic simulated campaign in the specified category.
    
    Args:
        category: Campaign category (Tech, Fitness, Finance, Fashion)
    
    Returns:
        Created campaign dictionary
    """
    campaigns_table = get_table_name("brand_campaigns")
    
    # Generate campaign ID
    import uuid
    campaign_id = f"campaign_{uuid.uuid4().hex[:12]}"
    
    # Generate campaign details based on category
    campaign_data = generate_campaign_data(category)
    
    # Create campaign object
    campaign = {
        "campaign_id": campaign_id,
        "brand_name": campaign_data["brand_name"],
        "campaign_name": campaign_data["campaign_name"],
        "category": category,
        "objective": campaign_data["objective"],
        "target_demographics": campaign_data["target_demographics"],
        "budget_tier": campaign_data["budget_tier"],
        "brief": campaign_data["brief"],
        "deliverables": campaign_data["deliverables"],
        "lifecycle_stage": "emerging",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "status": "active"
    }
    
    # Generate embedding vector
    try:
        campaign["embedding_vector"] = generate_campaign_embedding(campaign)
        campaign["embedding_model_version"] = get_embedding_model_version()
    except Exception as e:
        logger.error(f"Failed to generate embedding for campaign: {str(e)}")
        # Continue without embedding - matching will skip this campaign
        campaign["embedding_vector"] = []
        campaign["embedding_model_version"] = get_embedding_model_version()
    
    # Store in database
    success = db_client.put_item(campaigns_table, campaign)
    
    if success:
        logger.info(
            f"Created simulated campaign: {campaign_id}",
            category=category,
            brand=campaign_data["brand_name"]
        )
        return campaign
    else:
        logger.error(f"Failed to store campaign {campaign_id}")
        return None


def generate_campaign_data(category: str) -> Dict[str, Any]:
    """
    Generate realistic campaign data for the specified category.
    
    Args:
        category: Campaign category
    
    Returns:
        Dictionary with campaign details
    """
    import random
    
    # Category-specific data
    campaign_templates = {
        "Tech": {
            "brands": ["TechCorp", "GadgetPro", "InnovateTech", "SmartDevices", "FutureTech"],
            "campaigns": [
                "Smartphone Launch Campaign",
                "Laptop Review Series",
                "AI Tool Showcase",
                "Gaming Peripheral Launch",
                "Software Product Demo"
            ],
            "briefs": [
                "Launch our new flagship smartphone with focus on camera features and AI capabilities",
                "Showcase our latest laptop lineup targeting creative professionals and developers",
                "Demonstrate AI-powered productivity tools for modern workflows",
                "Promote new gaming peripherals with focus on performance and RGB features",
                "Create tutorial content for our new software product targeting beginners"
            ]
        },
        "Fitness": {
            "brands": ["FitLife", "HealthPlus", "ActiveGear", "WellnessHub", "PowerFit"],
            "campaigns": [
                "Supplement Launch Campaign",
                "Workout Equipment Showcase",
                "Fitness App Promotion",
                "Nutrition Challenge Series",
                "Yoga Gear Collection"
            ],
            "briefs": [
                "Promote our new protein supplement line with focus on natural ingredients",
                "Showcase home workout equipment for busy professionals",
                "Drive app downloads for our new fitness tracking platform",
                "Launch 30-day nutrition challenge with meal prep content",
                "Feature our new yoga gear collection targeting beginners"
            ]
        },
        "Finance": {
            "brands": ["InvestSmart", "FinanceHub", "WealthBuilder", "MoneyWise", "CryptoTrade"],
            "campaigns": [
                "Investment Platform Launch",
                "Banking App Promotion",
                "Financial Education Series",
                "Crypto Trading Platform",
                "Budgeting Tool Showcase"
            ],
            "briefs": [
                "Promote our new investment platform with focus on beginner-friendly features",
                "Drive sign-ups for our mobile banking app targeting millennials",
                "Create educational content about personal finance and investing basics",
                "Showcase our crypto trading platform with focus on security features",
                "Demonstrate budgeting tools and money-saving strategies"
            ]
        },
        "Fashion": {
            "brands": ["StyleHub", "TrendSetter", "UrbanWear", "ChicCollection", "ModernFashion"],
            "campaigns": [
                "Clothing Line Launch",
                "Beauty Product Showcase",
                "Sustainable Fashion Series",
                "Accessory Collection",
                "Seasonal Style Guide"
            ],
            "briefs": [
                "Launch our new clothing line with focus on sustainable materials",
                "Showcase our beauty product range targeting young professionals",
                "Create content about sustainable fashion and ethical brands",
                "Feature our new accessory collection with styling tips",
                "Produce seasonal style guides with outfit inspiration"
            ]
        }
    }
    
    template = campaign_templates.get(category, campaign_templates["Tech"])
    
    # Select random elements
    brand_name = random.choice(template["brands"])
    campaign_name = random.choice(template["campaigns"])
    brief = random.choice(template["briefs"])
    
    # Generate objective
    objective = random.choice(["awareness", "conversion", "engagement"])
    
    # Generate budget tier
    budget_tier = random.choice(["low", "medium", "high"])
    
    # Generate target demographics
    target_demographics = {
        "countries": random.sample(["US", "UK", "CA", "AU", "DE", "FR"], k=random.randint(2, 4)),
        "age_groups": random.sample(["18-24", "25-34", "35-44", "45-54"], k=random.randint(1, 3)),
        "gender": random.choice(["all", "male", "female"]),
        "interests": generate_interests_for_category(category)
    }
    
    # Generate deliverables
    deliverables = [
        f"1 main video (60-90 seconds)",
        f"3 short-form clips (15-30 seconds each)",
        f"Brand mention in video description",
        f"Link to product in pinned comment"
    ]
    
    return {
        "brand_name": brand_name,
        "campaign_name": campaign_name,
        "objective": objective,
        "budget_tier": budget_tier,
        "brief": brief,
        "target_demographics": target_demographics,
        "deliverables": deliverables
    }


def generate_interests_for_category(category: str) -> List[str]:
    """
    Generate relevant interests for a campaign category.
    
    Args:
        category: Campaign category
    
    Returns:
        List of interest tags
    """
    import random
    
    interests_by_category = {
        "Tech": ["technology", "gadgets", "smartphones", "gaming", "software", "AI", "productivity"],
        "Fitness": ["fitness", "health", "workout", "nutrition", "wellness", "yoga", "sports"],
        "Finance": ["finance", "investing", "crypto", "business", "entrepreneurship", "money"],
        "Fashion": ["fashion", "style", "beauty", "lifestyle", "travel", "home decor"]
    }
    
    available_interests = interests_by_category.get(category, interests_by_category["Tech"])
    return random.sample(available_interests, k=random.randint(3, 5))
