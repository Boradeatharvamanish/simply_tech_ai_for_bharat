"""
Configuration module for environment variables and AWS resource names.
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # AWS Configuration
    aws_region: str = "ap-south-1"
    aws_account_id: Optional[str] = None
    
    # DynamoDB Table Names
    creators_table: str = "creator-brand-platform-creators"
    brands_table: str = "creator-brand-platform-brands"
    creator_videos_table: str = "creator-brand-platform-creator-videos"
    creator_category_performance_table: str = "creator-brand-platform-creator-category-performance"
    brand_campaigns_table: str = "creator-brand-platform-campaigns"
    campaign_match_scores_table: str = "creator-brand-platform-matches"
    outreach_records_table: str = "creator-brand-platform-outreach"
    brand_assignments_table: str = "creator-brand-platform-assignments"
    content_ideas_table: str = "creator-brand-platform-content"
    trend_engine_table: str = "creator-brand-platform-trends"
    notifications_table: str = "creator-brand-platform-notifications"
    
    # S3 Buckets
    video_storage_bucket: str = "creator-brand-platform-videos-818811142258"
    audio_storage_bucket: str = "creator-brand-platform-audio-818811142258"
    ml_models_bucket: str = "creator-brand-platform-models-818811142258"
    
    # AWS Bedrock Configuration
    bedrock_region: str = "us-east-1"
    claude_model_id: str = "anthropic.claude-3-haiku-20240307-v1:0"
    titan_embeddings_model_id: str = "amazon.titan-embed-text-v1"
    embedding_model_version: str = "titan-embed-v1"
    
    # AWS Cognito
    cognito_user_pool_id: Optional[str] = None
    cognito_client_id: Optional[str] = None
    
    # API Configuration
    api_gateway_url: Optional[str] = None
    cors_origins: str = "*"
    
    # Application Settings
    environment: str = "development"
    log_level: str = "INFO"
    
    # Cache TTL (seconds)
    match_score_ttl: int = 86400  # 24 hours
    outreach_cache_ttl: int = 604800  # 7 days
    
    # Performance Thresholds
    match_score_threshold: float = 0.6
    high_match_notification_threshold: float = 0.7
    
    # Synthetic Data Configuration
    synthetic_video_count_min: int = 30
    synthetic_video_count_max: int = 50
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_table_name(table_key: str) -> str:
    """
    Get DynamoDB table name by key.
    
    Args:
        table_key: Key for the table (e.g., 'creators', 'campaigns')
    
    Returns:
        Full table name
    """
    table_map = {
        "creators": settings.creators_table,
        "brands": settings.brands_table,
        "creator_videos": settings.creator_videos_table,
        "creator_category_performance": settings.creator_category_performance_table,
        "brand_campaigns": settings.brand_campaigns_table,
        "campaign_match_scores": settings.campaign_match_scores_table,
        "outreach_records": settings.outreach_records_table,
        "brand_assignments": settings.brand_assignments_table,
        "content_ideas": settings.content_ideas_table,
        "trend_engine": settings.trend_engine_table,
        "notifications": settings.notifications_table,
    }
    return table_map.get(table_key, table_key)


def get_bucket_name(bucket_key: str) -> str:
    """
    Get S3 bucket name by key.
    
    Args:
        bucket_key: Key for the bucket (e.g., 'videos', 'audio', 'models')
    
    Returns:
        Full bucket name
    """
    bucket_map = {
        "videos": settings.video_storage_bucket,
        "audio": settings.audio_storage_bucket,
        "models": settings.ml_models_bucket,
    }
    return bucket_map.get(bucket_key, bucket_key)
