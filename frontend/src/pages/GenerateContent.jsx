import { useState, useEffect } from 'react'
import { 
  generateContentFromIdea, 
  generateContentFromTrend, 
  generateContentFromAssignment,
  getTrends,
  getAssignments,
  predictPreProduction,
  generateVoiceover,
  generateMusicRecommendations
} from '../api'

function GenerateContent({ user }) {
  const [activeTab, setActiveTab] = useState('idea')
  const [idea, setIdea] = useState('')
  const [trends, setTrends] = useState([])
  const [assignments, setAssignments] = useState([])
  const [selectedTrend, setSelectedTrend] = useState(null)
  const [selectedAssignment, setSelectedAssignment] = useState(null)
  const [generating, setGenerating] = useState(false)
  const [generatedContent, setGeneratedContent] = useState(null)
  const [prediction, setPrediction] = useState(null)
  const [loadingPrediction, setLoadingPrediction] = useState(false)
  const [generatingVoiceover, setGeneratingVoiceover] = useState(false)
  const [voiceoverData, setVoiceoverData] = useState(null)
  const [generatingMusic, setGeneratingMusic] = useState(false)
  const [musicData, setMusicData] = useState(null)

  useEffect(() => {
    if (activeTab === 'trend') {
      loadTrends()
    } else if (activeTab === 'assignment') {
      loadAssignments()
    }
  }, [activeTab])

  const loadTrends = async () => {
    try {
      const response = await getTrends()
      // Handle both array and object responses
      const trendsData = Array.isArray(response.data) ? response.data : (response.data?.trends || [])
      setTrends(trendsData)
    } catch (error) {
      console.error('Error loading trends:', error)
    }
  }

  const loadAssignments = async () => {
    try {
      const userId = user.user_id || user.id || user.creator_id
      const response = await getAssignments(userId, 'creator')
      setAssignments(response.data || [])
    } catch (error) {
      console.error('Error loading assignments:', error)
    }
  }

  const handleGenerate = async () => {
    setGenerating(true)
    setGeneratedContent(null)
    setPrediction(null)
    setVoiceoverData(null)
    setMusicData(null)
    
    try {
      let response
      const userId = user.user_id || user.id || user.creator_id
      
      if (activeTab === 'idea') {
        response = await generateContentFromIdea(userId, idea)
      } else if (activeTab === 'trend') {
        // Find the full trend object
        const trendData = trends.find(t => t.trend_id === selectedTrend)
        response = await generateContentFromTrend(userId, trendData)
      } else if (activeTab === 'assignment') {
        response = await generateContentFromAssignment(userId, selectedAssignment)
      }
      
      setGeneratedContent(response.data)
    } catch (error) {
      console.error('Error generating content:', error)
      setGeneratedContent({ error: 'Failed to generate content. Please try again.' })
    } finally {
      setGenerating(false)
    }
  }

  const handleGenerateVoiceover = async () => {
    if (!generatedContent) return
    
    setGeneratingVoiceover(true)
    try {
      // Build full script text from scenes or fallback fields
      let scriptText = ''
      
      if (generatedContent.scenes && generatedContent.scenes.length > 0) {
        scriptText = generatedContent.scenes.map(scene => scene.script).join(' ')
      } else {
        scriptText = `${generatedContent.hook || ''} ${generatedContent.introduction || ''} ${generatedContent.main_content || ''} ${generatedContent.cta || ''}`
      }
      
      const response = await generateVoiceover(scriptText, 'Joanna')
      setVoiceoverData(response.data)
      
      if (response.data.success && response.data.audio_base64) {
        // Create audio element and play
        const audio = new Audio(`data:audio/mp3;base64,${response.data.audio_base64}`)
        audio.play()
      }
    } catch (error) {
      console.error('Error generating voiceover:', error)
      setVoiceoverData({ success: false, message: 'Failed to generate voiceover' })
    } finally {
      setGeneratingVoiceover(false)
    }
  }

  const handleGenerateMusic = async () => {
    if (!generatedContent) return
    
    setGeneratingMusic(true)
    try {
      // Build script text
      let scriptText = ''
      if (generatedContent.full_script) {
        scriptText = generatedContent.full_script
      } else if (generatedContent.scenes && generatedContent.scenes.length > 0) {
        scriptText = generatedContent.scenes.map(scene => scene.script).join(' ')
      } else {
        scriptText = `${generatedContent.hook || ''} ${generatedContent.introduction || ''} ${generatedContent.main_content || ''}`
      }
      
      // Get trend data if available
      const trendData = selectedTrend ? trends.find(t => t.trend_id === selectedTrend) : generatedContent
      
      const response = await generateMusicRecommendations(scriptText, trendData || {}, 'energetic')
      setMusicData(response.data)
    } catch (error) {
      console.error('Error generating music recommendations:', error)
      setMusicData({ success: false, message: 'Failed to generate music recommendations' })
    } finally {
      setGeneratingMusic(false)
    }
  }

  const handlePredictPerformance = async () => {
    if (!generatedContent) return
    
    setLoadingPrediction(true)
    try {
      const scriptText = `${generatedContent.hook} ${generatedContent.introduction} ${generatedContent.main_content}`
      const userId = user.user_id || user.id || user.creator_id
      const response = await predictPreProduction({
        script_text: scriptText,
        creator_id: userId
      })
      setPrediction(response.data)
    } catch (error) {
      console.error('Error predicting performance:', error)
      setPrediction({ error: 'Failed to predict performance' })
    } finally {
      setLoadingPrediction(false)
    }
  }

  const canGenerate = () => {
    if (activeTab === 'idea') return idea.trim().length > 0
    if (activeTab === 'trend') return selectedTrend !== null
    if (activeTab === 'assignment') return selectedAssignment !== null
    return false
  }

  return (
    <div className="generate-content-page">
      <div className="page-header">
        <h1>✨ AI Content Studio</h1>
        <p>Generate professional scripts from ideas, trends, or assignments</p>
      </div>

      <div className="tabs">
        <button 
          className={`tab ${activeTab === 'idea' ? 'active' : ''}`}
          onClick={() => setActiveTab('idea')}
        >
          💡 From Idea
        </button>
        <button 
          className={`tab ${activeTab === 'trend' ? 'active' : ''}`}
          onClick={() => setActiveTab('trend')}
        >
          📈 From Trend
        </button>
        <button 
          className={`tab ${activeTab === 'assignment' ? 'active' : ''}`}
          onClick={() => setActiveTab('assignment')}
        >
          📋 From Assignment
        </button>
      </div>

      <div className="tab-content">
        {activeTab === 'idea' && (
          <div className="input-section">
            <h3>Enter Your Content Idea</h3>
            <textarea
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
              placeholder="Describe your video idea... (e.g., 'A tutorial on how to make the perfect morning routine')"
              rows={6}
              className="idea-input"
            />
          </div>
        )}

        {activeTab === 'trend' && (
          <div className="selection-section">
            <h3>Select a Trending Topic</h3>
            {trends.length === 0 ? (
              <p>Loading trends...</p>
            ) : (
              <div className="trends-grid">
                {trends.map((trend) => (
                  <div 
                    key={trend.trend_id}
                    className={`trend-card ${selectedTrend === trend.trend_id ? 'selected' : ''}`}
                    onClick={() => setSelectedTrend(trend.trend_id)}
                  >
                    <div className="trend-header">
                      <h4>{trend.topic || trend.trend_name}</h4>
                      <span className="trend-score">🔥 {trend.popularity_score || Math.round((trend.trend_score || 80))}%</span>
                    </div>
                    <p className="trend-category">
                      <span className="category-badge">{trend.category}</span>
                      {trend.sub_niche && (
                        <span className="sub-niche-badge" style={{marginLeft: '8px', background: '#e0f2fe', color: '#0369a1', padding: '2px 6px', borderRadius: '4px', fontSize: '11px'}}>
                          {trend.sub_niche}
                        </span>
                      )}
                    </p>
                    {trend.specific_topic && (
                      <p style={{fontSize: '12px', color: '#667eea', marginTop: '4px'}}>
                        💡 {trend.specific_topic}
                      </p>
                    )}
                    <p className="trend-description" style={{fontSize: '13px', color: '#666', marginTop: '8px'}}>
                      {trend.description}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'assignment' && (
          <div className="selection-section">
            <h3>Select an Assignment</h3>
            {assignments.length === 0 ? (
              <p>No assignments available</p>
            ) : (
              <div className="assignments-grid">
                {assignments.map((assignment) => (
                  <div 
                    key={assignment.assignment_id}
                    className={`assignment-card ${selectedAssignment === assignment.assignment_id ? 'selected' : ''}`}
                    onClick={() => setSelectedAssignment(assignment.assignment_id)}
                  >
                    <h4>{assignment.campaign_name}</h4>
                    <p>{assignment.brief}</p>
                    <p className="assignment-deadline">Due: {assignment.deadline}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <button 
          onClick={handleGenerate}
          disabled={!canGenerate() || generating}
          className="btn-primary btn-large"
        >
          {generating ? '✨ Generating...' : '✨ Generate Script'}
        </button>
      </div>

      {generatedContent && !generatedContent.error && (
        <div className="generated-content">
          <h2>📝 Generated Script</h2>
          
          {generatedContent.trend_name && (
            <div className="script-header">
              <h3>🔥 {generatedContent.trend_name}</h3>
              <p>
                <span className="category-badge">{generatedContent.category}</span>
                {generatedContent.sub_niche && (
                  <span className="sub-niche-badge" style={{marginLeft: '8px'}}>
                    {generatedContent.sub_niche}
                  </span>
                )}
              </p>
              {generatedContent.estimated_duration && (
                <p style={{color: '#666', fontSize: '14px'}}>
                  ⏱️ Estimated Duration: {generatedContent.estimated_duration}
                </p>
              )}
            </div>
          )}
          
          <div className="script-section">
            <h3>🎣 Hook</h3>
            <p>{generatedContent.hook}</p>
          </div>
          
          {generatedContent.scenes && generatedContent.scenes.length > 0 ? (
            <div className="scenes-section">
              <h3>🎬 Scene Breakdown</h3>
              {generatedContent.scenes.map((scene, index) => (
                <div key={index} className="scene-card">
                  <h4>{scene.title}</h4>
                  {scene.description && (
                    <p className="scene-description">{scene.description}</p>
                  )}
                  {scene.script && (
                    <div className="scene-script">
                      <strong>Script:</strong>
                      <p>{scene.script}</p>
                    </div>
                  )}
                  {scene.shooting_tips && (
                    <div className="scene-tips">
                      <strong>📸 Shooting Tips:</strong>
                      <p>{scene.shooting_tips}</p>
                    </div>
                  )}
                  {scene.visuals && (
                    <div className="scene-visuals">
                      <strong>🎨 Visuals:</strong>
                      <p>{scene.visuals}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : generatedContent.full_script ? (
            <div className="full-script-section">
              <h3>📝 AI-Generated Script</h3>
              <div className="ai-badge" style={{display: 'inline-block', background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white', padding: '6px 12px', borderRadius: '20px', fontSize: '12px', fontWeight: '600', marginBottom: '16px'}}>
                ✨ Powered by Amazon Nova 2 Lite
              </div>
              <div className="script-content" style={{
                background: 'linear-gradient(to bottom, #ffffff, #f8f9fa)',
                border: '1px solid #e2e8f0',
                borderRadius: '12px',
                padding: '24px',
                boxShadow: '0 2px 8px rgba(0,0,0,0.05)'
              }}>
                {generatedContent.full_script.split('\n').map((line, index) => {
                  const trimmed = line.trim();
                  
                  // Main headings (##)
                  if (trimmed.startsWith('## ')) {
                    return (
                      <h2 key={index} style={{
                        fontSize: '24px',
                        fontWeight: '700',
                        color: '#1a202c',
                        marginTop: index === 0 ? '0' : '32px',
                        marginBottom: '16px',
                        paddingBottom: '8px',
                        borderBottom: '2px solid #667eea'
                      }}>
                        {trimmed.replace('## ', '')}
                      </h2>
                    );
                  }
                  
                  // Sub headings (###)
                  if (trimmed.startsWith('### ')) {
                    return (
                      <h3 key={index} style={{
                        fontSize: '18px',
                        fontWeight: '600',
                        color: '#2d3748',
                        marginTop: '24px',
                        marginBottom: '12px'
                      }}>
                        {trimmed.replace('### ', '')}
                      </h3>
                    );
                  }
                  
                  // Bold text (**text**)
                  if (trimmed.startsWith('**') && trimmed.endsWith('**')) {
                    return (
                      <p key={index} style={{
                        fontSize: '16px',
                        fontWeight: '600',
                        color: '#2d3748',
                        marginTop: '16px',
                        marginBottom: '8px'
                      }}>
                        {trimmed.replace(/\*\*/g, '')}
                      </p>
                    );
                  }
                  
                  // List items (-)
                  if (trimmed.startsWith('- ')) {
                    return (
                      <li key={index} style={{
                        fontSize: '15px',
                        lineHeight: '1.7',
                        color: '#4a5568',
                        marginLeft: '20px',
                        marginBottom: '8px',
                        listStyleType: 'disc'
                      }}>
                        {trimmed.replace('- ', '')}
                      </li>
                    );
                  }
                  
                  // Numbered lists (1., 2., etc)
                  if (/^\d+\.\s/.test(trimmed)) {
                    return (
                      <li key={index} style={{
                        fontSize: '15px',
                        lineHeight: '1.7',
                        color: '#4a5568',
                        marginLeft: '20px',
                        marginBottom: '8px',
                        listStyleType: 'decimal'
                      }}>
                        {trimmed.replace(/^\d+\.\s/, '')}
                      </li>
                    );
                  }
                  
                  // Empty lines
                  if (trimmed === '') {
                    return <div key={index} style={{height: '12px'}} />;
                  }
                  
                  // Regular paragraphs
                  return (
                    <p key={index} style={{
                      fontSize: '15px',
                      lineHeight: '1.8',
                      color: '#4a5568',
                      marginBottom: '12px'
                    }}>
                      {trimmed}
                    </p>
                  );
                })}
              </div>
            </div>
          ) : (
            <>
              {generatedContent.introduction && (
                <div className="script-section">
                  <h3>👋 Introduction</h3>
                  <p>{generatedContent.introduction}</p>
                </div>
              )}
              
              {generatedContent.main_content && (
                <div className="script-section">
                  <h3>📖 Main Content</h3>
                  <p>{generatedContent.main_content}</p>
                </div>
              )}
            </>
          )}
          
          <div className="script-section">
            <h3>🎯 Call to Action</h3>
            <p>{generatedContent.cta}</p>
          </div>
          
          {generatedContent.shooting_tips && generatedContent.shooting_tips.length > 0 && (
            <div className="shooting-tips-section">
              <h3>📸 Pro Shooting Tips</h3>
              <ul>
                {generatedContent.shooting_tips.map((tip, index) => (
                  <li key={index}>{tip}</li>
                ))}
              </ul>
            </div>
          )}
          
          {generatedContent.visual_suggestions && generatedContent.visual_suggestions.length > 0 && (
            <div className="visual-suggestions-section">
              <h3>🎨 Visual Suggestions</h3>
              <ul>
                {generatedContent.visual_suggestions.map((suggestion, index) => (
                  <li key={index}>{suggestion}</li>
                ))}
              </ul>
            </div>
          )}
          
          {generatedContent.content_ideas && generatedContent.content_ideas.length > 0 && (
            <div className="content-ideas-section">
              <h3>💡 Content Ideas</h3>
              <ul>
                {generatedContent.content_ideas.map((idea, index) => (
                  <li key={index}>{idea}</li>
                ))}
              </ul>
            </div>
          )}
          
          {generatedContent.hashtags && generatedContent.hashtags.length > 0 && (
            <div className="hashtags-section">
              <h3>🏷️ Suggested Hashtags</h3>
              <p>{generatedContent.hashtags.join(' ')}</p>
            </div>
          )}

          <div className="content-actions">
            <button 
              onClick={handleGenerateMusic}
              disabled={generatingMusic}
              className="btn-secondary"
              style={{background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white', border: 'none'}}
            >
              {generatingMusic ? '🎵 Generating...' : '🎵 AI Music Recommendations'}
            </button>
            <button 
              onClick={handlePredictPerformance}
              disabled={loadingPrediction}
              className="btn-primary"
            >
              {loadingPrediction ? '🔮 Predicting...' : '🔮 Predict Performance'}
            </button>
          </div>

          {musicData && musicData.success && (
            <div className="music-recommendations-section" style={{
              background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
              borderRadius: '16px',
              padding: '32px',
              marginTop: '24px',
              color: 'white',
              boxShadow: '0 8px 24px rgba(102, 126, 234, 0.3)'
            }}>
              <div style={{display: 'flex', alignItems: 'center', marginBottom: '24px'}}>
                <h2 style={{margin: 0, fontSize: '28px', fontWeight: '700'}}>🎵 AI Music Recommendations</h2>
                {musicData.ai_generated && (
                  <span style={{
                    marginLeft: '12px',
                    background: 'rgba(255,255,255,0.2)',
                    padding: '6px 12px',
                    borderRadius: '20px',
                    fontSize: '12px',
                    fontWeight: '600'
                  }}>
                    ✨ Powered by Amazon Nova 2 Lite
                  </span>
                )}
              </div>

              {musicData.quick_summary && (
                <div style={{
                  background: 'rgba(255,255,255,0.15)',
                  borderRadius: '12px',
                  padding: '20px',
                  marginBottom: '24px',
                  backdropFilter: 'blur(10px)'
                }}>
                  <h3 style={{marginTop: 0, fontSize: '18px', fontWeight: '600'}}>Quick Summary</h3>
                  <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px'}}>
                    <div>
                      <div style={{fontSize: '12px', opacity: 0.9, marginBottom: '4px'}}>Genre</div>
                      <div style={{fontSize: '16px', fontWeight: '600'}}>{musicData.quick_summary.primary_genre}</div>
                    </div>
                    <div>
                      <div style={{fontSize: '12px', opacity: 0.9, marginBottom: '4px'}}>Tempo</div>
                      <div style={{fontSize: '16px', fontWeight: '600'}}>{musicData.quick_summary.tempo}</div>
                    </div>
                    <div>
                      <div style={{fontSize: '12px', opacity: 0.9, marginBottom: '4px'}}>Mood</div>
                      <div style={{fontSize: '16px', fontWeight: '600'}}>{musicData.quick_summary.mood}</div>
                    </div>
                  </div>
                  {musicData.quick_summary.top_references && musicData.quick_summary.top_references.length > 0 && (
                    <div style={{marginTop: '16px'}}>
                      <div style={{fontSize: '12px', opacity: 0.9, marginBottom: '8px'}}>Reference Tracks</div>
                      <div style={{fontSize: '14px'}}>
                        {musicData.quick_summary.top_references.map((ref, i) => (
                          <div key={i} style={{marginBottom: '4px'}}>🎧 {ref}</div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              <div style={{
                background: 'rgba(255,255,255,0.95)',
                borderRadius: '12px',
                padding: '24px',
                color: '#2d3748',
                maxHeight: '500px',
                overflowY: 'auto'
              }}>
                {musicData.full_recommendations.split('\n').map((line, index) => {
                  const trimmed = line.trim();
                  
                  if (trimmed.startsWith('## ')) {
                    return (
                      <h3 key={index} style={{
                        fontSize: '20px',
                        fontWeight: '700',
                        color: '#667eea',
                        marginTop: index === 0 ? '0' : '24px',
                        marginBottom: '12px',
                        paddingBottom: '8px',
                        borderBottom: '2px solid #667eea'
                      }}>
                        {trimmed.replace('## ', '')}
                      </h3>
                    );
                  }
                  
                  if (trimmed.startsWith('**') && trimmed.endsWith('**')) {
                    return (
                      <p key={index} style={{
                        fontSize: '15px',
                        fontWeight: '600',
                        color: '#2d3748',
                        marginTop: '12px',
                        marginBottom: '6px'
                      }}>
                        {trimmed.replace(/\*\*/g, '')}
                      </p>
                    );
                  }
                  
                  if (trimmed.startsWith('- ')) {
                    return (
                      <li key={index} style={{
                        fontSize: '14px',
                        lineHeight: '1.6',
                        color: '#4a5568',
                        marginLeft: '20px',
                        marginBottom: '6px',
                        listStyleType: 'disc'
                      }}>
                        {trimmed.replace('- ', '')}
                      </li>
                    );
                  }
                  
                  if (trimmed === '') {
                    return <div key={index} style={{height: '8px'}} />;
                  }
                  
                  return (
                    <p key={index} style={{
                      fontSize: '14px',
                      lineHeight: '1.7',
                      color: '#4a5568',
                      marginBottom: '8px'
                    }}>
                      {trimmed}
                    </p>
                  );
                })}
              </div>
            </div>
          )}

          {musicData && !musicData.success && (
            <div className="error-message">
              <p>{musicData.message}</p>
            </div>
          )}

          {voiceoverData && voiceoverData.success && (
            <div className="voiceover-section">
              <h3>🎤 Voiceover Generated</h3>
              <p>✓ Voiceover audio has been generated and played automatically.</p>
              <p>Duration: ~{Math.round(voiceoverData.duration_estimate)} seconds</p>
              <p>Voice: {voiceoverData.voice_id}</p>
            </div>
          )}

          {voiceoverData && !voiceoverData.success && (
            <div className="error-message">
              <p>{voiceoverData.message}</p>
            </div>
          )}

          {prediction && !prediction.error && (
            <div className="prediction-section">
              <h3>🔮 Performance Prediction</h3>
              <div className="prediction-grid">
                <div className="prediction-card">
                  <div className="prediction-icon">👁️</div>
                  <div className="prediction-value">{(prediction.predicted_views || 0).toLocaleString()}</div>
                  <div className="prediction-label">Predicted Views</div>
                </div>
                <div className="prediction-card">
                  <div className="prediction-icon">❤️</div>
                  <div className="prediction-value">{((prediction.predicted_engagement_rate || 0) * 100).toFixed(1)}%</div>
                  <div className="prediction-label">Engagement Rate</div>
                </div>
                <div className="prediction-card">
                  <div className="prediction-icon">⏱️</div>
                  <div className="prediction-value">{((prediction.predicted_retention_rate || 0) * 100).toFixed(1)}%</div>
                  <div className="prediction-label">Retention Rate</div>
                </div>
                <div className="prediction-card">
                  <div className="prediction-icon">👆</div>
                  <div className="prediction-value">{((prediction.predicted_ctr || 0) * 100).toFixed(1)}%</div>
                  <div className="prediction-label">Click-Through Rate</div>
                </div>
              </div>

              {prediction.ai_feedback && (
                <div className="ai-feedback">
                  <h4>🤖 AI Creative Director Feedback</h4>
                  <div className="feedback-section">
                    <strong>Strengths:</strong>
                    <ul>
                      {prediction.ai_feedback.strengths?.map((strength, i) => (
                        <li key={i}>{strength}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="feedback-section">
                    <strong>Suggestions:</strong>
                    <ul>
                      {prediction.ai_feedback.suggestions?.map((suggestion, i) => (
                        <li key={i}>{suggestion}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {generatedContent?.error && (
        <div className="error-message">
          <p>{generatedContent.error}</p>
        </div>
      )}
    </div>
  )
}

export default GenerateContent
