@echo off
echo ========================================
echo Frontend Deployment Script
echo ========================================
echo.

echo Step 1: Building React app...
call npm run build
if errorlevel 1 (
    echo ERROR: Build failed!
    pause
    exit /b 1
)
echo Build complete!
echo.

echo Step 2: Creating S3 bucket...
aws s3 mb s3://creator-brand-platform-frontend --region ap-south-1 2>nul
echo.

echo Step 3: Uploading files to S3...
aws s3 sync dist/ s3://creator-brand-platform-frontend --delete
if errorlevel 1 (
    echo ERROR: Upload failed!
    pause
    exit /b 1
)
echo.

echo Step 4: Configuring static website hosting...
aws s3 website s3://creator-brand-platform-frontend --index-document index.html --error-document index.html
echo.

echo Step 5: Making bucket public...
echo Creating bucket policy...
(
echo {
echo   "Version": "2012-10-17",
echo   "Statement": [
echo     {
echo       "Sid": "PublicReadGetObject",
echo       "Effect": "Allow",
echo       "Principal": "*",
echo       "Action": "s3:GetObject",
echo       "Resource": "arn:aws:s3:::creator-brand-platform-frontend/*"
echo     }
echo   ]
echo }
) > bucket-policy.json

aws s3api put-bucket-policy --bucket creator-brand-platform-frontend --policy file://bucket-policy.json
del bucket-policy.json
echo.

echo ========================================
echo Deployment Complete!
echo ========================================
echo.
echo Your frontend is now live at:
echo http://creator-brand-platform-frontend.s3-website.ap-south-1.amazonaws.com
echo.
pause
