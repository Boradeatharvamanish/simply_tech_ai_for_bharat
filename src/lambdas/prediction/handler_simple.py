"""Simplified Lambda handler for predictions."""
import json

def lambda_handler(event, context):
    path = event.get('path', '')
    http_method = event.get('httpMethod', 'GET')
    
    if '/predictions' in path and http_method == 'POST':
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({
                'prediction': {
                    'estimated_views': 50000,
                    'estimated_engagement': 2250,
                    'confidence': 0.85
                }
            })
        }
    
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'message': 'Prediction API', 'status': 'healthy'})
    }
