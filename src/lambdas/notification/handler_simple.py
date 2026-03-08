"""Simplified Lambda handler for notifications."""
import json

def lambda_handler(event, context):
    path = event.get('path', '')
    
    if '/notifications' in path:
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({
                'notifications': [
                    {'notification_id': 'notif-1', 'message': 'New match available', 'timestamp': '2026-03-02T12:00:00Z'}
                ],
                'total': 1
            })
        }
    
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'message': 'Notification API', 'status': 'healthy'})
    }
