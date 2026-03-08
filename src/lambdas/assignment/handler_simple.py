"""Simplified Lambda handler for assignments."""
import json

def lambda_handler(event, context):
    path = event.get('path', '')
    http_method = event.get('httpMethod', 'GET')
    
    if '/assignments' in path:
        if http_method == 'GET':
            return {
                'statusCode': 200,
                'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
                'body': json.dumps({
                    'assignments': [
                        {'assignment_id': 'demo-1', 'creator_id': 'creator-1', 'campaign_id': 'campaign-1', 'status': 'active'}
                    ],
                    'total': 1
                })
            }
        elif http_method == 'POST':
            return {
                'statusCode': 201,
                'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
                'body': json.dumps({
                    'assignment_id': 'demo-new-1',
                    'status': 'created',
                    'message': 'Assignment created successfully'
                })
            }
    
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'message': 'Assignment API', 'status': 'healthy'})
    }
