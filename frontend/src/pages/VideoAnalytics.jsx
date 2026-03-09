import { useState } from 'react';
import axios from 'axios';
import { getVideoUploadUrl, triggerVideoAnalysis, getVideoAnalysisResults } from '../api';

export default function VideoAnalytics({ user }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [analysisId, setAnalysisId] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResults, setAnalysisResults] = useState(null);
  const [error, setError] = useState(null);

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    // Validate file type
    const validTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo'];
    if (!validTypes.includes(file.type)) {
      setError('Please select a valid video file (MP4, MOV, or AVI)');
      return;
    }

    // Validate file size (max 500MB)
    if (file.size > 500 * 1024 * 1024) {
      setError('File size must be less than 500MB');
      return;
    }

    setSelectedFile(file);
    setError(null);
  };

  const uploadAndAnalyze = async () => {
    if (!selectedFile) return;

    // Validate user object and get user ID (handle both 'id' and 'user_id' fields)
    if (!user) {
      setError('User not logged in. Please refresh the page and try again.');
      return;
    }

    const userId = user.id || user.user_id || user.creator_id || user.brand_id;
    
    if (!userId) {
      setError('User ID not found. Please log out and log in again.');
      console.error('User object:', user);
      return;
    }

    setIsUploading(true);
    setError(null);

    try {
      console.log('Uploading video with user ID:', userId);
      console.log('User object:', user);
      
      // Step 1: Get presigned upload URL
      const uploadUrlResponse = await getVideoUploadUrl(
        userId,
        selectedFile.name,
        selectedFile.type
      );

      const { upload_url, analysis_id } = uploadUrlResponse.data;
      setAnalysisId(analysis_id);

      // Step 2: Upload video to S3 using PUT (simpler and more reliable)
      await axios.put(upload_url, selectedFile, {
        headers: {
          'Content-Type': selectedFile.type
        },
        onUploadProgress: (progressEvent) => {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          setUploadProgress(progress);
        }
      });

      setIsUploading(false);
      setIsAnalyzing(true);

      // Step 3: Trigger analysis
      await triggerVideoAnalysis(analysis_id, userId);

      // Step 4: Poll for results
      pollForResults(analysis_id);

    } catch (err) {
      console.error('Upload/Analysis error:', err);
      setError(err.response?.data?.error || 'Failed to upload or analyze video');
      setIsUploading(false);
      setIsAnalyzing(false);
    }
  };

  const pollForResults = async (analysisId) => {
    const maxAttempts = 60; // 5 minutes max
    let attempts = 0;
    
    const userId = user.id || user.user_id || user.creator_id || user.brand_id;

    const poll = async () => {
      try {
        const response = await getVideoAnalysisResults(analysisId, userId);

        const { status, analysis } = response.data;

        if (status === 'complete') {
          setAnalysisResults(analysis);
          setIsAnalyzing(false);
          return;
        } else if (status === 'failed') {
          setError('Analysis failed: ' + (analysis.error_message || 'Unknown error'));
          setIsAnalyzing(false);
          return;
        }

        // Continue polling
        attempts++;
        if (attempts < maxAttempts) {
          setTimeout(poll, 5000); // Poll every 5 seconds
        } else {
          setError('Analysis timeout - please try again');
          setIsAnalyzing(false);
        }
      } catch (err) {
        console.error('Polling error:', err);
        attempts++;
        if (attempts < maxAttempts) {
          setTimeout(poll, 5000);
        } else {
          setError('Failed to retrieve analysis results');
          setIsAnalyzing(false);
        }
      }
    };

    poll();
  };

  return (
    <div style={{ padding: '20px', maxWidth: '1200px', margin: '0 auto' }}>
      <h1>🎬 AI Video Analysis</h1>
      <p style={{ color: '#666', marginBottom: '30px' }}>
        Upload your video for comprehensive AI-powered analysis before publishing
      </p>

      {/* Upload Section */}
      <div style={{
        background: 'white',
        padding: '30px',
        borderRadius: '8px',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
        marginBottom: '30px'
      }}>
        <h2>Upload Video</h2>
        
        <div style={{
          border: '2px dashed #ddd',
          borderRadius: '8px',
          padding: '40px',
          textAlign: 'center',
          marginTop: '20px'
        }}>
          <input
            type="file"
            accept="video/mp4,video/quicktime,video/x-msvideo"
            onChange={handleFileSelect}
            style={{ display: 'none' }}
            id="video-upload"
          />
          <label htmlFor="video-upload" style={{
            cursor: 'pointer',
            color: '#007bff',
            fontSize: '18px'
          }}>
            📁 Click to select video (MP4, MOV, or AVI)
          </label>
          
          {selectedFile && (
            <div style={{ marginTop: '20px' }}>
              <p><strong>Selected:</strong> {selectedFile.name}</p>
              <p><strong>Size:</strong> {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB</p>
            </div>
          )}
        </div>

        {uploadProgress > 0 && uploadProgress < 100 && (
          <div style={{ marginTop: '20px' }}>
            <div style={{
              background: '#f0f0f0',
              borderRadius: '4px',
              height: '20px',
              overflow: 'hidden'
            }}>
              <div style={{
                background: '#007bff',
                height: '100%',
                width: `${uploadProgress}%`,
                transition: 'width 0.3s'
              }} />
            </div>
            <p style={{ textAlign: 'center', marginTop: '10px' }}>
              Uploading: {uploadProgress}%
            </p>
          </div>
        )}

        <button
          onClick={uploadAndAnalyze}
          disabled={!selectedFile || isUploading || isAnalyzing}
          style={{
            marginTop: '20px',
            padding: '12px 30px',
            background: (!selectedFile || isUploading || isAnalyzing) ? '#ccc' : '#007bff',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: (!selectedFile || isUploading || isAnalyzing) ? 'not-allowed' : 'pointer',
            fontSize: '16px',
            width: '100%'
          }}
        >
          {isUploading ? '⏳ Uploading...' : isAnalyzing ? '🔄 Analyzing...' : '🚀 Upload & Analyze'}
        </button>

        {error && (
          <div style={{
            marginTop: '20px',
            padding: '15px',
            background: '#fee',
            border: '1px solid #fcc',
            borderRadius: '4px',
            color: '#c00'
          }}>
            ⚠️ {error}
          </div>
        )}
      </div>

      {/* Analysis Results */}
      {isAnalyzing && (
        <div style={{
          background: 'white',
          padding: '30px',
          borderRadius: '8px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
          textAlign: 'center'
        }}>
          <div style={{ fontSize: '48px', marginBottom: '20px' }}>🔄</div>
          <h2>Analyzing Your Video...</h2>
          <p style={{ color: '#666' }}>
            This may take a few minutes. We're analyzing visual content, speech, sentiment, and generating AI feedback.
          </p>
        </div>
      )}

      {analysisResults && analysisResults.status === 'complete' && (
        <div>
          {/* Demo Mode Banner */}
          <div style={{
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            color: 'white',
            padding: '20px 30px',
            borderRadius: '8px',
            marginBottom: '20px',
            boxShadow: '0 4px 12px rgba(102, 126, 234, 0.3)',
            border: '2px solid rgba(255, 255, 255, 0.2)'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontSize: '24px', marginRight: '12px' }}>ℹ️</span>
              <h3 style={{ margin: 0, fontSize: '20px', fontWeight: '600' }}>Demo Mode - Sample Analysis Data</h3>
            </div>
            <p style={{ margin: '8px 0 0 36px', fontSize: '14px', lineHeight: '1.6', opacity: 0.95 }}>
              The analysis results shown below are sample data for demonstration purposes. 
              In production, this feature will use Amazon Rekognition for visual analysis, 
              Amazon Transcribe for speech analysis, and FFmpeg for technical analysis to provide 
              real AI-powered insights from your uploaded videos.
            </p>
          </div>

          {/* Performance Predictions */}
          <div style={{
            background: 'white',
            padding: '30px',
            borderRadius: '8px',
            boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
            marginBottom: '20px'
          }}>
            <h2>📊 Performance Predictions</h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '20px', marginTop: '20px' }}>
              <MetricCard
                title="Engagement Rate"
                value={`${(analysisResults.predictions?.predicted_engagement_rate || 0).toFixed(1)}%`}
                icon="❤️"
              />
              <MetricCard
                title="Watch Retention"
                value={`${(analysisResults.predictions?.predicted_watch_retention || 0).toFixed(1)}%`}
                icon="👁️"
              />
              <MetricCard
                title="Viral Potential"
                value={`${(analysisResults.predictions?.viral_potential_score || 0).toFixed(0)}/100`}
                icon="🚀"
              />
              <MetricCard
                title="Estimated Views"
                value={(analysisResults.predictions?.estimated_reach?.expected_views || 0).toLocaleString()}
                icon="📈"
              />
            </div>
          </div>

          {/* AI Feedback */}
          {analysisResults.ai_feedback && (
            <div style={{
              background: 'white',
              padding: '30px',
              borderRadius: '8px',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
              marginBottom: '20px'
            }}>
              <h2>🤖 AI Feedback</h2>
              
              {analysisResults.ai_feedback.summary && (
                <p style={{ fontSize: '16px', lineHeight: '1.6', marginTop: '15px' }}>
                  {analysisResults.ai_feedback.summary}
                </p>
              )}

              {analysisResults.ai_feedback.strengths?.length > 0 && (
                <div style={{ marginTop: '20px' }}>
                  <h3 style={{ color: '#28a745' }}>✅ Strengths</h3>
                  <ul>
                    {analysisResults.ai_feedback.strengths.map((strength, idx) => (
                      <li key={idx} style={{ marginBottom: '8px' }}>{strength}</li>
                    ))}
                  </ul>
                </div>
              )}

              {analysisResults.ai_feedback.weaknesses?.length > 0 && (
                <div style={{ marginTop: '20px' }}>
                  <h3 style={{ color: '#dc3545' }}>⚠️ Areas for Improvement</h3>
                  <ul>
                    {analysisResults.ai_feedback.weaknesses.map((weakness, idx) => (
                      <li key={idx} style={{ marginBottom: '8px' }}>{weakness}</li>
                    ))}
                  </ul>
                </div>
              )}

              {analysisResults.ai_feedback.suggestions?.length > 0 && (
                <div style={{ marginTop: '20px' }}>
                  <h3 style={{ color: '#007bff' }}>💡 Actionable Suggestions</h3>
                  {analysisResults.ai_feedback.suggestions.map((suggestion, idx) => (
                    <div key={idx} style={{
                      padding: '15px',
                      background: '#f8f9fa',
                      borderRadius: '4px',
                      marginBottom: '10px',
                      borderLeft: `4px solid ${
                        suggestion.priority === 'HIGH' ? '#dc3545' :
                        suggestion.priority === 'MEDIUM' ? '#ffc107' : '#28a745'
                      }`
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px' }}>
                        <span style={{ fontWeight: 'bold' }}>
                          {suggestion.priority || 'MEDIUM'} Priority
                        </span>
                        <span style={{
                          background: '#007bff',
                          color: 'white',
                          padding: '2px 8px',
                          borderRadius: '3px',
                          fontSize: '12px'
                        }}>
                          {suggestion.category || 'general'}
                        </span>
                      </div>
                      <p style={{ margin: '5px 0' }}>{suggestion.text || suggestion}</p>
                      {suggestion.impact && (
                        <p style={{ fontSize: '14px', color: '#666', margin: '5px 0' }}>
                          Impact: {suggestion.impact}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Visual Analysis */}
          {analysisResults.visual_analysis && (
            <div style={{
              background: 'white',
              padding: '30px',
              borderRadius: '8px',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
              marginBottom: '20px'
            }}>
              <h2>👁️ Visual Analysis</h2>
              
              <div style={{ marginTop: '20px' }}>
                <h3>Quality Score: {analysisResults.visual_analysis.visual_quality_score?.toFixed(1)}/100</h3>
                
                {analysisResults.visual_analysis.objects_detected?.length > 0 && (
                  <div style={{ marginTop: '15px' }}>
                    <h4>Objects Detected:</h4>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', marginTop: '10px' }}>
                      {analysisResults.visual_analysis.objects_detected.map((obj, idx) => (
                        <span key={idx} style={{
                          background: '#e3f2fd',
                          padding: '5px 12px',
                          borderRadius: '15px',
                          fontSize: '14px'
                        }}>
                          {obj.name} ({obj.confidence.toFixed(0)}%)
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {analysisResults.visual_analysis.scenes_detected?.length > 0 && (
                  <div style={{ marginTop: '15px' }}>
                    <h4>Scenes Detected:</h4>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', marginTop: '10px' }}>
                      {analysisResults.visual_analysis.scenes_detected.map((scene, idx) => (
                        <span key={idx} style={{
                          background: '#fff3cd',
                          padding: '5px 12px',
                          borderRadius: '15px',
                          fontSize: '14px'
                        }}>
                          {scene.name} ({scene.confidence.toFixed(0)}%)
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Speech Analysis */}
          {analysisResults.speech_analysis && analysisResults.speech_analysis.transcript && (
            <div style={{
              background: 'white',
              padding: '30px',
              borderRadius: '8px',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
              marginBottom: '20px'
            }}>
              <h2>🎤 Speech Analysis</h2>
              
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '15px', marginTop: '20px' }}>
                <div>
                  <p style={{ color: '#666', fontSize: '14px' }}>Clarity Score</p>
                  <p style={{ fontSize: '24px', fontWeight: 'bold' }}>
                    {analysisResults.speech_analysis.clarity_score?.toFixed(0)}/100
                  </p>
                </div>
                <div>
                  <p style={{ color: '#666', fontSize: '14px' }}>Word Count</p>
                  <p style={{ fontSize: '24px', fontWeight: 'bold' }}>
                    {analysisResults.speech_analysis.word_count}
                  </p>
                </div>
                <div>
                  <p style={{ color: '#666', fontSize: '14px' }}>Filler Words</p>
                  <p style={{ fontSize: '24px', fontWeight: 'bold' }}>
                    {analysisResults.speech_analysis.filler_words?.total_count || 0}
                  </p>
                </div>
              </div>

              <div style={{ marginTop: '20px' }}>
                <h4>Transcript:</h4>
                <div style={{
                  background: '#f8f9fa',
                  padding: '15px',
                  borderRadius: '4px',
                  maxHeight: '200px',
                  overflow: 'auto',
                  fontSize: '14px',
                  lineHeight: '1.6'
                }}>
                  {analysisResults.speech_analysis.transcript}
                </div>
              </div>
            </div>
          )}

          {/* Sentiment Analysis */}
          {analysisResults.sentiment_analysis && (
            <div style={{
              background: 'white',
              padding: '30px',
              borderRadius: '8px',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
            }}>
              <h2>💭 Sentiment Analysis</h2>
              
              <div style={{ marginTop: '20px' }}>
                <h3>Overall Sentiment: {analysisResults.sentiment_analysis.overall_sentiment}</h3>
                
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '15px', marginTop: '15px' }}>
                  <SentimentBar
                    label="Positive"
                    value={analysisResults.sentiment_analysis.sentiment_scores?.positive || 0}
                    color="#28a745"
                  />
                  <SentimentBar
                    label="Negative"
                    value={analysisResults.sentiment_analysis.sentiment_scores?.negative || 0}
                    color="#dc3545"
                  />
                  <SentimentBar
                    label="Neutral"
                    value={analysisResults.sentiment_analysis.sentiment_scores?.neutral || 0}
                    color="#6c757d"
                  />
                  <SentimentBar
                    label="Mixed"
                    value={analysisResults.sentiment_analysis.sentiment_scores?.mixed || 0}
                    color="#ffc107"
                  />
                </div>

                {analysisResults.sentiment_analysis.key_phrases?.length > 0 && (
                  <div style={{ marginTop: '20px' }}>
                    <h4>Key Phrases:</h4>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', marginTop: '10px' }}>
                      {analysisResults.sentiment_analysis.key_phrases.map((phrase, idx) => (
                        <span key={idx} style={{
                          background: '#d4edda',
                          padding: '5px 12px',
                          borderRadius: '15px',
                          fontSize: '14px'
                        }}>
                          {phrase.text}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function MetricCard({ title, value, icon }) {
  return (
    <div style={{
      background: '#f8f9fa',
      padding: '20px',
      borderRadius: '8px',
      textAlign: 'center'
    }}>
      <div style={{ fontSize: '32px', marginBottom: '10px' }}>{icon}</div>
      <p style={{ color: '#666', fontSize: '14px', marginBottom: '5px' }}>{title}</p>
      <p style={{ fontSize: '24px', fontWeight: 'bold' }}>{value}</p>
    </div>
  );
}

function SentimentBar({ label, value, color }) {
  return (
    <div>
      <p style={{ fontSize: '14px', marginBottom: '5px' }}>{label}</p>
      <div style={{
        background: '#f0f0f0',
        borderRadius: '4px',
        height: '30px',
        overflow: 'hidden'
      }}>
        <div style={{
          background: color,
          height: '100%',
          width: `${value * 100}%`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'white',
          fontSize: '12px',
          fontWeight: 'bold'
        }}>
          {(value * 100).toFixed(0)}%
        </div>
      </div>
    </div>
  );
}
