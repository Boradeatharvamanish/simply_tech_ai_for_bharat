# Creator-Brand Matching Platform

A full-stack AWS serverless application that connects content creators with brand campaigns using AI-powered matching, intelligent content creation assistance, and ML-based performance prediction.

## 🚀 Live Demo

**Try the application:** [http://creator-brand-platform-frontend.s3-website.ap-south-1.amazonaws.com/login](http://creator-brand-platform-frontend.s3-website.ap-south-1.amazonaws.com/login)

> **Note**: Please use a desktop browser or enable "Desktop Site" mode on mobile devices for the best experience.

## 🎯 Overview

This platform revolutionizes how brands discover and collaborate with content creators by leveraging AI/ML technologies to:

1. **AI-Powered Matching Engine**: Automatically match creators with brand campaigns using semantic embeddings, audience alignment, and performance history
2. **Intelligent Content Creation**: AI-assisted script generation, voiceover synthesis, and trend-based content ideation
3. **Performance Prediction & Analytics**: ML-based performance prediction for pre-production optimization and comprehensive post-production video analysis

## 🧪 Test Accounts

Use the following accounts for testing the web app:

**Creator Account:**
- Email: `shwetali@google.com`
- Password: `Atharva@30`

**Brand Account:**
- Email: `borademathy2004@gmail.com`
- Password: `Atharva@30`

> **Note**: You can also create your own accounts for both creator and brand roles through the registration page.

## ⚠️ Important Notice

**Desktop Only**: This web application is currently optimized for desktop browsers only. 

- ✅ **Recommended**: Access the application on desktop/laptop computers
- ⚠️ **Mobile Access**: If you need to access on mobile devices, please enable "Desktop Site" mode in your mobile browser:
  - **Chrome (Android)**: Menu → ☑️ Desktop site
  - **Safari (iOS)**: AA icon → Request Desktop Website
- 🔮 **Future Update**: Mobile-responsive design will be added in future releases

## 🏗️ Architecture

### Technology Stack

**Backend:**
- AWS Lambda (Python 3.11) with FastAPI and Mangum
- AWS DynamoDB (NoSQL Database)
- AWS S3 (File Storage)
- AWS Bedrock (AI/ML Services)
  - Claude 3 Haiku (Text Generation)
  - Titan Embeddings (Semantic Search)
- Amazon Rekognition (Video Analysis)
- Amazon Transcribe (Speech-to-Text)
- Amazon Polly (Text-to-Speech)
- AWS Cognito (Authentication)
- AWS API Gateway (REST API)

**Frontend:**
- React 18.2.0
- React Router DOM 6.20.0 (Routing)
- Axios 1.6.2 (HTTP Client)
- Recharts 3.8.0 (Data Visualization)
- Vite 5.0.8 (Build Tool)
- Tailwind CSS (Styling)

## 📁 Project Structure

```
creator-brand-matching-platform/
├── src/                                    # Backend Code
│   ├── lambdas/                           # AWS Lambda Functions (API Endpoints)
│   │   ├── auth/                          # Authentication & Authorization
│   │   │   └── handler.py                 # Login, Register, Token Management
│   │   ├── matching/                      # AI-Powered Matching Engine
│   │   │   ├── handler.py                 # Main matching logic
│   │   │   └── handler_simple.py          # Simplified matching
│   │   ├── content/                       # Content Creation Engine
│   │   │   ├── handler.py                 # AI content generation
│   │   │   └── handler_simple.py          # Simplified content generation
│   │   ├── assignment/                    # Assignment Management
│   │   │   └── handler.py                 # Create, update, manage assignments
│   │   ├── notification/                  # Notification System
│   │   │   └── handler.py                 # Send notifications
│   │   ├── prediction/                    # Performance Prediction
│   │   │   └── handler.py                 # ML-based performance prediction
│   │   ├── trend/                         # Trend Analysis
│   │   │   └── handler.py                 # Trending content management
│   │   ├── campaign_simulation/           # Campaign Simulation
│   │   │   └── handler.py                 # Simulate campaign outcomes
│   │   └── model_training/                # ML Model Training
│   │       └── handler.py                 # Train prediction models
│   │
│   └── shared/                            # Shared Business Logic & Utilities
│       ├── config.py                      # Configuration management
│       ├── dynamodb_utils.py              # DynamoDB operations wrapper
│       ├── logger.py                      # Structured logging
│       ├── error_handling.py              # Error handling utilities
│       ├── auth_service.py                # Authentication logic
│       ├── matching_service.py            # Matching algorithm
│       ├── embedding_service.py           # AI embeddings generation
│       ├── text_generation_service.py     # AI text generation
│       ├── bedrock_client.py              # AWS Bedrock AI client
│       ├── creator_profile_service.py     # Creator profile management
│       ├── brand_preference_service.py    # Brand preferences
│       ├── notification_service.py        # Notification logic
│       ├── ml_model_service.py            # ML model operations
│       └── synthetic_data_generator.py    # Synthetic data for cold start
│
├── frontend/                              # Frontend Code
│   ├── src/
│   │   ├── pages/                         # React Page Components
│   │   │   ├── Login.jsx                  # Login page
│   │   │   ├── Register.jsx               # Registration page
│   │   │   ├── Dashboard.jsx              # Main dashboard
│   │   │   ├── Profile.jsx                # User profile management
│   │   │   ├── Campaigns.jsx              # Campaign list (Brand view)
│   │   │   ├── CreateCampaign.jsx         # Create new campaign
│   │   │   ├── Creators.jsx               # Creator discovery (Brand view)
│   │   │   ├── CreatorProfileView.jsx     # View creator profile details
│   │   │   ├── Matches.jsx                # AI-generated matches
│   │   │   ├── Assignments.jsx            # Assignment management
│   │   │   ├── CreateAssignment.jsx       # Create assignment
│   │   │   ├── GenerateContent.jsx        # AI content generation
│   │   │   ├── VideoAnalytics.jsx         # Video performance analytics
│   │   │   ├── Trends.jsx                 # Trending content
│   │   │   ├── Notifications.jsx          # Notifications page
│   │   │   ├── Inbox.jsx                  # Messages/inbox
│   │   │   └── Calendar.jsx               # Calendar view
│   │   ├── App.jsx                        # Main app component with routing
│   │   ├── main.jsx                       # Application entry point
│   │   ├── api.js                         # API client for backend
│   │   ├── config.js                      # Frontend configuration
│   │   ├── App.css                        # Global styles
│   │   └── index.css                      # Base styles
│   ├── package.json                       # Frontend dependencies
│   └── vite.config.js                     # Vite configuration
│
├── deployment/                            # Deployment Configuration
│   ├── template.yaml                      # AWS CloudFormation template
│   └── src/                               # Deployment source files
│
├── .kiro/                                 # Kiro AI Assistant Files
│   └── specs/                             # Design specifications
│       ├── creator-brand-matching-platform/
│       │   └── design.md                  # Main platform design doc
│       └── post-production-video-analysis/
│           └── design.md                  # Video analysis design doc
│
├── requirements.txt                       # Python dependencies
├── .env.example                           # Environment variables template
├── .gitignore                             # Git ignore rules
└── README.md                              # This file
```

## 🚀 Key Features

### For Brands
- **AI-Powered Creator Discovery**: Find the perfect creators using semantic search and ML-based matching
- **Campaign Management**: Create and manage multiple campaigns with detailed requirements
- **Performance Prediction**: Get AI-powered predictions on campaign performance before launch
- **ROI Estimation**: Estimate return on investment based on creator performance history
- **Assignment Tracking**: Track assignment progress and deliverables
- **Video Analytics**: Comprehensive post-production video analysis with sentiment, engagement metrics

### For Creators
- **Smart Matching**: Get matched with relevant brand campaigns automatically
- **AI Content Assistant**: Generate scripts, voiceovers, and content ideas using AI
- **Trend Integration**: Access trending topics and integrate them into content
- **Assignment Management**: View and manage brand assignments
- **Performance Insights**: Track video performance and audience engagement
- **Profile Optimization**: Build comprehensive profiles with portfolio and metrics

### AI/ML Capabilities
- **Semantic Embeddings**: Match creators and brands based on content similarity
- **Cold Start Handling**: Automatic synthetic data generation for new creators
- **Multi-Factor Scoring**: Audience alignment, engagement rate, content quality, budget fit
- **Performance Prediction Models**: Pre and post-production ML models
- **Video Analysis**: Automated video analysis using Amazon Rekognition and Transcribe
- **Natural Language Processing**: AI-powered script generation and content ideation

## 🛠️ Setup & Installation

### Prerequisites

- Python 3.11+
- Node.js 16+ and npm
- AWS CLI configured with appropriate credentials
- AWS account with permissions for:
  - Lambda, DynamoDB, S3, API Gateway
  - Bedrock (Claude 3 Haiku, Titan Embeddings)
  - Cognito, Rekognition, Transcribe, Polly

### Backend Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd creator-brand-matching-platform
```

2. Create and activate virtual environment:
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On Unix/MacOS:
source venv/bin/activate
```

3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your AWS configuration
```

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Update `frontend/src/config.js` with your API Gateway URL

4. Run development server:
```bash
npm run dev
```

5. Build for production:
```bash
npm run build
```

## 🚢 Deployment

### Deploy Backend (AWS Lambda + API Gateway)

1. Navigate to deployment directory:
```bash
cd deployment
```

2. Deploy using AWS SAM or CloudFormation:
```bash
sam build
sam deploy --guided
```

### Deploy Frontend (S3 + CloudFront)

1. Build the frontend:
```bash
cd frontend
npm run build
```

2. Deploy to S3:
```bash
aws s3 sync dist/ s3://your-bucket-name --delete
```

3. Invalidate CloudFront cache (if using):
```bash
aws cloudfront create-invalidation --distribution-id YOUR_DIST_ID --paths "/*"
```

## 🧪 Testing

### Backend Testing
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest tests/test_matching.py
```

### Frontend Testing
```bash
cd frontend
npm run test
```

## 📊 Database Schema

### DynamoDB Tables

1. **Users**: User profiles (creators and brands)
2. **Campaigns**: Brand campaigns
3. **Matches**: AI-generated creator-campaign matches
4. **Assignments**: Creator assignments
5. **Content**: Generated content and scripts
6. **Notifications**: User notifications
7. **Trends**: Trending topics and content
8. **Predictions**: Performance predictions
9. **VideoAnalytics**: Video analysis results

## 🔐 Environment Variables

Required environment variables (see `.env.example`):

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key

# DynamoDB Tables
USERS_TABLE=creator-brand-users
CAMPAIGNS_TABLE=creator-brand-campaigns
MATCHES_TABLE=creator-brand-matches
ASSIGNMENTS_TABLE=creator-brand-assignments

# AWS Bedrock
BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0
BEDROCK_EMBEDDING_MODEL_ID=amazon.titan-embed-text-v1

# Cognito
COGNITO_USER_POOL_ID=your_user_pool_id
COGNITO_CLIENT_ID=your_client_id

# S3
S3_BUCKET=your-content-bucket
```

## 📝 API Endpoints

### Authentication
- `POST /auth/register` - Register new user
- `POST /auth/login` - User login
- `POST /auth/refresh` - Refresh token

### Matching
- `GET /matching/find` - Find matches for creator/campaign
- `POST /matching/generate` - Generate new matches

### Content
- `POST /content/generate-script` - Generate AI script
- `POST /content/generate-voiceover` - Generate voiceover
- `GET /content/trends` - Get trending topics

### Campaigns
- `GET /campaigns` - List campaigns
- `POST /campaigns` - Create campaign
- `GET /campaigns/{id}` - Get campaign details
- `PUT /campaigns/{id}` - Update campaign

### Assignments
- `GET /assignments` - List assignments
- `POST /assignments` - Create assignment
- `PUT /assignments/{id}` - Update assignment

### Predictions
- `POST /prediction/performance` - Predict performance
- `POST /prediction/video-analysis` - Analyze video

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👥 Authors

- Your Name - Initial work

## 🙏 Acknowledgments

- AWS Bedrock for AI/ML capabilities
- React community for excellent frontend tools
- FastAPI for elegant API development

## 📞 Support

For support, email your-email@example.com or open an issue in the repository.

---

**Built with ❤️ using AWS, React, and AI**
