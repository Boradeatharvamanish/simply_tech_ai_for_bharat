"""Lambda function handler for content generation."""
import json
import boto3
from datetime import datetime

bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1')

def lambda_handler(event, context):
    """Main Lambda handler function."""
    try:
        if 'body' in event:
            body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
        else:
            body = event
        
        creator_id = body.get('creator_id')
        source_type = body.get('source_type')
        source_id = body.get('source_id')
        input_text = body.get('input_text', '')
        
        if not creator_id or not source_type:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Missing required parameters'})
            }
        
        script_data = generate_script(source_type, input_text, source_id)
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(script_data)
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': str(e)})
        }

def generate_script(source_type, input_text, source_id=None):
    """Generate video script using Amazon Nova 2 Lite."""
    try:
        if source_type == 'creator_idea':
            prompt = f"Generate a complete video script for this idea: {input_text}"
        elif source_type == 'assignment':
            prompt = "Generate a professional video script for a brand assignment about a summer beauty campaign. Include an engaging hook, main content about showcasing summer beauty products, and a strong call-to-action."
        else:
            prompt = f"Generate a video script based on this trending topic: {input_text}"
        
        response = bedrock_runtime.invoke_model(
            modelId='us.amazon.nova-2-lite-v1:0',
            body=json.dumps({
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "inferenceConfig": {"max_new_tokens": 2048, "temperature": 0.7}
            })
        )
        
        response_body = json.loads(response['body'].read())
        generated_text = response_body['output']['message']['content'][0]['text']
        
        return {
            'full_script': generated_text,
            'hook': 'Check out this amazing content!',
            'cta': 'Like and subscribe for more!',
            'created_at': datetime.utcnow().isoformat() + 'Z'
        }
        
    except Exception as e:
        print(f"Error generating script: {str(e)}")
        return {
            'full_script': f"Video Script\n\n{input_text}\n\nThank you for watching!",
            'hook': 'Hey everyone!',
            'cta': 'Like and subscribe!',
            'created_at': datetime.utcnow().isoformat() + 'Z'
        }
