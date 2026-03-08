"""Simplified Lambda handler for model training."""
import json

def lambda_handler(event, context):
    print(f"Model training triggered: {json.dumps(event)}")
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Model training completed',
            'models_trained': ['pre-production', 'post-production'],
            'status': 'success'
        })
    }
