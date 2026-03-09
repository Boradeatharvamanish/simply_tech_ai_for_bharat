import axios from 'axios';
import { API_BASE_URL } from './config';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auth
export const register = (userData) => api.post('/auth/register', userData);
export const login = (credentials) => api.post('/auth/login', credentials);
export const getProfile = (userId) => api.get(`/auth/profile/${userId}`);

// Creators
export const getCreators = () => api.get('/creators');
export const getCreatorById = (id) => api.get(`/creators/${id}`);

// Campaigns
export const getCampaigns = () => api.get('/campaigns');
export const getCampaignById = (id) => api.get(`/campaigns/${id}`);
export const createCampaign = (data) => api.post('/campaigns', data);

// Matches
export const getMatches = (creatorId) => api.get(`/creators/${creatorId}/matches`);
export const getMatchExplanation = (creatorId, campaignId) => 
  api.get(`/matches/${creatorId}/${campaignId}/explanation`);
export const generateOutreachEmail = (creatorId, campaignId) => 
  api.post(`/matches/${creatorId}/${campaignId}/outreach`);
export const sendOutreachEmail = (data) => api.post('/outreach/send', data);

// Brand Intelligence
export const getMatchedCreators = (brandId) => api.get(`/brands/${brandId}/matched-creators`);
export const getCreatorAnalysis = (brandId, creatorId) => 
  api.get(`/brands/${brandId}/creator-analysis/${creatorId}`);
export const sendBrandMessage = (data) => api.post('/messages/send', data);
// Assignments
export const getAssignments = (userId, role) => 
  role === 'creator' ? api.get(`/creators/${userId}/assignments`) : api.get(`/brands/${userId}/assignments`);
export const getAssignmentById = (id) => api.get(`/assignments/${id}`);
export const createAssignment = (data) => api.post('/assignments', data);
export const updateAssignmentStatus = (id, status, additionalData = {}) => 
  api.put(`/assignments/${id}/status`, { status, ...additionalData });
export const addAssignmentComment = (assignmentId, data) => 
  api.post(`/assignments/${assignmentId}/comments`, data);
export const getAssignmentComments = (assignmentId) => 
  api.get(`/assignments/${assignmentId}/comments`);
export const reviewAssignment = (assignmentId, data) => 
  api.put(`/assignments/${assignmentId}/review`, data);
export const getContentCalendar = (creatorId) => api.get(`/creators/${creatorId}/calendar`);

// Content Generation
export const generateContentFromIdea = (creatorId, idea) => 
  api.post('/content/generate', { 
    creator_id: creatorId, 
    source_type: 'creator_idea', 
    input_text: idea 
  });
export const generateContentFromTrend = (creatorId, trendData) => 
  api.post('/content/generate', { 
    creator_id: creatorId, 
    source_type: 'trend', 
    source_id: trendData.trend_id,
    input_text: trendData.description || trendData.trend_name || ''
  });
export const generateContentFromAssignment = (creatorId, assignmentId) => 
  api.post('/content/generate', { 
    creator_id: creatorId, 
    source_type: 'assignment', 
    source_id: assignmentId,
    input_text: ''
  });
export const getContentIdea = (id) => api.get(`/content/${id}`);
export const generateVoiceover = (scriptText, voiceId = 'Joanna') => 
  api.post('/content/voiceover', { script_text: scriptText, voice_id: voiceId });
export const generateMusicRecommendations = (scriptText, trendData, videoMood = 'energetic') => 
  api.post('/content/music', { script_text: scriptText, trend_data: trendData, video_mood: videoMood });

// Trends
export const getTrends = () => api.get('/trends');
export const getMatchedTrends = (creatorId) => api.get(`/creators/${creatorId}/trends`);

// Performance Prediction
export const predictPreProduction = (data) => api.post('/predictions/pre-production', data);
export const analyzePostProduction = (data) => api.post('/predictions/post-production', data);

// Video Analysis
export const getVideoUploadUrl = (creatorId, filename, contentType) => 
  api.post('/video-analysis/upload-url', { creator_id: creatorId, filename, content_type: contentType });
export const triggerVideoAnalysis = (analysisId, creatorId) => 
  api.post('/video-analysis/analyze', { analysis_id: analysisId, creator_id: creatorId });
export const getVideoAnalysisResults = (analysisId, creatorId) => 
  api.get(`/video-analysis/results/${analysisId}?creator_id=${creatorId}`);

// Notifications
export const getNotifications = (userId) => api.get(`/notifications/${userId}`);
export const markNotificationRead = (id) => api.put(`/notifications/${id}/read`);

// Outreach/Inbox (for brands)
export const getOutreachEmails = (brandId) => api.get(`/brands/${brandId}/outreach`);

export default api;
