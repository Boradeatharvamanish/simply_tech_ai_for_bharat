"""
Simplified Lambda handler for matching engine - works without FastAPI/Pydantic.
"""
import json
import boto3
import os

def lambda_handler(event, context):
    """
    Simple Lambda handler that returns mock data for demo purposes.
    """
    print(f"Event: {json.dumps(event)}")
    
    # Parse the request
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
                'service': 'matching',
                'version': '1.0.0'
            })
        }
    
    # Get creators
    if '/creators' in path and http_method == 'GET':
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'creators': [
                    {
                        'creator_id': 'demo-1',
                        'name': 'Demo Creator 1',
                        'niche': 'Technology',
                        'follower_count': 50000,
                        'avg_engagement_rate': 0.045
                    },
                    {
                        'creator_id': 'demo-2',
                        'name': 'Demo Creator 2',
                        'niche': 'Fashion',
                        'follower_count': 75000,
                        'avg_engagement_rate': 0.038
                    }
                ],
                'total': 2
            })
        }
    
    # Get campaigns
    if '/campaigns' in path and http_method == 'GET':
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'campaigns': [
                    {
                        'campaign_id': 'demo-campaign-1',
                        'campaign_name': 'Summer Tech Launch',
                        'brand_name': 'TechCorp',
                        'category': 'Technology',
                        'objective': 'Product Launch',
                        'budget_tier': 'medium'
                    },
                    {
                        'campaign_id': 'demo-campaign-2',
                        'campaign_name': 'Fashion Week Promo',
                        'brand_name': 'StyleBrand',
                        'category': 'Fashion',
                        'objective': 'Brand Awareness',
                        'budget_tier': 'high'
                    }
                ],
                'total': 2
            })
        }
    
    # Get matches
    if '/matches' in path and http_method == 'GET':
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'matches': [
                    {
                        'creator_id': 'demo-1',
                        'campaign_id': 'demo-campaign-1',
                        'match_score': 0.85,
                        'explanation': 'Strong match based on niche alignment and engagement'
                    }
                ],
                'total': 1
            })
        }
    
    # Default response
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'message': 'Creator-Brand Matching Platform API',
            'path': path,
            'method': http_method
        })
    }
