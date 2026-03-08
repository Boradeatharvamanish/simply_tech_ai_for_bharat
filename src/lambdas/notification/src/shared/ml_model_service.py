"""
ML Model Service for performance prediction.

This module provides ML model loading and inference for:
- Pre-production performance prediction from script features
- Post-production performance prediction from video analysis
- Model versioning and confidence interval calculation
"""
import boto3
import pickle
import numpy as np
import math
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime
import os
import tempfile

from src.shared.logger import get_logger
from src.shared.config import settings
from src.shared.error_handling import ExternalServiceError

logger = get_logger(__name__)


class MLModelService:
    """Service for ML model operations."""
    
    def __init__(self):
        """Initialize ML model service."""
        self.s3_client = boto3.client('s3')
        self.model_cache = {}  # Cache loaded models in memory
        self.model_bucket = settings.ml_models_bucket
        
    
    def train_pre_production_model(self) -> Dict[str, Any]:
        """
        Train ML model for pre-production predictions.
        
        Queries Creator_Videos for training data, prepares features,
        trains a Random Forest model, evaluates performance, and saves to S3.
        
        Returns:
            Dictionary with training metrics (model_version, mae, r2, sample counts)
        
        Requirements: 20.1, 20.2, 20.3, 20.5
        """
        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.model_selection import train_test_split
            from sklearn.metrics import mean_absolute_error, r2_score
            from sklearn.multioutput import MultiOutputRegressor
        except ImportError:
            raise ImportError(
                "scikit-learn is required for model training. "
                "Install with: pip install scikit-learn"
            )
        
        logger.info("Starting pre-production model training")
        
        # 1. Load data from Creator_Videos table
        from src.shared.dynamodb_utils import db_client
        from src.shared.config import settings
        
        logger.info("Querying Creator_Videos for training data")
        videos = db_client.scan(table_name=settings.creator_videos_table)
        
        logger.info(f"Retrieved {len(videos)} videos from database")
        
        # 2. Filter for videos with pre-production features
        videos_with_features = [
            v for v in videos
            if all(k in v for k in ['hook_score', 'views', 'engagement_rate', 'retention_rate', 'ctr'])
        ]
        
        logger.info(f"Filtered to {len(videos_with_features)} videos with complete features")
        
        if len(videos_with_features) < 100:
            raise ValueError(
                f"Insufficient training data: {len(videos_with_features)} videos. "
                "Need at least 100 videos with pre-production features."
            )
        
        # 3. Prepare feature matrix X and target vector y
        X = []
        y = []
        sample_weights = []
        
        for video in videos_with_features:
            # Extract features (15 features as per design)
            features = self._extract_training_features_pre_production(video)
            X.append(features)
            
            # Extract targets (4 targets: views, engagement, retention, ctr)
            views = video.get('views', 0)
            targets = [
                math.log10(max(views, 1)),  # Log-transform views to handle scale
                float(video.get('engagement_rate', 0)),
                float(video.get('retention_rate', 0)),
                float(video.get('ctr', 0))
            ]
            y.append(targets)
            
            # Apply sample weights (real data weighted 2x higher than synthetic)
            is_synthetic = video.get('synthetic_data', False)
            weight = 1.0 if is_synthetic else 2.0
            sample_weights.append(weight)
        
        X = np.array(X)
        y = np.array(y)
        sample_weights = np.array(sample_weights)
        
        logger.info(
            f"Prepared training data: X shape={X.shape}, y shape={y.shape}",
            real_videos=int(np.sum(sample_weights == 2.0)),
            synthetic_videos=int(np.sum(sample_weights == 1.0))
        )
        
        # 4. Train/validation split (80/20)
        X_train, X_val, y_train, y_val, w_train, w_val = train_test_split(
            X, y, sample_weights,
            test_size=0.2,
            random_state=42
        )
        
        logger.info(
            f"Split data: train={len(X_train)}, validation={len(X_val)}"
        )
        
        # 5. Train Random Forest model
        logger.info("Training Random Forest model...")
        
        # Use MultiOutputRegressor to handle multiple targets
        base_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1  # Use all CPU cores
        )
        
        model = MultiOutputRegressor(base_model)
        model.fit(X_train, y_train, sample_weight=w_train)
        
        logger.info("Model training completed")
        
        # 6. Evaluate on validation set
        logger.info("Evaluating model on validation set...")
        y_pred = model.predict(X_val)
        
        # Calculate metrics for each target
        mae_per_target = []
        r2_per_target = []
        target_names = ['views_log', 'engagement_rate', 'retention_rate', 'ctr']
        
        for i, target_name in enumerate(target_names):
            mae = mean_absolute_error(y_val[:, i], y_pred[:, i])
            r2 = r2_score(y_val[:, i], y_pred[:, i])
            mae_per_target.append(mae)
            r2_per_target.append(r2)
            logger.info(f"  {target_name}: MAE={mae:.4f}, R²={r2:.4f}")
        
        # Overall metrics (average across targets)
        overall_mae = np.mean(mae_per_target)
        overall_r2 = np.mean(r2_per_target)
        
        logger.info(f"Overall metrics: MAE={overall_mae:.4f}, R²={overall_r2:.4f}")
        
        # 7. Save model to S3 with version tag
        model_version = datetime.now().strftime("%Y%m%d_%H%M%S")
        s3_key = f"ml-models/pre_production_model_{model_version}.pkl"
        
        logger.info(f"Saving model to S3: {s3_key}")
        
        # Serialize model
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as tmp_file:
            try:
                pickle.dump(model, tmp_file)
                tmp_file.flush()
                
                # Upload to S3
                self.s3_client.upload_file(
                    tmp_file.name,
                    self.model_bucket,
                    s3_key
                )
                
                # Also save as "latest"
                latest_key = "ml-models/pre_production_model_latest.pkl"
                self.s3_client.upload_file(
                    tmp_file.name,
                    self.model_bucket,
                    latest_key
                )
                
                logger.info(f"Model saved successfully: {model_version}")
                
            finally:
                # Clean up temp file
                try:
                    if os.path.exists(tmp_file.name):
                        os.unlink(tmp_file.name)
                except PermissionError:
                    pass
        
        # 8. Return training metrics
        metrics = {
            'model_version': model_version,
            'model_type': 'pre_production',
            'mae': round(overall_mae, 4),
            'r2': round(overall_r2, 4),
            'mae_per_target': {
                target_names[i]: round(mae_per_target[i], 4)
                for i in range(len(target_names))
            },
            'r2_per_target': {
                target_names[i]: round(r2_per_target[i], 4)
                for i in range(len(target_names))
            },
            'training_samples': len(X_train),
            'validation_samples': len(X_val),
            'real_data_count': int(np.sum(sample_weights == 2.0)),
            'synthetic_data_count': int(np.sum(sample_weights == 1.0)),
            's3_key': s3_key,
            'timestamp': datetime.now().isoformat()
        }
        
        # 9. Register model in registry
        try:
            self.register_model(
                model_version=model_version,
                model_type='pre_production',
                metrics=metrics,
                s3_key=s3_key
            )
            logger.info("Model registered in registry")
        except Exception as e:
            logger.warning(f"Failed to register model in registry: {str(e)}")
            # Don't fail the training if registry update fails
        
        return metrics
    
    
    def _extract_training_features_pre_production(self, video: Dict[str, Any]) -> List[float]:
        """
        Extract feature vector from video record for training.
        
        This matches the feature preparation in _prepare_pre_production_features
        but works directly from video records.
        
        Args:
            video: Video record from Creator_Videos table
        
        Returns:
            Feature vector (15 features)
        """
        # Script features (5)
        hook_score = float(video.get('hook_score', 0.5))
        emotional_intensity = float(video.get('emotional_intensity', 0.5))
        novelty_score = float(video.get('novelty_score', 0.5))
        pacing_score = float(video.get('pacing_score', 0.5))
        cta_strength = float(video.get('cta_strength', 0.5))
        
        # Metadata features (3)
        video_length = int(video.get('video_length', 180))
        video_length_normalized = self._normalize_video_length(video_length)
        
        posting_hour = int(video.get('posting_hour', 12))
        posting_hour_encoded = self._encode_cyclical_hour(posting_hour)
        
        hashtag_count = int(video.get('hashtag_count', 5))
        hashtag_count_normalized = min(hashtag_count / 15.0, 1.0)
        
        # Creator features (4)
        avg_engagement = float(video.get('creator_avg_engagement', 5.0))
        avg_engagement_normalized = min(avg_engagement / 15.0, 1.0)
        
        follower_count = int(video.get('creator_follower_count', 10000))
        follower_count_log = math.log10(max(follower_count, 1))
        follower_count_normalized = min(follower_count_log / 7.0, 1.0)
        
        niche = video.get('niche', 'general')
        niche_encoded = self._encode_niche_category(niche)
        
        # For training, we don't have history depth in the video record
        # Use synthetic_data flag as proxy
        history_depth = 0.0 if video.get('synthetic_data', False) else 1.0
        
        # Trend features (3)
        trend_alignment = float(video.get('trend_alignment', 0.5))
        trend_popularity = float(video.get('trend_popularity', 50))
        trend_popularity_normalized = trend_popularity / 100.0
        
        trend_lifecycle = video.get('trend_lifecycle', 'peak')
        trend_lifecycle_encoded = self._encode_trend_lifecycle(trend_lifecycle)
        
        # Construct feature vector (15 features)
        features = [
            hook_score,
            emotional_intensity,
            novelty_score,
            pacing_score,
            cta_strength,
            video_length_normalized,
            posting_hour_encoded,
            hashtag_count_normalized,
            avg_engagement_normalized,
            follower_count_normalized,
            niche_encoded,
            history_depth,
            trend_alignment,
            trend_popularity_normalized,
            trend_lifecycle_encoded
        ]
        
        return features
    
    
    def load_model(self, model_type: str, version: str = "latest") -> Any:
        """
        Load ML model from S3.
        
        Args:
            model_type: Type of model ('pre_production' or 'post_production')
            version: Model version or 'latest'
        
        Returns:
            Loaded model object
        
        Raises:
            ExternalServiceError: If model loading fails
        """
        cache_key = f"{model_type}_{version}"
        
        # Check cache first
        if cache_key in self.model_cache:
            logger.info(f"Using cached model: {cache_key}")
            return self.model_cache[cache_key]
        
        try:
            # Construct S3 key
            if version == "latest":
                # In production, you would query S3 for the latest version
                # For now, use a default model key
                s3_key = f"ml-models/{model_type}_model_latest.pkl"
            else:
                s3_key = f"ml-models/{model_type}_model_{version}.pkl"
            
            logger.info(f"Loading model from S3: {s3_key}")
            
            # Download model from S3
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as tmp_file:
                try:
                    self.s3_client.download_file(
                        self.model_bucket,
                        s3_key,
                        tmp_file.name
                    )
                    
                    # Load model from file
                    with open(tmp_file.name, 'rb') as f:
                        model = pickle.load(f)
                    
                    # Cache the model
                    self.model_cache[cache_key] = model
                    
                    logger.info(f"Model loaded successfully: {cache_key}")
                    return model
                    
                finally:
                    # Clean up temp file (close file handle first on Windows)
                    try:
                        if os.path.exists(tmp_file.name):
                            os.unlink(tmp_file.name)
                    except PermissionError:
                        # On Windows, file might still be locked
                        pass
                        
        except Exception as e:
            # Check if it's a NoSuchKey error
            if 'NoSuchKey' in str(type(e).__name__) or 'NoSuchKey' in str(e):
                logger.warning(f"Model not found in S3: {s3_key}, using fallback prediction")
                return None
            logger.error(f"Failed to load model from S3: {str(e)}")
            raise ExternalServiceError("S3", f"Model loading failed: {str(e)}")
    
    
    def predict_pre_production(
        self,
        script_features: Dict[str, Any],
        creator: Dict[str, Any],
        creator_history: List[Dict[str, Any]],
        content_idea: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Predict video performance using pre-production ML model.
        
        Combines script features, creator metrics, historical performance,
        and trend data to generate predictions.
        
        Args:
            script_features: Extracted script features
            creator: Creator profile
            creator_history: List of creator's historical videos
            content_idea: Content idea record
        
        Returns:
            Dictionary with predictions and confidence intervals
        
        Requirements: 17.4, 17.5, 17.7
        """
        try:
            # Load pre-production model
            model = self.load_model('pre_production', version='latest')
            
            # If model not available, use fallback prediction
            if model is None:
                logger.warning("Using fallback prediction (no trained model available)")
                return self._fallback_prediction(
                    script_features, creator, creator_history
                )
            
            # Prepare feature vector
            feature_vector = self._prepare_pre_production_features(
                script_features, creator, creator_history, content_idea
            )
            
            # Run model inference
            predictions = model.predict([feature_vector])[0]
            
            # Parse predictions (4 outputs: views, engagement, retention, ctr)
            predicted_views_log = predictions[0]
            predicted_engagement = predictions[1]
            predicted_retention = predictions[2]
            predicted_ctr = predictions[3]
            
            # Convert log-transformed views back to actual count
            predicted_views = int(10 ** predicted_views_log)
            
            # Calculate confidence based on creator history depth
            confidence = self._calculate_confidence(creator_history)
            
            # Calculate confidence intervals (±15% for views, ±2% for rates)
            confidence_intervals = {
                'views_lower': int(predicted_views * 0.85),
                'views_upper': int(predicted_views * 1.15),
                'engagement_lower': max(0, predicted_engagement - 2.0),
                'engagement_upper': min(100, predicted_engagement + 2.0),
                'retention_lower': max(0, predicted_retention - 2.0),
                'retention_upper': min(100, predicted_retention + 2.0),
                'ctr_lower': max(0, predicted_ctr - 0.5),
                'ctr_upper': min(100, predicted_ctr + 0.5)
            }
            
            logger.info(
                f"Pre-production prediction completed",
                predicted_views=predicted_views,
                confidence=confidence
            )
            
            return {
                'predicted_views': predicted_views,
                'predicted_engagement_rate': round(predicted_engagement, 2),
                'predicted_retention_rate': round(predicted_retention, 2),
                'predicted_ctr': round(predicted_ctr, 2),
                'confidence': round(confidence, 2),
                'confidence_intervals': confidence_intervals
            }
            
        except Exception as e:
            logger.error(f"Pre-production prediction failed: {str(e)}")
            # Fall back to simple prediction
            return self._fallback_prediction(
                script_features, creator, creator_history
            )
    
    
    def _prepare_pre_production_features(
        self,
        script_features: Dict[str, Any],
        creator: Dict[str, Any],
        creator_history: List[Dict[str, Any]],
        content_idea: Dict[str, Any]
    ) -> List[float]:
        """
        Prepare feature vector for pre-production model.
        
        Feature vector (15 features):
        1-5: Script features (hook, emotion, novelty, pacing, cta)
        6-8: Metadata (video_length, posting_hour, hashtag_count)
        9-12: Creator features (engagement, followers, niche, history_depth)
        13-15: Trend features (alignment, popularity, lifecycle)
        
        Args:
            script_features: Extracted script features
            creator: Creator profile
            creator_history: Historical videos
            content_idea: Content idea record
        
        Returns:
            Feature vector as list of floats
        """
        # Script features (5)
        hook_score = script_features.get('hook_score', 0.5)
        emotional_intensity = script_features.get('emotional_intensity', 0.5)
        novelty_score = script_features.get('novelty_score', 0.5)
        pacing_score = script_features.get('pacing_score', 0.5)
        cta_strength = script_features.get('cta_strength', 0.5)
        
        # Metadata features (3)
        video_length = script_features.get('estimated_video_length', 180)
        video_length_normalized = self._normalize_video_length(video_length)
        
        posting_hour = content_idea.get('planned_posting_hour', 12)
        posting_hour_encoded = self._encode_cyclical_hour(posting_hour)
        
        hashtag_count = len(content_idea.get('hashtags', []))
        hashtag_count_normalized = min(hashtag_count / 15.0, 1.0)
        
        # Creator features (4)
        avg_engagement = creator.get('avg_engagement_rate', 5.0)
        avg_engagement_normalized = min(avg_engagement / 15.0, 1.0)
        
        follower_count = creator.get('follower_count', 10000)
        follower_count_log = math.log10(max(follower_count, 1))
        follower_count_normalized = min(follower_count_log / 7.0, 1.0)  # Normalize to 0-1
        
        niche = creator.get('niche_tags', ['general'])[0] if creator.get('niche_tags') else 'general'
        niche_encoded = self._encode_niche_category(niche)
        
        history_depth = self._calculate_history_depth_score(creator_history)
        
        # Trend features (3)
        trend_alignment = content_idea.get('trend_alignment', 0.5)
        
        trend_popularity = content_idea.get('trend_popularity', 50)
        trend_popularity_normalized = trend_popularity / 100.0
        
        trend_lifecycle = content_idea.get('trend_lifecycle', 'peak')
        trend_lifecycle_encoded = self._encode_trend_lifecycle(trend_lifecycle)
        
        # Construct feature vector
        features = [
            hook_score,
            emotional_intensity,
            novelty_score,
            pacing_score,
            cta_strength,
            video_length_normalized,
            posting_hour_encoded,
            hashtag_count_normalized,
            avg_engagement_normalized,
            follower_count_normalized,
            niche_encoded,
            history_depth,
            trend_alignment,
            trend_popularity_normalized,
            trend_lifecycle_encoded
        ]
        
        return features
    
    
    def _normalize_video_length(self, length_seconds: int) -> float:
        """Normalize video length to 0-1 range."""
        # Typical range: 30-600 seconds
        return min(max(length_seconds - 30, 0) / 570.0, 1.0)
    
    
    def _encode_cyclical_hour(self, hour: int) -> float:
        """Encode hour cyclically using sine transformation."""
        # Convert hour to radians and apply sine
        # This preserves the cyclical nature (23 is close to 0)
        return (math.sin(2 * math.pi * hour / 24) + 1) / 2
    
    
    def _encode_niche_category(self, niche: str) -> float:
        """Encode niche category as numeric value."""
        niche_map = {
            'tech': 0.25,
            'fitness': 0.50,
            'finance': 0.75,
            'fashion': 1.0,
            'general': 0.5
        }
        
        # Find matching niche (case-insensitive, partial match)
        niche_lower = niche.lower()
        for key, value in niche_map.items():
            if key in niche_lower:
                return value
        
        return 0.5  # Default to general
    
    
    def _encode_trend_lifecycle(self, lifecycle: str) -> float:
        """Encode trend lifecycle stage."""
        lifecycle_map = {
            'emerging': 0.3,
            'peak': 1.0,
            'declining': 0.5,
            'expired': 0.1
        }
        return lifecycle_map.get(lifecycle.lower(), 0.5)
    
    
    def _calculate_history_depth_score(
        self,
        creator_history: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate creator history depth score.
        
        Score based on ratio of real to synthetic data.
        
        Args:
            creator_history: List of creator videos
        
        Returns:
            History depth score (0.0 to 1.0)
        """
        if not creator_history:
            return 0.0
        
        real_count = sum(
            1 for v in creator_history
            if not v.get('synthetic_data', False)
        )
        total_count = len(creator_history)
        
        return real_count / total_count
    
    
    def _calculate_confidence(
        self,
        creator_history: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate prediction confidence based on data availability.
        
        Args:
            creator_history: List of creator videos
        
        Returns:
            Confidence score (0.0 to 1.0)
        """
        if not creator_history:
            return 0.3  # Low confidence for new creators
        
        real_video_count = sum(
            1 for v in creator_history
            if not v.get('synthetic_data', False)
        )
        total_video_count = len(creator_history)
        
        # Base confidence on real data ratio
        if total_video_count > 0:
            confidence = 0.5 + (real_video_count / total_video_count) * 0.45
        else:
            confidence = 0.3
        
        # Cap at 0.95 (never 100% certain)
        return min(confidence, 0.95)
    
    
    def predict_post_production(
        self,
        visual_features: Dict[str, Any],
        audio_features: Dict[str, Any],
        technical_features: Dict[str, Any],
        creator: Dict[str, Any],
        creator_history: List[Dict[str, Any]],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Predict video performance using post-production ML model.
        
        Combines visual, audio, technical, creator, and metadata features
        to generate predictions based on completed video analysis.
        
        Args:
            visual_features: Extracted visual features from Rekognition
            audio_features: Extracted audio features from Transcribe
            technical_features: Extracted technical features from FFmpeg
            creator: Creator profile
            creator_history: List of creator's historical videos
            metadata: Additional metadata (posting_hour, hashtags, etc.)
        
        Returns:
            Dictionary with predictions and confidence intervals
        
        Requirements: 19.1, 19.5, 19.6
        """
        try:
            # Load post-production model
            model = self.load_model('post_production', version='latest')
            
            # If model not available, use fallback prediction
            if model is None:
                logger.warning("Using fallback prediction (no trained model available)")
                return self._fallback_post_production_prediction(
                    visual_features, audio_features, technical_features,
                    creator, creator_history
                )
            
            # Prepare feature vector
            feature_vector = self._prepare_post_production_features(
                visual_features, audio_features, technical_features,
                creator, creator_history, metadata
            )
            
            # Run model inference
            predictions = model.predict([feature_vector])[0]
            
            # Parse predictions (4 outputs: views, engagement, retention, ctr)
            predicted_views_log = predictions[0]
            predicted_engagement = predictions[1]
            predicted_retention = predictions[2]
            predicted_ctr = predictions[3]
            
            # Convert log-transformed views back to actual count
            predicted_views = int(10 ** predicted_views_log)
            
            # Calculate confidence based on creator history depth
            confidence = self._calculate_confidence(creator_history)
            
            # Calculate confidence intervals (±15% for views, ±2% for rates)
            confidence_intervals = {
                'views_lower': int(predicted_views * 0.85),
                'views_upper': int(predicted_views * 1.15),
                'engagement_lower': max(0, predicted_engagement - 2.0),
                'engagement_upper': min(100, predicted_engagement + 2.0),
                'retention_lower': max(0, predicted_retention - 2.0),
                'retention_upper': min(100, predicted_retention + 2.0),
                'ctr_lower': max(0, predicted_ctr - 0.5),
                'ctr_upper': min(100, predicted_ctr + 0.5)
            }
            
            logger.info(
                f"Post-production prediction completed",
                predicted_views=predicted_views,
                confidence=confidence
            )
            
            return {
                'predicted_views': predicted_views,
                'predicted_engagement_rate': round(predicted_engagement, 2),
                'predicted_retention_rate': round(predicted_retention, 2),
                'predicted_ctr': round(predicted_ctr, 2),
                'confidence': round(confidence, 2),
                'confidence_intervals': confidence_intervals
            }
            
        except Exception as e:
            logger.error(f"Post-production prediction failed: {str(e)}")
            # Fall back to simple prediction
            return self._fallback_post_production_prediction(
                visual_features, audio_features, technical_features,
                creator, creator_history
            )
    
    
    def _prepare_post_production_features(
        self,
        visual_features: Dict[str, Any],
        audio_features: Dict[str, Any],
        technical_features: Dict[str, Any],
        creator: Dict[str, Any],
        creator_history: List[Dict[str, Any]],
        metadata: Dict[str, Any]
    ) -> List[float]:
        """
        Prepare feature vector for post-production model.
        
        Feature vector (20 features):
        1-6: Visual features (scene_count, face_count, emotion_happy, emotion_surprised, brightness, motion)
        7-8: Audio features (speech_rate, script_similarity)
        9-11: Technical features (video_length, resolution_score, audio_quality_score)
        12-15: Creator features (engagement, followers, niche, history_depth)
        16-20: Metadata features (posting_hour, hashtag_count, trend_alignment, category_performance, days_since_last)
        
        Args:
            visual_features: Visual features from Rekognition
            audio_features: Audio features from Transcribe
            technical_features: Technical features from FFmpeg
            creator: Creator profile
            creator_history: Historical videos
            metadata: Additional metadata
        
        Returns:
            Feature vector as list of floats
        """
        # Visual features (6)
        scene_count = visual_features.get('scene_count', 0)
        scene_count_normalized = min(scene_count / 50.0, 1.0)  # Normalize assuming max 50 scenes
        
        face_count = visual_features.get('face_count', 0.0)
        face_count_normalized = min(face_count / 3.0, 1.0)  # Normalize assuming max 3 faces
        
        emotion_dist = visual_features.get('emotion_distribution', {})
        emotion_happy_ratio = emotion_dist.get('happy', 0.0)
        emotion_surprised_ratio = emotion_dist.get('surprised', 0.0)
        
        brightness = visual_features.get('brightness', 0.5)
        motion_intensity = visual_features.get('motion_intensity', 0.5)
        
        # Audio features (2)
        speech_rate = audio_features.get('speech_rate', 150.0)
        speech_rate_normalized = min(max(speech_rate - 100, 0) / 100.0, 1.0)  # Normalize 100-200 WPM
        
        script_similarity = audio_features.get('script_similarity', 0.5)
        if script_similarity is None:
            script_similarity = 0.5  # Default if not available
        
        # Technical features (3)
        duration_seconds = technical_features.get('duration_seconds', 180)
        video_length_normalized = self._normalize_video_length(duration_seconds)
        
        resolution = technical_features.get('resolution', '1920x1080')
        resolution_score = self._calculate_resolution_score(resolution)
        
        audio_volume = technical_features.get('audio_volume', -20.0)
        audio_quality_score = self._calculate_audio_quality_score(audio_volume)
        
        # Creator features (4)
        avg_engagement = creator.get('avg_engagement_rate', 5.0)
        avg_engagement_normalized = min(avg_engagement / 15.0, 1.0)
        
        follower_count = creator.get('follower_count', 10000)
        follower_count_log = math.log10(max(follower_count, 1))
        follower_count_normalized = min(follower_count_log / 7.0, 1.0)
        
        niche = creator.get('niche_tags', ['general'])[0] if creator.get('niche_tags') else 'general'
        niche_encoded = self._encode_niche_category(niche)
        
        history_depth = self._calculate_history_depth_score(creator_history)
        
        # Metadata features (5)
        posting_hour = metadata.get('posting_hour', 12)
        posting_hour_encoded = self._encode_cyclical_hour(posting_hour)
        
        hashtag_count = metadata.get('hashtag_count', 5)
        hashtag_count_normalized = min(hashtag_count / 15.0, 1.0)
        
        trend_alignment = metadata.get('trend_alignment', 0.5)
        
        category_performance_score = metadata.get('category_performance_score', 0.5)
        
        days_since_last_video = metadata.get('days_since_last_video', 7)
        days_since_last_normalized = min(days_since_last_video / 30.0, 1.0)
        
        # Construct feature vector (20 features)
        features = [
            # Visual (6)
            scene_count_normalized,
            face_count_normalized,
            emotion_happy_ratio,
            emotion_surprised_ratio,
            brightness,
            motion_intensity,
            # Audio (2)
            speech_rate_normalized,
            script_similarity,
            # Technical (3)
            video_length_normalized,
            resolution_score,
            audio_quality_score,
            # Creator (4)
            avg_engagement_normalized,
            follower_count_normalized,
            niche_encoded,
            history_depth,
            # Metadata (5)
            posting_hour_encoded,
            hashtag_count_normalized,
            trend_alignment,
            category_performance_score,
            days_since_last_normalized
        ]
        
        return features
    
    
    def _calculate_resolution_score(self, resolution: str) -> float:
        """
        Calculate resolution quality score.
        
        Args:
            resolution: Resolution string (e.g., "1920x1080")
        
        Returns:
            Resolution score (0.0 to 1.0)
        """
        try:
            if 'x' in resolution:
                width, height = resolution.split('x')
                width = int(width)
                height = int(height)
                
                # Calculate total pixels
                pixels = width * height
                
                # Score based on common resolutions
                if pixels >= 3840 * 2160:  # 4K
                    return 1.0
                elif pixels >= 1920 * 1080:  # 1080p
                    return 0.9
                elif pixels >= 1280 * 720:  # 720p
                    return 0.7
                elif pixels >= 854 * 480:  # 480p
                    return 0.5
                else:
                    return 0.3
            else:
                return 0.7  # Default for unknown format
        except (ValueError, AttributeError):
            return 0.7  # Default on error
    
    
    def _calculate_audio_quality_score(self, audio_volume: float) -> float:
        """
        Calculate audio quality score based on volume.
        
        Optimal audio volume is around -20 to -10 dB.
        Too quiet (< -30 dB) or too loud (> -5 dB) reduces quality.
        
        Args:
            audio_volume: Average audio volume in dB
        
        Returns:
            Audio quality score (0.0 to 1.0)
        """
        # Optimal range: -20 to -10 dB
        if -20 <= audio_volume <= -10:
            return 1.0
        elif -30 <= audio_volume < -20:
            # Gradually decrease from 1.0 to 0.5
            return 0.5 + (audio_volume + 30) / 20.0
        elif -10 < audio_volume <= -5:
            # Gradually decrease from 1.0 to 0.7
            return 0.7 + (10 - abs(audio_volume)) / 16.7
        elif audio_volume < -30:
            # Too quiet
            return max(0.3, 0.5 + (audio_volume + 30) / 40.0)
        else:
            # Too loud
            return max(0.3, 0.7 - (audio_volume + 5) / 20.0)
    
    
    def _fallback_post_production_prediction(
        self,
        visual_features: Dict[str, Any],
        audio_features: Dict[str, Any],
        technical_features: Dict[str, Any],
        creator: Dict[str, Any],
        creator_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Fallback prediction for post-production when ML model is not available.
        
        Uses simple heuristics based on video quality and historical averages.
        
        Args:
            visual_features: Visual features
            audio_features: Audio features
            technical_features: Technical features
            creator: Creator profile
            creator_history: Historical videos
        
        Returns:
            Dictionary with predictions
        """
        # Calculate creator historical averages
        if creator_history and len(creator_history) > 0:
            avg_views = sum(float(v.get('views', 0)) for v in creator_history) / len(creator_history)
            avg_engagement = sum(float(v.get('engagement_rate', 0)) for v in creator_history) / len(creator_history)
            avg_retention = sum(float(v.get('retention_rate', 0)) for v in creator_history) / len(creator_history)
            avg_ctr = sum(float(v.get('ctr', 0)) for v in creator_history) / len(creator_history)
        else:
            # Use niche averages if no history
            avg_views = 10000
            avg_engagement = 5.0
            avg_retention = 60.0
            avg_ctr = 3.0
        
        # Quality multiplier based on video features
        # Visual quality (40%)
        scene_count = float(video.get('scene_count', 0))
        face_count = float(video.get('face_count', 0.0))
        
        visual_quality = (
            min(scene_count / 20.0 if scene_count > 0 else 0, 1.0) * 0.3 +
            min(face_count / 2.0 if face_count > 0 else 0, 1.0) * 0.2 +
            float(visual_features.get('brightness', 0.5)) * 0.25 +
            float(visual_features.get('motion_intensity', 0.5)) * 0.25
        )
        
        # Audio quality (30%)
        speech_rate = float(audio_features.get('speech_rate', 150.0))
        if speech_rate == 0 or speech_rate is None:
            speech_rate = 150.0  # Default to avoid division by zero
        speech_quality = max(0, 1.0 - abs(speech_rate - 150.0) / 150.0)  # Optimal around 150 WPM
        script_similarity = float(audio_features.get('script_similarity', 0.5))
        if script_similarity is None:
            script_similarity = 0.5
        audio_quality = speech_quality * 0.7 + script_similarity * 0.3
        
        # Technical quality (30%)
        resolution = technical_features.get('resolution', '1920x1080')
        resolution_score = self._calculate_resolution_score(resolution)
        audio_volume = float(technical_features.get('audio_volume', -20.0))
        audio_quality_score = self._calculate_audio_quality_score(audio_volume)
        technical_quality = resolution_score * 0.6 + audio_quality_score * 0.4
        
        # Combined quality multiplier
        quality_multiplier = (
            visual_quality * 0.4 +
            audio_quality * 0.3 +
            technical_quality * 0.3
        )
        
        # Adjust multiplier to reasonable range (0.7 to 1.5)
        quality_multiplier = 0.7 + (quality_multiplier * 0.8)
        
        # Generate predictions
        predicted_views = int(avg_views * quality_multiplier)
        predicted_engagement_rate = min(avg_engagement * quality_multiplier, 15.0)
        predicted_retention_rate = min(
            avg_retention * (0.9 + visual_quality * 0.2),
            90.0
        )
        predicted_ctr = min(
            avg_ctr * (0.9 + audio_quality * 0.3),
            10.0
        )
        
        # Calculate confidence
        confidence = self._calculate_confidence(creator_history)
        
        # Calculate confidence intervals
        confidence_intervals = {
            'views_lower': int(predicted_views * 0.85),
            'views_upper': int(predicted_views * 1.15),
            'engagement_lower': max(0, predicted_engagement_rate - 2.0),
            'engagement_upper': min(100, predicted_engagement_rate + 2.0),
            'retention_lower': max(0, predicted_retention_rate - 2.0),
            'retention_upper': min(100, predicted_retention_rate + 2.0),
            'ctr_lower': max(0, predicted_ctr - 0.5),
            'ctr_upper': min(100, predicted_ctr + 0.5)
        }
        
        logger.info(
            f"Fallback post-production prediction completed",
            predicted_views=predicted_views,
            confidence=confidence,
            quality_multiplier=quality_multiplier
        )
        
        return {
            'predicted_views': predicted_views,
            'predicted_engagement_rate': round(predicted_engagement_rate, 2),
            'predicted_retention_rate': round(predicted_retention_rate, 2),
            'predicted_ctr': round(predicted_ctr, 2),
            'confidence': round(confidence, 2),
            'confidence_intervals': confidence_intervals
        }
    
    
    def _fallback_prediction(
        self,
        script_features: Dict[str, Any],
        creator: Dict[str, Any],
        creator_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Fallback prediction when ML model is not available.
        
        Uses simple heuristics based on script quality and historical averages.
        
        Args:
            script_features: Extracted script features
            creator: Creator profile
            creator_history: Historical videos
        
        Returns:
            Dictionary with predictions
        """
        # Calculate creator historical averages
        if creator_history:
            avg_views = sum(float(v.get('views', 0)) for v in creator_history) / len(creator_history)
            avg_engagement = sum(float(v.get('engagement_rate', 0)) for v in creator_history) / len(creator_history)
            avg_retention = sum(float(v.get('retention_rate', 0)) for v in creator_history) / len(creator_history)
            avg_ctr = sum(float(v.get('ctr', 0)) for v in creator_history) / len(creator_history)
        else:
            # Use niche averages if no history
            avg_views = 10000
            avg_engagement = 5.0
            avg_retention = 60.0
            avg_ctr = 3.0
        
        # Quality multiplier based on script features
        quality_multiplier = (
            float(script_features.get('hook_score', 0.5)) * 0.3 +
            float(script_features.get('emotional_intensity', 0.5)) * 0.25 +
            float(script_features.get('novelty_score', 0.5)) * 0.25 +
            float(script_features.get('pacing_score', 0.5)) * 0.1 +
            float(script_features.get('cta_strength', 0.5)) * 0.1
        )
        
        # Adjust multiplier to reasonable range (0.7 to 1.5)
        quality_multiplier = 0.7 + (quality_multiplier * 0.8)
        
        # Generate predictions
        predicted_views = int(avg_views * quality_multiplier)
        predicted_engagement_rate = min(avg_engagement * quality_multiplier, 15.0)
        predicted_retention_rate = min(
            avg_retention * (0.9 + float(script_features.get('hook_score', 0.5)) * 0.2),
            90.0
        )
        predicted_ctr = min(
            avg_ctr * (0.9 + float(script_features.get('cta_strength', 0.5)) * 0.3),
            10.0
        )
        
        # Calculate confidence
        confidence = self._calculate_confidence(creator_history)
        
        # Calculate confidence intervals
        confidence_intervals = {
            'views_lower': int(predicted_views * 0.85),
            'views_upper': int(predicted_views * 1.15),
            'engagement_lower': max(0, predicted_engagement_rate - 2.0),
            'engagement_upper': min(100, predicted_engagement_rate + 2.0),
            'retention_lower': max(0, predicted_retention_rate - 2.0),
            'retention_upper': min(100, predicted_retention_rate + 2.0),
            'ctr_lower': max(0, predicted_ctr - 0.5),
            'ctr_upper': min(100, predicted_ctr + 0.5)
        }
        
        logger.info(
            f"Fallback prediction completed",
            predicted_views=predicted_views,
            confidence=confidence,
            quality_multiplier=quality_multiplier
        )
        
        return {
            'predicted_views': predicted_views,
            'predicted_engagement_rate': round(predicted_engagement_rate, 2),
            'predicted_retention_rate': round(predicted_retention_rate, 2),
            'predicted_ctr': round(predicted_ctr, 2),
            'confidence': round(confidence, 2),
            'confidence_intervals': confidence_intervals
        }


    def train_pre_production_model(self) -> Dict[str, Any]:
        """
        Train ML model for pre-production predictions.

        Queries Creator_Videos for training data, prepares features,
        trains a Random Forest model, evaluates performance, and saves to S3.

        Returns:
            Dictionary with training metrics (model_version, mae, r2, sample counts)

        Requirements: 20.1, 20.2, 20.3, 20.5
        """
        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.model_selection import train_test_split
            from sklearn.metrics import mean_absolute_error, r2_score
            from sklearn.multioutput import MultiOutputRegressor
        except ImportError:
            raise ImportError(
                "scikit-learn is required for model training. "
                "Install with: pip install scikit-learn"
            )

        logger.info("Starting pre-production model training")

        # 1. Load data from Creator_Videos table
        from src.shared.dynamodb_utils import db_client
        from src.shared.config import settings

        logger.info("Querying Creator_Videos for training data")
        videos = db_client.scan(table_name=settings.creator_videos_table)

        logger.info(f"Retrieved {len(videos)} videos from database")

        # 2. Filter for videos with pre-production features
        videos_with_features = [
            v for v in videos
            if all(k in v for k in ['hook_score', 'views', 'engagement_rate', 'retention_rate', 'ctr'])
        ]

        logger.info(f"Filtered to {len(videos_with_features)} videos with complete features")

        if len(videos_with_features) < 100:
            raise ValueError(
                f"Insufficient training data: {len(videos_with_features)} videos. "
                "Need at least 100 videos with pre-production features."
            )

        # 3. Prepare feature matrix X and target vector y
        X = []
        y = []
        sample_weights = []

        for video in videos_with_features:
            # Extract features (15 features as per design)
            features = self._extract_training_features_pre_production(video)
            X.append(features)

            # Extract targets (4 targets: views, engagement, retention, ctr)
            views = video.get('views', 0)
            targets = [
                math.log10(max(views, 1)),  # Log-transform views to handle scale
                float(video.get('engagement_rate', 0)),
                float(video.get('retention_rate', 0)),
                float(video.get('ctr', 0))
            ]
            y.append(targets)

            # Apply sample weights (real data weighted 2x higher than synthetic)
            is_synthetic = video.get('synthetic_data', False)
            weight = 1.0 if is_synthetic else 2.0
            sample_weights.append(weight)

        X = np.array(X)
        y = np.array(y)
        sample_weights = np.array(sample_weights)

        logger.info(
            f"Prepared training data: X shape={X.shape}, y shape={y.shape}",
            real_videos=int(np.sum(sample_weights == 2.0)),
            synthetic_videos=int(np.sum(sample_weights == 1.0))
        )

        # 4. Train/validation split (80/20)
        X_train, X_val, y_train, y_val, w_train, w_val = train_test_split(
            X, y, sample_weights,
            test_size=0.2,
            random_state=42
        )

        logger.info(
            f"Split data: train={len(X_train)}, validation={len(X_val)}"
        )

        # 5. Train Random Forest model
        logger.info("Training Random Forest model...")

        # Use MultiOutputRegressor to handle multiple targets
        base_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1  # Use all CPU cores
        )

        model = MultiOutputRegressor(base_model)
        model.fit(X_train, y_train, sample_weight=w_train)

        logger.info("Model training completed")

        # 6. Evaluate on validation set
        logger.info("Evaluating model on validation set...")
        y_pred = model.predict(X_val)

        # Calculate metrics for each target
        mae_per_target = []
        r2_per_target = []
        target_names = ['views_log', 'engagement_rate', 'retention_rate', 'ctr']

        for i, target_name in enumerate(target_names):
            mae = mean_absolute_error(y_val[:, i], y_pred[:, i])
            r2 = r2_score(y_val[:, i], y_pred[:, i])
            mae_per_target.append(mae)
            r2_per_target.append(r2)
            logger.info(f"  {target_name}: MAE={mae:.4f}, R²={r2:.4f}")

        # Overall metrics (average across targets)
        overall_mae = np.mean(mae_per_target)
        overall_r2 = np.mean(r2_per_target)

        logger.info(f"Overall metrics: MAE={overall_mae:.4f}, R²={overall_r2:.4f}")

        # 7. Save model to S3 with version tag
        model_version = datetime.now().strftime("%Y%m%d_%H%M%S")
        s3_key = f"ml-models/pre_production_model_{model_version}.pkl"

        logger.info(f"Saving model to S3: {s3_key}")

        # Serialize model
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as tmp_file:
            try:
                pickle.dump(model, tmp_file)
                tmp_file.flush()

                # Upload to S3
                self.s3_client.upload_file(
                    tmp_file.name,
                    self.model_bucket,
                    s3_key
                )

                # Also save as "latest"
                latest_key = "ml-models/pre_production_model_latest.pkl"
                self.s3_client.upload_file(
                    tmp_file.name,
                    self.model_bucket,
                    latest_key
                )

                logger.info(f"Model saved successfully: {model_version}")

            finally:
                # Clean up temp file
                try:
                    if os.path.exists(tmp_file.name):
                        os.unlink(tmp_file.name)
                except PermissionError:
                    pass

        # 8. Return training metrics
        return {
            'model_version': model_version,
            'model_type': 'pre_production',
            'mae': round(overall_mae, 4),
            'r2': round(overall_r2, 4),
            'mae_per_target': {
                target_names[i]: round(mae_per_target[i], 4)
                for i in range(len(target_names))
            },
            'r2_per_target': {
                target_names[i]: round(r2_per_target[i], 4)
                for i in range(len(target_names))
            },
            'training_samples': len(X_train),
            'validation_samples': len(X_val),
            'real_data_count': int(np.sum(sample_weights == 2.0)),
            'synthetic_data_count': int(np.sum(sample_weights == 1.0)),
            's3_key': s3_key,
            'timestamp': datetime.now().isoformat()
        }


    def train_post_production_model(self) -> Dict[str, Any]:
        """
        Train ML model for post-production predictions.
        
        Queries Creator_Videos for training data with post-production features,
        prepares features, trains a Random Forest model, evaluates performance,
        and saves to S3.
        
        Returns:
            Dictionary with training metrics (model_version, mae, r2, sample counts)
        
        Requirements: 20.1, 20.2, 20.3, 20.5
        """
        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.model_selection import train_test_split
            from sklearn.metrics import mean_absolute_error, r2_score
            from sklearn.multioutput import MultiOutputRegressor
        except ImportError:
            raise ImportError(
                "scikit-learn is required for model training. "
                "Install with: pip install scikit-learn"
            )
        
        logger.info("Starting post-production model training")
        
        # 1. Load data from Creator_Videos table
        from src.shared.dynamodb_utils import db_client
        from src.shared.config import settings
        
        logger.info("Querying Creator_Videos for training data")
        videos = db_client.scan(table_name=settings.creator_videos_table)
        
        logger.info(f"Retrieved {len(videos)} videos from database")
        
        # 2. Filter for videos with post-production features
        required_features = [
            'scene_count', 'face_count', 'emotion_distribution',
            'speech_rate', 'brightness', 'motion_intensity',
            'views', 'engagement_rate', 'retention_rate', 'ctr'
        ]
        videos_with_features = [
            v for v in videos
            if all(k in v for k in required_features)
        ]
        
        logger.info(f"Filtered to {len(videos_with_features)} videos with complete post-production features")
        
        if len(videos_with_features) < 100:
            raise ValueError(
                f"Insufficient training data: {len(videos_with_features)} videos. "
                "Need at least 100 videos with post-production features."
            )
        
        # 3. Prepare feature matrix X and target vector y
        X = []
        y = []
        sample_weights = []
        
        for video in videos_with_features:
            # Extract features (20 features as per design)
            features = self._extract_training_features_post_production(video)
            X.append(features)
            
            # Extract targets (4 targets: views, engagement, retention, ctr)
            views = video.get('views', 0)
            targets = [
                math.log10(max(views, 1)),  # Log-transform views to handle scale
                float(video.get('engagement_rate', 0)),
                float(video.get('retention_rate', 0)),
                float(video.get('ctr', 0))
            ]
            y.append(targets)
            
            # Apply sample weights (real data weighted 2x higher than synthetic)
            is_synthetic = video.get('synthetic_data', False)
            weight = 1.0 if is_synthetic else 2.0
            sample_weights.append(weight)
        
        X = np.array(X)
        y = np.array(y)
        sample_weights = np.array(sample_weights)
        
        logger.info(
            f"Prepared training data: X shape={X.shape}, y shape={y.shape}",
            real_videos=int(np.sum(sample_weights == 2.0)),
            synthetic_videos=int(np.sum(sample_weights == 1.0))
        )
        
        # 4. Train/validation split (80/20)
        X_train, X_val, y_train, y_val, w_train, w_val = train_test_split(
            X, y, sample_weights,
            test_size=0.2,
            random_state=42
        )
        
        logger.info(
            f"Split data: train={len(X_train)}, validation={len(X_val)}"
        )
        
        # 5. Train Random Forest model
        logger.info("Training Random Forest model...")
        
        # Use MultiOutputRegressor to handle multiple targets
        base_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1  # Use all CPU cores
        )
        
        model = MultiOutputRegressor(base_model)
        model.fit(X_train, y_train, sample_weight=w_train)
        
        logger.info("Model training completed")
        
        # 6. Evaluate on validation set
        logger.info("Evaluating model on validation set...")
        y_pred = model.predict(X_val)
        
        # Calculate metrics for each target
        mae_per_target = []
        r2_per_target = []
        target_names = ['views_log', 'engagement_rate', 'retention_rate', 'ctr']
        
        for i, target_name in enumerate(target_names):
            mae = mean_absolute_error(y_val[:, i], y_pred[:, i])
            r2 = r2_score(y_val[:, i], y_pred[:, i])
            mae_per_target.append(mae)
            r2_per_target.append(r2)
            logger.info(f"  {target_name}: MAE={mae:.4f}, R²={r2:.4f}")
        
        # Overall metrics (average across targets)
        overall_mae = np.mean(mae_per_target)
        overall_r2 = np.mean(r2_per_target)
        
        logger.info(f"Overall metrics: MAE={overall_mae:.4f}, R²={overall_r2:.4f}")
        
        # 7. Save model to S3 with version tag
        model_version = datetime.now().strftime("%Y%m%d_%H%M%S")
        s3_key = f"ml-models/post_production_model_{model_version}.pkl"
        
        logger.info(f"Saving model to S3: {s3_key}")
        
        # Serialize model
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as tmp_file:
            try:
                pickle.dump(model, tmp_file)
                tmp_file.flush()
                
                # Upload to S3
                self.s3_client.upload_file(
                    tmp_file.name,
                    self.model_bucket,
                    s3_key
                )
                
                # Also save as "latest"
                latest_key = "ml-models/post_production_model_latest.pkl"
                self.s3_client.upload_file(
                    tmp_file.name,
                    self.model_bucket,
                    latest_key
                )
                
                logger.info(f"Model saved successfully: {model_version}")
                
            finally:
                # Clean up temp file
                try:
                    if os.path.exists(tmp_file.name):
                        os.unlink(tmp_file.name)
                except PermissionError:
                    pass
        
        # 8. Return training metrics
        metrics = {
            'model_version': model_version,
            'model_type': 'post_production',
            'mae': round(overall_mae, 4),
            'r2': round(overall_r2, 4),
            'mae_per_target': {
                target_names[i]: round(mae_per_target[i], 4)
                for i in range(len(target_names))
            },
            'r2_per_target': {
                target_names[i]: round(r2_per_target[i], 4)
                for i in range(len(target_names))
            },
            'training_samples': len(X_train),
            'validation_samples': len(X_val),
            'real_data_count': int(np.sum(sample_weights == 2.0)),
            'synthetic_data_count': int(np.sum(sample_weights == 1.0)),
            's3_key': s3_key,
            'timestamp': datetime.now().isoformat()
        }
        
        # 9. Register model in registry
        try:
            self.register_model(
                model_version=model_version,
                model_type='post_production',
                metrics=metrics,
                s3_key=s3_key
            )
            logger.info("Model registered in registry")
        except Exception as e:
            logger.warning(f"Failed to register model in registry: {str(e)}")
            # Don't fail the training if registry update fails
        
        return metrics
    
    
    def _extract_training_features_post_production(self, video: Dict[str, Any]) -> List[float]:
        """
        Extract feature vector from video record for post-production training.
        
        This matches the feature preparation in _prepare_post_production_features
        but works directly from video records.
        
        Feature vector (20 features):
        1-6: Visual features (scene_count, face_count, emotion_happy, emotion_surprised, brightness, motion)
        7-8: Audio features (speech_rate, script_similarity)
        9-11: Technical features (video_length, resolution_score, audio_quality_score)
        12-15: Creator features (engagement, followers, niche, history_depth)
        16-20: Metadata features (posting_hour, hashtag_count, trend_alignment, category_performance, days_since_last)
        
        Args:
            video: Video record from Creator_Videos table
        
        Returns:
            Feature vector (20 features)
        """
        # Visual features (6)
        scene_count = float(video.get('scene_count', 0))
        scene_count_normalized = min(scene_count / 50.0, 1.0)
        
        face_count = float(video.get('face_count', 0.0))
        face_count_normalized = min(face_count / 3.0, 1.0)
        
        emotion_dist = video.get('emotion_distribution', {})
        if isinstance(emotion_dist, dict):
            emotion_happy_ratio = float(emotion_dist.get('happy', 0.0))
            emotion_surprised_ratio = float(emotion_dist.get('surprised', 0.0))
        else:
            emotion_happy_ratio = 0.0
            emotion_surprised_ratio = 0.0
        
        brightness = float(video.get('brightness', 0.5))
        motion_intensity = float(video.get('motion_intensity', 0.5))
        
        # Audio features (2)
        speech_rate = float(video.get('speech_rate', 150.0))
        speech_rate_normalized = min(max(speech_rate - 100, 0) / 100.0, 1.0)
        
        script_similarity = video.get('script_similarity', 0.5)
        if script_similarity is None:
            script_similarity = 0.5
        script_similarity = float(script_similarity)
        
        # Technical features (3)
        video_length = int(video.get('video_length', 180))
        video_length_normalized = self._normalize_video_length(video_length)
        
        resolution = video.get('resolution', '1920x1080')
        resolution_score = self._calculate_resolution_score(resolution)
        
        audio_volume = float(video.get('audio_volume', -20.0))
        audio_quality_score = self._calculate_audio_quality_score(audio_volume)
        
        # Creator features (4)
        avg_engagement = float(video.get('creator_avg_engagement', 5.0))
        avg_engagement_normalized = min(avg_engagement / 15.0, 1.0)
        
        follower_count = int(video.get('creator_follower_count', 10000))
        follower_count_log = math.log10(max(follower_count, 1))
        follower_count_normalized = min(follower_count_log / 7.0, 1.0)
        
        niche = video.get('niche', 'general')
        niche_encoded = self._encode_niche_category(niche)
        
        # For training, use synthetic_data flag as proxy for history depth
        history_depth = 0.0 if video.get('synthetic_data', False) else 1.0
        
        # Metadata features (5)
        posting_hour = int(video.get('posting_hour', 12))
        posting_hour_encoded = self._encode_cyclical_hour(posting_hour)
        
        hashtag_count = int(video.get('hashtag_count', 5))
        hashtag_count_normalized = min(hashtag_count / 15.0, 1.0)
        
        trend_alignment = float(video.get('trend_alignment', 0.5))
        
        category_performance_score = float(video.get('category_performance_score', 0.5))
        
        days_since_last_video = int(video.get('days_since_last_video', 7))
        days_since_last_normalized = min(days_since_last_video / 30.0, 1.0)
        
        # Construct feature vector (20 features)
        features = [
            # Visual (6)
            scene_count_normalized,
            face_count_normalized,
            emotion_happy_ratio,
            emotion_surprised_ratio,
            brightness,
            motion_intensity,
            # Audio (2)
            speech_rate_normalized,
            script_similarity,
            # Technical (3)
            video_length_normalized,
            resolution_score,
            audio_quality_score,
            # Creator (4)
            avg_engagement_normalized,
            follower_count_normalized,
            niche_encoded,
            history_depth,
            # Metadata (5)
            posting_hour_encoded,
            hashtag_count_normalized,
            trend_alignment,
            category_performance_score,
            days_since_last_normalized
        ]
        
        return features
    
    
    def _extract_training_features_pre_production(self, video: Dict[str, Any]) -> List[float]:
        """
        Extract feature vector from video record for training.

        This matches the feature preparation in _prepare_pre_production_features
        but works directly from video records.

        Args:
            video: Video record from Creator_Videos table

        Returns:
            Feature vector (15 features)
        """
        # Script features (5)
        hook_score = float(video.get('hook_score', 0.5))
        emotional_intensity = float(video.get('emotional_intensity', 0.5))
        novelty_score = float(video.get('novelty_score', 0.5))
        pacing_score = float(video.get('pacing_score', 0.5))
        cta_strength = float(video.get('cta_strength', 0.5))

        # Metadata features (3)
        video_length = int(video.get('video_length', 180))
        video_length_normalized = self._normalize_video_length(video_length)

        posting_hour = int(video.get('posting_hour', 12))
        posting_hour_encoded = self._encode_cyclical_hour(posting_hour)

        hashtag_count = int(video.get('hashtag_count', 5))
        hashtag_count_normalized = min(hashtag_count / 15.0, 1.0)

        # Creator features (4)
        avg_engagement = float(video.get('creator_avg_engagement', 5.0))
        avg_engagement_normalized = min(avg_engagement / 15.0, 1.0)

        follower_count = int(video.get('creator_follower_count', 10000))
        follower_count_log = math.log10(max(follower_count, 1))
        follower_count_normalized = min(follower_count_log / 7.0, 1.0)

        niche = video.get('niche', 'general')
        niche_encoded = self._encode_niche_category(niche)

        # For training, we don't have history depth in the video record
        # Use synthetic_data flag as proxy
        history_depth = 0.0 if video.get('synthetic_data', False) else 1.0

        # Trend features (3)
        trend_alignment = float(video.get('trend_alignment', 0.5))
        trend_popularity = float(video.get('trend_popularity', 50))
        trend_popularity_normalized = trend_popularity / 100.0

        trend_lifecycle = video.get('trend_lifecycle', 'peak')
        trend_lifecycle_encoded = self._encode_trend_lifecycle(trend_lifecycle)

        # Construct feature vector (15 features)
        features = [
            hook_score,
            emotional_intensity,
            novelty_score,
            pacing_score,
            cta_strength,
            video_length_normalized,
            posting_hour_encoded,
            hashtag_count_normalized,
            avg_engagement_normalized,
            follower_count_normalized,
            niche_encoded,
            history_depth,
            trend_alignment,
            trend_popularity_normalized,
            trend_lifecycle_encoded
        ]

        return features


    def register_model(
        self,
        model_version: str,
        model_type: str,
        metrics: Dict[str, Any],
        s3_key: str
    ) -> Dict[str, Any]:
        """
        Register a trained model in the model registry.

        Stores model metadata and performance metrics in DynamoDB for
        version tracking and rollback capability.

        Args:
            model_version: Version identifier (timestamp format: YYYYMMDD_HHMMSS)
            model_type: Type of model ('pre_production' or 'post_production')
            metrics: Training metrics (mae, r2, sample counts)
            s3_key: S3 key where model is stored

        Returns:
            Registry entry dictionary

        Requirements: 20.5, 20.6
        """
        from src.shared.dynamodb_utils import db_client
        from src.shared.config import settings

        logger.info(f"Registering model: {model_type} v{model_version}")

        # Create registry entry
        registry_entry = {
            'model_id': f"{model_type}#{model_version}",  # Composite key
            'model_type': model_type,
            'model_version': model_version,
            's3_key': s3_key,
            'mae': metrics.get('mae'),
            'r2': metrics.get('r2'),
            'mae_per_target': metrics.get('mae_per_target', {}),
            'r2_per_target': metrics.get('r2_per_target', {}),
            'training_samples': metrics.get('training_samples'),
            'validation_samples': metrics.get('validation_samples'),
            'real_data_count': metrics.get('real_data_count'),
            'synthetic_data_count': metrics.get('synthetic_data_count'),
            'status': 'registered',  # registered, active, archived
            'registered_at': datetime.now().isoformat(),
            'activated_at': None
        }

        # Store in DynamoDB (using a simple table structure)
        # Note: In production, you'd have a dedicated ModelRegistry table
        # For now, we'll use a JSON file in S3 as a simple registry
        registry_key = f"ml-models/registry/{model_type}_registry.json"

        try:
            # Try to load existing registry
            with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as tmp_file:
                try:
                    self.s3_client.download_file(
                        self.model_bucket,
                        registry_key,
                        tmp_file.name
                    )
                    with open(tmp_file.name, 'r') as f:
                        import json
                        registry = json.load(f)
                except Exception:
                    # Registry doesn't exist yet, create new
                    registry = {'models': []}
                finally:
                    try:
                        if os.path.exists(tmp_file.name):
                            os.unlink(tmp_file.name)
                    except PermissionError:
                        pass

            # Add new entry
            registry['models'].append(registry_entry)

            # Sort by version (newest first)
            registry['models'].sort(
                key=lambda x: x['model_version'],
                reverse=True
            )

            # Save updated registry
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as tmp_file:
                try:
                    import json
                    json.dump(registry, tmp_file, indent=2)
                    tmp_file.flush()

                    self.s3_client.upload_file(
                        tmp_file.name,
                        self.model_bucket,
                        registry_key
                    )

                    logger.info(f"Model registered successfully: {model_version}")

                finally:
                    try:
                        if os.path.exists(tmp_file.name):
                            os.unlink(tmp_file.name)
                    except PermissionError:
                        pass

            return registry_entry

        except Exception as e:
            logger.error(f"Failed to register model: {str(e)}")
            raise ExternalServiceError("S3", f"Model registration failed: {str(e)}")


    def get_model_registry(self, model_type: str) -> Dict[str, Any]:
        """
        Get model registry for a specific model type.

        Args:
            model_type: Type of model ('pre_production' or 'post_production')

        Returns:
            Registry dictionary with list of models

        Requirements: 20.5, 20.6
        """
        registry_key = f"ml-models/registry/{model_type}_registry.json"

        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as tmp_file:
                try:
                    self.s3_client.download_file(
                        self.model_bucket,
                        registry_key,
                        tmp_file.name
                    )

                    with open(tmp_file.name, 'r') as f:
                        import json
                        registry = json.load(f)

                    return registry

                except Exception as e:
                    if 'NoSuchKey' in str(type(e).__name__) or 'NoSuchKey' in str(e):
                        logger.warning(f"No registry found for {model_type}")
                        return {'models': []}
                    raise

                finally:
                    try:
                        if os.path.exists(tmp_file.name):
                            os.unlink(tmp_file.name)
                    except PermissionError:
                        pass

        except Exception as e:
            logger.error(f"Failed to get model registry: {str(e)}")
            return {'models': []}


    def get_active_model_version(self, model_type: str) -> Optional[str]:
        """
        Get the currently active model version for a model type.

        Args:
            model_type: Type of model ('pre_production' or 'post_production')

        Returns:
            Active model version string, or None if no active model

        Requirements: 20.5, 20.6
        """
        registry = self.get_model_registry(model_type)

        # Find the active model
        for model in registry.get('models', []):
            if model.get('status') == 'active':
                return model.get('model_version')

        # If no active model, return the latest registered model
        if registry.get('models'):
            return registry['models'][0].get('model_version')

        return None


    def activate_model_version(
        self,
        model_type: str,
        model_version: str
    ) -> Dict[str, Any]:
        """
        Activate a specific model version as the production model.

        This updates the registry to mark the specified version as active
        and updates the "latest" pointer in S3.

        Args:
            model_type: Type of model ('pre_production' or 'post_production')
            model_version: Version to activate

        Returns:
            Updated registry entry

        Requirements: 20.5, 20.6
        """
        logger.info(f"Activating model: {model_type} v{model_version}")

        registry = self.get_model_registry(model_type)

        # Find the model to activate
        target_model = None
        for model in registry.get('models', []):
            if model.get('model_version') == model_version:
                target_model = model
                # Mark as active
                model['status'] = 'active'
                model['activated_at'] = datetime.now().isoformat()
            elif model.get('status') == 'active':
                # Deactivate previous active model
                model['status'] = 'archived'

        if not target_model:
            raise ValueError(f"Model version {model_version} not found in registry")

        # Update the "latest" pointer in S3
        versioned_key = target_model['s3_key']
        latest_key = f"ml-models/{model_type}_model_latest.pkl"

        try:
            # Copy the versioned model to "latest"
            self.s3_client.copy_object(
                Bucket=self.model_bucket,
                CopySource={'Bucket': self.model_bucket, 'Key': versioned_key},
                Key=latest_key
            )

            logger.info(f"Updated latest pointer to version {model_version}")

        except Exception as e:
            logger.error(f"Failed to update latest pointer: {str(e)}")
            raise ExternalServiceError("S3", f"Failed to activate model: {str(e)}")

        # Save updated registry
        registry_key = f"ml-models/registry/{model_type}_registry.json"

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as tmp_file:
            try:
                import json
                json.dump(registry, tmp_file, indent=2)
                tmp_file.flush()

                self.s3_client.upload_file(
                    tmp_file.name,
                    self.model_bucket,
                    registry_key
                )

                logger.info(f"Model activated successfully: {model_version}")

            finally:
                try:
                    if os.path.exists(tmp_file.name):
                        os.unlink(tmp_file.name)
                except PermissionError:
                    pass

        # Clear model cache to force reload
        cache_key = f"{model_type}_latest"
        if cache_key in self.model_cache:
            del self.model_cache[cache_key]

        return target_model


    def rollback_model(
        self,
        model_type: str,
        target_version: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Rollback to a previous model version.

        If target_version is not specified, rolls back to the most recent
        archived version (the previous active model).

        Args:
            model_type: Type of model ('pre_production' or 'post_production')
            target_version: Specific version to rollback to (optional)

        Returns:
            Activated model registry entry

        Requirements: 20.6
        """
        logger.info(f"Rolling back model: {model_type}")

        registry = self.get_model_registry(model_type)

        if target_version:
            # Rollback to specific version
            logger.info(f"Rolling back to specified version: {target_version}")
            return self.activate_model_version(model_type, target_version)

        # Find the most recent archived model (previous active)
        archived_models = [
            m for m in registry.get('models', [])
            if m.get('status') == 'archived' and m.get('activated_at')
        ]

        if not archived_models:
            raise ValueError(f"No previous model version found for rollback")

        # Sort by activation time (most recent first)
        archived_models.sort(
            key=lambda x: x.get('activated_at', ''),
            reverse=True
        )

        previous_version = archived_models[0]['model_version']
        logger.info(f"Rolling back to previous version: {previous_version}")

        return self.activate_model_version(model_type, previous_version)


    def compare_model_performance(
        self,
        model_type: str,
        version1: str,
        version2: str
    ) -> Dict[str, Any]:
        """
        Compare performance metrics between two model versions.

        Args:
            model_type: Type of model ('pre_production' or 'post_production')
            version1: First version to compare
            version2: Second version to compare

        Returns:
            Comparison dictionary with metrics and recommendation

        Requirements: 20.5
        """
        registry = self.get_model_registry(model_type)

        # Find both models
        model1 = None
        model2 = None

        for model in registry.get('models', []):
            if model.get('model_version') == version1:
                model1 = model
            elif model.get('model_version') == version2:
                model2 = model

        if not model1:
            raise ValueError(f"Model version {version1} not found")
        if not model2:
            raise ValueError(f"Model version {version2} not found")

        # Compare metrics
        mae_diff = model2['mae'] - model1['mae']  # Negative is better (lower MAE)
        r2_diff = model2['r2'] - model1['r2']    # Positive is better (higher R²)

        # Determine which is better
        # Weight: MAE improvement is more important (60%) than R² (40%)
        mae_improvement = -mae_diff  # Negative diff means improvement
        r2_improvement = r2_diff

        overall_improvement = (mae_improvement * 0.6) + (r2_improvement * 0.4)

        if overall_improvement > 0.01:  # Threshold for significant improvement
            recommendation = f"Version {version2} is better"
            better_version = version2
        elif overall_improvement < -0.01:
            recommendation = f"Version {version1} is better"
            better_version = version1
        else:
            recommendation = "Performance is similar"
            better_version = None

        return {
            'model_type': model_type,
            'version1': {
                'version': version1,
                'mae': model1['mae'],
                'r2': model1['r2'],
                'status': model1['status']
            },
            'version2': {
                'version': version2,
                'mae': model2['mae'],
                'r2': model2['r2'],
                'status': model2['status']
            },
            'differences': {
                'mae_diff': round(mae_diff, 4),
                'r2_diff': round(r2_diff, 4),
                'mae_improvement_pct': round((mae_improvement / abs(model1['mae'])) * 100, 2) if model1['mae'] != 0 else 0,
                'r2_improvement_pct': round((r2_improvement / abs(model1['r2'])) * 100, 2) if model1['r2'] != 0 else 0
            },
            'overall_improvement': round(overall_improvement, 4),
            'recommendation': recommendation,
            'better_version': better_version
        }



# Singleton instance
_ml_model_service = None


def get_ml_model_service() -> MLModelService:
    """Get singleton ML model service instance."""
    global _ml_model_service
    if _ml_model_service is None:
        _ml_model_service = MLModelService()
    return _ml_model_service
