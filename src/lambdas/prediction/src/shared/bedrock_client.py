"""
Bedrock client wrapper with retry logic and error handling.

This module provides a robust wrapper around AWS Bedrock API calls with:
- Exponential backoff retry logic for throttling
- Comprehensive error handling
- Token usage tracking
- Request/response logging
"""
import json
import time
import random
from typing import Dict, Any, Optional
import boto3
from botocore.exceptions import ClientError
from .config import settings
from .logger import get_logger
from .error_handling import ExternalServiceError

logger = get_logger(__name__)


class BedrockClient:
    """Bedrock client with retry logic and error handling."""
    
    def __init__(self):
        """Initialize Bedrock client."""
        self.client = boto3.client(
            'bedrock-runtime',
            region_name=settings.bedrock_region
        )
        self.claude_model_id = settings.claude_model_id
        self.titan_embeddings_model_id = settings.titan_embeddings_model_id
    
    def call_bedrock_with_retry(
        self,
        model_id: str,
        body: Dict[str, Any],
        max_retries: int = 3,
        timeout: int = 30
    ) -> Dict[str, Any]:
        """
        Call Bedrock API with exponential backoff retry logic.
        
        Args:
            model_id: Bedrock model ID
            body: Request body
            max_retries: Maximum number of retry attempts (default: 3)
            timeout: Request timeout in seconds (default: 30)
        
        Returns:
            Response from Bedrock API
        
        Raises:
            ExternalServiceError: If all retries are exhausted or non-retryable error occurs
        """
        start_time = time.time()
        
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Calling Bedrock API",
                    model_id=model_id,
                    attempt=attempt + 1,
                    max_retries=max_retries
                )
                
                response = self.client.invoke_model(
                    modelId=model_id,
                    body=json.dumps(body),
                    contentType='application/json',
                    accept='application/json'
                )
                
                # Parse response
                response_body = json.loads(response['body'].read())
                
                # Calculate duration and log success
                duration = time.time() - start_time
                
                # Extract token usage if available
                token_usage = self._extract_token_usage(response_body, model_id)
                
                logger.info(
                    f"Bedrock API call successful",
                    model_id=model_id,
                    duration_seconds=round(duration, 2),
                    attempt=attempt + 1,
                    **token_usage
                )
                
                return response_body
                
            except ClientError as e:
                error_code = e.response['Error']['Code']
                error_message = e.response['Error']['Message']
                
                logger.warning(
                    f"Bedrock API error",
                    model_id=model_id,
                    error_code=error_code,
                    error_message=error_message,
                    attempt=attempt + 1,
                    max_retries=max_retries
                )
                
                # Handle throttling with exponential backoff
                if error_code == 'ThrottlingException':
                    if attempt < max_retries - 1:
                        # Exponential backoff: 2^attempt + random jitter
                        wait_time = (2 ** attempt) + random.uniform(0, 1)
                        logger.info(
                            f"Throttled by Bedrock, retrying",
                            wait_time_seconds=round(wait_time, 2),
                            attempt=attempt + 1
                        )
                        time.sleep(wait_time)
                        continue
                    else:
                        # Max retries exhausted
                        logger.error(
                            f"Max retries exhausted for Bedrock API",
                            model_id=model_id,
                            error_code=error_code
                        )
                        raise ExternalServiceError(
                            "Bedrock",
                            f"Throttling error after {max_retries} retries"
                        )
                
                # Handle timeout errors
                elif error_code in ['RequestTimeout', 'ServiceTimeout']:
                    if attempt < max_retries - 1:
                        wait_time = 1 + random.uniform(0, 0.5)
                        logger.info(
                            f"Timeout error, retrying",
                            wait_time_seconds=round(wait_time, 2),
                            attempt=attempt + 1
                        )
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(
                            f"Timeout error after {max_retries} retries",
                            model_id=model_id
                        )
                        raise ExternalServiceError(
                            "Bedrock",
                            f"Timeout error after {max_retries} retries"
                        )
                
                # Handle validation errors (non-retryable)
                elif error_code in ['ValidationException', 'InvalidRequestException']:
                    logger.error(
                        f"Validation error in Bedrock request",
                        model_id=model_id,
                        error_code=error_code,
                        error_message=error_message
                    )
                    raise ExternalServiceError(
                        "Bedrock",
                        f"Validation error: {error_message}"
                    )
                
                # Handle access denied (non-retryable)
                elif error_code in ['AccessDeniedException', 'UnauthorizedException']:
                    logger.error(
                        f"Access denied for Bedrock API",
                        model_id=model_id,
                        error_code=error_code
                    )
                    raise ExternalServiceError(
                        "Bedrock",
                        "Access denied - check IAM permissions"
                    )
                
                # Handle model not found (non-retryable)
                elif error_code == 'ResourceNotFoundException':
                    logger.error(
                        f"Bedrock model not found",
                        model_id=model_id
                    )
                    raise ExternalServiceError(
                        "Bedrock",
                        f"Model not found: {model_id}"
                    )
                
                # Handle service unavailable with retry
                elif error_code in ['ServiceUnavailableException', 'InternalServerException']:
                    if attempt < max_retries - 1:
                        wait_time = (2 ** attempt) + random.uniform(0, 1)
                        logger.info(
                            f"Service unavailable, retrying",
                            wait_time_seconds=round(wait_time, 2),
                            attempt=attempt + 1
                        )
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(
                            f"Service unavailable after {max_retries} retries",
                            model_id=model_id
                        )
                        raise ExternalServiceError(
                            "Bedrock",
                            "Service unavailable - please try again later"
                        )
                
                # Unknown error
                else:
                    logger.error(
                        f"Unknown Bedrock API error",
                        model_id=model_id,
                        error_code=error_code,
                        error_message=error_message
                    )
                    raise ExternalServiceError(
                        "Bedrock",
                        f"Unexpected error: {error_message}"
                    )
            
            except Exception as e:
                # Catch any other unexpected errors
                logger.error(
                    f"Unexpected error calling Bedrock",
                    model_id=model_id,
                    error=str(e),
                    error_type=type(e).__name__
                )
                raise ExternalServiceError(
                    "Bedrock",
                    f"Unexpected error: {str(e)}"
                )
        
        # Should never reach here, but just in case
        raise ExternalServiceError(
            "Bedrock",
            f"Max retries ({max_retries}) exceeded"
        )
    
    def _extract_token_usage(self, response_body: Dict[str, Any], model_id: str) -> Dict[str, int]:
        """
        Extract token usage from response body.
        
        Args:
            response_body: Response from Bedrock API
            model_id: Model ID used
        
        Returns:
            Dictionary with token usage metrics
        """
        token_usage = {}
        
        # Claude models return usage in 'usage' field
        if 'claude' in model_id.lower():
            if 'usage' in response_body:
                usage = response_body['usage']
                token_usage['input_tokens'] = usage.get('input_tokens', 0)
                token_usage['output_tokens'] = usage.get('output_tokens', 0)
                token_usage['total_tokens'] = token_usage['input_tokens'] + token_usage['output_tokens']
        
        # Titan embeddings return different structure
        elif 'titan' in model_id.lower():
            # Titan embeddings don't return token usage in the same way
            # We can estimate based on input length if needed
            pass
        
        return token_usage
    
    def invoke_claude(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
        max_retries: int = 3
    ) -> str:
        """
        Invoke Claude model with text generation.
        
        Args:
            prompt: User prompt
            max_tokens: Maximum tokens to generate (default: 2048)
            temperature: Sampling temperature (default: 0.7)
            system_prompt: Optional system prompt
            max_retries: Maximum retry attempts (default: 3)
        
        Returns:
            Generated text response
        
        Raises:
            ExternalServiceError: If API call fails
        """
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
        
        if system_prompt:
            body["system"] = system_prompt
        
        response = self.call_bedrock_with_retry(
            model_id=self.claude_model_id,
            body=body,
            max_retries=max_retries
        )
        
        # Extract text from response
        if 'content' in response and len(response['content']) > 0:
            return response['content'][0]['text']
        else:
            logger.error("Unexpected Claude response format", response=response)
            raise ExternalServiceError(
                "Bedrock",
                "Unexpected response format from Claude"
            )
    
    def generate_embeddings(
        self,
        text: str,
        max_retries: int = 3
    ) -> list[float]:
        """
        Generate embeddings using Titan Embeddings model.
        
        Args:
            text: Input text to embed
            max_retries: Maximum retry attempts (default: 3)
        
        Returns:
            Embedding vector (1536 dimensions)
        
        Raises:
            ExternalServiceError: If API call fails
        """
        body = {
            "inputText": text
        }
        
        response = self.call_bedrock_with_retry(
            model_id=self.titan_embeddings_model_id,
            body=body,
            max_retries=max_retries
        )
        
        # Extract embedding from response
        if 'embedding' in response:
            return response['embedding']
        else:
            logger.error("Unexpected Titan response format", response=response)
            raise ExternalServiceError(
                "Bedrock",
                "Unexpected response format from Titan Embeddings"
            )


# Global Bedrock client instance
_bedrock_client: Optional[BedrockClient] = None


def get_bedrock_client() -> BedrockClient:
    """
    Get global Bedrock client instance (singleton pattern).
    
    Returns:
        BedrockClient instance
    """
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = BedrockClient()
    return _bedrock_client
