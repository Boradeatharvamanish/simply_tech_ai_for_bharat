"""
Simplified Lambda handler for authentication - works without FastAPI/Pydantic.
"""
import json

def lambda_handler(event, context):
    """
    Simple Lambda handler for auth endpoints.
    """
    print(f"Event: {json.dumps(event)}")
    
    path = event.get('path', '')
    http_method = event.get('httpMethod', 'GET')
    
    # Health check
    if path == '/health' or path.endswith('/health'):
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'status': 'healthy',
                'service': 'authentication',
                'version': '1.0.0'
            })
        }
    
    # Login endpoint
    if '/auth' in path and http_method == 'POST':
        try:
            body = json.loads(event.get('body', '{}'))
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'access_token': 'demo-access-token',
                    'id_token': 'demo-id-token',
                    'refresh_token': 'demo-refresh-token',
                    'token_type': 'Bearer',
                    'expires_in': 3600,
                    'user_id': 'demo-user-123',
                    'email': body.get('email', 'demo@example.com'),
                    'role': 'creator'
                })
            }
        except:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Invalid request'})
            }
    
    # Default response
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'message': 'Authentication API',
            'path': path,
            'method': http_method
        })
    }
