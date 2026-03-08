"""
Creator Profile Service

This module provides functions for creating and managing creator profiles,
including profile creation, updates, synthetic data generation, and embedding generation.

Requirements: 1.2, 1.5, 1.6, 2.4, 2.5
"""
from typing import Dict, Any, Optional
from datetime import datetime
import uuid

from .config import settings
from .logger import get_logger
from .error_handling import ValidationError
from .dynamodb_utils import db_client
from .embedding_service import generate_profile_embedding, get_embedding_model_version
from .synthetic_data_generator import generate_creator_synthetic_history

logger = get_logger(__name__)


class CreatorProfileService:
    """Service for managing creator profiles and related data."""
    
    def __init__(self):
        """Initialize the creator profile service."""
        self.creators_table = settings.creators_table
        self.videos_table = settings.creator_videos_table
        self.category_performance_table = settings.creator_category_performance_table
    
    def create_creator_profile(self, user_id: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create creator profile with onboarding data.
        
        This function:
        1. Validates and stores profile in Creators table
        2. Generates embedding vector for the profile
        3. Triggers synthetic data generation (30-50 videos)
        4. Updates category performance aggregates
        
        Args:
            user_id: Cognito user ID (UUID)
            profile_data: Dictionary containing:
                - name: Creator's full name (required)
                - email: Creator's email (required)
                - niche: Content niche (required) - Tech, Fitness, Finance, Fashion
                - niche_tags: List of specific categories (required)
                - bio: Creator biography (required)
                - content_style: Content style descriptor (required)
                - follower_count: Number of followers (required)
                - audience_demographics: Audience info (required)
                    - countries: Dict of country codes to percentages
                    - age_groups: Dict of age groups to percentages
                    - gender: Dict of gender to percentages
                - portfolio_url: Optional portfolio URL
        
        Returns:
            Complete creator profile with:
                - creator_id: Generated UUID
                - user_id: Cognito user ID
                - All profile fields
                - embedding_vector: 1536-dimensional vector
                - embedding_model_version: Model version identifier
                - avg_engagement_rate: Calculated from synthetic videos
                - created_at: ISO 8601 timestamp
                - synthetic_video_count: Number of synthetic videos generated
        
        Raises:
            ValidationError: If required fields are missing or invalid
        
        Requirements: 1.2, 1.5, 1.6
        """
        logger.info(f"Creating creator profile for user: {user_id}")
        
        # Validate required fields (except niche_tags which needs special handling)
        required_fields = [
            'name', 'email', 'niche', 'bio', 
            'content_style', 'follower_count', 'audience_demographics'
        ]
        for field in required_fields:
            if field not in profile_data or not profile_data[field]:
                raise ValidationError(f"Missing required field: {field}")
        
        # Validate niche_tags separately (must be non-empty list)
        if 'niche_tags' not in profile_data:
            raise ValidationError("Missing required field: niche_tags")
        if not isinstance(profile_data['niche_tags'], list) or len(profile_data['niche_tags']) == 0:
            raise ValidationError("niche_tags must be a non-empty list")
        
        # Validate niche
        valid_niches = ['Tech', 'Fitness', 'Finance', 'Fashion']
        if profile_data['niche'] not in valid_niches:
            raise ValidationError(
                f"Invalid niche: {profile_data['niche']}. Must be one of {valid_niches}"
            )
        
        # Validate audience_demographics structure
        demographics = profile_data['audience_demographics']
        required_demo_fields = ['countries', 'age_groups', 'gender']
        for field in required_demo_fields:
            if field not in demographics:
                raise ValidationError(f"Missing required demographics field: {field}")
        
        # Generate creator ID
        creator_id = str(uuid.uuid4())
        
        # Build creator profile
        creator_profile = {
            'creator_id': creator_id,
            'user_id': user_id,
            'name': profile_data['name'],
            'email': profile_data['email'],
            'niche': profile_data['niche'],
            'niche_tags': profile_data['niche_tags'],
            'bio': profile_data['bio'],
            'content_style': profile_data['content_style'],
            'follower_count': int(profile_data['follower_count']),
            'audience_demographics': demographics,
            'portfolio_url': profile_data.get('portfolio_url', ''),
            'avg_engagement_rate': 0.0,  # Will be calculated from synthetic videos
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'updated_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        # Generate embedding vector for profile
        logger.info(f"Generating embedding vector for creator: {creator_id}")
        try:
            embedding_vector = generate_profile_embedding(creator_profile)
            creator_profile['embedding_vector'] = embedding_vector
            creator_profile['embedding_model_version'] = get_embedding_model_version()
            logger.info(
                f"Embedding generated successfully",
                creator_id=creator_id,
                embedding_dimensions=len(embedding_vector)
            )
        except Exception as e:
            logger.error(f"Failed to generate embedding: {str(e)}")
            raise ValidationError(f"Failed to generate profile embedding: {str(e)}")
        
        # Store profile in DynamoDB
        logger.info(f"Storing creator profile in DynamoDB: {creator_id}")
        success = db_client.put_item(self.creators_table, creator_profile)
        if not success:
            raise ValidationError("Failed to store creator profile in database")
        
        # Trigger synthetic data generation
        logger.info(f"Generating synthetic video history for creator: {creator_id}")
        try:
            synthetic_videos = self._generate_and_store_synthetic_videos(
                creator_id=creator_id,
                niche=profile_data['niche'],
                categories=profile_data['niche_tags']
            )
            logger.info(
                f"Synthetic videos generated",
                creator_id=creator_id,
                video_count=len(synthetic_videos)
            )
            creator_profile['synthetic_video_count'] = len(synthetic_videos)
        except Exception as e:
            logger.error(f"Failed to generate synthetic videos: {str(e)}")
            # Don't fail profile creation if synthetic data generation fails
            creator_profile['synthetic_video_count'] = 0
        
        # Calculate and update average engagement rate
        try:
            avg_engagement = self._calculate_avg_engagement(creator_id)
            creator_profile['avg_engagement_rate'] = avg_engagement
            
            # Update profile with calculated engagement rate
            db_client.update_item(
                table_name=self.creators_table,
                key={'creator_id': creator_id},
                update_expression='SET avg_engagement_rate = :rate, updated_at = :updated',
                expression_attribute_values={
                    ':rate': avg_engagement,
                    ':updated': datetime.utcnow().isoformat() + 'Z'
                }
            )
            logger.info(
                f"Average engagement rate calculated",
                creator_id=creator_id,
                avg_engagement_rate=avg_engagement
            )
        except Exception as e:
            logger.error(f"Failed to calculate engagement rate: {str(e)}")
        
        logger.info(f"Creator profile created successfully: {creator_id}")
        return creator_profile
    
    def update_profile(self, creator_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update creator profile fields.
        
        Allows updating mutable fields like bio, content_style, portfolio_url,
        follower_count, and audience_demographics. Regenerates embedding if
        semantic fields are updated.
        
        Args:
            creator_id: Creator UUID
            updates: Dictionary of fields to update
                Allowed fields:
                - bio: Creator biography
                - content_style: Content style descriptor
                - portfolio_url: Portfolio URL
                - follower_count: Number of followers
                - audience_demographics: Audience info
                - niche_tags: List of specific categories
        
        Returns:
            Updated creator profile
        
        Raises:
            ValidationError: If creator not found or invalid updates
        
        Requirements: 1.2
        """
        logger.info(f"Updating creator profile: {creator_id}")
        
        # Retrieve existing profile
        existing_profile = db_client.get_item(
            table_name=self.creators_table,
            key={'creator_id': creator_id}
        )
        
        if not existing_profile:
            raise ValidationError(f"Creator not found: {creator_id}")
        
        # Define allowed update fields
        allowed_fields = [
            'bio', 'content_style', 'portfolio_url', 
            'follower_count', 'audience_demographics', 'niche_tags'
        ]
        
        # Filter updates to only allowed fields
        filtered_updates = {
            k: v for k, v in updates.items() 
            if k in allowed_fields
        }
        
        if not filtered_updates:
            raise ValidationError("No valid fields to update")
        
        # Check if semantic fields are being updated (requires embedding regeneration)
        semantic_fields = ['bio', 'content_style', 'niche_tags']
        needs_embedding_update = any(field in filtered_updates for field in semantic_fields)
        
        # Build update expression
        update_parts = []
        expression_values = {}
        
        for field, value in filtered_updates.items():
            update_parts.append(f"{field} = :{field}")
            expression_values[f":{field}"] = value
        
        # Add updated_at timestamp
        update_parts.append("updated_at = :updated")
        expression_values[':updated'] = datetime.utcnow().isoformat() + 'Z'
        
        # Regenerate embedding if semantic fields changed
        if needs_embedding_update:
            logger.info(f"Regenerating embedding for updated profile: {creator_id}")
            
            # Create temporary profile with updates for embedding generation
            temp_profile = existing_profile.copy()
            temp_profile.update(filtered_updates)
            
            try:
                new_embedding = generate_profile_embedding(temp_profile)
                update_parts.append("embedding_vector = :embedding")
                update_parts.append("embedding_model_version = :version")
                expression_values[':embedding'] = new_embedding
                expression_values[':version'] = get_embedding_model_version()
                logger.info(f"Embedding regenerated successfully: {creator_id}")
            except Exception as e:
                logger.error(f"Failed to regenerate embedding: {str(e)}")
                raise ValidationError(f"Failed to regenerate embedding: {str(e)}")
        
        # Execute update
        update_expression = "SET " + ", ".join(update_parts)
        
        success = db_client.update_item(
            table_name=self.creators_table,
            key={'creator_id': creator_id},
            update_expression=update_expression,
            expression_attribute_values=expression_values
        )
        
        if not success:
            raise ValidationError("Failed to update creator profile")
        
        # Retrieve and return updated profile
        updated_profile = db_client.get_item(
            table_name=self.creators_table,
            key={'creator_id': creator_id}
        )
        
        logger.info(f"Creator profile updated successfully: {creator_id}")
        return updated_profile
    
    def get_profile(self, creator_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve creator profile by ID.
        
        Args:
            creator_id: Creator UUID
        
        Returns:
            Creator profile or None if not found
        """
        logger.info(f"Retrieving creator profile: {creator_id}")
        
        profile = db_client.get_item(
            table_name=self.creators_table,
            key={'creator_id': creator_id}
        )
        
        if profile:
            logger.info(f"Creator profile retrieved: {creator_id}")
        else:
            logger.warning(f"Creator profile not found: {creator_id}")
        
        return profile
    
    def get_profile_by_user_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve creator profile by Cognito user ID.
        
        Args:
            user_id: Cognito user UUID
        
        Returns:
            Creator profile or None if not found
        """
        logger.info(f"Retrieving creator profile by user_id: {user_id}")
        
        # Query using GSI on user_id
        profiles = db_client.query(
            table_name=self.creators_table,
            key_condition_expression='user_id = :user_id',
            expression_attribute_values={':user_id': user_id},
            index_name='user_id-index',
            limit=1
        )
        
        if profiles:
            logger.info(f"Creator profile found for user: {user_id}")
            return profiles[0]
        else:
            logger.warning(f"Creator profile not found for user: {user_id}")
            return None
    
    def calculate_creator_history_depth_score(self, creator_id: str) -> float:
        """
        Calculate confidence score based on real vs synthetic data ratio.
        
        The history depth score represents how much real (non-synthetic) data
        the creator has. It's used as a confidence adjustment factor in match scoring.
        
        Formula: real_count / (real_count + synthetic_count)
        
        Args:
            creator_id: Creator UUID
        
        Returns:
            History depth score between 0.0 and 1.0
            - 0.0: All synthetic data (new creator)
            - 1.0: All real data (established creator)
        
        Requirements: 2.4, 2.5
        """
        logger.info(f"Calculating history depth score for creator: {creator_id}")
        
        # Query all videos for creator
        videos = db_client.query(
            table_name=self.videos_table,
            key_condition_expression='creator_id = :creator_id',
            expression_attribute_values={':creator_id': creator_id}
        )
        
        if not videos:
            logger.warning(f"No videos found for creator: {creator_id}")
            return 0.0
        
        # Count real vs synthetic videos
        real_count = sum(1 for video in videos if not video.get('synthetic_data', False))
        synthetic_count = sum(1 for video in videos if video.get('synthetic_data', False))
        
        total_count = real_count + synthetic_count
        
        if total_count == 0:
            return 0.0
        
        # Calculate ratio
        history_depth_score = real_count / total_count
        
        logger.info(
            f"History depth score calculated",
            creator_id=creator_id,
            real_count=real_count,
            synthetic_count=synthetic_count,
            score=history_depth_score
        )
        
        return round(history_depth_score, 3)
    
    def _generate_and_store_synthetic_videos(
        self,
        creator_id: str,
        niche: str,
        categories: list
    ) -> list:
        """
        Generate synthetic video history and store in database.
        
        Args:
            creator_id: Creator UUID
            niche: Content niche
            categories: List of categories within niche
        
        Returns:
            List of generated video records
        
        Requirements: 1.3, 2.1, 2.2, 2.6
        """
        # Generate synthetic videos (30-50)
        synthetic_videos = generate_creator_synthetic_history(
            creator_id=creator_id,
            niche=niche,
            categories=categories
        )
        
        # Store videos in DynamoDB
        if synthetic_videos:
            success = db_client.batch_write(self.videos_table, synthetic_videos)
            if not success:
                logger.error(f"Failed to store synthetic videos for creator: {creator_id}")
                raise ValidationError("Failed to store synthetic videos")
        
        # Update category performance aggregates
        self._update_category_performance(creator_id, synthetic_videos)
        
        return synthetic_videos
    
    def _update_category_performance(self, creator_id: str, videos: list) -> None:
        """
        Update Creator_Category_Performance table with aggregated statistics.
        
        Args:
            creator_id: Creator UUID
            videos: List of video records
        
        Requirements: 2.7
        """
        # Group videos by category
        category_stats = {}
        
        for video in videos:
            category = video['category']
            
            if category not in category_stats:
                category_stats[category] = {
                    'videos': [],
                    'total_views': 0,
                    'total_engagement': 0.0,
                    'count': 0
                }
            
            category_stats[category]['videos'].append(video)
            category_stats[category]['total_views'] += video['views']
            category_stats[category]['total_engagement'] += video['engagement_rate']
            category_stats[category]['count'] += 1
        
        # Calculate aggregates and store
        for category, stats in category_stats.items():
            avg_views = stats['total_views'] / stats['count']
            avg_engagement = stats['total_engagement'] / stats['count']
            
            performance_record = {
                'creator_id': creator_id,
                'category': category,
                'video_count': stats['count'],
                'avg_views': int(avg_views),
                'avg_engagement_rate': round(avg_engagement, 4),
                'updated_at': datetime.utcnow().isoformat() + 'Z'
            }
            
            db_client.put_item(self.category_performance_table, performance_record)
            
            logger.info(
                f"Category performance updated",
                creator_id=creator_id,
                category=category,
                video_count=stats['count'],
                avg_engagement=avg_engagement
            )
    
    def _calculate_avg_engagement(self, creator_id: str) -> float:
        """
        Calculate average engagement rate across all videos.
        
        Args:
            creator_id: Creator UUID
        
        Returns:
            Average engagement rate
        """
        videos = db_client.query(
            table_name=self.videos_table,
            key_condition_expression='creator_id = :creator_id',
            expression_attribute_values={':creator_id': creator_id}
        )
        
        if not videos:
            return 0.0
        
        total_engagement = sum(video.get('engagement_rate', 0.0) for video in videos)
        avg_engagement = total_engagement / len(videos)
        
        return round(avg_engagement, 4)


# Global service instance (lazy initialization)
_creator_profile_service_instance = None


def get_creator_profile_service() -> CreatorProfileService:
    """
    Get or create the global creator profile service instance.
    
    Returns:
        CreatorProfileService instance
    """
    global _creator_profile_service_instance
    if _creator_profile_service_instance is None:
        _creator_profile_service_instance = CreatorProfileService()
    return _creator_profile_service_instance
