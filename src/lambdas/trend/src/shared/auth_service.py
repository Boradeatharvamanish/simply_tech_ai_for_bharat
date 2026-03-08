"""
Authentication service for AWS Cognito integration.

This module provides functions for user registration, login, and profile retrieval
using AWS Cognito for authentication and authorization.
"""
import boto3
from typing import Dict, Optional
from botocore.exceptions import ClientError
from .config import settings
from .logger import get_logger
from .error_handling import handle_aws_error, ValidationError

logger = get_logger(__name__)


class AuthService:
    """Service for handling authentication operations with AWS Cognito."""
    
    def __init__(self):
        """Initialize the authentication service with Cognito client."""
        self.cognito_client = boto3.client('cognito-idp', region_name=settings.aws_region)
        self.user_pool_id = settings.cognito_user_pool_id
        self.client_id = settings.cognito_client_id
        
        if not self.user_pool_id or not self.client_id:
            raise ValueError("Cognito user pool ID and client ID must be configured")
    
    def register_user(self, user_data: Dict, role: str) -> Dict:
        """
        Register a new user with AWS Cognito and assign role.
        
        Args:
            user_data: Dictionary containing user registration data
                - email: User's email address (required)
                - password: User's password (required)
                - name: User's full name (required)
            role: User role ('creator' or 'brand')
        
        Returns:
            Dictionary containing:
                - user_id: Cognito user sub (UUID)
                - email: User's email
                - role: User's role
                - status: Account status
        
        Raises:
            ValidationError: If required fields are missing or invalid
            ClientError: If Cognito operation fails
        """
        logger.info(f"Registering new user with role: {role}")
        
        # Validate required fields
        required_fields = ['email', 'password', 'name']
        for field in required_fields:
            if field not in user_data or not user_data[field]:
                raise ValidationError(f"Missing required field: {field}")
        
        # Validate role
        valid_roles = ['creator', 'brand', 'admin']
        if role not in valid_roles:
            raise ValidationError(f"Invalid role: {role}. Must be one of {valid_roles}")
        
        email = user_data['email']
        password = user_data['password']
        name = user_data['name']
        
        try:
            # Create user in Cognito
            response = self.cognito_client.sign_up(
                ClientId=self.client_id,
                Username=email,
                Password=password,
                UserAttributes=[
                    {'Name': 'email', 'Value': email},
                    {'Name': 'name', 'Value': name},
                    {'Name': 'custom:role', 'Value': role}
                ]
            )
            
            user_sub = response['UserSub']
            logger.info(f"User created successfully with ID: {user_sub}")
            
            # Add user to appropriate group
            group_name = f"{role}s" if role != 'admin' else 'admins'
            try:
                self.cognito_client.admin_add_user_to_group(
                    UserPoolId=self.user_pool_id,
                    Username=email,
                    GroupName=group_name
                )
                logger.info(f"User added to group: {group_name}")
            except ClientError as e:
                logger.warning(f"Failed to add user to group {group_name}: {str(e)}")
                # Continue even if group assignment fails
            
            return {
                'user_id': user_sub,
                'email': email,
                'name': name,
                'role': role,
                'status': 'UNCONFIRMED',  # Email verification pending
                'message': 'User registered successfully. Please check email for verification code.'
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            
            if error_code == 'UsernameExistsException':
                raise ValidationError(f"User with email {email} already exists")
            elif error_code == 'InvalidPasswordException':
                raise ValidationError("Password does not meet requirements: minimum 8 characters with uppercase, lowercase, numbers, and symbols")
            elif error_code == 'InvalidParameterException':
                raise ValidationError(f"Invalid parameter: {e.response['Error']['Message']}")
            else:
                handle_aws_error(e, "register user")
    
    def login(self, email: str, password: str) -> Dict:
        """
        Authenticate user and return JWT tokens.
        
        Args:
            email: User's email address
            password: User's password
        
        Returns:
            Dictionary containing:
                - access_token: JWT access token (1 hour validity)
                - id_token: JWT ID token (1 hour validity)
                - refresh_token: Refresh token (30 days validity)
                - token_type: Token type (Bearer)
                - expires_in: Token expiration time in seconds
                - user_id: Cognito user sub
                - email: User's email
                - role: User's role
        
        Raises:
            ValidationError: If credentials are invalid
            ClientError: If Cognito operation fails
        """
        logger.info(f"Authenticating user: {email}")
        
        if not email or not password:
            raise ValidationError("Email and password are required")
        
        try:
            # Initiate authentication
            response = self.cognito_client.initiate_auth(
                ClientId=self.client_id,
                AuthFlow='USER_PASSWORD_AUTH',
                AuthParameters={
                    'USERNAME': email,
                    'PASSWORD': password
                }
            )
            
            # Extract tokens
            auth_result = response['AuthenticationResult']
            access_token = auth_result['AccessToken']
            id_token = auth_result['IdToken']
            refresh_token = auth_result['RefreshToken']
            expires_in = auth_result['ExpiresIn']
            
            # Get user attributes from ID token
            user_info = self.cognito_client.get_user(
                AccessToken=access_token
            )
            
            # Extract user details
            user_attributes = {attr['Name']: attr['Value'] for attr in user_info['UserAttributes']}
            user_sub = user_attributes.get('sub')
            user_email = user_attributes.get('email')
            user_role = user_attributes.get('custom:role', 'creator')
            
            logger.info(f"User authenticated successfully: {user_sub}")
            
            return {
                'access_token': access_token,
                'id_token': id_token,
                'refresh_token': refresh_token,
                'token_type': 'Bearer',
                'expires_in': expires_in,
                'user_id': user_sub,
                'email': user_email,
                'role': user_role
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            
            if error_code == 'NotAuthorizedException':
                raise ValidationError("Invalid email or password")
            elif error_code == 'UserNotConfirmedException':
                raise ValidationError("Email not verified. Please check your email for verification code.")
            elif error_code == 'UserNotFoundException':
                raise ValidationError("User not found")
            elif error_code == 'PasswordResetRequiredException':
                raise ValidationError("Password reset required. Please reset your password.")
            else:
                handle_aws_error(e, "authenticate user")
    
    def get_profile(self, user_id: str, role: str) -> Dict:
        """
        Retrieve user profile from Cognito.
        
        Args:
            user_id: Cognito user sub (UUID)
            role: User role ('creator' or 'brand')
        
        Returns:
            Dictionary containing user profile data:
                - user_id: Cognito user sub
                - email: User's email
                - name: User's full name
                - role: User's role
                - email_verified: Whether email is verified
                - status: Account status
        
        Raises:
            ValidationError: If user not found
            ClientError: If Cognito operation fails
        """
        logger.info(f"Retrieving profile for user: {user_id}")
        
        if not user_id:
            raise ValidationError("User ID is required")
        
        try:
            # Get user by sub attribute
            response = self.cognito_client.list_users(
                UserPoolId=self.user_pool_id,
                Filter=f'sub = "{user_id}"',
                Limit=1
            )
            
            if not response['Users']:
                raise ValidationError(f"User not found: {user_id}")
            
            user = response['Users'][0]
            
            # Extract user attributes
            attributes = {attr['Name']: attr['Value'] for attr in user['Attributes']}
            
            profile = {
                'user_id': attributes.get('sub'),
                'email': attributes.get('email'),
                'name': attributes.get('name'),
                'role': attributes.get('custom:role', role),
                'email_verified': attributes.get('email_verified', 'false') == 'true',
                'status': user['UserStatus'],
                'created_at': user['UserCreateDate'].isoformat(),
                'updated_at': user['UserLastModifiedDate'].isoformat()
            }
            
            logger.info(f"Profile retrieved successfully for user: {user_id}")
            return profile
            
        except ClientError as e:
            handle_aws_error(e, "retrieve user profile")
    
    def confirm_signup(self, email: str, confirmation_code: str) -> Dict:
        """
        Confirm user signup with verification code.
        
        Args:
            email: User's email address
            confirmation_code: Verification code sent to email
        
        Returns:
            Dictionary with confirmation status
        
        Raises:
            ValidationError: If confirmation fails
            ClientError: If Cognito operation fails
        """
        logger.info(f"Confirming signup for user: {email}")
        
        try:
            self.cognito_client.confirm_sign_up(
                ClientId=self.client_id,
                Username=email,
                ConfirmationCode=confirmation_code
            )
            
            logger.info(f"Signup confirmed successfully for user: {email}")
            return {
                'status': 'confirmed',
                'message': 'Email verified successfully. You can now log in.'
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            
            if error_code == 'CodeMismatchException':
                raise ValidationError("Invalid verification code")
            elif error_code == 'ExpiredCodeException':
                raise ValidationError("Verification code has expired. Please request a new code.")
            elif error_code == 'NotAuthorizedException':
                raise ValidationError("User is already confirmed")
            else:
                handle_aws_error(e, "confirm signup")
    
    def resend_confirmation_code(self, email: str) -> Dict:
        """
        Resend confirmation code to user's email.
        
        Args:
            email: User's email address
        
        Returns:
            Dictionary with status
        
        Raises:
            ClientError: If Cognito operation fails
        """
        logger.info(f"Resending confirmation code to: {email}")
        
        try:
            self.cognito_client.resend_confirmation_code(
                ClientId=self.client_id,
                Username=email
            )
            
            logger.info(f"Confirmation code resent successfully to: {email}")
            return {
                'status': 'sent',
                'message': 'Verification code sent to your email.'
            }
            
        except ClientError as e:
            handle_aws_error(e, "resend confirmation code")
    
    def refresh_token(self, refresh_token: str) -> Dict:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token: Refresh token from previous login
        
        Returns:
            Dictionary containing new tokens
        
        Raises:
            ValidationError: If refresh token is invalid
            ClientError: If Cognito operation fails
        """
        logger.info("Refreshing access token")
        
        try:
            response = self.cognito_client.initiate_auth(
                ClientId=self.client_id,
                AuthFlow='REFRESH_TOKEN_AUTH',
                AuthParameters={
                    'REFRESH_TOKEN': refresh_token
                }
            )
            
            auth_result = response['AuthenticationResult']
            
            return {
                'access_token': auth_result['AccessToken'],
                'id_token': auth_result['IdToken'],
                'token_type': 'Bearer',
                'expires_in': auth_result['ExpiresIn']
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            
            if error_code == 'NotAuthorizedException':
                raise ValidationError("Invalid or expired refresh token")
            else:
                handle_aws_error(e, "refresh token")


# Global auth service instance (lazy initialization)
_auth_service_instance = None


def get_auth_service() -> AuthService:
    """
    Get or create the global auth service instance.
    
    Returns:
        AuthService instance
    """
    global _auth_service_instance
    if _auth_service_instance is None:
        _auth_service_instance = AuthService()
    return _auth_service_instance


# For backward compatibility
auth_service = None  # Will be initialized on first use
