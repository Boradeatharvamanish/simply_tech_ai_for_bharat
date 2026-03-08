"""Simplified Lambda handler for campaign simulation."""
import json

def lambda_handler(event, context):
    print(f"Campaign simulation triggered: {json.dumps(event)}")
    
    campaign_id = event.get('campaign_id', 'demo-campaign-1')
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'campaign_id': campaign_id,
            'simulation_results': {
                'estimated_reach': 150000,
                'estimated_engagement': 6750,
                'estimated_conversions': 450,
                'roi_estimate': 2.5,
                'confidence': 0.82
            },
            'status': 'completed'
        })
    }
