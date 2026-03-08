"""Simplified Lambda handler for content generation."""
import json

def lambda_handler(event, context):
    path = event.get('path', '')
    http_method = event.get('httpMethod', 'GET')
    
    if '/content' in path and http_method == 'POST':
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({
                'content_ideas': [
                    {'title': 'Demo Content Idea 1', 'description': 'Engaging video concept'},
                    {'title': 'Demo Content Idea 2', 'description': 'Trending topic integration'}
                ]
            })
        }
    
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'message': 'Content API', 'status': 'healthy'})
    }
