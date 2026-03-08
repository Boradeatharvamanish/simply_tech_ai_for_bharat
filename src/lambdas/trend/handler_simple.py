"""Simplified Lambda handler for trends."""
import json

def lambda_handler(event, context):
    path = event.get('path', '')
    
    if '/trends' in path:
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({
                'trends': [
                    {'trend_id': 'trend-1', 'name': 'AI Technology', 'growth_rate': 0.25, 'category': 'Technology'},
                    {'trend_id': 'trend-2', 'name': 'Sustainable Fashion', 'growth_rate': 0.18, 'category': 'Fashion'}
                ],
                'total': 2
            })
        }
    
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'message': 'Trend API', 'status': 'healthy'})
    }
