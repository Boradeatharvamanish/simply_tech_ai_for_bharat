"""
Lambda handler for scheduled ML model retraining.

This Lambda function is triggered monthly by EventBridge to:
1. Train new pre-production and post-production models
2. Evaluate new models against current production models
3. Automatically deploy if performance improves
4. Send notifications about training results

Requirements: 20.4
"""

import json
import logging
from typing import Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException
from mangum import Mangum

from src.shared.ml_model_service import get_ml_model_service
from src.shared.logger import get_logger
from src.shared.error_handling import handle_exception

# Initialize logger
logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Model Training Service")


@app.post("/models/retrain")
def retrain_models() -> Dict[str, Any]:
    """
    Scheduled model retraining endpoint.
    
    Trains both pre-production and post-production models,
    evaluates performance, and activates if improved.
    
    Returns:
        Dict containing training results and activation decisions
    """
    logger.info("Starting scheduled model retraining")
    
    service = get_ml_model_service()
    results = {
        "timestamp": datetime.utcnow().isoformat(),
        "pre_production": {},
        "post_production": {}
    }
    
    # Train and evaluate pre-production model
    try:
        logger.info("Training pre-production model...")
        pre_prod_result = _train_and_evaluate_model(
            service, 
            "pre_production"
        )
        results["pre_production"] = pre_prod_result
        logger.info(f"Pre-production model training complete: {pre_prod_result['status']}")
    except Exception as e:
        logger.error(f"Pre-production model training failed: {str(e)}")
        results["pre_production"] = {
            "status": "failed",
            "error": str(e)
        }
    
    # Train and evaluate post-production model
    try:
        logger.info("Training post-production model...")
        post_prod_result = _train_and_evaluate_model(
            service,
            "post_production"
        )
        results["post_production"] = post_prod_result
        logger.info(f"Post-production model training complete: {post_prod_result['status']}")
    except Exception as e:
        logger.error(f"Post-production model training failed: {str(e)}")
        results["post_production"] = {
            "status": "failed",
            "error": str(e)
        }
    
    # Summary
    results["summary"] = _generate_summary(results)
    
    logger.info(f"Model retraining complete: {results['summary']}")
    
    return results


def _train_and_evaluate_model(
    service,
    model_type: str
) -> Dict[str, Any]:
    """
    Train a model, evaluate against current production, and activate if better.
    
    Args:
        service: MLModelService instance
        model_type: "pre_production" or "post_production"
    
    Returns:
        Dict containing training results and activation decision
    """
    result = {
        "model_type": model_type,
        "status": "unknown",
        "current_version": None,
        "new_version": None,
        "current_metrics": {},
        "new_metrics": {},
        "improvement": {},
        "activated": False,
        "reason": ""
    }
    
    # Get current active version
    try:
        current_version = service.get_active_model_version(model_type)
        result["current_version"] = current_version
        
        if current_version:
            registry = service.get_model_registry(model_type)
            current_model = next(
                (m for m in registry["models"] if m["model_version"] == current_version),
                None
            )
            if current_model:
                result["current_metrics"] = {
                    "mae": current_model.get("mae"),
                    "r2": current_model.get("r2")
                }
    except Exception as e:
        logger.warning(f"Could not retrieve current model version: {str(e)}")
    
    # Train new model
    try:
        if model_type == "pre_production":
            training_metrics = service.train_pre_production_model()
        else:
            training_metrics = service.train_post_production_model()
        
        result["new_version"] = training_metrics["model_version"]
        result["new_metrics"] = {
            "mae": training_metrics["mae"],
            "r2": training_metrics["r2"],
            "training_samples": training_metrics["training_samples"],
            "validation_samples": training_metrics["validation_samples"],
            "real_data_count": training_metrics.get("real_data_count", 0),
            "synthetic_data_count": training_metrics.get("synthetic_data_count", 0)
        }
        result["status"] = "trained"
        
    except Exception as e:
        result["status"] = "training_failed"
        result["reason"] = str(e)
        raise
    
    # Compare with current model if exists
    if current_version:
        try:
            comparison = service.compare_model_performance(
                model_type,
                current_version,
                result["new_version"]
            )
            
            result["improvement"] = {
                "mae_diff": comparison["mae_diff"],
                "mae_diff_pct": comparison["mae_diff_pct"],
                "r2_diff": comparison["r2_diff"],
                "r2_diff_pct": comparison["r2_diff_pct"],
                "overall_improvement": comparison["overall_improvement"],
                "recommendation": comparison["recommendation"]
            }
            
            # Activate if new model is better
            if comparison["better_version"] == result["new_version"]:
                service.activate_model_version(model_type, result["new_version"])
                result["activated"] = True
                result["status"] = "activated"
                result["reason"] = f"New model improved MAE by {abs(comparison['mae_diff_pct']):.2f}% and R² by {comparison['r2_diff_pct']:.2f}%"
            else:
                result["activated"] = False
                result["status"] = "not_activated"
                result["reason"] = f"Current model performs better (MAE: {result['current_metrics']['mae']:.4f} vs {result['new_metrics']['mae']:.4f})"
                
        except Exception as e:
            logger.error(f"Model comparison failed: {str(e)}")
            result["status"] = "comparison_failed"
            result["reason"] = str(e)
    else:
        # No current model, activate the new one
        try:
            service.activate_model_version(model_type, result["new_version"])
            result["activated"] = True
            result["status"] = "activated"
            result["reason"] = "First model trained, automatically activated"
        except Exception as e:
            logger.error(f"Model activation failed: {str(e)}")
            result["status"] = "activation_failed"
            result["reason"] = str(e)
    
    return result


def _generate_summary(results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a summary of the retraining results.
    
    Args:
        results: Full results dictionary
    
    Returns:
        Summary dictionary
    """
    summary = {
        "total_models_trained": 0,
        "total_models_activated": 0,
        "total_models_failed": 0,
        "pre_production_status": results["pre_production"].get("status", "unknown"),
        "post_production_status": results["post_production"].get("status", "unknown")
    }
    
    for model_type in ["pre_production", "post_production"]:
        model_result = results[model_type]
        status = model_result.get("status", "unknown")
        
        if status in ["trained", "activated", "not_activated"]:
            summary["total_models_trained"] += 1
        
        if status == "activated":
            summary["total_models_activated"] += 1
        
        if "failed" in status:
            summary["total_models_failed"] += 1
    
    # Overall status
    if summary["total_models_failed"] == 2:
        summary["overall_status"] = "failed"
    elif summary["total_models_activated"] == 2:
        summary["overall_status"] = "success_all_activated"
    elif summary["total_models_activated"] > 0:
        summary["overall_status"] = "success_partial_activated"
    elif summary["total_models_trained"] > 0:
        summary["overall_status"] = "success_no_activation"
    else:
        summary["overall_status"] = "failed"
    
    return summary


@app.get("/models/status")
def get_training_status() -> Dict[str, Any]:
    """
    Get current status of all models.
    
    Returns:
        Dict containing status of pre-production and post-production models
    """
    logger.info("Retrieving model status")
    
    service = get_ml_model_service()
    
    status = {
        "timestamp": datetime.utcnow().isoformat(),
        "pre_production": _get_model_status(service, "pre_production"),
        "post_production": _get_model_status(service, "post_production")
    }
    
    return status


def _get_model_status(service, model_type: str) -> Dict[str, Any]:
    """
    Get status for a specific model type.
    
    Args:
        service: MLModelService instance
        model_type: "pre_production" or "post_production"
    
    Returns:
        Dict containing model status
    """
    try:
        active_version = service.get_active_model_version(model_type)
        
        if not active_version:
            return {
                "status": "no_model",
                "message": "No active model found"
            }
        
        registry = service.get_model_registry(model_type)
        active_model = next(
            (m for m in registry["models"] if m["model_version"] == active_version),
            None
        )
        
        if not active_model:
            return {
                "status": "error",
                "message": "Active version not found in registry"
            }
        
        return {
            "status": "active",
            "version": active_version,
            "mae": active_model.get("mae"),
            "r2": active_model.get("r2"),
            "training_samples": active_model.get("training_samples"),
            "registered_at": active_model.get("registered_at"),
            "activated_at": active_model.get("activated_at")
        }
        
    except Exception as e:
        logger.error(f"Failed to get model status: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }


# Create Lambda handler
handler = Mangum(app, lifespan="off")
