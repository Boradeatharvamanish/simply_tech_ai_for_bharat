"""
Lambda handler for authentication endpoints.

This module provides API endpoints for user registration, login, profile retrieval,
and other authentication-related operations using AWS Cognito.
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, EmailStr, Field
from typing import Optional

from src.shared.auth_service import get_auth_service
from src.shared.dynamodb_utils import db_client
from src.shared.error_handling import ValidationError, ExternalServiceError, handle_exception
from src.shared.logger import get_logger
from src.shared.config import settings
from datetime import datetime

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Creator-Brand Platform - Authentication API",
    description="Authentication and user management endpoints",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class RegisterRequest(BaseModel):
    """User registration request."""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=8, description="User's password")
    name: str = Field(..., min_length=1, description="User's full name")
    role: str = Field(..., description="User role: creator, brand, or admin")


class RegisterResponse(BaseModel):
    """User registration response."""
    user_id: str
    email: str
    name: str
    role: str
    status: str
    message: str


class LoginRequest(BaseModel):
    """User login request."""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")


class LoginResponse(BaseModel):
    """User login response."""
    access_token: str
    id_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    user_id: str
    email: str
    role: str


class ProfileResponse(BaseModel):
    """User profile response."""
    user_id: str
    email: str
    name: str
    role: str
    email_verified: bool
    status: str
    created_at: str
    updated_at: str


class ConfirmSignupRequest(BaseModel):
    """Signup confirmation request."""
    email: EmailStr = Field(..., description="User's email address")
    confirmation_code: str = Field(..., description="Verification code from email")


class ConfirmSignupResponse(BaseModel):
    """Signup confirmation response."""
    status: str
    message: str


class ResendCodeRequest(BaseModel):
    """Resend confirmation code request."""
    email: EmailStr = Field(..., description="User's email address")


class ResendCodeResponse(BaseModel):
    """Resend confirmation code response."""
    status: str
    message: str


class RefreshTokenRequest(BaseModel):
    """Token refresh request."""
    refresh_token: str = Field(..., description="Refresh token from previous login")


class RefreshTokenResponse(BaseModel):
    """Token refresh response."""
    access_token: str
    id_token: str
    token_type: str
    expires_in: int


# API Endpoints
@app.post("/auth/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest):
    """
    Register a new user.
    
    Creates a new user account in AWS Cognito with the specified role.
    The user will receive a verification email to confirm their account.
    Also creates a basic profile entry in DynamoDB.
    
    Args:
        request: Registration request with email, password, name, and role
    
    Returns:
        Registration response with user details
    
    Raises:
        HTTPException: If registration fails
    """
    logger.info(f"Registration request for email: {request.email}, role: {request.role}")
    
    try:
        auth_service = get_auth_service()
        
        user_data = {
            'email': request.email,
            'password': request.password,
            'name': request.name
        }
        
        result = auth_service.register_user(user_data, request.role)
        user_id = result['user_id']
        
        # Create basic profile in DynamoDB based on role
        try:
            if request.role == 'creator':
                # Create basic creator profile
                creator_profile = {
                    'creator_id': user_id,
                    'user_id': user_id,
                    'name': request.name,
                    'email': request.email,
                    'niche': 'Tech',  # Default, user can update later
                    'bio': f'Creator profile for {request.name}',
                    'follower_count': 0,
                    'avg_engagement_rate': 0.0,
                    'created_at': datetime.utcnow().isoformat() + 'Z',
                    'updated_at': datetime.utcnow().isoformat() + 'Z',
                    'profile_complete': False  # Flag to indicate profile needs completion
                }
                db_client.put_item(settings.creators_table, creator_profile)
                logger.info(f"Created basic creator profile for user: {user_id}")
                
            elif request.role == 'brand':
                # Create basic brand profile
                brand_profile = {
                    'brand_id': user_id,
                    'user_id': user_id,
                    'name': request.name,
                    'email': request.email,
                    'industry': 'Technology',  # Default, user can update later
                    'description': f'Brand profile for {request.name}',
                    'created_at': datetime.utcnow().isoformat() + 'Z',
                    'updated_at': datetime.utcnow().isoformat() + 'Z',
                    'profile_complete': False  # Flag to indicate profile needs completion
                }
                db_client.put_item(settings.brands_table, brand_profile)
                logger.info(f"Created basic brand profile for user: {user_id}")
        except Exception as e:
            logger.warning(f"Failed to create DynamoDB profile: {str(e)}")
            # Don't fail registration if profile creation fails
        
        logger.info(f"User registered successfully: {result['user_id']}")
        return result
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Registration failed: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error during registration: {str(e)}")
        raise handle_exception(e)


@app.post("/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Authenticate user and return JWT tokens.
    
    Validates user credentials and returns access token, ID token, and refresh token.
    
    Args:
        request: Login request with email and password
    
    Returns:
        Login response with tokens and user details
    
    Raises:
        HTTPException: If authentication fails
    """
    logger.info(f"Login request for email: {request.email}")
    
    try:
        auth_service = get_auth_service()
        result = auth_service.login(request.email, request.password)
        
        logger.info(f"User logged in successfully: {result['user_id']}")
        return result
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Login failed: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error during login: {str(e)}")
        raise handle_exception(e)


@app.get("/auth/profile/{user_id}", response_model=ProfileResponse)
async def get_profile(user_id: str, role: Optional[str] = "creator"):
    """
    Retrieve user profile.
    
    Gets user profile information from AWS Cognito.
    
    Args:
        user_id: Cognito user sub (UUID)
        role: User role (optional, defaults to creator)
    
    Returns:
        User profile information
    
    Raises:
        HTTPException: If profile retrieval fails
    """
    logger.info(f"Profile request for user: {user_id}")
    
    try:
        auth_service = get_auth_service()
        result = auth_service.get_profile(user_id, role)
        
        logger.info(f"Profile retrieved successfully for user: {user_id}")
        return result
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Profile retrieval failed: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error during profile retrieval: {str(e)}")
        raise handle_exception(e)


@app.post("/auth/confirm", response_model=ConfirmSignupResponse)
async def confirm_signup(request: ConfirmSignupRequest):
    """
    Confirm user signup with verification code.
    
    Verifies the user's email address using the code sent during registration.
    
    Args:
        request: Confirmation request with email and verification code
    
    Returns:
        Confirmation status
    
    Raises:
        HTTPException: If confirmation fails
    """
    logger.info(f"Confirmation request for email: {request.email}")
    
    try:
        auth_service = get_auth_service()
        result = auth_service.confirm_signup(request.email, request.confirmation_code)
        
        logger.info(f"Signup confirmed successfully for email: {request.email}")
        return result
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Confirmation failed: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error during confirmation: {str(e)}")
        raise handle_exception(e)


@app.post("/auth/resend-code", response_model=ResendCodeResponse)
async def resend_confirmation_code(request: ResendCodeRequest):
    """
    Resend confirmation code to user's email.
    
    Sends a new verification code if the previous one expired or was lost.
    
    Args:
        request: Resend request with email
    
    Returns:
        Resend status
    
    Raises:
        HTTPException: If resend fails
    """
    logger.info(f"Resend code request for email: {request.email}")
    
    try:
        auth_service = get_auth_service()
        result = auth_service.resend_confirmation_code(request.email)
        
        logger.info(f"Confirmation code resent successfully to: {request.email}")
        return result
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Resend code failed: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error during resend code: {str(e)}")
        raise handle_exception(e)


@app.post("/auth/refresh", response_model=RefreshTokenResponse)
async def refresh_token(request: RefreshTokenRequest):
    """
    Refresh access token using refresh token.
    
    Generates new access and ID tokens using a valid refresh token.
    
    Args:
        request: Refresh request with refresh token
    
    Returns:
        New tokens
    
    Raises:
        HTTPException: If token refresh fails
    """
    logger.info("Token refresh request")
    
    try:
        auth_service = get_auth_service()
        result = auth_service.refresh_token(request.refresh_token)
        
        logger.info("Token refreshed successfully")
        return result
        
    except (ValidationError, ExternalServiceError) as e:
        logger.error(f"Token refresh failed: {str(e)}")
        raise handle_exception(e)
    except Exception as e:
        logger.error(f"Unexpected error during token refresh: {str(e)}")
        raise handle_exception(e)


@app.get("/auth/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "authentication",
        "version": "1.0.0"
    }


# Lambda handler
handler = Mangum(app, lifespan="off")
