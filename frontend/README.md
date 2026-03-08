# Creator-Brand Matching Platform - Frontend

Hackathon-ready React frontend for the Creator-Brand Matching Platform.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Run Development Server
```bash
npm run dev
```

The app will open at `http://localhost:3000`

### 3. Build for Production
```bash
npm run build
```

## 📁 Project Structure

```
frontend/
├── src/
│   ├── pages/          # Page components
│   │   ├── Dashboard.jsx
│   │   ├── Creators.jsx
│   │   ├── Campaigns.jsx
│   │   ├── Matches.jsx
│   │   └── Trends.jsx
│   ├── App.jsx         # Main app component
│   ├── App.css         # App styles
│   ├── api.js          # API client
│   ├── config.js       # Configuration
│   ├── index.css       # Global styles
│   └── main.jsx        # Entry point
├── index.html
├── package.json
└── vite.config.js
```

## 🎯 Features

- **Dashboard**: Overview with key metrics
- **Creators**: Browse content creator profiles
- **Campaigns**: View active brand campaigns
- **Matches**: AI-powered creator-campaign matches
- **Trends**: Trending topics and insights

## 🔧 Configuration

The API endpoint is configured in `src/config.js`:

```javascript
export const API_BASE_URL = 'https://hz55kwddbj.execute-api.ap-south-1.amazonaws.com/prod';
```

## 🎨 Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool
- **React Router** - Navigation
- **Axios** - HTTP client
- **CSS3** - Styling

## 📱 Pages

### Dashboard
- Platform statistics
- Feature highlights
- Quick overview

### Creators
- Creator profiles
- Follower counts
- Engagement rates
- Top categories

### Campaigns
- Active campaigns
- Brand information
- Campaign objectives
- Target audience

### Matches
- AI match scores
- Match explanations
- Predicted engagement
- Top recommendations

### Trends
- Trending topics
- Category insights
- Engagement metrics
- Popular hashtags

## 🚀 Deployment

### Deploy to S3 + CloudFront

1. Build the app:
```bash
npm run build
```

2. Create S3 bucket:
```bash
aws s3 mb s3://creator-brand-platform-frontend --region ap-south-1
```

3. Configure bucket for static hosting:
```bash
aws s3 website s3://creator-brand-platform-frontend --index-document index.html --error-document index.html
```

4. Upload build files:
```bash
aws s3 sync dist/ s3://creator-brand-platform-frontend --delete
```

5. Make bucket public (for demo):
```bash
aws s3api put-bucket-policy --bucket creator-brand-platform-frontend --policy file://bucket-policy.json
```

## 🎓 For Hackathon Demo

This frontend is designed for quick demos:

1. **Clean UI**: Modern, professional design
2. **Fast Loading**: Optimized performance
3. **Real Data**: Connects to live AWS backend
4. **Responsive**: Works on all screen sizes
5. **Easy to Understand**: Clear code structure

## 🔗 Backend API

The frontend connects to your deployed AWS backend:
- API Gateway: `hz55kwddbj`
- Region: `ap-south-1`
- All 9 Lambda functions integrated

## 💡 Tips

- Use Chrome DevTools to debug API calls
- Check Network tab for API responses
- All API calls are logged to console
- CORS is enabled on the backend

## 🐛 Troubleshooting

**API not responding?**
- Check if backend is deployed
- Verify API URL in `src/config.js`
- Check browser console for errors

**Build errors?**
- Delete `node_modules` and reinstall
- Clear npm cache: `npm cache clean --force`

**Styling issues?**
- Hard refresh: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)

## 📄 License

MIT - Built for hackathon demonstration
